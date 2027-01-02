# Cueto & Co. / FibFVG Pro — reglas de trabajo

## Idioma
Todo se escribe en **español**: el Documento Maestro, los documentos del repositorio y las respuestas al usuario.
Los nombres de archivos, código, parámetros de los EAs y símbolos del broker se quedan como están.

## Orden cronológico (regla del 9 dic 2026)
Toda proyección, plan o resultado se presenta en orden cronológico: qué pasa primero, qué sale de dónde y a dónde va,
con los saldos de cada paso (cuenta real, cuentas de fondeo, préstamos, efectivo) y la suma total en cada hito.

## Un documento maestro
Todo (pruebas, resultados, planes, cambios del bot, operaciones en vivo, pagos, cuentas, pasos de la empresa) se registra en el
**Cueto & Co. — Documento Maestro**: https://claude.ai/artifact/6ugpp8DiUYF5Np6ESd1KeL
- Agrega cada nuevo elemento como una fila arriba en la tabla de Entradas de la pestaña **Registro (gana el mejor resultado)** (fecha, tipo, qué, resultado, decisión).
- Actualiza las demás pestañas (Estrategia, Pruebas, Planes, Instalación, Empresa, Riesgos) cuando cambie su contenido.
- No crees nuevos artifacts para resultados; los artifacts anteriores y el white paper son solo archivo.

## Gana el mejor resultado
El bot cambia solo si una regla nueva supera a la mejor actual en los cuatro controles:
1. Más R por operación después de spread y swaps.
2. Rentable en ambas mitades de los datos (división 2025-08-19).
3. Estadístico t >= 2.
4. Peor caída en una cuenta de $100K < 5 % (línea de la firma 6 %).
Todo lo que falle se registra como rechazado u opcional y queda fuera del preset por defecto.

## Solo lo aprobado (regla del 26 dic 2026)
Los bots o piezas que pierden o no pasan los controles no se muestran al usuario ni se preparan para descargar, salvo que él
pregunte y lo confirme. Se registran igual en el Documento Maestro. Si una pieza que ya está en uso deja de pasar, se avisa.

## Pips en todo (regla del 9 dic 2026)
Toda prueba, ejemplo y operación se reporta también en pips, por mercado: stop, objetivo y resultado (`fibfvg/pips.py`).
Oro 1 pip = 0.10 ($10 por lote), plata 0.01 ($50 por lote), BTC 1.0 ($1), US500 y NAS100 0.1 ($0.10). Nunca se suman pips de
mercados distintos. Unidad de reporte (regla del 15 dic 2026): 1R = 100 pips en todos los mercados, sin importar el apalancamiento; los resultados se dan en pips y en R de 100 pips (el lote se sigue calculando con el stop real). Lotaje (`fibfvg/lotaje.py`, también en el Diario de la plataforma): lote = riesgo en $ / (stop en pips x valor del pip), redondeado
hacia abajo; si sale menos de 0.01 no se opera. GFT $100K al 0.75 %; Billetera 2 empieza con $500 (ejemplos $1,000 / $1,500 / $2,000) al 0.5 %.

## Dos carteras (decisión del 26 nov 2026)
- **Cueto & Co. Prop**: SIEMPRE Goat Funded Trader (GFT), única firma de fondeo. Cuenta Instant Premium $100K a $760 (precio
  confirmado), pagos cada 14 días (comprobado). Reglas: 6 % trailing, 3 % diario, 1 % flotante, sin VPS/VPN, sin HFT.
- **Cueto & Co. Real – Live funds**: siempre inversión personal. Saldos a comparar: $100, $200, $500 y $1,000 (vs los $760 de GFT).
- Cada resultado se presenta separado para las dos carteras.

## Dos tipos de dinero
- Principio de riesgo (decisión del 16 dic 2026): el riesgo mayor lo lleva la cuenta real; las cuentas de fondeo mantienen
  sus controles (los 4 controles, caída < 5 % en $100K, tope de 1 % abierto) y no suben su riesgo.
- Regla de mercados: un mercado se queda en una billetera solo si es rentable en ambas mitades de los datos.
- Cuentas de fondeo (Billetera 1): ninguna operación más de 24 horas ni durante el fin de semana. Mercados US500 y NAS100 al 0.75 % + FVG a FVG (CC_FVG2FVG) al 0.2 %; sin setup B (4 horas) en NAS100 desde el 16 dic 2026 (Prop24 v2.03, `fibfvg/nas_largo.py`: Nasdaq H1 2017-2026, el B pierde antes de 2022 y quemaba la cuenta en jul 2020; sin él +0.464R, t 4.0, caída 4.0 %); BTC fuera desde el 16 dic 2026
  (2018-2026: -0.16R, pierde en las dos mitades; `fibfvg/completo.py`: sin BTC pasa los 4 controles, con BTC no). Señales: `fibfvg/prop24.py`
  (señales diarias + 4 horas en 0.705, stop en el origen del impulso, cerrado en 24 h): 3 mercados +0.35R, t = 1.8, RR 1.42.
- Calendario (fechas, hitos, puntos de revisión): `fibfvg/calendar3y.py`; prueba del 6 % al mes: `fibfvg/walletbook.py`.
- Dinero real de Cueto & Co. (Billetera 2): se permite mantener posiciones. Solo oro y plata (+2.15R, t 6.4). Plan de posiciones del bot v3, 0.5 % por unidad, salida chandelier
  (+0.71R después de swaps, t = 4.0). Empieza cuando la Billetera 2 >= $100K, la mitad en el bot, stop duro del 10 % (`fibfvg/livefund.py`).
- Cuentas pequeñas (pruebas del 23 nov, `fibfvg/onemarket.py`): por debajo de $5K solo BTC, S&P y Nasdaq; nada de oro ni plata (0.01 lote arriesga demasiado).
- Billeteras (decisión del 14 dic 2026, `fibfvg/ecosistema.py`): sin billetera cripto. Máximo 10 cuentas GFT propias. Los pagos llegan al banco local;
  con menos de 10 cuentas: 50 % compra cuentas, 25 % broker de la cuenta real (Billetera 2), 25 % banco; con 10: 70 % broker, 25 % banco,
  5 % reserva para cuentas quemadas. El broker guarda como máximo la mitad del patrimonio (o $100K); el exceso pasa al banco y no vuelve.
- Ruta de retención de capital (decisión del 14 dic 2026, Escalonado C, `fibfvg/reparto.py`): cada pago de GFT se reparte en
  inversión (cuentas hasta 10, luego broker) / ahorro (banco) / gastos. Hasta tener 10 cuentas (decisión del 15 dic 2026,
  `fibfvg/plan_cuentas.py`): 50 % o más de cada pago compra cuentas ($760; hasta 75 % si alcanza para una más) y el resto va a la
  cuenta real; con 10 cuentas: 60/20/20 hasta $250K de
  patrimonio; 40/30/30 desde $250K; desde $500K además se gasta el 4 % del banco al año. Con 10 cuentas, 5 % de la inversión va a
  la reserva de cuentas quemadas.
- Regla de retiro GFT (decisión del 16 dic 2026, `fibfvg/retiros.py`, modo `colchon1000`): cuando nuestro 80 % de la ganancia
  llega a $3,000 (y pasaron 14 días con 5 días rentables), se retira todo menos $1,000 de nuestro 80 %, que se queda de colchón.
- Reparto de cada pago (decisión del 16 dic 2026): 80 % a la cuenta real (bola de nieve) y 20 % a gastos de vida.
- Fondo de inversión con IA (plan del 16 dic 2026): lanzamiento en 2033 con nuestros resultados verificados (Myfxbook/FX Blue
  desde 2027). Tickets mínimo/máximo se definen después. Antes de recibir dinero de terceros: asesoría legal y licencia del
  regulador que corresponda; los backtests nunca se usan como resultados en el material de venta.
- Bola de nieve (decisión del 15 dic 2026, `fibfvg/bola_nieve.py`; manda sobre el Escalonado C y la regla de billeteras): TODO
  pago de GFT se deposita en la cuenta real (desde el 16 dic 2026: el 80 %; el 20 % es gasto de vida). Hasta 10 cuentas, la cuenta real compra cuentas con el 50-75 % de cada pago.
  Recompra: una cuenta quemada se recompra desde la cuenta real (dejando al menos $2,500); si se queman todas dos veces en
  6 meses, 3 meses sin recomprar. Sigue así hasta que la cuenta real llegue a $500K o gane más de $10K al mes por sí sola;
  entonces se decide la estrategia siguiente (goteo, activos duros, distribuir el bot con nuestros resultados).
- **UN BOT POR MERCADO Y POR CARTERA (decisión del usuario, 26 dic 2026, manda sobre lo anterior)**, paquete `descargas/CUETO_BOTS`:
  - Versión 4 (27 dic 2026). Real: `CC_USTEC` 1.5 % sesión de NY (stop 0.25, t 2.8) + 1.5 % retroceso diario RSI(2)<25 e IBS<0.3 (t 3.9),
    `CC_US500` 2 % (el mismo retroceso, sale sobre el alto de ayer, t 2.7), `CC_ORO` 1 % desde $5K, `CC_BTC` 3 %. 176 operaciones al año.
    Nov 2022 - dic 2026 desde $2,500: $15,940, caída 17.7 % en operaciones cerradas. Oro confirmado en MT5 por el usuario
    2020-2026: 319 operaciones, +0.16R, t 3.4. BTC: una venta a la vez (`investigacion/diario/btc_fiel.py`), +0.30R, t 2.2.
  - GFT: `GFT_USTEC` 0.25 % + `GFT_ORO` 0.35 % + `GFT_BTC` 0.25 %: 147 al año, +0.17R, t 3.7, caída 3.0 %: PASA.
  - Plata: `CC_PLATA` experimental, solo Probador y demo (rotura de 10 días con oro sobre su media de 200, stop que sube 3 ATR):
    2005-2026 +0.54R, t 2.5, pero de 2013 a 2024 queda en cero. No entra en las carteras.
  - Meta del usuario (27 dic 2026): cada bot debe dar al año tantos pips como oro o BTC. Reportar siempre "pips al año" y escribir
    "operaciones al año" completo (nunca "95 al año"). Nov 2022 - dic 2026 (`investigacion/diario/meta_pips_anio.py`): USTEC 1,719; oro 688;
    BTC 496; plata 368 (2013-2024: 0); US500 223. US500 y plata no llegan.
  - Paquete 5 (27 dic 2026, manda sobre la versión 4). Decisión del usuario: la cartera y la proyección van solo con USTEC, oro y BTC
    (`descargas/CUETO_BOTS`). Real desde $2,500, nov 2022 - dic 2026: $13,204, caída 18.6 %, 157 operaciones al año. GFT no cambia.
    US500 y plata siguen en desarrollo en `descargas/CUETO_PRUEBAS` hasta que el usuario los confirme en MT5:
    `CC_US500` con la señal del Nasdaq (`SenalSimbolo`): sesión +0.14R, t 2.2, 1,730 pips al año con el retroceso diario, correlación 0.90 con USTEC,
    con el doble de coste t 1.2; `CC_PLATA` por capas (hasta 3, stop que sube 2.5 ATR): 743 pips al año desde nov 2022, unos 74 al año en 2013-2024;
    entrar al azar con el mismo filtro del oro da casi lo mismo (p 0.30).
  - Paquete 6 (28 dic 2026, a petición del usuario): un solo paquete `descargas/CUETO_BOTS` con `REAL/` (USTEC, US500, oro, BTC, plata) y
    `GFT/` (USTEC, US500, oro, BTC); `CUETO_PRUEBAS` ya no existe. La cartera sigue siendo USTEC, oro y BTC. `GFT_US500` 0.10 % (sesión con la
    señal del Nasdaq): 384 operaciones, caída 1.5 %; sumado a GFT no da más retiros (8 = $20,285 frente a $21,965). GFT de plata: 24 h o menos
    no pasa ninguna versión (`investigacion/diario/gft_us500_plata.py`); no se entrega.
  - Primeros resultados del usuario en MT5 (28 dic 2026, desde 2025): plata 25 operaciones, $117,085, caída 4.5 % (simulador: 24, $114,660); oro
    93 de 96 operaciones iguales. BTC: las gráficas encajan con un lote mínimo de 1.00 en su BTCUSD (no 0.01), por confirmar en
    Especificación (`investigacion/diario/btc_lote_minimo.py`): GFT_BTC 2020-2025 hace 12 operaciones en vez de 74 y CC_BTC con $2,500 no
    abriría ninguna. Si se confirma, hay que rehacer las carteras y la proyección que incluyen BTC.
  - Segunda tanda MT5 del usuario (2025-2026, $100,000): CC_USTEC $136,677, CC_US500 $127,921; 85 de 87 y 89 de 91 días iguales al simulador, pero
    sin ninguna operación del retroceso diario. CAUSA: el MT5 del usuario tiene un mínimo de $10 por punto en USTEC y US500 (y 1 BTC).
  - Tercera tanda (GFT, 28 dic 2026): GFT_ORO $105,090, caída flotante 1.7 %. GFT_USTEC, GFT_US500 y GFT_BTC, 0 operaciones: con ese mínimo el simulador
    también da 0; con mínimo de $1 por punto hacen 170 y 174 y sale el retroceso diario. Falta saber el servidor y la Especificación de sus símbolos,
    sobre todo en la cuenta GFT. Con $2,500 en ese MT5 no se podría operar USTEC, US500 ni BTC. No subir el riesgo para esquivar el mínimo.
  - Riesgo de GFT_ORO (`investigacion/diario/riesgo_oro_gft.py`, 319 operaciones MT5 2020-2026): 0.35 % caída 2.3 %, 5 retiros $11,003; 0.45 % 3.0 %, 6 = $15,088,
    quema estimada a 5 años 2.1 %; 0.60 % 12.8 %. DECISIÓN del usuario (28 dic 2026): probar
    GFT_ORO al 0.60 % aceptando el riesgo, solo o con GFT_USTEC (no con BTC ni US500: tope de 1 % abierto). Se añadió un freno: si la cuenta cae 3 % desde
    su máximo, 0.30 % (`AMDFrenoPct`, `freno_oro_gft_ea.py`): quema a 5 años 2.8 % en vez de 12.1 %, 9 retiros $23,230. Falta su prueba en MT5.
  - Cuenta real de $2,500 (29 dic 2026, `investigacion/diario/cuenta_2500.py`, con lote mínimo real): recomendado `CC_USTEC` + `CC_BTC` juntos, y `CC_ORO`
    desde $5,000. Nov 2022 - dic 2026: $10,113, caída 14.1 %; un año: mediana $3,409, pierde 5 %. Exige mínimo de $0.10 por punto en USTEC y 0.01 BTC. Con los
    mínimos vistos en el MT5 del usuario no se abre casi nada; con $1 por punto en índices, USTEC tampoco (solo US500 y BTC).
  - Penny collector (29 dic 2026, `investigacion/diario/micro`, ticks de Dukascopy 2025-2026, cestas de 5, segundos a 15 minutos): RECHAZADO en oro y BTC.
    Oro (75 días, coste 1.7 pips): 0 de 420 ajustes ganan; estilo captura (objetivo 1.3 pips) acierta 92 % y pierde 0.7 pips por cesta. BTC: la ventaja sin
    coste (t 7.7 en 60 días) no se repite en 14 días nuevos (t 0.4). Cesta de horas en BTC: con spread y swap no pasa. Falta Nasdaq en ticks.
  - Paquete 7 (29 dic 2026): USTEC, US500 y plata muestran panel (ACTIVO o motivo, lote mínimo, última revisión); la lógica no cambia (operaciones idénticas en
    `mt5sim.py`). Demo del usuario: ICMarketsInternational-Demo, hedging, $1,002,680; su CC_ORO mostraba 0.50 % (versión o valores viejos; el correcto es 1 %).
  - Modelo del usuario "venta a la apertura de ayer" (31 dic 2026, `investigacion/diario/apertura_ayer.py`, `apertura_ayer2.py`): barrida de un máximo, venta y
    objetivo en el número redondo junto a la apertura del día. Oro, nov 2022 - dic 2026: 474 variantes de venta, ninguna llega a t 2 (la mejor 1.2): NO PASA como bot.
    Dato útil: tras un día como el 31 dic (cierre a 0.5-0.75 del rango sobre su apertura, 158 días) el nivel se toca al día siguiente el 23 % y en 5 días el 56 %.
  - Seller model del usuario con Killzone (31 dic 2026, `investigacion/diario/killzone_*.py`): NO PASA (era candidato en oro). NYAM (9:30-11:00) supera el máximo de
    8:30-9:30 y falla; venta limitada al 79 % del rebote, stop sobre el máximo de NYAM, objetivo número redondo junto a la apertura de ayer, cierre a las 17:00:
    76 operaciones, +0.42R, t 2.3, ambas mitades; elegido entre más de 600 variantes, comprobado con los datos ya cargados, a petición del usuario:
    en plata pierde (-0.50R, t -2.8); en oro H4 antes de nov 2022 la versión en velas de 4 h da -0.04R (462 operaciones); con 594 variantes, el azar da un
    t así el 65 % de las veces; andando hacia adelante +0.13R, t 0.5. No se programa el bot; se sigue buscando con ejemplos marcados del usuario. El filtro de 4 h no mejora; el Buyer model (espejo) da +0.15R, t 0.7; en US500 y USTEC la venta no pasa.
  - Compra de BTC del usuario (2 ene 2027, `investigacion/diario/btc_compra_mss4h.py`, `btc_fin_de_semana.py`, Binance 1 h 2017-2027): comprar tras un MSS bajista de 4 h con
    FVG bajista encima y menos de 2 semanas: 384 casos, +0.01R, t 0.1 (bajo la media de 200: 221, +0.03R): NO PASA. El fin de semana va contra la semana el 51 % de las veces.
    Escenario 50,301 o 43,000 (`btc_43000_o_50300.py`, 382 casos, 14 días): 45 % y 36 %; su stop en 45,990 salta antes que el objetivo el 76 %.
    Demo del usuario (2 ene 2027): aceptó 0.17 BTC (el mínimo NO es 1 BTC ahí, corrige la sospecha del 28 dic) y su plata es de 1,000 onzas ($10 por pip y lote).
    Bots anteriores al paquete 7 en BTC, oro (0.50 %), plata y USTEC; US500 sin bot. Las posiciones abiertas son manuales.
  - BTC, oro y Nasdaq (2 ene 2027, `investigacion/diario/btc_oro_nasdaq.py`, 2017-2026): correlación diaria BTC-oro 0.13 (2026: 0.35), BTC-Nasdaq 0.30 (2026: 0.50);
    el oro no se adelanta a BTC (1 a 90 días) y BTC barato en onzas no predice subida: NO sirve como filtro. Rango diario 2026: BTC 3.6 %, oro 2.2 %.
  - CRT + turtle soup en H4 (imagen de Telegram del usuario, 2 ene 2027, `investigacion/diario/crt_h4.py`, `crt_h4_azar.py`, 2016-2026): venta en oro 557 operaciones, -0.24R, t -3.6;
    486 variantes en oro, US500, USTEC y BTC, ninguna pasa. Única pista: compra en oro tras barrer un mínimo en la vela de 9:00-13:00 NY, 150 operaciones, +0.34R, t 1.7 (no aprobada).
  - Avisador de retiros `mql5/CC_Retiros.mq5` (28 dic 2026; `AVISO_RETIROS_GFT` y `AVISO_RETIROS_REAL`): no opera, solo avisa. GFT: regla
    `colchon1000`. Real: 30 % de la ganancia nueva de cada mes (propuesta, pendiente de decisión del usuario; hoy manda la bola de nieve).
  - Cuentas GFT (`investigacion/diario/cuentas_por_mercado.py`): mejor el mismo grupo de bots en cada cuenta que un mercado por cuenta (3 cuentas:
    $58,851 retirados frente a $14,807). Correlación diaria: USTEC-US500 0.90; oro y BTC con los demás, cerca de 0.
  - Regla del usuario (27 dic 2026): nunca recomendar que se deje de buscar un bot rentable de plata, US500 o USTEC; se sigue probando.
    Los resultados se siguen contando completos, también cuando un intento falla.
  - Todo bot se ejecuta completo en `investigacion/diario/mt5sim.py` antes de entregarlo y dice por qué no opera (línea DETALLE).
  - Todo bot nuevo se entrega solo si sus señales coinciden una a una con la prueba (`investigacion/diario`).
- **FVG a FVG RECHAZADO (26 dic 2026, manda sobre todo lo que lo mencione aquí)**: `fibfvg/ciclo.py` descartaba las velas que tocan entrada
  y stop a la vez (eran pérdidas). Corregido: US500 -0.12R, USTEC -0.13R, t -1.5; el Probador de MT5 del usuario también pierde.
  Sin él, Prop24 en fondeo da +0.14R, t 0.7, 13 operaciones al año, segunda mitad negativa: **Prop24 no pasa los controles**.
  Quedan anulados los números anteriores que lo incluían (+0.464R del fondeo, +139 %/año, proyecciones 2027-2031 y 2041, reparto a $5M).
  Regla de motor: en toda orden límite, la vela que toca la entrada y el stop cuenta como pérdida.
- Piezas que siguen pasando para la cuenta real (`fibfvg/oro_btc.py`): BSL BTC 4.5 % + AMD oro 0.5 % desde $5K. Nov 2022 - dic 2026
  desde $2,500: $6,714 (+27 %/año), caída 10.6 %; BTC desde 2018: +19 %/año, caída 20.8 %.
- Cuenta real (decisión del 26 dic 2026, `fibfvg/solo_aprobadas.py`): **Ultimate C, solo piezas aprobadas**, SIEMPRE: FVG a FVG 1 %
  en USTEC y US500 (CC_FVG2FVG) + venta BSL BTC 4.5 % (CC_Mezcla 3.15) + AMD oro 0.5 % desde $5K (CC_M1_Asistente 1.23).
  Fuera: Bot 24 h y Origen oro. Freno: tras 2 pérdidas seguidas la mitad; bajo el 80 % del máximo, una quinta parte (en vivo solo
  lo tiene CC_Mezcla). Backtest nov 2022 - dic 2026 desde $2,500: +139 %/año, peor caída 16.8 % (21.5 % sin freno). La versión
  anterior (con Bot 24 h 4 % y Origen 1 %) daba +212 %/año y 20.8 %. Prueba de 1 año en demo antes de usarse en real.
  Paquete único para probar en MT5: `descargas/CUETO_BOTS` (un bot por mercado y cartera, se genera con `mql5/hacer_bots.py`).
  Por encima de unos $5-10M el broker y la liquidez limitan el lote: revisar al llegar.
- Reparto a $5M (cifras con la versión anterior, por recalcular; decisión del 16 dic 2026, `fibfvg/reparto_5m.py`): al llegar la cuenta real a $5M se abren 5 cuentas de $1M
  (repartidas en al menos 2 brokers, para no depender de uno solo y dividir el lote por orden entre 5), cada una con el bot
  Ultimate; a fin de cada mes lo que pase de $1M en cada cuenta va al banco (tope de $1M por cuenta). Backtest con saldos de
  fin de mes: caída total 6.2 % (vs 13.5 % sin tope), unos $644K al mes de ganancia media. Si se quiere menos riesgo:
  3 Ultimate + 2 Prudente con freno (caída 5.0 %, $466K al mes).

## Reglas aprobadas el 9 dic 2026
- Deuda total máxima: 1/3 del patrimonio guardado en el banco (garantía; ese patrimonio nunca se invierte).
- Empresa: se empieza con el modelo A (licencia de software de precio fijo; el cliente conecta su propia cuenta). El reparto de beneficio
  solo después de asesoría legal.
- La cuenta real se verifica con un servicio independiente (Myfxbook o FX Blue) desde el primer día; los backtests se
  presentan siempre como hipotéticos.

Primera cuenta de $100K en vivo: 1 de diciembre de 2026. Todos los números antes de esa fecha son backtests.
