# Ultimate C — bot de la cuenta real de Cueto & Co. (26 dic 2026)

Hipotético: los resultados de backtest no son resultados en vivo. Perfil Ultimate de la cuenta real (CLAUDE.md, decisión del 16 dic 2026).

## Las piezas (los tres corren juntos en la misma cuenta)
| Archivo | Qué hace | Gráfico | Preset de la cuenta real |
|---|---|---|---|
| `CC_UltimateC_Mezcla.mq5` (v3.12) | Bot 24 h 4 % en US500 y USTEC + venta BSL 4.5 % en BTC, con freno; parte las órdenes de más de 250 lotes | US500 H1 (abre solo los otros dos) | `UltimateC_CUENTA_REAL_Mezcla_US500_H1.set` |
| `CC_UltimateC_FVG2FVG.mq5` (v1.21) | FVG a FVG 1 % | US500 M15 y USTEC M15 (dos gráficos) | `UltimateC_CUENTA_REAL_F2F_US500_M15.set`, `UltimateC_CUENTA_REAL_F2F_USTEC_M15.set` |
| `CC_UltimateC_Oro.mq5` (v1.20) | Oro: Origen 1 % + CC-AMD 0.5 %, solo con saldo de $5,000 o más | XAUUSD M15 (dos gráficos) | `UltimateC_CUENTA_REAL_Oro_Origen_M15.set`, `UltimateC_CUENTA_REAL_Oro_AMD_M15.set` |
| `CC_UltimateC_Plata_Opcional.mq5` | Plata con el bot de posiciones (Hold). **No es parte del Ultimate**; solo prueba | XAGUSD H1 | — |

En total son 5 gráficos en la cuenta real. Backtest nov 2022 - dic 2026 (todo junto): +278 %/año, peor caída 20.8 %. Antes de usarlo con dinero real: 1 año en demo.

## Probador de Estrategias (un preset por mercado)
Los presets sin "CUENTA_REAL" son para el probador: depósito $10,000 (el de TODO: $2,500), 2017.01.01 a 2026.12.15, "1 minute OHLC".

| Mercado | EA | Gráfico | Preset |
|---|---|---|---|
| US500 | CC_UltimateC_Mezcla | US500 H1 | `UltimateC_US500_B24_H1.set` |
| US500 | CC_UltimateC_FVG2FVG | US500 M15 | `UltimateC_US500_F2F_M15.set` |
| USTEC | CC_UltimateC_Mezcla | USTEC H1 | `UltimateC_USTEC_B24_H1.set` |
| USTEC | CC_UltimateC_FVG2FVG | USTEC M15 | `UltimateC_USTEC_F2F_M15.set` |
| BTCUSD | CC_UltimateC_Mezcla | BTCUSD H1 | `UltimateC_BTCUSD_BSL_H1.set` |
| XAUUSD | CC_UltimateC_Oro | XAUUSD M15 | `UltimateC_XAUUSD_Origen_M15.set`, `UltimateC_XAUUSD_AMD_M15.set` |
| Todo junto | CC_UltimateC_Mezcla | US500 H1 | `UltimateC_TODO_Mezcla_US500_H1.set` |
| XAGUSD (opcional) | CC_UltimateC_Plata_Opcional | XAGUSD H1 | `UltimateC_Opcional_XAGUSD_Plata_H1.set` (depósito 100,000) |

## Instalar
1. MT5 → File → Open Data Folder → los `.mq5` a `MQL5\Experts`, los `.set` a `MQL5\Presets`.
2. MetaEditor (F4) → abrir cada `.mq5` → F7 → "0 errors".
3. Probador: Ctrl+R → Expert, símbolo y gráfico de la tabla → Inputs → clic derecho → Load → preset → Start.
4. Mándame el reporte XML de cada prueba (pestaña Backtest → clic derecho → Report → Open XML).
