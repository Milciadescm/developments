> v3.12 (26 dic 2026): si el lote pasa del máximo por orden del broker (IC: 250 lotes en USTEC/US500), la orden se parte en varias. Pruebas por mercado en `descargas/Probador_Ultimate`.

# CC Mezcla v3.10 — versión ULTIMATE para la cuenta real (13 dic 2026)

**Hipotético (backtest jul 2024 - dic 2026), lotes reales desde $2,500.** Script: `fibfvg/ultimate_real.py`, resultados en `results/ultimate_real.json`.

Tres instancias en la misma cuenta real:

| Gráfico | EA | Preset | Qué hace | Cuándo opera |
|---|---|---|---|---|
| US500 H1 | `CC_Mezcla.mq5` | `Real_2500_Ultimate.set` | Bot 24 h 4 % + BSL BTC 4.5 %, con freno | Siempre |
| XAUUSD M15 | `CC_M1_Asistente.mq5` | `Ultimate_Oro_Origen_XAUUSD.set` | Compra en el regreso al OB/RB/FVG H4 en discount, 1 % | Solo con saldo de $5,000 o más |
| XAUUSD M15 (otro gráfico) | `CC_M1_Asistente.mq5` | `Ultimate_Oro_AMD_XAUUSD.set` | CC-AMD oro con sesgo W + D, 0.5 % | Solo con saldo de $5,000 o más |

**Freno (si pasa esto, entonces aquello):**
- Tras 2 pérdidas seguidas, la mitad del riesgo.
- Si la cuenta cae 20 % desde su máximo, el riesgo baja a 0.8 % (una quinta parte). Desde v3.10 el BSL también se reduce.
- Si cae 30 %, el bot se detiene (HALT).

Los presets de oro no tienen freno. En la simulación sí lo tenían, así que en vivo el oro arriesga un poco más que en la prueba.

| Desde $2,500 | 10 % peor | Mediana | 10 % mejor |
|---|---|---|---|
| 12 meses | $2,801 | $4,596 | $8,581 |
| 24 meses | $3,975 | $8,957 | $21,371 |
| 36 meses | $6,427 | $17,593 | $51,620 |

**Caídas:** la peor caída histórica fue de 20.4 %. En 1 de cada 20 caminos del Monte Carlo llega a 25.9 %, y 5.5 % de los caminos terminan el año 1 en pérdida.

Para instalarlo, sigue los mismos pasos de abajo con `Real_2500_Ultimate.set`. Para el oro, abre dos gráficos XAUUSD y carga el Asistente con cada preset.

---

# CC Mezcla: un solo bot, dos perfiles (13 dic 2026)

**Qué es:** el Bot 24 h V2 (diario y 4 horas, BTC, S&P 500 y Nasdaq, entradas de 08:00 a 18:00 NY, todo cerrado en 24 h y el
viernes 16:00 NY) más **BSL BTC**, la venta después del barrido de un alto H4 en premium con MSS en M15. Va en **un gráfico** y
opera los tres mercados.

| Perfil | Archivo | Riesgo | Protecciones | Hipotético al año | Caída 95 % (Monte Carlo) |
|---|---|---|---|---|---|
| Cueto & Co. **Prop** (GFT $100K) | `GFT_100K_Mezcla.set` | Bot 24 h 0.6 % + BSL 0.3 % de $100K | flotante ≤ 0.9 %, diario 3 %, trailing 6 %, sin fin de semana | ~+10 % | 4.9 % (el V2 al 0.9 % tenía 7.6 %) |
| Cueto & Co. **Real** ($2,500) | `Real_2500_Mezcla.set` | Bot 24 h 1 % + BSL 1.5 % del saldo actual | stop duro: se detiene si cae 10 % | ~+21 % (mediana +21.9 %) | 10.4 % |

La cuenta real de $2,500 no opera oro ni plata (regla de cuentas pequeñas, menos de $5K).

## Prueba de 1 año en otro ordenador (demo de IC con $2,500)
1. **Cuenta:** abre una demo nueva de IC Markets con **$2,500** de depósito y apalancamiento 1:100 o mayor.
2. **MT5:** instálalo y entra a la demo. En Observación de Mercado deben verse **BTCUSD, US500 y NAS100** con precio.
3. **Bot:**
   - Archivo → Abrir carpeta de datos → `MQL5/Experts` → pegar `CC_Mezcla.mq5` → abrir en MetaEditor → **Compilar (F7)**.
     Aún no se ha compilado; si sale un error, mándame la captura.
   - Pegar los `.set` en `MQL5/Presets`.
4. **Gráfico:** abre un gráfico **US500 H1**, arrastra `CC_Mezcla` → pestaña Parámetros → Cargar → `Real_2500_Mezcla.set` →
   marca "Permitir trading algorítmico" → Aceptar. Activa el botón **Algo Trading** de la barra.
5. **Arranque:** en la pestaña Expertos y en el log `MQL5/Files/FibFVG_Mezcla_<cuenta>.csv` debe aparecer:
   `START bsl=on 1.50% noweekend=no; profile=Real-2500-Mezcla; risk=1.00%; ... symbols=US500 BTCUSD NAS100 ... version=3-mezcla`.
6. **Que siga 1 año solo:**
   - Windows: Energía → "Nunca" suspender ni apagar la pantalla del disco; desactiva las actualizaciones con reinicio automático
     o programa su horario.
   - Inicio de sesión automático en Windows y un acceso directo de MT5 en la carpeta de Inicio (`shell:startup`): si el equipo se
     reinicia, MT5 vuelve a abrir con el gráfico y el bot (MT5 recuerda los gráficos abiertos).
   - Conexión por cable si se puede. Es una demo de IC, no la cuenta GFT: la regla de GFT de no usar VPS no aplica aquí.
7. **Verificación independiente:** conecta la demo a **Myfxbook**. La contraseña de inversor (solo lectura) la escribes tú en el
   sitio; nunca la compartas conmigo.

## Qué revisar cada mes (5 minutos)
- El panel del gráfico: saldo, caída y "BSL BTCUSD: N altos vigilados".
- El log CSV: ORDER, FILL y EXIT con R por operación, setup (A-daily, B-4h o BSL-btc) y motivo de salida.
- Si aparece **HALT**, se tocó el stop duro del 10 %. El bot se detiene. Avísame antes de reiniciarlo.

## Qué esperar en 12 meses (hipotético, Monte Carlo)
| | 10 % peor | Mediana | 10 % mejor |
|---|---|---|---|
| Saldo a 12 meses (desde $2,500) | $2,654 | **$3,038** | $3,566 |
| Saldo a 36 meses | $3,550 | **$4,528** | $5,988 |

- **Ritmo:** unas 43 operaciones al año (29 del Bot 24 h + 14 BSL), con meses sin operar.
- **Probabilidad de cerrar el año en pérdida:** 2 % en el Monte Carlo.
- **Stop duro:** en ~5 % de los años la caída llega al 10 % y el bot se detiene solo.

## Antes de dejarlo solo (recomendado)
Corre el **Probador de Estrategias** con `Real_2500_Mezcla.set`, depósito 2,500, H1, "1 minute OHLC", desde 2025-01-01. Así ves
en minutos que el bot encuentra los mercados y que hace ventas BSL en BTC (comentario `BSL <número>`).
