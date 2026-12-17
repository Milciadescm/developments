# CC-M1 — Reglas de las operaciones manuales (swing)

Aprobadas el 9 de diciembre de 2026, después de la revisión del SWING #1 de oro (stop 3815 tocado dentro del rango).

## En orden, para cada operación

1. **Marcar el rango de acumulación** en 4 horas: HH (máximo), LL (mínimo) y el equilibrio (50 %).
2. **Ubicar la liquidez:** encima del HH están los stops de los vendedores (liquidez compradora); debajo del LL, los de los compradores (liquidez vendedora).
3. **Esperar la entrada.** No se vende en medio del rango: se espera a que el precio suba a buscar la liquidez de arriba,
   lo más cerca posible de la resistencia mayor (para compras, al revés: barrido de la liquidez de abajo, cerca del soporte mayor).
   - En días de **FOMC** (14:00 NY) y otras noticias fuertes, el barrido suele venir con la noticia: se espera a que pase la mecha
     y no se entra antes de la decisión.
4. **Stop siempre fuera del rango:** por encima del HH en ventas (por debajo del LL en compras) + spread + colchón. Nunca dentro del rango.
5. **Agregar solo en la zona caro (premium) del rango** en ventas, o en la zona barata (discount) en compras, con el mismo stop para todas las posiciones.
6. **Riesgo total:** antes de agregar se suma el riesgo de todas las posiciones; nunca pasa del límite de la cuenta.
7. **Días de FOMC (propuesta del 10 dic 2026, pendiente de aprobación):** el nivel de referencia para el stop no es el HH/LL del rango local
   sino el **bloque de órdenes (OB) de origen** del movimiento anterior. La mecha de la Fed suele barrer el rango y llegar cerca de ese OB.
   Se entra solo después de la mecha, con el stop por encima (o por debajo) del OB de origen + colchón.
8. **Registrar en pips** stop, objetivo y resultado (`fibfvg/pips.py`) y anotar la operación en el Diario y en el Registro.

## Ejemplo: SWING #1 de oro (6–9 dic 2026)

| Nivel | Precio |
|---|---|
| HH (liquidez compradora) | 3,823.34 |
| Equilibrio | ~3,784 |
| LL (aprox.) | ~3,745 |
| Stop usado (error: dentro del rango) | 3,815 |
| Stop según la regla | ~3,826 |

## Lo que pasó después (FOMC, 9 dic 2026) — corrección

La mecha de la Fed subió hasta **3,843.08** (4h), barrió el HH 3,823.34 y se acercó al OB de origen del 16 nov (~3,881) sin tocarlo.
Luego volvió a ~3,782.

| Stop | ¿Aguanta la mecha a 3,843? | Resultado con 0.17 en 3772.14 |
|---|---|---|
| 3,815 (usado) | No | −428.6 pips, −$728.62 (real) |
| 3,823 (+ venta 0.17 en 3815) | No | −$1,000.62 en total (peor que lo real) |
| ~3,826 (regla del 9 dic) | No | −538.6 pips, −$915.62 |
| Encima del OB de origen (~3,886) | Sí | Sigue abierta |

Entrada con la regla de FOMC (esperar la mecha): venta en ~3,840 tras el rechazo, stop 3,886 (460 pips, $782 con 0.17).
A 3,782.5: +574.9 pips, +$977.41 (+1.25R). Objetivo FVG/+OB ~3,720: 1,200 pips, +$2,040 (2.6R).

## Lógica del comportamiento en noticias (11 dic 2026)

**Lo que se observó (9–11 dic):** el día del FOMC el mercado *hace creer* que va a romper a un alto nuevo: barre la liquidez de
arriba del rango, atrae a los compradores de ruptura y saca los stops de los vendedores tempranos. Después se desploma.
El **alto del día de la noticia** fue el mejor precio de venta (3,843.08 → 3,659.37 el 11 dic, −1,837 pips).
Nuestra primera venta (3,772) tenía la dirección correcta, pero entró antes de la mecha y con el stop dentro del rango.

**Prueba (`python -m fibfvg.fomc_barrido`, oro M15, 33 FOMC de sep 2022 a oct 2026, hipotética):**

| Variante | Entrada | Operaciones | R por operación | t | Mitad 1 / mitad 2 | Peor caída $100K |
|---|---|---|---|---|---|---|
| A: primer cierre de vuelta dentro del rango | En cuanto barre y cierra dentro | 18 | +0.17 (3R) | 0.4 | +0.33 / −0.25 | 6.9 % |
| C: como A, stop sobre la resistencia de 20 días | Igual que A | 18 | 0.00 (2R) | 0.0 | −0.06 / +0.18 | 4.8 % |
| **B: esperar a que la mecha termine** (17:00 NY del día siguiente) | Cierre dentro del rango, stop sobre toda la mecha | 19 | **+0.70 (3R)** | **1.84** | +0.82 / +0.26 | 2.5 % |
| Control: la regla A en días normales | — | 386 | −0.18 a −0.29 | −2.6 a −2.9 | negativa | — |

**Conclusiones:**
1. Entrar en el **primer** barrido pierde: en 10 de 18 casos el stop llegó antes de que el precio avanzara 1R a favor (en 5 casi no se movió a favor: menos de 0.2R). La primera
   mecha no es el techo. Es la trampa: hace creer que hay alto nuevo.
2. **Esperar a que se forme la mecha completa** y entrar cuando el precio vuelve dentro del rango es lo que funciona (variante B):
   10 de 19 ganan con objetivo 3R, y el promedio es +545 pips por operación.
3. El FOMC es especial: la misma regla en días normales pierde con fuerza (t −2.9).
4. Con stop muy amplio (resistencia de 20 días) el R se diluye: el stop del OB de origen sirve como *referencia* para no entrar
   demasiado pronto, no como stop fijo.

**Estado:** variante B pasa 3 de los 4 controles (R, ambas mitades, caída). **Falla t ≥ 2 (1.84)** porque solo hay 19 eventos.
Queda como regla **opcional** del manual CC-M1, no entra al bot. Se vuelve a medir con cada FOMC nuevo (el próximo: enero 2027).

## Escalera de ventas en la mecha del FOMC (idea del 11 dic 2026) — opcional, no aprobada

Idea: con una cartera grande, vender desde el alto del rango y seguir agregando ventas mientras la mecha sube (al revés en compras),
todas con el mismo stop, y cerrar todo en el equilibrio del rango. Prueba: `python -m fibfvg.fomc_escalera` (oro M15, 33 FOMC,
15 combinaciones de unidades, paso y colchón; 1R = riesgo de la escalera completa).

| Escalera | Operaciones | Ganadoras | R por operación | t | Mitad 1 / mitad 2 | Peor caída $100K |
|---|---|---|---|---|---|---|
| 1 unidad, stop a 1 ATR | 21 | 12 | +0.19 | 0.86 | +0.31 / −0.21 | 2.3 % |
| 3 unidades cada 0.25 ATR, stop +0.25 ATR | 21 | 13 | +0.59 | 1.82 | +0.87 / −0.31 | 2.1 % |
| **5 unidades cada 0.5 ATR, stop +1 ATR (la mejor)** | 21 | 17 | +0.20 | 1.87 | +0.21 / +0.18 | 0.8 % |
| Comparación: variante B (esperar la mecha, objetivo 3R) | 19 | 10 | **+0.70** | 1.84 | +0.82 / +0.26 | 2.5 % |

Lo que muestra:
1. La escalera gana casi siempre (17 de 21), pero gana poco: el stop tiene que quedar muy lejos (3 ATR, hoy ~3,270 pips) para
   que la mecha no lo saque, y eso achica el R.
2. Depende de un solo evento: sin el 28 ene 2026 (+1.77R) la mejor escalera baja a +0.12R (t 1.57). El 18 mar 2026 las 5 unidades
   tocaron el stop (−1R, −12,825 pips sumando unidades).
3. Con 15 combinaciones probadas, la mejor tiene suerte de selección; casi todas pierden en la segunda mitad.
4. Cartera mínima (ATR de oro ~109): 5 unidades de 0.01 lote arriesgan ~$1,090. Al 0.5 % de la Billetera 2 hace falta
   ~$218,000; al 0.75 %, ~$145,000. Mantiene posiciones hasta 5 días: no sirve en GFT (Billetera 1), solo en dinero real.

**Decisión:** la escalera no supera a la variante B (menos R por operación) y falla t ≥ 2. Queda registrada como opcional y fuera
de todo preset. Si se usa a mano, el riesgo de la escalera completa no pasa del riesgo de una sola entrada.

## Anatomía del 9–10 dic 2026: dónde estaba la liquidez (análisis del 11 dic)

Fuente: oro futuro (COMEX, M15) pasado a spot restando la diferencia medida con IC (~$25; en la mecha llegó a ~$38).
Precios spot aproximados (±$10), salvo los que vienen del gráfico del usuario (3,843.08 y 3,694.16).

| Hora NY | Spot aprox. | Qué pasó con la liquidez |
|---|---|---|
| 4–8 dic | 3,745–3,823 | Rango de acumulación. Liquidez compradora (stops de vendedores) arriba del HH 3,823.34; liquidez vendedora abajo de ~3,745. |
| Antes del 9 dic | 3,772 (promedio) | **Nuestra venta**: dirección correcta (venta en el techo del rango), pero entró por debajo del equilibrio (~3,784), en la zona barata, con el stop en 3,815, *dentro* del rango y justo debajo de la liquidez. |
| 9 dic 10:00 | ~3,817 | Primer empuje antes de la noticia hacia el HH. Ya llega a la zona de nuestro stop. |
| 9 dic 14:00 (FOMC) | ~3,715 | Primera trampa **hacia abajo**: barre la liquidez vendedora del bajo del rango (~3,745). Quien vendió aquí, perdió después. |
| 9 dic 14:30–16:00 | 3,843.08 | Segunda trampa **hacia arriba**: barre el HH 3,823 y todos los stops de vendedores (incluido el nuestro). Hace creer que hay alto nuevo. Es el alto del día de la noticia. |
| 9 dic 20:00–20:30 | ~3,753 | Primer desplome. El precio vuelve dentro del rango: la ruptura era falsa. |
| 10 dic 08:30 | ~3,833 | **Alto más bajo** (no supera 3,843): segunda oportunidad de venta, con el stop sobre la mecha del FOMC. |
| 10 dic 10:00–16:00 | 3,694 | Rompe el equilibrio, el bajo del rango y la FVG; cae en línea. |
| 11 dic 08:42 | 3,659.37 | A ~5 puntos del TP original 3,654. |

**Por qué decidimos vender en ese nivel:** el rango llevaba días acumulando bajo una resistencia mayor y el OB de origen del 16 nov (~3,881);
la tesis era distribución y vuelta al equilibrio y al bajo del rango (TP 3,654). La tesis era correcta.
**Qué falló en la ejecución:** (1) la venta se tomó en la mitad barata del rango, no en la cara; (2) el stop quedó donde estaba la liquidez
que el mercado iba a buscar; (3) se entró antes de la noticia. Las tres cosas son de ejecución, no de lectura.

**Las dos ventas que el plan sí permitía (hipotético, 0.17 lotes, a 3,659.37):**

| Entrada | Stop | Riesgo | Resultado |
|---|---|---|---|
| ~3,840 tras la mecha del FOMC (barrió y volvió a cerrar dentro) | 3,886 (sobre el OB de origen) | 460 pips, $782 | +1,806 pips, +$3,071 (+3.9R) |
| ~3,782 al cierre de la vela del alto más bajo (10 dic 08:30) | ~3,854 (mecha 3,843.08 + colchón) | ~720 pips, ~$1,224 | ~+1,226 pips, ~+$2,084 (+1.7R) |

**Cierre del caso (11 dic 2026):** el precio llegó al TP original **3,654** después de la manipulación (las dos trampas del FOMC).
Hipotético con 0.17 lotes al TP: venta en 3,772.14 con stop 3,886 → +1,181.4 pips, +$2,008.38 (+1.04R);
venta en ~3,840 tras la mecha → +1,860 pips, +$3,162 (+4.0R); venta en ~3,782 tras el alto más bajo → +1,280 pips, +$2,176 (+1.8R).
Real: −428.6 pips, −$728.62. Diferencia entre la lectura y la ejecución: ~$2,700 a ~$3,900 en un solo swing.
