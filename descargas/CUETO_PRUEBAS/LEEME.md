# CUETO_PRUEBAS (paquete 5, 27 dic 2026): USTEC, US500 y plata para confirmar en MT5

Solo Probador y demo. **Borra antes la carpeta `MQL5/Experts/CuetoCo`.**

1. Extrae todo el zip y cierra MT5.
2. Doble clic en `PROBAR.bat`: compila y prueba los cuatro con $100,000.
3. Manda una captura de la ventana final (`RESUMEN`, `DETALLE` y `VEREDICTO`).

Lo que debería salir (hipotético, 2022.11.01 - 2026.12.04, $100,000, 1:100):

| Bot | Gráfico | Operaciones | Ganadoras | Riesgo por operación | Saldo final | Peor caída | Pips al año (1R = 100) |
|---|---|---|---|---|---|---|---|
| `CC_USTEC` | USTEC M15 | 454 | 46 % | 1.5 % | $293,843 | 18.6 % | 1,850 |
| `CC_US500` | US500 M15 | 457 | 42 % | 1 % | $196,859 | 12.5 % | 1,730 |
| `CC_PLATA` | XAGUSD H1 | 53 | 47 % | 0.5 % por capa, hasta 3 | $115,741 | 6.1 % | 743 |
| `GFT_USTEC` | USTEC M15 | 380 | 40 % | 0.25 % | $117,549 | 3.8 % | |

Es congruente si las operaciones salen a menos del 10 % de la tabla y el saldo final se parece; los precios y el spread del broker cambian algo.

- A mano: `1 minute OHLC`, 1:100, Parámetros -> botón derecho -> Valores por defecto. En el Diario debe poner `paquete 5`.
- `CC_US500` lee la señal en el Nasdaq (USTEC): ese mercado debe existir en tu MT5. La primera prueba tarda más porque baja sus datos.
- `CC_US500` y `CC_USTEC` ganan y pierden casi los mismos días (correlación 0.90): juntos suman riesgo.
- `CC_PLATA` lee también el oro (XAUUSD). Con menos de unos $75,000 se salta entradas por el lote mínimo.
- Hace falta una cuenta hedging (la normal de IC Markets).
