# Ultimate C: pruebas limpias con doble clic (26 dic 2026)

1. Borra la carpeta del zip anterior y extrae este (**Extraer todo**).
2. Cierra MT5 y haz doble clic en **`PROBAR.bat`**. Corre 5 pruebas; no toques MT5 mientras tanto.
3. Mándame el `.zip` de Escritorio → `Resultados_UltimateC` (lleva tu número de cuenta, ninguna contraseña). Luego abre MT5 otra vez.

Al terminar se abre la carpeta con el `.zip` ya seleccionado: arrástralo al chat.

No hace falta borrar nada a mano: los bots van a una carpeta nueva (`Experts\CuetoCo`) y los valores recordados y registros viejos
de estos bots se apartan a la carpeta `antes`.

Todas: 2018.01.01 a 2026.12.15, $10,000, 1:100, "1 minute OHLC", valores dentro del bot (**sin preset**).

| Prueba | Gráfico | Con qué comparar (Python, hipotético) |
|---|---|---|
| `CC_UltimateC_H1_Actual` (BSL) | BTCUSD H1 | desde 2018: 164 operaciones, +26 pips cada una, 54 % ganadoras |
| `CC_UltimateC_H1_Anterior` (Bot 24 h + BSL) | US500 H1 | desde 2018: 352, +16 pips, 49 % |
| `CC_UltimateC_M15_F2F_USTEC` | USTEC M15 | desde sep 2022: 321, +50 pips, 30 % |
| `CC_UltimateC_M15_F2F_US500` | US500 M15 | desde sep 2022: 447, +45 pips, 34 % |
| `CC_UltimateC_M15_Oro_AMD` | XAUUSD M15 | desde oct 2022: 197, +14 pips, 53 % |

1R = 100 pips. Lo anterior a 2022 en M15 nunca se ha probado.
