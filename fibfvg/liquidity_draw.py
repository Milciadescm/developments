"""Pedido del 9 dic 2026 (clase ICT): líneas rojas = liquidez de venta (bajos viejos: stops de los compradores),
líneas azules = liquidez de compra (altos viejos: stops de los vendedores).  El precio va a tocar esa liquidez y sigue.
Velas diarias.  Swing = fractal de 2 días a cada lado (se conoce 2 días después).  Liquidez viva = swing aún no tocado.
A) Atracción: cada día, desde el cierre, ¿qué se toca primero, la liquidez de compra más cercana (arriba) o la de venta
   (abajo)?  Se compara con lo que daría el azar (la más cercana gana en proporción a la distancia).  60 días máx.
B) Toma y vuelta ("turtle soup"): el día pasa un alto viejo pero cierra debajo -> venta al cierre, stop en el alto del día,
   objetivo la liquidez de venta más cercana.  Al revés para compras.
C) Toma y sigue: el día cierra más allá del alto viejo -> compra al cierre, stop en el bajo del día, objetivo la siguiente
   liquidez de compra.  Al revés para ventas.
Spread y swaps restados; 60 días máx.; mitades 2025-08-19.    python -m fibfvg.liquidity_draw -> results/liquidity_draw.json"""
import json
import numpy as np, pandas as pd
from .config import SYMBOLS
from .swaps import RATE
from .pips import PIP, pipstat
from .second_return import daily, SYMS
SPLIT = np.datetime64("2025-08-19"); HZ = 60


def stat(r, t):
    r = np.asarray(r, float); t = np.asarray(t, "datetime64[ns]")
    if len(r) < 5: return dict(n=len(r))
    eq = np.cumsum(r * 0.75); dd = float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq))
    return dict(n=len(r), R=round(r.mean(), 3), t=round(r.mean() / (r.std(ddof=1) / np.sqrt(len(r))), 2), gana=round((r > 0).mean() * 100),
                m1=round(r[t < SPLIT].mean(), 3), m2=round(r[t >= SPLIT].mean(), 3), caida=round(dd, 1))


def main():
    A, trades = [], []
    for s in SYMS:
        x = daily(s); O, H, L, C = (x[c].values for c in ("Open", "High", "Low", "Close")); T = x.index.values; n = len(x); sp = SYMBOLS[s].spread
        sh = [i for i in range(2, n - 2) if H[i] > H[i-2:i].max() and H[i] >= H[i+1:i+3].max()]
        sl = [i for i in range(2, n - 2) if L[i] < L[i-2:i].min() and L[i] <= L[i+1:i+3].min()]

        def alive(j, idx, P, up):          # niveles confirmados antes de j y no tocados hasta j-1
            out = []
            for k in idx:
                if k + 2 >= j: break
                seg = P[k+1:j]
                if (seg.max() if up else seg.min()) * (1 if up else -1) < P[k] * (1 if up else -1) or len(seg) == 0: out.append(P[k])
            return out

        def run(j, side, e, stop, tp):
            risk = side * (e - stop)
            if risk <= 0 or side * (tp - e) <= 0: return None
            px = None
            for i in range(j + 1, min(n, j + HZ)):
                if (L[i] <= stop) if side == 1 else (H[i] >= stop): px, ex = stop, i; break
                if (H[i] >= tp) if side == 1 else (L[i] <= tp): px, ex = tp, i; break
            if px is None: ex = min(n - 1, j + HZ - 1); px = C[ex]
            days = int((T[ex] - T[j]) / np.timedelta64(1, "D"))
            return (side * (px - e) - sp - e * RATE[s] * days / 365) / risk, side * (tp - e) / risk, side * (px - e) / PIP[s], risk / PIP[s], side * (tp - e) / PIP[s]

        for j in range(30, n - 1):
            bsl = alive(j, sh, H, True); ssl = alive(j, sl, L, False)
            above = [p for p in bsl if p > C[j]]; below = [p for p in ssl if p < C[j]]
            if above and below:
                b, a = min(above), max(below); first = None
                for i in range(j + 1, min(n, j + HZ)):
                    hb, ha = H[i] >= b, L[i] <= a
                    if hb and ha: break
                    if hb: first = 1; break
                    if ha: first = -1; break
                if first is not None:
                    A.append(dict(sym=s, t=T[j], arriba=first == 1, esperado=(C[j] - a) / (b - a)))
            # B y C: tomas de liquidez de este día (niveles vivos al empezar el día)
            for side, levels, up in ((1, bsl, True), (-1, ssl, False)):
                hit = [p for p in levels if (H[j] > p if up else L[j] < p)]
                if not hit: continue
                lvl = max(hit) if up else min(hit)
                if (C[j] < lvl) if up else (C[j] > lvl):            # toma y vuelta
                    opp = [p for p in (ssl if up else bsl) if (p < C[j] if up else p > C[j])]
                    if opp:
                        tp = max(opp) if up else min(opp); r = run(j, -side, C[j], H[j] if up else L[j], tp)
                        if r: trades.append(dict(sym=s, t=T[j], tipo="toma y vuelta", side=-side, R=r[0], RR=r[1], pips_R=r[2], stop_pips=r[3], obj_pips_R=r[4]))
                else:                                                # toma y sigue
                    nxt = [p for p in levels if (p > C[j] if up else p < C[j])]
                    if nxt:
                        tp = min(nxt) if up else max(nxt); r = run(j, side, C[j], L[j] if up else H[j], tp)
                        if r: trades.append(dict(sym=s, t=T[j], tipo="toma y sigue", side=side, R=r[0], RR=r[1], pips_R=r[2], stop_pips=r[3], obj_pips_R=r[4]))
    a = pd.DataFrame(A); df = pd.DataFrame(trades).sort_values("t"); res = {"atraccion": {}, "operaciones": {}}
    for scope in ("TODOS",) + SYMS:
        z = a if scope == "TODOS" else a[a.sym == scope]
        z = z.assign(cerca=np.where(z.esperado > 0.5, "más cerca arriba", "más cerca abajo"))
        res["atraccion"][scope] = dict(n=len(z), toca_arriba_primero_pct=round(z.arriba.mean() * 100, 1), azar_pct=round(z.esperado.mean() * 100, 1),
                                        la_mas_cercana_primero_pct=round(((z.esperado > 0.5) == z.arriba).mean() * 100, 1),
                                        azar_mas_cercana_pct=round(np.maximum(z.esperado, 1 - z.esperado).mean() * 100, 1))
        for tipo in ("toma y vuelta", "toma y sigue"):
            for side, sn in ((1, "compras"), (-1, "ventas")):
                w = df[(df.tipo == tipo) & (df.side == side)] if scope == "TODOS" else df[(df.tipo == tipo) & (df.side == side) & (df.sym == scope)]
                if len(w): res["operaciones"][f"{scope} | {tipo} | {sn}"] = stat(w.R, w.t) | pipstat(w, "R") | dict(RR_mediana=round(float(w.RR.median()), 2))
    json.dump(res, open("results/liquidity_draw.json", "w"), indent=1, ensure_ascii=False, default=float)
    for k, v in res["atraccion"].items(): print("ATRACCIÓN", k, v)
    for k, v in res["operaciones"].items(): print(k, v)


if __name__ == "__main__":
    main()
