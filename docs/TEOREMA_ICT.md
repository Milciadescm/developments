# Teorema ICT de Cueto & Co. — el ojo del bot (versión 0, 11 dic 2026)

Objetivo: escribir como reglas medibles lo que el ojo entrenado en ICT ve en el gráfico, para que el bot pueda notar las
mismas confluencias. Cada confluencia entra al bot **solo** si pasa los 4 controles (CLAUDE.md). Mientras tanto vive en el
manual CC-M1 y en el asistente de ejecución (`mql5/CC_M1_Asistente.mq5`).

## Confluencias (en el orden en que el ojo las lee)

| # | Confluencia | Cómo se mide | Estado |
|---|---|---|---|
| 1 | Sesgo de marco alto (M / W / D) | rangos mensual y semanal en la misma dirección | Probada en el bot Hold (Billetera 2) |
| 2 | Rango de acumulación, HH / LL / equilibrio | máximo, mínimo y 50 % de los últimos días | Usada en CC-M1 |
| 3 | Mitad cara / barata (premium / discount) | ventas solo arriba del equilibrio, compras abajo | Regla CC-M1 (9 dic); en el FOMC mejora el resultado |
| 4 | Barrido de liquidez (stops arriba del HH o abajo del LL) | vela que pasa el nivel y cierra otra vez dentro | Probada en 33 FOMC: en el primer barrido pierde; esperando la mecha +0.65R (t 1.57) |
| 5 | Hora de la noticia (FOMC, CPI, NFP) | la mecha de la noticia suele ser la trampa | FOMC probado; CPI pendiente (falta calendario) |
| 6 | OB de origen (el bloque que inició el movimiento) | último bloque contrario antes del impulso | Referencia de invalidación en el asistente; sin probar como stop |
| 7 | Alto más bajo / bajo más alto tras la noticia (segundo -OB) | nuevo -OB debajo de la mecha, con MSS y BOS | Visto el 10 dic (-OB ~3,800, BOS ~3,645); **pendiente de prueba** |
| 8 | FVG y MSS / BOS | hueco de 3 velas; ruptura de estructura | FVG probado en los bots FibFVG |
| 9 | Marcas débiles (*weak highs / lows*) en M y W | altos/bajos sin barrer en mensual y semanal: imanes del precio | Pendiente de definir y probar |

## Expectativa de oro (hipótesis del 11 dic 2026, no es señal)
- **Pierna 1:** desde el ATH (~5,600, ene 2026) hasta el bajo del rango 3,426.8; el -OB de venta marcado en ~3,891 es su origen.
- **Pierna 2 esperada:** descuento hasta **~3,200**, donde hay marcas débiles en mensual y semanal, antes de un rally fuerte.
  Puede pasar antes de tocar 3,200.
- **Relación con índices:** la misma lógica se espera en NASDAQ y S&P 500 (caída antes del rally). Pendiente de medir la relación oro–índices.
- **Invalidación:** cierre semanal por encima del -OB de origen (~3,891).
- El algoritmo lleva el precio como una serpiente: recompensa a los pacientes y castiga a los impacientes. Por eso el asistente
  espera la mecha completa y bloquea el stop.

## Próximas pruebas (en orden)
1. Confluencia 7: venta en el segundo -OB (alto más bajo) después de la noticia, en los 33 FOMC.
2. Confluencia 9: definir "marca débil" en M y W y medir si el precio la visita antes de girar.
3. CPI y NFP con un calendario real.
4. Puntaje de confluencias: ¿más confluencias = más R por operación? Solo si cada una pasa sola.

## Resultados del 11 dic 2026 (hipotéticos, oro M15 sep 2022 – dic 2026)

**Entrada en el MSS / -OB** (`python -m fibfvg.ob_mss XAUUSD 1h`; lógica propia escrita desde ICT, no copia del indicador):

| Contexto | Marco | Operaciones | R (2R) | t | Mitad 1 / mitad 2 | Caída $100K |
|---|---|---|---|---|---|---|
| Todo MSS | M15 | 1,338 | −0.01 | −0.35 | −0.04 / +0.05 | 37 % |
| MSS + barrido + sesgo diario | M15 | 212 | +0.04 | 0.43 | −0.05 / +0.29 | 23 % |
| MSS + barrido + sesgo diario | **H1** | 34 | **+0.26** | 1.46 | +0.11 / +0.49 | 2.3 % |
| MSS + barrido, 48 h después del FOMC | **H1** | 12 | **+0.52** | 1.57 | +0.31 / +0.82 | 0.8 % |
| Reentrada en el -OB (orden límite) | M15 / H1 | 155 / 37 | −0.04 / −0.19 | < 0 | — | — |

Lectura: el MSS por sí solo no da ventaja (en M15 hay demasiados). Funciona **con contexto**: barrido de liquidez antes, sesgo
diario a favor, marco de 1 hora o después de una noticia. Ninguna pasa t ≥ 2 todavía (pocas operaciones).

**Killzones (KZP)** (`python -m fibfvg.killzones`): el alto y el bajo de cada killzone se tocan otra vez antes del cierre del día siguiente
en 65–92 % de los días (oro: Asia 82/77 %, Londres 84/80 %, NY AM 75/67 %, NY PM 77/69 %). Son **imanes** (objetivos de liquidez), no puntos de giro:
vender el barrido del alto de Asia durante Londres pierde (oro −0.15R, t −2.95; BTC −0.12R; S&P −0.05R; Nasdaq 0.00R).
Uso correcto: el lado de la killzone que no se ha tocado es el objetivo; la entrada necesita otra confluencia (MSS en H1, sesgo, noticia).

## Piedra, papel o tijera entre sesiones (11 dic 2026) — `python -m fibfvg.sesiones_rps`

Asia → Londres → NY AM; NY PM cierra el día y arranca el siguiente. ~1,080 días por mercado (oro, S&P, Nasdaq, BTC).
- **Londres casi siempre juega contra Asia:** toma el alto o el bajo de Asia el 78–87 % de los días (oro: alto 42 %, bajo 36 %).
- **NY AM tiende a seguir a Londres, no a voltearlo:** si Londres tomó el alto de Asia, NY AM toma el alto previo el 40–48 % de las
  veces y el bajo solo el 19–29 % (igual al revés).
- **La dirección de NY (09:30–16:00) no depende de lo que hizo Londres:** 47–56 % de días alcistas en todas las jugadas (t < 1.4).
- Una sola combinación sobresale en oro: Londres dentro de Asia + NY AM toma el alto → de las 11:00 a las 16:00 sube el 77 % de los días
  (+0.09 ATR, t 2.93, ambas mitades positivas, 47 días). Pero son 64 combinaciones probadas; una con t ≈ 3 puede salir por azar.
  Queda como **candidata a vigilar**, no como regla.
- Conclusión: las sesiones solas no son un juego con ganador fijo; la ventaja aparece cuando se juntan con el sesgo de marco alto,
  el OB de origen sin mitigar y la noticia (como el 9–10 dic).

**Pendiente (observación del usuario):** el OB del 16 nov (~3,881) siguió activo: el precio ni siquiera llegó a 3,880, y el nivel
de 60 (3,860) se respetó con sesgo de venta. Prueba siguiente: los OB de 4h/diarios sin mitigar y los niveles redondos como resistencia.

## Poder de 3 por sesiones: Asia acumula, Londres continúa o manipula, NY distribuye (11 dic 2026) — `python -m fibfvg.amd`

Días en que Londres toma **un solo** lado del rango de Asia (oro 838, S&P 790, Nasdaq 804, BTC 727). Cómo cierra NY (16:00):

| Mercado | Continuación (más allá de Londres) | Manipulación (cruza todo Asia) | Sin resolver |
|---|---|---|---|
| Oro | 38.5 % | 19.1 % | 42.4 % |
| S&P 500 | 45.3 % | 29.7 % | 24.9 % |
| Nasdaq | 45.4 % | 30.1 % | 24.5 % |
| BTC | 37.3 % | 18.2 % | 44.6 % |

**Regla en vivo (lectura a las 09:30 NY):** si el precio sigue fuera del rango de Asia, del lado que tomó Londres → operar a favor
(continuación), stop en el medio de Asia, objetivo 2R, cierre a las 16:00 (cabe en GFT). Si volvió dentro de Asia → operar en contra (manipulación).

> **Corrección del 11 dic 2026 (error en la prueba).** La primera versión de esta prueba contaba como "continuación" días en que, a las
> 09:30, el precio ya había cruzado al otro lado de Asia: el stop (medio de Asia) quedaba del lado equivocado y la operación salía como
> ganancia falsa de ~+1R (≈15 % de las operaciones). Los números de t 5.57 / +0.21R publicados antes eran **falsos**. Corregido en
> `fibfvg/amd.py` (`trade()` rechaza stops del lado equivocado). Estas son las cifras corregidas (hipotéticas, backtest):

| Lectura | Mercado | Operaciones | R | t | Mitad 1 / mitad 2 | Caída $100K al 0.75 % | Stop mediano |
|---|---|---|---|---|---|---|---|
| Continuación | Oro | 484 | +0.08 | 2.02 | +0.07 / +0.11 | 9.2 % | 178 pips |
| Continuación + sesgo diario | Oro | 246 | +0.14 | 2.36 | +0.12 / +0.16 | 6.4 % | 183 pips |
| **Continuación + sesgo W (media 4 sem.) + D** | **Oro** | **197** | **+0.17** | **2.54** | +0.19 / +0.13 | — | — |
| Continuación | Nasdaq | 491 | +0.02 | 0.41 | +0.04 / −0.02 | 15.0 % | 1,014 pips |
| Continuación + sesgo W + D | Nasdaq | 224 | +0.16 | 1.86 | +0.21 / +0.05 | — | — |
| Continuación (con o sin sesgo) | S&P 500 | 469 / 219 | −0.04 / 0.00 | < 0.1 | — | 15–25 % | 206 pips |
| Continuación (con o sin sesgo) | BTC | 394 / 205 | −0.03 / +0.04 | < 0.6 | — | 5–17 % | 1,032 pips |
| Manipulación | los 4 | 217–271 | −0.08 a +0.09 | < 1.1 | — | — | — |

**Lectura corregida:** lo que Londres empieza, NY lo continúa un poco más de lo que lo voltea, pero la ventaja es **pequeña** y solo
se sostiene en **oro** (y algo en Nasdaq con sesgo W + D, t < 2). S&P y BTC no tienen ventaja. La manipulación existe (19–30 % de los
días) pero a las 09:30 no se distingue.

**Los 4 controles contra el Bot 24 h (+0.46R, t 2.12) — oro con sesgo W + D:** (1) R por operación: **falla** (+0.17 < +0.46);
(2) ambas mitades: pasa; (3) t ≥ 2: pasa (2.54); (4) caída < 5 %: **falla** (6.4 % con sesgo diario al 0.75 %).
→ **No reemplaza al Bot 24 h.** CC-AMD queda como **opcional en demo** (oro con sesgo W + D; Nasdaq solo en observación), fuera del preset por defecto.

### Sesgo semanal y diario sobre CC-AMD (11 dic 2026, corregido) — `python -m fibfvg.amd_sesgo`
- **El sesgo NO dice de antemano qué lado de Asia tomará Londres:** 49–57 % en todos los mercados. Antes de Londres es casi una moneda.
- **Después de Londres, el sesgo sí filtra:** oro todas +0.08R → con W + D +0.17R (t 2.54); Nasdaq +0.03R → +0.16R (t 1.86, mitad 2 solo +0.05).
  Operar **contra** W y D no sirve (oro +0.03R, Nasdaq −0.02R). S&P y BTC: nada.
- Sigue muy por debajo del +0.46R del Bot 24 h por operación.

## PD Arrays: ¿dónde reacciona el precio? (11 dic 2026) — `python -m fibfvg.pdarrays`
Primer toque de cada nivel (hasta 5 días), llegando desde el lado esperado. ¿Reacciona 1X antes de atravesarlo 1X?
X = 100 pips en oro (estándar 1R = 100 pips) y 0.25 ATR diario en los demás. Control = nivel al azar del día anterior.
Hipotético, sep 2022 – dic 2026 (BTC desde ene 2024).

| Oro | Toques | Reacciona | vs azar (46 %) | Lectura |
|---|---|---|---|---|
| FVG alcista H1 | 2,483 | 52.5 % | +6.5 | Mejor soporte; 1:2 +0.11R t 3.75 pero mitad 2 −0.01 → no pasa |
| Bajo de Asia | 919 | 51.9 % | +5.9 | Soporte leve |
| FVG alcista 4h | 677 | 51.3 % | +5.3 | Soporte leve |
| PDL / OB alcista H1 y 4h / bajo de Londres | 267–1,233 | 49–51 % | +3 a +5 | Leve |
| Apertura de medianoche, equilibrio del día anterior | ~1,000 | 49–51 % | +3 a +5 | Neutro |
| **Alto de Asia** | 962 | **43.9 %** | −2 | **Se rompe más de lo que rechaza** |
| **Número redondo ($50)** | 1,295 | **41.4 %** | −5 | **Se rompe** |
| **PDH (alto de ayer)** | 783 | **40.1 %** | −6 | **Imán: 60 % de las veces lo pasa 100 pips** |
| **Alto semana / mes anterior** | 99 / 17 | **38 % / 18 %** | −8 / −28 | **Imán** |

Nasdaq, S&P y BTC: ningún PD Array reacciona más de ~51 %, y los altos/bajos de día y semana anteriores se rompen más que el azar.

**Lectura para la narrativa:** los altos y bajos anteriores (día, semana, mes, Asia, números redondos) **no son paredes, son imanes**
(liquidez que el algoritmo va a buscar). Las zonas que sí frenan un poco son los **huecos (FVG) y los bajos de sesión a favor de la
tendencia**, y la ventaja es pequeña (2–6 puntos sobre el azar). Ningún PD Array solo pasa los 4 controles: sirven para leer
**hacia dónde va** el precio (la liquidez del otro lado), no como entrada.

## Gráficas de referencia (para la narrativa de todos los mercados)
- `docs/graficas/2026-12-11_XAUUSD_15m_KZP_LuxAlgo.png` — Oro M15, 4–11 dic 2026, 10:53 NY, precio 3,695.6.
  Tabla KZP de ese momento (rango / % de días que se toma el alto / el bajo): Asia 37.93 (64 % / 74 %), NYPM 35.05 (84 % / —),
  RTH 46.92 (57 % / 64 %), día anterior 98.585 (40 % / 58 %), semana anterior 212.76 (38 % / 62 %), mes anterior 283.385 (0 % / 50 %).
  Marcas: -OB 10 dic ~3,805 (bajo el Alto de Londres), FOMC 9 dic alto 3,854.375, bajo 3,630.720, +OB 4 dic ~3,630, PWL ~3,570,
  11 dic: bajo de Asia ~3,650 tomado, rally a ~3,740 (alto de Londres / NYPM), regreso a ~3,695 (cierre/PWL/PDL).
  Narrativa del usuario: hay PD Arrays (16 según ICT) donde el precio reacciona, consolida o distribuye, desde y hacia esos niveles.

## SMT y quién marca el tono (11 dic 2026) — `python -m fibfvg.smt`
Gráficas de referencia del 11 dic: `docs/graficas/2026-12-11_{NAS100,US500,BTCUSDT,ETHUSDT,BNBUSDT,XAGUSD}_15m_KZP_LuxAlgo.png`.
Datos: IC (oro, plata, Nasdaq, S&P desde 2022) y Binance M15 (BTC, ETH, BNB desde 2024, `fibfvg/binance_m15.py`). Hipotético.

**Familias (correlación de retornos diarios):** Nasdaq–S&P 0.95; BTC–ETH 0.82, BTC–BNB 0.73, ETH–BNB 0.71; oro–plata 0.79.
Entre familias es débil: oro–Nasdaq 0.21, oro–BTC 0.17, Nasdaq–BTC 0.42. Cada familia se lee junta; las familias no se guían entre sí.

**¿Quién hace primero el alto/bajo del día?** Dentro de cada familia casi siempre en la misma vela de 15 min (Nasdaq/S&P 54–66 %,
BTC/ETH 42–53 %) y cuando no, mitad y mitad: **no hay un líder fijo**. Oro hace su extremo antes que Nasdaq (49 % vs 37–40 %) y BTC
antes que Nasdaq (51 % vs 38 %) por horario (abren antes), no porque los anticipen.

**SMT mecánica** (uno barre el PDH/PDL o el rango de Asia antes de las 12:00 NY y el otro no; entrada cuando el que barrió cierra de
vuelta; stop en el extremo del día; 2R; cierre 16:00 NY): **pierde en los 5 pares** — Nasdaq/S&P −0.09 a −0.11R, oro/plata −0.12 a
−0.16R (t −3.6), BTC/ETH −0.01 a −0.11R, con BNB −0.03 a −0.13R — y no mejora al barrido sin divergencia (control −0.04 a −0.22R).
La divergencia es muy común (oro/plata: 823 días con SMT en el PDH/PDL), por eso sola no distingue la manipulación.

**Regreso al rango de Asia:** si el día cierra fuera del rango de Asia, el precio vuelve a tocar ese borde en 1 día 52–58 % y en
3 días 61–70 % (oro 63 %, Nasdaq 61 %, BTC 69 %, ETH 70 %). Es probable, pero no más que cualquier nivel cercano (ver PD Arrays).

## SMT con noticia y barrido de nivel grande (11 dic 2026) — `python -m fibfvg.smt_noticia`
FOMC (2022–26), CPI y NFP (2024–26); niveles grandes: día, semana y mes anteriores; ventana hasta las 17:00 NY del día siguiente.
| Par | SMT (solo uno barre) 2R 24 h | Sin SMT (los dos barren) 2R 24 h |
|---|---|---|
| Nasdaq / S&P | 47 ops, −0.26 a −0.30R | 58 ops, 0.00 a +0.04R (3R: +0.21 a +0.24R) |
| Oro / plata | 67 ops, −0.10 a −0.19R | 59 ops, +0.06 a +0.07R |
| BTC / ETH | 59 ops, −0.09 a +0.14R | 44 ops, +0.22R (3R, 5 días: +0.46R, t 1.68) |
SMT en el nivel **semanal** tras el FOMC: 13 operaciones, 12 pérdidas (−0.95R). **Con noticia la SMT empeora:** cuando solo uno
barre el nivel grande, el otro casi siempre lo alcanza después (la divergencia se resuelve con continuación, no con reversa).
Lo que funciona un poco mejor es el barrido **de los dos** (FOMC + nivel mensual, sin SMT: 10 ops, +0.66R, t 1.82). Muestras chicas.

## Premium / discount de los PD Arrays (11 dic 2026)
Equilibrio = mitad del rango de la semana anterior. Expectativa ICT: comprar PD Arrays en discount y vender en premium.
- Oro: comprar en discount 49.8 %, vender en premium 45.2 % (peor que el azar en premium, 41.9 %). **Comprar FVG alcista H1 en
  premium**: 1,582 toques, 53.3 %, 1:2 +0.18R, t 4.84, mitades +0.22 / +0.09 (tendencia alcista del oro; < +0.46R del Bot 24 h).
- Nasdaq, S&P y BTC: discount vs premium casi no cambia (48–50 % en compras, 47–49 % en ventas).
- En los 4 mercados las compras reaccionan mejor que las ventas (2022–26 fue alcista). El premium/discount de la semana anterior
  **no mejora** la reacción; lo que manda es la tendencia.

## Premium/discount con el rango del impulso (11 dic 2026)
Rango = último alto y último bajo de fractal H4 confirmados al momento del toque; OTE = 62–79 % del retroceso.
Oro: compras en discount 50.4 % vs en premium 52.0 %; ventas en premium 46.3 % vs en discount 46.8 %; OTE compra 50.1 %, venta 46.4 %.
Nasdaq, S&P, BTC: 46–52 % en todas las zonas, y la OTE no mejora (45–48 %). **Con el impulso tampoco cambia nada:** la zona del
rango no predice la reacción; las compras ganan a las ventas por la tendencia de 2022–26.

## La sacudida diaria (11 dic 2026) — `python -m fibfvg.sacudida`
Día de 00:00 a 16:00 NY; control = las mismas velas M15 del día barajadas (misma volatilidad, sin horario).
| | Oro | Plata | Nasdaq | S&P | BTC | ETH |
|---|---|---|---|---|---|---|
| Judas (el extremo contrario llega primero) | 87 % | 88 % | 88 % | 89 % | 89 % | 89 % |
| Mismo con velas barajadas (azar) | 88 % | 89 % | 89 % | 89 % | 88 % | 87 % |
| Toma los dos lados de Asia | 49 % | 49 % | 71 % | 73 % | 43 % | 38 % |
| Azar | 51 % | 52 % | 70 % | 71 % | 45 % | 45 % |
| A las 09:30 ya tomó un lado de Asia → toma el otro | 25 % | 25 % | 49 % | 48 % | 28 % | 25 % |
| … → cierra del lado que barrió | 74 % | 70 % | 66 % | 65 % | 68 % | 72 % |
**La sacudida es real pero es la volatilidad, no un guion:** un mercado con las mismas velas en orden al azar sacude igual (88 %).
Lo que sí tiene horario: el extremo contrario se hace casi siempre antes de NY (oro: madrugada 33 %, Londres 23 %, 05–09:30 26 %,
NY AM 14 %, NY PM 5 %). Si a las 09:30 ya se tomó un lado de Asia, el día casi nunca va a buscar el otro en metales y cripto (25–28 %)
y cierra de ese lado 68–74 % → es la continuación de CC-AMD (+0.08R en oro, +0.17R con sesgo W + D), no una reversa.

## Quarterly Theory / secuencia de cuartos (12 dic 2026) — `python -m fibfvg.cuartos`
Referencia del usuario: video "Quarterly Theory / Quarter sequence / The Enigma" (Q1 acumulación, Q2 manipulación, Q3 distribución,
Q4 continuación o reversa; true open = apertura de Q2). Escalas: semana (lun–jue), día (18–00, 00–06, 06–12, 12–18 NY) y sesión
(6 h en 4 de 90 min). Control: los mismos 4 cuartos en orden al azar. Hipotético.

**Día (% de días, real vs azar):**
| | Oro | Nasdaq | S&P | BTC |
|---|---|---|---|---|
| Extremo contrario en Q2 (00–06) | 22 vs 25 | 20 vs 28 | 22 vs 27 | 20 vs 26 |
| Extremo contrario en Q3 (06–12) | **23 vs 15** | **36 vs 15** | **34 vs 15** | 21 vs 14 |
| Extremo a favor en Q3 | **44 vs 22** | 30 vs 22 | 26 vs 22 | 26 vs 21 |
| Extremo a favor en Q4 (12–18) | 41 vs 57 | **65 vs 56** | **70 vs 54** | 58 vs 55 |
| Extremo a favor en Q1 o Q2 | 15 vs 21 | **5 vs 22** | **5 vs 24** | 16 vs 24 |
| Vuelve al true open (00:00) en Q3/Q4 | 67 vs 61 | **77 vs 61** | **77 vs 62** | 71 vs 62 |

**Lectura:** el orden de los cuartos sí importa (el real se aparta del azar), pero no como dice la teoría: la manipulación del día no
está en Q2 sino en **Q3 (06–12, la apertura de NY)**, y la distribución es Q3 en oro y **Q4 (12–18)** en índices. En índices el
extremo a favor casi nunca se hace antes de las 06:00 (5 %). Sesión de 90 min: en metales el extremo contrario sí cae algo más en
Q2 (31 % vs 26 %). Semana: en índices el extremo a favor cae el jueves 69–70 % (azar 61–62 %); en cripto el contrario el lunes 64–66 % (azar 54 %).

**Operaciones (día):** reversa de lo que barrió Q2 a las 06:00 (la teoría): oro −0.10R (t −2.1), plata −0.19R, índices y cripto ≈ 0 a −0.06R.
Continuación: oro **+0.08R, t 2.25** (mitades +0.07 / +0.11; es la misma ventaja de CC-AMD), resto ≈ 0 o negativo.
Imán del true open (a las 06:00 ir hacia la apertura de medianoche, 1:1): −0.03 a −0.06R en los 6 mercados.
→ El tiempo ordena el día, pero ninguna regla de cuartos pasa los 4 controles. Sirve para la narrativa: **en índices no buscar el
extremo del día antes de las 06:00; la manipulación llega en la apertura de NY y el movimiento se completa en la tarde.**

## Cuartos semanales: el jueves en índices (13 dic 2026) — `python -m fibfvg.jueves`
Dirección de la semana conocida AL ABRIR el día (precio vs true open semanal = apertura del martes). Entrada a la apertura del día,
stop al otro lado del día anterior, objetivo 2R o el extremo de la semana, cierre a las 18:00 NY (cabe en 24 h). Hipotético.
| | Nasdaq | S&P | Oro | BTC |
|---|---|---|---|---|
| Miércoles pasa el extremo de la semana a favor | 66 % | 70 % | 65 % | 55 % |
| **Jueves** pasa el extremo de la semana a favor | 58 % | 62 % | 52 % | 43 % |
| Viernes | 56 % | 60 % | 48 % | 50 % |
| Operar el jueves a favor de la semana, 2R | **−0.11R** (t −1.7) | −0.10R | −0.05R | +0.03R |
| Jueves, objetivo = extremo de la semana | **−0.12R** (t −2.2) | −0.05R | −0.04R | −0.03R |
| Jueves + sesgo de la semana anterior, 2R | −0.06R | 0.00R | +0.04R | +0.14R (77 ops) |
**El 69–70 % del jueves de la prueba de cuartos era a posteriori** (la dirección se definía con el cierre del jueves). Sabiendo solo lo
que se sabe al abrir el jueves, el jueves es el día que MENOS continúa de los tres y operarlo pierde en índices. Rechazado.

## Viernes con sesgo W + D, confluencia y regreso al origen (13 dic 2026)
- Viernes a favor de la semana con sesgo W + D:
  - S&P +0.08R, 68 % de aciertos con objetivo en el extremo de la semana, t 0.9.
  - Nasdaq +0.02R.
  - Oro −0.02R (venta con W + D −0.35R, t −3.4).
  - Ninguno pasa (`fibfvg/jueves.py`).
- Confluencia a las 09:30 (5 señales: lado de Asia, true open del día, true open de la semana, sesgo W, sesgo D), acierto de la
  dirección hasta las 16:00:
  - con las 5 a favor: Nasdaq 58.7 %, BTC 60.5 %, oro 55.9 %;
  - S&P 49.6 %;
  - el 100 % no existe (`fibfvg/confluencia.py`).
- Regreso al punto de origen en la semana: pasa 20–25 % de las veces y la ruptura sigue más de lo que regresa
  (`fibfvg/origen_semanal.py`).
- Detalle por mercado: `docs/CONOCIMIENTO_MERCADOS.md`.

## Framework de 5 PD arrays H4 + MSS M15 (13 dic 2026)
- Las estructuras BSL/SSL, RB, OB, BRK y FVG en H4 reaccionan 49–52 %, igual que niveles al azar. Premium/discount no ayuda.
- Lunes-martes en premium anuncia continuación al alza en oro e índices (nuevo alto miércoles-viernes 72–78 %), no una semana
  bajista. La excepción es BTC: 63 % bajista.
- Candidata: BTC, barrido del alto H4 en premium + MSS M15: +0.39R, t 2.48. No pasa el control 1. Queda en observación.
- Detalle y entrenamiento visual: `docs/CONOCIMIENTO_MERCADOS.md`.

## Ida y vuelta OB de origen → liquidez → origen (13 dic 2026)
- La compra en un OB/RB/FVG H4 en discount con objetivo en el BSL de 20 velas H4 da en oro +0.20R, t 1.45, positivo en ambas
  mitades (stop 94 pips, objetivo 412 pips). Es candidata en observación.
- La venta al llegar al objetivo para volver al origen pierde (oro −0.47R, t −3.5). Las dos ganan solo 4–7 % de las veces.
