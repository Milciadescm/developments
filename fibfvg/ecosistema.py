"""Ecosistema financiero sin cripto: GFT -> banco local -> broker de la cuenta real (14 dic 2026). Hipotético.

Decisión del 14 dic 2026: no hay Billetera 3 (cripto). Todo va al broker de la cuenta real o al banco.
Motor: fibfvg/proyeccion15_ultimate.py (Ultimate < $100K; desde $100K la mitad al perfil prudente, stop 10 %).
GFT: 0.6 % + 0.3 %, máximo 10 cuentas, 65 % de la ganancia se cobra, quemadas 10 % / 5 % / 2 %.
Banco: rinde BANCO al año (supuesto de depósito a plazo; confirmar la tasa local).
Opciones:
  1 Todo al broker: lo que iba a cripto va al broker. Nada al banco.
  2 Banco + broker: los pagos de GFT llegan al banco. Con menos de 10 cuentas: 50 % cuentas, 25 % broker, 25 % banco.
    Con 10: 70 % broker, 25 % banco, 5 % reserva para reponer quemadas. En el broker, la mitad que la regla deja fuera del bot
    se queda en el banco: el broker guarda como máximo la mitad del patrimonio (o $100K) y todo lo que tiene opera; el exceso
    pasa al banco cada mes y nunca vuelve (menos dinero expuesto al broker).
  3 Banco + broker + disfrutar: como la 2, más un sueldo personal = 30 % de los pagos de GFT de cada año, y desde que el banco
    pasa de $250K, además el 4 % del banco al año.
  4 Como la 3, pero el sueldo del 30 % empieza cuando ya hay 10 cuentas GFT (primero se completan las cuentas).
Sin impuestos (apartarlos con un contador local). Escenarios: Pesimista, Conservador, Base (Optimista en el JSON).
    python -m fibfvg.ecosistema -> results/ecosistema.json
"""
import json

from .proyeccion15 import COSTO, CUENTA, MAXC, PARTE
from .proyeccion15_ultimate import ESC, TOPE, crecer

BANCO = 0.03
HITOS = (2027, 2028, 2029, 2031, 2036, 2041)


def crecer_bot(b, bco, gu, gp, banco_anual):
    """Opciones 2 y 3, mes a mes: todo lo que está en el broker opera (Ultimate < $100K, prudente desde $100K);
    si el broker pasa de la mitad del patrimonio (y de $100K), el exceso se pasa al banco. El banco nunca vuelve al broker."""
    for _ in range(12):
        b *= (1 + (gu if b < TOPE else gp)) ** (1 / 12)
        bco *= (1 + banco_anual) ** (1 / 12)
        tope = max(TOPE, (b + bco) / 2)
        if b > tope: bco += b - tope; b = tope
    return b, bco


def correr(e, op):
    acc, brk, bco, res, goce, llego = 1.0, 2_500.0, 0.0, 0.0, 0.0, False
    filas = []
    for y in range(15):
        pago = acc * CUENTA * e["prop"][y] * PARTE
        acc -= acc * e["quema"] if e["prop"][y] > 0 else acc
        if op == 1: brk = crecer(brk, e["ult"][y], e["prud"][y])
        else: brk, bco = crecer_bot(brk, bco, e["ult"][y], e["prud"][y], BANCO)
        sueldo = 0.0
        bruto = pago
        if (op == 3 or (op == 4 and llego)) and pago > 0:
            sueldo = 0.30 * pago; pago -= sueldo
        if pago > 0 and acc + 0.01 < MAXC:
            compra = 0.5 * pago; n = min(compra // COSTO, MAXC - int(acc)); acc += n
            sobra = compra - n * COSTO
            if op == 1: brk += 0.5 * pago + sobra
            else: brk += 0.25 * pago + sobra; bco += 0.25 * pago
        elif pago > 0:
            res += 0.05 * pago
            rep = min(MAXC - acc, res // COSTO); acc += rep; res -= rep * COSTO
            if op == 1: brk += 0.95 * pago
            else: brk += 0.70 * pago; bco += 0.25 * pago
        if op >= 3 and bco > 250_000:
            s2 = 0.04 * bco; bco -= s2; sueldo += s2
        goce += sueldo
        llego = llego or acc + 0.01 >= MAXC
        filas.append(dict(anio=2027 + y, cuentas_gft=int(acc), pagos_gft=round(bruto),
                          broker=round(brk), banco=round(bco), reserva_quemadas=round(res), sueldo_del_anio=round(sueldo),
                          disfrutado_acumulado=round(goce), patrimonio=round(brk + bco + res)))
    return filas


def main():
    out = dict(banco_rinde=BANCO, nota="hipotético; sin impuestos; sin cripto")
    nombres = {1: "1 Todo al broker", 2: "2 Banco + broker", 3: "3 Banco + broker + disfrutar",
                4: "4 Banco + broker + disfrutar desde 10 cuentas"}
    for esc in ("Pesimista", "Conservador", "Base", "Optimista"):
        out[esc] = {}
        for op, nom in nombres.items():
            f = correr(ESC[esc], op); out[esc][nom] = f
            if esc == "Optimista": continue
            print(f"\n{esc} | {nom}")
            for r in f:
                if r["anio"] in HITOS:
                    print(f"  {r['anio']}: GFT {r['cuentas_gft']} pagos ${r['pagos_gft']:,} | broker ${r['broker']:,} banco ${r['banco']:,} "
                          f"| patrimonio ${r['patrimonio']:,} | sueldo ${r['sueldo_del_anio']:,} acumulado ${r['disfrutado_acumulado']:,}")
    json.dump(out, open("results/ecosistema.json", "w"), indent=1)


if __name__ == "__main__":
    main()
