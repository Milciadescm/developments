# CUETO_BOTS: un bot por mercado y por cartera (26 dic 2026, versión 3.1)

Borra los paquetes anteriores. Los valores van dentro de cada bot: **no cargues presets**.

1. Extrae todo el zip y cierra MT5.
2. Doble clic en `PROBAR.bat`: compila y prueba los siete con $100,000.
3. Al final la ventana muestra `RESUMEN` y `VEREDICTO` de cada bot. Manda una captura de esa ventana.

A mano: Probador -> `CuetoCo` -> el bot, con su gráfico, 1:100, modelado "1 minute OHLC". Deja que la prueba termine.

| Bot | Gráfico | Desde | Operaciones | Por operación | Ganadoras | Riesgo | Saldo final | Peor caída |
|---|---|---|---|---|---|---|---|---|
| `CC_USTEC` | USTEC M15 | 2022.11.01 | 389 | +11 pips | 39 % | 2 % | $216,386 | 12.4 % |
| `CC_US500` | US500 H1 | 2020.01.01 | 91 | +6 pips | 73 % | 3 % | $117,753 | 7.7 % |
| `CC_ORO` | XAUUSD M15 | 2022.11.01 | 193 | +15 pips | 53 % | 1 % | $131,385 | 6.6 % |
| `CC_BTC` | BTCUSD H1 | 2022.11.01 | 67 | +30 pips | 57 % | 3 % | $176,860 | 11.5 % |
| `GFT_USTEC` | USTEC M15 | 2022.11.01 | 389 | +11 pips | 39 % | 0.35 % | $115,391 | 2.2 % |
| `GFT_ORO` | XAUUSD M15 | 2022.11.01 | 193 | +15 pips | 53 % | 0.35 % | $110,241 | 2.4 % |
| `GFT_BTC` | BTCUSD H1 | 2022.11.01 | hasta 67 | +30 pips | 57 % | 0.25 % | $105,177 | 1.0 % |

`CC_` = cuenta real. `GFT_` = cuenta de fondeo $100K. No mezcles: `CC_US500` mantiene posiciones varios días y no va en GFT.
Referencia hipotética hasta el 4 dic 2026; caída en operaciones cerradas. 1R = 100 pips. `GFT_BTC` hará menos: no opera en fin de semana.
Los bots suponen un servidor con hora de Nueva York + 7 (IC).

Corrección del 27 dic 2026: las cifras de BTC anteriores contaban ventas simultáneas que el bot no abre.
