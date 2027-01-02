"""Regla de retiro de GFT e historia completa de la bola de nieve (16 dic 2026). Hipotético.

Regla de retiro (pedido del usuario, 16 dic 2026): cuando nuestro 80 % de la ganancia de la cuenta llega a $3,000, retiramos
$2,000 y el resto se queda en la cuenta como colchón. Retirar $2,000 saca $2,500 de ganancia de la cuenta (la firma se queda
con $500). Modos comparados (todos: mínimo 14 días entre pagos y 5 días rentables, como fibfvg/gft.py):
  todo        : el 80 % de toda la ganancia en cada pago (la regla de antes)
  fijo2000    : cuando el 80 % >= $3,000, se retiran $2,000 fijos
  colchon1000 : cuando el 80 % >= $3,000, se retira todo menos $1,000 (nuestro 80 %) que se quedan de colchón
Supuesto: tras un retiro, el máximo de la cuenta baja en lo retirado (la línea del 6 % no sube por un retiro) y nunca pasa del
saldo inicial.

Historia (preset P6 = Prop24 S&P + Nasdaq sin setup B en Nasdaq 0.75 % + FVG a FVG 0.2 %, tope 1 %; mar 2017 - dic 2026):
  1) una cuenta GFT: fecha y monto de cada pago con cada modo;
  2) bola de nieve real: 1 cuenta GFT + $2,500 en la cuenta real desde el inicio de la historia; cada pago entra a la cuenta
     real, que compra cuentas con el 50-75 % del pago hasta 10 (todas operan el mismo bot desde el día siguiente) y recompra las
     quemadas dejando al menos $2,500. La cuenta real opera Ultimate sin BTC en el Bot 24 h + F2F 1 % (< $100K) o prudente +
     F2F 0.5 % (>= $100K) con sus operaciones reales.
  Variable PRESET: P6 (por defecto) o P7 (sin setup B en ningún mercado). Datos: carpeta de fibfvg/largo.py con el S&P 500
  desde 2016 en velas de 4 horas (aproximación) y el Nasdaq en velas de 1 hora.
  3) meses del preset P6 (nov 2022 - dic 2026) para la proyección 2041 -> data/largo/meses_P6.pkl
    python -m fibfvg.retiros <carpeta armada por fibfvg.largo> -> results/retiros.json
"""
import json
import os
import pickle
import sys

import numpy as np
import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZE, SPLIT, COSTO, MAXC, BASE = 100_000.0, 0.8, 760.0, 10, 2_500.0
INI_LARGO = pd.Timestamp("2017-01-01", tz="UTC")
INI_GFT = pd.Timestamp("2022-11-01", tz="UTC")
FIN = pd.Timestamp("2026-12-05", tz="UTC")
MODOS = ("todo", "fijo2000", "colchon1000")


def pagar(c, f, modo):
    """Pago de la cuenta c el día f (0 si no toca). c: bal, peak, pdias, last."""
    if (f - c["last"]).days < 14 or c["pdias"] < 5 or c["bal"] <= 0: return 0.0
    if modo == "todo":
        p = SPLIT * c["bal"]; c.update(bal=0.0, peak=0.0)
    else:
        if SPLIT * c["bal"] < 3_000: return 0.0
        p = 2_000.0 if modo == "fijo2000" else SPLIT * c["bal"] - 1_000.0
        sale = p / SPLIT
        c["bal"] -= sale; c["peak"] = max(c["peak"] - sale, c["bal"])
    c.update(pdias=0, last=f)
    return p


def dia(c, p):
    """Suma la ganancia del día; devuelve False si la cuenta se quema (6 % trailing que se detiene en el saldo inicial)."""
    c["bal"] += p; c["pdias"] += p >= 0.005 * SIZE; c["peak"] = max(c["peak"], c["bal"])
    return c["bal"] > min(c["peak"] - 0.06 * SIZE, 0.0)


def una_cuenta(serie, modo, ini):
    c = dict(bal=0.0, peak=0.0, pdias=0, last=ini)
    pagos, quemada = [], None
    for f, p in serie.items():
        if f < ini: continue
        if not dia(c, p): quemada = str(f.date()); break
        x = pagar(c, f, modo)
        if x: pagos.append((str(f.date()), round(x)))
    return dict(pagos=pagos, total=sum(x for _, x in pagos), n=len(pagos), quemada=quemada, queda_en_cuenta=round(SPLIT * c["bal"]))


def bola(serie, ops, modo, cfg_u, cfg_p, gasto_vida=0.0):
    """Historia completa: cuentas GFT + cuenta real con depósitos. Devuelve eventos en orden y resumen por año."""
    from .ultimate_real import riesgo
    from .v2_eval import step
    fechas = list(serie.index)
    cuentas = [dict(id=1, bal=0.0, peak=0.0, pdias=0, last=fechas[0], viva=True, ini=fechas[0])]
    real, s, oi, nid = BASE, dict(losses=0, peak=BASE), 0, 1
    ev, anual, objetivo, pend = [], {}, 1, 0
    for i, f in enumerate(fechas):
        fin_dia = f + pd.Timedelta(days=1)
        while oi < len(ops) and ops[oi][0].tz_convert(None) < fin_dia:      # operaciones de la cuenta real de ese día
            t, k, r, mr, cx = ops[oi]; oi += 1
            w, fr, cs = cfg_u if real < 100_000 else cfg_p
            fx = riesgo(w, k, cx, real, s, fr, cs)
            if fx == 0: continue
            s["peak"] = max(s["peak"], real); real = step(real, r, mr, fx, s)
        a = anual.setdefault(f.year, dict(pagado=0.0, compras=0, recompras=0, quemadas=0))
        pago = 0.0
        for c in cuentas:
            if not c["viva"] or f < c["ini"]: continue
            if not dia(c, serie.iloc[i]):
                c["viva"] = False; a["quemadas"] += 1
                ev.append(dict(fecha=str(f.date()), que=f"cuenta {c['id']} quemada", real=round(real))); continue
            x = pagar(c, f, modo)
            if x:
                pago += x; ev.append(dict(fecha=str(f.date()), que=f"pago cuenta {c['id']}", monto=round(x)))
        if pago:
            dep = (1 - gasto_vida) * pago; a["gastos_vida"] = a.get("gastos_vida", 0.0) + gasto_vida * pago
            a["pagado"] += pago; real += dep; s["peak"] = max(s["peak"], real)
            if objetivo < MAXC:
                n = int(0.5 * dep // COSTO)
                if (n + 1) * COSTO <= 0.75 * dep: n += 1
                n = min(n, MAXC - objetivo)
                if n:
                    real -= n * COSTO; objetivo += n; pend += n; a["compras"] += n
            ev.append(dict(fecha=str(f.date()), que="depósito en la cuenta real", pago=round(pago), monto=round(dep), gastos_vida=round(pago - dep), real=round(real),
                           cuentas_compradas=objetivo))
        if i + 1 < len(fechas):
            vivas = sum(c["viva"] for c in cuentas)
            for _ in range(max(objetivo - vivas, 0)):
                if pend > 0: pend -= 1; tipo = "nueva"
                elif real - COSTO >= BASE: real -= COSTO; a["recompras"] += 1; tipo = "recompra"
                else: break
                nid += 1
                cuentas.append(dict(id=nid, bal=0.0, peak=0.0, pdias=0, last=fechas[i + 1], viva=True, ini=fechas[i + 1]))
                ev.append(dict(fecha=str(fechas[i + 1].date()), que=f"cuenta {nid} {tipo} ($760)", real=round(real)))
        if i + 1 == len(fechas) or fechas[i + 1].year != f.year:
            a.update(gastos_vida=round(a.get('gastos_vida', 0.0)), real=round(real), vivas=sum(c["viva"] for c in cuentas), pagado=round(a["pagado"]),
                     colchon_en_cuentas=round(sum(SPLIT * c["bal"] for c in cuentas if c["viva"])))
    return dict(eventos=ev, anual=anual, real_final=round(real), pagado_total=round(sum(a["pagado"] for a in anual.values())))


def main(carpeta):
    os.chdir(carpeta)
    from .largo import ampliar
    ampliar(str(INI_LARGO.date()), str(FIN.date()))
    from . import completo, completo_real
    from .gft_combo import dias
    df = completo.construir()
    preset = os.environ.get("PRESET", "P6")      # P6: sin setup B en Nasdaq; P7: sin setup B en ningún mercado
    quitar = (df.setup == "B") & ((df.sym == "NAS100") if preset == "P6" else True)
    h = df[(df.sym != "BTCUSD") & ~quitar & (df.t_in >= INI_LARGO)]
    d, tom, salt = dias([dict(r) for _, r in h.iterrows()], {"P24": 0.0075, "F2F": 0.002}, cap=0.01)
    d = d.copy(); d.index = d.index.tz_localize(None).normalize(); d = d.groupby(level=0).sum()
    ini = h.t_in.min().tz_convert(None).normalize()
    cal = pd.bdate_range(ini, FIN.tz_convert(None) - pd.Timedelta(days=1))
    serie = d.reindex(cal, fill_value=0.0)
    # meses de P6 para la proyección (desde nov 2022, cuando operan todas las piezas)
    s22 = serie[serie.index >= INI_GFT.tz_convert(None)] / SIZE
    pickle.dump([g.values for _, g in s22.groupby(s22.index.to_period("M"))], open(os.path.join(REPO, f"data/largo/meses_{preset}.pkl"), "wb"))
    out = dict(nota="hipotético; ver encabezado de fibfvg/retiros.py", preset=preset, una_cuenta={}, bola={})
    for modo in MODOS:
        for nom, desde in (("desde 2017", ini), ("desde nov 2022", INI_GFT.tz_convert(None))):
            out["una_cuenta"][f"{modo} {nom}"] = r = una_cuenta(serie, modo, desde)
            print(modo, nom, {k: v for k, v in r.items() if k != "pagos"})
    ops2, base, sin_btc, con_f2f = completo_real.construir()
    ops = [o for o in con_f2f if ini.tz_localize("UTC") <= o[0] < FIN]
    cfg_u = (dict(B24=4, BSLbtc=4.5, ORIoro=1.0, AMDoro=0.5, F2F=1.0), True, False)
    cfg_p = (dict(B24=1, BSLbtc=1.5, F2F=0.5), False, False)
    sin = (dict(), False, False)
    for modo in MODOS:
        for nom, cu, cp in (("con el bot real", cfg_u, cfg_p), ("solo depósitos", sin, sin)):
            out["bola"][f"{modo} | {nom}"] = r = bola(serie, ops, modo, cu, cp)
            print("\nBOLA", modo, nom, r["real_final"], r["pagado_total"])
            for y, a in r["anual"].items(): print("  ", y, a)
    for nom, cu, cp in (("con el bot real", cfg_u, cfg_p), ("solo depósitos", sin, sin)):     # 16 dic 2026: 80 % real / 20 % gastos
        out["bola"][f"colchon1000 80/20 | {nom}"] = r = bola(serie, ops, "colchon1000", cu, cp, 0.20)
        print("\nBOLA 80/20", nom, r["real_final"], r["pagado_total"])
        for y, a in r["anual"].items(): print("  ", y, a)
    s22 = serie[serie.index >= INI_GFT.tz_convert(None)]; o22 = [o for o in ops if o[0] >= INI_GFT]
    for nom, cu, cp in (("con el bot real", cfg_u, cfg_p), ("solo depósitos", sin, sin)):     # todas las piezas desde nov 2022
        out["bola"][f"colchon1000 80/20 desde nov 2022 | {nom}"] = r = bola(s22, o22, "colchon1000", cu, cp, 0.20)
        print("\nBOLA 80/20 nov 2022", nom, r["real_final"], r["pagado_total"])
        for y, a in r["anual"].items(): print("  ", y, a)
    # la cuenta real sola desde $2,500 (sin depósitos), para comparar
    vacia = pd.Series(0.0, index=serie.index)
    r = bola(vacia, ops, "todo", cfg_u, cfg_p)
    out["real_sola"] = dict(anual={y: a["real"] for y, a in r["anual"].items()}, final=r["real_final"])
    print("real sola", out["real_sola"])
    json.dump(out, open(os.path.join(REPO, f"results/retiros_{preset}.json"), "w"), indent=1, ensure_ascii=False, default=str)


if __name__ == "__main__":
    main(sys.argv[1])
