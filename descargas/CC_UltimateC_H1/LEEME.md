# Ultimate C H1: prueba de dos versiones con doble clic (26 dic 2026)

1. Clic derecho en el .zip → **Extraer todo**.
2. Cierra MT5 (los bots de la demo quedan parados mientras tanto).
3. Doble clic en **`PROBAR.bat`**. Si Windows avisa: Más información → Ejecutar de todas formas.
4. MT5 se abre y se cierra solo, dos veces. La primera vez baja historia y puede tardar.
5. Mándame el `.zip` que deja en Escritorio → `Resultados_UltimateC`. Lleva los reportes y registros (incluyen tu número de cuenta, ninguna contraseña).
6. Vuelve a abrir MT5 para que la demo siga.

| Versión | Qué opera en H1 | Gráfico |
|---|---|---|
| `CC_UltimateC_H1_Actual` | BTC: venta BSL 4.5 % | BTCUSD H1 |
| `CC_UltimateC_H1_Anterior` | US500 y USTEC: Bot 24 h 4 %; BTC: venta BSL 4.5 % | US500 H1 (abre solo los otros dos) |

## A mano
Copia los `.mq5` a `MQL5\Experts`, compila (F7) y en el Probador elige bot, gráfico de la tabla, H1, 2018.01.01 a 2026.12.15,
"1 minute OHLC", depósito 10000, 1:100. **No cargues ningún preset**: los valores ya están dentro. Si cambiaste algo: Inputs → clic derecho → Defaults.

## Con qué comparar (Python, hipotético, $10,000, ene 2018 a dic 2026)
| | Operaciones | Saldo final | Peor caída |
|---|---|---|---|
| Actual | 164 | $46,580 | 20.9 % |
| Anterior | 352 | $28,703 | 28.7 % |

El FVG a FVG y el oro son M15 y no entran en esta prueba: el resultado no es el del Ultimate C completo.
Si el Journal dice `STOP DURO`, el bot llegó a su límite de pérdida y dejó de operar.
