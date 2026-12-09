"""Pedido del 9 dic 2026: entrada el lunes 00:00 NY (apertura de la semana) y conteo de velas de 4 h desde la entrada.
¿Cuántas velas de 4 h conviene mantener?  Para cada N = 1..60 velas (60 = 2 semanas): salir al cierre de la vela N
(o antes si toca el stop de 1 ATR diario).  Velas de 4 h contadas desde la entrada en barras M15 de mercado abierto (16 x 15 min).
Dirección conocida el lunes (sin mirar el futuro): F2 = cierre de la semana anterior vs media de 10 semanas;
F3 = vela del mes anterior.  Costos: spread + swap diario (fibfvg/swaps.RATE).  Por cada operación también:
vela del mejor punto a favor (MFE) y velas hasta tocar 1.2R / 2.75R / 4.9R.  Mitades: 2025-08-19.
    python -m fibfvg.hold4h -> results/hold4h.json"""
import json
import numpy as np, pandas as pd
from .config import SYMBOLS
from .swaps import RATE
from .pips import PIP
SYMS = ("XAUUSD", "XAGUSD", "US500", "NAS100", "BTCUSD"); SPLIT = pd.Timestamp("2025-08-19")
AGG = dict(Open="first", High="max", Low="min", Close="last"); NMAX = 60; B = 16


def main():
    rows = []
    for s in SYMS:
        d = pd.read_csv(f"data/ic/{s}_M15.csv", index_col=0, parse_dates=True)
        d.index = d.index.tz_convert("America/New_York").tz_localize(None)
        srv = d.copy(); srv.index = srv.index + pd.Timedelta("7h")
        dd = srv.resample("1D").agg(AGG).dropna()
        tr = pd.concat([dd.High - dd.Low, (dd.High - dd.Close.shift()).abs(), (dd.Low - dd.Close.shift()).abs()], axis=1).max(axis=1)
        atr = tr.rolling(14).mean().shift(1); atr.index -= pd.Timedelta("7h")
        wk = srv.resample("W-SUN", label="left", closed="left").agg(AGG).dropna(); wk.index -= pd.Timedelta("7h")
        wk["sma10"] = wk.Close.rolling(10).mean()
        mo = srv.resample("MS").agg(AGG).dropna()
        sp = SYMBOLS[s].spread; O, H, L, C, T = d.Open.values, d.High.values, d.Low.values, d.Close.values, d.index
        mondays = np.where((T.dayofweek == 0) & (T.hour == 0) & (T.minute == 0))[0]
        for i0 in mondays:
            t0 = T[i0]; day = t0.normalize() - pd.Timedelta("7h")
            if day not in atr.index or np.isnan(atr[day]) or i0 + NMAX * B >= len(d): continue
            pw = wk[wk.index + pd.Timedelta("7D") <= t0 - pd.Timedelta("7h")]
            pm = mo[mo.index < pd.Timestamp(t0.year, t0.month, 1)]
            if len(pw) < 11 or not len(pm) or np.isnan(pw.iloc[-1].sma10): continue
            A = atr[day]; e = O[i0]
            for fname, side in (("F2", np.sign(pw.iloc[-1].Close - pw.iloc[-1].sma10)), ("F3", np.sign(pm.iloc[-1].Close - pm.iloc[-1].Open))):
                if side == 0: continue
                stop = e - side * A
                seg = slice(i0, i0 + NMAX * B)
                hh, ll, cc, tt = H[seg], L[seg], C[seg], T[seg]
                hit = np.where((hh >= stop) if side < 0 else (ll <= stop))[0]; i_s = hit[0] if len(hit) else 10**9
                fav = np.maximum.accumulate((e - ll) if side < 0 else (hh - e)) / A
                row = dict(sym=s, t=t0, side=side, f=fname, stop_pips=A / PIP[s])
                for n in range(1, NMAX + 1):
                    j = n * B - 1
                    if i_s <= j: px, te = stop, tt[i_s]
                    else: px, te = cc[j], tt[j]
                    days = (te.normalize() - t0.normalize()).days + (1 if te.hour >= 17 else 0)
                    row[n] = (side * (px - e) - sp - e * RATE[s] * days / 365) / A; row[f"p{n}"] = side * (px - e) / PIP[s]
                live = min(i_s, NMAX * B) if i_s < 10**9 else NMAX * B            # velas antes del stop
                f2 = fav[:live] if live > 0 else fav[:1]
                row["mfe"] = float(f2.max()); row["mfe_vela"] = int(np.argmax(f2) // B + 1)
                row["stop_vela"] = int(i_s // B + 1) if i_s < 10**9 else None
                for k in (1.2, 2.75, 4.9):
                    w = np.where(f2 >= k)[0]; row[f"t{k}"] = int(w[0] // B + 1) if len(w) else None
                rows.append(row)
    df = pd.DataFrame(rows).sort_values("t"); res = {}

    def stat(r, t):
        r = np.asarray(r, float); eq = np.cumsum(r * 0.75); dd_ = float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq))
        return dict(n=len(r), media=round(r.mean(), 3), mediana=round(float(np.median(r)), 3), max=round(r.max(), 2), min=round(r.min(), 2),
                    t=round(r.mean() / (r.std(ddof=1) / np.sqrt(len(r))), 2), gana=round((r > 0).mean() * 100),
                    m1=round(r[(t < SPLIT).values].mean(), 3), m2=round(r[(t >= SPLIT).values].mean(), 3), caida=round(dd_, 1))
    def desc(x):
        x = pd.Series(x).dropna()
        return dict(n=int(len(x)), media=round(float(x.mean()), 1), mediana=float(x.median()), max=int(x.max()), min=int(x.min())) if len(x) else dict(n=0)
    for fname in ("F2", "F3"):
        for scope in ("TODOS",) + SYMS:
            z = df[df.f == fname] if scope == "TODOS" else df[(df.f == fname) & (df.sym == scope)]
            per = {n: stat(z[n].values, z.t) | dict(pips_media=round(float(z[f"p{n}"].mean()), 1), pips_total=round(float(z[f"p{n}"].sum()))) for n in range(1, NMAX + 1)}
            ok = [n for n in per if per[n]["m1"] > 0 and per[n]["m2"] > 0]
            best = max(per, key=lambda n: per[n]["media"])
            bestok = max(ok, key=lambda n: per[n]["media"]) if ok else None
            key = f"{fname} | {scope}"
            res[key] = dict(por_velas={n: per[n] for n in (1, 2, 3, 6, 12, 18, 24, 30, 36, 42, 48, 54, 60)}, mejor=best, mejor_ambas_mitades=bestok,
                            mejor_stats=per[best], mfe_vela=desc(z.mfe_vela), mfe_R=dict(media=round(z.mfe.mean(), 2), mediana=round(z.mfe.median(), 2)),
                            stop_vela=desc(z.stop_vela), velas_a_1_2R=desc(z["t1.2"]), velas_a_2_75R=desc(z["t2.75"]), velas_a_4_9R=desc(z["t4.9"]), stop_pips_mediana=round(float(z.stop_pips.median())),
                            objetivos_pips_mediana={k: round(float(z.stop_pips.median()) * k) for k in (1.2, 2.75, 4.9)})
            print(f"\n### {key} (n={len(z)})  mejor N={best} {per[best]} | mejor con ambas mitades +: {bestok} {per[bestok] if bestok else ''}")
            for n in (1, 3, 6, 12, 18, 24, 30, 42, 60):
                p = per[n]; print(f"   N={n:2d}: media {p['media']:+.3f} mediana {p['mediana']:+.3f} max {p['max']:+.2f} min {p['min']:+.2f} t {p['t']:+.2f} gana {p['gana']}% mitades {p['m1']:+.3f}/{p['m2']:+.3f} caída {p['caida']}%")
            print(f"   vela del mejor punto (MFE): {desc(z.mfe_vela)}  MFE R media {z.mfe.mean():.2f} | stop en vela: {desc(z.stop_vela)}")
            print(f"   velas hasta 1.2R {desc(z['t1.2'])} | 2.75R {desc(z['t2.75'])} | 4.9R {desc(z['t4.9'])}")
    json.dump(res, open("results/hold4h.json", "w"), indent=1, ensure_ascii=False, default=float)


if __name__ == "__main__":
    main()
