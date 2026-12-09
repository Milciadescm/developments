# Nomenclatura de bots — Cueto & Co. (propuesta corregida del 9 dic 2026)

Regla: el nombre es del **bot** (la estrategia). La cuenta la elige el **perfil** `.set`.
Un mismo bot puede correr en la cuenta de fondeo y en la cuenta real con perfiles distintos.

| Nombre | Archivo | Perfiles (cuenta) | Qué hace | Estado |
|---|---|---|---|---|
| **CC-24 "Bot 24 h"** | `FibFVG_Prop24_V2.mq5` | `GFT_100K_V2_Estandar.set` (fondeo, 0.9 %) · `Real_V2_Estandar_5pct.set` (cuenta real pequeña, 5 % con freno) | BTC, S&P 500, Nasdaq; señal diaria + 4 h en 0.705, stop en el origen del impulso; entradas 08–18 NY; todo cerrado en 24 h | **Fondeo GFT y cuenta real pequeña** |
| **CC-OR "Posiciones Oro"** | `FibFVG_Hold.mq5` | Billetera 2 grande | Oro y plata, posiciones de semanas, salida chandelier (plan v3) | Cuando la Billetera 2 ≥ $100K |
| **CC-ESC "Escalera"** | `CC_R1_Escalera.mq5` | — | US500 tendencia → BTC → oro mantener | En reserva (alternativa conservadora; no se usa) |
| **CC-M1 / CC-M2** | Diario | — | Operaciones manuales: swing y 24 h | Demo IC |
| **CC-X1 / CC-X2** | `FibFVG_GoldMidnight_V2.mq5` · `arsenal/SweepFVG_PropEA.mq5` | — | Experimentales de oro | Solo demo |
| CC-A1…A3 | `FibFVG_Pro.mq5` · `FibFVG_Prop24.mq5` · `FibFVG_GoldMidnight.mq5` | — | Versiones viejas | Archivo |

Los archivos ya instalados en MT5 no se renombran hasta aprobar esta tabla.
