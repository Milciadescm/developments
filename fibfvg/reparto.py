"""Ruta de retención de capital: reparto de cada pago de GFT en inversión / ahorro / gastos (14 dic 2026). Hipotético.

Cada pago de GFT (cada 14 días) llega al banco y se reparte:
  inversión -> primero compra cuentas GFT ($760) hasta 10; con 10 cuentas, 5 % de la inversión va a la reserva de quemadas;
               el resto al broker de la cuenta real (Ultimate < $100K, prudente desde $100K).
  ahorro    -> banco (patrimonio guardado, 3 %/año supuesto, nunca vuelve al broker; garantía de deuda <= 1/3).
  gastos    -> para disfrutar (sale del sistema).
El broker guarda como máximo la mitad del patrimonio (o $100K); el exceso pasa al banco cada mes (fibfvg/ecosistema.crecer_bot).
Repartos probados: fijos (50/25/25, 60/25/15, 70/20/10) y escalonados por patrimonio; el C además gasta el 4 % del banco
al año desde $500K de patrimonio (regla del 4 %: el banco rinde 3 %, así que baja despacio).
    python -m fibfvg.reparto -> results/reparto.json
"""
import json

from .ecosistema import BANCO, crecer_bot
from .proyeccion15 import COSTO, CUENTA, MAXC, PARTE
from .proyeccion15_ultimate import ESC

REPARTOS = {
    "50/25/25 fijo": lambda pat, llego: (0.50, 0.25, 0.25),
    "60/25/15 fijo": lambda pat, llego: (0.60, 0.25, 0.15),
    "70/20/10 fijo": lambda pat, llego: (0.70, 0.20, 0.10),
    "Escalonado A: 80/15/5 hasta 10 cuentas, luego 50/25/25":
        lambda pat, llego: (0.50, 0.25, 0.25) if llego else (0.80, 0.15, 0.05),
    "Escalonado B: 80/15/5 hasta 10 cuentas; 60/20/20 hasta $250K; 40/30/30 desde $250K":
        lambda pat, llego: (0.80, 0.15, 0.05) if not llego else (0.60, 0.20, 0.20) if pat < 250_000 else (0.40, 0.30, 0.30),
    "Escalonado C: como B + desde $500K de patrimonio, gastar 4 % del banco al año":
        lambda pat, llego: (0.80, 0.15, 0.05) if not llego else (0.60, 0.20, 0.20) if pat < 250_000 else (0.40, 0.30, 0.30),
}
CUATRO = ("Escalonado C",)


def correr(e, regla, cuatro=False):
    acc, brk, bco, res, goce, llego = 1.0, 2_500.0, 0.0, 0.0, 0.0, False
    filas = []
    for y in range(15):
        pago = acc * CUENTA * e["prop"][y] * PARTE
        acc -= acc * e["quema"] if e["prop"][y] > 0 else acc
        brk, bco = crecer_bot(brk, bco, e["ult"][y], e["prud"][y], BANCO)
        inv_p, aho_p, gas_p = regla(brk + bco + res, llego)
        gasto = gas_p * pago; bco += aho_p * pago; inv = inv_p * pago
        if pago > 0:
            if acc + 0.01 < MAXC:
                n = min(inv // COSTO, MAXC - int(acc)); acc += n; inv -= n * COSTO
            else:
                res += 0.05 * inv; inv *= 0.95
                rep = min(MAXC - acc, res // COSTO); acc += rep; res -= rep * COSTO
            brk += inv
        if cuatro and brk + bco + res >= 500_000:
            g4 = 0.04 * bco; bco -= g4; gasto += g4
        goce += gasto
        llego = llego or acc + 0.01 >= MAXC
        filas.append(dict(anio=2027 + y, cuentas=int(acc), pagos_gft=round(pago), broker=round(brk), banco=round(bco),
                          patrimonio=round(brk + bco + res), gastos_del_anio=round(gasto), gastos_acumulados=round(goce)))
    return filas


def main():
    out = {}
    for esc in ("Conservador", "Base"):
        out[esc] = {}
        print(f"\n{esc}  (patrimonio 2031 / 2036 / 2041 | gastos por año 2030 / 2036 / 2041 | gastos acumulados | 10 cuentas en)")
        for nom, regla in REPARTOS.items():
            f = correr(ESC[esc], regla, nom.startswith(CUATRO)); out[esc][nom] = f
            a = {r["anio"]: r for r in f}
            diez = next((r["anio"] for r in f if r["cuentas"] >= MAXC), None)
            print(f"  {nom[:60]:60s} ${a[2031]['patrimonio']:>9,} ${a[2036]['patrimonio']:>10,} ${a[2041]['patrimonio']:>10,} | "
                  f"${a[2030]['gastos_del_anio']:>7,} ${a[2036]['gastos_del_anio']:>7,} ${a[2041]['gastos_del_anio']:>7,} | ${a[2041]['gastos_acumulados']:>8,} | {diez}")
    json.dump(out, open("results/reparto.json", "w"), indent=1)


if __name__ == "__main__":
    main()
