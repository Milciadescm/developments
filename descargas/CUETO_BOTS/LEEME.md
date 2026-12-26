# CUETO_BOTS: un bot por mercado (26 dic 2026)

Es el único paquete que se usa para probar. Los valores van dentro de cada bot: **no cargues presets**.

## Fácil: las 5 pruebas solas
1. Extrae todo el zip y cierra MT5.
2. Doble clic en `PROBAR.bat`. Compila los 5 bots y los prueba con $100,000. No toques MT5 mientras tanto.
3. Se abre una carpeta con un `.zip` seleccionado. Arrástralo al chat.

## A mano (después de correr PROBAR.bat una vez)
Probador de MT5 → `CuetoCo` → el bot, con su gráfico, 1:100, modelado "1 minute OHLC". En otro gráfico el bot se niega a arrancar.

| Bot | Gráfico | Desde | Operaciones | Por operación | Ganadoras | Riesgo |
|---|---|---|---|---|---|---|
| `CC_ORO` | XAUUSD M15 | 2022.11.01 | 193 | +15 pips | 53 % | 0.5 % |
| `CC_PLATA` | XAGUSD H1 | 2024.01.01 | 21 | +184 pips | 76 % | 0.5 % por unidad |
| `CC_USTEC` | USTEC M15 | 2022.11.01 | 313 | +51 pips | 30 % | 1 % |
| `CC_BTC` | BTCUSD H1 | 2022.11.01 | 74 | +38 pips | 58 % | 4.5 % |
| `CC_US500` | US500 M15 | 2022.11.01 | 424 | +46 pips | 35 % | 1 % |

Referencia de Python, hipotética, hasta el 4 dic 2026 (plata: 20 nov). 1R = 100 pips. La plata tiene muy pocas operaciones: es solo para probar.

Al final, la pestaña Diario muestra `CUETO - RESUMEN` y `CUETO - VEREDICTO` (si los lotes fueron correctos).
