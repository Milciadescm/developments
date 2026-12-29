# CUETO_BOTS paquete 7 (29 dic 2026): un bot por mercado, REAL y GFT

## Antes de borrar los bots viejos
1. Mira la pestaña Operaciones de cada MT5. Si hay posiciones u órdenes de un bot, anótalas: al quitar el bot, **la posición sigue abierta** y nadie la gestiona.
2. Decide tú si las cierras o las dejas con su stop.
3. Quita los bots de los gráficos, cierra MT5 y borra `MQL5/Experts/CuetoCo` y los `CC_`, `GFT_` y `FibFVG_` antiguos de `MQL5/Experts`.

## Probar
1. Extrae todo el zip, con MT5 cerrado.
2. Doble clic en `PROBAR.bat`: compila y prueba los nueve con $100,000.
3. Manda una captura de la ventana final (`RESUMEN`, `DETALLE`, `VEREDICTO`).

A mano: `1 minute OHLC`, 1:100, Parámetros -> botón derecho -> Valores por defecto. En el Diario debe poner `paquete 7`.

## Cómo saber si un bot está activo en el gráfico
- Todos muestran un panel arriba a la izquierda. En USTEC, US500 y plata la primera línea dice `ACTIVO` o el motivo por el que no puede operar.
- `CC_ORO` debe decir `riesgo 1.00 %` y `CC_BTC`, `BSL BTC 3.00% encendido`. Si sale otro número, hay una versión o unos valores viejos.
- El panel de USTEC, US500, plata y BTC muestra también el lote mínimo del bróker.
- El paquete 7 solo cambia los paneles: entradas y salidas son las mismas del paquete 6.

## Lo que debería salir (hipotético, 2022.11.01 - 2026.12.04, $100,000)
| Bot | Gráfico | Operaciones | Ganadoras | Riesgo | Saldo final | Peor caída | Estado |
|---|---|---|---|---|---|---|---|
| `REAL/CC_USTEC` | USTEC M15 | 454 | 46 % | 1.5 % | $293,843 | 18.6 % | cartera |
| `REAL/CC_ORO` | XAUUSD M15 | 193 | 53 % | 1 % | $131,385 | 6.6 % | cartera, desde $5,000 |
| `REAL/CC_BTC` | BTCUSD H1 | 67 | 57 % | 3 % | $176,860 | 11.5 % | cartera |
| `REAL/CC_US500` | US500 M15 | 457 | 42 % | 1 % | $196,859 | 12.5 % | Probador y demo |
| `REAL/CC_PLATA` | XAGUSD H1 | 53 | 47 % | 0.5 % por capa | $115,741 | 6.1 % | Probador y demo |
| `GFT/GFT_USTEC` | USTEC M15 | 380 | 40 % | 0.25 % | $117,549 | 3.8 % | cartera |
| `GFT/GFT_ORO` | XAUUSD M15 | 319 (2020-2026) | - | 0.60 %, 0.30 % tras caer 3 % | 2025-2026: unos $108,900 | 4 % | a prueba |
| `GFT/GFT_BTC` | BTCUSD H1 | hasta 67 | 57 % | 0.25 % | $105,177 | 1.0 % | cartera |
| `GFT/GFT_US500` | US500 M15 | 384 | 37 % | 0.10 % | $106,320 | 1.5 % | Probador y demo |

- No hay GFT de plata: ninguna versión que cierre en 24 horas pasó los controles.
- **Nunca pongas un `CC_` en GFT**: mantienen posiciones varios días y arriesgan más.
- `GFT_ORO` va al 0.60 %: ponlo solo o con `GFT_USTEC` (suman 0.85 %). Con BTC o US500 además se pasaría cerca o por encima del 1 % abierto.
- US500 y USTEC ganan y pierden casi los mismos días (correlación 0.90).
- `CC_US500` y `GFT_US500` leen el Nasdaq; `CC_PLATA` lee el oro. Los `CC_` de USTEC, US500 y plata necesitan una cuenta hedging.
- Oro y BTC: caída en operaciones cerradas; los demás, con las posiciones abiertas.

## Avisador de retiros (no opera)
`GFT/AVISO_RETIROS_GFT` y `REAL/AVISO_RETIROS_REAL`: uno por cuenta, en un gráfico aparte. Ábrelo en MetaEditor, pulsa F7 y arrástralo al gráfico.
Avisa en pantalla y, si pones tu MetaQuotes ID en Opciones -> Notificaciones, en el teléfono. No sirve en el Probador.
