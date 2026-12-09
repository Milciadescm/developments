"""Pedido del 9 dic 2026: el "segundo regreso" del gráfico diario del Nasdaq, medido en R.
Rango = alto/bajo de los LB días anteriores.  Ruptura = cierre diario fuera del rango.  Después de la ruptura el precio
debe correr al menos K tamaños de rango sin volver al nivel roto; el primer regreso al nivel DESPUÉS de esa carrera es la
entrada (orden límite en el nivel; si abre más allá, se llena en la apertura).  Stop: el 0.5 del rango viejo (equilibrio,
como en la clase de ICT del 28 nov 2026).  Objetivos: el extremo de la carrera (la cuerda) o 2R fijo.  Máximo 250 días.
Si el día de entrada toca el stop, cuenta como stop.  Spread y swap diario restados.  Mitades: 2025-08-19.
Además: "cambio trimestral" (el trimestre/mes va contra el anterior) en porcentaje de aciertos.
    python -m fibfvg.second_return -> results/second_return.json"""
import json
import numpy as np, pandas as pd
from .config import SYMBOLS
from .swaps import RATE
from .pips import PIP, pipstat
SYMS = ("XAUUSD", "XAGUSD", "US500", "NAS100", "BTCUSD"); AGG = dict(Open="first", High="max", Low="min", Close="last")
SPLIT = pd.Timestamp("2025-08-19"); HZ = 250


def daily(s):
    d = pd.read_csv(f"data/ic/{s}_M15.csv", index_col=0, parse_dates=True)
    d.index = d.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
    x = d.resample("1D").agg(AGG).dropna(); return x if s == "BTCUSD" else x[x.index.dayofweek < 5]


def trades(x, s, LB, K):
    O, H, L, C = (x[c].values for c in ("Open", "High", "Low", "Close")); T = x.index; n = len(x); sp = SYMBOLS[s].spread
    out = []; nxt = {1: 0, -1: 0}
    for j in range(LB, n):
        rh, rl = H[j-LB:j].max(), L[j-LB:j].min(); mid = (rh + rl) / 2; size = rh - rl
        for side, lvl in ((1, rh), (-1, rl)):
            if j < nxt[side] or side * (C[j] - lvl) <= 0: continue
            nxt[side] = j + 1; ext = C[j]; ran = False; ent = None
            for i in range(j + 1, min(n, j + HZ)):
                touch = (L[i] <= lvl) if side == 1 else (H[i] >= lvl)
                if touch and not ran: break                               # primer regreso antes de correr: no cuenta
                if touch and ran: ent = i; break
                ext = max(ext, H[i]) if side == 1 else min(ext, L[i])
                if side * (ext - lvl) >= K * size: ran = True
            if ent is None: continue
            nxt[side] = ent + 1                                           # una operación por ruptura
            e = min(O[ent], lvl) if side == 1 else max(O[ent], lvl)
            risk = side * (e - mid)
            if risk <= 0: continue
            r = dict(sym=s, side=side, t=T[ent], ruptura=str(T[j].date()), entrada=round(e, 2), stop=round(mid, 2), cuerda_precio=round(ext, 2),
                     cuerda_R=round(side * (ext - e) / risk, 2), dias_corriendo=ent - j, stop_pips=risk / PIP[s])
            for lab in ("cuerda", "2R"):
                tp = ext if lab == "cuerda" else e + side * 2 * risk; px = None
                for i in range(ent, min(n, ent + HZ)):
                    if (L[i] <= mid) if side == 1 else (H[i] >= mid): px, ex = mid, i; break
                    if i > ent and ((H[i] >= tp) if side == 1 else (L[i] <= tp)): px, ex = tp, i; break
                if px is None: ex = min(n - 1, ent + HZ - 1); px = C[ex]
                days = (T[ex] - T[ent]).days
                r[lab] = (side * (px - e) - sp - e * RATE[s] * days / 365) / risk; r[f"dias_{lab}"] = days
                r[f"pips_{lab}"] = side * (px - e) / PIP[s]; r[f"obj_pips_{lab}"] = side * (tp - e) / PIP[s]
            out.append(r)
    return out


def stat(z, col):
    r = z[col].values.astype(float); t = z.t.values
    if len(r) < 2: return dict(n=len(r), R=round(float(r.mean()), 2) if len(r) else None)
    eq = np.cumsum(r * 0.75); dd = float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq))
    a, b = r[t < np.datetime64(SPLIT)], r[t >= np.datetime64(SPLIT)]
    return dict(n=len(r), R=round(r.mean(), 3), t=round(r.mean() / (r.std(ddof=1) / np.sqrt(len(r))), 2) if r.std() > 0 else None,
                gana=round((r > 0).mean() * 100), m1=round(a.mean(), 3) if len(a) else None, m2=round(b.mean(), 3) if len(b) else None,
                caida=round(dd, 1), dias_media=round(float(z[f"dias_{col}"].mean()), 1)) | pipstat(z, col)


def main():
    X = {s: daily(s) for s in SYMS}; res = {}; allrows = []
    for LB in (20, 40, 60):
        for K in (0.5, 1.0):
            df = pd.DataFrame([r for s in SYMS for r in trades(X[s], s, LB, K)])
            if not len(df): continue
            df = df.sort_values("t"); key = f"rango {LB} días, carrera >= {K} rangos"
            res[key] = {}
            for scope in ("TODOS",) + SYMS:
                for side, sn in ((0, "ambos"), (1, "compras"), (-1, "ventas")):
                    z = df if scope == "TODOS" else df[df.sym == scope]
                    z = z if side == 0 else z[z.side == side]
                    if len(z): res[key][f"{scope} | {sn}"] = dict(cuerda=stat(z, "cuerda"), fijo_2R=stat(z, "2R"), cuerda_R_mediana=float(z.cuerda_R.median()))
            print(f"\n### {key}  (n={len(df)})")
            for k, v in res[key].items():
                if k.startswith("TODOS") or "ambos" in k: print(f"  {k:22s} cuerda {v['cuerda']} | 2R {v['fijo_2R']}")
            if LB == 60 and K == 1.0: allrows = df
    print(allrows[allrows.sym == "NAS100"].to_string())
    # cambio trimestral / mensual: ¿la vela va contra la anterior?
    qs = {}
    for per, rule in (("trimestre", "QS"), ("mes", "MS")):
        for s in SYMS:
            q = X[s].resample(rule).agg(AGG).dropna().iloc[1:-1]; d = np.sign(q.Close - q.Open)
            contra = (d.values[1:] == -d.values[:-1]); qs[f"{per} | {s}"] = dict(n=int(len(contra)), contra_pct=round(contra.mean() * 100))
    print(qs); res["cambio_trimestral"] = qs
    json.dump(res, open("results/second_return.json", "w"), indent=1, ensure_ascii=False, default=float)


if __name__ == "__main__":
    main()
