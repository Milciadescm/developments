"""Auditoría del canal de Telegram "ICT" (15 dic 2026). Hipotético.

Fuente: exportación HTML del canal que hizo el usuario (961 mensajes, 2 ene a 11 dic 2026). El archivo original no se guarda en el
repositorio; aquí solo quedan las señales que traen niveles (copiadas a mano, una por publicación).
Dos grupos:
  A. Señales con stop (2-8 ene 2026): "Buy Near X / Target 1-3 / Stoploss" (14; 12 con mercado que podemos medir).
  B. Análisis ICT (ago-dic 2026): barrido + MSS + "retroceso al FVG a-b" + objetivo de liquidez (sin stop).
Simulación (velas de 1 o 5 minutos):
  - Desde la hora de la publicación, orden límite en el borde cercano del FVG (A: en el precio de entrada), válida 24 h.
    Si el precio ya está dentro de la zona al publicarse, entra a mercado.
  - Stop: A = el stop publicado.  B = "FVG" (borde lejano del FVG) o "liq" (el nivel barrido / invalidación que da el texto;
    si no da ninguno, el borde lejano del FVG).
  - Objetivo: el primer objetivo publicado (TP1). Salida a las 72 h si no toca ninguno.
  - Costo: un spread (pares 1 pip, cruces JPY 2 pips, oro 0.35, plata 0.035, BTC 40).
Datos: oro, plata y BTC = IC M5 (data/ic); divisas = Dukascopy, velas de 1 minuto (BID), en caché en data/duka/ (no se sube).
Resultado en pips (1 pip: pares 0.0001, JPY 0.01, oro 0.10, plata 0.01, BTC 1) y en R de 100 pips (regla del 15 dic) y R real.
    python -m fibfvg.telegram_audit -> results/telegram_audit.json
"""
import json
import lzma
import os
import struct
import time
import urllib.error
import urllib.request
from datetime import timedelta

import numpy as np
import pandas as pd

# id, fecha local (GMT-4), mercado, dir, zona_lo, zona_hi, tp1, nivel_liq (barrido / invalidación; None = no dado)
B = [
    (791, "2026-08-25 06:43", "XAUUSD", 1, 4632, 4634, 4645, 4620),
    (797, "2026-09-01 05:06", "USDJPY", -1, 159.93, 160.00, 159.12, None),
    (798, "2026-09-02 02:58", "XAUUSD", 1, 4312, 4314, 4375, None),
    (801, "2026-09-03 07:16", "XAUUSD", 1, 4429, 4430, 4444, None),
    (803, "2026-09-04 04:21", "USDJPY", 1, 156.05, 156.20, 158.97, None),
    (804, "2026-09-07 03:38", "EURUSD", 1, 1.1612, 1.1613, 1.1641, None),
    (807, "2026-09-08 02:15", "XAUUSD", -1, 4428, 4432, 4386, 4440),
    (811, "2026-09-09 04:34", "USDCAD", 1, 1.37740, 1.37750, 1.37903, 1.37695),
    (813, "2026-09-10 02:39", "XAUUSD", 1, 4411, 4415, 4435, 4404),
    (816, "2026-09-14 03:46", "BTCUSD", 1, 77485, 77520, 78280, 77350),
    (819, "2026-09-16 02:50", "XAUUSD", 1, 4324, 4325, 4341, 4321),
    (822, "2026-09-17 05:05", "BTCUSD", 1, 75600, 75850, 79570, None),
    (827, "2026-09-23 02:13", "XAUUSD", -1, 4334, 4336, 4324, None),
    (829, "2026-09-24 03:32", "BTCUSD", 1, 84100, 84150, 85000, 83900),
    (830, "2026-09-25 04:05", "BTCUSD", 1, 83795, 83900, 84250, 83710),
    (836, "2026-09-29 03:24", "BTCUSD", 1, 83330, 83700, 84350, None),
    (839, "2026-09-30 03:37", "BTCUSD", 1, 83150, 83300, 84550, 82950),
    (841, "2026-10-02 04:10", "USDJPY", 1, 157.20, 157.45, 158.30, None),
    (843, "2026-10-05 03:14", "XAUUSD", 1, 4142, 4148, 4195, 4126),
    (847, "2026-10-07 06:30", "BTCUSD", 1, 83790, 83830, 84100, 83660),
    (852, "2026-10-12 02:44", "XAUUSD", -1, 4193, 4198, 4180, 4215),
    (856, "2026-10-13 04:52", "USDJPY", -1, 158.20, 158.40, 157.90, None),
    (861, "2026-10-16 07:01", "USDJPY", -1, 158.25, 158.50, 157.00, 158.80),
    (864, "2026-10-19 04:21", "XAUUSD", -1, 4180, 4183, 4170, 4190),
    (873, "2026-10-22 06:13", "XAUUSD", -1, 4091, 4093, 4080, 4102),
    (878, "2026-10-26 01:42", "XAUUSD", 1, 4002, 4006, 4020, 4002),
    (884, "2026-10-28 04:36", "GBPUSD", 1, 1.3288, 1.3290, 1.3300, 1.3288),
    (885, "2026-10-29 02:27", "XAUUSD", -1, 4048, 4054, 4013, 4068),
    (888, "2026-11-04 03:07", "USDCHF", 1, 0.81500, 0.81550, 0.82100, 0.81320),
    (892, "2026-11-06 02:15", "GBPCHF", -1, 1.09780, 1.09800, 1.09400, 1.09900),
    (895, "2026-11-09 05:45", "AUDUSD", 1, 0.68750, 0.68840, 0.70200, 0.68620),
    (897, "2026-11-12 04:02", "USDJPY", 1, 159.50, 159.60, 160.40, 159.50),
    (900, "2026-11-17 01:50", "GBPUSD", 1, 1.31770, 1.31870, 1.32250, 1.31770),
    (903, "2026-11-18 02:23", "GBPJPY", -1, 210.45, 210.55, 209.60, 210.65),
    (905, "2026-11-23 08:34", "EURJPY", -1, 174.70, 174.90, 173.75, 174.95),
    (907, "2026-11-24 02:43", "USDJPY", 1, 158.90, 159.00, 159.80, 158.80),
    (910, "2026-11-26 02:00", "XAGUSD", -1, 41.90, 42.00, 40.85, 42.20),
    (912, "2026-11-27 01:35", "GBPJPY", 1, 208.70, 208.80, 209.50, 208.60),
    (915, "2026-11-30 04:36", "USDJPY", 1, 159.50, 159.60, 160.20, 159.43),
    (918, "2026-12-02 02:01", "AUDUSD", 1, 0.66200, 0.66250, 0.66600, 0.66080),
    (921, "2026-12-04 01:57", "GBPJPY", -1, 208.50, 208.70, 207.50, 208.77),
    (923, "2026-12-07 02:13", "USDCHF", 1, 0.85300, 0.85320, 0.85450, 0.85300),
    (924, "2026-12-08 02:03", "GBPJPY", -1, 208.70, 208.80, 207.56, 209.00),
    (926, "2026-12-11 04:59", "GBPJPY", 1, 208.50, 208.60, 210.00, 208.35),
]
# 925 (USDJPY, 10 dic): venta con objetivo 161.750 por ENCIMA de la entrada 161.00-161.10 -> señal con error, no se puede medir.
# Grupo A: id, fecha, mercado, entrada_lo, entrada_hi, tp1, tp3, stop (todas compras)
A = [
    (12, "2026-01-02 04:05", "XAUUSD", 4382, 4383, 4386, 4392, 4378),
    (182, "2026-01-05 06:39", "BTCUSD", 92500, 92700, 93100, 94100, 92200),
    (183, "2026-01-05 07:00", "USDJPY", 156.45, 156.54, 156.70, 157.05, 156.38),
    (214, "2026-01-05 10:15", "XAUUSD", 4424, 4425, 4430, 4450, 4419),
    (238, "2026-01-06 02:21", "XAUUSD", 4452, 4453, 4456, 4470, 4448),
    (246, "2026-01-06 07:43", "XAUUSD", 4458, 4460, 4464, 4475, 4456),
    (262, "2026-01-06 10:11", "XAUUSD", 4470, 4471, 4475, 4490, 4467),
    (269, "2026-01-06 10:22", "XAUUSD", 4464, 4465, 4470, 4480, 4460),
    (294, "2026-01-07 01:02", "XAUUSD", 4464, 4465, 4470, 4480, 4460),
    (304, "2026-01-07 02:53", "XAUUSD", 4448, 4450, 4455, 4465, 4444),
    (318, "2026-01-07 08:26", "XAUUSD", 4445, 4447, 4451, 4461, 4442),
    (349, "2026-01-08 09:22", "XAUUSD", 4427, 4428, 4433, 4445, 4422),
    (356, "2026-01-08 11:15", "XAUUSD", 4444, 4445, 4450, 4460, 4440),
]
PIP = {"XAUUSD": 0.1, "XAGUSD": 0.01, "BTCUSD": 1.0}
SPREAD = {"XAUUSD": 0.35, "XAGUSD": 0.035, "BTCUSD": 40.0}
CACHE = "data/duka"


def pip(sym): return PIP.get(sym, 0.01 if sym.endswith("JPY") else 0.0001)
def spread(sym): return SPREAD.get(sym, 2 * pip(sym) if sym.endswith("JPY") and sym != "USDJPY" else pip(sym))


def duka_dia(sym, dia):
    os.makedirs(CACHE, exist_ok=True)
    f = f"{CACHE}/{sym}_{dia:%Y%m%d}.bi5"
    if not os.path.exists(f):
        url = f"https://datafeed.dukascopy.com/datafeed/{sym}/{dia.year}/{dia.month - 1:02d}/{dia.day:02d}/BID_candles_min_1.bi5"
        if dia.date() >= pd.Timestamp.now(tz="UTC").date():      # día futuro o en curso: no hay archivo
            return None
        for k in range(4):
            try:
                r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30)
                data = r.read()
                open(f, "wb").write(data); break
            except urllib.error.HTTPError as ex:
                if ex.code == 404: open(f, "wb").write(b""); break        # fin de semana / sin datos
                time.sleep(2 + 3 * k)
            except Exception:
                time.sleep(2 + 3 * k)
        else:
            return None
    raw = open(f, "rb").read()
    if not raw: return None
    b = lzma.decompress(raw); n = len(b) // 24
    esc = 1e3 if sym.endswith("JPY") else 1e5
    rows = [struct.unpack(">5if", b[i * 24:(i + 1) * 24]) for i in range(n)]
    t0 = pd.Timestamp(dia, tz="UTC")
    return pd.DataFrame({"Open": [r[1] / esc for r in rows], "High": [r[4] / esc for r in rows], "Low": [r[3] / esc for r in rows],
                         "Close": [r[2] / esc for r in rows]}, index=[t0 + pd.Timedelta(seconds=r[0]) for r in rows])


_ic = {}


def velas(sym, t0, horas=100):
    if sym in ("XAUUSD", "XAGUSD", "BTCUSD"):
        if sym not in _ic:
            d = pd.read_csv(f"data/ic/{sym}_M5.csv", index_col=0, parse_dates=True); _ic[sym] = d
        d = _ic[sym]
        return d[(d.index >= t0) & (d.index < t0 + pd.Timedelta(hours=horas))]
    partes = []
    for k in range(0, horas // 24 + 2):
        dia = (t0 + pd.Timedelta(days=k)).normalize().tz_localize(None).to_pydatetime()
        x = duka_dia(sym, dia)
        if x is not None and len(x): partes.append(x)
    if not partes: return pd.DataFrame()
    d = pd.concat(partes)
    return d[(d.index >= t0) & (d.index < t0 + pd.Timedelta(hours=horas))]


def simular(sym, dr, t0, e_lo, e_hi, tp, stop, mercado_si_dentro=True):
    """dr=1 compra en e_hi; dr=-1 venta en e_lo. Devuelve dict con pips y R real."""
    d = velas(sym, t0)
    if len(d) < 10: return dict(estado="sin datos")
    O, H, L, C = d.Open.values, d.High.values, d.Low.values, d.Close.values
    if dr == -1: O, H, L, C = -O, -L, -H, -C; e, tp, stop = -e_lo, -tp, -stop
    else: e = e_hi
    sp = spread(sym); p = pip(sym)
    if tp <= e: return dict(estado="objetivo del lado equivocado")
    if stop >= e: return dict(estado="stop del lado equivocado")
    lim = d.index[0] + pd.Timedelta(hours=24); j = None
    for q in range(len(C)):
        if d.index[q] >= lim: break
        if L[q] <= stop: return dict(estado="tocó el stop antes de entrar")
        if L[q] <= e: j = q; break
    if j is None: return dict(estado="no llegó a la entrada")
    px = min(O[j], e); r = px - stop; fin = d.index[j] + pd.Timedelta(hours=72); R = None; sal = "72 h"
    if L[j] <= stop: R, sal = -1.0, "stop"
    else:
        for q in range(j + 1, len(C)):
            if d.index[q] >= fin: R = (C[q] - px) / r; break
            if L[q] <= stop: R, sal = -1.0, "stop"; break
            if H[q] >= tp: R, sal = (tp - px) / r, "objetivo"; break
        if R is None: R = (C[-1] - px) / r
    pips = R * r / p - sp / p
    return dict(estado="operada", salida=sal, entrada=round(px * dr, 5), stop_pips=round(r / p, 1), obj_pips=round((tp - px) / p, 1),
                pips=round(pips, 1), R=round(R - sp / r, 2), R100=round(pips / 100, 3), entrada_hora=str(d.index[j]))


def utc(f): return pd.Timestamp(f, tz="Etc/GMT+4").tz_convert("UTC")


def resumen(rows):
    op = [x for x in rows if x.get("estado") == "operada"]
    if not op: return dict(n=0)
    R = np.array([x["R"] for x in op]); g = [x for x in op if x["salida"] == "objetivo"]
    return dict(publicadas=len(rows), operadas=len(op), objetivo=len(g), stop=sum(x["salida"] == "stop" for x in op),
                a_72h=sum(x["salida"] == "72 h" for x in op), aciertos_pct=round(100 * float((R > 0).mean())),
                R_real=round(float(R.mean()), 3), t=round(float(R.mean() / R.std(ddof=1) * np.sqrt(len(R))), 2) if len(R) > 2 else None,
                no_operadas={k: sum(x["estado"] == k for x in rows) for k in set(x["estado"] for x in rows) if k != "operada"})


def main():
    out = dict(nota="hipotético; señales copiadas del canal; datos IC M5 y Dukascopy M1; un spread por operación")
    rows = []
    for (i, f, sym, ent_lo, ent_hi, tp1, tp3, st) in A:
        x = simular(sym, 1, utc(f), ent_lo, ent_hi, tp1, st); x.update(id=i, fecha=f, sym=sym, tp="TP1"); rows.append(x)
        y = simular(sym, 1, utc(f), ent_lo, ent_hi, tp3, st); y.update(id=i, fecha=f, sym=sym, tp="TP3"); rows.append(y)
    out["A con stop publicado TP1"] = resumen([x for x in rows if x["tp"] == "TP1"])
    out["A con stop publicado TP3"] = resumen([x for x in rows if x["tp"] == "TP3"])
    out["A detalle"] = rows
    print("A TP1", out["A con stop publicado TP1"]); print("A TP3", out["A con stop publicado TP3"])
    for x in rows:
        if x["tp"] == "TP1": print("  ", x["id"], x["sym"], x["estado"], x.get("salida"), x.get("pips"), x.get("stop_pips"), x.get("R"))
    rb = []
    for (i, f, sym, lo, hi, tp, liq) in [(b[0], b[1], b[2], b[4], b[5], b[6], b[7]) for b in B]:
        dr = [b for b in B if b[0] == i][0][3]
        far = lo if dr == 1 else hi
        sp = spread(sym)
        for tipo, st in (("FVG", far - dr * sp), ("liq", (liq if liq is not None else far) - dr * sp)):
            x = simular(sym, dr, utc(f), lo, hi, tp, st); x.update(id=i, fecha=f, sym=sym, dr=dr, stop_tipo=tipo); rb.append(x)
        print("  ", i, sym, dr, [(z["estado"], z.get("salida"), z.get("pips"), z.get("R")) for z in rb[-2:]], flush=True)
    for tipo in ("FVG", "liq"):
        g = [x for x in rb if x["stop_tipo"] == tipo]
        out[f"B stop {tipo}"] = resumen(g)
        out[f"B stop {tipo} por mercado"] = {}
        for sym in sorted(set(x["sym"] for x in g)):
            h = [x for x in g if x["sym"] == sym and x["estado"] == "operada"]
            if h:
                out[f"B stop {tipo} por mercado"][sym] = dict(n=len(h), objetivo=sum(x["salida"] == "objetivo" for x in h),
                                                             pips_total=round(sum(x["pips"] for x in h), 1),
                                                             pips_por_op=round(float(np.mean([x["pips"] for x in h])), 1),
                                                             R_real=round(float(np.mean([x["R"] for x in h])), 2))
        print("B", tipo, out[f"B stop {tipo}"]); print("   ", out[f"B stop {tipo} por mercado"])
    out["B detalle"] = rb
    json.dump(out, open("results/telegram_audit.json", "w"), indent=1, default=str, ensure_ascii=False)


if __name__ == "__main__":
    main()
