# CUETO_BOTS: un bot por mercado y por cartera (26 dic 2026)

Borra los paquetes anteriores. Los valores van dentro de cada bot: **no cargues presets**.

1. Extrae todo el zip y cierra MT5.
2. Doble clic en `PROBAR.bat`: compila y prueba los siete con $100,000.
3. Al final la ventana muestra `RESUMEN` y `VEREDICTO` de cada bot. Manda una captura de esa ventana.

A mano: Probador -> `CuetoCo` -> el bot, con su gráfico, 1:100, modelado "1 minute OHLC". Deja que la prueba termine.

## Cuenta real
| Bot | Gráfico | Desde | Operaciones | Por operación | Ganadoras | Riesgo | Saldo final | Peor caída |
|---|---|---|---|---|---|---|---|---|
| `CC_USTEC` | USTEC H1 | 2020.01.01 | 96 | +9 pips | 73 % | 3 % | $127,374 | 6.0 % |
| `CC_US500` | US500 H1 | 2020.01.01 | 91 | +6 pips | 73 % | 3 % | $117,753 | 7.7 % |
| `CC_ORO` | XAUUSD M15 | 2022.11.01 | 193 | +15 pips | 53 % | 0.5 % | $114,568 | 3.3 % |
| `CC_BTC` | BTCUSD H1 | 2022.11.01 | 74 | +38 pips | 58 % | 4.5 % | $282,262 | 10.8 % |
| `CC_PLATA` (solo prueba) | XAGUSD H1 | 2020.01.01 | 17 | +112 pips | 18 % | 1 % | $117,305 | 9.6 % |

La plata NO está aprobada: toda su ganancia viene de una sola operación (jun 2025 - mar 2026). Sin ella pierde.

## Cuenta de fondeo GFT $100K
| Bot | Gráfico | Riesgo |
|---|---|---|
| `GFT_ORO` | XAUUSD M15 | 0.5 % |
| `GFT_BTC` | BTCUSD H1 | 0.45 % |

Referencia hipotética hasta fin de nov / 4 dic 2026; caída medida en operaciones cerradas. 1R = 100 pips.
No uses `CC_USTEC`, `CC_US500` ni `CC_PLATA` en GFT: mantienen posiciones varios días.
