> **RECHAZADO el 26 dic 2026: no usar el FVG a FVG.** El backtest tenía un error (borraba pérdidas). Corregido pierde: US500 -12 pips por operación, USTEC -13 (1R = 100 pips).

# Probador de Estrategias de MT5: los bots de la cuenta de fondeo (16 dic 2026)

El objetivo es repetir en MT5, con la historia del broker, lo que el backtest en Python dice (siempre hipotético).
Se prueban **los dos bots por separado**, porque el probador corre un solo EA a la vez. Luego se suman los resultados.

| Bot | Archivo | Gráfico | Desde | Preset |
|---|---|---|---|---|
| Prop24 V2.03 (S&P + Nasdaq, setup diario y de 4 horas) | `FibFVG_Prop24_V2.mq5` | US500, **H1** | **2017-01-01** | `Prop24_IC_P6.set` (actual) y `Prop24_IC_P7_sinB.set` (candidato) |
| FVG a FVG v1.21 (Nasdaq) | `CC_FVG2FVG.mq5` | USTEC, **M15** | la fecha más antigua que tenga IC | `FVG2FVG_IC_USTEC.set` |
| FVG a FVG v1.21 (S&P) | `CC_FVG2FVG.mq5` | US500, **M15** | igual | `FVG2FVG_IC_US500.set` |

## 1. Preparar (una sola vez)
1. Entra a tu MT5 de **IC Markets** (la demo sirve; el probador no toca la cuenta).
2. **File → Open Data Folder**. Copia los dos `.mq5` a `MQL5\Experts` y los `.set` a `MQL5\Presets`.
3. Abre MetaEditor (F4), abre cada `.mq5` y compila con **F7**: debe decir **0 errors**.
4. **Tools → Options → Charts → Max bars in chart: Unlimited** (para que el probador use toda la historia).

## 2. Correr el Prop24
1. **View → Strategy Tester** (Ctrl+R) → modo **Single** (Overview → "Single").
2. Pestaña **Settings**:
   - Expert: `FibFVG_Prop24_V2`
   - Symbol: `US500` · Timeframe: **H1**. El bot abre también USTEC solo.
   - Date: **Custom period**, de **2017.01.01** a **2026.12.15**
   - Forward: **No** · Delays: **Zero latency**
   - Modelling: **1 minute OHLC**
   - Deposit: **100000 USD** · Leverage: **1:100**
3. Pestaña **Inputs** → clic derecho → **Load** → `Prop24_IC_P6.set`. Deja `TesterServerNYplus7 = true`.
4. **Start**. La primera vez baja la historia del servidor de IC (unos minutos).
5. Repite con `Prop24_IC_P7_sinB.set` para comparar los dos presets.

## 3. Correr el FVG a FVG (dos veces: USTEC y US500)
1. Expert: `CC_FVG2FVG` · Symbol: `USTEC` · Timeframe: **M15**.
2. Date: **2017.01.01** a **2026.12.15**. Si IC no tiene M15 tan antiguo, el probador empieza donde empiece su historia.
   **Anota esa fecha**: sale en la pestaña Journal ("...history synchronized from ...").
3. Modelling: **Every tick based on real ticks**. Si tarda demasiado, usa **1 minute OHLC**. Las órdenes límite dentro
   de la vela se simulan mejor con ticks reales.
4. Deposit 100000 USD · Inputs → Load → `FVG2FVG_IC_USTEC.set`. `ServerGMTOffset = 99`: desde v1.21 el probador toma la
   hora del servidor como Nueva York + 7 h.
5. Start. Luego lo mismo con `US500` y `FVG2FVG_IC_US500.set`.

## 4. Qué mandarme de cada prueba
Captura de las pestañas **Backtest** (resultado, caída máxima, número de operaciones), **Graph** y **Journal** (las primeras
y las últimas líneas). Mejor aún: en la pestaña Backtest, clic derecho → **Report → Open XML (MS Office Excel)**, y mándame ese
archivo. Con él comparo operación por operación contra el backtest de Python y aplico las reglas de GFT (6 %, pagos, la regla de retiro de
$3,000 / $1,000).

## 5. Qué debería parecerse (backtest Python, hipotético)

| Pieza | Desde | Operaciones al año | Promedio por operación (1R = 100 pips) |
|---|---|---|---|
| Prop24 setup diario Nasdaq | 2017 | ~3.6 | +22 pips |
| Prop24 setup diario S&P | 2017 | ~3.5 | +3 pips |
| Prop24 setup 4 horas Nasdaq (apagado en P6) | 2017 | ~8 | +2 pips (pierde antes de 2025-08) |
| Prop24 setup 4 horas S&P (encendido en P6) | 2017 | ~8 | +1 pip (pierde en la primera mitad) |
| FVG a FVG Nasdaq | sep 2022 | ~76 | +50 pips |
| FVG a FVG S&P | sep 2022 | ~106 | +45 pips |

No será idéntico: el broker tiene otros spreads y otras velas, y en el probador cada bot cuenta solo su propio riesgo. Si el
probador de IC tiene **M15 o M1 de antes de 2022**, el FVG a FVG se puede probar por primera vez en 2017-2022. Es la prueba
más importante, porque el FVG a FVG da casi todas las operaciones.

## 6. Más historia para el backtest en Python
Si el probador muestra historia antigua en M15, también se puede exportar: abre un gráfico USTEC M15, pulsa **Home** varias veces
(MT5 baja las velas antiguas), luego **View → Symbols → Bars**, elige USTEC M15, rango 2017-01-01 a hoy → **Request** →
**Export Bars**. Lo mismo para US500. Con eso corro todo en Python desde 2017.
