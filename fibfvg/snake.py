"""Pedido del 9 dic 2026 ("la serpiente tirada por cuerdas"): en 4 h, cambio de estructura (MSS) -> bloque de orden (OB),
bloque de suspensión (SB) y FVG del desplazamiento -> regreso del precio a esas zonas -> continuación hacia la
siguiente liquidez (la "cuerda").  Todo medido sin mirar el futuro, en los dos sentidos por separado.

Definiciones (velas de 4 h alineadas al servidor):
- Swing: fractal de 2 velas a cada lado; se conoce 2 velas después.
- MSS alcista: cierre por encima del último swing alto confirmado, cuando el último swing bajo fue más bajo que el anterior
  (se tomó liquidez abajo).  Bajista al revés.  El origen del impulso = ese swing bajo (stop).
- OB: última vela contraria dentro del impulso.  FVG: hueco de 3 velas dentro del impulso (el más cercano al precio).
- SB (bloque de suspensión): vela del impulso cuyo cuerpo no se toca con el cuerpo de la vela anterior ni de la siguiente
  (desequilibrio de volumen a ambos lados).
- Entrada: orden límite en el borde de la zona (FVG, OB o SB) durante 30 velas tras el MSS; stop en el origen del impulso;
  objetivos 1R / 2R / 3R y "cuerda" = volver a romper el extremo del impulso; tiempo máximo 6 velas (24 h) o 30 velas (5 días).
  Si el stop y el objetivo caen en la misma vela, cuenta como stop.  Spread y swaps restados.
    python -m fibfvg.snake -> results/snake.json"""
import bisect, json
import numpy as np, pandas as pd
from .config import SYMBOLS
from .swaps import RATE
from .pips import PIP, pipstat
SYMS = ("XAUUSD", "XAGUSD", "US500", "NAS100", "BTCUSD"); SPLIT = pd.Timestamp("2025-08-19")
AGG = dict(Open="first", High="max", Low="min", Close="last"); WAIT = 30


def h4(s):
    d = pd.read_csv(f"data/ic/{s}_M15.csv", index_col=0, parse_dates=True)
    d.index = d.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
    x = d.resample("4h").agg(AGG).dropna(); x.index -= pd.Timedelta("7h"); return x


def events(x):
    O, H, L, C = (x[c].values for c in ("Open", "High", "Low", "Close")); n = len(x)
    sh = [i for i in range(2, n - 2) if H[i] > H[i-2:i].max() and H[i] >= H[i+1:i+3].max()]
    sl = [i for i in range(2, n - 2) if L[i] < L[i-2:i].min() and L[i] <= L[i+1:i+3].min()]
    out = []
    for side, hi, lo in ((1, sh, sl), (-1, sl, sh)):
        P = H if side == 1 else L
        Q = L if side == 1 else H
        used = set()
        for j in range(5, n):
            ih = bisect.bisect_left(hi, j - 2); il = bisect.bisect_left(lo, j - 2); hs = hi[:ih]; ls = lo[:il]
            if len(hs) < 1 or len(ls) < 2: continue
            k = hs[-1]
            if k in used: continue
            a, b = ls[-1], ls[-2]
            if not (side * (Q[a] - Q[b]) < 0): continue              # liquidez tomada (bajo más bajo / alto más alto)
            if not (side * (C[j] - P[k]) > 0): continue              # cierre más allá del swing = MSS
            if a > j: continue
            used.add(k)
            leg = range(a, j + 1); origin = Q[a:j+1].min() if side == 1 else Q[a:j+1].max()
            ext = P[a:j+1].max() if side == 1 else P[a:j+1].min()
            zones = {}
            obs = [i for i in leg if side * (C[i] - O[i]) < 0]       # vela contraria
            if obs: i = obs[-1]; zones["OB"] = H[i] if side == 1 else L[i]
            fv = [i for i in range(a + 2, j + 1) if (L[i] > H[i-2] if side == 1 else H[i] < L[i-2])]
            if fv: i = fv[-1]; zones["FVG"] = L[i] if side == 1 else H[i]
            sb = []
            for i in range(a + 1, j):
                bt, bb = max(O[i], C[i]), min(O[i], C[i]); pt, pb = max(O[i-1], C[i-1]), min(O[i-1], C[i-1]); nt, nb = max(O[i+1], C[i+1]), min(O[i+1], C[i+1])
                if (side == 1 and bb > pt and bt < nb) or (side == -1 and bt < pb and bb > nt): sb.append(i)
            if sb: i = sb[-1]; zones["SB"] = max(O[i], C[i]) if side == 1 else min(O[i], C[i])
            out.append(dict(j=j, side=side, origin=origin, ext=ext, zones=zones))
    return out


def run(x, s, evs):
    O, H, L, C = (x[c].values for c in ("Open", "High", "Low", "Close")); T = x.index
    sp = SYMBOLS[s].spread; rows = []; n = len(x)
    for ev in evs:
        j, side, stop = ev["j"], ev["side"], ev["origin"]
        for zn, e in ev["zones"].items():
            risk = side * (e - stop)
            if risk <= 0: continue
            ent = None
            for i in range(j + 1, min(n, j + 1 + WAIT)):
                if side * (ev["ext"] - (H[i] if side == 1 else L[i])) < 0 and ent is None: break   # se fue sin volver
                if (L[i] <= e) if side == 1 else (H[i] >= e): ent = i; break
            r = dict(sym=s, zona=zn, side=side, t=T[j], stop_pips=risk / PIP[s], volvio=ent is not None, velas_a_volver=(ent - j) if ent else None)
            if ent is None: rows.append(r); continue
            for lab, tgt in (("1R", 1), ("2R", 2), ("3R", 3), ("cuerda", None)):
                for cap in (6, 30):
                    tp = e + side * tgt * risk if tgt else ev["ext"]
                    px, ex = None, None
                    for i in range(ent, min(n, ent + cap)):
                        if (L[i] <= stop) if side == 1 else (H[i] >= stop): px, ex = stop, i; break
                        if i > ent and ((H[i] >= tp) if side == 1 else (L[i] <= tp)): px, ex = tp, i; break   # vela de entrada: solo stop
                    if px is None: ex = min(n - 1, ent + cap - 1); px = C[ex]
                    days = max(0, (T[ex].normalize() - T[ent].normalize()).days)
                    r[f"{lab}_{cap}"] = (side * (px - e) - sp - e * RATE[s] * days / 365) / risk
                    r[f"pips_{lab}_{cap}"] = side * (px - e) / PIP[s]; r[f"obj_pips_{lab}_{cap}"] = side * (tp - e) / PIP[s]
                    if lab == "cuerda" and cap == 30: r["velas_cuerda"] = (ex - ent + 1) if px == tp else None
            rows.append(r)
    return rows


def stat(r, t):
    r = np.asarray(r, float); t = pd.to_datetime(pd.Series(t)).values
    if len(r) < 10: return dict(n=len(r))
    eq = np.cumsum(r * 0.75); dd = float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq))
    return dict(n=len(r), R=round(r.mean(), 3), t=round(r.mean() / (r.std(ddof=1) / np.sqrt(len(r))), 2), gana=round((r > 0).mean() * 100),
                m1=round(r[t < SPLIT].mean(), 3), m2=round(r[t >= SPLIT].mean(), 3), caida=round(dd, 1))


def main():
    rows = []
    for s in SYMS:
        x = h4(s); rows += run(x, s, events(x))
    df = pd.DataFrame(rows).sort_values("t"); res = {}
    cols = [f"{a}_{c}" for a in ("1R", "2R", "3R", "cuerda") for c in (6, 30)]
    for scope in ("TODOS",) + SYMS:
        for side, sn in ((1, "compras"), (-1, "ventas")):
            for zn in ("FVG", "OB", "SB"):
                z = df[(df.zona == zn) & (df.side == side)] if scope == "TODOS" else df[(df.zona == zn) & (df.side == side) & (df.sym == scope)]
                if not len(z): continue
                e = z[z.volvio]; v = e.velas_a_volver
                key = f"{scope} | {sn} | {zn}"
                res[key] = dict(eventos=len(z), volvio_pct=round(z.volvio.mean() * 100), velas_a_volver=dict(media=round(v.mean(), 1), mediana=float(v.median()), min=int(v.min()), max=int(v.max())) if len(v) else None,
                                cuerda_pct=round(e.velas_cuerda.notna().mean() * 100) if len(e) else None,
                                velas_a_cuerda=dict(media=round(e.velas_cuerda.mean(), 1), mediana=float(e.velas_cuerda.median()), min=int(e.velas_cuerda.min()), max=int(e.velas_cuerda.max())) if e.velas_cuerda.notna().any() else None,
                                **{c: stat(e[c].values, e.t) | pipstat(e, c) for c in cols})
    json.dump(res, open("results/snake.json", "w"), indent=1, ensure_ascii=False, default=float)
    for k, v in res.items():
        best = max(((c, v[c]) for c in cols if v[c].get("n", 0) >= 10), key=lambda q: q[1]["R"], default=None)
        print(f"{k:28s} ev {v['eventos']:4d} vuelve {v['volvio_pct']:3d}% velas {v['velas_a_volver']} cuerda {v['cuerda_pct']}% {v['velas_a_cuerda']} | mejor {best}")


if __name__ == "__main__":
    main()
