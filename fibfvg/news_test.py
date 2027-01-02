"""¿Ayuda evitar las noticias de alto impacto?  GoldMidnight (oro y plata) y Prop24 V2, jul 2024 - nov 2026.

Noticias (hora de Nueva York):
  NFP (empleo de EE.UU.) 08:30: primer viernes de cada mes, con las excepciones conocidas (10 ene 2025, 3 jul 2025);
       aproximación: oct-nov 2025 hubo retrasos por el cierre del gobierno y 2026 se asume primer viernes.
  FOMC (decisión de la Fed) 14:00: calendario publicado 2024-2026.
  CPI no se incluye: no hay fechas confiables para todo el período (pendiente con un calendario económico real).
Reglas probadas:
  (a) no abrir operaciones el día de la noticia
  (b) cerrar lo abierto justo antes de la noticia (al inicio de la vela de las 08:00 NY el día de NFP; 13:00 NY el día de FOMC)
GoldMidnight: regla del bot (sesgo + vela de ayer, salida 14:00 NY, stop + breakeven = 'X2').  V2: operaciones del backtest.
    python -m fibfvg.news_test -> results/news_test.json
"""
import json
from datetime import date, timedelta

import numpy as np
import pandas as pd

from .midnight import days_of, trade, SPLIT
from .config import SYMBOLS

NY = "America/New_York"


def nfp_days():
    out = set()
    d = date(2024, 7, 1)
    while d <= date(2026, 12, 31):
        f = d + timedelta(days=(4 - d.weekday()) % 7)
        out.add(f)
        d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    out -= {date(2025, 1, 3), date(2025, 7, 4)}
    out |= {date(2025, 1, 10), date(2025, 7, 3)}
    return out


FOMC = {date(2024, 7, 31), date(2024, 9, 18), date(2024, 11, 7), date(2024, 12, 18), date(2025, 1, 29), date(2025, 3, 19), date(2025, 5, 7),
        date(2025, 6, 18), date(2025, 7, 30), date(2025, 9, 17), date(2025, 10, 29), date(2025, 12, 10), date(2026, 1, 28), date(2026, 3, 18),
        date(2026, 4, 29), date(2026, 6, 17), date(2026, 7, 29), date(2026, 9, 16), date(2026, 10, 28), date(2026, 12, 9)}
NFP = nfp_days()


def st(r, h):
    r = np.asarray(r, float); h = np.asarray(h)
    return dict(n=len(r), R=round(float(r.mean()), 3), t=round(float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))), 2),
                mitad1=round(float(r[h == 1].mean()), 3), mitad2=round(float(r[h == 2].mean()), 3), suma_R=round(float(r.sum()), 1))


def midnight_trade_until(day, sym, stop_hour):
    """igual que trade(..., 'X2 stop + breakeven') pero sale al abrir la vela de stop_hour"""
    d = day["bias"] if day["bias"] == day["yest"] else 0
    if d == 0 or day["atr"] <= 0:
        return None
    bars = day["bars"]; e = bars[0][1]; r = 0.5 * day["atr"]; sp = SYMBOLS[sym].spread
    if r <= 3 * sp:
        return None
    stop = e - d * r; be = False; px = None
    for hr, O, H, L, C in bars:
        if hr >= stop_hour:
            px = O; break
        hi, lo = (H, L) if d == 1 else (-L, -H)
        if lo <= d * stop:
            px = stop; break
        if not be and (hi - d * e) / r >= 0.5:
            be = True; stop = e
    if px is None:
        px = bars[-1][4]
    return ((px - e) * d - sp) / r


def main():
    out = {}
    for s in ("XAUUSD", "XAGUSD"):
        days = days_of(s)
        rows = []
        for d in days:
            t = trade(d, s, "D5 bias+yesterday", "X2 stop + breakeven")
            if not t:
                continue
            dd = pd.Timestamp(d["date"]).date()
            news = dd in NFP or dd in FOMC
            early = midnight_trade_until(d, s, 8) if dd in NFP else t["R"]
            half = 1 if pd.Timestamp(d["date"]).tz_localize(None) < SPLIT.tz_localize(None) else 2
            rows.append(dict(R=t["R"], news=news, nfp=dd in NFP, early=early, half=half))
        df = pd.DataFrame(rows)
        out[s] = {"base": st(df.R, df.half), "solo días de noticia": st(df.R[df.news], df.half[df.news]),
                  "(a) sin operar días de noticia": st(df.R[~df.news], df.half[~df.news]),
                  "(b) cerrar antes de las 08:00 NY el día de NFP": st(df.early, df.half)}
        print(s, json.dumps(out[s], ensure_ascii=False))
    # V2
    from . import fractal24
    from .prop24 import build
    from .engines import net_r
    from .levels import load_sym
    fractal24.ENTRY_HOURS_NY = (8, 18)
    a, b = build(); fractal24.ENTRY_HOURS_NY = None
    tr = [t for t in a + b if t.symbol in ("BTCUSD", "US500", "NAS100")]
    h1 = {s: load_sym(s)[1] for s in ("BTCUSD", "US500", "NAS100")}
    rows = []
    for t in tr:
        r = net_r(t); e_ny = t.entry_time.tz_convert(NY); x_ny = t.exit_time.tz_convert(NY)
        news_entry = e_ny.date() in NFP or e_ny.date() in FOMC
        r_early = r
        for dd, hh in [(d0, 8) for d0 in NFP] + [(d0, 13) for d0 in FOMC]:
            cut = pd.Timestamp(dd, tz=NY) + pd.Timedelta(hours=hh)
            if e_ny < cut < x_ny:
                h = h1[t.symbol]; bar = h[h.index >= cut.tz_convert("UTC")]
                if len(bar):
                    px = bar.Open.iloc[0]; risk = abs(t.entry - t.stop)
                    r_early = (px - t.entry) * t.direction / risk - SYMBOLS[t.symbol].spread / risk
                break
        rows.append(dict(R=r, news=news_entry, early=r_early, half=1 if t.entry_time < pd.Timestamp("2025-08-19", tz="UTC") else 2))
    df = pd.DataFrame(rows)
    out["Prop24 V2"] = {"base": st(df.R, df.half), "solo entradas en día de noticia": st(df.R[df.news], df.half[df.news]) if df.news.sum() > 2 else dict(n=int(df.news.sum())),
                        "(a) sin entrar días de noticia": st(df.R[~df.news], df.half[~df.news]), "(b) cerrar antes de la noticia": st(df.early, df.half)}
    print("V2", json.dumps(out["Prop24 V2"], ensure_ascii=False))
    json.dump(out, open("results/news_test.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
