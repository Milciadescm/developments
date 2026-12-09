"""Pedido del 9 dic 2026 (gráfico diario del Nasdaq): rango viejo (alto 26,399 / bajo 22,961.5, 0.5 = 24,680.25),
ruptura hacia arriba, carrera, y meses después el precio regresa al alto del rango roto y a su 0.5.
Medición en velas diarias (sin mirar el futuro):
- Rango = alto y bajo de los 60 días anteriores.  Ruptura alcista = cierre diario sobre el alto (bajista al revés).
  Solo la primera ruptura; la siguiente cuenta cuando el precio haya hecho un rango nuevo.
- Después de la ruptura: ¿cuánto corre (en tamaños de rango)?  ¿Vuelve a tocar el alto roto?  ¿Llega al 0.5 del rango?
  ¿Rompe el bajo del rango (falla completa)?  Días hasta cada cosa (media, mediana, mín, máx), hasta 250 días.
- Después de tocar el alto roto: ¿se respeta (vuelve a romper el extremo de la carrera antes de llegar al 0.5)?
    python -m fibfvg.rangeretest -> results/rangeretest.json"""
import json
import numpy as np, pandas as pd
SYMS = ("XAUUSD", "XAGUSD", "US500", "NAS100", "BTCUSD"); AGG = dict(Open="first", High="max", Low="min", Close="last")
LB = 60; HZ = 250


def desc(x):
    x = pd.Series(x, dtype=float).dropna()
    return dict(n=int(len(x)), media=round(float(x.mean()), 1), mediana=float(x.median()), min=int(x.min()), max=int(x.max())) if len(x) else dict(n=0)


def main():
    rows = []
    for s in SYMS:
        d = pd.read_csv(f"data/ic/{s}_M15.csv", index_col=0, parse_dates=True)
        d.index = d.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
        x = d.resample("1D").agg(AGG).dropna(); x = x[x.index.dayofweek < 5] if s != "BTCUSD" else x
        H, L, C = x.High.values, x.Low.values, x.Close.values; T = x.index; n = len(x); nxt = {1: 0, -1: 0}
        for j in range(LB, n):
            rh, rl = H[j-LB:j].max(), L[j-LB:j].min(); mid = (rh + rl) / 2; size = rh - rl
            for side, lvl, opp in ((1, rh, rl), (-1, rl, rh)):
                if j < nxt[side] or side * (C[j] - lvl) <= 0: continue
                nxt[side] = j + LB                                       # no contar la misma ruptura dos veces
                end = min(n, j + HZ); ext = C[j]; ext_i = j; r = dict(sym=s, side=side, t=str(T[j].date()), rango=round(size, 2))
                t_lvl = t_mid = t_fail = None; respeta = None
                for i in range(j + 1, end):
                    hi, lo = (H[i], L[i]) if side == 1 else (-L[i], -H[i])
                    if t_lvl is None and hi > side * ext: ext, ext_i = (H[i] if side == 1 else L[i]), i
                    if t_lvl is None and lo <= side * lvl: t_lvl = i - j; ext_at = ext; carrera = side * (ext - lvl) / size
                    if t_lvl is not None and respeta is None:
                        if lo <= side * mid: respeta = False
                        elif hi > side * ext_at: respeta = True
                    if t_mid is None and lo <= side * mid: t_mid = i - j
                    if t_fail is None and lo <= side * opp: t_fail = i - j; break
                r.update(dias_a_volver_al_nivel=t_lvl, dias_al_05=t_mid, dias_a_fallar=t_fail,
                         carrera_antes_de_volver=round(carrera, 2) if t_lvl else None,
                         carrera_maxima=round(side * ((H[j:end].max() if side == 1 else L[j:end].min()) - lvl) / size, 2), respeta=respeta,
                         completo=end - j >= HZ)
                rows.append(r)
    df = pd.DataFrame(rows); res = {}
    for scope in ("TODOS",) + SYMS:
        for side, sn in ((1, "alcista"), (-1, "bajista")):
            z = df[df.side == side] if scope == "TODOS" else df[(df.side == side) & (df.sym == scope)]
            if not len(z): continue
            back = z[z.dias_a_volver_al_nivel.notna()]
            res[f"{scope} | {sn}"] = dict(rupturas=len(z), vuelve_al_nivel_pct=round(z.dias_a_volver_al_nivel.notna().mean() * 100),
                dias_a_volver=desc(z.dias_a_volver_al_nivel), carrera_antes_de_volver_en_rangos=desc(back.carrera_antes_de_volver * 10) | {"nota": "x10"},
                llega_al_05_pct=round(z.dias_al_05.notna().mean() * 100), dias_al_05=desc(z.dias_al_05),
                falla_completa_pct=round(z.dias_a_fallar.notna().mean() * 100),
                respeta_tras_volver_pct=round((back.respeta == True).mean() * 100) if len(back) else None,
                rompe_05_tras_volver_pct=round((back.respeta == False).mean() * 100) if len(back) else None)
    json.dump(dict(resumen=res, rupturas=rows), open("results/rangeretest.json", "w"), indent=1, ensure_ascii=False, default=str)
    for k, v in res.items():
        print(k, {a: b for a, b in v.items()})
    print(df[df.sym == "NAS100"].tail(8).to_string())


if __name__ == "__main__":
    main()
