"""Proyección a 15 años con la mezcla (Bot 24 h + BSL BTC), dic 2026 -> dic 2041 (13 dic 2026). Hipotético.

Dos carteras, separadas y luego juntas, año por año.
1) Cueto & Co. Real ($2,500, sin aportes): crece al ritmo de la mezcla de $2,500 (fibfvg/mezcla2500.py, Monte Carlo 3 años:
   10 % peor 12.4 %/año, mediana 21.9 %, 10 % mejor 33.8 %). Regla de la Billetera 2: desde $100K solo la mitad se opera con
   el bot (la otra mitad no rinde aquí). Oro y plata desde $5K no se cuentan (sería ganancia extra, no probada en vivo).
2) Cueto & Co. Prop (GFT $100K, mezcla 0.6 % + 0.3 %): ganancia de la cuenta 5.2 % / 9.9 % / 11.2 % al año
   (fibfvg/balance.py: Monte Carlo 10 % peor, mediana, mitad 1). Lo que cobra Cueto & Co. = 65 % de esa ganancia
   (relación observada entre los pagos del backtest de GFT, $6,654 al año, y la ganancia de la cuenta, 10.2 %).
   Cuentas quemadas al año: 10 % / 5 % / 2 % (la caída del 95 % bajó de 7.6 % a 4.9 %).
   Reparto de los pagos (CLAUDE.md): con menos del máximo 50 % compra cuentas ($760), 25 % Billetera 2, 25 % cripto;
   en el máximo: 70 % Billetera 2, 25 % cripto, 5 % reserva para reponer quemadas.
   Máximo: 10 cuentas a nombre del usuario (decisión del 13 dic 2026). Otras personas operan sus propias cuentas con el bot y
   pagan el 20 % anual de lo que cobran; se muestra aparte por cada 10 cuentas de clientes (no se suma al total).
Escenario pesimista: la ventaja desaparece en vivo después del primer año (todo rinde 0 % desde 2028).
Sin impuestos ni retiros personales. Cripto (Billetera 3) se deja sin rendimiento.
    python -m fibfvg.proyeccion15 -> results/proyeccion15.json
"""
import json

ESC = {
    "Pesimista": dict(real=[0.124] + [0.0] * 14, prop=[0.052] + [0.0] * 14, quema=1.0),
    "Conservador": dict(real=[0.124] * 15, prop=[0.052] * 15, quema=0.10),
    "Base": dict(real=[0.219] * 15, prop=[0.099] * 15, quema=0.05),
    "Optimista": dict(real=[0.338] * 15, prop=[0.112] * 15, quema=0.02),
}
COSTO, PARTE, CUENTA = 760, 0.65, 100_000
MAXC = 10        # máximo de cuentas GFT a nombre del usuario (13 dic 2026)
CUOTA = 0.20     # cobro anual a otras personas: 20 % de lo que cobran de sus cuentas (requiere asesoría legal)
HITOS = (2027, 2028, 2029, 2031, 2036, 2041)


def crecer(b2, g):
    """Billetera 2: desde $100K solo la mitad se opera con el bot."""
    if b2 <= 100_000: return b2 * (1 + g)
    return b2 + 0.5 * b2 * g


def main():
    out = {}
    for nom, e in ESC.items():
        solo, fil_solo = 2_500.0, []
        for y in range(15):
            solo = crecer(solo, e["real"][y]); fil_solo.append(round(solo))
        acc, b2, b3, res = 1.0, 2_500.0, 0.0, 0.0
        filas = []
        for y in range(15):
            pago = acc * CUENTA * e["prop"][y] * PARTE
            quem = acc * e["quema"] if e["prop"][y] > 0 else acc
            acc -= quem
            b2 = crecer(b2, e["real"][y])
            if pago > 0 and acc + 0.01 < MAXC:
                compra = 0.5 * pago; b2 += 0.25 * pago; b3 += 0.25 * pago
                nuevas = min(compra // COSTO, MAXC - int(acc)); acc += nuevas; b2 += compra - nuevas * COSTO
            elif pago > 0:
                b2 += 0.70 * pago; b3 += 0.25 * pago; res += 0.05 * pago
                rep = min(MAXC - acc, res // COSTO); acc += rep; res -= rep * COSTO
            filas.append(dict(anio=2027 + y, cuentas=int(acc), pagos_del_anio=round(pago), billetera2=round(b2), cripto=round(b3),
                              total=round(b2 + b3 + res)))
        cuota10 = round(10 * CUENTA * e["prop"][1] * PARTE * CUOTA) if e["prop"][1] > 0 else 0
        out[nom] = dict(cuota_anual_por_10_cuentas_de_clientes=cuota10, solo_real_2500={2027 + y: fil_solo[y] for y in range(15)}, plan_completo=filas)
        print(f"\n{nom}  | cuota 20 % por cada 10 cuentas de clientes: ${cuota10:,}/año")
        print("  solo la cuenta real de $2,500:", {a: f"${fil_solo[a - 2027]:,}" for a in HITOS})
        for f in filas:
            if f["anio"] in HITOS:
                print(f"  {f['anio']}: {f['cuentas']} cuentas GFT, pagos ${f['pagos_del_anio']:,}, Billetera 2 ${f['billetera2']:,}, "
                      f"cripto ${f['cripto']:,}, total ${f['total']:,}")
    json.dump(out, open("results/proyeccion15.json", "w"), indent=1)


if __name__ == "__main__":
    main()
