"""Prueba pedida el 9 dic 2026: el juego de SWING #1 solo a favor de la tendencia semanal, objetivo 4.9R.
Entrada martes 10:00 NY a favor de la pierna lun-mar; stop 1 ATR diario; objetivo 4.9R (y 2.75R de referencia);
máximo 10 días hábiles (14 naturales).  Costos: spread de config + swap diario (fibfvg/swaps.RATE, cobrado en ambos lados).
Filtros de tendencia, fijados antes de ver resultados (sin mirar el futuro, todo conocido el lunes):
  F0 sin filtro | F1 vela de la semana anterior | F2 cierre semanal vs media de 10 semanas | F3 vela del mes anterior
Controles: R/operación, mitades (2025-08-19), t >= 2, peor caída con 0.75 % por operación en $100K < 5 %.
    python -m fibfvg.weekly_trend49 -> results/weekly_trend49.json"""
import json
import numpy as np, pandas as pd
from .config import SYMBOLS
from .swaps import RATE
from .pips import PIP, pipstat
SYMS = ("XAUUSD", "XAGUSD", "US500", "NAS100", "BTCUSD"); SPLIT = pd.Timestamp("2025-08-19")
AGG = dict(Open="first", High="max", Low="min", Close="last")


def main():
    rows = []
    for s in SYMS:
        d = pd.read_csv(f"data/ic/{s}_M15.csv", index_col=0, parse_dates=True)
        d.index = d.index.tz_convert("America/New_York").tz_localize(None)
        srv = d.copy(); srv.index = srv.index + pd.Timedelta("7h")
        dd = srv.resample("1D").agg(AGG).dropna()
        tr = pd.concat([dd.High - dd.Low, (dd.High - dd.Close.shift()).abs(), (dd.Low - dd.Close.shift()).abs()], axis=1).max(axis=1)
        atr = tr.rolling(14).mean().shift(1); atr.index -= pd.Timedelta("7h")
        wk = srv.resample("W-SUN", label="left", closed="left").agg(AGG).dropna()       # semana desde domingo 17:00 NY
        wk.index = wk.index - pd.Timedelta("7h")                 # etiqueta = sábado 17:00 NY antes de la semana
        wk["sma10"] = wk.Close.rolling(10).mean()
        mo = srv.resample("MS").agg(AGG).dropna()
        sp = SYMBOLS[s].spread
        for _, w in d.groupby(d.index.to_period("W-SUN")):
            mon = w[w.index.dayofweek == 0]; t2 = w.index[(w.index.dayofweek == 1) & (w.index.hour == 10) & (w.index.minute == 0)]
            if len(mon) < 40 or not len(t2): continue
            day = mon.index[0].normalize() - pd.Timedelta("7h")
            if day not in atr.index or np.isnan(atr[day]): continue
            A = atr[day]; e = w.Open[t2[0]]; side = -1 if e < mon.Open.iloc[0] else 1
            pw = wk[wk.index + pd.Timedelta("7D") <= mon.index[0] - pd.Timedelta("7h")]   # solo semanas ya cerradas
            pm = mo[mo.index < pd.Timestamp(mon.index[0].year, mon.index[0].month, 1)]
            if len(pw) < 11 or not len(pm): continue
            lw = pw.iloc[-1]
            f1 = np.sign(lw.Close - lw.Open); f2 = np.sign(lw.Close - lw.sma10); f3 = np.sign(pm.iloc[-1].Close - pm.iloc[-1].Open)
            fut = d[(d.index >= t2[0]) & (d.index < t2[0] + pd.Timedelta("14D"))]
            if len(fut) < 100: continue
            H, L, T = fut.High.values, fut.Low.values, fut.index
            stop = e - side * A
            hs = np.where((H >= stop) if side < 0 else (L <= stop))[0]; i_s = hs[0] if len(hs) else None
            row = dict(sym=s, t=t2[0], side=side, f1=f1 == side, f2=f2 == side, f3=f3 == side)
            for name, k in (("4.9R", 4.9), ("2.75R", 2.75)):
                tp = e + side * k * A; ht = np.where((L <= tp) if side < 0 else (H >= tp))[0]; i_t = ht[0] if len(ht) else None
                if i_t is not None and (i_s is None or i_t < i_s): px, te = tp, T[i_t]
                elif i_s is not None: px, te = stop, T[i_s]
                else: px, te = fut.Close.iloc[-1], T[-1]
                days = max(0, (te - t2[0]).days + (1 if te.hour >= 17 > t2[0].hour or te.normalize() > t2[0].normalize() else 0))
                swap = e * RATE[s] * days / 365
                row[name] = (side * (px - e) - sp - swap) / A
                row["pips_" + name] = side * (px - e) / PIP[s]; row["obj_pips_" + name] = k * A / PIP[s]; row["stop_pips"] = A / PIP[s]
                row["dias_" + name] = (te - t2[0]).total_seconds() / 86400
            rows.append(row)
    df = pd.DataFrame(rows).sort_values("t")

    def st(z, k):
        r = z[k].values
        if len(r) < 10: return dict(n=len(r))
        eq = np.cumsum(r * 0.75); dd_ = float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq))
        return dict(n=len(r), R=round(r.mean(), 3), t=round(r.mean() / (r.std(ddof=1) / np.sqrt(len(r))), 2), gana=round((r > 0).mean() * 100),
                    m1=round(z[z.t < SPLIT][k].mean(), 3), m2=round(z[z.t >= SPLIT][k].mean(), 3), caida=round(dd_, 1),
                    dias=round(z["dias_" + k].mean(), 1), ventas=int((z.side < 0).sum()), compras=int((z.side > 0).sum())) | pipstat(z, k)
    res = {}
    filt = {"F0 sin filtro": df.index == df.index, "F1 semana anterior": df.f1, "F2 media 10 semanas": df.f2, "F3 mes anterior": df.f3}
    for k in ("4.9R", "2.75R"):
        print(f"\n######## objetivo {k}")
        for fn, m in filt.items():
            z = df[m]
            out = st(z, k); res[f"{k} | {fn} | TODOS"] = out
            print(f"  {fn:22s} TODOS  {out}")
            for s in SYMS:
                o = st(z[z.sym == s], k); res[f"{k} | {fn} | {s}"] = o
                print(f"      {s:7s} {o}")
            for side, nm in ((1, "compras"), (-1, "ventas")):
                o = st(z[z.side == side], k); res[f"{k} | {fn} | {nm}"] = o
                print(f"      {nm:7s} {o}")
    json.dump(res, open("results/weekly_trend49.json", "w"), indent=1, ensure_ascii=False, default=float)


if __name__ == "__main__":
    main()
