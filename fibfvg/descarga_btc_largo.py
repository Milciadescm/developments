"""Descarga BTCUSDT 15 minutos de Binance (ago 2017 -> hoy) a data/largo/BTCUSDT_M15.csv (no se sube al repositorio)."""
import csv, json, time, urllib.request
import pandas as pd

URL = "https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=15m&startTime={}&limit=1000"


def main(out="data/largo/BTCUSDT_M15.csv"):
    t, filas = 1502928000000, []
    fin = int(pd.Timestamp.now(tz="UTC").timestamp() * 1000)
    while t < fin:
        for k in range(5):
            try:
                x = json.load(urllib.request.urlopen(URL.format(t), timeout=30)); break
            except Exception:
                time.sleep(2 * (k + 1))
        else:
            raise SystemExit(f"falló en {t}")
        if not x: break
        filas += [(str(pd.Timestamp(r[0], unit="ms", tz="UTC")), r[1], r[2], r[3], r[4], r[5]) for r in x]
        t = x[-1][0] + 900_000
    with open(out, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["t", "Open", "High", "Low", "Close", "Volume"]); w.writerows(filas)
    print(len(filas), filas[0][0], filas[-1][0])


if __name__ == "__main__":
    main()
