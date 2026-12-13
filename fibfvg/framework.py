"""Framework "draw on liquidity + PD arrays H1 o mayor" (13 dic 2026). Implementación propia. Hipotético.

Estructuras en H4 (velas de 18, 22, 02, 06, 10, 14 h NY). Las bajistas (oferta) son -X; las alcistas, en espejo, +X:
  BSL / SSL  external high / low: alto (bajo) fractal de 2 velas a cada lado; zona = el nivel.
  -RB / +RB  rejection block: vela del alto fractal con mecha superior >= 50 % del rango; zona = cuerpo alto .. alto.
  -OB / +OB  order block: última vela alcista (hasta 5 atrás) antes de un cierre que rompe el último bajo fractal; zona = apertura .. alto.
  -BRK/+BRK  breaker: un +OB que luego se rompe con un cierre por debajo de su bajo; zona = bajo .. alto de esa vela.
  -FVG/+FVG  hueco de 3 velas: bajo[i-2] > alto[i]; zona = alto[i] .. bajo[i-2].
Premium / discount: mitad de la zona por encima / por debajo del equilibrio (EQ) de la semana anterior.

1) Primer toque (hasta 5 días; llegando desde el lado opuesto). Carrera en M15 desde el borde de la zona, hasta 24 h:
   X = 100 pips en oro (1R estándar) o 0.25 x ATR diario. Gana 1:1 si +X antes que -X; 1:2 si +2X antes que -X.
   Control: niveles al azar (cierre de una vela al azar del día anterior), igual que fibfvg/pdarrays.py.
2) Coherencia 4h-15min: tras el toque, en las siguientes 2 h, un cierre M15 que rompe el extremo de las 8 velas M15 previas al
   toque (MSS a favor). Entrada en ese cierre, stop en el extremo desde el toque, objetivo 2R, hasta 24 h. Mismo en el control.
3) Lunes-martes: si en lunes+martes el precio toca solo arrays bajistas en premium -> semana bajista (y espejo).
   ¿Miércoles-viernes cierra a favor (cierre del viernes vs cierre del martes) y hace un nuevo extremo semanal?
    python -m fibfvg.framework -> results/framework.json
"""
import json

import numpy as np
import pandas as pd

from .config import SYMBOLS
from .pips import PIP
from .smt import load, spread

SPLIT = pd.Timestamp("2025-08-19", tz="America/New_York").value
MERCADOS = ["XAUUSD", "XAGUSD", "NAS100", "US500", "BTCUSDT"]
H24 = 86400 * 10**9
VIDA = 5 * H24


def h4(d):
    x = d.copy(); x.index = x.index + pd.Timedelta(hours=6)
    g = x.resample("4h").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    g.index = g.index - pd.Timedelta(hours=6)
    return g


def estructuras(g):
    O, H, L, C = (g[c].values for c in ["Open", "High", "Low", "Close"])
    T = g.index.asi8
    n = len(g)
    dur = 4 * 3600 * 10**9
    out = []  # (tipo, lado(-1 oferta / +1 demanda), lo, hi, t_disponible)
    sh = np.zeros(n, bool); sl = np.zeros(n, bool)
    for i in range(2, n - 2):
        sh[i] = H[i] > H[i - 2:i].max() and H[i] >= H[i + 1:i + 3].max()
        sl[i] = L[i] < L[i - 2:i].min() and L[i] <= L[i + 1:i + 3].min()
    for i in np.where(sh)[0]:
        tav = T[i + 2] + dur
        out.append(("BSL", -1, H[i], H[i], tav))
        rng = H[i] - L[i]
        if rng > 0 and (H[i] - max(O[i], C[i])) >= 0.5 * rng:
            out.append(("RB", -1, max(O[i], C[i]), H[i], tav))
    for i in np.where(sl)[0]:
        tav = T[i + 2] + dur
        out.append(("SSL", 1, L[i], L[i], tav))
        rng = H[i] - L[i]
        if rng > 0 and (min(O[i], C[i]) - L[i]) >= 0.5 * rng:
            out.append(("RB", 1, L[i], min(O[i], C[i]), tav))
    # OB y breakers: el último fractal confirmado antes de i
    ult_sl = ult_sh = None
    obs_up = []  # +OB vivos para convertirse en -BRK: (lo, hi)
    obs_dn = []
    for i in range(3, n):
        if sl[i - 2]: ult_sl = L[i - 2]
        if sh[i - 2]: ult_sh = H[i - 2]
        tav = T[i] + dur
        if ult_sl is not None and C[i] < ult_sl:
            for j in range(i - 1, max(i - 6, 0), -1):
                if C[j] > O[j]:
                    out.append(("OB", -1, O[j], H[j], tav)); obs_dn.append((L[j], H[j], T[j])); break
            ult_sl = None
        if ult_sh is not None and C[i] > ult_sh:
            for j in range(i - 1, max(i - 6, 0), -1):
                if C[j] < O[j]:
                    out.append(("OB", 1, L[j], O[j], tav)); obs_up.append((L[j], H[j], T[j])); break
            ult_sh = None
        vivos = []
        for lo, hi, t0 in obs_up:
            if C[i] < lo: out.append(("BRK", -1, lo, hi, tav))
            elif T[i] - t0 < 20 * H24: vivos.append((lo, hi, t0))
        obs_up = vivos
        vivos = []
        for lo, hi, t0 in obs_dn:
            if C[i] > hi: out.append(("BRK", 1, lo, hi, tav))
            elif T[i] - t0 < 20 * H24: vivos.append((lo, hi, t0))
        obs_dn = vivos
        if L[i - 2] > H[i]: out.append(("FVG", -1, H[i], L[i - 2], tav))
        if H[i - 2] < L[i]: out.append(("FVG", 1, H[i - 2], L[i], tav))
    return out


def carrera(H, L, j, fin, e, dr, X, k):
    for m in range(j, fin):
        if (L[m] <= e - X) if dr == 1 else (H[m] >= e + X): return -1.0
        if (H[m] >= e + k * X) if dr == 1 else (L[m] <= e - k * X): return float(k)
    return None


def mss(H, L, C, T, j, dr, fin):
    """Coherencia M15: cierre que rompe el extremo de las 8 velas previas al toque, en las 2 h siguientes. Devuelve R a 2R."""
    if j < 8: return None
    ref = L[j - 8:j].min() if dr == -1 else H[j - 8:j].max()
    for m in range(j, min(j + 8, fin)):
        if (C[m] < ref) if dr == -1 else (C[m] > ref):
            e = C[m]
            stop = H[j:m + 1].max() if dr == -1 else L[j:m + 1].min()
            r = abs(stop - e)
            if r <= 0: return None
            for q in range(m + 1, min(m + 1 + 96, len(H))):
                if (H[q] >= stop) if dr == -1 else (L[q] <= stop): return -1.0, r
                if (L[q] <= e - 2 * r) if dr == -1 else (H[q] >= e + 2 * r): return 2.0, r
            q = min(m + 96, len(H) - 1)
            return ((e - C[q]) if dr == -1 else (C[q] - e)) / r, r
    return None


def mercado(sym, seed=7):
    d = load(sym)
    d.index = d.index.as_unit("ns")
    H, L, C = d.High.values, d.Low.values, d.Close.values
    T = d.index.asi8
    g = h4(d)
    est = estructuras(g)
    # rango de la semana anterior y ATR diario
    x = d.copy(); x.index = x.index + pd.Timedelta(hours=6)
    dd = x.resample("1D").agg({"High": "max", "Low": "min", "Close": "last"}).dropna()
    dd = dd[dd.index.dayofweek < 5]
    atr = (dd.High - dd.Low).rolling(14).mean().shift(1)
    wk = x.resample("W-FRI").agg({"High": "max", "Low": "min"}).dropna()
    weq = ((wk.High + wk.Low) / 2).shift(1)
    tdias = (dd.index - pd.Timedelta(hours=6)).asi8
    tsem = (wk.index - pd.Timedelta(days=4, hours=6)).asi8  # lunes de trading (domingo 18:00)

    def unidad(t):
        i = max(np.searchsorted(tdias, t, "right") - 1, 0)
        a = atr.iloc[i]
        if sym == "XAUUSD": return 100 * PIP[sym]
        return 0.25 * a if a == a else None

    def eq(t):
        i = np.searchsorted(tsem, t, "right") - 1
        return weq.iloc[i] if i >= 0 else np.nan

    rng = np.random.default_rng(seed)
    filas = []

    def evaluar(tipo, dr, lo, hi, tav, control):
        j0 = np.searchsorted(T, tav)
        if j0 >= len(T) or j0 < 1: return
        borde = lo if dr == -1 else hi
        # debe estar del lado opuesto al disponerse
        if (C[j0 - 1] >= borde) if dr == -1 else (C[j0 - 1] <= borde): return
        jfin = np.searchsorted(T, tav + VIDA)
        seg = H[j0:jfin] >= borde if dr == -1 else L[j0:jfin] <= borde
        w = np.where(seg)[0]
        if not len(w): return
        j = j0 + w[0]
        X = unidad(T[j])
        if not X: return
        fin = np.searchsorted(T, T[j] + H24)
        sp = spread(sym, borde)
        res = {}
        for k in (1, 2):
            r = carrera(H, L, j, fin, borde, dr, X, k)
            res[k] = r
        e_q = eq(T[j])
        zona = "premium" if (lo + hi) / 2 > e_q else "discount"
        cm = mss(H, L, C, T, j, dr, fin)
        filas.append(dict(tipo=("+" if dr == 1 else "-") + tipo, ctrl=control, zona=zona, dr=dr,
                          r1=res[1], r2=res[2], X=X, sp=sp, mss=cm[0] if cm else None,
                          mss_r=cm[1] if cm else None, t=T[j], mitad=1 if T[j] < SPLIT else 2))

    for tipo, dr, lo, hi, tav in est:
        evaluar(tipo, dr, lo, hi, tav, False)
        # control: nivel al azar del día anterior a la disponibilidad, misma dirección esperada
        a = np.searchsorted(T, tav - H24); b = np.searchsorted(T, tav)
        if b - a > 2:
            p = C[rng.integers(a, b)]
            evaluar(tipo, dr, p, p, tav, True)
    return pd.DataFrame(filas), est, g, d


def resumen(z, sym):
    if len(z) < 10: return dict(n=len(z))
    out = dict(n=len(z))
    for k, col in ((1, "r1"), (2, "r2")):
        r = z[col].fillna(0.0) - z.sp / z.X
        out[f"gana_1a{k}"] = round(100 * (z[col] == k).mean(), 1)
        out[f"R_1a{k}"] = round(r.mean(), 3)
    m = z.dropna(subset=["mss"])
    if len(m) >= 10:
        r = m.mss - m.sp / m.mss_r
        out.update(mss_n=len(m), mss_R=round(r.mean(), 3), mss_t=round(r.mean() / r.std(ddof=1) * np.sqrt(len(r)), 2),
                   mss_m1=round(r[m.mitad == 1].mean(), 3), mss_m2=round(r[m.mitad == 2].mean(), 3),
                   mss_gana=round(100 * (m.mss >= 2).mean(), 1),
                   mss_stop_pips=round(float(m.mss_r.median() / PIP.get(sym, PIP.get("BTCUSD", 1.0))), 0))
    return out


def lunes_martes(est, d, sym):
    """Semana: toques de lunes+martes a arrays H4 en premium (bajistas) o discount (alcistas)."""
    x = d.copy(); x.index = x.index.tz_localize(None) + pd.Timedelta(hours=6)
    x["td"] = x.index.normalize(); x["dow"] = x.td.dt.dayofweek
    x = x[x.dow < 5]
    x["sem"] = x.td - pd.to_timedelta(x.dow, unit="D")
    semanas = x.groupby("sem").agg(H=("High", "max"), L=("Low", "min"))
    eqp = ((semanas.H + semanas.L) / 2).shift(1)
    T = (x.index - pd.Timedelta(hours=6)).asi8
    Hs, Ls = x.High.values, x.Low.values
    filas = []
    ests = pd.DataFrame(est, columns=["tipo", "dr", "lo", "hi", "tav"])
    for s, b in x.groupby("sem"):
        if s not in eqp or eqp[s] != eqp[s]: continue
        mt = b[b.dow <= 1]; wf = b[b.dow >= 2]
        if len(mt) < 40 or len(wf) < 100: continue
        t0, t1 = (mt.index[0] - pd.Timedelta(hours=6)).value, (mt.index[-1] - pd.Timedelta(hours=6)).value
        e = eqp[s]
        viv = ests[(ests.tav <= t1) & (ests.tav >= t0 - VIDA)]
        hiMT, loMT = mt.High.max(), mt.Low.min()
        bear = viv[(viv.dr == -1) & ((viv.lo + viv.hi) / 2 > e) & (viv.lo <= hiMT) & (viv.lo > e)]
        bull = viv[(viv.dr == 1) & ((viv.lo + viv.hi) / 2 < e) & (viv.hi >= loMT) & (viv.hi < e)]
        # solo cuenta si el toque fue en lunes-martes (aproximación: el extremo de lun-mar llegó a la zona)
        sesgo = 0
        if len(bear) and not len(bull): sesgo = -1
        elif len(bull) and not len(bear): sesgo = 1
        cmt = mt.Close.iloc[-1]
        fav = (wf.Close.iloc[-1] - cmt) * (sesgo if sesgo else 1)
        nuevo = (wf.Low.min() < loMT) if sesgo == -1 else (wf.High.max() > hiMT) if sesgo == 1 else None
        filas.append(dict(sem=s, sesgo=sesgo, fav=fav > 0, nuevo=nuevo, mitad=1 if s < pd.Timestamp("2025-08-19") else 2,
                          baja=wf.Close.iloc[-1] < cmt, nlo=wf.Low.min() < loMT, nhi=wf.High.max() > hiMT))
    return pd.DataFrame(filas)


def main():
    out = {}
    for sym in MERCADOS:
        df, est, g, d = mercado(sym)
        res = {}
        for (tipo, zona, ctrl), z in df.groupby(["tipo", "zona", "ctrl"]):
            res[f"{tipo} {zona}{' CONTROL' if ctrl else ''}"] = resumen(z, sym)
        for ctrl, z in df.groupby("ctrl"):
            res["TODOS" + (" CONTROL" if ctrl else "")] = resumen(z, sym)
        for ctrl, z in df[((df.dr == -1) & (df.zona == "premium")) | ((df.dr == 1) & (df.zona == "discount"))].groupby("ctrl"):
            res["TODOS en su zona (framework)" + (" CONTROL" if ctrl else "")] = resumen(z, sym)
        lm = lunes_martes(est, d, sym)
        base_baja = round(100 * lm.baja.mean(), 1)
        lmr = {"semanas": len(lm), "base: mie-vie cierra abajo %": base_baja,
               "base: mie-vie nuevo bajo %": round(100 * lm.nlo.mean(), 1), "base: mie-vie nuevo alto %": round(100 * lm.nhi.mean(), 1)}
        for sg, z in lm[lm.sesgo != 0].groupby("sesgo"):
            nom = "bajista (premium)" if sg == -1 else "alcista (discount)"
            lmr[nom] = dict(n=len(z), a_favor_pct=round(100 * z.fav.mean(), 1), nuevo_extremo_pct=round(100 * (z.nlo if sg == -1 else z.nhi).mean(), 1),
                            extremo_contrario_pct=round(100 * (z.nhi if sg == -1 else z.nlo).mean(), 1),
                            m1=round(100 * z[z.mitad == 1].fav.mean(), 1), m2=round(100 * z[z.mitad == 2].fav.mean(), 1))
        res["LUNES-MARTES"] = lmr
        out[sym] = res
        print(f"\n== {sym}")
        for k, v in res.items():
            print(f"  {k:40s} {v}")
    json.dump(out, open("results/framework.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
