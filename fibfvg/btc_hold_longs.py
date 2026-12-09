"""¿Qué pasa si el Bot 24 h en BTC MANTIENE todas las compras (largos) y cierra las ventas (cortos) como siempre?
Variantes para los largos de BTC (los cortos no cambian):
  A) actual: cierre normal (objetivo / stop / 24 h);
  B) mantener con stop: sin objetivo ni cierre de 24 h; sale solo si toca el stop; si no, abierto al último precio;
  C) mantener sin stop: abierto hasta hoy (último precio de los datos).
Swap: con 15 % anual del valor (fibfvg/swaps) y sin swap (si el broker confirma cuenta sin swap).
Dinero: R x $312 (5 % de $6,240, sin interés compuesto); exposición: largos abiertos a la vez y su valor vs la cuenta.
    python -m fibfvg.btc_hold_longs -> results/btc_hold_longs.json"""
import json
import numpy as np, pandas as pd
from .config import SYMBOLS
from .engines import net_r
from .v2_eval import trades
from .pips import PIP

SPLIT, RISK_USD, CUENTA, SWAP = pd.Timestamp("2025-08-19", tz="UTC"), 312.0, 6_240.0, 0.15


def main():
    px = pd.read_csv("data/ic/BTCUSD_M15.csv", index_col=0); px.index = pd.to_datetime(px.index, utc=True)
    lo, last_t, last = px["Low"], px.index[-1], float(px["Close"].iloc[-1])
    tr = sorted([t for t in trades((8, 18)) if t.symbol == "BTCUSD"], key=lambda t: t.entry_time)
    sp = SYMBOLS["BTCUSD"].spread
    out = {"ultimo_precio": last, "fecha": str(last_t), "variantes": {}}
    for var in ("A actual", "B mantener largos con stop", "C mantener largos sin stop"):
        for swap in (True, False):
            rows = []
            for t in tr:
                risk = abs(t.entry - t.stop)
                if t.direction < 0 or var.startswith("A"):
                    r = net_r(t); xt = t.exit_time; xp = None; abierto = False
                else:
                    abierto = True; xt, xp = last_t, last
                    if var.startswith("B"):
                        hit = lo[(lo.index > t.entry_time) & (lo <= t.stop)]
                        if len(hit): xt, xp, abierto = hit.index[0], t.stop, False
                    r = (xp - t.entry) / risk - sp / risk
                dias = (xt - t.entry_time).total_seconds() / 86400
                if swap and dias > 1: r -= SWAP * dias / 365 * t.entry / risk
                rows.append(dict(entrada=str(t.entry_time)[:10], dir=t.direction, R=r, dias=dias, abierto=abierto, t0=t.entry_time, t1=xt,
                                 valor=RISK_USD / risk * t.entry, pips=r * risk / PIP["BTCUSD"]))
            z = pd.DataFrame(rows); R = z.R.values
            h1, h2 = z[z.t0 < SPLIT].R, z[z.t0 >= SPLIT].R
            ev = sorted([(a, 1, v) for a, v in zip(z.t0, z.valor)] + [(b, -1, v) for b, v in zip(z.t1, z.valor)], key=lambda x: (x[0], x[1]))
            n = mx = val = mxv = 0
            for _, d, v in ev: n += d; val += d * v; mx = max(mx, n); mxv = max(mxv, val)
            key = f"{var} | {'con swap 15 %' if swap else 'sin swap'}"
            out["variantes"][key] = dict(operaciones=len(z), largos=int((z.dir > 0).sum()), largos_abiertos_hoy=int(z.abierto.sum()),
                                         R_media=round(float(R.mean()), 3), R_total=round(float(R.sum()), 1),
                                         t=round(float(R.mean() / (R.std(ddof=1) / np.sqrt(len(R)))), 2),
                                         mitad1=round(float(h1.mean()), 3), mitad2=round(float(h2.mean()), 3),
                                         dolares_a_312_por_R=round(float(R.sum() * RISK_USD)), pips_total=round(float(z.pips.sum())),
                                         largos_R_media=round(float(z[z.dir > 0].R.mean()), 3), cortos_R_media=round(float(z[z.dir < 0].R.mean()), 3) if (z.dir < 0).any() else None,
                                         max_abiertas_a_la_vez=mx, max_valor_abierto=round(mxv), apalancamiento_max=round(mxv / CUENTA, 1))
            print(key, out["variantes"][key])
    json.dump(out, open("results/btc_hold_longs.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
