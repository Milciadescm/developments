# Cómo probar Prop24 V2 antes de ir en vivo (3 niveles)

| Nivel | Qué es | Cuánto tarda | Qué comprueba |
|---|---|---|---|
| 1. Probador de Estrategias de MT5 | El bot corre sobre la historia real del broker, en tu PC, sin internet después de bajar la historia, sin dinero | Minutos | Que el código funciona: encuentra los mercados, pone órdenes en 0.705, el lotaje da $900 de riesgo, cierra a las 24 h y el viernes 16:00 NY, solo entra de 08:00 a 18:00 NY, una operación a la vez |
| 2. Demo en vivo (forward test) | El bot corre en una cuenta demo con precios en tiempo real | Semanas (pocas señales: ~2.6 al mes) | Que todo funciona en tiempo real: conexión, horarios, deslizamiento |
| 3. GFT en vivo | La cuenta real de fondeo | — | El resultado de verdad |

El nivel 1 es el más útil ahora: en una tarde se ven meses de operaciones.

## Dónde correr el Probador
El probador usa los símbolos del servidor al que está conectado MT5, y el bot descarta los que el broker no deja operar.
- **MetaQuotes-Demo: no sirve** para el V2 (índices y BTC con "Trade: Disabled").
- **Vantage (aunque sea netting) sí sirve**: en el probador no importa netting o hedging, y el V2 con el preset GFT solo tiene una operación a la vez. Símbolos: `BTCUSD,SP500,NAS100`.
- **La cuenta GFT** (cuando tengas el acceso a su MT5) también sirve, y es la mejor prueba: mismos símbolos y especificaciones que en vivo. El probador no toca la cuenta.

## Pasos (Vantage o GFT)
1. Conéctate a la cuenta y revisa que SP500 y NAS100 tengan precio en Market Watch.
2. Copia `FibFVG_Prop24_V2.mq5` a `MQL5\Experts` (File → Open Data Folder) y los `.set` a `MQL5\Presets`; compila con F7 (0 errores).
3. Abre el probador: **View → Strategy Tester** (o Ctrl+R).
4. Pestaña **Settings**:
   - Expert: `FibFVG_Prop24_V2`
   - Symbol: `SP500` (Vantage) o el S&P de GFT · Timeframe: **H1**
   - Date: **Custom period**, desde **2025-01-01** hasta hoy
   - Modelling: **1 minute OHLC** (rápido y suficiente)
   - Deposit: **100000 USD** · Leverage: **1:100**
   - Marca **Visual mode** si quieres ver las operaciones en el gráfico
5. Pestaña **Inputs** → clic derecho → **Load** → `Probador_Vantage_GFT.set` (o `GFT_100K_V2_Estandar.set` / `GFT_100K_V2_Conservador.set` en GFT). Deja `TesterServerNYplus7 = true`.
6. **Start**. La primera vez baja la historia (necesita internet unos minutos).
7. Al terminar, mira las pestañas **Backtest** (resultado, caída máxima), **Graph** y **Journal**. Manda capturas de las tres.

## Qué debe salir
- El Journal debe empezar con `START ... symbols=BTCUSD SP500 NAS100 ... version=2`.
- Operaciones solo con entrada entre 08:00 y 18:00 hora de Nueva York, cierre en 24 h o el viernes 16:00 NY.
- Riesgo por operación ~$900 (0.9 %); nunca dos operaciones abiertas a la vez.
- El resultado no será idéntico al backtest en Python (datos y spreads del broker distintos), pero debe parecerse:
  2025-01 a 2026-11 ≈ +0.4R por operación, unas 2-3 operaciones al mes.
