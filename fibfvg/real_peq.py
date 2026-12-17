"""Cuenta pequeña real (Billetera 2 en fase pequeña): bot CC-P1 Prop24 V2 con perfil REAL (Real_V2_Estandar_5pct.set):
BTC, S&P 500 y Nasdaq; entradas 08-18 NY; todo cerrado en 24 h; riesgo 5 % del saldo con freno (2 pérdidas seguidas -> mitad;
caída de 20 % desde el máximo -> 1 %); lote mínimo 0.01 solo si arriesga <= 7.5 %.  También 10 % con freno.
Saldos $500 / $1,000 / $1,500; resultados a 3, 6, 9 y 12 meses:
  a) 10,000 caminos remuestreando las operaciones reales de V2 (jul 2024 - nov 2026) a su ritmo real;
  b) historia: arranque en cada mes desde jul 2024 con las operaciones en su orden real.
Pips por mercado (stop y resultado medio).    python -m fibfvg.real_peq -> results/real_peq.json"""
import json
import numpy as np, pandas as pd
from .config import SYMBOLS
from .engines import net_r
from .v2_eval import PLANS, P3, step, trades
from .pips import PIP

H = (3, 6, 9, 12); N = 10_000


def main():
    tr = [t for t in trades((8, 18)) if t.symbol in P3 and t.entry_time >= pd.Timestamp("2024-07-01", tz="UTC")]
    tr.sort(key=lambda t: t.exit_time)
    r = np.array([net_r(t) for t in tr]); mr = np.array([abs(t.entry - t.stop) * SYMBOLS[t.symbol].contract * 0.01 for t in tr])
    ex = pd.DatetimeIndex([t.exit_time for t in tr])
    lam = len(tr) / ((tr[-1].entry_time - tr[0].entry_time).days / 30.44)
    res = dict(operaciones=len(tr), por_mes=round(lam, 1), R_media=round(float(r.mean()), 3), t=round(float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))), 2),
               gana_pct=round(float((r > 0).mean() * 100)), pips={}, montecarlo={}, historia={})
    for s in P3:
        z = [t for t in tr if t.symbol == s]
        stop = [abs(t.entry - t.stop) / PIP[s] for t in z]; rr = [net_r(t) * abs(t.entry - t.stop) / PIP[s] for t in z]
        res["pips"][s] = dict(operaciones=len(z), stop_pips_mediana=round(float(np.median(stop))), resultado_pips_media=round(float(np.mean(rr)), 1),
                              R_media=round(float(np.mean([net_r(t) for t in z])), 3))
    for start in (500, 1000, 1500):
        for plan in ("5 % con freno", "10 % con freno"):
            rng = np.random.default_rng(11); B = np.zeros((N, 13)); B[:, 0] = start
            for p in range(N):
                b, st = float(start), dict(losses=0, peak=float(start))
                for m in range(12):
                    for _ in range(rng.poisson(lam)):
                        i = rng.integers(len(r)); b = step(b, r[i], mr[i], PLANS[plan](b, st), st)
                    B[p, m + 1] = b
            key = f"${start:,} | {plan}"
            res["montecarlo"][key] = {f"{h} meses": dict(mediana=round(float(np.median(B[:, h]))), p10=round(float(np.percentile(B[:, h], 10))),
                                                          p90=round(float(np.percentile(B[:, h], 90))), en_perdida_pct=round(float((B[:, h] < start).mean() * 100)))
                                      for h in H}
            hist = {}
            for h in H:
                fins = []
                for m0 in pd.date_range(pd.Timestamp("2024-07-01", tz="UTC"), ex[-1] - pd.DateOffset(months=h), freq="MS"):
                    b, st = float(start), dict(losses=0, peak=float(start))
                    for i in np.where((ex >= m0) & (ex < m0 + pd.DateOffset(months=h)))[0]: b = step(b, r[i], mr[i], PLANS[plan](b, st), st)
                    fins.append(b)
                fins = np.array(fins)
                hist[f"{h} meses"] = dict(arranques=len(fins), mediana=round(float(np.median(fins))), peor=round(float(fins.min())), mejor=round(float(fins.max())),
                                          en_perdida_pct=round(float((fins < start).mean() * 100)))
            res["historia"][key] = hist
            print(key, "MC", res["montecarlo"][key], "\n   HIST", hist)
    print({k: res[k] for k in ("operaciones", "por_mes", "R_media", "t", "gana_pct", "pips")})
    json.dump(res, open("results/real_peq.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
