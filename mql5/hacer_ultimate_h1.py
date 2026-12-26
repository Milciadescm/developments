"""Crea los dos EAs H1 listos para el Probador a partir de CC_Mezcla.mq5: mismo código, solo cambian los valores por defecto.

    python mql5/hacer_ultimate_h1.py -> descargas/CC_UltimateC_H1/CC_UltimateC_H1_{Actual,Anterior}.mq5
"""
import os
import re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(REPO, "descargas/CC_UltimateC_H1")
COMUN = dict(l.split("=", 1) for l in open(os.path.join(REPO, "descargas/CC_Mezcla/Real_2500_Ultimate.set"), encoding="utf-8").read().splitlines()
             if l and not l.startswith(";"))
VERSIONES = {
    "Actual": dict(RiskProfile="UltimateC-Actual", SymbolsToTrade="BTCUSD", UseDailySetups="false", UseH4Setups="false", Magic="7714670"),
    "Anterior": dict(RiskProfile="UltimateC-Anterior", SymbolsToTrade="US500,USTEC,BTCUSD", Magic="7714770"),
}
base = open(os.path.join(REPO, "mql5/CC_Mezcla.mq5"), encoding="utf-8").read()
os.makedirs(DEST, exist_ok=True)
for nom, cambios in VERSIONES.items():
    s = base
    for k, v in {**COMUN, **cambios}.items():
        def pon(m):
            return m.group(1) + (f'"{v}"' if m.group(2).strip().startswith('"') else v) + ";"
        s, n = re.subn(rf'^(input\s+\w+\s+{k}\s*=\s*)("[^"]*"|[^;]+);', pon, s, flags=re.M)
        assert n == 1, (k, n)
    s, n = re.subn(r'const string BOT = "Mezcla";', f'const string BOT = "UltC{nom}";', s); assert n == 1
    L = s.split("\n"); L[1] = f"//|  Cueto & Co. - ULTIMATE C H1, version {nom.upper()} (valores ya puestos: no necesita preset)"
    open(os.path.join(DEST, f"CC_UltimateC_H1_{nom}.mq5"), "w", encoding="utf-8-sig", newline="\r\n").write("\n".join(L))
