# Nomenclatura de bots y libros — Cueto & Co. (propuesta del 9 dic 2026)

Regla: **CC-** + letra de cartera + número + nombre corto.
- **P** = Prop (cuentas de fondeo GFT, Billetera 1): nada más de 24 h ni fin de semana.
- **R** = Real (Billetera 2, dinero propio): se permite mantener posiciones.
- **M** = Manual (operaciones a ojo, registradas en el Diario).
- **X** = Experimental (solo demo, no entra a ninguna cartera hasta pasar los 4 controles).
- **A** = Archivo (versiones viejas: no se usan).

El nombre es del **bot**, no de la cuenta. La cuenta la dice el perfil `.set` (por ejemplo `GFT_100K_...` o `Real_500_...`).

| Nombre nuevo | Archivo actual | Cartera | Qué hace | Estado |
|---|---|---|---|---|
| **CC-P1 Prop24** | `FibFVG_Prop24_V2.mq5` | Prop (GFT) | BTC, US500, NAS100; señal diaria + 4 h en 0.705, stop en el origen del impulso, cierra en 24 h, entradas 08–18 NY | En vivo en GFT |
| **CC-R1 Escalera** | `CC_R1_Escalera.mq5` | Real (Billetera 2) | Un bot por etapas: US500 tendencia → BTC mantener → oro mantener; escalera de exposición y freno | Aprobado 9 dic 2026 |
| **CC-R2 Posiciones Oro** | `FibFVG_Hold.mq5` | Real (Billetera 2) | Oro y plata, posiciones de varias semanas, salida chandelier (plan v3) | Desde Billetera 2 ≥ $100K |
| **CC-X1 Medianoche Oro** | `FibFVG_GoldMidnight_V2.mq5` | Demo | Oro, 1 operación al día 00:00–14:00 NY | Experimental |
| **CC-X2 Sweep FVG** | `arsenal/SweepFVG_PropEA.mq5` | Demo | Oro M5, barrido de liquidez → MSS → FVG | Experimental |
| **CC-M1 Swing manual** | Diario: libro "MANUAL SWING" | Real/demo | Operaciones a ojo de varios días (p. ej. SWING #1) | Activo en demo IC |
| **CC-M2 24h manual** | Diario: libro "MANUAL 24H" | Prop/demo | Operaciones a ojo que cierran en 24 h | Activo en demo IC |
| CC-A1 | `FibFVG_Pro.mq5` | — | Primera versión (5 mercados) | Archivo |
| CC-A2 | `FibFVG_Prop24.mq5` | — | Prop24 V1 | Archivo (reemplazado por CC-P1) |
| CC-A3 | `FibFVG_GoldMidnight.mq5` | — | Medianoche V1 | Archivo |

Los archivos `.mq5` ya instalados en MT5 **no se renombran** hasta que se apruebe esta tabla (renombrar un EA que corre lo detiene).
