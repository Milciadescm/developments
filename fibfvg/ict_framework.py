"""Marco ICT / Smart Money del usuario (1 dic 2026), probado con datos:

A. "Diario = dirección, premium/descuento = entrada, 1 hora = ejecutar" con SMT (divergencia Nasdaq contra S&P):
   futuros por hora NQ y ES, jul 2024 - nov 2026.  Por día de Nueva York:
     sesgo diario   : cierre de ayer contra la mitad del rango de ayer (arriba = alcista) — o el sesgo semanal+mensual del bot
     rango          : máximo y mínimo de ayer; 50 % = equilibrio; arriba = premium, abajo = descuento
     SMT bajista    : entre 18:00 y 10:00 NY un índice supera el máximo de ayer y el otro NO (al revés para alcista)
     ejecución      : entrada a la apertura de la vela de 10:00 NY (la hora 9:30-10:30), solo a favor del sesgo, vendiendo en
                      premium / comprando en descuento; stop = extremo de la sesión 18:00-10:00 (+ costo); objetivo = la
                      liquidez del otro lado del rango de ayer (draw on liquidity) o 2R; salida a las 12:00 o 16:00 ("walk away")
   Se mide cada pieza: sin SMT, con SMT, cada índice, cada salida.
B. Tiempo y aperturas ("true opens"): apertura del día, la semana, el mes y el año como premium/descuento, y cómo decae el
   efecto del gap de apertura con el tiempo (1, 2, 5, 10, 20 días).  Diario 2006-2026, 5 mercados.
   Y como filtro del bot V2: ¿las compras en descuento frente a la apertura semanal/mensual ganan más?
C. Bonos del Tesoro (rendimiento a 10 años ^TNX, futuros ZN, dólar DXY) contra oro y plata: correlación, adelanto/retraso,
   y como filtro del bot Hold de oro y plata (2006-2026): comprar oro solo cuando los rendimientos bajan.
Mitades: 2025-08-19 (A, filtro V2) y 2016-01-01 (B, C).
    python -m fibfvg.ict_framework -> results/ict_framework.json
"""
import itertools
import json

import numpy as np
import pandas as pd

from .config import SYMBOLS
from .engines import atr, htf_bias, load, net_r
from .longhold import load_long

NY = "America/New_York"


def tstat(r):
    r = np.asarray(r, float)
    return round(float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))), 2) if len(r) > 2 and r.std() > 0 else None


def st(r, half=None):
    r = np.asarray(r, float)
    if len(r) < 5:
        return dict(n=len(r))
    out = dict(n=len(r), R=round(float(r.mean()), 3), t=tstat(r), aciertos=round(float((r > 0).mean() * 100)))
    if half is not None:
        half = np.asarray(half)
        out["mitad1"] = round(float(r[half == 1].mean()), 3) if (half == 1).sum() else None
        out["mitad2"] = round(float(r[half == 2].mean()), 3) if (half == 2).sum() else None
    return out


# ------------------------------------------------------------------ A. SMT + apertura de NY
def smt_study():
    es = load("data/US500F_H1.csv"); nq = load("data/NAS100F_H1.csv")
    es.index = es.index.tz_convert(NY); nq.index = nq.index.tz_convert(NY)
    d_es = load("data/US500_D1.csv"); d_nq = load("data/NAS100_D1.csv")
    bias_bot = {"ES": htf_bias(d_es), "NQ": htf_bias(d_nq)}
    split = pd.Timestamp("2025-08-19", tz=NY)
    key = lambda idx: (idx - pd.Timedelta(hours=18)).normalize()          # día de trading: 18:00 -> 17:00
    H = {"ES": es, "NQ": nq}
    days = {k: v.groupby(key(v.index)).agg(High=("High", "max"), Low=("Low", "min"), Close=("Close", "last")) for k, v in H.items()}
    cost = {"ES": 2 * SYMBOLS["US500"].spread, "NQ": 2 * SYMBOLS["NAS100"].spread}
    rows = []
    dates = sorted(set(days["ES"].index) & set(days["NQ"].index))
    for i in range(1, len(dates)):
        D, P = dates[i], dates[i - 1]
        win_s, win_e = D + pd.Timedelta(hours=18), D + pd.Timedelta(hours=34)   # 18:00 de la víspera -> 10:00 del día
        rec = {}
        ok = True
        for k in ("ES", "NQ"):
            h = H[k]; pre = h[(h.index >= win_s) & (h.index < win_e)]
            post = h[(h.index >= win_e) & (h.index < D + pd.Timedelta(hours=41))]   # 10:00 -> 17:00
            if len(pre) < 8 or len(post) < 2:
                ok = False; break
            pdH, pdL, pdC = days[k].loc[P, "High"], days[k].loc[P, "Low"], days[k].loc[P, "Close"]
            rec[k] = dict(pre=pre, post=post, pdH=pdH, pdL=pdL, mid=(pdH + pdL) / 2, bias=1 if pdC > (pdH + pdL) / 2 else -1,
                          took_hi=pre.High.max() > pdH, took_lo=pre.Low.min() < pdL)
            b = bias_bot[k]; bb = b[b.index <= D.tz_convert("UTC")]
            rec[k]["bias_bot"] = int(bb.w.iloc[-1]) if len(bb) and bb.w.iloc[-1] == bb.m.iloc[-1] else 0
        if not ok:
            continue
        smt_bear = rec["ES"]["took_hi"] != rec["NQ"]["took_hi"]
        smt_bull = rec["ES"]["took_lo"] != rec["NQ"]["took_lo"]
        for k in ("ES", "NQ"):
            r = rec[k]; post = r["post"]; e = post.Open.iloc[0]
            for bias_kind in ("diario", "semanal+mensual (bot)"):
                bias = r["bias"] if bias_kind == "diario" else r["bias_bot"]
                if bias == 0:
                    continue
                loc_ok = (e > r["mid"]) if bias < 0 else (e < r["mid"])         # vender en premium / comprar en descuento
                smt = smt_bear if bias < 0 else smt_bull
                stop = (r["pre"].High.max() if bias < 0 else r["pre"].Low.min())
                risk = abs(e - stop)
                if risk <= 0 or (stop - e) * (-bias) <= 0:
                    continue
                for tgt_kind, exit_h in itertools.product(("liquidez del otro lado", "2R"), (12, 16)):
                    tgt = (r["pdL"] if bias < 0 else r["pdH"]) if tgt_kind == "liquidez del otro lado" else e + bias * 2 * risk
                    if (tgt - e) * bias <= 0:
                        continue
                    res = None
                    seg = post[post.index < D + pd.Timedelta(hours=24 + exit_h)]
                    for _, b in seg.iterrows():
                        if (b.High >= stop) if bias < 0 else (b.Low <= stop):
                            res = -1.0; break
                        if (b.Low <= tgt) if bias < 0 else (b.High >= tgt):
                            res = abs(tgt - e) / risk; break
                    if res is None:
                        res = (seg.Close.iloc[-1] - e) * bias / risk if len(seg) else 0.0
                    rows.append(dict(dia=D, indice=k, sesgo=bias_kind, smt=bool(smt), premium_descuento=bool(loc_ok), objetivo=tgt_kind,
                                     salida=f"{exit_h}:00", R=res - cost[k] / risk, mitad=1 if D < split else 2))
    df = pd.DataFrame(rows)
    out = []
    for (ix, sb, tg, ex), g in df.groupby(["indice", "sesgo", "objetivo", "salida"]):
        for name, m in (("solo sesgo + hora", np.ones(len(g), bool)), ("+ premium/descuento", g.premium_descuento.values),
                        ("+ SMT", g.smt.values), ("+ premium/descuento + SMT (marco completo)", (g.premium_descuento & g.smt).values)):
            x = g[m]
            out.append(dict(indice=ix, sesgo=sb, objetivo=tg, salida=ex, filtro=name, **st(x.R.values, x.mitad.values),
                            por_semana=round(len(x) / ((df.dia.max() - df.dia.min()).days / 7), 2)))
    return out


# ------------------------------------------------------------------ B. aperturas y decaimiento del gap
def opens_study():
    split = pd.Timestamp("2016-01-01", tz="UTC")
    res = {}
    for s in SYMBOLS:
        d = load_long(s); d = d[d.index >= pd.Timestamp("2006-01-01", tz="UTC")]
        a = atr(d, 14).shift(1)
        wk = d.Open.groupby(d.index.to_period("W")).transform("first")
        mo = d.Open.groupby(d.index.to_period("M")).transform("first")
        yr = d.Open.groupby(d.index.to_period("Y")).transform("first")
        ret = (d.Close - d.Open) / a                                         # el día en ATR
        half = np.where(d.index < split, 1, 2)
        row = {}
        for name, ref in (("apertura semanal", wk), ("apertura mensual", mo), ("apertura anual", yr)):
            prem = d.Open > ref
            m = ref.notna() & a.notna() & (d.Open != ref)
            row[f"día en premium frente a la {name}"] = st(ret[m & prem].values, half[(m & prem).values])
            row[f"día en descuento frente a la {name}"] = st(ret[m & ~prem].values, half[(m & ~prem).values])
        gap = (d.Open - d.Close.shift(1)) / a
        dec = {}
        for h in (1, 2, 5, 10, 20):
            fwd = (d.Close.shift(-(h - 1)) - d.Open) / a                     # desde la apertura con gap, h días
            m = gap.notna() & fwd.notna() & (gap.abs() > 0.1)
            c = np.corrcoef(np.sign(gap[m]), fwd[m])[0, 1]
            cont = float((np.sign(fwd[m]) == np.sign(gap[m])).mean() * 100)
            dec[f"{h} días"] = dict(correlacion=round(float(c), 3), sigue_la_direccion_del_gap_pct=round(cont, 1), n=int(m.sum()))
        row["decaimiento del gap de apertura"] = dec
        res[s] = row
    return res


def v2_opens_filter():
    from . import fractal24
    from .prop24 import build
    fractal24.ENTRY_HOURS_NY = (8, 18)
    a, b = build(); fractal24.ENTRY_HOURS_NY = None
    tr = [t for t in a + b if t.symbol in ("BTCUSD", "US500", "NAS100")]
    split = pd.Timestamp("2025-08-19", tz="UTC")
    out = {}
    for ref_name, per in (("semanal", "W"), ("mensual", "M")):
        good, bad = [], []
        for t in tr:
            d = load(f"data/{t.symbol}_D1.csv")
            p = d[d.index.to_period(per) == t.entry_time.tz_convert(None).to_period(per)]
            if not len(p):
                continue
            o = p.Open.iloc[0]
            disc = (t.entry < o) if t.direction > 0 else (t.entry > o)          # comprar bajo la apertura / vender sobre ella
            (good if disc else bad).append((net_r(t), 1 if t.entry_time < split else 2))
        out[f"entrada en descuento frente a la apertura {ref_name}"] = st([x for x, _ in good], [h for _, h in good])
        out[f"entrada en premium frente a la apertura {ref_name}"] = st([x for x, _ in bad], [h for _, h in bad])
    return out


# ------------------------------------------------------------------ C. bonos del Tesoro contra oro y plata
def series(name):
    return load_long(name).Close


def yields_study():
    split = pd.Timestamp("2016-01-01", tz="UTC")
    tnx, zn, dxy = series("TNX"), series("ZN"), series("DXY")
    out = {}
    for s in ("XAUUSD", "XAGUSD", "US500", "NAS100", "BTCUSD"):
        p = load_long(s).Close
        df = pd.concat([np.log(p).diff().rename("m"), tnx.diff().rename("y"), np.log(zn).diff().rename("zn"), np.log(dxy).diff().rename("usd")], axis=1).dropna()
        row = dict(n_dias=len(df))
        for k in ("y", "zn", "usd"):
            same = df.m.corr(df[k]); lead = df.m.shift(-1).corr(df[k])
            h1 = df[df.index < split]; h2 = df[df.index >= split]
            name = {"y": "rendimiento 10 años", "zn": "futuro del bono (ZN)", "usd": "dólar (DXY)"}[k]
            row[name] = dict(correlacion_mismo_dia=round(float(same), 3), mitad1=round(float(h1.m.corr(h1[k])), 3), mitad2=round(float(h2.m.corr(h2[k])), 3),
                             predice_el_dia_siguiente=round(float(lead), 3))
        roll = df.m.rolling(60).corr(df.y)
        row["meses con correlación negativa (60 días) pct"] = round(float((roll < 0).mean() * 100))
        out[s] = row
    return out


def hold_yield_filter():
    from .plans import position_engine
    from .swaps import with_swaps
    split = pd.Timestamp("2016-01-01", tz="UTC")
    tnx = series("TNX")
    ch20 = tnx.diff(20)
    out = {}
    for s in ("XAUUSD", "XAGUSD"):
        tr = with_swaps(position_engine(s, load_long(s), "P2 chandelier", start="2006-01-01"))
        g = {"todas": [], "compras con rendimientos bajando (20 días)": [], "compras con rendimientos subiendo": [],
             "ventas con rendimientos subiendo": [], "ventas con rendimientos bajando": []}
        for t in tr:
            c = ch20[ch20.index <= t.entry_time]
            if not len(c) or np.isnan(c.iloc[-1]):
                continue
            x = (net_r(t), 1 if t.entry_time < split else 2)
            g["todas"].append(x)
            down = c.iloc[-1] < 0
            if t.direction > 0:
                g["compras con rendimientos bajando (20 días)" if down else "compras con rendimientos subiendo"].append(x)
            else:
                g["ventas con rendimientos subiendo" if not down else "ventas con rendimientos bajando"].append(x)
        out[s] = {k: st([a for a, _ in v], [b for _, b in v]) for k, v in g.items()}
    return out


def main():
    out = {}
    a = smt_study()
    out["A_smt_apertura_ny"] = a
    best = sorted([x for x in a if x.get("n", 0) >= 30 and x.get("mitad1") is not None and x.get("mitad2") is not None],
                  key=lambda x: -(x["t"] or -9))
    print("== A. SMT + apertura NY (mejores por t, n >= 30)")
    for x in best[:12]:
        print("  ", x)
    full = [x for x in a if x["filtro"].startswith("+ premium/descuento + SMT")]
    print("   marco completo:")
    for x in full:
        print("    ", x)
    out["B_aperturas"] = opens_study()
    print("== B. aperturas")
    for s, v in out["B_aperturas"].items():
        print(s, json.dumps(v, ensure_ascii=False))
    out["B_filtro_V2"] = v2_opens_filter()
    print("== B. filtro V2", json.dumps(out["B_filtro_V2"], ensure_ascii=False))
    out["C_bonos"] = yields_study()
    print("== C. bonos", json.dumps(out["C_bonos"], ensure_ascii=False))
    out["C_filtro_hold"] = hold_yield_filter()
    print("== C. filtro Hold", json.dumps(out["C_filtro_hold"], ensure_ascii=False))
    json.dump(out, open("results/ict_framework.json", "w"), indent=1, ensure_ascii=False, default=str)


if __name__ == "__main__":
    main()
