"""Datos para la plataforma interna (platform/index.html) desde los exports de MT5 de IC (data/ic/*_M15.csv).
Tiempo = hora de Nueva York escrita como si fuera UTC (el gráfico muestra hora NY).  D y W alineados como MT5
(servidor = NY + 7 h, el día empieza a las 17:00 NY).  M15 solo los últimos 120 días para que cargue rápido.
    python platform/build_data.py -> platform/data/{SYM}_{TF}.json  ([[t,o,h,l,c], ...])"""
import json, pathlib
import pandas as pd
SYMS = ("XAUUSD", "XAGUSD", "US500", "NAS100", "BTCUSD")
DIG = {"XAUUSD": 2, "XAGUSD": 3, "US500": 1, "NAS100": 1, "BTCUSD": 1}
OUT = pathlib.Path(__file__).parent / "data"
AGG = dict(Open="first", High="max", Low="min", Close="last")


def dump(df, path, dg):
    t = (df.index.tz_localize(None) - pd.Timestamp("1970-01-01")) // pd.Timedelta("1s")
    rows = [[int(a), round(o, dg), round(h, dg), round(l, dg), round(c, dg)] for a, o, h, l, c in
            zip(t, df.Open, df.High, df.Low, df.Close)]
    path.write_text(json.dumps(rows, separators=(",", ":")))
    return len(rows)


meta = {}
for s in SYMS:
    d = pd.read_csv(f"data/ic/{s}_M15.csv", index_col=0, parse_dates=True)
    ny = d.copy(); ny.index = ny.index.tz_convert("America/New_York").tz_localize(None)
    srv = ny.copy(); srv.index = srv.index + pd.Timedelta("7h")          # hora del servidor de MT5
    dg = DIG[s]; n = {}
    n["M15"] = dump(ny[ny.index >= ny.index[-1] - pd.Timedelta("120D")], OUT / f"{s}_M15.json", dg)
    n["H1"] = dump(ny.resample("1h").agg(AGG).dropna(), OUT / f"{s}_H1.json", dg)
    h4 = srv.resample("4h").agg(AGG).dropna(); h4.index = h4.index - pd.Timedelta("7h")
    n["H4"] = dump(h4, OUT / f"{s}_H4.json", dg)
    dd = srv.resample("1D").agg(AGG).dropna(); dd = dd[dd.index.dayofweek < 5] if s != "BTCUSD" else dd
    n["D"] = dump(dd, OUT / f"{s}_D.json", dg)
    w = srv.resample("W-SUN", label="left", closed="left").agg(AGG).dropna(); w.index = w.index + pd.Timedelta("1D")
    n["W"] = dump(w, OUT / f"{s}_W.json", dg)
    meta[s] = dict(barras=n, desde=str(ny.index[0]), hasta=str(ny.index[-1]), digitos=dg)
(OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
print(json.dumps(meta, indent=1))
