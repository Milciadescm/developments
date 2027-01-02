"""Bot definitivo para la cuenta real (Cueto & Co. Real – Live funds), 13 dic 2026. Hipotético (backtest).

Por qué la mezcla del 13 dic salió peor que el 11 dic: el preset real del Bot 24 h arriesgaba "5 % con freno"
(fibfvg/real_2500.py: 36 meses peor 10 % $3,960, mediana $10,977); la mezcla bajó el riesgo al 1 % para que la caída
fuera ~10 %. Aquí se vuelven a correr todos los escenarios en el mismo motor y se busca la versión que mejore a las dos.

Reglas tipo "si pasa esto, entonces aquello" (todas matemáticas, mismas para todos los mercados):
  1. Contexto: zona de la semana (precio vs la mitad del rango de la semana anterior): compra en discount / venta en premium
     = "a favor"; si no, "en contra".
  2. Estructura + disparo: Bot 24 h (Fibonacci 0.705 + FVG, BTC/S&P/Nasdaq), BSL BTC (barrido del alto H4 en premium + MSS M15),
     CC-AMD Nasdaq (Londres toma un lado de Asia, sesgo W + D); con saldo >= $5K se encienden oro: CC-AMD oro y la compra
     en el regreso al OB/RB/FVG H4 en discount (ORIoro).
  3. Riesgo: % base por estrategia; freno: tras 2 pérdidas seguidas la mitad; por debajo del 80 % del máximo, una quinta parte.
     Opcional: tamaño x1 a favor del contexto, x0.5 en contra.
  4. Lote real en pasos de 0.01 (fibfvg/v2_eval.step); si 0.01 lote arriesga más del tope, no opera.
Medición (jul 2024 - dic 2026): repetición histórica desde $2,500, las dos mitades (2025-08-19), t de los meses,
3,000 caminos Monte Carlo de 36 meses (peor 10 %, mediana, mejor 10 %, caída del 5 % peor).
    python -m fibfvg.ultimate_real -> results/ultimate_real.json
"""
import itertools
import json

import numpy as np
import pandas as pd

from . import vuelta
from .config import SYMBOLS
from .engines import net_r
from .mezcla2500 import FIN, INI, SPLIT, operaciones, ts
from .real_2500 import amd_trades
from .v2_eval import step, trades

START = 2_500
ORO = ("AMDoro", "ORIoro")


def semana_eq(sym):
    d = pd.read_csv(f"data/ic/{sym}_M15.csv", index_col=0, parse_dates=True)
    d.index = d.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=6)
    wk = d.resample("W-FRI").agg({"High": "max", "Low": "min"}).dropna()
    eq = ((wk.High + wk.Low) / 2).shift(1)
    eq.index = (eq.index - pd.Timedelta(days=4, hours=6))       # lunes 00:00 (+6 h) -> domingo 18:00 NY
    return eq.dropna()


def contexto_b24():
    """Para cada operación del Bot 24 h: 1 si va a favor de la zona semanal, 0 si en contra."""
    eqs = {s: semana_eq(s) for s in ("BTCUSD", "US500", "NAS100")}
    out = {}
    for t in trades((8, 18)):
        if t.symbol not in eqs: continue
        e = eqs[t.symbol]; tl = t.entry_time.tz_convert("America/New_York").tz_localize(None)
        i = e.index.searchsorted(tl, "right") - 1
        if i < 0: continue
        out[(ts(t.entry_time), t.symbol)] = int((t.direction == 1 and t.entry < e.iloc[i]) or (t.direction == -1 and t.entry > e.iloc[i]))
    return out


def todas():
    """(t, estrategia, R, riesgo de 0.01 lote en $, a favor 1/0)."""
    ops = []
    ctx = contexto_b24()
    for t in trades((8, 18)):
        if t.symbol in ("BTCUSD", "US500", "NAS100"):
            ops.append((ts(t.entry_time), "B24", net_r(t), abs(t.entry - t.stop) * SYMBOLS[t.symbol].contract * 0.01,
                        ctx.get((ts(t.entry_time), t.symbol), 1)))
    ops += [(o[0], o[1], o[2], o[3], 1) for o in operaciones() if o[1] != "B24"]
    ops += [(ts(o["t"]), "AMDoro", o["R"], o["mr"], 1) for o in amd_trades("XAUUSD")]
    v = vuelta.mercado("XAUUSD"); v = v[v.dr == 1]
    c = SYMBOLS["XAUUSD"].contract
    ops += [(ts(pd.Timestamp(t, tz="UTC")), "ORIoro", r, sp * 0.10 * c * 0.01, 1) for t, r, sp in zip(v.t, v.R1, v.stop1_pips)]
    return sorted([o for o in ops if INI <= o[0] < FIN], key=lambda o: o[0])


def riesgo(w, k, ctx, b, s, freno, ctxsize):
    f = w.get(k, 0) / 100
    if f == 0 or (k in ORO and b < 5_000): return 0.0
    if ctxsize and not ctx: f *= 0.5
    if freno:
        if b < 0.8 * s["peak"]: f *= 0.2
        elif s["losses"] >= 2: f *= 0.5
    return f


def jugar(ops, cfg, start=START):
    w, fr, cs = cfg
    b, s = start, dict(losses=0, peak=start)
    pk, dd, mes, n = start, 0.0, {}, 0
    for t, k, r, mr, cx in ops:
        f = riesgo(w, k, cx, b, s, fr, cs)
        if f == 0: continue
        s["peak"] = max(s["peak"], b)
        nb = step(b, r, mr, f, s)
        if nb != b: n += 1
        b = nb; pk = max(pk, b); dd = max(dd, 1 - b / pk)
        mes[t.strftime("%Y-%m")] = b
    return b, dd, mes, n


def tmeses(mes, start=START):
    v = pd.Series(mes).sort_index()
    rr = v.pct_change().fillna(v.iloc[0] / start - 1) if len(v) else pd.Series(dtype=float)
    return float(rr.mean() / rr.std() * np.sqrt(len(rr))) if len(rr) > 2 and rr.std() > 0 else 0.0


def monte(ops, cfg, meses=36, n=3000, seed=7):
    w, fr, cs = cfg
    anios = (FIN - INI).days / 365.25
    grupos = {}
    for o in ops:
        if w.get(o[1], 0) > 0: grupos.setdefault(o[1], []).append(o)
    lam = {k: len(v) / (anios * 12) for k, v in grupos.items()}
    rng = np.random.default_rng(seed)
    B = np.zeros((n, meses + 1)); B[:, 0] = START; dds = np.zeros(n)
    for p in range(n):
        b, s, pk, dd = START, dict(losses=0, peak=START), START, 0.0
        for m in range(meses):
            lote = []
            for k, v in grupos.items():
                lote += [v[i] for i in rng.integers(len(v), size=rng.poisson(lam[k]))]
            rng.shuffle(lote)
            for t, k, r, mr, cx in lote:
                f = riesgo(w, k, cx, b, s, fr, cs)
                if f == 0: continue
                s["peak"] = max(s["peak"], b)
                b = step(b, r, mr, f, s); pk = max(pk, b); dd = max(dd, 1 - b / pk)
            B[p, m + 1] = b
        dds[p] = dd
    h = {}
    for m in (12, 24, 36):
        x = B[:, m]
        h[f"mes {m}"] = dict(peor_10=int(np.percentile(x, 10)), mediana=int(np.median(x)), mejor_10=int(np.percentile(x, 90)),
                             pierde_pct=round(float((x < START).mean() * 100), 1))
    return dict(hitos=h, caida_95_pct=round(float(np.percentile(dds, 95)) * 100, 1),
                caida_mediana_pct=round(float(np.median(dds)) * 100, 1), toca_stop10_pct=round(float((dds >= 0.10).mean() * 100), 1))


def medir(ops, cfg, mc=True):
    anios = (FIN - INI).days / 365.25
    a1 = (SPLIT - INI).days / 365.25; a2 = (FIN - SPLIT).days / 365.25
    b, dd, mes, n = jugar(ops, cfg)
    b1 = jugar([o for o in ops if o[0] < SPLIT], cfg)[0]; b2 = jugar([o for o in ops if o[0] >= SPLIT], cfg)[0]
    out = dict(riesgos=cfg[0], freno=cfg[1], tamano_por_contexto=cfg[2], final=round(b), operaciones=n,
               anual_pct=round(100 * ((b / START) ** (1 / anios) - 1), 1), caida_pct=round(100 * dd, 1),
               mitad1_anual_pct=round(100 * ((b1 / START) ** (1 / a1) - 1), 1), mitad2_anual_pct=round(100 * ((b2 / START) ** (1 / a2) - 1), 1),
               t_meses=round(tmeses(mes), 2))
    if mc: out["monte_carlo"] = monte(ops, cfg)
    return out


def estudio_contexto(ops):
    """¿Las operaciones del Bot 24 h a favor de la zona semanal rinden más? (R por operación, t, mitades)."""
    out = {}
    for nom, c in (("a favor", 1), ("en contra", 0)):
        r = np.array([o[2] for o in ops if o[1] == "B24" and o[4] == c])
        r1 = np.array([o[2] for o in ops if o[1] == "B24" and o[4] == c and o[0] < SPLIT])
        r2 = np.array([o[2] for o in ops if o[1] == "B24" and o[4] == c and o[0] >= SPLIT])
        out[nom] = dict(n=len(r), R=round(float(r.mean()), 3), t=round(float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))), 2),
                        aciertos_pct=round(float((r > 0).mean() * 100), 1), mitad1_R=round(float(r1.mean()), 3), mitad2_R=round(float(r2.mean()), 3))
    return out


def main():
    ops = todas()
    out = dict(nota="hipotético; backtest jul 2024 - dic 2026; lotes reales desde $2,500",
               operaciones_por_estrategia={k: dict(n=sum(1 for o in ops if o[1] == k),
                                                   R=round(float(np.mean([o[2] for o in ops if o[1] == k])), 3))
                                           for k in ("B24", "BSLbtc", "AMDnas", "AMDoro", "ORIoro")},
               contexto_semanal_b24=estudio_contexto(ops))
    print(json.dumps(out, indent=1))
    ref = {
        "11 dic: Bot 24 h 5 % con freno (preset real anterior)": (dict(B24=5.0), True, False),
        "13 dic: mezcla B24 1 % + BSL 1.5 %": (dict(B24=1.0, BSLbtc=1.5), False, False),
    }
    out["referencias"] = {k: medir(ops, c) for k, c in ref.items()}
    for k, v in out["referencias"].items(): print(k, json.dumps(v))
    filas = []
    for b24, bsl, amd, oro, fr, cs in itertools.product((2, 3, 4, 5, 6), (0, 1.5, 3, 4.5), (0, 0.5, 1), ("no", "si"), (True, False), (False, True)):
        w = dict(B24=b24, BSLbtc=bsl, AMDnas=amd)
        if oro == "si": w.update(ORIoro=1.0, AMDoro=0.5)
        filas.append(medir(ops, (w, fr, cs), mc=False))
    df = pd.DataFrame(filas)
    ok = df[(df.mitad1_anual_pct > 0) & (df.mitad2_anual_pct > 0) & (df.t_meses >= 2)]
    print("combinaciones", len(df), "pasan mitades + t", len(ok))
    cands = []
    for _, f in ok.sort_values("anual_pct", ascending=False).head(60).iterrows():
        if f.caida_pct > 30: continue
        cands.append(medir(ops, (f.riesgos, f.freno, f.tamano_por_contexto)))
        if len(cands) >= 24: break
    A = out["referencias"]["11 dic: Bot 24 h 5 % con freno (preset real anterior)"]["monte_carlo"]
    def gana(c):
        m = c["monte_carlo"]
        return (m["hitos"]["mes 36"]["peor_10"] >= A["hitos"]["mes 36"]["peor_10"] and m["hitos"]["mes 36"]["mediana"] >= A["hitos"]["mes 36"]["mediana"]
                and m["caida_95_pct"] <= A["caida_95_pct"])
    mejores = sorted([c for c in cands if gana(c)], key=lambda c: -c["monte_carlo"]["hitos"]["mes 36"]["peor_10"])
    out["candidatas"] = cands
    out["superan_al_11_dic"] = mejores[:6]
    for c in mejores[:6]: print("GANA", json.dumps(c))
    json.dump(out, open("results/ultimate_real.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
