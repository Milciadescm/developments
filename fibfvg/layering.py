"""Plan de capas semanal (idea del usuario, 7 dic 2026) con velas reales IC (M15 -> 4h, hora NY), sep 2022 - dic 2026.
Sesgo = pierna 1 (apertura lunes -> cierre martes).  Capas en la dirección del sesgo:
  E1  mercado al cierre del martes; stop = extremo de la pierna 1 (+ colchón).
  E2  límite en el punto medio (CE) del último FVG de 4h de la pierna 1 que quede por encima (venta) / debajo (compra)
      del cierre del martes; stop = borde lejano del FVG (+ colchón), dentro de la caída de E1.  Válido mié-jue.
  E3  si el precio barre el stop de E2 sin tocar el de E1 (liquidez) y una vela de 4h cierra de vuelta dentro:
      entrada al cierre de esa vela; stop = máximo del barrido (+ colchón).  Válido mié-jue.
Salidas: (a) cierre viernes 16:00 NY; (b) objetivo = extremo de la pierna 1 (pierna 2), si no, viernes 16:00.
Mezclas en R de la semana: el riesgo total de la semana = 1R repartido entre las capas.
    python -m fibfvg.layering -> results/layering.json"""
import json
import numpy as np, pandas as pd
from .config import SYMBOLS
SYMS = ("XAUUSD", "XAGUSD", "US500", "NAS100", "BTCUSD"); SPLIT = pd.Timestamp("2025-08-19", tz="America/New_York")


def bars4h(sym):
    d = pd.read_csv(f"data/ic/{sym}_M15.csv", index_col=0, parse_dates=True)
    d.index = d.index.tz_convert("America/New_York")
    h = d.resample("4h").agg(dict(Open="first", High="max", Low="min", Close="last")).dropna()
    tr = pd.concat([h.High - h.Low, (h.High - h.Close.shift()).abs(), (h.Low - h.Close.shift()).abs()], axis=1).max(axis=1)
    h["atr"] = tr.rolling(14).mean(); return h


def run(bars, side, entry, stop, tp, sp):
    """bars desde la entrada; side=-1 venta. Devuelve R neto de spread."""
    risk = abs(stop - entry) + sp
    for _, b in bars.iterrows():
        if (side < 0 and b.High >= stop) or (side > 0 and b.Low <= stop): return -1.0
        if tp is not None and ((side < 0 and b.Low <= tp) or (side > 0 and b.High >= tp)): return (abs(entry - tp) - sp) / risk
    return (side * (bars.Close.iloc[-1] - entry) - sp) / risk


def week(w, sp):
    mt = w[w.index.dayofweek <= 1]; rest = w[(w.index.dayofweek >= 2) & ((w.index.dayofweek < 4) | (w.index.hour < 16))]
    if len(mt) < 8 or len(rest) < 8: return None
    side = np.sign(mt.Close.iloc[-1] - mt.Open.iloc[0])
    if side == 0: return None
    buf = 0.1 * mt.atr.iloc[-1] + sp; px = mt.Close.iloc[-1]
    ext_far = mt.High.max() if side < 0 else mt.Low.min()      # stop E1
    ext_tgt = mt.Low.min() if side < 0 else mt.High.max()      # objetivo pierna 2
    out = {"side": side}
    s1 = ext_far - side * buf
    for k, tp in (("viernes", None), ("pierna2", ext_tgt)):
        out[f"E1_{k}"] = run(rest, side, px, s1, tp, sp)
    # FVG de 4h de la pierna 1 en la dirección del sesgo
    H, L = mt.High.values, mt.Low.values; fvg = None
    for i in range(2, len(mt)):
        if side < 0 and L[i - 2] > H[i] and H[i] > px: fvg = (H[i], L[i - 2])      # zona (abajo, arriba)
        if side > 0 and H[i - 2] < L[i] and L[i] < px: fvg = (H[i - 2], L[i])
    win = rest[rest.index.dayofweek <= 3]
    if fvg:
        ce = (fvg[0] + fvg[1]) / 2; s2 = (fvg[1] if side < 0 else fvg[0]) - side * buf
        if (side < 0 and s2 < s1) or (side > 0 and s2 > s1):
            hit = win[(win.High >= ce)] if side < 0 else win[(win.Low <= ce)]
            if len(hit):
                t0 = hit.index[0]; after = rest[rest.index >= t0]
                for k, tp in (("viernes", None), ("pierna2", ext_tgt)):
                    out[f"E2_{k}"] = run(after, side, ce, s2, tp, sp)
            # E3: barrido del stop de E2 sin tocar el de E1, y vela que cierra de vuelta debajo (venta) del borde del FVG
            swept = False; hi = None
            for t, b in win.iterrows():
                if (side < 0 and b.High >= s1) or (side > 0 and b.Low <= s1): break
                if (side < 0 and b.High >= s2) or (side > 0 and b.Low <= s2):
                    swept = True; hi = b.High if side < 0 else b.Low
                if swept:
                    hi = max(hi, b.High) if side < 0 else min(hi, b.Low)
                    edge = fvg[1] if side < 0 else fvg[0]
                    if (side < 0 and b.Close < edge) or (side > 0 and b.Close > edge):
                        after = rest[rest.index > t]
                        if len(after):
                            st3 = hi - side * buf
                            for k, tp in (("viernes", None), ("pierna2", ext_tgt)):
                                out[f"E3_{k}"] = run(after, side, b.Close, st3, tp, sp)
                        break
    return out


def stats(r, t):
    r = np.asarray(r, float); t = pd.Series(t)
    if len(r) < 10: return dict(n=len(r))
    eq = np.cumsum(r * 0.75); dd = float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq))
    return dict(n=len(r), R=round(r.mean(), 3), t=round(r.mean() / (r.std(ddof=1) / np.sqrt(len(r))), 2), gana=round(np.mean(r > 0) * 100),
                m1=round(r[(t < SPLIT).values].mean(), 3), m2=round(r[(t >= SPLIT).values].mean(), 3), caida=round(dd, 1))


def main():
    rows = []
    for s in SYMS:
        h = bars4h(s); sp = SYMBOLS[s].spread
        h = h[h.index.dayofweek <= 4]
        for wk, w in h.groupby(h.index.to_period("W-SUN")):
            o = week(w, sp)
            if o: o.update(sym=s, t=w.index[0]); rows.append(o)
    df = pd.DataFrame(rows); res = {}
    print("semanas:", len(df))
    for ex in ("viernes", "pierna2"):
        print(f"\n### salida: {ex}")
        e1, e2, e3 = df[f"E1_{ex}"], df.get(f"E2_{ex}"), df.get(f"E3_{ex}")
        plans = {"A  E1 sola (1R)": e1,
                 "B  E2 sola (límite en FVG)": e2.dropna(),
                 "C  E3 sola (tras barrer el stop de E2)": e3.dropna(),
                 "D  E1 0.5R + E2 0.5R": 0.5 * e1 + 0.5 * e2.fillna(0),
                 "E  E1 0.5R + E3 0.5R": 0.5 * e1 + 0.5 * e3.fillna(0),
                 "F  E1+E2+E3 1/3R cada una": (e1 + e2.fillna(0) + e3.fillna(0)) / 3}
        for name, r in plans.items():
            st = stats(r.values, df.loc[r.index, "t"]); res[f"{ex} | {name}"] = st
            print(f"  {name:40s} {st}")
        for s in SYMS:
            z = df[df.sym == s]; r = 0.5 * z[f"E1_{ex}"] + 0.5 * z[f"E2_{ex}"].fillna(0)
            print(f"     · {s:7s} D: {stats(r.values, z.t)}")
    # liquidez: ¿tras barrer el stop de E2 (sin tocar E1) la semana llega a la pierna 2 más a menudo?
    swept = df["E3_pierna2"].notna(); tg = df["E1_pierna2"] > 0
    print(f"\nE1 llega a pierna 2: {tg.mean()*100:.0f}% | con barrido del stop de E2 + recuperación: {tg[swept].mean()*100:.0f}% (n={swept.sum()}) | sin: {tg[~swept].mean()*100:.0f}%")
    json.dump(res, open("results/layering.json", "w"), indent=1, ensure_ascii=False, default=float)


if __name__ == "__main__":
    main()
