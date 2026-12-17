"""La sacudida diaria: ¿el día sacude arriba y abajo más que un mercado al azar? (11 dic 2026). Hipotético.

Día NY de 00:00 a 16:00 (apertura de medianoche -> cierre). Rango de Asia = 20:00-24:00 NY del día anterior.
Medidas por día:
  - toma los dos lados de Asia / del día anterior (PDH y PDL);
  - "Judas": en días que cierran arriba de la apertura, ¿el bajo del día llegó ANTES que el alto? (y espejo en días bajistas);
  - a qué hora (sesión) se hace el extremo contrario (el bajo en días alcistas).
Control al azar: los mismos días con las velas M15 del día barajadas (misma volatilidad, sin estructura de horario).
Predicción (lo que sirve para operar): a las 09:30 NY, si el día ya barrió un solo lado de Asia, ¿con qué frecuencia toma el otro lado
antes de las 16:00, y de qué lado cierra?
    python -m fibfvg.sacudida -> results/sacudida.json
"""
import json

import numpy as np
import pandas as pd

from .smt import load

NY = "America/New_York"
MERCADOS = ["XAUUSD", "XAGUSD", "NAS100", "US500", "BTCUSDT", "ETHUSDT"]


def sesion(h):
    return "Asia (20-24)" if h >= 20 or h < 0 else ("madrugada (00-02)" if h < 2 else ("Londres (02-05)" if h < 5 else
           ("05-09:30" if h < 9.5 else ("NY AM (09:30-12)" if h < 12 else "NY PM (12-16)"))))


def medir(o, h, l, c, asia_h, asia_l, pdh, pdl):
    """o: apertura; h, l, c: arrays M15 del día. Devuelve métricas del día."""
    ih, il = int(np.argmax(h)), int(np.argmin(l))
    arriba = c[-1] > o
    return dict(dos_asia=(h.max() > asia_h) and (l.min() < asia_l), dos_pd=(h.max() > pdh) and (l.min() < pdl),
                judas=(il < ih) if arriba else (ih < il), arriba=arriba, i_contra=il if arriba else ih)


def main(sym, rng):
    d = load(sym)
    d = d[d.index.dayofweek < 5] if sym in ("XAUUSD", "XAGUSD", "NAS100", "US500") else d
    dias = pd.Series(d.index.normalize()).unique()
    filas, ctrl, pred = [], [], []
    prev = None
    for dd in dias:
        dd = pd.Timestamp(dd)
        x = d[(d.index >= dd) & (d.index < dd + pd.Timedelta(hours=16))]
        a = d[(d.index >= dd - pd.Timedelta(hours=4)) & (d.index < dd)]
        p = d[(d.index >= dd - pd.Timedelta(hours=31)) & (d.index < dd - pd.Timedelta(hours=7))]   # día anterior 17:00-17:00
        if len(x) < 56 or len(a) < 12 or len(p) < 60: continue
        o = x.Open.iloc[0]
        h, l, c = x.High.values, x.Low.values, x.Close.values
        m = medir(o, h, l, c, a.High.max(), a.Low.min(), p.High.max(), p.Low.min())
        m["hora_contra"] = sesion((x.index[m["i_contra"]].hour + x.index[m["i_contra"]].minute / 60))
        m["mitad"] = 1 if dd < pd.Timestamp("2025-08-19", tz=NY) else 2
        filas.append(m)
        # control: barajar los movimientos M15 del día (cuerpo y mechas relativos al cierre anterior)
        cc = np.concatenate([[o], c])
        dr = np.diff(cc); up = h - np.maximum(cc[:-1], c); dn = np.minimum(cc[:-1], c) - l
        for _ in range(3):
            k = rng.permutation(len(dr))
            c2 = o + np.cumsum(dr[k]); o2 = np.concatenate([[o], c2[:-1]])
            h2 = np.maximum(o2, c2) + up[k]; l2 = np.minimum(o2, c2) - dn[k]
            ctrl.append(medir(o, h2, l2, c2, a.High.max(), a.Low.min(), p.High.max(), p.Low.min()))
        # predicción a las 09:30
        k930 = np.searchsorted(x.index, dd + pd.Timedelta(hours=9, minutes=30))
        if k930 < len(x):
            tomo_h, tomo_l = h[:k930].max() > a.High.max(), l[:k930].min() < a.Low.min()
            if tomo_h != tomo_l:
                lado = "alto" if tomo_h else "bajo"
                otro = (l[k930:].min() < a.Low.min()) if tomo_h else (h[k930:].max() > a.High.max())
                cierra_a_favor = (c[-1] > o) if tomo_h else (c[-1] < o)
                pred.append(dict(lado=lado, toma_el_otro=otro, cierra_del_lado_barrido=cierra_a_favor))
    f, g = pd.DataFrame(filas), pd.DataFrame(ctrl)
    pc = lambda s: round(100 * float(s.mean()), 1)
    res = dict(simbolo=sym, dias=len(f),
               toma_los_dos_lados_de_Asia_pct=pc(f.dos_asia), azar=pc(g.dos_asia),
               toma_PDH_y_PDL_pct=pc(f.dos_pd), azar_pd=pc(g.dos_pd),
               judas_pct=pc(f.judas), azar_judas=pc(g.judas),
               judas_mitades=[pc(f[f.mitad == 1].judas), pc(f[f.mitad == 2].judas)],
               hora_del_extremo_contrario=f.hora_contra.value_counts(normalize=True).mul(100).round(1).to_dict())
    pr = pd.DataFrame(pred)
    if len(pr):
        res["a_las_0930_ya_tomo_un_lado_de_Asia"] = dict(dias=len(pr), toma_el_otro_lado_pct=pc(pr.toma_el_otro),
                                                         cierra_del_lado_que_barrio_pct=pc(pr.cierra_del_lado_barrido))
    return res


if __name__ == "__main__":
    rng = np.random.default_rng(11)
    todo = {}
    for s in MERCADOS:
        r = main(s, rng); todo[s] = r
        print(json.dumps(r, ensure_ascii=False))
    json.dump(todo, open("results/sacudida.json", "w"), indent=1, ensure_ascii=False)
