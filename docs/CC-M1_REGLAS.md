# CC-M1 — Reglas de las operaciones manuales (swing)

Aprobadas el 9 de diciembre de 2026, después de la revisión del SWING #1 de oro (stop 3815 tocado dentro del rango).

## En orden, para cada operación

1. **Marcar el rango de acumulación** en 4 horas: HH (máximo), LL (mínimo) y el equilibrio (50 %).
2. **Ubicar la liquidez:** encima del HH están los stops de los vendedores (liquidez compradora); debajo del LL, los de los compradores (liquidez vendedora).
3. **Esperar la entrada.** No se vende en medio del rango: se espera a que el precio suba a buscar la liquidez de arriba,
   lo más cerca posible de la resistencia mayor (para compras, al revés: barrido de la liquidez de abajo, cerca del soporte mayor).
   - En días de **FOMC** (14:00 NY) y otras noticias fuertes, el barrido suele venir con la noticia: se espera a que pase la mecha
     y no se entra antes de la decisión.
4. **Stop siempre fuera del rango:** por encima del HH en ventas (por debajo del LL en compras) + spread + colchón. Nunca dentro del rango.
5. **Agregar solo en la zona caro (premium) del rango** en ventas, o en la zona barata (discount) en compras, con el mismo stop para todas las posiciones.
6. **Riesgo total:** antes de agregar se suma el riesgo de todas las posiciones; nunca pasa del límite de la cuenta.
7. **Registrar en pips** stop, objetivo y resultado (`fibfvg/pips.py`) y anotar la operación en el Diario y en el Registro.

## Ejemplo: SWING #1 de oro (6–9 dic 2026)

| Nivel | Precio |
|---|---|
| HH (liquidez compradora) | 3,823.34 |
| Equilibrio | ~3,784 |
| LL (aprox.) | ~3,745 |
| Stop usado (error: dentro del rango) | 3,815 |
| Stop según la regla | ~3,826 |
