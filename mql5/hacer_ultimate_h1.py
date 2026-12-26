"""Crea los EAs H1 y M15 listos para el Probador a partir de los EAs de mql5/: mismo código, solo cambian los valores por defecto.

    python mql5/hacer_ultimate_h1.py -> descargas/CC_UltimateC_H1/*.mq5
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

# piezas M15 aprobadas: mismos valores que los presets del Probador
for nom, ea, preset in (("M15_F2F_USTEC", "CC_FVG2FVG", "UltimateC_USTEC_F2F_M15"), ("M15_F2F_US500", "CC_FVG2FVG", "UltimateC_US500_F2F_M15"),
                        ("M15_Oro_AMD", "CC_M1_Asistente", "UltimateC_XAUUSD_AMD_M15")):
    s = open(os.path.join(REPO, f"mql5/{ea}.mq5"), encoding="utf-8").read()
    for l in open(os.path.join(REPO, f"descargas/CC_Ultimate_C/{preset}.set"), encoding="utf-8").read().splitlines():
        if not l or l.startswith(";"): continue
        k, v = l.split("=", 1)
        m = re.search(rf'^input\s+(\w+)\s+{k}\s*=\s*("[^"]*"|[^;]+);', s, flags=re.M); assert m, (nom, k)
        if m[1].startswith("ENUM_"):                        # solo Mode cambia; los demás ya valen eso o no se usan en AMD
            if k != "Mode": continue
            v = "MODE_CC_AMD"
        nuevo = f'"{v}"' if m[1] == "string" else v
        s = s[:m.start(2)] + nuevo + s[m.end(2):]
    L = s.split("\n"); L[1] = f"//|  Cueto & Co. - ULTIMATE C {nom} (valores ya puestos: no necesita preset)"
    open(os.path.join(DEST, f"CC_UltimateC_{nom}.mq5"), "w", encoding="utf-8-sig", newline="\r\n").write("\n".join(L))
