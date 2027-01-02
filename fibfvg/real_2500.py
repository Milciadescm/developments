"""Cuenta real de $2,500 (11 dic 2026): Bot 24 h, CC-AMD y los dos juntos. Hipotético.

CC-AMD (fibfvg/amd.py + sesgo de fibfvg/amd_sesgo.py): a las 09:30 NY, si Londres tomó un solo lado de Asia y el precio sigue fuera de
Asia de ese lado, operar a favor si el sesgo semanal (semana vs media de 4) y el diario (media de 20) van en la misma dirección.
Stop en el medio de Asia, objetivo 2R, cierre 16:00. Costos: doble spread. Mercados: Nasdaq siempre; oro solo con la cuenta >= $5,000
(regla de cuentas pequeñas). Lote mínimo 0.01 real (fibfvg/v2_eval.step: si 0.01 arriesga más del tope, no opera).
Bot 24 h: operaciones V2 (BTC, S&P, Nasdaq, 08-18 NY) desde jul 2024, plan "5 % con freno" (el preset real).
Dos lecturas, en orden:
  1) Repetición histórica: la secuencia real de operaciones, mes a mes (jul 2024 - dic 2026).
  2) Monte Carlo: 10,000 años posibles remuestreando esas operaciones (Poisson por mes), 3 años.
    python -m fibfvg.real_2500 -> results/real_2500.json
"""
import json

import numpy as np
import pandas as pd

from . import amd as A
from .config import SYMBOLS
from .engines import net_r
from .pips import PIP
from .v2_eval import P3, PLANS, step, trades

START = 2_500
DESDE = pd.Timestamp("2024-07-01", tz=A.NY)


def amd_trades(sym):
    d = pd.read_csv(f"data/ic/{sym}_M15.csv", index_col=0, parse_dates=True); d.index = d.index.tz_convert(A.NY)
    d["m"] = d.index.hour * 60 + d.index.minute; d["dia"] = d.index.date
    day = d.groupby("dia").agg(O=("Open", "first"), C=("Close", "last"))
    di = pd.to_datetime(day.index); wper = di.to_period("W-FRI")
    wk = day.groupby(wper).agg(C=("C", "last"))
    sw4 = pd.Series(np.sign((wk.C.shift() - wk.C.rolling(4).mean().shift()).reindex(wper).values), index=day.index)
    sd = np.sign(day.C.shift() - day.C.rolling(20).mean().shift())
    g = {k: v for k, v in d.groupby("dia")}; dias = sorted(g); sp = SYMBOLS[sym].spread
    out = []
    for n in range(25, len(dias)):
        hoy, ayer = dias[n], dias[n - 1]; a = g[ayer][g[ayer].m >= 1200]; x = g[hoy]
        ln = x[(x.m >= 120) & (x.m < 300)]; ny = x[(x.m >= 570) & (x.m < 960)]
        if min(len(a), len(ln)) < 4 or len(ny) < 10: continue
        ah, al, lh, ll = a.High.max(), a.Low.min(), ln.High.max(), ln.Low.min()
        if (lh > ah) == (ll < al): continue
        lado = 1 if lh > ah else -1
        e = ny.Open.iloc[0]
        if al < e < ah or sw4[hoy] != lado or sd[hoy] != lado: continue
        stop = (ah + al) / 2
        t = A.trade(ny, e, stop, lado, 2 * sp, 2)
        if not t: continue
        out.append(dict(t=ny.index[0], sym=sym, R=t[0], mr=abs(e - stop) * SYMBOLS[sym].contract * 0.01,
                        pips=t[1] / PIP[sym], stop_pips=abs(e - stop) / PIP[sym], bot="CC-AMD"))
    return out


def bot24():
    return [dict(t=t.entry_time.tz_convert(A.NY), sym=t.symbol, R=net_r(t), mr=abs(t.entry - t.stop) * SYMBOLS[t.symbol].contract * 0.01,
                 pips=None, stop_pips=abs(t.entry - t.stop) / PIP[t.symbol], bot="Bot 24 h")
            for t in trades((8, 18)) if t.symbol in P3]


def riesgo(bot, b, s, amd_pct):
    return PLANS["5 % con freno"](b, s) if bot == "Bot 24 h" else amd_pct


def jugar(ops, amd_pct, start=START):
    b, s = start, dict(losses=0, peak=start)
    sb = dict(losses=0, peak=start)                       # freno del Bot 24 h con su propia racha
    for o in ops:
        if o["sym"] == "XAUUSD" and b < 5_000: continue
        st_ = sb if o["bot"] == "Bot 24 h" else s
        st_["peak"] = max(st_["peak"], b)
        b = step(b, o["R"], o["mr"], riesgo(o["bot"], b, st_, amd_pct), st_)
    return b


def historia(ops, amd_pct):
    ops = sorted([o for o in ops if o["t"] >= DESDE], key=lambda o: o["t"])
    b, s, sb = START, dict(losses=0, peak=START), dict(losses=0, peak=START)
    meses, peak, dd, n = {}, START, 0.0, 0
    for o in ops:
        if o["sym"] == "XAUUSD" and b < 5_000: continue
        st_ = sb if o["bot"] == "Bot 24 h" else s
        st_["peak"] = max(st_["peak"], b)
        nb = step(b, o["R"], o["mr"], riesgo(o["bot"], b, st_, amd_pct), st_)
        if nb != b: n += 1
        b = nb; peak = max(peak, b); dd = max(dd, 1 - b / peak)
        meses[o["t"].strftime("%Y-%m")] = round(b)
    return dict(meses=meses, final=round(b), operaciones=n, peor_caida_pct=round(100 * dd, 1))


def monte(ops, amd_pct, meses=36, n=10_000, seed=7):
    ops = [o for o in ops if o["t"] >= DESDE]
    span = (max(o["t"] for o in ops) - min(o["t"] for o in ops)).days / 30.44
    grupos = {}
    for o in ops: grupos.setdefault((o["bot"], o["sym"]), []).append(o)
    lam = {k: len(v) / span for k, v in grupos.items()}
    rng = np.random.default_rng(seed)
    B = np.zeros((n, meses + 1)); B[:, 0] = START
    for p in range(n):
        b, s, sb = START, dict(losses=0, peak=START), dict(losses=0, peak=START)
        for m in range(meses):
            mes = []
            for k, v in grupos.items():
                mes += [v[i] for i in rng.integers(len(v), size=rng.poisson(lam[k]))]
            rng.shuffle(mes)
            for o in mes:
                if o["sym"] == "XAUUSD" and b < 5_000: continue
                st_ = sb if o["bot"] == "Bot 24 h" else s
                st_["peak"] = max(st_["peak"], b)
                b = step(b, o["R"], o["mr"], riesgo(o["bot"], b, st_, amd_pct), st_)
            B[p, m + 1] = b
    dd = np.max(1 - B / np.maximum.accumulate(B, axis=1), axis=1) * 100
    hitos = {}
    for m in (3, 6, 12, 18, 24, 36):
        x = B[:, m]
        hitos[f"mes {m}"] = dict(peor_10=int(np.percentile(x, 10)), mediana=int(np.median(x)), mejor_10=int(np.percentile(x, 90)),
                                 pierde_pct=round(float((x < START).mean() * 100), 1))
    return dict(hitos=hitos, caida_mediana_pct=round(float(np.median(dd)), 1), caida_peor_5pct=round(float(np.percentile(dd, 95)), 1),
                llega_5000_pct=round(float((B.max(axis=1) >= 5_000).mean() * 100)), llega_10000_pct=round(float((B.max(axis=1) >= 10_000).mean() * 100)))


def main():
    amd = amd_trades("NAS100") + amd_trades("XAUUSD")
    b24 = bot24()
    escenarios = {
        "A. Bot 24 h (5 % con freno)": (b24, 0),
        "B. CC-AMD al 1 %": (amd, 0.01),
        "C. CC-AMD al 2 %": (amd, 0.02),
        "D. Bot 24 h + CC-AMD al 1 %": (b24 + amd, 0.01),
        "E. Bot 24 h + CC-AMD al 2 %": (b24 + amd, 0.02),
    }
    out = dict(inicio=START, nota="hipotético; backtest; nunca se suman pips de mercados distintos",
               amd_por_mercado={s: dict(n=len([o for o in amd if o["sym"] == s and o["t"] >= DESDE]),
                                        R=round(float(np.mean([o["R"] for o in amd if o["sym"] == s and o["t"] >= DESDE])), 3),
                                        stop_pips_mediana=round(float(np.median([o["stop_pips"] for o in amd if o["sym"] == s]))),
                                        riesgo_001_lote_mediana=round(float(np.median([o["mr"] for o in amd if o["sym"] == s])), 2))
                                for s in ("NAS100", "XAUUSD")})
    for k, (ops, pct) in escenarios.items():
        out[k] = dict(historia=historia(ops, pct), monte_carlo=monte(ops, pct))
        h = out[k]["historia"]; mc = out[k]["monte_carlo"]["hitos"]
        print(k, "| historia final", h["final"], "ops", h["operaciones"], "caída", h["peor_caida_pct"], "| MC mes 12", mc["mes 12"], "mes 36", mc["mes 36"])
    json.dump(out, open("results/real_2500.json", "w"), indent=1, ensure_ascii=False, default=str)
    print(out["amd_por_mercado"])


if __name__ == "__main__":
    main()
