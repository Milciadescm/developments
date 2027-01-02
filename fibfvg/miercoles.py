"""¿El miércoles marca el mínimo de la semana? (16 dic 2026). Hipotético. Oro y BTC, velas M15 de IC desde sep 2022 (hora NY).

Caso del día: lunes-miércoles bajando, el miércoles hace el mínimo de la semana y toca el mínimo de la semana anterior.
Mide: % de semanas en que el miércoles fue el mínimo, % con viernes cerrando sobre el cierre del miércoles, pips miércoles->viernes,
subida y bajada máximas jueves-viernes desde el cierre del miércoles.
    python -m fibfvg.miercoles <carpeta con data/ic>
"""
import sys

import pandas as pd

PIP = {"XAUUSD": 0.1, "BTCUSD": 1.0}


def main(carpeta):
    for sym in PIP:
        d = pd.read_csv(f"{carpeta}/data/ic/{sym}_M15.csv", index_col=0, parse_dates=True)
        d.index = pd.to_datetime(d.index, utc=True).tz_convert("America/New_York")
        dd = d.resample("D").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
        dd = dd[dd.index.dayofweek < 5]; dd["wk"] = dd.index.tz_localize(None).to_period("W-SUN")
        rows, prevlow = [], None
        for _, g in dd.groupby("wk"):
            if set(g.index.dayofweek) != {0, 1, 2, 3, 4}: prevlow = g.Low.min(); continue
            mon, wed, fri = g.iloc[0], g.iloc[2], g.iloc[4]
            rows.append(dict(caida=wed.Close < mon.Open and wed.Low <= g.iloc[:3].Low.min(), toca=prevlow is not None and wed.Low <= prevlow,
                             wed_es_min=wed.Low <= g.Low.min(), wed_fri=(fri.Close - wed.Close) / PIP[sym],
                             max_up=(g.iloc[3:].High.max() - wed.Close) / PIP[sym], max_dn=(wed.Close - g.iloc[3:].Low.min()) / PIP[sym]))
            prevlow = g.Low.min()
        r = pd.DataFrame(rows)
        for nom, s in (("todas", r), ("lun-mie bajando", r[r.caida]), ("y toca el mínimo de la semana anterior", r[r.caida & r.toca])):
            print(sym, nom, dict(n=len(s), mie_minimo_pct=round(100 * s.wed_es_min.mean()), vie_sobre_mie_pct=round(100 * (s.wed_fri > 0).mean()),
                                 mie_vie_mediana_pips=round(s.wed_fri.median()), subida_max_mediana=round(s.max_up.median()),
                                 bajada_max_mediana=round(s.max_dn.median())))


if __name__ == "__main__":
    main(sys.argv[1])
