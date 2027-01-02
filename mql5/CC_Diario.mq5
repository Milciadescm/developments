//+------------------------------------------------------------------+
//|  CC_Diario.mq5 v1.31 (27 dic 2026) - Cueto & Co.                  |
//|  Solo compras, una posicion, velas diarias CERRADAS del broker.   |
//|  RetrocesoRSI=true  (USTEC, US500): cierre sobre la media de 200  |
//|     dias y RSI(2) < RSIMax -> compra; sale cuando el cierre pasa  |
//|     la media de 5 dias; stop = StopATR x ATR(20).                 |
//|  RetrocesoRSI=false (plata): cierre sobre el alto de los ultimos  |
//|     RoturaDias, con FiltroSimbolo sobre su media de 200 dias ->   |
//|     compra; sale con cierre bajo el bajo de SalidaDias.           |
//|  v1.20: filtro IBS (cierre en la parte baja del dia), salida sobre |
//|     el alto de ayer y stop que sube cada dia (TrailATR).          |
//|  v1.30: capas (MaxCapas): otra unidad con cada senal nueva si el   |
//|     cierre avanzo PasoATR desde la anterior; cada una con su stop.|
//|  Decide una vez al dia, desde HoraServidor. Mantiene varios dias: |
//|  es para la cuenta REAL, no para GFT (24 h). fibfvg/diario.py     |
//+------------------------------------------------------------------+
#property copyright "Cueto & Co."
#property version   "1.31"
#property strict
#include <Trade/Trade.mqh>
CTrade trade;

input bool   RetrocesoRSI  = true;      // true = retroceso RSI(2); false = rotura
input double RSIMax        = 15;        // RSI(2) por debajo de esto
input double IBSMax        = 1.0;       // retroceso: (cierre - bajo) / (alto - bajo) del dia por debajo de esto (1 = sin filtro)
input bool   SalidaAltoAyer = false;    // retroceso: true = sale con cierre sobre el alto de ayer; false = sobre la media de 5
input int    RoturaDias    = 55;        // rotura: dias del alto
input int    SalidaDias    = 20;        // rotura: dias del bajo de salida (0 = solo stop)
input double StopATR       = 3.0;       // stop en ATR diarios de 20
input double TrailATR      = 0;         // stop que sube: mayor cierre desde la entrada menos esto x ATR(20) (0 = fijo)
input int    MaxCapas      = 1;         // posiciones abiertas a la vez (cuenta hedging si es mas de 1)
input double PasoATR       = 0.5;       // avance minimo del cierre, en ATR, para otra capa
input double RiskPct       = 3.0;       // % del saldo por operacion (por capa)
input string FiltroSimbolo = "";        // rotura: mercado que debe estar sobre su media de 200 ("" = el mismo)
input int    HoraServidor  = 2;         // decide desde esta hora del servidor (evita el spread de medianoche)
input double SpreadMaxATR  = 0.05;      // no entra con un spread mayor que esta parte del ATR
input long   Magic         = 7714800;

#define VELAS 320
datetime hecho = 0;                     // vela diaria ya decidida

double MoneyPerPrice(string s)            // $ por 1.0 de precio y lote; manda el mayor de los dos calculos (nunca un lote de mas)
{
   double tv = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_VALUE_LOSS), ts = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_SIZE);
   if(tv <= 0) tv = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_VALUE);
   double a = ts > 0 ? tv / ts : 0, px = SymbolInfoDouble(s, SYMBOL_ASK), b = 0;
   if(px > 0 && OrderCalcProfit(ORDER_TYPE_BUY, s, 1.0, px, px * 0.99, b)) b = MathAbs(b) / (px * 0.01); else b = 0;
   return MathMax(a, b);
}
double LotsFor(string s, double riskMoney, double dist)
{
   double mpp = MoneyPerPrice(s), step = SymbolInfoDouble(s, SYMBOL_VOLUME_STEP), vmin = SymbolInfoDouble(s, SYMBOL_VOLUME_MIN), vmax = SymbolInfoDouble(s, SYMBOL_VOLUME_MAX);
   if(mpp <= 0 || dist <= 0 || step <= 0 || riskMoney <= 0) return 0;
   double lots = MathFloor(riskMoney / (dist * mpp) / step) * step;
   if(lots < vmin) return 0;
   return NormalizeDouble(MathMin(lots, vmax), 2);
}
double Media(MqlRates &r[], int n, int k)   // media de los ultimos k cierres
{
   double s = 0;
   for(int i = n - k; i < n; i++) s += r[i].close;
   return s / k;
}
double ATR20(MqlRates &r[], int n)          // suavizado de Wilder
{
   double a = r[0].high - r[0].low;
   for(int i = 1; i < n; i++)
   {
      double tr = MathMax(r[i].high - r[i].low, MathMax(MathAbs(r[i].high - r[i - 1].close), MathAbs(r[i].low - r[i - 1].close)));
      a += (tr - a) / 20.0;
   }
   return a;
}
double RSI2(MqlRates &r[], int n)
{
   double u = 0, v = 0;
   for(int i = 1; i < n; i++)
   {
      double d = r[i].close - r[i - 1].close;
      u += ((d > 0 ? d : 0) - u) / 2.0;
      v += ((d < 0 ? -d : 0) - v) / 2.0;
   }
   return v <= 0 ? 100.0 : 100.0 - 100.0 / (1.0 + u / v);
}
// r = velas diarias cerradas, de la mas vieja (0) a la ultima cerrada (n-1); g = las del filtro
bool Entrada(MqlRates &r[], int n, MqlRates &g[], int ng)
{
   double c = r[n - 1].close;
   if(RetrocesoRSI)
   {
      double al = r[n - 1].high - r[n - 1].low;
      return c > Media(r, n, 200) && RSI2(r, n) < RSIMax && (IBSMax >= 1.0 || (al > 0 && (c - r[n - 1].low) / al < IBSMax));
   }
   double hh = 0;
   for(int i = n - 1 - RoturaDias; i < n - 1; i++) hh = MathMax(hh, r[i].high);
   return c > hh && g[ng - 1].close > Media(g, ng, 200);
}
bool Salida(MqlRates &r[], int n)
{
   double c = r[n - 1].close;
   if(RetrocesoRSI) return SalidaAltoAyer ? c > r[n - 2].high : c > Media(r, n, 5);
   if(SalidaDias <= 0) return false;
   double ll = DBL_MAX;
   for(int i = n - 1 - SalidaDias; i < n - 1; i++) ll = MathMin(ll, r[i].low);
   return c < ll;
}

int cEval = 0, cSenal = 0, cLote = 0, cMargen = 0, cVelas = 0, cSpread = 0, cRech = 0, cPausa = 0; string ultRech = "", ultLote = "";   // por que no opera
string Motivo()
{
   string t = "decisiones " + IntegerToString(cEval) + "; senales " + IntegerToString(cSenal) + "; saltadas por lote minimo " + IntegerToString(cLote) + ", por margen " + IntegerToString(cMargen)
            + ", por spread " + IntegerToString(cSpread) + ", por festivo o limite " + IntegerToString(cPausa) + "; sin velas suficientes " + IntegerToString(cVelas) + "; ordenes rechazadas " + IntegerToString(cRech);
   if(ultLote != "") t += "; LOTE: " + ultLote;
   if(ultRech != "") t += "; RECHAZO: " + ultRech;
   return t;
}
string DatosLote(double dist)
{
   return "minimo " + DoubleToString(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), 2) + " lotes x stop " + DoubleToString(dist, 1) + " x $" + DoubleToString(MoneyPerPrice(_Symbol), 2) + " = $"
        + DoubleToString(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN) * dist * MoneyPerPrice(_Symbol), 2) + "; permitido $" + DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE) * RiskPct / 100.0, 2);
}
void Decidir()
{
   datetime hoy = iTime(_Symbol, PERIOD_D1, 0);
   if(hoy == 0 || hoy == hecho) return;
   datetime ahora = TimeCurrent();
   if(ahora < hoy + HoraServidor * 3600) return;
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_D1, 1, VELAS, r);
   if(n < 210) { static datetime av = 0; if(av != hoy) { av = hoy; cVelas++; if(cVelas % 50 == 1) Print("Faltan velas diarias: ", n, " de 210"); } return; }
   int capas = 0; datetime ultAb = 0; bool falta = false; double at = ATR20(r, n);
   for(int k = PositionsTotal() - 1; k >= 0; k--)
   {
      ulong pos = PositionGetTicket(k);
      if(!PositionSelectByTicket(pos) || PositionGetString(POSITION_SYMBOL) != _Symbol || PositionGetInteger(POSITION_MAGIC) != Magic) continue;
      datetime ab = (datetime)PositionGetInteger(POSITION_TIME);
      if(ab > ultAb) ultAb = ab;
      if(ab >= hoy) { capas++; continue; }
      if(Salida(r, n)) { if(trade.PositionClose(pos)) Print("CIERRE por regla en ", _Symbol); else falta = true; continue; }
      if(TrailATR > 0)
      {
         double mejor = PositionGetDouble(POSITION_PRICE_OPEN), sl0 = PositionGetDouble(POSITION_SL);
         for(int i = n - 1; i >= 0 && r[i].time + 86400 > ab; i--) mejor = MathMax(mejor, r[i].close);
         double nsl = NormalizeDouble(mejor - TrailATR * at, _Digits), b0 = SymbolInfoDouble(_Symbol, SYMBOL_BID);
         if(nsl > sl0 && nsl >= b0) { if(trade.PositionClose(pos)) Print("CIERRE: por debajo del stop nuevo"); else falta = true; continue; }
         if(nsl > sl0 && !trade.PositionModify(pos, nsl, 0)) falta = true;
      }
      capas++;
   }
   if(falta) return;                           // mercado cerrado o fallo: reintenta en el proximo minuto
   if(ultAb >= hoy || capas >= MaxCapas || (Salida(r, n) && ultAb > 0)) { hecho = hoy; return; }
   if(capas > 0)
   {
      int i = n - 1; while(i > 0 && r[i].time + 86400 > ultAb) i--;                                   // cierre de la senal anterior
      if(r[n - 1].close < r[i].close + PasoATR * at) { hecho = hoy; return; }
   }
   MqlRates g[]; ArraySetAsSeries(g, false);
   int ng = 0;
   if(!RetrocesoRSI)
   {
      string f = FiltroSimbolo == "" ? _Symbol : FiltroSimbolo;
      if(FiltroSimbolo != "" && StringLen(_Symbol) > 6) f = FiltroSimbolo + StringSubstr(_Symbol, 6);   // mismo sufijo del broker
      SymbolSelect(f, true);
      ng = CopyRates(f, PERIOD_D1, 1, VELAS, g);
      if(ng < 210) { static datetime av2 = 0; if(av2 != hoy) { av2 = hoy; Print("Faltan velas diarias de ", f, ": ", ng); } return; }
   }
   static datetime dia = 0; bool nuevo = dia != hoy; dia = hoy;
   if(nuevo) cEval++;
   if(!Entrada(r, n, g, ng)) { hecho = hoy; return; }
   if(nuevo) cSenal++;
   double a = ATR20(r, n), ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask <= 0 || bid <= 0 || ask - bid > SpreadMaxATR * a) { if(nuevo) cSpread++; return; }             // spread alto: espera
   double sl = NormalizeDouble(ask - StopATR * a, _Digits);
   double lots = LotsFor(_Symbol, AccountInfoDouble(ACCOUNT_BALANCE) * RiskPct / 100.0, ask - sl);
   if(lots <= 0) { hecho = hoy; cLote++; ultLote = DatosLote(ask - sl); if(cLote <= 5) Print("SALTADA: el lote minimo arriesga mas de ", RiskPct, " %: ", ultLote); return; }
   double mg = 0;
   if(OrderCalcMargin(ORDER_TYPE_BUY, _Symbol, lots, ask, mg) && mg > AccountInfoDouble(ACCOUNT_MARGIN_FREE) * 0.9) { hecho = hoy; cMargen++; Print("SALTADA: falta margen"); return; }
   if(trade.Buy(lots, _Symbol, 0, sl, 0, "CC_Diario")) { hecho = hoy; Print("COMPRA ", lots, " lotes en ", _Symbol, " a ", ask, ", stop ", sl); }
   else { cRech++; ultRech = trade.ResultRetcodeDescription(); if(cRech <= 5) Print("ORDEN RECHAZADA: ", ultRech); }
}
//=============================================================== panel: solo informa, no decide nada
string CabezaPanel(string nombre, string riesgo)
{
   string p = "";
   if(TerminalInfoInteger(TERMINAL_CONNECTED) == 0) p = "SIN CONEXION con el broker";
   else if(TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) == 0) p = "NO PUEDE OPERAR: enciende Algo Trading";
   else if(MQLInfoInteger(MQL_TRADE_ALLOWED) == 0) p = "NO PUEDE OPERAR: marca Allow Algo Trading en las propiedades del bot (F7)";
   else if(AccountInfoInteger(ACCOUNT_TRADE_ALLOWED) == 0 || AccountInfoInteger(ACCOUNT_TRADE_EXPERT) == 0) p = "NO PUEDE OPERAR: la cuenta no permite bots";
   else p = "ACTIVO";
   return nombre + "  |  " + _Symbol + "  |  " + p + "\nRiesgo: " + riesgo + "\nLote minimo " + DoubleToString(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), 2) + ", paso " + DoubleToString(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), 2)
        + "; 1 lote = $" + DoubleToString(MoneyPerPrice(_Symbol), 2) + " por punto de precio\n";
}
void Panel()
{
   string t = CabezaPanel("DIARIO", DoubleToString(RiskPct, 2) + " % por capa, hasta " + IntegerToString(MaxCapas));
   datetime hoy = iTime(_Symbol, PERIOD_D1, 0);
   int velas = Bars(_Symbol, PERIOD_D1), capas = 0;
   for(int k = PositionsTotal() - 1; k >= 0; k--)
   {
      ulong pos = PositionGetTicket(k);
      if(PositionSelectByTicket(pos) && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == Magic) capas++;
   }
   t += "Hora del servidor " + TimeToString(TimeCurrent(), TIME_DATE | TIME_MINUTES) + "; velas diarias " + IntegerToString(velas) + (velas < 211 ? " (FALTAN: hacen falta 211)" : " (bien)") + "\n";
   t += "Posiciones abiertas: " + IntegerToString(capas) + " de " + IntegerToString(MaxCapas) + "\n";
   t += "Decision de hoy: " + (hoy > 0 && hecho == hoy ? "tomada; vuelve a revisar manana" : "pendiente (una vez al dia, desde las " + IntegerToString(HoraServidor) + ":00 del servidor)") + "\n";
   t += "Desde que se cargo: " + Motivo();
   Comment(t);
}
void OnTimer() { Panel(); }
void OnDeinit(const int r) { EventKillTimer(); Comment(""); }
int OnInit()
{
   trade.SetExpertMagicNumber(Magic);
   trade.SetTypeFillingBySymbol(_Symbol);
   trade.SetDeviationInPoints(100);
   if(MaxCapas > 1 && AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING) { Print("CUETO - ERROR: hace falta una cuenta hedging (cobertura)."); return INIT_FAILED; }
   if(FiltroSimbolo != "") SymbolSelect(FiltroSimbolo + (StringLen(_Symbol) > 6 ? StringSubstr(_Symbol, 6) : ""), true);
   if(!MQLInfoInteger(MQL_TESTER)) { EventSetTimer(5); Panel(); }
   return INIT_SUCCEEDED;
}
void OnTick()
{
   static datetime ult = 0;
   datetime m = TimeCurrent() / 60;            // como mucho una vez por minuto
   if(m == ult) return;
   ult = m;
   Decidir();
}
