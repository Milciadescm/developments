# CC-M1 Asistente: instalar y probar en la demo de IC

**Qué hace:** tú pones el ojo (dirección, HH, LL, OB de origen, hora de la noticia, objetivo). El EA pone la disciplina:
espera el barrido, espera a que termine la mecha, vende solo en la mitad cara (compra en la barata), pone el stop fuera de toda
la mecha, calcula el lote, entra solo y **no deja alejar el stop**. Si abres una operación manual que rompe la regla, te avisa.
No cambia ningún bot (Bot 24 h, Hold): usa otro número mágico (7713100).

## Instalar (MT5 de la demo de IC)
1. Archivo → Abrir carpeta de datos → `MQL5/Experts` → pegar `CC_M1_Asistente.mq5`.
2. Abrir en MetaEditor → Compilar (F7). Aún no se ha compilado: si sale un error, mándame la captura.
3. Los `.set` van en `MQL5/Presets` (o "Cargar" en la ventana de parámetros).

## Prueba 1: repetición del FOMC del 9 dic (Probador de Estrategias)
Probador → Experto `CC_M1_Asistente` → XAUUSD → M15 → del 2026.12.08 al 2026.12.12 → "Cada tick basado en ticks reales" →
modo visual. Cargar el preset y correr:

| Preset | Qué debería pasar |
|---|---|
| `Repeticion_FOMC_9dic2026.set` (espera probada hasta las 17:00 NY del día siguiente) | BARRIDO a las ~15:30 NY. Cuando termina la espera (10 dic 17:00 NY) el precio ya está debajo del equilibrio (3,784): **BLOQUEADO** y luego **VENCIDO**. No opera: no habría perdido los $728, pero tampoco habría ganado. |
| `Repeticion_FOMC_9dic2026_espera3h.set` (espera 3 horas, no probada como regla) | Debería vender entre ~3,790 y ~3,820 el 9 dic después de las 17:00 NY, stop ~3,854 (sobre la mecha 3,843.08), objetivo 3,654. |

`ServerGMTOffset=2` es para el Probador con IC en invierno (en verano de EE. UU., 3). En la cuenta en vivo déjalo en 99 (automático).

## Prueba 2: en vivo en la demo (riesgo 0.1 %)
Con `Demo_IC_plantilla.set`, marca tú un rango de 4 horas y llena Direction, RangeHigh, RangeLow (y OBOrigin, TakeProfit si los tienes). Revisa:
- [ ] El panel muestra HH, equilibrio, LL y el estado ("Esperando el barrido…").
- [ ] Al barrer el nivel, el log `MQL5/Files/CC_M1_Asistente_<cuenta>.csv` anota BARRIDO.
- [ ] Al cerrar una vela M15 de vuelta dentro, en la mitad correcta, anota ENTRADA con lote, stop y objetivo en pips.
- [ ] Mueve el stop más lejos a mano: en 5 segundos el EA lo devuelve (STOP DEVUELTO).
- [ ] Abre a mano una venta debajo del equilibrio con el stop dentro del rango: sale la alerta REGLA ROTA.
- [ ] Si el precio pasa el OB de origen antes de entrar: CANCELADO.

Un plan = una instancia en un gráfico. Para un plan nuevo: cambia los niveles y pon `ResetPlan=true` una vez, luego vuelve a `false`.

## Lo que dicen las pruebas (oro, 33 FOMC sep 2022 – oct 2026, hipotético)
| Espera después de las 14:00 NY | Operaciones | R por operación | t | Mitad 1 / mitad 2 |
|---|---|---|---|---|
| 1 h | 18 | +0.43 | 0.98 | +0.69 / −0.23 |
| 3 h | 17 | +0.52 | 1.20 | +0.70 / +0.08 |
| 6 h | 17 | +0.36 | 0.89 | +0.71 / −0.47 |
| 17:00 NY del día siguiente (por defecto) | 18 | **+0.65** | 1.57 | +0.80 / +0.11 |

Ninguna llega a t ≥ 2: el asistente es una herramienta de ejecución para el manual CC-M1, no una estrategia aprobada para el bot.
(`python -m fibfvg.fomc_espera`)
