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

| Lectura | Mercado | Operaciones | R | t | Mitad 1 / mitad 2 | Caída $100K al 0.75 % |
|---|---|---|---|---|---|---|
| **Continuación** | Oro | 567 | **+0.21** | **5.57** | +0.22 / +0.18 | 4.9 % |
| **Continuación** | Nasdaq | 587 | +0.18 | 3.65 | +0.21 / +0.09 | 9.1 % |
| **Continuación** | S&P 500 | 572 | +0.13 | 2.81 | +0.13 / +0.14 | 8.1 % |
| **Continuación** | BTC | 456 | +0.10 | 2.24 | +0.07 / +0.14 | 7.4 % |
| Continuación + sesgo diario | Oro | 291 | +0.26 | 5.06 | +0.28 / +0.21 | 3.6 % |
| Manipulación | los 4 | 217–271 | −0.08 a +0.09 | < 1.1 | — | — |

Robustez (oro): positiva con objetivo 1.5R, 2R, 3R o sin objetivo; entrando 09:30 o 10:00; en largos (+0.13R) **y en cortos (+0.30R)**
(no es solo la tendencia alcista del oro). Con el doble de spread por deslizamiento en la apertura: oro +0.18R, Nasdaq +0.15R, S&P +0.09R, BTC +0.05R.

Cartera (ene 2024 – dic 2026, doble spread): oro solo al 0.75 % → ~22 % al año, peor caída 5.3 %; oro + Nasdaq + BTC al 0.33 % c/u → ~19 % al año, caída 4.7 %.

**Lectura:** el día típico es **continuación**, no manipulación: lo que Londres empieza, NY lo termina más veces de las que lo voltea.
La manipulación existe (19–30 % de los días) pero a las 09:30 no se distingue bien (la lectura acierta solo el 22–42 %).

**Los 4 controles contra el Bot 24 h (+0.46R, t 2.12):** (1) R por operación: **falla** (+0.21 < +0.46); (2) ambas mitades: pasa;
(3) t ≥ 2: pasa (5.57); (4) caída < 5 %: pasa en oro (4.9 %), falla en índices y BTC al 0.75 %.
→ **No reemplaza al Bot 24 h.** Queda como candidato **CC-AMD** (complemento, no sustituto) a decidir por el usuario; el siguiente paso es
subir su R por operación con confluencias (sesgo diario ya lo sube a +0.26R; MSS en H1; OB sin mitigar).

### Sesgo semanal y diario sobre CC-AMD (11 dic 2026) — `python -m fibfvg.amd_sesgo`
- **El sesgo NO dice de antemano qué lado de Asia tomará Londres:** vela semanal 49–53 %, semana vs media de 4 semanas 51–52 %,
  diario 51–53 %, día anterior 50–57 %. Antes de Londres es casi una moneda.
- **Después de Londres, el sesgo sí ayuda** (continuación a favor de W y D): oro +0.29R (t 4.9, 233 ops, mitades +0.35/+0.16),
  Nasdaq +0.27R (t 3.5). En S&P no mejora (+0.15R) y en BTC empeora (+0.08R).
- Sigue por debajo del +0.46R del Bot 24 h por operación.
