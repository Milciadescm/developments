"""Opciones A/B/C para agregar una segunda venta (o compra) el martes 10:00 NY a una operación abierta el lunes (8 dic 2026).
Situación de hoy reproducida en cada semana (velas M15 reales de IC, sep 2022 - dic 2026, hora NY):
  Posición 1: entra lunes 06:15 NY, riesgo 0.73 %, stop a 1 ATR diario, objetivo 2.75R (como SWING #1: 43 puntos de stop, TP 3654).
  Se cuenta la semana solo si a las 10:00 del martes la posición 1 va en ganancia, el martes no superó el extremo del lunes
  y el stop de la posición 1 no se tocó.  Dirección = la de la posición 1 (la que va ganando).
  Segunda entrada: martes 10:00 NY, stop = extremo lunes-martes + 0.1 ATR(4h), mismo objetivo en precio.
  0) sin segunda entrada | A) pos.1 igual, segunda con lo que queda del 1 % flotante (0.27 %)
  B) stop de la pos.1 bajado al de la segunda; segunda con lo que queda del 1 % (máx 0.75 %) | C) pos.1 a BE, segunda 0.75 %
Salida: objetivo, stop o viernes 16:00 NY.  Resultado en % de la cuenta de 100K por semana, medido desde el martes 10:00
(se resta lo que la pos.1 ya ganaba; con BE o stop bajado esa ganancia se puede devolver).
    python -m fibfvg.addon_options -> results/addon_options.json"""
import json
import numpy as np, pandas as pd
from .config import SYMBOLS
SYMS = ("XAUUSD", "XAGUSD", "US500", "NAS100", "BTCUSD"); SPLIT = pd.Timestamp("2025-08-19", tz="America/New_York")


def trade(H, L, C, side, entry, stop, tp, sp):
    """R neto de spread; recorre las velas desde la entrada."""
    risk = abs(stop - entry) + sp
    hs = (H >= stop) if side < 0 else (L <= stop)
    ht = (L <= tp) if side < 0 else (H >= tp)
    i_s = np.argmax(hs) if hs.any() else 10**9; i_t = np.argmax(ht) if ht.any() else 10**9
    if i_s == 10**9 and i_t == 10**9: return (side * (C[-1] - entry) - sp) / risk
    if i_s <= i_t: return (side * (stop - entry) - sp) / risk       # stop: pérdida, BE (~0) o ganancia asegurada
    return (abs(entry - tp) - sp) / risk


def main():
    rows = []
    for s in SYMS:
        sp = SYMBOLS[s].spread
        d = pd.read_csv(f"data/ic/{s}_M15.csv", index_col=0, parse_dates=True); d.index = d.index.tz_convert("America/New_York")
        dd = d.resample("1D").agg(dict(High="max", Low="min", Close="last")).dropna()
        tr = pd.concat([dd.High - dd.Low, (dd.High - dd.Close.shift()).abs(), (dd.Low - dd.Close.shift()).abs()], axis=1).max(axis=1)
        atrd = tr.rolling(14).mean().shift(1)
        h4 = d.resample("4h").agg(dict(High="max", Low="min", Close="last")).dropna()
        tr4 = pd.concat([h4.High - h4.Low, (h4.High - h4.Close.shift()).abs(), (h4.Low - h4.Close.shift()).abs()], axis=1).max(axis=1)
        atr4 = tr4.rolling(14).mean()
        d = d[d.index.dayofweek <= 4]
        for wk, w in d.groupby(d.index.tz_localize(None).to_period("W-SUN")):
            mon = w[w.index.dayofweek == 0]; tue = w[w.index.dayofweek == 1]
            if len(mon) < 60 or len(tue) < 40: continue
            e1t = mon.index[(mon.index.hour == 6) & (mon.index.minute == 15)]
            t2 = tue.index[(tue.index.hour == 10) & (tue.index.minute == 0)]
            if not len(e1t) or not len(t2): continue
            day = mon.index[0].normalize()
            if day not in atrd.index or np.isnan(atrd[day]): continue
            A = atrd[day]; e1 = w.Open[e1t[0]]; e2 = w.Open[t2[0]]
            side = -1 if e2 < e1 else 1
            pre = w[(w.index >= e1t[0]) & (w.index < t2[0])]
            tue_pre = tue[tue.index < t2[0]]
            s1 = e1 - side * A; tp = e1 + side * 2.75 * A
            if side < 0:
                if tue_pre.High.max() > mon.High.max() or pre.High.max() >= s1 or pre.Low.min() <= tp: continue
                ext = max(mon.High.max(), tue_pre.High.max())
            else:
                if tue_pre.Low.min() < mon.Low.min() or pre.Low.max() <= s1 or pre.High.max() >= tp: continue
                ext = min(mon.Low.min(), tue_pre.Low.min())
            a4 = atr4[atr4.index <= t2[0]].iloc[-1]; s2 = ext - side * 0.1 * a4
            if (side < 0 and s2 <= e2) or (side > 0 and s2 >= e2): continue
            if (side < 0 and s2 > s1) or (side > 0 and s2 < s1): s2 = s1      # el stop de la segunda nunca más lejos que el de la primera
            post = w[(w.index >= t2[0]) & ((w.index.dayofweek < 4) | (w.index.hour < 16))]
            H, L, Cc = post.High.values, post.Low.values, post.Close.values
            # posición 1 desde el martes 10:00 con cada stop (riesgo medido sobre su stop original)
            r1 = lambda stop: trade(H, L, Cc, side, e1, stop, tp, sp) * (abs(stop - e1) + sp) / (A + sp)
            p1_orig, p1_b, p1_be = r1(s1), r1(s2), r1(e1 + side * 0.0)
            r2 = trade(H, L, Cc, side, e2, s2, tp, sp)
            risk1 = 0.73; riskB = 0.73 * (abs(s2 - e1) + sp) / (A + sp)
            open1 = risk1 * side * (e2 - e1) / (A + sp)               # ganancia flotante de la pos.1 a las 10:00 del martes
            rows.append(dict(sym=s, t=t2[0], open1=open1, side=side,
                             o0=risk1 * p1_orig,
                             oA=risk1 * p1_orig + 0.27 * r2,
                             oB=risk1 * p1_b + min(0.75, 1 - riskB) * r2,
                             oC=risk1 * p1_be + 0.75 * r2))
    df = pd.DataFrame(rows); res = {}
    print("semanas con la situación de hoy:", len(df), df.sym.value_counts().to_dict())
    names = {"o0": "0  sin segunda entrada", "oA": "A  pos.1 igual + 0.27 %", "oB": "B  stop pos.1 al de la 2ª + resto", "oC": "C  pos.1 a BE + 0.75 %"}
    for k in names: df[k] = df[k] - df.open1          # se mide desde la decisión (martes 10:00), no desde el lunes
    for scope, z in [("TODOS", df), ("XAUUSD", df[df.sym == "XAUUSD"]), ("XAUUSD solo ventas", df[(df.sym == "XAUUSD") & (df.side < 0)]), ("TODOS solo ventas", df[df.side < 0])]:
        print(f"\n### {scope} (n={len(z)})")
        for k, nm in names.items():
            r = z[k].values; eq = np.cumsum(r); ddn = float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq))
            st = dict(n=len(r), media_pct=round(r.mean(), 3), t=round(r.mean() / (r.std(ddof=1) / np.sqrt(len(r))), 2),
                      gana=round(np.mean(r > 0) * 100), m1=round(z[z.t < SPLIT][k].mean(), 3), m2=round(z[z.t >= SPLIT][k].mean(), 3),
                      peor_semana=round(r.min(), 2), mejor_semana=round(r.max(), 2), caida_max=round(ddn, 2))
            res[f"{scope} | {nm}"] = st; print(f"  {nm:36s} {st}")
    json.dump(res, open("results/addon_options.json", "w"), indent=1, ensure_ascii=False, default=float)


if __name__ == "__main__":
    main()
