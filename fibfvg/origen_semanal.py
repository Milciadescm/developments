"""La vela semanal toma el alto (o bajo) de la semana anterior y regresa al punto de origen (13 dic 2026). Hipotético.

Caso que pidió el usuario (oro, 4 al 10 dic 2026): el impulso sale del bajo del jueves/viernes 4 dic (~3,631 spot), la semana
nueva toma el alto de la semana anterior el domingo, hace el alto con el FOMC del miércoles 9 y el jueves/viernes regresa hasta
~3,639 (a 84 pips del origen).

Prueba general, en tiempo real: en la primera vela M15 que rompe el alto de la semana anterior (PWH) se mide una carrera:
  - abajo: el nivel N (apertura semanal WO, mitad de la semana anterior EQ, u origen = bajo de los 2 días previos a la ruptura);
  - arriba: la misma distancia por encima del precio de ruptura.
Con precio al azar cada lado gana ~50 %. Si "regresa al origen" es una regla, el lado de abajo gana claramente más de 50 %.
Operación: venta en la ruptura, objetivo N, stop simétrico (1R = distancia), hasta el cierre del viernes o 24 h. Espejo en PWL.
    python -m fibfvg.origen_semanal -> results/origen_semanal.json
"""
import json

import numpy as np
import pandas as pd

from .smt import load, spread

SPLIT = pd.Timestamp("2025-08-19")
MERCADOS = ["XAUUSD", "XAGUSD", "NAS100", "US500", "BTCUSDT", "ETHUSDT"]


def carrera(H, L, i0, fin, e, abajo, arriba, dr):
    """dr = -1: ruptura alta, se vende (objetivo abajo). Devuelve 1 si toca el objetivo primero, -1 el stop, o el R al cierre."""
    for j in range(i0 + 1, fin):
        if dr == -1:
            if H[j] >= arriba: return -1.0
            if L[j] <= abajo: return 1.0
        else:
            if L[j] <= abajo: return -1.0
            if H[j] >= arriba: return 1.0
    return None


def mercado(sym):
    d = load(sym)
    t = d.index.tz_localize(None)
    td = (t + pd.Timedelta(hours=6)).normalize()
    ok = td.dayofweek < 5
    t, td = t[ok], td[ok]
    H, L, O, C = (d[c].values[ok] for c in ["High", "Low", "Open", "Close"])
    sem = td - pd.to_timedelta(td.dayofweek, unit="D")
    semanas = pd.Index(sem.unique())
    # rangos por semana y por día de trading
    dfw = pd.DataFrame({"H": H, "L": L, "O": O, "sem": sem}).groupby("sem").agg(H=("H", "max"), L=("L", "min"), O=("O", "first"))
    dfd = pd.DataFrame({"H": H, "L": L, "td": td}).groupby("td").agg(H=("H", "max"), L=("L", "min"))
    dias = dfd.index
    pos = np.searchsorted(sem.values, semanas.values)
    pos = np.append(pos, len(H))
    filas = []
    for k in range(1, len(semanas)):
        s, s0 = semanas[k], semanas[k - 1]
        if (s - s0).days != 7: continue
        pwh, pwl, wo = dfw.H[s0], dfw.L[s0], dfw.O[s]
        eq = (pwh + pwl) / 2
        a, b = pos[k], pos[k + 1]
        for dr, nivel in ((-1, pwh), (1, pwl)):
            hit = np.where(H[a:b] > nivel)[0] if dr == -1 else np.where(L[a:b] < nivel)[0]
            if not len(hit): continue
            i0 = a + hit[0]
            if i0 == a: continue  # gap de apertura: se ignora
            e = nivel
            # origen: extremo opuesto de los 2 días de trading anteriores al día de la ruptura
            di = dias.searchsorted(td[i0])
            prev = dfd.iloc[max(di - 2, 0):di]
            origen = prev.L.min() if dr == -1 else prev.H.max()
            for nom, N in (("WO", wo), ("EQ", eq), ("origen", origen)):
                dist = (e - N) if dr == -1 else (N - e)
                if dist <= 0: continue
                abajo, arriba = (N, e + dist) if dr == -1 else (e - dist, N)
                costo = spread(sym, e) / dist
                for lim, fin in (("semana", b), ("24h", min(b, np.searchsorted(t.values, (t[i0] + pd.Timedelta(hours=24)).to_datetime64())))):
                    r = carrera(H, L, i0, fin, e, abajo, arriba, dr)
                    if r is None:  # cierre a mercado
                        r = (e - C[fin - 1]) / dist if dr == -1 else (C[fin - 1] - e) / dist
                    filas.append(dict(sem=s, lado="PWH" if dr == -1 else "PWL", nivel=nom, lim=lim, R=r - costo,
                                      gana=r >= 1.0, pierde=r <= -1.0, dist=dist, mitad=1 if t[i0] < SPLIT else 2))
    return pd.DataFrame(filas)


def st(z):
    n = len(z)
    if n < 5: return dict(n=n)
    m, sd = z.R.mean(), z.R.std(ddof=1)
    return dict(n=n, gana_pct=round(100 * z.gana.mean(), 1), sigue_pct=round(100 * z.pierde.mean(), 1), R=round(m, 3), t=round(m / sd * np.sqrt(n), 2) if sd > 0 else None,
                m1=round(z[z.mitad == 1].R.mean(), 3), m2=round(z[z.mitad == 2].R.mean(), 3),
                dist_media=round(z.dist.mean(), 2))


def main():
    out = {}
    for sym in MERCADOS:
        df = mercado(sym)
        res = {}
        for (lado, nivel, lim), z in df.groupby(["lado", "nivel", "lim"]):
            res[f"{lado} -> {nivel} ({lim})"] = st(z)
        for (nivel, lim), z in df.groupby(["nivel", "lim"]):
            res[f"ambos -> {nivel} ({lim})"] = st(z)
        out[sym] = res
        print(f"\n== {sym}")
        for k, v in res.items():
            print(f"  {k:28s} {v}")
    json.dump(out, open("results/origen_semanal.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
