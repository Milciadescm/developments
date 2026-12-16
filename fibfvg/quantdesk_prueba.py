"""Prueba de la librería quant-formulas-trading (quantdesk, MIT) sobre nuestros backtests (16 dic 2026). Hipotético.

No es una estrategia: son fórmulas. Se aplican tres que pueden validar o mejorar resultados:
  1. Sharpe probabilístico y deflactado (Bailey y López de Prado): ¿la ventaja es real o suerte después de N ideas probadas?
  2. Kelly: el riesgo por operación que maximiza el crecimiento, según la distribución de R de cada estrategia.
  3. Volatilidad objetivo (EWMA de RiskMetrics): riesgo x (vol típica / vol de ayer), entre 0.5 y 1.5 (sin mirar el futuro:
     la vol usa cierres diarios hasta el día anterior a la entrada). Se mide con los 4 controles en GFT (P6 desde nov 2022 y
     desde 2017) y en la cuenta real (Ultimate).
    python -m fibfvg.quantdesk_prueba <carpeta largo3> -> results/quantdesk_prueba.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from quantdesk import risk as QR

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INI = pd.Timestamp("2017-01-01", tz="UTC"); NOV22 = pd.Timestamp("2022-11-01", tz="UTC")
FIN = pd.Timestamp("2026-12-05", tz="UTC")


def kelly_R(r):
    """f* que maximiza E[log(1 + f R)] (R en múltiplos del riesgo)."""
    r = np.asarray(r, float); fs = np.linspace(0.001, 0.5, 500)
    g = [np.mean(np.log1p(np.maximum(f * r, -0.999))) for f in fs]
    return float(fs[int(np.argmax(g))])


def vol_peso(sym, t_in, cache):
    if sym not in cache:
        from .engines import load
        d = load(f"data/{sym}_D1.csv"); c = d["Close"] if "Close" in d else d.iloc[:, 3]
        c.index = pd.to_datetime(c.index, utc=True)
        r = np.log(c).diff().dropna()
        v = pd.Series(QR.ewma_vol(r.values), index=r.index).shift(1)            # vol conocida antes del día
        cache[sym] = (v, v.rolling(250, min_periods=60).median().shift(1))
    v, med = cache[sym]
    i = v.index.searchsorted(t_in.normalize(), "right") - 1
    if i < 0 or np.isnan(v.iloc[i]) or np.isnan(med.iloc[i]): return 1.0
    return float(np.clip(med.iloc[i] / v.iloc[i], 0.5, 1.5))


def evaluar_gft(h, ini):
    from . import gft
    from .completo import stats
    from .gft_combo import dias
    d, tom, salt = dias([dict(r) for _, r in h.iterrows()], {"P24": 0.0075, "F2F": 0.002}, cap=0.01)
    T = pd.DataFrame(tom); st = stats(T)
    full = gft.account(d, 0.8, 5, None, 0.06, True, start=ini, end=FIN)
    eq = d.cumsum(); dd = float((eq.cummax() - eq).max() / 1000)
    return dict(R=st["R"], t=st["t"], antes=st["antes_2025_08_19"], despues=st["despues"], n=st["n"], caida_pct=round(dd, 2),
                pagado=full["paid"], quemada=full["breach"],
                pasa_4=bool(st["antes_2025_08_19"] > 0 and st["despues"] > 0 and st["t"] >= 2 and dd < 5))


def main(carpeta):
    os.chdir(carpeta)
    from .largo import ampliar
    ampliar(str(INI.date()), str(FIN.date()))
    from . import completo, completo_real
    from . import ultimate_real as U
    out = dict(nota="hipotético; ver encabezado de fibfvg/quantdesk_prueba.py")
    df = completo.construir()
    p6 = df[(df.sym != "BTCUSD") & ~((df.setup == "B") & (df.sym == "NAS100"))]
    p7 = df[(df.sym != "BTCUSD") & (df.setup != "B")]
    # 1) Sharpe probabilístico y deflactado, por operación
    out["sharpe"] = {}
    for nom, g in (("P6 GFT desde nov 2022", p6[p6.t_in >= NOV22]), ("P6 GFT desde 2017", p6[p6.t_in >= INI]),
                   ("P7 GFT desde 2017", p7[p7.t_in >= INI])):
        r = g.R.values; n = len(r)
        f = dict(operaciones=n, sharpe_por_op=round(float(r.mean() / r.std(ddof=1)), 3), PSR=round(QR.probabilistic_sharpe(r), 4))
        for N in (50, 200, 1000):
            f[f"DSR_{N}_ideas"] = round(QR.deflated_sharpe(r, N, 1.0 / n), 4)
        out["sharpe"][nom] = f; print(nom, f, flush=True)
    # 2) Kelly por estrategia
    _, _, _, con_f2f = completo_real.construir()
    oo = [o for o in con_f2f if NOV22 <= o[0] < FIN]
    out["kelly"] = {}
    for k in sorted({o[1] for o in oo}):
        r = [o[2] for o in oo if o[1] == k]
        out["kelly"][k] = dict(operaciones=len(r), R_medio=round(float(np.mean(r)), 3), kelly_pct=round(100 * kelly_R(r), 1),
                               medio_kelly_pct=round(50 * kelly_R(r), 1))
    for est in ("P24", "F2F"):
        r = p6[(p6.t_in >= NOV22) & (p6.est == est)].R.values
        out["kelly"][f"GFT {est}"] = dict(operaciones=len(r), R_medio=round(float(r.mean()), 3), kelly_pct=round(100 * kelly_R(r), 1),
                                          medio_kelly_pct=round(50 * kelly_R(r), 1))
    print("kelly", out["kelly"], flush=True)
    # 3) volatilidad objetivo en GFT
    cache = {}
    out["gft"] = {}
    for nom, base, ini in (("P6 desde nov 2022", p6[p6.t_in >= NOV22], NOV22), ("P6 desde 2017", p6[p6.t_in >= INI], INI),
                           ("P7 desde 2017", p7[p7.t_in >= INI], INI)):
        base = base.sort_values("t_in")
        vt = base.copy(); w = np.array([vol_peso(s, t, cache) for s, t in zip(vt.sym, vt.t_in)])
        vt["R"] = vt.R.values * w; vt["pips"] = vt.pips.values * w
        wn = w / w.mean(); vn = base.copy(); vn["R"] = vn.R.values * wn; vn["pips"] = vn.pips.values * wn   # mismo riesgo medio
        out["gft"][nom] = {"actual": evaluar_gft(base, ini), "vol objetivo": evaluar_gft(vt, ini),
                           "vol objetivo, mismo riesgo medio": evaluar_gft(vn, ini), "peso_medio": round(float(w.mean()), 3)}
        print(nom, out["gft"][nom], flush=True)
    # 4) cuenta real: Ultimate actual vs medio Kelly vs vol objetivo
    ULT = (dict(B24=4, BSLbtc=4.5, ORIoro=1.0, AMDoro=0.5, F2F=1.0), True, False)
    MK = ({k: v["medio_kelly_pct"] for k, v in out["kelly"].items() if not k.startswith("GFT")}, True, False)
    simb = {"B24": None}
    def con_vol(ops):
        res = []
        for t, k, r, mr, cx in ops:
            s = {"BSLbtc": "BTCUSD", "ORIoro": "XAUUSD", "AMDoro": "XAUUSD"}.get(k)
            w = vol_peso(s, t, cache) if s else 1.0
            res.append((t, k, r * w, mr, cx))
        return res
    out["real"] = {}
    anios = (FIN - NOV22).days / 365.25
    for nom, ops, cfg in (("Ultimate actual", oo, ULT), ("Medio Kelly (con freno)", oo, MK), ("Ultimate + vol objetivo (BTC y oro)", con_vol(oo), ULT)):
        b, dd, mes, n = U.jugar(ops, cfg, start=100_000)
        h = pd.Series(mes).sort_index(); m1 = h[h.index < "2025-08"]; 
        out["real"][nom] = dict(anual_pct=round(100 * ((b / 100_000) ** (1 / anios) - 1), 1), caida_pct=round(100 * dd, 1), operaciones=n,
                                riesgos=cfg[0])
        print(nom, out["real"][nom], flush=True)
    json.dump(out, open(os.path.join(REPO, "results/quantdesk_prueba.json"), "w"), indent=1, ensure_ascii=False, default=str)


if __name__ == "__main__":
    main(sys.argv[1])
