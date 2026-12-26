> **RECHAZADO el 26 dic 2026: no usar el FVG a FVG.** El backtest tenía un error (borraba pérdidas). Corregido pierde: US500 -12 pips por operación, USTEC -13 (1R = 100 pips).

# Ultimate C — solo piezas aprobadas (26 dic 2026)

Hipotético: un backtest no es un resultado en vivo.

| Mercado | EA | Gráfico | Preset del Probador | Preset de la cuenta real |
|---|---|---|---|---|
| USTEC | `CC_UltimateC_FVG2FVG` | USTEC M15 | `UltimateC_USTEC_F2F_M15.set` | `UltimateC_CUENTA_REAL_F2F_USTEC_M15.set` |
| US500 | `CC_UltimateC_FVG2FVG` | US500 M15 | `UltimateC_US500_F2F_M15.set` | `UltimateC_CUENTA_REAL_F2F_US500_M15.set` |
| BTCUSD | `CC_UltimateC_Mezcla` | BTCUSD H1 | `UltimateC_BTCUSD_BSL_H1.set` | `UltimateC_CUENTA_REAL_BTCUSD_BSL_H1.set` |
| XAUUSD | `CC_UltimateC_Oro` (v1.23) | XAUUSD M15 | `UltimateC_XAUUSD_AMD_M15.set` | `UltimateC_CUENTA_REAL_Oro_AMD_M15.set` |

**Carga siempre el preset**: sin él, el EA usa sus valores por defecto, que no son los del Ultimate C.

## Pasos
1. `.mq5` a `MQL5\Experts`, `.set` a `MQL5\Presets`. Compila los tres (v1.23, v1.23 y v3.15).
2. Probador (Ctrl+R): 2017.01.01 a 2026.12.15, depósito 10000 USD, 1:500, "1 minute OHLC" (FVG a FVG: mejor con ticks reales).
3. Inputs → clic derecho → Load → preset → Start.
4. Backtest → clic derecho → Report → Open XML, y mándame el archivo. El Journal dice desde qué fecha hay historia.

v1.21 del oro: en el Probador la hora del servidor es Nueva York + 7 h todo el año. Antes quedaba una hora corrida en verano.
En vivo no cambia nada.
