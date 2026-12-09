"""Billetera 2 — Fase 1 (decisión del 9 dic 2026): TENDENCIA US500 + MANTENER BTC, cuenta real sin swaps.
Saldos iniciales: $500, $1,000, $1,500.  Mitad del capital en cada pata.
- TENDENCIA US500: comprado solo si el último cierre semanal (viernes) está sobre su media de 10 semanas; si no, fuera.
- MANTENER BTC: siempre comprado.
Exposición = valor de la posición / saldo de la pata.  Lote en pasos de 0.01 (si pide menos de 0.01, se usa 0.01 y se reporta
el apalancamiento real).  Se ajusta el lote el 1 de cada mes, al cambiar la señal y al cambiar el freno.  Spread al entrar/salir/ajustar.
Variantes:
  FIJO 1x          exposición 1x siempre.
  ESCALERA         la exposición sube con el saldo: < $1,000 0.6x · $1,000-2,500 0.8x · $2,500-5,000 1.0x · >= $5,000 1.2x.
  ESCALERA+FRENO   igual, y FRENO = exposición a la mitad cuando hay 2 meses seguidos en pérdida o la caída desde el máximo
                   llega al 10 %; con freno, una pata cuyo lote mínimo sea 1.5 veces lo pedido queda fuera.  Se quita el freno solo con
                   crecimiento persistente: saldo 10 % sobre el punto más bajo del freno Y 2 meses seguidos en ganancia.
Repartos: 50/50, 75 % US500 / 25 % BTC, y solo US500 (referencia).
Historia: ene 2024 (inicio de los datos de BTC) a dic 2026, y además arranques en cada mes (12 meses hacia adelante) para ver
la mediana, el 10 % peor y el 10 % mejor.  Resultados en $ y pips (operaciones de tendencia US500).
    python -m fibfvg.fase1 -> results/fase1.json"""
import json
import numpy as np, pandas as pd
from .config import SYMBOLS
from .pips import PIP
from .second_return import daily

STARTS = (500, 1000, 1500)
LADDER = ((1000, 0.6), (2500, 0.8), (5000, 1.0), (1e18, 1.2))


def data():
    b = daily("BTCUSD"); u = daily("US500")
    idx = b.index
    uc = u.Close.reindex(idx).ffill()
    wk = u.Close.resample("W-FRI").last(); sma = wk.rolling(10).mean()
    sig = (wk > sma).astype(float).where(sma.notna(), 0.0).reindex(idx, method="ffill").shift(1).fillna(0)
    df = pd.DataFrame(dict(btc=b.Close, us=uc, sig=sig)).dropna()
    return df


def run(df, cap, mode, w_us=0.5):
    cs = {"us": SYMBOLS["US500"].contract, "btc": SYMBOLS["BTCUSD"].contract}; sp = {"us": SYMBOLS["US500"].spread, "btc": SYMBOLS["BTCUSD"].spread}
    eq = float(cap); lots = {"us": 0.0, "btc": 0.0}; peak = eq; brake = False; low = eq; W = {"us": w_us, "btc": 1 - w_us}
    mstart = eq; mres = []; curve = []; levs = []; brake_days = 0; us_trades = []; us_entry = None
    P = df[["us", "btc"]].values; S = df.sig.values; T = df.index
    for i in range(len(T)):
        if i:
            for k, j in (("us", 0), ("btc", 1)): eq += lots[k] * cs[k] * (P[i, j] - P[i-1, j])
        newm = i == 0 or T[i].month != T[i-1].month
        if newm and i:
            mres.append(eq - mstart); mstart = eq
            if mode == "ESCALERA+FRENO":
                two_loss = len(mres) >= 2 and mres[-1] < 0 and mres[-2] < 0
                two_win = len(mres) >= 2 and mres[-1] > 0 and mres[-2] > 0
                if not brake and two_loss: brake = True; low = eq
                elif brake and two_win and eq >= 1.10 * low: brake = False; peak = eq
        peak = max(peak, eq)
        if mode == "ESCALERA+FRENO" and not brake and eq <= 0.9 * peak: brake = True; low = eq
        if brake: low = min(low, eq)
        if eq <= 0: curve.append(0.0); break
        x = 1.0 if mode == "FIJO 1x" else next(l for lim, l in LADDER if eq < lim)
        if brake: x *= 0.5; brake_days += 1
        want = {"us": S[i] > 0, "btc": True}
        for k, j in (("us", 0), ("btc", 1)):
            tgt = 0.0
            if want[k] and W[k] > 0:
                raw = eq * W[k] * x / (P[i, j] * cs[k])
                tgt = max(0.01, np.floor(raw / 0.01) * 0.01)
                if brake and raw < 0.01 / 1.5: tgt = 0.0          # con freno: si el lote mínimo es 1.5 veces lo pedido, la pata queda fuera
            if tgt != lots[k] and (newm or (tgt == 0) != (lots[k] == 0) or abs(tgt - lots[k]) >= 0.5 * max(lots[k], 0.01)):
                eq -= abs(tgt - lots[k]) * cs[k] * sp[k] / 2
                if k == "us":
                    if lots[k] == 0 and tgt > 0: us_entry = P[i, j]
                    if lots[k] > 0 and tgt == 0 and us_entry: us_trades.append((P[i, j] - us_entry) / PIP["US500"]); us_entry = None
                lots[k] = tgt
            if lots[k]: levs.append(lots[k] * cs[k] * P[i, j] / (eq * W[k]))
        curve.append(eq)
    c = pd.Series(curve, index=T[:len(curve)])
    dd = float(((c.cummax() - c) / c.cummax()).max() * 100)
    mo = c.resample("MS").last(); mret = mo.pct_change().dropna() * 100
    return c, dict(final=round(float(c.iloc[-1])), ganancia_pct=round((c.iloc[-1] / cap - 1) * 100, 1), caida_max_pct=round(dd, 1),
                   peor_mes_pct=round(float(mret.min()), 1), mejor_mes_pct=round(float(mret.max()), 1), meses_en_perdida_pct=round(float((mret < 0).mean() * 100)),
                   dias_con_freno_pct=round(brake_days / len(c) * 100), apalancamiento_btc_inicial=round(levs[0] if levs else 0, 2),
                   apalancamiento_max=round(max(levs), 2) if levs else 0,
                   us500_operaciones=len(us_trades), us500_pips_media=round(float(np.mean(us_trades)), 1) if us_trades else None,
                   us500_pips_total=round(float(np.sum(us_trades))) if us_trades else None,
                   por_año={str(y): round(float(v)) for y, v in c.resample("YE").last().items()})


def main():
    df = data(); res = {}
    for cap in STARTS:
      for w_us, wn in ((0.5, "50/50"), (0.75, "75 US500/25 BTC"), (1.0, "solo US500")):
        for mode in ("FIJO 1x", "ESCALERA", "ESCALERA+FRENO"):
            c, out = run(df, cap, mode, w_us)
            # arranques en cada mes, 12 meses adelante
            fins, dds = [], []
            for m in pd.date_range(df.index[0], df.index[-1] - pd.DateOffset(months=12), freq="MS"):
                sub = df[(df.index >= m) & (df.index < m + pd.DateOffset(months=12))]
                cc, _ = run(sub, cap, mode, w_us); fins.append(cc.iloc[-1]); dds.append(((cc.cummax() - cc) / cc.cummax()).max() * 100)
            fins = np.array(fins)
            out["12_meses"] = dict(arranques=len(fins), mediana=round(float(np.median(fins))), p10=round(float(np.percentile(fins, 10))),
                                   p90=round(float(np.percentile(fins, 90))), peor=round(float(fins.min())), en_perdida_pct=round(float((fins < cap).mean() * 100)),
                                   caida_max_mediana_pct=round(float(np.median(dds)), 1), caida_max_peor_pct=round(float(np.max(dds)), 1))
            res[f"${cap:,} | {wn} | {mode}"] = out
            print(f"${cap:,} | {wn:16s} | {mode:15s} final {out['final']} caída {out['caida_max_pct']} freno {out['dias_con_freno_pct']}% apal.max {out['apalancamiento_max']} | 12m {out['12_meses']}")
    json.dump(res, open("results/fase1.json", "w"), indent=1, ensure_ascii=False, default=float)


if __name__ == "__main__" and __import__("sys").argv[-1] != "bot":
    main()


# ---------------------------------------------------------------------------------------------------------------------
# Un solo bot que cambia de mercado según crece la cuenta (pedido del 9 dic 2026).
# Orden de entrada: US500 (tendencia semanal) -> BTC (mantener) -> oro (mantener).  Un mercado entra cuando 0.01 lote cabe
# en su parte del saldo sin pasar de 1x (parte = saldo / mercados activos); sale si el lote mínimo pasa de 1.5x.
# Escalera de exposición y freno iguales a ESCALERA+FRENO.  Sin swaps (cuenta real).
ORDER = (("US500", "tendencia"), ("BTCUSD", "mantener"), ("XAUUSD", "mantener"))


def data_bot():
    b = daily("BTCUSD"); idx = b.index; out = {}
    for s, _ in ORDER:
        x = daily(s); out[s] = x.Close.reindex(idx).ffill()
    u = daily("US500").Close; wk = u.resample("W-FRI").last(); sma = wk.rolling(10).mean()
    out["sig"] = (wk > sma).astype(float).where(sma.notna(), 0.0).reindex(idx, method="ffill").shift(1).fillna(0)
    return pd.DataFrame(out).dropna()


def run_bot(df, cap, brake_on=True, ladder_on=True):
    syms = [s for s, _ in ORDER]; cs = {s: SYMBOLS[s].contract for s in syms}; sp = {s: SYMBOLS[s].spread for s in syms}
    eq = float(cap); lots = dict.fromkeys(syms, 0.0); active = {"US500"}; peak = low = eq; brake = False; mstart = eq; mres = []
    curve, log, bdays = [], [], 0; P = df[syms].values; S = df.sig.values; T = df.index
    for i in range(len(T)):
        if i:
            for j, s in enumerate(syms): eq += lots[s] * cs[s] * (P[i, j] - P[i-1, j])
        newm = i == 0 or T[i].month != T[i-1].month
        if newm and i:
            mres.append(eq - mstart); mstart = eq
            if brake_on:
                if not brake and len(mres) >= 2 and mres[-1] < 0 and mres[-2] < 0: brake = True; low = eq
                elif brake and len(mres) >= 2 and mres[-1] > 0 and mres[-2] > 0 and eq >= 1.10 * low: brake = False; peak = eq
        peak = max(peak, eq)
        if brake_on and not brake and eq <= 0.9 * peak: brake = True; low = eq
        if brake: low = min(low, eq); bdays += 1
        if eq <= 0: curve.append(0.0); break
        x = next(l for lim, l in LADDER if eq < lim) if ladder_on else 1.0
        if brake: x *= 0.5
        if newm:                                                     # revisar qué mercados caben (una vez al mes)
            for j, s in enumerate(syms):
                n_if = len(active | {s}); part = eq * x / n_if; mn = 0.01 * cs[s] * P[i, j]
                if s not in active and mn <= part and all(t in active for t in syms[:j]): active.add(s); log.append((str(T[i].date()), "entra " + s, round(eq)))
                elif s in active and s != "US500" and mn > 1.5 * eq * x / len(active): active.discard(s); log.append((str(T[i].date()), "sale " + s, round(eq)))
        for j, (s, mode) in enumerate(ORDER):
            want = s in active and (mode == "mantener" or S[i] > 0)
            tgt = 0.0
            if want:
                raw = eq * x / len(active) / (P[i, j] * cs[s]); tgt = max(0.01, np.floor(raw / 0.01) * 0.01)
                if raw < 0.01 / 1.5: tgt = 0.0
            if tgt != lots[s] and (newm or (tgt == 0) != (lots[s] == 0)):
                eq -= abs(tgt - lots[s]) * cs[s] * sp[s] / 2; lots[s] = tgt
        curve.append(eq)
    c = pd.Series(curve, index=T[:len(curve)]); dd = float(((c.cummax() - c) / c.cummax()).max() * 100)
    return c, dict(final=round(float(c.iloc[-1])), ganancia_pct=round((c.iloc[-1] / cap - 1) * 100, 1), caida_max_pct=round(dd, 1),
                   dias_con_freno_pct=round(bdays / len(c) * 100), cambios_de_mercado=log,
                   por_año={str(y.year): round(float(v)) for y, v in c.resample("YE").last().items()})


def main_bot():
    df = data_bot(); res = {}
    for cap in STARTS:
        for name, br, ld in (("sin escalera ni freno", False, False), ("escalera + freno", True, True)):
            c, out = run_bot(df, cap, br, ld); fins, dds = [], []
            for m in pd.date_range(df.index[0], df.index[-1] - pd.DateOffset(months=12), freq="MS"):
                cc, _ = run_bot(df[(df.index >= m) & (df.index < m + pd.DateOffset(months=12))], cap, br, ld)
                fins.append(cc.iloc[-1]); dds.append(((cc.cummax() - cc) / cc.cummax()).max() * 100)
            fins = np.array(fins)
            out["12_meses"] = dict(arranques=len(fins), mediana=round(float(np.median(fins))), p10=round(float(np.percentile(fins, 10))),
                                   p90=round(float(np.percentile(fins, 90))), peor=round(float(fins.min())), en_perdida_pct=round(float((fins < cap).mean() * 100)),
                                   caida_max_peor_pct=round(float(np.max(dds)), 1))
            res[f"${cap:,} | bot por etapas | {name}"] = out; print(f"${cap:,} | {name}", out)
    old = json.load(open("results/fase1.json")); old["bot_por_etapas"] = res
    json.dump(old, open("results/fase1.json", "w"), indent=1, ensure_ascii=False, default=float)


if __name__ == "__main__" and __import__("sys").argv[-1] == "bot":
    main_bot()
