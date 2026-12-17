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

## Prueba 3: modo CC-AMD en la demo (Asia hace el rango, Londres lo toma, NY continúa)
Presets: `Demo_IC_CC-AMD_NAS100.set` (gráfico NAS100) y `Demo_IC_CC-AMD_XAUUSD.set` (gráfico XAUUSD). Un gráfico por mercado, Magic distinto.
Qué hace solo, cada día de lunes a viernes:
1. 09:30–09:45 NY: mide Asia (20:00–24:00 NY del día anterior) y Londres (02:00–05:00 NY).
2. Opera solo si Londres tomó **un solo** lado de Asia, el precio **sigue fuera** de Asia de ese lado y el sesgo semanal y diario apunta igual.
3. Stop en el medio de Asia, objetivo 2R, riesgo `AMDRiskPct` (1 %), cierre a las 16:00 NY (nunca queda abierta de noche ni el fin de semana).
4. Oro solo si el saldo es >= `AMDGoldMinBalance` ($5,000); con menos anota AMD SIN JUGADA.
Revisa en el log: AMD ENTRADA (lote, stop y objetivo en pips), AMD SIN JUGADA (con el motivo) y AMD CIERRE 16:00.
Hipotético (backtest corregido el 11 dic 2026): oro con sesgo W + D +0.17R, t 2.54; Nasdaq +0.16R, t 1.86. Es **opcional**: no supera al Bot 24 h.


## Prueba 4: modo Origen en la demo (oro: compra el regreso al OB de origen)
Preset: `Demo_IC_Origen_XAUUSD.set` en un gráfico **XAUUSD** (cualquier temporalidad), Magic 7713203. Vuelve a compilar (F7):
el archivo `CC_M1_Asistente.mq5` es nuevo (versión 1.10).

Qué hace solo, al cierre de cada vela M15:
1. Arma velas H4 de 18, 22, 02, 06, 10 y 14 h NY (como la prueba; las H4 del servidor de IC empiezan una hora antes).
2. Busca zonas de compra recientes (últimos 5 días): +OB, +RB y +FVG.
3. Solo usa zonas en **discount** (debajo del equilibrio de la semana anterior) y con el precio **arriba** de la zona cuando aparece.
4. Pone una **compra limitada** en el borde alto de la zona:
   - stop = bajo de la zona − 0.1 × ATR diario;
   - objetivo = alto de las últimas 20 velas H4;
   - si el objetivo da menos de 1.5R, no pone la orden; si ya la había puesto, la quita;
   - riesgo 0.5 % del saldo;
   - máximo 2 compras a la vez.
5. Cada vela ajusta el objetivo. La orden vence a los 5 días de la zona; una compra abierta se cierra a los 5 días.
6. **No vende de vuelta** al llegar al objetivo: la prueba lo rechazó (oro −0.47R).
7. Solo opera con saldo de $5,000 o más (oro, regla de cuentas pequeñas).

Revisa en el log:
- ORIGEN ORDEN: zona, lote, stop y objetivo en pips, riesgo en $ y vencimiento.
- ORIGEN AJUSTE: el EA cambió el stop o el objetivo.
- ORIGEN BORRADA y ORIGEN VENCIDA: el EA quitó una orden.
- ORIGEN SALIDA TIEMPO: cerró una compra a los 5 días.
- En el panel: las zonas vivas.

Al 13 dic no hay zonas vivas: el +OB 3,775–3,795 era premium y el +FVG 3,668–3,688 ya se tocó. Es normal que pasen días sin
órdenes; en el backtest hubo unas 80 compras al año.

Hipotético (`fibfvg/vuelta.py`): oro +0.20R por operación, t 1.45, mitades +0.21 / +0.19, 342 operaciones.
- Stop mediano 94 pips; objetivo mediano 412 pips; gana solo el 26 % de las veces.
- Es **opcional y en observación**: no supera al Bot 24 h y no llega a t 2.
- Solo para la Billetera 2 (dinero real con $5K o más). No aplica a GFT: oro y operaciones de más de 24 h.
- Diferencia con la prueba: la compra limitada se llena con el precio ask, la prueba con el bid. Habrá algunos toques justos sin llenarse.

## Prueba 5: modo BSL en la demo (BTC: barrido del alto H4 en premium + MSS M15)
Preset: `Demo_IC_BSL_BTCUSD.set` en un gráfico **BTCUSD**, Magic 7713204. Vuelve a compilar (F7): versión 1.20, que ya incluye
Origen, CC-AMD y CC-M1.

Qué hace solo, al cierre de cada vela M15:
1. Vigila los altos fractales H4 de los últimos 5 días (velas de 18, 22, 02, 06, 10 y 14 h NY) que quedaron **arriba** del precio.
2. Cuando el precio **barre** uno de esos altos, el alto debe estar en **premium** (arriba del equilibrio de la semana anterior).
3. Si en las siguientes **2 horas** una vela M15 cierra **debajo del mínimo de las 8 velas previas al barrido** (MSS), vende
   a mercado:
   - stop = el alto desde el barrido;
   - objetivo = 2R;
   - riesgo 0.75 %;
   - cierre a las 24 h.
4. Solo una venta a la vez.
5. Regla GFT (no estaba en la prueba): no entra del viernes 16:00 al domingo 18:00 NY y cierra el viernes a las 16:45 NY.

Revisa en el log:
- BSL ENTRADA: alto barrido, equilibrio, MSS, stop y objetivo en pips, riesgo en $.
- BSL SIN JUGADA: anota el motivo.
- BSL SALIDA 24H y BSL CIERRE VIERNES.
- En el panel: los altos vigilados.

Hipotético (`fibfvg/framework.py`, datos de Binance 2024–2026): 52 operaciones (~18 al año), +0.39R, t 2.48,
mitades +0.38 / +0.41, gana 23 % de las veces a 2R. El control al azar da −0.04R. Stop mediano ~1,034 pips (BTC, 1 pip = $1).
Es **opcional y en observación**: no supera los +0.46R del Bot 24 h.
