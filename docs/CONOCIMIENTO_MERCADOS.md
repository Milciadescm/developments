# Conocimiento por mercado — base para los bots futuros

Última actualización: 13 dic 2026. Todo es backtest **hipotético** con datos de IC (oro, plata, Nasdaq, S&P desde 2022) y Binance
(BTC, ETH, BNB desde 2024), M15, hora de Nueva York. División en mitades: 19 ago 2025.

Regla de este archivo (pedida el 13 dic 2026): guardar **todo lo que se repite 58 % o más**, pero separado en tres niveles, porque
repetirse mucho no es lo mismo que dar dinero:

| Nivel | Qué significa | Uso en un bot |
|---|---|---|
| **A. Se repite ≥ 58 %** | Pasa seguido, pero puede ser igual de frecuente en un mercado al azar | Solo descripción |
| **B. Supera al azar** | Pasa más que con las mismas velas barajadas o un nivel al azar | Narrativa, objetivos, horarios, filtros |
| **C. Se puede operar** | Pasa los 4 controles (R, mitades, t ≥ 2, caída < 5 %) | Regla del bot |

Hoy el único sistema en nivel C es el **Bot 24 h** (+0.46R por operación, t 2.12). Todo lo de abajo es A o B salvo que se diga.

---

## S&P 500 (US500) — sección pedida para bots futuros

### Familia y tono
- Se mueve con el Nasdaq: correlación diaria **0.95**. Hacen el alto del día en la misma vela de 15 min el 54 % de los días y el
  bajo el 66 %; cuando no, cada uno va primero la mitad de las veces (no hay líder). → Leer S&P y Nasdaq juntos. (B)
- Con oro 0.21, con BTC 0.43: no guiarse por ellos.

### Horario del día (cuartos: 18–00, 00–06, 06–12, 12–18 NY) — `fibfvg/cuartos.py`
- Vuelve al true open (apertura de medianoche) entre 06:00 y 18:00: **77 %** (azar 62 %). (B) — pero ir a buscarlo 1:1 pierde (−0.06R).
- El extremo a favor del día se hace entre 12:00 y 18:00: **70 %** (azar 54 %). (B)
- El extremo a favor casi nunca se hace antes de las 06:00: solo **5 %** (azar 24 %) → el 95 % de las veces el movimiento bueno
  del día todavía no ha empezado a las 06:00. (B)
- El extremo contrario (la "sacudida") se hace entre 06:00 y 12:00: 34 % (azar 15 %). La apertura de NY es la manipulación. (B)
- Toma los dos lados de Asia: 73 % (azar 71 %). (A)
- A las 09:30, si ya tomó un solo lado de Asia: cierra de ese lado **65 %**, toma el otro lado 48 %. (A) — CC-AMD en S&P no da ventaja.

### Semana — `fibfvg/jueves.py`
- Dirección conocida al abrir el día (precio vs true open del martes): el miércoles pasa el extremo de la semana a favor **70 %**,
  el jueves **62 %**, el viernes **60 %**. (A)
- El 70 % del jueves (extremo a favor de la semana cae en jueves) es **a posteriori**: no se puede usar para operar.
- Viernes a favor de la semana con objetivo = extremo de la semana: gana 62–74 % de las veces pero solo +0.06 a +0.11R (t < 1.1).
  Con sesgo W + D: 68 % de aciertos, +0.08R, t 0.89. (A) → acierto alto con poca ganancia: el objetivo está cerca.

### Niveles (PD Arrays) — `fibfvg/pdarrays.py`
- Ningún PD Array reacciona más de ~52 %. Altos de la semana anterior: se rompen **64.5 %** (reacciona 35.5 %). (A/B: imán)
- PDH se rompe 54 %, alto de Londres 55 %, números redondos 54 %.
- Premium/discount (semana o impulso H4): no cambia la reacción.

### Lo que NO funciona en S&P (rechazado)
MSS M15 (ventas −0.12R t −2.4), OB 4h (−0.03 a −0.24R), SMT con Nasdaq (−0.04 a −0.11R; con noticia −0.26 a −0.30R),
segundo -OB tras FOMC (−0.38R), CC-AMD (0.00R), confluencia de 5 señales a las 09:30 (49.6 % de acierto).
Lo único positivo sin llegar a t 2: OB diario con objetivo 5R, +0.26R, t 1.29 (100 operaciones).

---

## Nasdaq (NAS100)
- Igual que el S&P en horario: vuelve al true open **77 %** (azar 61 %); extremo a favor entre 12 y 18 h **65 %** (azar 56 %);
  extremo a favor antes de las 06:00 solo 5 %. (B)
- Toma los dos lados de Asia 71 %. A las 09:30 con un lado tomado: cierra de ese lado 66 %. (A)
- Semana: miércoles pasa el extremo a favor 66 %, jueves 58 %. Operar el jueves pierde (−0.11/−0.12R, t −2.2).
- Alto de la semana anterior se rompe 60 %; bajo 61 %. (A/B)
- 5 de 5 señales a favor a las 09:30: **58.7 %** de acierto en 126 días (mitades 60.5 / 55.0). (A, poca muestra)
- CC-AMD con sesgo W + D: +0.16R, t 1.86 (en observación).

## Oro (XAUUSD) — solo Billetera 2 (dinero real ≥ $5K) y cuentas de fondeo no
- Los altos son imanes: PDH se rompe **60 %**, alto de la semana **62 %**, alto del mes **82 %**, número redondo de $50 **59 %**. (B)
- A las 09:30 con un lado de Asia tomado: no toma el otro **75 %**, cierra de ese lado **74 %**. (A) → CC-AMD continuación +0.08R
  (t 2.02); con sesgo W + D +0.17R, t 2.54 (opcional en demo; falla controles 1 y 4).
- Cuartos del día: el extremo a favor cae en 06–12 el 44 % (azar 22 %); vuelve al true open 67 % (azar 61 %). (B)
- Sacudida (va primero al lado contrario): 87 % = azar 88 %. (A, no sirve)
- MSS verde (compra) M15, 3R: +0.18R, t 2.72, ambas mitades; MSS rojo pierde (−0.20R). Depende de la tendencia alcista. (B)
- FVG alcista H1 comprado en premium de la semana: 53.3 %, 1:2 +0.18R, t 4.84, mitades +0.22/+0.09. (B, depende de tendencia)
- Segundo -OB/+OB tras el FOMC (retest, 2R): +1.06R, t 1.95, 5 de 7. (B, muy pocos casos; regla manual CC-M1)

## Plata (XAGUSD)
- Correlación con oro 0.79. A las 09:30 con un lado de Asia tomado: no toma el otro 75 %, cierra de ese lado 70 %. (A)
- SMT oro/plata pierde (−0.12 a −0.16R, t −3.6).

## BTC y ETH (cripto)
- BTC–ETH 0.82, BTC–BNB 0.73. Sin líder fijo.
- La semana: el extremo contrario cae el lunes **64–66 %** (azar 54 %). (B)
- A las 09:30 con un lado de Asia tomado: no toma el otro **72–75 %**, cierra de ese lado **68–72 %**. (A)
- Regreso al borde de Asia en 3 días: 69–70 %. (A)
- 5 de 5 señales a favor a las 09:30 en BTC: 60.5 % en 86 días (pocos). ETH: por debajo de 50 %.

---

## Acierto de dirección y el "100 %" — `fibfvg/confluencia.py`
Prueba del 13 dic 2026: a las 09:30 NY, 5 señales que el bot conoce (lado de Asia tomado, true open del día, true open de la semana,
sesgo W, sesgo D). Acierto de la dirección 09:30 → 16:00:
| | Oro | Plata | Nasdaq | S&P | BTC | ETH |
|---|---|---|---|---|---|---|
| Mejor señal sola | 54.6 % (Asia) | 51.3 % | 52.9 % (Asia) | 51.9 % (W) | 54.1 % (Asia) | 48.9 % |
| 3 o más a favor, ninguna en contra | 55.4 % | 51.9 % | 54.8 % | 52.4 % | 52.2 % | 44.9 % |
| Las 5 a favor | 55.9 % | 49.2 % | **58.7 %** | 49.6 % | **60.5 %** | 45.8 % |
| Días con las 5 a favor | 13.5 % | 12.1 % | 12.2 % | 11.6 % | 11.6 % | 12.9 % |

**Lección:** juntar señales sube el acierto unos pocos puntos y deja muy pocos días; **no existe el 100 %** (ni el 70 %) en la
dirección del día. Los sistemas que ganan no aciertan más: ganan **más cuando aciertan que lo que pierden cuando fallan**
(Bot 24 h +0.46R por operación). El camino para "acercarnos" es:
1. operar solo donde la ventaja medida existe (nivel C), 2. objetivo en la liquidez (imanes: PDH/PWH/Asia), 3. stop donde la idea se
invalida, 4. horario (en índices el movimiento bueno empieza después de las 06:00 y termina en la tarde), 5. no operar lo que da 50 %.

---

## Regreso al punto de origen en la semana — `fibfvg/origen_semanal.py` (13 dic 2026)
**Caso real (oro, de 4 al 10 dic 2026, GC=F menos $23 ≈ spot):** el impulso sale del bajo del viernes 4 dic, 03:00 NY (**3,630.9**,
+OB). La semana nueva abre en 3,797.8 y toma el alto de la semana anterior (3,798.8) el domingo a las 19:30. Hace el alto de la
semana con el FOMC del miércoles 9 (**3,858.2**, 16:00). El jueves 10 cae 1,782 pips, de 3,858 a **3,639.3** (23:00). Queda a
**84 pips del origen** y rebota a 3,740 el viernes.

**Prueba general:** se toman todas las semanas en las que el precio rompe el alto o el bajo de la semana anterior. En la ruptura se
mide una carrera: ¿llega primero al nivel de regreso o sigue la misma distancia a favor de la ruptura? Si el precio fuera al azar,
cada lado ganaría la mitad de las veces.

| Mercado | Regresa a la apertura semanal primero | Sigue primero | Regresa al origen (2 días) primero | Sigue primero | Vender el regreso al origen |
|---|---|---|---|---|---|
| Oro | 33 % | **43 %** | 19.5 % | **28 %** | −0.08R |
| Plata | 33 % | 43 % | 23 % | 24 % | −0.08R |
| Nasdaq | 35 % | 44 % | 24 % | 21 % | −0.01R |
| S&P | 37 % | 45 % | **25 %** | 20 % | −0.02R |
| BTC | 35 % | 42 % | 21 % | 24 % | +0.01R |
| ETH | 37 % | 36 % | 20 % | 28 % | −0.05R |

Columnas: la ruptura llega primero a la apertura semanal o sigue la misma distancia; la ruptura llega primero al origen o sigue la
misma distancia; venta en la ruptura con objetivo el origen, hasta el viernes.

**Lección:** el regreso al origen dentro de la misma semana pasa solo 20–25 % de las veces. En oro y plata la ruptura sigue más de
lo que regresa: vender el regreso a la apertura semanal pierde −0.14R (oro, t −2.2) y −0.20R (plata, t −2.9). Esta semana fue el caso
que sí regresó, y aun así no tocó el origen. Nivel A: es descripción, no regla. Se confirma la lección de siempre: los niveles son
imanes y la ruptura tiende a seguir.

---

## Framework "draw on liquidity + PD arrays H4" con confirmación M15 — `fibfvg/framework.py` (13 dic 2026)
Se detectan cinco estructuras en H4, implementación propia: external high/low (BSL/SSL), rejection block, order block, breaker y FVG.
Cada una se clasifica en premium o discount según el equilibrio de la semana anterior. Se mide qué pasa en el primer toque y se
compara contra niveles al azar.

| Mercado | Toques | Reacciona 100 pips o 0.25 ATR antes de ir en contra | Control al azar | Con MSS M15 (2R) |
|---|---|---|---|---|
| Oro | 3,438 | 49.2 % | 51.0 % | −0.05R (en su zona −0.18R, t −2.1) |
| Plata | 3,529 | 52.5 % | 51.8 % | −0.29R (t −4.6) |
| Nasdaq | 3,601 | 50.5 % | 51.0 % | 0.00R |
| S&P | 3,591 | 51.1 % | 51.7 % | 0.00R |
| BTC | 3,564 | 49.2 % | 50.1 % | +0.04R |

- Poner cada array en su zona (bajista en premium, alcista en discount) no mejora nada.
- Única candidata: **BTC, barrido de un external high H4 en premium + MSS M15 bajista**. Dio 52 operaciones, +0.39R, t 2.48,
  mitades +0.38/+0.41; su control da −0.04R. No pasa el control 1 (+0.39R < +0.46R). Queda en observación.
- Lunes-martes en arrays de premium = semana bajista: **al revés en oro e índices**. Después de esos lunes-martes:
  - el oro hace un nuevo alto de miércoles a viernes 72 % de las veces y un nuevo bajo solo 38 %;
  - el S&P hace un nuevo alto 78 % de las veces y cierra abajo 41 % (base 43 %);
  - en BTC sí: 63 % bajista (base 55 %, 49 semanas).
  Tocar premium el lunes-martes anuncia continuación, no giro.

**Entrenamiento visual, oro, semana del 7 al 11 dic** (GC=F − $23):
- Mar 09:30: barrido del alto de la semana anterior, 3,797.9 → bajó 100 pips ✔.
- Mar 20:00: barrido del bajo del lunes, 3,748.6, en Asia → subió ✔.
- Mié 10:00, alto de 3,803.3 → siguió subiendo ✗.
- Mié 14:00, FOMC, bajo de 3,737.5 → MSS M15 fallido ✗.
- Mié 15:30, alto de 3,824.8 → bajó 100 pips ✔ (luego hizo el alto de 3,858.2).
- Mié 20:00, +OB de 3,775–3,795 → subió ✔.
- Jue 12:15, bajo de 3,717 → subió 100 pips ✔ y después colapsó.
- Vie 02:00–03:30, tres -FVG → los tres fallaron ✗.
- El bajo final, **3,639.3**, cayó dentro del **+RB del 4 dic (3,630.9–3,645.9)**, el punto de origen, y rebotó 1,008 pips.

Resultado: 6 de 10, igual que una moneda. El ojo ve el caso bonito; la estadística pone las dos caras.

---

## Ida y vuelta: comprar el OB de origen, cerrar en la liquidez y vender de regreso — `fibfvg/vuelta.py` (13 dic 2026)
Reglas en tiempo real:
- **Pierna 1 (compra):** primer regreso a un +OB, +RB o +FVG H4 en discount.
  - Entrada en el borde alto de la zona; stop bajo la zona − 0.1 ATR.
  - Objetivo: el alto de las últimas 20 velas H4. Se exige al menos 1.5R.
- **Pierna 2 (venta, al cerrar la compra en su objetivo):** objetivo de regreso a la entrada de la compra (el origen).
  - Variante A: stop + 0.5 ATR.
  - Variante B: espera un MSS M15.

| Mercado | Pierna 1 compra | Llega al objetivo | Pierna 2A venta | Las 2 ganan |
|---|---|---|---|---|
| **Oro** | **+0.20R, t 1.45, mitades +0.21/+0.19** (342 ops, stop 94 pips, objetivo 412 pips) | 20 % | **−0.47R, t −3.5** | 3.8 % |
| Plata | −0.18R | 19 % | −0.27R | 6.4 % |
| Nasdaq | +0.14R, t 0.9 (2.ª mitad −0.10) | 19 % | −0.30R | 4.9 % |
| S&P | −0.01R | 18 % | −0.11R | 6.5 % |
| BTC | 0.00R | 22 % | −0.12R | 7.1 % |

**Lección:** la compra en el origen hacia la liquidez de arriba es la mejor candidata nueva en oro. Le falta t ≥ 2 y queda en
observación. La venta al llegar a la liquidez pierde en todos los mercados porque, al tomar la liquidez, el precio sigue. La
semana del 4 al 11 dic fue la excepción.

El bot tampoco podía comprar en 3,630.9: el +RB/+OB del 4 dic solo existe después de que el precio se va (confirmación a las
14:00). Su primer regreso fue el 11 dic (3,639.3), día 7, fuera de la ventana de 5 días.

---

## Balance de estrategias — `fibfvg/balance.py` (13 dic 2026)
Periodo común: jul 2024 – dic 2026. Riesgo por estrategia en pasos gruesos. Se exigen las dos mitades positivas y los límites de
caída (histórica y Monte Carlo 95 %).

**Prop (GFT $100K, operaciones de menos de 24 h):**

| Mezcla | Al año | Peor caída | MC 95 % | Peor día | Operaciones al año | t meses |
|---|---|---|---|---|---|---|
| Actual: Bot 24 h 0.75 % | 10.2 % | 3.3 % | **6.4 %** (pasa la línea de 6 %) | −1.5 % | 29 | 1.77 |
| **Bot 24 h 0.75 % + BSL BTC 0.25 %** | **11.9 %** | 3.3 % | 5.97 % | −1.5 % | 43 | 2.02 |
| Bot 24 h 0.5 % + BSL BTC 0.75 % | 11.6 % | 2.8 % | 5.4 % | −1.5 % | 43 | 2.62 |
| Bot 24 h 0.5 % + BSL BTC 0.5 % | 10.0 % | 2.6 % | 4.6 % | −1.0 % | 43 | 2.42 |

**Real (Billetera 2, >= $5K):**

| Mezcla | Al año | Peor caída | MC 95 % | Operaciones al año | t meses |
|---|---|---|---|---|---|
| Actual: Bot 24 h 0.5 % | 6.8 % | 2.2 % | 4.3 % | 29 | 1.77 |
| Bot 24 h solo 1.25 % (mismo riesgo que la mezcla) | 17.3 % | 5.4 % | 10.5 % | 29 | 1.76 |
| **Bot 24 h 1 % + Bot 24 h oro 0.5 % + plata 1 % + CC-AMD Nasdaq 0.25 % + CC-AMD oro 0.5 % + BSL BTC 1 %** | **28.7 %** | 4.6 % | 9.6 % | 164 | 3.2 |

Origen oro recibe 0 % de riesgo: en el periodo común da +0.21R, pero con t 1.0 (mucha variación).

**Lección:** con el mismo riesgo, combinar estrategias que operan en momentos distintos casi duplica la ganancia anual (17 % → 29 %)
y sube el t de los meses de 1.8 a 3.2. Los riesgos se escogieron con los mismos datos, así que primero hay que confirmarlo en la demo.
