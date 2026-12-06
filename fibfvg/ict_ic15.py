"""Misma regla ICT (sesgo LuxAlgo 4h, MSS LuxAlgo en 15m, killzones TFO, entradas E1/E2/E3) con las velas reales de
IC Markets exportadas de MT5 (data/ic/, ~100,000 velas por archivo): M15 desde sep 2022 (oro, plata, S&P, Nasdaq) y ene 2024 (BTC);
y 1h -> 5m con M5 desde jul 2025.  Ventanas: todo (~4 años), 2 años, 1 año; mitades = mitad de cada ventana.
    python -m fibfvg.ict_ic15 -> results/ict_ic15.json"""
import json
import pandas as pd
from .ict_indicators import engine, stats, dol_prev_day, load

END = pd.Timestamp("2026-12-04", tz="UTC")
SYMS = ("XAUUSD", "XAGUSD", "US500", "NAS100", "BTCUSD")
OBJ = ["1R", "2R", "0.25 % (≈100 pips oro)", "0.5 % (≈200 pips oro)", "DOL"]


def main():
    sets = {}
    for tf, htf, bars in (("M15", "4h", 96), ("M5", "1h", 288)):
        tr = []
        for s in SYMS:
            o = engine(s, load(f"data/ic/{s}_{tf}.csv"), htf, True, bars, dol_prev_day)
            tr += o
        sets[f"{htf}->{tf}"] = pd.DataFrame(tr)
    out = {}
    for name, df in sets.items():
        span = (END - df.t.min()).days / 365.25
        for label, yrs in (("todo (%.1f años)" % span, None), ("2 años", 2), ("1 año", 1)):
            if yrs and yrs > span + 0.1:
                continue
            z = df if yrs is None else df[df.t >= END - pd.DateOffset(years=yrs)]
            print(f"\n##### {name} | {label}")
            for e in sorted(z.e.unique()):
                for o in OBJ:
                    y = z[(z.e == e) & (z.obj == o)]
                    if len(y) < 10:
                        continue
                    st = stats(y, END)
                    out[f"{name} | {label} | {e} | {o}"] = {k: float(v) for k, v in st.items()}
                    print(f"  {e:22s} {o:24s} n={st['n']:4d} R={st['R']:+.3f} t={st['t']:+.2f} gana={st['aciertos']:3d}% mitades {st['m1']:+.3f}/{st['m2']:+.3f} caída={st['caida_pct_075']:.1f}% {st['por_mes']}/mes")
            if yrs is None:
                for s in SYMS:
                    y = z[(z.sym == s) & (z.e == "E1 al cierre del MSS") & (z.obj == "2R")]
                    if len(y) >= 10:
                        st = stats(y, END); print(f"     · {s:7s} E1 2R  n={st['n']} R={st['R']:+.3f} t={st['t']:+.2f} mitades {st['m1']:+.3f}/{st['m2']:+.3f}")
    json.dump(out, open("results/ict_ic15.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
