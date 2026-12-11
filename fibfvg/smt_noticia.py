"""SMT con noticia y barrido de nivel grande (11 dic 2026). Hipotético.

Noticias: FOMC (14:00 NY, sep 2022 - dic 2026), CPI y NFP (08:30 NY, 2024-2026; fechas de fibfvg/calendar.py, NFP aproximado).
Niveles grandes: alto/bajo del día anterior (PDH/PDL), de la semana anterior (PWH/PWL) y del mes anterior (PMH/PML).
Ventana: desde la hora de la noticia hasta las 17:00 NY del día siguiente.
SMT bajista: el activo A pasa uno de sus niveles grandes (el más alto que toque) y el activo B NO pasa el mismo nivel suyo.
  Gatillo: la primera vela M15 de A que cierra otra vez debajo del nivel mientras B sigue sin tomarlo.
  Operar A (el que barrió) o B (el que se quedó corto). Stop = extremo desde la noticia + colchón (spread + 10 % ATR diario).
  Objetivos 2R y 3R. Salidas: "24h" (máximo 24 horas, regla de las cuentas de fondeo) y "5 dias" (CC-M1).
SMT alcista: espejo. Control: barrido del mismo nivel por LOS DOS (sin divergencia), misma entrada.
    python -m fibfvg.smt_noticia -> results/smt_noticia.json
"""
import json
from datetime import date

import numpy as np
import pandas as pd

from .calendar import CPI, nfp_days
from .fomc_barrido import FOMC
from .smt import load, spread

NY = "America/New_York"
SPLIT = pd.Timestamp("2025-08-19", tz=NY)
PARES = [("NAS100", "US500"), ("XAUUSD", "XAGUSD"), ("BTCUSDT", "ETHUSDT")]


def eventos():
    ev = [(pd.Timestamp(f"{d} 14:00", tz=NY), "FOMC") for d in FOMC]
    ev += [(pd.Timestamp(f"{d} 08:30", tz=NY), "CPI") for d in CPI]
    ev += [(pd.Timestamp(f"{d} 08:30", tz=NY), "NFP") for d in nfp_days()]
    return sorted(ev)


def rangos(x, suf):
    """Alto/bajo por día, semana y mes de trading (día de 17:00 a 17:00 NY), con claves de inicio de periodo."""
    y = x[["High" + suf, "Low" + suf, "Close" + suf]].copy()
    y.columns = ["H", "L", "C"]
    dia = (y.index + pd.Timedelta(hours=7)).tz_localize(None).normalize()
    claves = {"dia": dia, "semana": dia - pd.to_timedelta(dia.dayofweek, unit="D"), "mes": dia.to_period("M").to_timestamp()}
    out = {}
    for nom, kk in claves.items():
        out[nom] = y.groupby(kk).agg(H=("H", "max"), L=("L", "min"), C=("C", "last"))
    d = out["dia"]
    tr = pd.concat([d.H - d.L, (d.H - d.C.shift()).abs(), (d.L - d.C.shift()).abs()], axis=1).max(axis=1)
    out["atr"] = tr.rolling(14).mean()
    return out


def nivel(rg, t):
    """Alto/bajo del periodo ANTERIOR al que contiene t (sin mirar el futuro)."""
    dia = (t + pd.Timedelta(hours=7)).tz_localize(None).normalize()
    claves = {"dia": dia, "semana": dia - pd.Timedelta(days=dia.dayofweek), "mes": dia.to_period("M").to_timestamp()}
    r = {}
    for nom, kk in claves.items():
        g = rg[nom]
        k = g.index.searchsorted(kk, side="left") - 1
        if k < 0: return None
        r[nom] = (g.H.iloc[k], g.L.iloc[k])
    a = rg["atr"]; k = a.index.searchsorted(dia, side="left") - 1
    r["atr"] = a.iloc[k] if k >= 0 else np.nan
    return r


def simular(H, L, C, ts, k, e, stop, dr, R, horas):
    risk = abs(e - stop); tp = e + dr * R * risk
    lim = ts[k] + pd.Timedelta(hours=horas)
    j = k + 1
    while j < len(ts) and ts[j] <= lim:
        if (H[j] >= stop) if dr == -1 else (L[j] <= stop): return -1.0
        if (L[j] <= tp) if dr == -1 else (H[j] >= tp): return float(R)
        j += 1
    j = min(j, len(ts)) - 1
    return dr * (C[j] - e) / risk


def main():
    res = {}
    todas = []
    for sa, sb in PARES:
        x = load(sa).join(load(sb), how="inner", lsuffix="_a", rsuffix="_b")
        ra, rb = rangos(x, "_a"), rangos(x, "_b")
        ts = x.index
        arr = {s: (x["High" + s].values, x["Low" + s].values, x["Close" + s].values) for s in ("_a", "_b")}
        for T, tipo in eventos():
            if T < ts[0] + pd.Timedelta(days=40) or T > ts[-1] - pd.Timedelta(days=6): continue
            na, nb = nivel(ra, T), nivel(rb, T)
            if na is None or nb is None or np.isnan(na["atr"]) or np.isnan(nb["atr"]): continue
            fin = (T + pd.Timedelta(days=1)).normalize() + pd.Timedelta(hours=17)
            k0, k1 = ts.searchsorted(T), ts.searchsorted(fin)
            if k1 - k0 < 20: continue
            for dr, lado in ((-1, "alto"), (1, "bajo")):
                hecho = False
                for k in range(k0, k1):
                    for yo, otro, s_yo, s_otro, n_yo, n_otro, sym_yo, sym_otro in (
                            ("_a", "_b", sa, sb, na, nb, sa, sb), ("_b", "_a", sb, sa, nb, na, sb, sa)):
                        Hy, Ly, Cy = arr[yo]; Ho, Lo, Co = arr[otro]
                        ext = Hy[k0:k + 1].max() if dr == -1 else Ly[k0:k + 1].min()
                        # nivel grande más lejano que A barrió
                        barrido = None
                        for nom in ("mes", "semana", "dia"):
                            lv = n_yo[nom][0] if dr == -1 else n_yo[nom][1]
                            if (ext > lv) if dr == -1 else (ext < lv): barrido = nom; break
                        if barrido is None: continue
                        lv = n_yo[barrido][0] if dr == -1 else n_yo[barrido][1]
                        if not ((Cy[k] < lv) if dr == -1 else (Cy[k] > lv)): continue
                        lvo = n_otro[barrido][0] if dr == -1 else n_otro[barrido][1]
                        ext_o = Ho[k0:k + 1].max() if dr == -1 else Lo[k0:k + 1].min()
                        smt = not ((ext_o > lvo) if dr == -1 else (ext_o < lvo))
                        for rol, (HH, LL, CC, sym, nn, ex) in (("el que barrió", (Hy, Ly, Cy, sym_yo, n_yo, ext)),
                                                               ("el que se quedó corto", (Ho, Lo, Co, sym_otro, n_otro, ext_o))):
                            e = CC[k]; sp = spread(sym, e)
                            stop = ex + sp + 0.1 * nn["atr"] if dr == -1 else ex - sp - 0.1 * nn["atr"]
                            if dr * (e - stop) <= 0 or abs(e - stop) <= 2 * sp: continue
                            for R in (2, 3):
                                for sal, horas in (("24h", 24), ("5 dias", 120)):
                                    r = simular(HH, LL, CC, ts, k, e, stop, dr, R, horas) - sp / abs(e - stop)
                                    todas.append(dict(par=f"{sa}/{sb}", noticia=tipo, fecha=str(T)[:16], lado=lado,
                                                      nivel=barrido, smt=smt, rol=rol, R_obj=R, salida=sal, simbolo=sym,
                                                      mitad=1 if T < SPLIT else 2, R=r))
                        hecho = True; break
                    if hecho: break
    return todas


def st(z):
    if len(z) < 5: return dict(n=len(z), R=round(float(np.mean([x["R"] for x in z])), 2) if z else None)
    r = np.array([x["R"] for x in z]); h = np.array([x["mitad"] for x in z])
    eq = pk = 1.0; dd = 0.0
    for v in r: eq *= 1 + 0.0075 * v; pk = max(pk, eq); dd = max(dd, 1 - eq / pk)
    return dict(n=len(r), R=round(float(r.mean()), 3), t=round(float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))), 2),
                gana=round(float((r > 0).mean()), 2), mitad1=round(float(r[h == 1].mean()), 3) if (h == 1).any() else None,
                mitad2=round(float(r[h == 2].mean()), 3) if (h == 2).any() else None, caida_pct=round(100 * dd, 1))


if __name__ == "__main__":
    z = main()
    res = {}
    for par in sorted({x["par"] for x in z}):
        for smt in (True, False):
            for rol in ("el que barrió", "el que se quedó corto"):
                for R in (2, 3):
                    for sal in ("24h", "5 dias"):
                        q = [x for x in z if x["par"] == par and x["smt"] == smt and x["rol"] == rol and x["R_obj"] == R and x["salida"] == sal]
                        k = f"{par} | {'SMT' if smt else 'sin SMT'} | {rol} | {R}R | {sal}"
                        res[k] = st(q)
                        if sal == "24h" or R == 3: print(k.ljust(70), res[k])
    for smt in (True, False):
        for noticia in ("FOMC", "CPI", "NFP"):
            for nv in ("dia", "semana", "mes"):
                q = [x for x in z if x["smt"] == smt and x["noticia"] == noticia and x["nivel"] == nv and x["R_obj"] == 2
                     and x["salida"] == "24h" and x["rol"] == "el que barrió"]
                k = f"todos los pares | {'SMT' if smt else 'sin SMT'} | {noticia} | nivel {nv} | 2R 24h el que barrió"
                res[k] = st(q); print(k.ljust(80), res[k])
    res["operaciones_SMT"] = [x for x in z if x["smt"] and x["R_obj"] == 2 and x["salida"] == "24h" and x["rol"] == "el que barrió"]
    json.dump(res, open("results/smt_noticia.json", "w"), indent=1, ensure_ascii=False, default=float)
