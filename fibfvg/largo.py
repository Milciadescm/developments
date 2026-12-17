"""Historia más larga posible para los motores existentes (16 dic 2026). Hipotético.

armar(carpeta): crea <carpeta>/data con la misma estructura que data/ (enlaces), pero con series más largas:
  * BTC: velas de 15 min de Binance desde ago 2017 (data/largo/BTCUSDT_M15.csv, fibfvg/descarga_btc_largo.py) ->
    data/binance/BTCUSDT_M15.csv, data/BTCUSD_H1.csv y data/BTCUSD_D1.csv (UTC).
  * S&P 500 y Nasdaq 100: velas de 15 min del broker IC desde sep 2022 -> H1 y diarias (día de 17:00 a 17:00 NY);
    antes de sep 2022 las diarias se completan con Yahoo (^GSPC, ^NDX desde 2005) solo para calentar sesgos y medias.
  * Nasdaq (16 dic 2026): si existe data/mt5/USTEC_H1.csv.gz (export MT5 de IC), H1 desde 2016 y diarias desde 2012.
ampliar(inicio): mueve las fechas de inicio fijas de los motores (levels, intraday24, gft, mezcla2500, ultimate_real).
"""
import os

import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGG = dict(Open="first", High="max", Low="min", Close="last")


def _enlazar(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.lexists(dst): os.remove(dst)
    os.symlink(src, dst)


def _diario_largo(sym_long, m15):
    from .longhold import load_long
    y = load_long(sym_long); y.index = y.index.tz_localize(None)
    x = m15.copy(); x.index = (x.index.tz_convert("America/New_York") + pd.Timedelta(hours=7)).tz_localize(None).normalize()
    d = x.groupby(level=0).agg(AGG); d = d[d.index.dayofweek < 5]
    y = y[y.index < d.index[0]]
    return pd.concat([y[["Open", "High", "Low", "Close"]], d])


def mt5_h1(nombre):
    """Export de MT5 (hora del servidor IC = NY + 7 h) -> velas en UTC. Antes de 2016 el export trae solo barras diarias."""
    f = os.path.join(REPO, "data/mt5", nombre)
    if not os.path.exists(f): return None
    x = pd.read_csv(f, sep="\t")
    x.index = pd.to_datetime(x["<DATE>"] + " " + x["<TIME>"]) - pd.Timedelta(hours=7)
    x.index = x.index.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").tz_convert("UTC")
    x = x[x.index.notna()].rename(columns=lambda c: c.strip("<>").title())[["Open", "High", "Low", "Close"]]
    return x[~x.index.duplicated()]


def armar(carpeta):
    dd = os.path.join(carpeta, "data")
    for sub in ("", "ic", "binance"):
        src = os.path.join(REPO, "data", sub)
        for f in os.listdir(src):
            if f.endswith(".csv"): _enlazar(os.path.join(src, f), os.path.join(dd, sub, f))
    _enlazar(os.path.join(REPO, "data", "long"), os.path.join(dd, "long")) if not os.path.lexists(os.path.join(dd, "long")) else None
    # BTC Binance
    b = pd.read_csv(os.path.join(REPO, "data/largo/BTCUSDT_M15.csv"), index_col=0, parse_dates=True)
    os.remove(os.path.join(dd, "binance/BTCUSDT_M15.csv")); b.to_csv(os.path.join(dd, "binance/BTCUSDT_M15.csv"))
    h = b.resample("1h").agg(AGG).dropna(); h.index.name = "Datetime"
    for f in ("BTCUSD_H1.csv", "BTCUSD_D1.csv"): os.remove(os.path.join(dd, f))
    h.to_csv(os.path.join(dd, "BTCUSD_H1.csv"))
    d = b.resample("1D").agg(AGG).dropna(); d.index = d.index.strftime("%Y-%m-%d"); d.index.name = "Date"
    d.to_csv(os.path.join(dd, "BTCUSD_D1.csv"))
    # índices IC
    for sym, fut, lg in (("US500", "US500F", "US500"), ("NAS100", "NAS100F", "NAS100")):
        m = pd.read_csv(os.path.join(REPO, f"data/ic/{sym}_M15.csv"), index_col=0, parse_dates=True)[["Open", "High", "Low", "Close"]]
        h = m.resample("1h").agg(AGG).dropna(); h.index.name = "Datetime"
        mt = 'USTEC' if sym == 'NAS100' else sym
        x = mt5_h1(f"{mt}_H1.csv.gz")
        if x is None: x = mt5_h1(f"{mt}_H4.csv.gz")    # sin H1: velas de 4 horas (aproximación; S&P 500, 16 dic 2026)
        if x is not None:  # 16 dic 2026: H1 de MT5 desde feb 2016 (diarias desde 2012) antes de las velas de 15 min
            xh = x[(x.index >= "2016-02-01") & (x.index < h.index[0])]
            h = pd.concat([xh, h]); h.index.name = "Datetime"
            m = pd.concat([x[x.index < m.index[0]], m[["Open", "High", "Low", "Close"]]])
        dl = _diario_largo(lg, m); dl.index = dl.index.strftime("%Y-%m-%d"); dl.index.name = "Date"
        for f in (f"{fut}_H1.csv", f"{fut}_D1.csv", f"{sym}_D1.csv"):
            if os.path.lexists(os.path.join(dd, f)): os.remove(os.path.join(dd, f))
        h.to_csv(os.path.join(dd, f"{fut}_H1.csv"))
        dl.to_csv(os.path.join(dd, f"{fut}_D1.csv")); dl.to_csv(os.path.join(dd, f"{sym}_D1.csv"))
    return carpeta


def ampliar(inicio="2018-01-01", fin="2026-12-15"):
    """Mueve las fechas fijas de los motores. Llamar después de os.chdir(carpeta)."""
    ini, fn = pd.Timestamp(inicio, tz="UTC"), pd.Timestamp(fin, tz="UTC")
    from . import gft, intraday24, levels, prop24
    from .config import SYMBOLS
    from .engines import load
    from .plans import position_engine
    levels.START = intraday24.START = gft.START = ini
    gft.NOW = fn

    def setups():
        out = []
        for s in SYMBOLS:
            d = load(f"data/{s}_D1.csv")
            out += [t for t in position_engine(s, d, "P2 chandelier", start=str(ini.date())) if t.engine == "position"]
        return out
    intraday24.setups = prop24.setups = setups
    from . import mezcla2500, ultimate_real
    mezcla2500.INI = ultimate_real.INI = ini
    mezcla2500.FIN = ultimate_real.FIN = fn
