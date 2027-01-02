"""Ciclo de venta a compra con los dos indicadores (15 dic 2026). Hipotético.

Lo que el usuario ve en el oro (14 dic): el precio sube a un -OB / FVG bajista en premium, barre un alto de sesión (KZP),
hace MSS bajista (ICT Concepts) y baja hasta el FVG / +OB de compra de abajo (objetivo de la venta). Ahí barre un bajo de sesión,
hace MSS alcista y vuelve a subir al FVG bajista de arriba (objetivo de la compra).

Indicadores (reimplementados por nosotros, no es código de LuxAlgo ni de TFO):
  KZP: liquidez = alto y bajo de la última ASIA (20-00 NY), LNDN (02-05), NYAM (09:30-11), NYPM (13:30-16) y del día anterior.
       Barrido = la vela pasa un nivel que aún no se había tocado desde que se formó.
  ICT Concepts: estructura con pivotes 5/1 (fibfvg/ict_indicators.structure); MSS = primer quiebre contra la estructura;
       FVG = bajo de la vela 3 > alto de la vela 1; OB = vela con el cuerpo más extremo entre el swing roto y el MSS.
Regla (M15, velas cerradas, espejo para ventas):
  1. Barrido de un nivel KZP.   2. MSS en las 16 velas siguientes.
  3. Entrada límite (válida 32 velas, se borra si antes toca el stop):
       FVG-B: borde del último FVG del desplazamiento, stop en el borde lejano - spread.
       FVG-A: misma entrada, stop en el extremo del barrido - spread.
       OB-A : borde del cuerpo del OB, stop en el extremo del barrido - spread.
  4. Objetivo: "FVG" = FVG contrario más cercano sin tocar (5 días) o "LIQ" = nivel KZP contrario más cercano sin tocar. >= 1R.
  5. Salida: objetivo, stop, 24 h o viernes 16:00 NY.
Filtros que se miden aparte: MSS dentro de killzone; "cadena" = la operación empieza (barrido) en las 24 h siguientes a que una
operación de la dirección contraria llegó a su objetivo (venta -> compra y compra -> venta, el ciclo que el usuario describe).
    python -m fibfvg.ciclo -> results/ciclo.json
"""
import json

import numpy as np
import pandas as pd

from .config import SYMBOLS
from .ict_indicators import structure
from .pips import PIP

NY = "America/New_York"
SPLIT = pd.Timestamp("2025-08-19", tz=NY)
MERCADOS = ["XAUUSD", "XAGUSD", "BTCUSD", "US500", "NAS100"]
SES = {"ASIA": (20 * 60, 24 * 60), "LNDN": (120, 300), "NYAM": (570, 660), "NYPM": (810, 960)}
MSS_MAX, ESPERA, MEMORIA, LIM = 16, 32, 480, 96


def cargar(sym):
    d = pd.read_csv(f"data/ic/{sym}_M15.csv", index_col=0, parse_dates=True)
    d.index = d.index.tz_convert(NY)
    return d[["Open", "High", "Low", "Close"]]


def sesiones(T):
    """id de sesión por vela (-1 = fuera) para las 4 killzones y para el día (17:00 a 17:00 NY)."""
    m = T.hour * 60 + T.minute
    out = {}
    for s, (a, b) in SES.items():
        dentro = (m >= a) & (m < b)
        dia = (T - pd.Timedelta(hours=4 if s == "ASIA" else 0)).normalize()      # Asia 20-24 pertenece a su propia fecha
        sid = pd.Series(np.where(dentro, dia.asi8, -1), index=T)
        out[s] = sid.values
    out["DIA"] = (T + pd.Timedelta(hours=7)).normalize().asi8                   # día de trading que cierra a las 17:00 NY
    return out


def niveles(L, ses):
    """Para cada sesión: bajo de la última sesión terminada y si aún no se tocó antes de la vela k. Devuelve lista de (nivel, vivo)."""
    n = len(L); res = []
    for s, sid in ses.items():
        lvl = np.full(n, np.nan); vivo = np.zeros(n, bool)
        cur_id, cur_lo, last_lo, minsince = None, np.inf, np.nan, np.inf
        for k in range(n):
            i = sid[k]
            if s == "DIA":
                if cur_id is not None and i != cur_id:      # el día terminó: su bajo es el nivel
                    last_lo, minsince = cur_lo, np.inf; cur_lo = np.inf
                cur_id = i
                lvl[k] = last_lo; vivo[k] = minsince >= last_lo
                cur_lo = min(cur_lo, L[k]); minsince = min(minsince, L[k])
            else:
                if i != -1:
                    if i != cur_id: cur_id, cur_lo = i, np.inf
                    cur_lo = min(cur_lo, L[k])
                    lvl[k] = last_lo; vivo[k] = minsince >= last_lo
                    minsince = min(minsince, L[k])
                else:
                    if cur_id is not None:                 # la sesión terminó en la vela anterior
                        last_lo, minsince, cur_id = cur_lo, np.inf, None
                    lvl[k] = last_lo; vivo[k] = minsince >= last_lo
                    minsince = min(minsince, L[k])
        res.append((lvl, vivo))
    return res


def kz(t):
    m = t.hour * 60 + t.minute
    return any(a <= m < b for a, b in SES.values())


def operaciones(sym, dr, retraso=2):
    """retraso: velas después del MSS en que todavía cuenta un FVG nuevo (2 = prueba original; 0 = el EA pone la orden al cierre del MSS).
    Con retraso > 0, 'tarde' marca las operaciones que el EA no alcanza (se llenan antes de que pase el retraso)."""
    d = cargar(sym)
    O, H, L, C = (d[c].values for c in ("Open", "High", "Low", "Close"))
    if dr == -1:
        O, H, L, C = -O, -L, -H, -C
    T = d.index; n = len(C); sp = SYMBOLS[sym].spread; pip = PIP[sym]
    ses = sesiones(T)
    bajos = niveles(L, ses)                            # liquidez que se barre (bajos en el espejo)
    altos = niveles(-H, ses)                           # liquidez contraria (altos): nivel = -valor
    _, ev = structure(H, L, C)
    mss = {i: js for i, side, js in ev if side == 1}
    mss_idx = np.array(sorted(mss))
    fav = np.where(L[2:] > H[:-2])[0] + 2
    con = np.where(H[2:] < L[:-2])[0] + 2; con_lo = H[con]
    out = []; libre = {}
    for k in range(10, n - 2):
        barrido = [lv[k] for lv, vv in bajos if vv[k] and not np.isnan(lv[k]) and L[k] < lv[k]]
        if not barrido: continue
        p = mss_idx.searchsorted(k + 1)
        if p >= len(mss_idx) or mss_idx[p] > k + MSS_MAX: continue
        m = int(mss_idx[p]); js = mss[m]
        s_low = L[k:m + 1].min()
        cands = fav[(fav >= k) & (fav <= m + retraso)]
        cands = [i for i in cands if H[i - 2] > s_low]
        seg = slice(min(js, k), m + 1)
        body_lo = np.minimum(O[seg], C[seg]); body_hi = np.maximum(O[seg], C[seg])
        kob = int(np.argmin(body_lo))
        entradas = {}
        if cands:
            i = cands[-1]
            entradas["FVG-B"] = (L[i], H[i - 2] - sp, max(m, i) + 1)
            entradas["FVG-A"] = (L[i], s_low - sp, max(m, i) + 1)
        entradas["OB-A"] = (body_hi[kob], s_low - sp, m + 1)
        for en, (e, stop, j0) in entradas.items():
            r = e - stop
            if r <= 2 * sp or e >= C[j0 - 1]: continue
            # objetivos
            tps = {}
            sel = (con >= m - MEMORIA) & (con <= m) & (con_lo > e)
            for c_i, lo in sorted(zip(con[sel], con_lo[sel]), key=lambda x: x[1]):
                if H[c_i + 1:m + 1].max(initial=-np.inf) < lo:
                    tps["FVG"] = lo; break
            liq = [-lv[m] for lv, vv in altos if vv[m] and not np.isnan(lv[m]) and -lv[m] > e]
            if liq: tps["LIQ"] = min(liq)
            # entrada límite
            j = None
            for q in range(j0, min(j0 + ESPERA, n)):
                if O[q] <= stop: break  # 26 dic 2026: antes se descartaba la vela que toca entrada Y stop (era una pérdida)
                if L[q] <= e: j = q; break
            if j is None: continue
            px = min(O[j], e); r = px - stop
            for tn, tp in tps.items():
                if tp - px < r or k < libre.get((en, tn), 0): continue
                R, x, hit = None, None, False
                fin = min(j + LIM, n - 1)
                if L[j] <= stop: R, x = -1.0, j
                else:
                    for q in range(j + 1, fin + 1):
                        t = T[q]
                        if t.dayofweek == 4 and t.hour >= 16: R, x = (C[q] - px) / r, q; break
                        if L[q] <= stop: R, x = -1.0, q; break
                        if H[q] >= tp: R, x, hit = (tp - px) / r, q, True; break
                    if R is None: x = fin; R = (C[x] - px) / r
                out.append(dict(sym=sym, dr=dr, en=en, obj=tn, t=T[j], t_barrido=T[k], salida=T[x], hit=hit, R=R - sp / r,
                                stop_pips=r / pip, obj_pips=(tp - px) / pip, pips=R * r / pip - sp / pip, kz=kz(T[m]),
                                mitad=1 if T[j] < SPLIT else 2, tarde=bool(retraso > 0 and j <= m + retraso), e=e, stop=stop, tp=tp, activa=T[j0], vence=T[min(j0 + ESPERA, n - 1)]))
                libre[(en, tn)] = x + 1
    return out


def cadena(ops):
    """marca las operaciones cuyo barrido llega en las 24 h siguientes a un objetivo cumplido en la dirección contraria."""
    df = pd.DataFrame(ops)
    df["cadena"] = False
    for (sym, en, obj), g in df.groupby(["sym", "en", "obj"]):
        for dr in (1, -1):
            hits = np.sort(g[(g.dr == -dr) & g.hit].salida.values)
            mine = g[g.dr == dr]
            if not len(hits): continue
            tb = mine.t_barrido.values
            p = np.searchsorted(hits, tb, side="right") - 1
            ok = (p >= 0) & ((tb - hits[np.maximum(p, 0)]) <= np.timedelta64(24, "h"))
            df.loc[mine.index[ok], "cadena"] = True
    return df


def con_m5(x):
    """Repite cada operación con velas M5 (orden real de stop y objetivo dentro de la vela M15). Solo donde hay M5."""
    res = []
    for (sym, dr), g in x.groupby(["sym", "dr"]):
        d = pd.read_csv(f"data/ic/{sym}_M5.csv", index_col=0, parse_dates=True); d.index = d.index.tz_convert(NY)
        O, H, L, C = (d[c].values for c in ("Open", "High", "Low", "Close"))
        if dr == -1: O, H, L, C = -O, -L, -H, -C
        T = d.index; sp = SYMBOLS[sym].spread
        for _, o in g.iterrows():
            if o.activa < T[0]: continue
            a, v = T.searchsorted(o.activa), T.searchsorted(o.vence)
            j = None
            for q in range(a, min(v, len(C))):
                if O[q] <= o.stop: break  # 26 dic 2026: antes se descartaba la vela que toca entrada Y stop (era una pérdida)
                if L[q] <= o.e: j = q; break
            if j is None: res.append(dict(o, R5=np.nan)); continue
            px = min(O[j], o.e); r = px - o.stop; R = None
            fin = min(T.searchsorted(T[j] + pd.Timedelta(hours=24)), len(C) - 1)
            if L[j] <= o.stop: R = -1.0
            else:
                for q in range(j + 1, fin + 1):
                    if T[q].dayofweek == 4 and T[q].hour >= 16: R = (C[q] - px) / r; break
                    if L[q] <= o.stop: R = -1.0; break
                    if H[q] >= o.tp: R = (o.tp - px) / r; break
                if R is None: R = (C[fin] - px) / r
            res.append(dict(o, R5=R - sp / r))
    return pd.DataFrame(res)


def resumen(x):
    if len(x) < 10: return dict(n=len(x))
    r = x.R.values; a = (x.t.max() - x.t.min()).days / 365.25 or 1
    top = np.sort(r)[:int(len(r) * 0.95)]
    return dict(n=len(r), por_anio=round(len(r) / a, 1), R=round(float(r.mean()), 3),
                t=round(float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))), 2), aciertos_pct=round(float((r > 0).mean() * 100), 1),
                mitad1=round(float(x[x.mitad == 1].R.mean()), 3) if (x.mitad == 1).any() else None,
                mitad2=round(float(x[x.mitad == 2].R.mean()), 3) if (x.mitad == 2).any() else None,
                sin_5pct_mejor=round(float(top.mean()), 3),
                stop_pips=round(float(x.stop_pips.median())), obj_pips=round(float(x.obj_pips.median())))


def cartera(x, riesgo=0.1):
    x = x.sort_values("t"); b = pk = 100_000.0; dd = 0; racha = peor = 0
    for R in x.R.values:
        b += 100_000 * riesgo / 100 * R; pk = max(pk, b); dd = max(dd, 1 - b / pk)
        racha = racha + 1 if R < 0 else 0; peor = max(peor, racha)
    a = (x.t.max() - x.t.min()).days / 365.25 or 1
    return dict(riesgo_pct=riesgo, anual_pct=round((b / 1e5 - 1) * 100 / a, 1), caida_pct=round(dd * 100, 1), peor_racha=peor)


def main():
    ops = []
    for sym in MERCADOS:
        for dr in (1, -1):
            ops += operaciones(sym, dr)
        print(sym, "listo", flush=True)
    df = cadena(ops)
    out = dict(nota="hipotético; M15 IC; indicadores reimplementados; un spread por operación; pips nunca se suman entre mercados")
    for en in ("FVG-B", "FVG-A", "OB-A"):
        for obj in ("FVG", "LIQ"):
            g = df[(df.en == en) & (df.obj == obj)]
            bloque = {}
            for filtro, h in (("todas", g), ("killzone", g[g.kz]), ("cadena", g[g.cadena]), ("cadena+killzone", g[g.cadena & g.kz])):
                bloque[filtro + " | TODOS"] = resumen(h)
                for sym in MERCADOS:
                    bloque[f"{filtro} | {sym}"] = resumen(h[h.sym == sym])
            out[f"{en} -> {obj}"] = bloque
            print(f"\n== entrada {en}, objetivo {obj}")
            for k_, v in bloque.items():
                if v.get("n", 0) >= 10:
                    print(f"  {k_:28s} n {v['n']:5d} ({v['por_anio']}/año) R {v['R']:+.3f} t {v['t']:+.2f} ac {v['aciertos_pct']}% "
                          f"m1 {v['mitad1']} m2 {v['mitad2']} sin5% {v['sin_5pct_mejor']} stop {v['stop_pips']} obj {v['obj_pips']}")
    # controles de la mejor variante: M5, cartera en $100K
    g = df[(df.en == "FVG-B") & (df.obj == "LIQ")]
    m5 = con_m5(g); out["control M5 FVG-B -> LIQ"] = {}
    print("\n== control M5 (mismas operaciones, desde jul 2025)")
    for sym in MERCADOS:
        h = m5[(m5.sym == sym)]; p_ = h.dropna(subset=["R5"])
        if len(p_) < 10: continue
        fila = dict(n=len(p_), sin_llenar_m5=int(h.R5.isna().sum()), R_m15=round(float(p_.R.mean()), 3), R_m5=round(float(p_.R5.mean()), 3),
                    t_m5=round(float(p_.R5.mean() / p_.R5.std(ddof=1) * np.sqrt(len(p_))), 2))
        out["control M5 FVG-B -> LIQ"][sym] = fila; print(" ", sym, fila)
    out["cartera FVG-B -> LIQ"] = {}
    print("\n== cartera FVG-B -> LIQ, $100K, riesgo fijo (desde 2024-01-23)")
    for nom, syms in (("NAS100", ["NAS100"]), ("XAUUSD", ["XAUUSD"]), ("NAS100+XAUUSD", ["NAS100", "XAUUSD"]),
                      ("NAS100+XAUUSD+US500", ["NAS100", "XAUUSD", "US500"])):
        h = g[g.sym.isin(syms) & (g.t >= pd.Timestamp("2024-01-23", tz=NY))]
        for f in (0.1, 0.25, 0.5):
            fila = cartera(h, f); out["cartera FVG-B -> LIQ"][f"{nom} {f}%"] = fila; print(" ", nom, fila)
    json.dump(out, open("results/ciclo.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
