# CUETO_BOTS versión 4 (27 dic 2026): un bot por mercado y por cartera

**Antes de empezar borra la carpeta `MQL5/Experts/CuetoCo`** y los paquetes anteriores. Los valores van dentro de cada bot: no cargues presets.

1. Extrae todo el zip y cierra MT5.
2. Doble clic en `PROBAR.bat`: compila y prueba los ocho con $100,000. Empieza por USTEC, US500 y plata.
3. Manda una captura de la ventana final (`RESUMEN`, `DETALLE` y `VEREDICTO`).

**Si un bot no opera**, la línea `DETALLE` dice por qué (lote mínimo, margen, spread, falta de velas u orden rechazada).
Si la prueba es a mano: Probador -> pestaña Diario -> busca `CUETO`. En `INICIO` debe poner `paquete 4`.
A mano usa `1 minute OHLC`, 1:100 y, en Parámetros, botón derecho -> Valores por defecto.

| Bot | Gráfico | Desde | Operaciones | Ganadoras | Riesgo | Final con $100,000 | Peor caída |
|---|---|---|---|---|---|---|---|
| `CC_USTEC` | USTEC M15 | 2022.11.01 | 454 | 46 % | 1.5 % | $293,843 | 18.6 % |
| `CC_US500` | US500 H1 | 2020.01.01 | 115 | 71 % | 2 % | $122,537 | 10.2 % |
| `CC_PLATA` (experimental) | XAGUSD H1 | 2022.11.01 | 23 | 43 % | 1 % | $113,164 | 5.8 % |
| `CC_ORO` | XAUUSD M15 | 2022.11.01 | 193 | 53 % | 1 % | $131,385 | 6.6 % |
| `CC_BTC` | BTCUSD H1 | 2022.11.01 | 67 | 57 % | 3 % | $176,860 | 11.5 % |
| `GFT_USTEC` | USTEC M15 | 2022.11.01 | 380 | 40 % | 0.25 % | $117,549 | 3.8 % |
| `GFT_ORO` | XAUUSD M15 | 2022.11.01 | 193 | 53 % | 0.35 % | $110,241 | 2.4 % |
| `GFT_BTC` | BTCUSD H1 | 2022.11.01 | hasta 67 | 57 % | 0.25 % | $105,177 | 1.0 % |

Referencia hipotética. `CC_` = cuenta real, `GFT_` = fondeo de $100K; no los mezcles: los `CC_` mantienen posiciones varios días.
`CC_USTEC` necesita una cuenta hedging. `CC_PLATA` necesita unos $30,000 para no saltarse entradas y es solo para el Probador y la demo.
Oro y BTC: caída en operaciones cerradas; los demás, con las posiciones abiertas.
