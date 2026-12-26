# Probador de Estrategias de MT5: el bot ULTIMATE por mercado (26 dic 2026)

Todo es hipotético: el probador usa la historia del broker, no son resultados en vivo.

## ¿Un solo bot o uno por mercado?
El Ultimate **no es un solo EA**. Son tres EAs que corren juntos en la cuenta real:

| EA | Qué opera en el Ultimate |
|---|---|
| `CC_Mezcla.mq5` v3.12 | Bot 24 h al 4 % en US500 y USTEC + venta BSL al 4.5 % en BTCUSD, con freno |
| `CC_FVG2FVG.mq5` v1.21 | FVG a FVG al 1 % en US500 y USTEC |
| `CC_M1_Asistente.mq5` v1.20 | Oro: Origen al 1 % + CC-AMD al 0.5 % (solo con saldo de $5,000 o más) |

El probador corre **un EA a la vez**, así que hay un preset por mercado y por pieza. **No basta con cambiar el símbolo:** cada
preset ya trae el mercado y el riesgo correctos. CC_Mezcla también puede probarse completo en un gráfico, porque abre solo los
otros mercados.

La **plata (XAGUSD) no está en el Ultimate**: la plata solo entra en el plan de posiciones de la Billetera 2 desde $100K
(`FibFVG_Hold`). Va como prueba **opcional**.

## Las pruebas (deposito $10,000, apalancamiento 1:500, "1 minute OHLC")

| # | Mercado | EA | Gráfico | Preset |
|---|---|---|---|---|
| 1 | US500 | CC_Mezcla | US500 H1 | `Ult_US500_B24_H1.set` |
| 2 | US500 | CC_FVG2FVG | US500 M15 | `Ult_US500_F2F_M15.set` |
| 3 | USTEC | CC_Mezcla | USTEC H1 | `Ult_USTEC_B24_H1.set` |
| 4 | USTEC | CC_FVG2FVG | USTEC M15 | `Ult_USTEC_F2F_M15.set` |
| 5 | BTCUSD | CC_Mezcla (solo BSL) | BTCUSD H1 | `Ult_BTCUSD_BSL_H1.set` |
| 6 | XAUUSD | CC_M1_Asistente | XAUUSD M15 | `Ult_XAUUSD_Origen_M15.set` |
| 7 | XAUUSD | CC_M1_Asistente | XAUUSD M15 | `Ult_XAUUSD_AMD_M15.set` |
| 8 | Todo junto (US500 + USTEC + BTC) | CC_Mezcla | US500 H1 | `Ult_TODO_Mezcla_US500_H1.set` (depósito 2,500, como la cuenta real) |
| Opcional | XAGUSD | FibFVG_Hold | XAGUSD H1 | `Opcional_XAGUSD_Hold_H1.set` (depósito 100,000) |

## Pasos
1. MT5 de IC → **File → Open Data Folder**. Copia los cuatro `.mq5` a `MQL5\Experts` y los `.set` a `MQL5\Presets`.
2. MetaEditor (F4) → abre cada `.mq5` → **F7**. Debe decir **0 errors**. CC_Mezcla v3.12 aún no se ha compilado; si sale un
   error, mándame la captura.
3. **Tools → Options → Charts → Max bars in chart: Unlimited**.
4. **Strategy Tester** (Ctrl+R) → Single → Expert, Symbol y Timeframe de la tabla → Date: Custom, desde **2017.01.01** hasta
   **2026.12.15** → Modelling **1 minute OHLC** (FVG a FVG: mejor "Every tick based on real ticks" si no tarda demasiado) →
   Deposit 10000 USD → Leverage 1:500.
5. **Inputs** → clic derecho → **Load** → el preset. Start.
6. Mándame de cada prueba el reporte XML: pestaña Backtest → clic derecho → **Report → Open XML**. Si no, captura de Backtest,
   Graph y Journal.

## Qué revisar
- **Desde cuándo opera:** el Journal dice desde qué fecha tiene historia IC (M15 de índices empieza en 2022 en nuestros datos).
- **Interés compuesto:** el Ultimate arriesga % del saldo actual. Con 9 años de historia el saldo puede crecer mucho; en ese
  caso verás en el Journal líneas `SPLIT` (orden partida en varias de 250 lotes) y quizá `CAP` (tope del broker). Es la prueba
  de la función nueva.
- **Caída máxima:** el backtest en Python da 20.8 % para todo junto (nov 2022 - dic 2026). Cada pieza sola puede caer distinto.
- **Pips:** 1R = 100 pips. US500 y USTEC 1 pip = 0.1, BTC 1 pip = 1.0, oro 1 pip = 0.10, plata 1 pip = 0.01.

## v3.12 de CC_Mezcla: órdenes partidas
- Si el lote calculado pasa del máximo por orden del broker (IC: 250 lotes en USTEC y US500), se envía en varias órdenes iguales
  con el mismo stop y objetivo (`MaxSplitOrders` = 20 como máximo). El riesgo total no cambia.
- Las piezas cuentan como **una sola operación** para MaxOpenTrades, la racha del freno y las estadísticas del panel.
- Si el broker tiene un tope total de volumen (`SYMBOL_VOLUME_LIMIT`), el lote se recorta a ese tope y el log lo marca como `CAP`.
