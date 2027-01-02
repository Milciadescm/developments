//+------------------------------------------------------------------+
//| CC_R1_Escalera.mq5                                               |
//| Cueto & Co. — CC-R1 "Escalera": un solo bot por etapas para la   |
//| Billetera 2 (cuenta real, sin swaps). Aprobado el 9 dic 2026.    |
//|                                                                  |
//| Etapas (un mercado entra cuando 0.01 lote cabe en su parte):     |
//|   1) US500  — TENDENCIA: comprado solo si el último cierre       |
//|               semanal está sobre su media de 10 semanas.         |
//|   2) BTCUSD — MANTENER: siempre comprado.                        |
//|   3) XAUUSD — MANTENER: siempre comprado.                        |
//| Escalera de exposición por saldo y freno por pérdidas seguidas.  |
//| Simulación: fibfvg/fase1.py (run_bot). Solo compras, sin stop    |
//| por posición: la protección es el freno de la cuenta.            |
//| Correr en UN solo gráfico (cualquier símbolo). Requiere que los  |
//| tres símbolos existan en Observación del mercado.                |
//+------------------------------------------------------------------+
#property copyright "Cueto & Co."
#property version   "1.00"
#property description "CC-R1 Escalera: US500 tendencia -> BTC mantener -> oro mantener, con escalera y freno."
#include <Trade/Trade.mqh>

//--- símbolos (cambiar si el bróker usa sufijos, p. ej. US500.cash)
input string InpSymUS   = "US500";      // Etapa 1: US500 (tendencia semanal)
input string InpSymBTC  = "BTCUSD";     // Etapa 2: BTC (mantener)
input string InpSymXAU  = "XAUUSD";     // Etapa 3: oro (mantener)
//--- escalera de exposición (valor de posiciones / saldo)
input double InpLim1    = 1000;         // Saldo límite 1 ($)
input double InpLim2    = 2500;         // Saldo límite 2 ($)
input double InpLim3    = 5000;         // Saldo límite 3 ($)
input double InpX1      = 0.6;          // Exposición con saldo < límite 1
input double InpX2      = 0.8;          // Exposición entre límite 1 y 2
input double InpX3      = 1.0;          // Exposición entre límite 2 y 3
input double InpX4      = 1.2;          // Exposición desde límite 3
//--- freno
input bool   InpUseBrake        = true; // Usar freno
input double InpBrakeDDPct      = 10.0; // Freno: caída desde el máximo (%)
input int    InpBrakeLossMonths = 2;    // Freno: meses seguidos en pérdida
input double InpBrakeFactor     = 0.5;  // Con freno, exposición x este factor
input double InpReleaseGainPct  = 10.0; // Quitar freno: % sobre el punto más bajo
input int    InpReleaseWinMonths= 2;    // Quitar freno: meses seguidos en ganancia
//--- entrada/salida de mercados por lote mínimo
input double InpEnterMaxX = 1.0;        // Entra si lote mínimo <= este múltiplo de su parte
input double InpExitMaxX  = 1.5;        // Sale si lote mínimo > este múltiplo de su parte
input int    InpSMAWeeks  = 10;         // Media de semanas para la tendencia de US500
//--- seguridad
input double InpHardStopPct = 0.0;      // Stop duro de la cuenta desde el máximo (%), 0 = apagado
input long   InpMagic       = 26120901; // Número mágico
input int    InpTimerSec    = 60;       // Revisión cada N segundos

CTrade trade;
string SY[3];
bool   HOLD[3] = {false, true, true};   // US500 = tendencia; BTC y oro = mantener
string PFX;
bool   gPending = true;               // ajuste mensual pendiente (se reintenta si el mercado está cerrado)

//--- estado persistente (variables globales del terminal)
double gPeak, gLow, gMonthStart; int gYM, gBrake, gLossM, gWinM, gHalt; int gAct[3];

double GV(string n, double d) { string k = PFX + n; return GlobalVariableCheck(k) ? GlobalVariableGet(k) : d; }
void   GS(string n, double v) { GlobalVariableSet(PFX + n, v); }

void LoadState(double eq)
{
   gPeak = GV("peak", eq); gLow = GV("low", eq); gMonthStart = GV("mstart", eq);
   gYM = (int)GV("ym", 0); gBrake = (int)GV("brake", 0); gLossM = (int)GV("lossm", 0); gWinM = (int)GV("winm", 0);
   gHalt = (int)GV("halt", 0);
   gAct[0] = 1; gAct[1] = (int)GV("act1", 0); gAct[2] = (int)GV("act2", 0);
}
void SaveState()
{
   GS("peak", gPeak); GS("low", gLow); GS("mstart", gMonthStart); GS("ym", gYM); GS("brake", gBrake);
   GS("lossm", gLossM); GS("winm", gWinM); GS("halt", gHalt); GS("act1", gAct[1]); GS("act2", gAct[2]);
}

int YM(datetime t) { MqlDateTime d; TimeToStruct(t, d); return d.year * 100 + d.mon; }

//--- valor (en moneda de la cuenta) de una posición de 'lots' lotes
double Notional(string s, double lots)
{
   double tv = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_SIZE);
   double px = SymbolInfoDouble(s, SYMBOL_BID);
   if(tv <= 0 || ts <= 0 || px <= 0) return -1;
   return lots * px * tv / ts;
}

double Ladder(double eq)
{
   if(eq < InpLim1) return InpX1;
   if(eq < InpLim2) return InpX2;
   if(eq < InpLim3) return InpX3;
   return InpX4;
}

//--- 1 = tendencia alcista, 0 = no, -1 = sin datos
int TrendUS()
{
   double c[];
   if(CopyClose(SY[0], PERIOD_W1, 1, InpSMAWeeks, c) != InpSMAWeeks) return -1;   // semanas ya cerradas
   double s = 0; for(int i = 0; i < InpSMAWeeks; i++) s += c[i];
   return c[InpSMAWeeks - 1] > s / InpSMAWeeks ? 1 : 0;
}

double CurLots(string s)
{
   double v = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i); if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != s || PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) v += PositionGetDouble(POSITION_VOLUME);
   }
   return v;
}

double NormLots(string s, double v)
{
   double st = SymbolInfoDouble(s, SYMBOL_VOLUME_STEP), mx = SymbolInfoDouble(s, SYMBOL_VOLUME_MAX);
   if(st <= 0) st = 0.01;
   v = MathFloor(v / st + 1e-9) * st;
   return MathMin(v, mx);
}

//--- reduce la posición en 'vol' lotes (cuenta de cobertura o neta)
bool Reduce(string s, double vol)
{
   bool hedging = AccountInfoInteger(ACCOUNT_MARGIN_MODE) == ACCOUNT_MARGIN_MODE_RETAIL_HEDGING;
   if(!hedging) return trade.Sell(vol, s, 0, 0, 0, "CC-R1 reducir");
   double left = vol; bool ok = true;
   for(int i = PositionsTotal() - 1; i >= 0 && left > 1e-9; i--)
   {
      ulong tk = PositionGetTicket(i); if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != s || PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      double pv = PositionGetDouble(POSITION_VOLUME), c = MathMin(pv, left);
      ok = (c >= pv - 1e-9 ? trade.PositionClose(tk) : trade.PositionClosePartial(tk, c)) && ok;
      left -= c;
   }
   return ok;
}

void CloseAll()
{
   for(int j = 0; j < 3; j++) { double c = CurLots(SY[j]); if(c > 0) Reduce(SY[j], c); }
}

int OnInit()
{
   SY[0] = InpSymUS; SY[1] = InpSymBTC; SY[2] = InpSymXAU;
   PFX = "CCR1_" + IntegerToString(InpMagic) + "_";
   for(int j = 0; j < 3; j++)
      if(!SymbolSelect(SY[j], true)) PrintFormat("CC-R1: el símbolo %s no existe en este bróker; revisa el nombre (sufijo).", SY[j]);
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(50);
   LoadState(AccountInfoDouble(ACCOUNT_EQUITY));
   EventSetTimer(InpTimerSec);
   Step(true);
   return INIT_SUCCEEDED;
}

void OnDeinit(const int r) { EventKillTimer(); SaveState(); Comment(""); }
void OnTimer() { Step(false); }
void OnTick()  { }

void Step(bool first)
{
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq <= 0) return;
   if(gHalt) { Comment("CC-R1 Escalera: DETENIDO por stop duro de la cuenta. Borra la variable global ", PFX, "halt para reanudar."); return; }

   bool rebal = first;
   int ym = YM(TimeCurrent());
   //--- cambio de mes: resultado del mes, freno y revisión de mercados
   if(ym != gYM)
   {
      if(gYM != 0)
      {
         double r = eq - gMonthStart;
         if(r < 0) { gLossM++; gWinM = 0; } else if(r > 0) { gWinM++; gLossM = 0; }
         if(InpUseBrake)
         {
            if(!gBrake && gLossM >= InpBrakeLossMonths) { gBrake = 1; gLow = eq; PrintFormat("CC-R1: FRENO por %d meses seguidos en pérdida.", gLossM); }
            else if(gBrake && gWinM >= InpReleaseWinMonths && eq >= gLow * (1 + InpReleaseGainPct / 100.0))
            { gBrake = 0; gPeak = eq; Print("CC-R1: se quita el freno (crecimiento sostenido)."); }
         }
      }
      gYM = ym; gMonthStart = eq; rebal = true;
   }
   gPeak = MathMax(gPeak, eq);
   if(InpUseBrake && !gBrake && eq <= gPeak * (1 - InpBrakeDDPct / 100.0)) { gBrake = 1; gLow = eq; rebal = true; Print("CC-R1: FRENO por caída desde el máximo."); }
   if(gBrake) gLow = MathMin(gLow, eq);
   if(InpHardStopPct > 0 && eq <= gPeak * (1 - InpHardStopPct / 100.0))
   { CloseAll(); gHalt = 1; SaveState(); Print("CC-R1: STOP DURO de la cuenta. Todo cerrado."); return; }

   double x = Ladder(eq) * (gBrake ? InpBrakeFactor : 1.0);
   if(rebal) gPending = true;
   bool done = true;

   //--- qué mercados caben (al inicio y una vez al mes)
   if(rebal)
   {
      int n = 0; for(int j = 0; j < 3; j++) n += gAct[j];
      for(int j = 1; j < 3; j++)
      {
         double mn = Notional(SY[j], SymbolInfoDouble(SY[j], SYMBOL_VOLUME_MIN));
         if(mn <= 0) continue;
         bool prevOn = true; for(int k = 0; k < j; k++) if(!gAct[k]) prevOn = false;
         if(!gAct[j] && prevOn && mn <= InpEnterMaxX * eq * x / (n + 1)) { gAct[j] = 1; n++; PrintFormat("CC-R1: entra %s (saldo %.0f).", SY[j], eq); }
         else if(gAct[j] && mn > InpExitMaxX * eq * x / n) { gAct[j] = 0; n--; PrintFormat("CC-R1: sale %s (saldo %.0f).", SY[j], eq); }
      }
   }
   int n = 0; for(int j = 0; j < 3; j++) n += gAct[j];
   int tr = TrendUS();

   string info = StringFormat("CC-R1 Escalera | saldo %.2f | exposición %.2fx%s | mercados activos %d\n", eq, x, gBrake ? " (FRENO)" : "", n);
   for(int j = 0; j < 3; j++)
   {
      string s = SY[j];
      bool want = gAct[j] && (HOLD[j] || tr == 1);
      if(!HOLD[j] && tr == -1) want = CurLots(s) > 0;               // sin datos semanales: no cambiar
      double tgt = 0;
      if(want)
      {
         double one = Notional(s, 1.0), mnl = SymbolInfoDouble(s, SYMBOL_VOLUME_MIN);
         if(one > 0)
         {
            double raw = eq * x / n / one;
            tgt = NormLots(s, raw);
            if(tgt < mnl) tgt = (raw >= mnl / InpExitMaxX) ? mnl : 0;
         }
      }
      double cur = CurLots(s), st = SymbolInfoDouble(s, SYMBOL_VOLUME_STEP); if(st <= 0) st = 0.01;
      if(tgt <= 0 && cur > 0) Reduce(s, cur);
      else if(tgt > 0 && cur <= 0) trade.Buy(tgt, s, 0, 0, 0, "CC-R1 entrada");
      else if(gPending && MathAbs(tgt - cur) >= st - 1e-9)
      {
         if(tgt > cur) trade.Buy(NormLots(s, tgt - cur), s, 0, 0, 0, "CC-R1 ajuste");
         else Reduce(s, NormLots(s, cur - tgt));
      }
      if(MathAbs(tgt - CurLots(s)) >= st - 1e-9) done = false;
      info += StringFormat("%s %s: %s | objetivo %.2f lotes | actual %.2f\n", s, HOLD[j] ? "mantener" : "tendencia",
                           gAct[j] ? (want ? "comprado" : "fuera (tendencia bajista)") : "aún no cabe", tgt, CurLots(s));
   }
   if(done) gPending = false;
   SaveState();
   Comment(info);
}
//+------------------------------------------------------------------+
