"""BTC 2016-2026 (datos diarios largos, data/long/BTCUSD.json): ¿mantener compras sirve con la historia completa?
1) Comprar y mantener al contado desde el 1 de enero de cada año 2016-2025 hasta el último dato: múltiplo, % anual y peor caída.
2) Bot de posiciones (mismas entradas que el bot de oro: tendencia semanal + mensual a favor) en BTC desde 2016,
   salidas: P2 chandelier (actual), P1 run20, P3 monthly, Y1 year (120 días), y H "mantener" (sin salida, abierto al último precio).
   Con swap 15 % anual y sin swap.  Compras y ventas por separado.  Mitades: antes / después del 1 jun 2021 y regla 2025-08-19.
    python -m fibfvg.btc_largo -> results/btc_largo.json"""
import copy, json
import numpy as np, pandas as pd
from . import plans
from .engines import net_r
from .plans import position_engine
from .swaps import with_swaps
from .longhold import load_long
from .pips import PIP

plans.POS_MODES["Y1 year"] = dict(tp1=False, tp2=False, trail="d120", be_at=1.0, time_stop=None)
plans.POS_MODES["H mantener"] = dict(tp1=False, tp2=False, trail="d120", be_at=None, time_stop=None)  # se sustituye la salida abajo


def stats(R, t0, split):
    R = np.asarray(R); t0 = pd.DatetimeIndex(t0)
    m = lambda x: round(float(np.mean(x)), 3) if len(x) else None
    return dict(n=len(R), R_media=m(R), R_total=round(float(R.sum()), 1), t=round(float(R.mean() / (R.std(ddof=1) / np.sqrt(len(R)))), 2) if len(R) > 2 else None,
                gana_pct=round(float((R > 0).mean() * 100)), mitad1=m(R[t0 < split]), mitad2=m(R[t0 >= split]),
                antes_2025_08_19=m(R[t0 < pd.Timestamp("2025-08-19", tz="UTC")]), despues=m(R[t0 >= pd.Timestamp("2025-08-19", tz="UTC")]))


def main():
    d = load_long("BTCUSD"); last_t, last = d.index[-1], float(d.Close.iloc[-1])
    out = dict(ultimo=dict(fecha=str(last_t)[:10], precio=round(last)), comprar_y_mantener={}, bot_posiciones={})
    for y in range(2016, 2026):
        s = d[d.index >= pd.Timestamp(f"{y}-01-01", tz="UTC")].Close
        yrs = (last_t - s.index[0]).days / 365.25
        out["comprar_y_mantener"][str(y)] = dict(precio_entrada=round(float(s.iloc[0])), multiplo=round(last / float(s.iloc[0]), 2),
                                                 anual_pct=round(((last / float(s.iloc[0])) ** (1 / yrs) - 1) * 100, 1),
                                                 peor_caida_pct=round(float((s / s.cummax() - 1).min() * 100), 1))
    split = pd.Timestamp("2021-06-01", tz="UTC")
    for mode in ("P2 chandelier", "P1 run20", "P3 monthly", "Y1 year", "H mantener"):
        raw = position_engine("BTCUSD", d, "Y1 year" if mode == "H mantener" else mode, start="2016-01-01")
        if mode == "H mantener":
            hold = []
            for t in raw:
                u = copy.copy(t); u.exits = [(last_t, last, 1.0)] if t.direction > 0 else t.exits; hold.append(u)
            raw = hold
        for swap in (True, False):
            tr = with_swaps(raw) if swap else raw
            for lado, sgn in (("compras", 1), ("ventas", -1)):
                z = [t for t in tr if t.direction == sgn]
                if not z: continue
                R = [net_r(t) for t in z]
                st = stats(R, [t.entry_time for t in z], split)
                st["pips_total"] = round(float(sum(r * abs(t.entry - t.stop) / PIP["BTCUSD"] for r, t in zip(R, z))))
                st["dias_medios"] = round(float(np.mean([(t.exit_time - t.entry_time).days for t in z])))
                out["bot_posiciones"][f"{mode} | {lado} | {'swap 15 %' if swap else 'sin swap'}"] = st
                print(mode, lado, "swap" if swap else "sin", st)
    json.dump(out, open("results/btc_largo.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(out["comprar_y_mantener"]))


if __name__ == "__main__":
    main()
