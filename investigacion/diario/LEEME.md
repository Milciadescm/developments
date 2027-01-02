# Estrategias diarias y cartera de un bot por mercado (26 dic 2026). Hipotético.
Scripts de trabajo; las rutas del scratchpad de la sesión están escritas dentro.
- `d1.py`: RSI(2), IBS, roturas y plan de posiciones en USTEC, US500 y plata (Yahoo 2005 + velas de IC).
- `d3.py`: plata con filtro del oro; hora de entrada en USTEC.
- `dia.py`: compila las reglas de `mql5/CC_Diario.mq5` y compara sus entradas con Python (182/182 y 173/173).
- `cartera.py`: cartera real y GFT, y proyección 2027-2031.
- `n1.py`, `n2.py`: estrategias de sesión (rotura de apertura, zona normal) y retrocesos H1/H4 en los cinco mercados; robustez y 2016-2022.
- `sesion_igual.py`: compara `mql5/CC_Sesion.mq5` con Python (382/382 entradas; las 9 de más son medias sesiones, que el EA salta).
- `cartera_datos.py`, `cartera_real.py`, `cartera_gft.py`: carteras finales y proyección (sustituyen a `cartera.py`).
- Versión 4: `mejoras_v4.py`, `mejoras_v4_robustez.py` (búsqueda), `mt5sim.py` (ejecuta el .mq5 completo tick a tick), `ea_contra_prueba_v4.py`,
  `cartera_datos_v4.py`, `cartera_real_v4.py`, `cartera_gft_v4.py`.
- Paquete 5: `busqueda_v5.py`, `busqueda_v5_robustez.py` (su `cruz` cierra antes de tiempo cuando el Nasdaq toca el stop: resultado inflado, no usar),
  `us500_senal_nasdaq.py` (`cruz2`, corregido), `ea_contra_prueba_v5.py`, `cartera_real_v5.py`.
