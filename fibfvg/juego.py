"""Pedido del 9 dic 2026: teoría de juegos para la Billetera 2 (cuenta real, empieza con $500 en US500, luego oro).
Jugamos contra el mercado ("la naturaleza").  Nuestras jugadas:
  MANTENER <m>:  comprar y mantener, sin swaps (cuenta sin cargo por noche), apalancamiento 1x revisado cada mes.
  TENDENCIA <m>: comprado solo cuando el cierre semanal está sobre la media de 10 semanas; si no, fuera.  Sin swaps, 1x.
  BOT V2 $500:   el bot Prop24 V2 en cuenta real de $500 (BTC, S&P, Nasdaq), 5 % con freno (results/real500.json).
Lote mínimo 0.01: si 1x pide menos de 0.01, se usa 0.01 y el apalancamiento real sube (se reporta).
Escenarios de la naturaleza (6 meses, desde el historial sep 2022 - dic 2026, ventanas que empiezan cada mes):
  peor, 25 %, mediana, 75 %, mejor, y CRISIS (caída de tipo histórico aplicada al apalancamiento:
  US500 -25 % (2022), oro -30 % (2011-2015 fue -45 %), plata -45 %, BTC -65 % (2022 fue -77 %)).
Criterios: maximin (el mejor peor caso), valor esperado (media), y mínimo arrepentimiento (minimax regret).
Advertencia: los datos empiezan en sep 2022, años de subida fuerte en oro, BTC y acciones.
    python -m fibfvg.juego -> results/juego.json"""
import json
import numpy as np, pandas as pd
from .config import SYMBOLS
from .second_return import daily

MKTS = ("US500", "XAUUSD", "XAGUSD", "BTCUSD"); START = 500.0
CRISIS = {"US500": 0.25, "XAUUSD": 0.30, "XAGUSD": 0.45, "BTCUSD": 0.65}


def sim(s, mode):
    x = daily(s); C, O = x.Close.values, x.Open.values; T = x.index; sp = SYMBOLS[s].spread; cs = SYMBOLS[s].contract
    wk = x.Close.resample("W-FRI").last(); sma = wk.rolling(10).mean(); sig = (wk > sma).astype(float).where(sma.notna(), 0.0)
    on = sig.reindex(T, method="ffill").shift(1).fillna(0).values if mode == "TENDENCIA" else np.ones(len(T))   # se conoce el viernes, opera desde el lunes
    eq = START; lots = 0.0; curve = []; levs = []
    for i in range(len(T)):
        if i > 0: eq += lots * cs * (C[i] - C[i-1])
        want = on[i] > 0
        newmonth = i == 0 or T[i].month != T[i-1].month
        if want and (lots == 0 or newmonth) and eq > 0:
            tgt = max(0.01, np.floor(eq / (C[i] * cs) / 0.01) * 0.01)
            if tgt != lots: eq -= abs(tgt - lots) * cs * sp / 2; lots = tgt
            levs.append(lots * cs * C[i] / eq)
        if not want and lots: eq -= lots * cs * sp / 2; lots = 0.0
        if eq <= 0: eq = 0; lots = 0; curve.append(0); break
        curve.append(eq)
    c = pd.Series(curve, index=T[:len(curve)]); m = c.resample("MS").first()
    six = (m.shift(-6) / m - 1).dropna() * 100
    dd = float(((c.cummax() - c) / c.cummax()).max() * 100)
    lev0 = levs[0] if levs else 0
    return dict(final=round(float(c.iloc[-1])), max_caida_pct=round(dd, 1), apalancamiento_inicial=round(lev0, 2),
                apalancamiento_max=round(max(levs), 2) if levs else 0, tiempo_dentro_pct=round(float(on.mean() * 100)),
                seis_meses=dict(peor=round(six.min(), 1), p25=round(six.quantile(.25), 1), mediana=round(six.median(), 1), p75=round(six.quantile(.75), 1),
                                mejor=round(six.max(), 1), media=round(six.mean(), 1)),
                crisis=round(-CRISIS[s] * lev0 * 100 * (1 if mode == "MANTENER" else 0.4), 1))   # tendencia: sale tras ~40 % de la caída (supuesto)


def main():
    res = {}
    for s in MKTS:
        for mode in ("MANTENER", "TENDENCIA"): res[f"{mode} {s}"] = sim(s, mode)
    b = json.load(open("results/real500.json"))["5 % con freno"]; m6 = b["meses"][5]
    res["BOT V2 $500"] = dict(max_caida_pct=b["caida_max_mediana_pct"],
                              seis_meses=dict(peor=round((m6["saldo_p10"] / 500 - 1) * 100, 1), p25=round((m6["saldo_p10"] / 500 - 1) * 100, 1),
                                              mediana=round((m6["saldo_mediana"] / 500 - 1) * 100, 1), p75=round((m6["saldo_p90"] / 500 - 1) * 100, 1),
                                              mejor=round((m6["saldo_p90"] / 500 - 1) * 100, 1), media=round((m6["saldo_mediana"] / 500 - 1) * 100, 1)),
                              nota="el bot solo tiene 10 % peor / mediana / 10 % mejor (10,000 caminos): peor y 25 % = 10 % peor; 75 % y mejor = 10 % mejor",
                              crisis=-b["caida_max_p95_pct"])
    # matriz de pagos: % en 6 meses por escenario
    cols = ["peor", "p25", "mediana", "p75", "mejor", "crisis"]
    M = pd.DataFrame({k: [v["seis_meses"][c] if c != "crisis" else v["crisis"] for c in cols] for k, v in res.items()}, index=cols).T
    regret = (M.max(axis=0) - M).max(axis=1)
    dec = pd.DataFrame(dict(peor_caso=M.min(axis=1), media=M[["peor", "p25", "mediana", "p75", "mejor"]].mean(axis=1), arrepentimiento_max=regret))
    res["matriz_6_meses_pct"] = M.to_dict(orient="index"); res["decision"] = dict(
        maximin=dec.peor_caso.idxmax(), valor_esperado=dec.media.idxmax(), minimo_arrepentimiento=dec.arrepentimiento_max.idxmin(), tabla=dec.round(1).to_dict(orient="index"))
    json.dump(res, open("results/juego.json", "w"), indent=1, ensure_ascii=False, default=float)
    pd.set_option("display.width", 200)
    for k, v in res.items():
        if k in ("matriz_6_meses_pct", "decision"): continue
        print(k, {a: b for a, b in v.items() if a != "seis_meses"})
    print(M.round(1)); print(dec.round(1)); print({k: v for k, v in res["decision"].items() if k != "tabla"})


if __name__ == "__main__":
    main()
