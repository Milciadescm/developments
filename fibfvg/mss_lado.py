"""MSS M15 separado por lado: verde (compra) vs rojo (venta), 4 mercados, objetivo 2R y 3R. Pregunta del 11 dic 2026:
"si el MSS es verde, compra; si es rojo, vende". Hipotético. python -m fibfvg.mss_lado"""
import json
from . import ob_mss as O
out={}
for sym in ("XAUUSD","NAS100","US500","BTCUSD"):
    d=O.load(sym,"15min"); O.BPD=96; sg=O.senales(d)
    for R in (2,3):
        ops=[x for x in (O.simular(d,s,"mss",sym,R) for s in sg) if x and x["mss"]]
        for lado in ("compra","venta"):
            z=[x for x in ops if x["lado"]==lado]
            out[f"{sym} {R}R {lado}"]=O.st(z); out[f"{sym} {R}R {lado} +sesgo"]=O.st([x for x in z if x["sesgo"]]); print(sym,R,lado,out[f"{sym} {R}R {lado}"])
json.dump(out,open("results/mss_lado.json","w"),indent=1,default=float)
