# Zona de 4 horas (OB / CISD) + CISD en M15 + objetivo en la liquidez, 28 dic 2026

Origen: gráfico de oro H1 enviado por el usuario. Reglas en `zona4h_m15.py`; versión de día y semana en `zona_dia_semana_h1.py`.
Resultado: rechazada, ningún bot cambia. Oro, US500, BTC y plata no pasan. Nasdaq M15 2022-2026: +23 pips, t 1.2 (sin las 3 mejores, +1).
Con zona de 4 horas y confirmación en H1 (no hay M15 antes de 2022), Nasdaq 2016-ago 2022: -16 pips (`nasdaq_2016_2022.py`).
Filtro "oro solo a favor del sentido de 4 horas": mejora 2022-2026 y empeora 2020-ago 2022 en las operaciones de MT5 (`oro_mt5_2020.py`).
