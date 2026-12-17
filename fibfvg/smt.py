"""SMT (divergencia entre pares relacionados) y quién marca el tono (11 dic 2026). Hipotético.

Pares: NAS100/US500, XAUUSD/XAGUSD (IC), BTC/ETH, BTC/BNB, ETH/BNB (Binance, desde 2024).
Referencias: alto/bajo del día anterior (PDH/PDL, día de 17:00 a 17:00 NY) y alto/bajo de Asia (20:00-24:00 NY).
SMT bajista: entre el inicio de la ventana y las 12:00 NY, un activo (A) pasa su alto de referencia y el otro (B) NO.
  Gatillo: la primera vela M15 de A que cierra otra vez debajo de su referencia mientras B sigue sin tomarla.
  Operaciones probadas al cierre de esa vela: vender A (el que barrió) o vender B (el que se quedó corto).
  Stop = alto del día del activo + colchón (spread + 10 % del ATR diario). Objetivo 2R. Cierre a las 16:00 NY (cabe en 24 h).
SMT alcista: espejo en los bajos.
Control: la misma vela de regreso cuando LOS DOS barrieron (barrido sin divergencia).
También: correlación diaria y quién hace primero el alto/bajo del día (el que "marca el tono").
    python -m fibfvg.smt -> results/smt.json
"""
import json

import numpy as np
import pandas as pd

from .config import SYMBOLS

NY = "America/New_York"
SPLIT = pd.Timestamp("2025-08-19", tz=NY)
FUENTE = {"XAUUSD": "ic", "XAGUSD": "ic", "NAS100": "ic", "US500": "ic",
          "BTCUSDT": "binance", "ETHUSDT": "binance", "BNBUSDT": "binance"}
PARES = [("NAS100", "US500"), ("XAUUSD", "XAGUSD"), ("BTCUSDT", "ETHUSDT"), ("BTCUSDT", "BNBUSDT"), ("ETHUSDT", "BNBUSDT")]


def load(sym):
    d = pd.read_csv(f"data/{FUENTE[sym]}/{sym}_M15.csv", index_col=0, parse_dates=True)
    d.index = d.index.tz_convert(NY)
    return d[["Open", "High", "Low", "Close"]]


def spread(sym, px):
    return SYMBOLS[sym].spread if sym in SYMBOLS else px * 0.0003


def tdia(idx):
    """Día de trading: de 17:00 a 17:00 NY (etiqueta = fecha del cierre)."""
    return (idx + pd.Timedelta(hours=7)).normalize().tz_localize(None).date


def preparar(a, b):
    x = a.join(b, how="inner", lsuffix="_a", rsuffix="_b")
    x["dia"] = tdia(x.index)
    return x


def simular(H, L, C, k, fin, e, stop, dr):
    risk = abs(e - stop); tp = e + dr * 2 * risk
    for j in range(k + 1, fin):
        if (H[j] >= stop) if dr == -1 else (L[j] <= stop): return -1.0, j
        if (L[j] <= tp) if dr == -1 else (H[j] >= tp): return 2.0, j
    return dr * (C[fin - 1] - e) / risk, fin - 1


def par(sa, sb):
    A, B = load(sa), load(sb)
    x = preparar(A, B)
    dias = list(dict.fromkeys(x.dia))
    g = {k: v for k, v in x.groupby("dia")}
    out = []
    atr = {}
    for s, suf in ((sa, "_a"), (sb, "_b")):
        dd = x.groupby("dia").agg(H=("High" + suf, "max"), L=("Low" + suf, "min"), C=("Close" + suf, "last"))
        tr = pd.concat([dd.H - dd.L, (dd.H - dd.C.shift()).abs(), (dd.L - dd.C.shift()).abs()], axis=1).max(axis=1)
        atr[suf] = tr.rolling(14).mean().shift()
    for i in range(15, len(dias)):
        p, h = g[dias[i - 1]], g[dias[i]]
        if len(h) < 60: continue
        hrs = h.index.hour + h.index.minute / 60
        refs = {"PDH/PDL": ((p.High_a.max(), p.Low_a.min(), p.High_b.max(), p.Low_b.min()), hrs < 24)}
        asia = h[(hrs >= 20) & (hrs < 24)]
        if len(asia) >= 12:
            refs["Asia"] = ((asia.High_a.max(), asia.Low_a.min(), asia.High_b.max(), asia.Low_b.min()), (hrs < 17))
        for nref, ((ha, la, hb, lb), _) in refs.items():
            ini = 0
            hr = h.index.hour.values; mn = h.index.minute.values
            corte = np.where((hr == 12) & (mn == 0))[0]
            fin16 = np.where((hr == 16) & (mn == 0))[0]
            if not len(corte) or not len(fin16): continue
            corte, fin = corte[0], fin16[0] + 1
            if nref == "Asia":
                ini = np.where(hr == 0)[0]
                if not len(ini): continue
                ini = ini[0]
            Ha, La, Ca = h.High_a.values, h.Low_a.values, h.Close_a.values
            Hb, Lb, Cb = h.High_b.values, h.Low_b.values, h.Close_b.values
            for lado, dr in (("alto", -1), ("bajo", 1)):
                ra, rb = (ha, hb) if dr == -1 else (la, lb)
                barrio_a = barrio_b = False
                hecho = False
                for k in range(ini, corte):
                    if dr == -1:
                        barrio_a |= Ha[k] > ra; barrio_b |= Hb[k] > rb
                    else:
                        barrio_a |= La[k] < ra; barrio_b |= Lb[k] < rb
                    for quien in ("a", "b"):
                        if hecho: break
                        yo, otro = (barrio_a, barrio_b) if quien == "a" else (barrio_b, barrio_a)
                        Hs, Ls, Cs, r0 = (Ha, La, Ca, ra) if quien == "a" else (Hb, Lb, Cb, rb)
                        Ho, Lo_, Co = (Hb, Lb, Cb) if quien == "a" else (Ha, La, Ca)
                        if not yo: continue
                        regreso = (Cs[k] < r0) if dr == -1 else (Cs[k] > r0)
                        if not regreso: continue
                        tipo = "SMT" if not otro else "control (los dos barrieron)"
                        fecha = h.index[k]
                        for rol, (HH, LL, CC, s) in (("vender/comprar el que barrió", (Hs, Ls, Cs, sa if quien == "a" else sb)),
                                                     ("vender/comprar el que se quedó corto", (Ho, Lo_, Co, sb if quien == "a" else sa))):
                            suf = "_a" if s == sa else "_b"
                            at = atr[suf].get(dias[i], np.nan)
                            if np.isnan(at): continue
                            e = CC[k]; sp = spread(s, e)
                            ext = HH[:k + 1].max() if dr == -1 else LL[:k + 1].min()
                            stop = ext + sp + 0.1 * at if dr == -1 else ext - sp - 0.1 * at
                            if dr * (e - stop) <= 0 or abs(e - stop) <= 2 * sp: continue
                            R, _ = simular(HH, LL, CC, k, fin, e, stop, dr)
                            out.append(dict(par=f"{sa}/{sb}", ref=nref, lado=lado, tipo=tipo, rol=rol, simbolo=s,
                                            fecha=str(fecha)[:16], mitad=1 if fecha < SPLIT else 2,
                                            R=R - sp / abs(e - stop)))
                        hecho = True
                    if hecho: break
    return out


def st(z):
    if len(z) < 10: return dict(n=len(z))
    r = np.array([x["R"] for x in z]); h = np.array([x["mitad"] for x in z])
    eq = pk = 1.0; dd = 0.0
    for v in r: eq *= 1 + 0.0075 * v; pk = max(pk, eq); dd = max(dd, 1 - eq / pk)
    return dict(n=len(r), R=round(float(r.mean()), 3), t=round(float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))), 2),
                gana=round(float((r > 0).mean()), 2), mitad1=round(float(r[h == 1].mean()), 3) if (h == 1).any() else None,
                mitad2=round(float(r[h == 2].mean()), 3) if (h == 2).any() else None, caida_pct=round(100 * dd, 1))


def tono():
    """Correlación de retornos diarios y quién hace primero el alto y el bajo del día."""
    syms = list(FUENTE)
    dd, first = {}, {}
    for s in syms:
        d = load(s); d["dia"] = tdia(d.index)
        g = d.groupby("dia")
        dd[s] = g.Close.last().pct_change()
        first[s] = pd.DataFrame({"tH": g.High.idxmax(), "tL": g.Low.idxmin()})
    corr = pd.DataFrame(dd).dropna().corr().round(2)
    lider = {}
    for sa, sb in PARES + [("XAUUSD", "NAS100"), ("NAS100", "BTCUSDT"), ("XAUUSD", "BTCUSDT")]:
        j = first[sa].join(first[sb], lsuffix="_a", rsuffix="_b", how="inner")
        for ex in ("H", "L"):
            dif = (j[f"t{ex}_a"] - j[f"t{ex}_b"]).dt.total_seconds() / 3600
            dif = dif[dif.abs() <= 6]
            lider[f"{sa} vs {sb} {'alto' if ex == 'H' else 'bajo'}"] = dict(
                dias=int(len(dif)), primero_A_pct=round(100 * float((dif < 0).mean()), 1),
                mismo_15m_pct=round(100 * float((dif == 0).mean()), 1), primero_B_pct=round(100 * float((dif > 0).mean()), 1))
    return corr, lider


def main():
    res = {"pares": {}}
    for sa, sb in PARES:
        z = par(sa, sb)
        r = {}
        for ref in ("PDH/PDL", "Asia"):
            for tipo in ("SMT", "control (los dos barrieron)"):
                for rol in ("vender/comprar el que barrió", "vender/comprar el que se quedó corto"):
                    q = [x for x in z if x["ref"] == ref and x["tipo"] == tipo and x["rol"] == rol]
                    r[f"{ref} | {tipo} | {rol}"] = st(q)
                    for lado in ("alto", "bajo"):
                        r[f"{ref} | {tipo} | {rol} | {lado}"] = st([x for x in q if x["lado"] == lado])
        res["pares"][f"{sa}/{sb}"] = r
        print(sa, sb)
        for k, v in r.items():
            if k.count("|") == 2: print("   ", k.ljust(80), v)
    corr, lider = tono()
    res["correlacion_diaria"] = corr.to_dict(); res["quien_primero"] = lider
    print(corr); [print(k, v) for k, v in lider.items()]
    json.dump(res, open("results/smt.json", "w"), indent=1, ensure_ascii=False, default=float)


if __name__ == "__main__":
    main()
