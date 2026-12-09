"""Pips: medida obligatoria en todas las pruebas y operaciones (regla del 9 dic 2026).
Convención de la casa (la misma de threeway/edgebook/goldsilver):
    oro XAUUSD 1 pip = 0.10 · plata XAGUSD 1 pip = 0.01 · BTCUSD 1 pip = 1.0 · US500 y NAS100 1 pip = 0.1
Valor de 1 pip con 1.00 lote = contrato x pip (fibfvg/config.SYMBOLS):
    oro $10 · plata $50 · BTC $1 · US500 $0.10 · NAS100 $0.10
Cada prueba guarda por operación: stop_pips (distancia al stop), obj_pips_<objetivo> (distancia al objetivo) y
pips_<objetivo> (resultado en pips, antes de spread y swaps; el spread se muestra aparte en pips).
El lotaje será la siguiente medida (lote = riesgo en $ / (stop_pips x valor_pip))."""
import numpy as np
from .config import SYMBOLS

PIP = {"XAUUSD": 0.1, "XAGUSD": 0.01, "BTCUSD": 1.0, "US500": 0.1, "NAS100": 0.1}
VALOR_PIP = {s: SYMBOLS[s].contract * p for s, p in PIP.items()}          # USD por pip con 1.00 lote
SPREAD_PIPS = {s: SYMBOLS[s].spread / p for s, p in PIP.items()}


def pips(sym, diff):
    return diff / PIP[sym]


def pipstat(z, col):
    """Resumen en pips de un grupo de operaciones (columnas stop_pips, obj_pips_<col>, pips_<col>)."""
    if not len(z) or f"pips_{col}" not in z: return {}
    if "sym" in z and z.sym.nunique() > 1: return dict(pips="ver por mercado (un pip vale distinto en cada mercado)")
    p = z[f"pips_{col}"].astype(float); out = dict(stop_pips_mediana=round(float(z.stop_pips.median())),
        pips_media=round(float(p.mean()), 1), pips_ganadora_media=round(float(p[p > 0].mean())) if (p > 0).any() else None,
        pips_perdedora_media=round(float(p[p <= 0].mean())) if (p <= 0).any() else None, pips_total=round(float(p.sum())))
    if f"obj_pips_{col}" in z: out["objetivo_pips_mediana"] = round(float(z[f"obj_pips_{col}"].median()))
    syms = z.sym.unique() if "sym" in z else []
    if len(syms) == 1: out["valor_pip_1_lote"] = VALOR_PIP[syms[0]]; out["spread_pips"] = round(SPREAD_PIPS[syms[0]], 1)
    return out
