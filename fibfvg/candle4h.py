"""Regla del usuario (9 dic 2026): "mantengo mientras cada vela de 4 h cierre bajo la anterior" (al revés en compras),
y perfil de cuántas velas de 4 h dura un movimiento.  Velas IC M15 -> 4 h alineadas como MT5 (servidor = NY + 7 h).
1) Rachas: velas seguidas de 4 h que cierran por debajo (o encima) del cierre anterior; P(sigue | ya lleva k).
2) El juego de SWING #1: entrada martes 10:00 NY a favor de la pierna lun-mar, stop = 1 ATR diario (como 43 pts en oro).
   Por objetivo (1.2R, 2.75R, 4.9R) probabilidad de tocarlo antes del stop en 10 días y valor esperado en R;
   y la salida por la regla de 4 h.  Mitades: división 2025-08-19.
    python -m fibfvg.candle4h -> results/candle4h.json"""
import json
import numpy as np, pandas as pd
from .config import SYMBOLS
SYMS = ("XAUUSD", "XAGUSD", "US500", "NAS100", "BTCUSD"); SPLIT = pd.Timestamp("2025-08-19")
AGG = dict(Open="first", High="max", Low="min", Close="last")


def load(s):
    d = pd.read_csv(f"data/ic/{s}_M15.csv", index_col=0, parse_dates=True)
    d.index = d.index.tz_convert("America/New_York").tz_localize(None)
    srv = d.copy(); srv.index = srv.index + pd.Timedelta("7h")
    h4 = srv.resample("4h").agg(AGG).dropna(); h4.index -= pd.Timedelta("7h")
    dd = srv.resample("1D").agg(AGG).dropna()
    tr = pd.concat([dd.High - dd.Low, (dd.High - dd.Close.shift()).abs(), (dd.Low - dd.Close.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean().shift(1); atr.index -= pd.Timedelta("7h")      # ATR conocido al empezar el día (17:00 NY)
    return d, h4, atr


def runs(h4):
    c = h4.Close.values; s = np.sign(np.diff(c)); out = []; k = 1
    for i in range(1, len(s)):
        if s[i] == s[i - 1] and s[i] != 0: k += 1
        else: out.append(k); k = 1
    return np.array(out)


def main():
    res = {"rachas": {}, "juego": {}}
    print("### 1) Rachas de velas de 4 h que cierran a favor (cada una bajo/sobre el cierre anterior)")
    for s in SYMS:
        _, h4, _ = load(s); r = runs(h4)
        cont = {k: round(float((r > k).sum() / max(1, (r >= k).sum())) * 100) for k in range(1, 7)}
        dist = {k: round(float((r == k).mean()) * 100, 1) for k in range(1, 7)}; dist["7+"] = round(float((r >= 7).mean()) * 100, 1)
        res["rachas"][s] = dict(media=round(float(r.mean()), 2), dist=dist, sigue=cont)
        print(f"  {s:7s} media {r.mean():.2f} velas | largo %: {dist} | P(sigue | lleva k) %: {cont}")
    print("  (una moneda al aire da media 2.0 y P(sigue) = 50 % en cada paso)")

    print("\n### 2) El juego de SWING #1 (entrada martes 10:00 NY a favor de la pierna lun-mar, stop 1 ATR diario, 10 días)")
    allrows = []
    for s in SYMS:
        d, h4, atr = load(s); sp = SYMBOLS[s].spread
        for wk, w in d.groupby(d.index.to_period("W-SUN")):
            mon = w[w.index.dayofweek == 0]; t2 = w.index[(w.index.dayofweek == 1) & (w.index.hour == 10) & (w.index.minute == 0)]
            if len(mon) < 40 or not len(t2): continue
            day = mon.index[0].normalize() - pd.Timedelta("7h")
            if day not in atr.index or np.isnan(atr[day]): continue
            A = atr[day]; e = w.Open[t2[0]]; side = -1 if e < mon.Open.iloc[0] else 1
            fut = d[(d.index >= t2[0]) & (d.index < t2[0] + pd.Timedelta("14D"))]       # 10 días hábiles aprox.
            if len(fut) < 100: continue
            H, L = fut.High.values, fut.Low.values
            stop = e - side * A
            hs = np.where((H >= stop) if side < 0 else (L <= stop))[0]; i_s = hs[0] if len(hs) else 10**9
            row = dict(sym=s, t=t2[0], side=side)
            for name, k in (("1.2R", 1.2), ("2.75R", 2.75), ("4.9R", 4.9)):
                tp = e + side * k * A; ht = np.where((L <= tp) if side < 0 else (H >= tp))[0]; i_t = ht[0] if len(ht) else 10**9
                if i_t < i_s: row[name] = k - sp / A
                elif i_s < 10**9: row[name] = -1 - sp / A
                else: row[name] = side * (fut.Close.iloc[-1] - e) / A - sp / A
            # regla de 4 h: salir al cierre de la primera vela de 4 h que cierra contra el cierre anterior (stop igual)
            hh = h4[(h4.index >= t2[0] - pd.Timedelta("2h")) & (h4.index < t2[0] + pd.Timedelta("14D"))]
            r4 = None; prev = None
            for t, b in hh.iterrows():
                if t + pd.Timedelta("4h") <= t2[0]: prev = b.Close; continue
                hit = (b.High >= stop) if side < 0 else (b.Low <= stop)
                if hit: r4 = -1 - sp / A; break
                if prev is not None and t >= t2[0] and ((side < 0 and b.Close > prev) or (side > 0 and b.Close < prev)):
                    r4 = side * (b.Close - e) / A - sp / A; break
                prev = b.Close
            if r4 is None: r4 = side * (hh.Close.iloc[-1] - e) / A - sp / A
            row["regla4h"] = r4; allrows.append(row)
    df = pd.DataFrame(allrows)
    for scope, z in [("TODOS", df), ("XAUUSD", df[df.sym == "XAUUSD"]), ("XAUUSD ventas", df[(df.sym == "XAUUSD") & (df.side < 0)])]:
        print(f"\n  {scope} (n={len(z)})")
        for k in ("1.2R", "2.75R", "4.9R", "regla4h"):
            r = z[k].values; wins = (r > 0).mean()
            st = dict(n=len(r), R=round(r.mean(), 3), t=round(r.mean() / (r.std(ddof=1) / np.sqrt(len(r))), 2), gana=round(wins * 100),
                      m1=round(z[z.t < SPLIT][k].mean(), 3), m2=round(z[z.t >= SPLIT][k].mean(), 3))
            res["juego"][f"{scope} | {k}"] = st
            print(f"    {k:8s} {st}")
    json.dump(res, open("results/candle4h.json", "w"), indent=1, ensure_ascii=False, default=float)


if __name__ == "__main__":
    main()
