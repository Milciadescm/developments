> **RECHAZADO el 26 dic 2026: no usar el FVG a FVG.** El backtest tenía un error (borraba pérdidas). Corregido pierde: US500 -12 pips por operación, USTEC -13 (1R = 100 pips).

# CC_FVG2FVG v1.10: barrido de niveles KZP y objetivo en la liquidez (prueba en la demo de IC, 15 dic 2026)

**Hipotético.** Las reglas nuevas salen de `fibfvg/ciclo.py`. Es una prueba en la demo de IC al 0.1 %, fuera del preset por defecto.

## Qué cambia respecto a la v1.00 (`SweepMode=1`)
1. **Barrido:** el precio barre el alto o el bajo de la última ASIA (20–24 NY), LNDN (02–05), NYAM (09:30–11), NYPM (13:30–16)
   o del día anterior. Solo cuenta un nivel que nadie haya tocado desde que se formó.
2. **MSS:** se mide con pivotes 5/1, como la estructura del ICT Concepts (versión nuestra, no el código de LuxAlgo).
3. **Entrada y stop:** el borde cercano del último FVG del desplazamiento, con el stop en el borde lejano menos el spread.
4. **Objetivo:** el nivel KZP contrario más cercano que aún no se ha tocado, de al menos 1R.
5. **Salida:** igual que antes: 24 horas o el viernes a las 16:00 NY.
6. **`FVGDelay`:** 0 = el EA pone la orden al cierre de la vela del MSS; 2 = espera 2 velas por si se forma un FVG nuevo.
   El mejor ajuste sale distinto por mercado.

## Instalación (tres gráficos M15)
| Gráfico | Preset | FVGDelay | Magic |
|---|---|---|---|
| NAS100 | `Demo_NAS100.set` | 2 | 7714701 |
| US500 | `Demo_US500.set` | 0 | 7714702 |
| XAUUSD | `Demo_XAUUSD.set` | 0 | 7714703 |

Compila con F7. Si los presets de la v1.00 ya están cargados, vuelve a cargarlos.

## Resultado hipotético, solo con las operaciones que el EA puede tomar (2022 a 2026, 1R de 100 pips = regla del 15 dic)
| Mercado | Operaciones al año | Stop | Objetivo | Por operación | R real | t | Mitad 1 / Mitad 2 |
|---|---|---|---|---|---|---|---|
| NAS100 (retraso 2) | ~76 | ~147 pips | ~712 pips | **+78 pips (+0.78R)** | +0.50 | 2.53 | +0.31 / +0.90 |
| US500 (retraso 0) | ~106 | 32 pips | 147 pips | **+14 pips (+0.14R)** | +0.45 | 3.08 | +0.27 / +0.87 |
| Oro (retraso 0) | ~105 | 20 pips | 94 pips | **+15 pips (+0.15R)** | +0.62 | 3.31 | +0.17 / +1.43 |

- Gana alrededor del 30 % de las operaciones. Sin el 5 % de las mejores, el resultado es negativo.
- En el oro, el stop es tan corto (20 pips) que el spread pesa mucho. Si el spread de la demo pasa de 0.35, el resultado baja.

---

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

## Presets nuevos (16 dic 2026, prueba con toda la historia sep 2022 - dic 2026; hipotético)
- `GFT_100K_NAS100.set` / `GFT_100K_US500.set`: 0.2 % por operación, junto a Prop24 V2.02 al 0.75 % (sin BTC). Pasa los 4 controles.
- `Real_menos_100K_*.set`: 1 % (cuenta real por debajo de $100K, junto a CC_Mezcla Ultimate sin BTC en el Bot 24 h).
- `Real_desde_100K_*.set`: 0.5 % (cuenta real desde $100K, junto al perfil prudente 1 % + 1.5 %).
- El oro (`Demo_XAUUSD.set`) se queda solo en demo.

## v1.20 (16 dic 2026) — tope compartido del 1 % (PRUEBA)
`SharedRiskCapPct` suma el riesgo hasta el stop de TODAS las posiciones y órdenes de la cuenta (Prop24, este EA y manuales). Si la
nueva orden haría pasar el tope (menos 0.1 % de margen), no se envía y el Diario dice "tope compartido". Una posición sin stop
cuenta como riesgo ilimitado (bloquea). Los presets `GFT_100K_*` lo traen en 1 % sobre $100,000. Solo para probar en demo.
