//+------------------------------------------------------------------+
//| CC_Limites.mq5 — script: límites de volumen del broker            |
//| Cueto & Co., 16 dic 2026. Solo lee datos; no opera.               |
//| Arrastrarlo a cualquier gráfico; el resultado sale en la pestaña  |
//| Experts y en una ventana.                                         |
//+------------------------------------------------------------------+
#property script_show_inputs
#property version "1.00"
input string Simbolos = "USTEC,US500,XAUUSD,XAGUSD,BTCUSD";

void OnStart()
{
   string s[]; int n = StringSplit(Simbolos, ',', s);
   string txt = "Símbolo | contrato | $ por punto x lote | lote mín | paso | lote MÁX por orden | límite total (0 = sin límite)\n";
   for(int i = 0; i < n; i++)
   {
      string x = s[i]; StringTrimLeft(x); StringTrimRight(x);
      if(!SymbolSelect(x, true)) { txt += x + ": no existe en este broker\n"; continue; }
      double cs = SymbolInfoDouble(x, SYMBOL_TRADE_CONTRACT_SIZE);
      double tv = SymbolInfoDouble(x, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(x, SYMBOL_TRADE_TICK_SIZE);
      double pv = ts > 0 ? tv / ts : 0;
      txt += StringFormat("%s | %.2f | %.4f | %.2f | %.2f | %.2f | %.2f\n", x, cs, pv,
                          SymbolInfoDouble(x, SYMBOL_VOLUME_MIN), SymbolInfoDouble(x, SYMBOL_VOLUME_STEP),
                          SymbolInfoDouble(x, SYMBOL_VOLUME_MAX), SymbolInfoDouble(x, SYMBOL_VOLUME_LIMIT));
   }
   Print(txt);
   MessageBox(txt, "CC_Limites — límites de volumen", MB_OK);
}
