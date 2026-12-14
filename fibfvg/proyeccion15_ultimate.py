"""Proyección a 15 años con la versión Ultimate en la cuenta real, dic 2026 -> dic 2041 (14 dic 2026). Hipotético.

1) Cueto & Co. Real ($2,500, sin aportes), mes a mes:
   - Mientras la Billetera 2 < $100K: perfil Ultimate (fibfvg/ultimate_real.py, Monte Carlo 36 meses desde $2,500):
     10 % peor $6,427 -> 37.0 %/año, mediana $17,593 -> 91.6 %/año, 10 % mejor $51,620 -> 174 %/año.
   - Desde $100K (regla de CLAUDE.md: la mitad en el bot, stop duro del 10 %): las caídas del 20-26 % de la Ultimate no caben,
     así que esa mitad pasa al perfil prudente (B24 1 % + BSL 1.5 %, caída 95 % ~10 %): 12.4 % / 21.9 % / 33.8 % al año.
     La otra mitad no rinde aquí (patrimonio guardado).
2) Cueto & Co. Prop (GFT $100K, 0.6 % + 0.3 %, sin cambios): como fibfvg/proyeccion15.py, máximo 10 cuentas,
   65 % de la ganancia se cobra; quemadas 10 % / 5 % / 2 % al año; reparto CLAUDE.md.
Pesimista: año 1 al 10 % peor de 12 meses (+12 % real, +5.2 % prop) y luego la ventaja desaparece (0 %).
Empresa: modelo A (licencia de precio fijo, decisión del 14 dic 2026); no se suma.
Sin impuestos ni retiros personales. Cripto sin rendimiento.
    python -m fibfvg.proyeccion15_ultimate -> results/proyeccion15_ultimate.json
"""
import json

from .proyeccion15 import COSTO, CUENTA, HITOS, MAXC, PARTE

ESC = {
    "Pesimista": dict(ult=[0.12] + [0.0] * 14, prud=[0.0] * 15, prop=[0.052] + [0.0] * 14, quema=1.0),
    "Conservador": dict(ult=[0.370] * 15, prud=[0.124] * 15, prop=[0.052] * 15, quema=0.10),
    "Base": dict(ult=[0.916] * 15, prud=[0.219] * 15, prop=[0.099] * 15, quema=0.05),
    "Optimista": dict(ult=[1.74] * 15, prud=[0.338] * 15, prop=[0.112] * 15, quema=0.02),
}
TOPE = 100_000


def crecer(b, gu, gp):
    """Un año, mes a mes: Ultimate por debajo de $100K; desde $100K la mitad al perfil prudente."""
    for _ in range(12):
        if b < TOPE: b *= (1 + gu) ** (1 / 12)
        else: b += 0.5 * b * ((1 + gp) ** (1 / 12) - 1)
    return b


def main():
    out = {}
    for nom, e in ESC.items():
        solo, fs, cruce = 2_500.0, [], None
        for y in range(15):
            solo = crecer(solo, e["ult"][y], e["prud"][y]); fs.append(round(solo))
            if cruce is None and solo >= TOPE: cruce = 2027 + y
        acc, b2, b3, res, filas = 1.0, 2_500.0, 0.0, 0.0, []
        for y in range(15):
            pago = acc * CUENTA * e["prop"][y] * PARTE
            acc -= acc * e["quema"] if e["prop"][y] > 0 else acc
            b2 = crecer(b2, e["ult"][y], e["prud"][y])
            if pago > 0 and acc + 0.01 < MAXC:
                compra = 0.5 * pago; b2 += 0.25 * pago; b3 += 0.25 * pago
                n = min(compra // COSTO, MAXC - int(acc)); acc += n; b2 += compra - n * COSTO
            elif pago > 0:
                b2 += 0.70 * pago; b3 += 0.25 * pago; res += 0.05 * pago
                rep = min(MAXC - acc, res // COSTO); acc += rep; res -= rep * COSTO
            filas.append(dict(anio=2027 + y, cuentas=int(acc), pagos_del_anio=round(pago), billetera2=round(b2), cripto=round(b3),
                              total=round(b2 + b3 + res)))
        out[nom] = dict(solo_real={2027 + y: fs[y] for y in range(15)}, cruza_100k=cruce, plan_completo=filas)
        print(f"\n{nom} | solo real cruza $100K en {cruce}")
        print("  solo real:", {a: f"${fs[a - 2027]:,}" for a in (2027, 2028, 2029, 2030, 2031, 2036, 2041)})
        for f in filas:
            if f["anio"] in (2027, 2028, 2029, 2030, 2031, 2036, 2041):
                print(f"  {f['anio']}: {f['cuentas']} GFT, pagos ${f['pagos_del_anio']:,}, B2 ${f['billetera2']:,}, cripto ${f['cripto']:,}, total ${f['total']:,}")
    json.dump(out, open("results/proyeccion15_ultimate.json", "w"), indent=1)


if __name__ == "__main__":
    main()
