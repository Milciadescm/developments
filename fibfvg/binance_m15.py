"""Descarga velas M15 de Binance (data-api.binance.vision) a data/binance/{SYM}_M15.csv (UTC). python -m fibfvg.binance_m15 ETHUSDT ..."""
import sys, time, json, urllib.request
import pandas as pd

URL = "https://data-api.binance.vision/api/v3/klines?symbol={s}&interval=15m&startTime={t}&limit=1000"


def bajar(sym, desde="2024-01-01"):
    t = int(pd.Timestamp(desde, tz="UTC").value // 10**6); filas = []
    while True:
        with urllib.request.urlopen(URL.format(s=sym, t=t), timeout=30) as r:
            k = json.load(r)
        if not k: break
        filas += k; t = k[-1][0] + 1
        if len(k) < 1000: break
        time.sleep(0.05)
    d = pd.DataFrame([r[:6] for r in filas], columns=["t", "Open", "High", "Low", "Close", "Volume"]).astype(float)
    d.index = pd.to_datetime(d.t, unit="ms", utc=True); d = d.drop(columns="t")
    d.to_csv(f"data/binance/{sym}_M15.csv"); return d


if __name__ == "__main__":
    for s in sys.argv[1:] or ["BTCUSDT", "ETHUSDT", "BNBUSDT"]:
        d = bajar(s); print(s, len(d), d.index[0], d.index[-1])
