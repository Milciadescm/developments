# CC_FVG2FVG v1.00: de FVG a FVG (prueba en la demo de IC, 15 dic 2026)

**Hipotético.** Las reglas salen de `fibfvg/fvg2fvg.py` (stop B, salida a las 24 h). Es una prueba de 3 meses en la demo de IC.
Está fuera del preset por defecto: no toca CC_Mezcla, GoldMidnight ni el Asistente.

## Instalación
1. Copia `CC_FVG2FVG.mq5` a `MQL5\Experts\` y compílalo con F7. Si sale algún error, mándame la captura.
2. Abre un gráfico de **NAS100** en M15 y arrastra el EA. En la pestaña Entradas pulsa *Cargar* y elige `Demo_NAS100.set`.
3. Haz lo mismo en un gráfico de **US500** con `Demo_US500.set`. Cada mercado lleva su propio número mágico.
4. Activa *Algo Trading*.
5. El log queda en `MQL5\Files\CC_FVG2FVG_<cuenta>.csv`. Ahí aparece cada orden, cada orden borrada y cada cierre, con los pips.

## Qué hace (M15, compras y ventas en espejo)
1. **Barrido:** una vela hace un bajo menor que el de las 32 velas anteriores. En ventas, un alto mayor.
2. **MSS:** en las 16 velas siguientes, una vela cierra por encima del alto de las 8 velas anteriores al barrido.
3. **FVG de entrada:** el último FVG a favor desde el barrido hasta 2 velas después del MSS.
4. **Entrada:** orden límite en el borde del FVG, válida 8 horas. Se borra si el precio toca el stop antes de entrar.
5. **Stop:** el borde lejano del FVG menos el spread.
6. **Objetivo:** el FVG contrario más cercano que aún no se ha tocado (últimos 5 días). Debe dar al menos 1R.
   `TargetCapR=3` limita el objetivo a 3R; es el control del 15 dic.
7. **Salida:** objetivo, stop, 24 horas, o el viernes a las 16:00 NY. Sin fin de semana, así que también sirve para GFT.
8. **Límite:** una operación a la vez por mercado y por dirección.

## Diferencia con la prueba
El EA espera a que cierren las 2 velas que siguen al MSS (30 min), porque el FVG puede formarse en ellas. Si el precio ya
volvió a la entrada en ese tiempo, la operación se pierde. Al repetir la prueba solo con las operaciones que el EA sí puede tomar:

| Mercado | Operaciones (prueba → EA) | R por operación | t | Mitad 1 / Mitad 2 |
|---|---|---|---|---|
| NAS100 | 687 → 314 | +0.59 | 2.24 | +0.44 / +0.92 |
| US500 | 729 → 331 | +0.43 | 2.32 | +0.12 / +1.26 |
| Oro (no incluido) | 627 → 260 | +0.27 | 1.14 | +0.10 / +0.58 |
| BTC (no incluido) | 627 → 295 | +0.21 | 0.95 | +0.37 / −0.04 |

## Advertencias
- Gana pocas veces: alrededor del 27 % de las operaciones. Las rachas de 13 a 24 pérdidas son normales.
- Sin el 5 % de las mejores operaciones, el resultado sale negativo. Todo el beneficio depende de pocas operaciones grandes.
- Por eso el riesgo es de 0.1 %. No se sube hasta que la demo confirme al menos 3 meses.
- Lote = riesgo en $ / (stop en pips × valor del pip), redondeado hacia abajo. Si sale menos de 0.01, no opera y lo anota en el log.
