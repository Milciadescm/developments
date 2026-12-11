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
