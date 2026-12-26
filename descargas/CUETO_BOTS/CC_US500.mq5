//+------------------------------------------------------------------+
//|  Cueto & Co. - CC_US500: valores ya puestos, no necesita preset. Grafico: US500
//|  Cueto & Co. - De FVG a FVG (prueba en demo, 15 dic 2026)         |
//|  Reglas de fibfvg/fvg2fvg.py, stop B, salida 24 h (hipotético:    |
//|  NAS100 +0.61R t 2.18; US500 +0.26R; oro +0.16R; plata negativa). |
//|  M15, velas cerradas, compras y ventas (espejo):                  |
//|   1. Barrido: una vela hace un bajo menor que el de las 32 velas  |
//|      anteriores (ventas: alto mayor).                             |
//|   2. MSS: en las 16 velas siguientes una vela cierra encima del   |
//|      alto de las 8 velas anteriores al barrido.                   |
//|   3. FVG de entrada: el último FVG a favor entre el barrido y     |
//|      2 velas después del MSS (por eso el EA evalúa 2 velas tarde).|
//|   4. Orden límite en el borde del FVG, válida 32 velas; se borra  |
//|      si antes el precio toca el stop.                             |
//|   5. Stop B: borde lejano del FVG - spread.                       |
//|   6. Objetivo: FVG contrario más cercano sin tocar (últimas 480   |
//|      velas), >= MinRR; TargetCapR > 0 lo limita (3R = control).   |
//|   7. Cierre a las 24 h y el viernes 16:00 NY (apto para GFT).     |
//|   8. Una operación a la vez por mercado y dirección.              |
//|  Riesgo por defecto 0.1 % (prueba de 3 meses en la demo de IC).   |
//|  Log : MQL5\Files\CC_FVG2FVG_<cuenta>.csv                         |
//|  v1.21 (16 dic 2026): en el Probador de Estrategias, con          |
//|     ServerGMTOffset=99, la hora del servidor se toma como NY + 7 h |
//|     (IC, Vantage, GFT). Antes el probador daba GMT = servidor.    |
//|  v1.20 (16 dic 2026, PRUEBA): SharedRiskCapPct = tope de pérdida |
//|     flotante de TODA la cuenta (todos los EAs y manuales, abiertas|
//|     + pendientes). GFT: 1. Sin stop = riesgo infinito.           |
//+------------------------------------------------------------------+
#property copyright "Cueto & Co."
#property version   "1.23"
#property strict
#include <Trade/Trade.mqh>
CTrade trade;

input double RiskPct         = 1;     // % del saldo por operación (prueba: 0.1)
input double MinRR           = 1.0;     // objetivo mínimo en R (probado 1R)
input double TargetCapR      = 0;       // 0 = sin tope; 3 = objetivo máximo 3R (control del 15 dic)
input int    MaxHoldHours    = 24;      // cierre por tiempo (probado 24 h)
input int    FridayCloseNY   = 16;      // hora NY del viernes para cerrar todo y borrar órdenes
input bool   AllowBuys       = true;
input bool   AllowSells      = true;
enum ENUM_SWEEP { SWEEP_32 = 0,      // v1.00: barrido del bajo/alto de 32 velas, MSS simple, objetivo FVG
                  SWEEP_KZP = 1 };   // v1.10: barrido de niveles KZP, MSS por pivotes 5/1, objetivo liquidez KZP (fibfvg/ciclo.py)
input ENUM_SWEEP SweepMode    = SWEEP_KZP;
input int    FVGDelay        = 0;       // KZP: 0 = evalúa al cierre del MSS (oro, US500); 2 = espera 2 velas por el FVG (NAS100)
input bool   TargetLiquidity = true;    // KZP: objetivo = nivel KZP contrario sin tocar (true) o FVG contrario (false)
input int    SweepBars       = 32;      // barrido: velas M15 hacia atrás (8 h)
input int    MSSBars         = 16;      // MSS: velas para el cierre de ruptura (4 h)
input int    RefBars         = 8;       // MSS: velas antes del barrido que marcan el nivel
input int    WaitBars        = 32;      // vida de la orden límite (8 h)
input int    MemoryBars      = 480;     // FVG objetivo: velas hacia atrás (5 días)
input int    ServerGMTOffset = 99;      // horas del servidor sobre GMT (99 = automático; en el Probador: NY + 7 h)
input bool   WriteLog        = true;
input bool   ShowPanel       = true;
input long   Magic           = 7714651;
input double SharedRiskCapPct = 0;      // v1.20 PRUEBA: tope de riesgo de TODA la cuenta en % (0 = apagado; GFT: 1, junto a Prop24)
input double SharedCapBase   = 0;       // base del tope en $ (0 = saldo actual; GFT $100K: 100000)

string   S;
double   PIPSZ = 0.1;
string   gvp;
datetime lastBar = 0;
string   estado = "esperando barrido";

//=============================================================== tiempo NY
int NthSunday(int y, int mon, int n)
{
   MqlDateTime t; t.year = y; t.mon = mon; t.day = 1; t.hour = 0; t.min = 0; t.sec = 0;
   datetime d = StructToTime(t); TimeToStruct(d, t);
   int first = 1 + (7 - t.day_of_week) % 7;
   return first + 7 * (n - 1);
}
int NYOffsetForLocal(datetime ny)
{
   MqlDateTime t; TimeToStruct(ny, t);
   int y = t.year;
   MqlDateTime a; a.year = y; a.mon = 3;  a.day = NthSunday(y, 3, 2);  a.hour = 2; a.min = 0; a.sec = 0;
   MqlDateTime b; b.year = y; b.mon = 11; b.day = NthSunday(y, 11, 1); b.hour = 2; b.min = 0; b.sec = 0;
   bool dst = ny >= StructToTime(a) && ny < StructToTime(b);
   return dst ? 4 : 5;
}
long SrvOffset()
{
   if(ServerGMTOffset != 99) return (long)ServerGMTOffset * 3600;
   long o = (long)TimeTradeServer() - (long)TimeGMT();
   return (long)MathRound(o / 1800.0) * 1800;
}
datetime ServerToNY(datetime srv)
{
   if(ServerGMTOffset == 99 && MQLInfoInteger(MQL_TESTER)) return (datetime)(srv - 7 * 3600);   // v1.21: probador, servidor = NY + 7 h
   datetime gmt = (datetime)(srv - SrvOffset());
   datetime ny = gmt - 5 * 3600;
   return gmt - NYOffsetForLocal(ny) * 3600;
}
bool CierreViernes()                     // viernes desde FridayCloseNY, sábado o domingo antes de las 18:00 NY
{
   MqlDateTime t; TimeToStruct(ServerToNY(TimeTradeServer()), t);
   if(t.day_of_week == 5 && t.hour >= FridayCloseNY) return true;
   if(t.day_of_week == 6) return true;
   if(t.day_of_week == 0 && t.hour < 18) return true;
   return false;
}

//=============================================================== utilidades
double MoneyPerPrice(string s)            // $ por 1.0 de precio y lote: por valor del tick y por OrderCalcProfit; manda el mayor (nunca un lote de más)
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
// v1.20: riesgo hasta el stop de todas las posiciones y órdenes pendientes de la cuenta (cualquier EA o manual)
double RiesgoCuenta()
{
   double r = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i); if(!PositionSelectByTicket(tk)) continue;
      string s = PositionGetString(POSITION_SYMBOL); double sl = PositionGetDouble(POSITION_SL), op = PositionGetDouble(POSITION_PRICE_OPEN);
      if(sl <= 0) return 1e12;                                              // sin stop: riesgo ilimitado
      double loss = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? op - sl : sl - op);
      if(loss > 0) r += loss * MoneyPerPrice(s) * PositionGetDouble(POSITION_VOLUME);
   }
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong tk = OrderGetTicket(i); if(!OrderSelect(tk)) continue;
      string s = OrderGetString(ORDER_SYMBOL); double sl = OrderGetDouble(ORDER_SL), op = OrderGetDouble(ORDER_PRICE_OPEN);
      if(sl <= 0) continue;
      r += MathAbs(op - sl) * MoneyPerPrice(s) * OrderGetDouble(ORDER_VOLUME_CURRENT);
   }
   return r;
}
double PipSize(string s)                 // fibfvg/pips.py: oro 0.10, plata 0.01, BTC 1.0, índices 0.1
{
   string u = s; StringToUpper(u);
   if(StringFind(u, "XAU") == 0 || StringFind(u, "GOLD") == 0) return 0.1;
   if(StringFind(u, "XAG") == 0 || StringFind(u, "SILVER") == 0) return 0.01;
   if(StringFind(u, "BTC") == 0) return 1.0;
   if(StringFind(u, "JPY") >= 0) return 0.01;
   if(StringLen(u) >= 6 && SymbolInfoInteger(s, SYMBOL_DIGITS) >= 4) return 0.0001;
   return 0.1;
}
double Pips(double d) { return d / PIPSZ; }
double Np(double p) { return NormalizeDouble(p, (int)SymbolInfoInteger(S, SYMBOL_DIGITS)); }

string LogName() { return StringFormat("CC_FVG2FVG_%I64d.csv", AccountInfoInteger(ACCOUNT_LOGIN)); }
void Log(string ev, string detail)
{
   if(!WriteLog) return;
   int h = FileOpen(LogName(), FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_SHARE_READ | FILE_SHARE_WRITE, ',');
   if(h == INVALID_HANDLE) return;
   bool fresh = FileSize(h) == 0;
   FileSeek(h, 0, SEEK_END);
   StringReplace(detail, ",", ";");
   if(fresh) FileWrite(h, "server_time", "ny_time", "symbol", "event", "detail");
   FileWrite(h, TimeToString(TimeTradeServer(), TIME_DATE | TIME_SECONDS), TimeToString(ServerToNY(TimeTradeServer()), TIME_DATE | TIME_MINUTES), S, ev, detail);
   FileClose(h);
}
void Say(string ev, string detail) { Log(ev, detail); Print("[FVG2FVG ", S, "] ", ev, ": ", detail); }

double GV(string k, double def = 0) { string n = gvp + k; return GlobalVariableCheck(n) ? GlobalVariableGet(n) : def; }
void   SetGV(string k, double v)    { GlobalVariableSet(gvp + k, v); }

//=============================================================== órdenes y posiciones del EA
bool TieneDireccion(int dr)              // posición u orden pendiente del EA en esa dirección
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(!PositionSelectByTicket(t)) continue;
      if(PositionGetString(POSITION_SYMBOL) != S || PositionGetInteger(POSITION_MAGIC) != Magic) continue;
      long ty = PositionGetInteger(POSITION_TYPE);
      if((dr == 1 && ty == POSITION_TYPE_BUY) || (dr == -1 && ty == POSITION_TYPE_SELL)) return true;
   }
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong t = OrderGetTicket(i);
      if(!OrderSelect(t)) continue;
      if(OrderGetString(ORDER_SYMBOL) != S || OrderGetInteger(ORDER_MAGIC) != Magic) continue;
      long ty = OrderGetInteger(ORDER_TYPE);
      if((dr == 1 && ty == ORDER_TYPE_BUY_LIMIT) || (dr == -1 && ty == ORDER_TYPE_SELL_LIMIT)) return true;
   }
   return false;
}

//=============================================================== la regla (espejo: ventas = compras en el precio invertido)
// Arreglos cronológicos (0 = vela más vieja, n-1 = última vela cerrada).
bool Buscar(int dr, MqlRates &r[], int n, double sp, double &e, double &stop, double &tp, datetime &tMSS, string &info)
{
   double O[], H[], L[], C[];
   ArrayResize(O, n); ArrayResize(H, n); ArrayResize(L, n); ArrayResize(C, n);
   for(int q = 0; q < n; q++)
   {
      if(dr == 1) { O[q] = r[q].open; H[q] = r[q].high; L[q] = r[q].low; C[q] = r[q].close; }
      else        { O[q] = -r[q].open; H[q] = -r[q].low; L[q] = -r[q].high; C[q] = -r[q].close; }
   }
   int m = n - 3;                         // el MSS fue hace 3 velas: el FVG puede formarse hasta m+2 = última cerrada
   double ref0 = 0;
   int k = -1;
   for(int kk = MathMax(SweepBars + RefBars, m - MSSBars); kk < m; kk++)   // barrido más antiguo cuyo primer MSS es m
   {
      double mn = L[kk - SweepBars];
      for(int q = kk - SweepBars; q < kk; q++) mn = MathMin(mn, L[q]);
      if(!(L[kk] < mn)) continue;
      double ref = H[kk - RefBars];
      for(int q = kk - RefBars; q < kk; q++) ref = MathMax(ref, H[q]);
      int first = -1;
      for(int q = kk + 1; q <= MathMin(kk + MSSBars, n - 1); q++) if(C[q] > ref) { first = q; break; }
      if(first == m) { k = kk; ref0 = ref; break; }
   }
   if(k < 0) return false;
   double sLow = L[k];
   for(int q = k; q <= m; q++) sLow = MathMin(sLow, L[q]);
   int fi = -1;                            // último FVG a favor entre k+2 y m+2 con borde inferior sobre el bajo del barrido
   for(int i = k + 2; i <= m + 2 && i < n; i++)
      if(L[i] > H[i - 2] && H[i - 2] > sLow) fi = i;
   tMSS = r[m].time;
   if(fi < 0) { info = "MSS sin FVG"; return false; }
   double fLo = H[fi - 2], fHi = L[fi];
   double eM = fHi, stopM = fLo - sp, rr = eM - stopM;
   if(rr <= sp) { info = "FVG demasiado pequeño"; return false; }
   // objetivo: FVG en contra más cercano encima de la entrada, formado en las últimas MemoryBars velas y sin tocar
   double tpM = 0; bool hay = false;
   for(int c = MathMax(2, m - MemoryBars); c <= m; c++)
   {
      if(!(H[c] < L[c - 2])) continue;
      double lo = H[c];
      if(lo <= eM) continue;
      double mx = -DBL_MAX;
      for(int q = c + 1; q < n; q++) mx = MathMax(mx, H[q]);
      if(mx >= lo) continue;
      if(!hay || lo < tpM) { tpM = lo; hay = true; }
   }
   if(!hay) { info = "sin FVG objetivo"; return false; }
   if(tpM - eM < MinRR * rr) { info = StringFormat("objetivo %.1fR < %.1fR", (tpM - eM) / rr, MinRR); return false; }
   if(TargetCapR > 0) tpM = MathMin(tpM, eM + TargetCapR * rr);
   // ¿ya se tocó la entrada o el stop desde que se formó? (el EA evalúa 2 velas tarde)
   for(int q = MathMax(m, fi) + 1; q < n; q++)
      if(L[q] <= eM) { info = "la entrada ya se tocó antes de poner la orden (se pierde)"; return false; }
   e = dr == 1 ? eM : -eM; stop = dr == 1 ? stopM : -stopM; tp = dr == 1 ? tpM : -tpM;
   info = StringFormat("barrido %s, MSS %s, FVG %s-%s", TimeToString(r[k].time, TIME_DATE | TIME_MINUTES), TimeToString(r[m].time, TIME_DATE | TIME_MINUTES),
                       DoubleToString(dr == 1 ? fLo : -fHi, _Digits), DoubleToString(dr == 1 ? fHi : -fLo, _Digits));
   return true;
}


//=============================================================== KZP: niveles de sesión (fibfvg/ciclo.py, reimplementado)
// Sesiones NY: ASIA 20:00-24:00, LNDN 02:00-05:00, NYAM 09:30-11:00, NYPM 13:30-16:00 y el día (17:00 a 17:00 NY).
// Para cada vela k: lvl = bajo de la última sesión terminada; vivo = nadie lo ha tocado desde que terminó (hasta k-1).
int SesId(datetime ny, int s)            // -1 fuera de la sesión; si no, un id por fecha
{
   MqlDateTime t; TimeToStruct(ny, t);
   int mm = t.hour * 60 + t.min;
   int a[4] = {1200, 120, 570, 810}, b[4] = {1440, 300, 660, 960};
   if(s == 4) return (int)((ny + 7 * 3600) / 86400);
   if(mm >= a[s] && mm < b[s]) return (int)(ny / 86400);
   return -1;
}
void Niveles(double &X[], int n, datetime &ny[], double &lvl[], bool &vivo[], int s)
{
   ArrayResize(lvl, n); ArrayResize(vivo, n);
   int cur = -2; bool en = false; double curLo = DBL_MAX, lastLo = EMPTY_VALUE, minS = DBL_MAX;
   for(int k = 0; k < n; k++)
   {
      int id = SesId(ny[k], s);
      if(s == 4)
      {
         if(cur != -2 && id != cur) { lastLo = curLo; minS = DBL_MAX; curLo = DBL_MAX; }
         cur = id;
      }
      else if(id != -1)
      {
         if(!en || id != cur) { cur = id; curLo = DBL_MAX; }
         en = true;
      }
      else if(en) { lastLo = curLo; minS = DBL_MAX; en = false; }
      lvl[k] = lastLo; vivo[k] = lastLo != EMPTY_VALUE && minS >= lastLo;
      if(s == 4 || id != -1) curLo = MathMin(curLo, X[k]);
      minS = MathMin(minS, X[k]);
   }
}
// Estructura con pivotes 5/1 (confirmado en i); MSS alcista = primer cierre sobre el último pivote alto cuando la dirección no era alcista.
void Estructura(double &H[], double &L[], double &C[], int n, bool &mss[], int &js[])
{
   ArrayResize(mss, n); ArrayResize(js, n); ArrayInitialize(mss, false); ArrayInitialize(js, -1);
   int d = 0, shI = -1, slI = -1; double shV = 0, slV = 0;
   for(int i = 6; i < n; i++)
   {
      int j = i - 1;
      bool ph = H[j] > H[i]; for(int q = j - 5; q < j && ph; q++) if(H[q] >= H[j]) ph = false;
      bool pl = L[j] < L[i]; for(int q = j - 5; q < j && pl; q++) if(L[q] <= L[j]) pl = false;
      if(ph) { shI = j; shV = H[j]; }
      if(pl) { slI = j; slV = L[j]; }
      if(shI >= 0 && C[i] > shV && C[i - 1] <= shV) { if(d < 1) { mss[i] = true; js[i] = shI; } d = 1; shI = -1; }
      else if(slI >= 0 && C[i] < slV && C[i - 1] >= slV) { d = -1; slI = -1; }
   }
}
bool BuscarKZP(int dr, MqlRates &r[], int n, double sp, double &e, double &stop, double &tp, datetime &tMSS, string &info)
{
   double O[], H[], L[], C[], nH[]; datetime ny[];
   ArrayResize(O, n); ArrayResize(H, n); ArrayResize(L, n); ArrayResize(C, n); ArrayResize(nH, n); ArrayResize(ny, n);
   for(int q = 0; q < n; q++)
   {
      if(dr == 1) { O[q] = r[q].open; H[q] = r[q].high; L[q] = r[q].low; C[q] = r[q].close; }
      else        { O[q] = -r[q].open; H[q] = -r[q].low; L[q] = -r[q].high; C[q] = -r[q].close; }
      nH[q] = -H[q]; ny[q] = ServerToNY(r[q].time);
   }
   int m = n - 1 - FVGDelay;
   bool mss[]; int js[];
   Estructura(H, L, C, n, mss, js);
   if(!mss[m]) return false;
   tMSS = r[m].time;
   int k = -1;
   for(int kk = MathMax(1, m - MSSBars); kk < m; kk++)
   {
      bool otro = false; for(int q = kk + 1; q < m; q++) if(mss[q]) { otro = true; break; }
      if(otro) continue;
      bool barre = false;
      for(int s = 0; s < 5 && !barre; s++)
      {
         double lv[]; bool vv[]; Niveles(L, n, ny, lv, vv, s);
         if(vv[kk] && lv[kk] != EMPTY_VALUE && L[kk] < lv[kk]) barre = true;
      }
      if(barre) { k = kk; break; }
   }
   if(k < 0) { info = "MSS sin barrido de nivel KZP"; return false; }
   double sLow = L[k]; for(int q = k; q <= m; q++) sLow = MathMin(sLow, L[q]);
   int fi = -1;
   for(int i = MathMax(2, k); i <= m + FVGDelay && i < n; i++) if(L[i] > H[i - 2] && H[i - 2] > sLow) fi = i;
   if(fi < 0) { info = "MSS sin FVG"; return false; }
   double eM = L[fi], stopM = H[fi - 2] - sp, rr = eM - stopM;
   int j0 = MathMax(m, fi) + 1;
   if(rr <= 2 * sp) { info = "FVG demasiado pequeño"; return false; }
   if(eM >= C[j0 - 1]) { info = "el precio ya está bajo la entrada"; return false; }
   for(int q = j0; q < n; q++) if(L[q] <= eM) { info = "la entrada ya se tocó antes de poner la orden (se pierde)"; return false; }
   double tpM = 0; bool hay = false;
   if(TargetLiquidity)
   {
      for(int s = 0; s < 5; s++)
      {
         double lv[]; bool vv[]; Niveles(nH, n, ny, lv, vv, s);
         if(!vv[m] || lv[m] == EMPTY_VALUE) continue;
         double lvl = -lv[m];
         if(lvl > eM && (!hay || lvl < tpM)) { tpM = lvl; hay = true; }
      }
   }
   else
   {
      for(int c = MathMax(2, m - MemoryBars); c <= m; c++)
      {
         if(!(H[c] < L[c - 2])) continue;
         double lo = H[c]; if(lo <= eM) continue;
         double mx = -DBL_MAX; for(int q = c + 1; q < n; q++) mx = MathMax(mx, H[q]);
         if(mx >= lo) continue;
         if(!hay || lo < tpM) { tpM = lo; hay = true; }
      }
   }
   if(!hay) { info = TargetLiquidity ? "sin nivel KZP contrario libre" : "sin FVG objetivo"; return false; }
   if(tpM - eM < MinRR * rr) { info = StringFormat("objetivo %.1fR < %.1fR", (tpM - eM) / rr, MinRR); return false; }
   if(TargetCapR > 0) tpM = MathMin(tpM, eM + TargetCapR * rr);
   e = dr == 1 ? eM : -eM; stop = dr == 1 ? stopM : -stopM; tp = dr == 1 ? tpM : -tpM;
   info = StringFormat("KZP: barrido %s, MSS %s, FVG %s-%s, objetivo %s", TimeToString(r[k].time, TIME_DATE | TIME_MINUTES),
                       TimeToString(r[m].time, TIME_DATE | TIME_MINUTES), DoubleToString(dr == 1 ? H[fi - 2] : -L[fi], _Digits),
                       DoubleToString(dr == 1 ? L[fi] : -H[fi - 2], _Digits), TargetLiquidity ? "liquidez KZP" : "FVG");
   return true;
}

void Evaluar()
{
   int need = MemoryBars + SweepBars + RefBars + MSSBars + 10;
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(S, PERIOD_M15, 1, need, r);
   if(n < need) { estado = "faltan velas M15"; return; }
   double sp = SymbolInfoDouble(S, SYMBOL_ASK) - SymbolInfoDouble(S, SYMBOL_BID);
   if(sp <= 0) sp = SymbolInfoInteger(S, SYMBOL_SPREAD) * SymbolInfoDouble(S, SYMBOL_POINT);
   for(int dr = 1; dr >= -1; dr -= 2)
   {
      if(dr == 1 && !AllowBuys) continue;
      if(dr == -1 && !AllowSells) continue;
      double e, stop, tp; datetime tM = 0; string info = "";
      bool ok = SweepMode == SWEEP_KZP ? BuscarKZP(dr, r, n, sp, e, stop, tp, tM, info) : Buscar(dr, r, n, sp, e, stop, tp, tM, info);
      string nom = dr == 1 ? "compra" : "venta";
      if(!ok) { if(tM > 0) Say("SIN ORDEN", nom + ": " + info); continue; }
      string key = dr == 1 ? "mB" : "mS";
      if(GV(key) == (double)tM) continue;               // este MSS ya se usó
      SetGV(key, (double)tM);
      if(TieneDireccion(dr)) { Say("SALTADA", nom + ": ya hay una " + nom + " del EA (" + info + ")"); continue; }
      if(CierreViernes()) { Say("SALTADA", nom + ": fin de semana (" + info + ")"); continue; }
      // precios de MT5: compra límite en el Ask = borde + spread (se llena cuando el Bid toca el borde, como la prueba);
      // venta: stop y objetivo en el Ask = nivel + spread (se tocan cuando el Bid toca el nivel)
      double px = dr == 1 ? e + sp : e;
      double sl = dr == 1 ? stop : stop + sp;
      double tgt = dr == 1 ? tp : tp + sp;
      double dist = MathAbs(px - sl);
      double lots = LotsFor(S, AccountInfoDouble(ACCOUNT_BALANCE) * RiskPct / 100.0, dist);
      if(lots <= 0) { Say("SALTADA", StringFormat("%s: lote menor que el mínimo (stop %.0f pips)", nom, Pips(dist))); continue; }
      if(SharedRiskCapPct > 0)
      {
         double base = SharedCapBase > 0 ? SharedCapBase : AccountInfoDouble(ACCOUNT_BALANCE);
         double ya = RiesgoCuenta(), nuevo = lots * dist * MoneyPerPrice(S), tope = (SharedRiskCapPct - 0.1) / 100.0 * base;
         if(ya + nuevo > tope) { Say("SALTADA", StringFormat("%s: tope compartido %.2f %% (cuenta %.2f + esta %.2f > %.2f)", nom, SharedRiskCapPct, ya, nuevo, tope)); continue; }
      }
      datetime exp = TimeTradeServer() + (WaitBars - 2) * 15 * 60;
      trade.SetExpertMagicNumber(Magic);
      string cm = StringFormat("F2F %s %I64d", dr == 1 ? "B" : "S", (long)tM);
      bool sent = dr == 1 ? trade.BuyLimit(lots, Np(px), S, Np(sl), Np(tgt), ORDER_TIME_SPECIFIED, exp, cm)
                          : trade.SellLimit(lots, Np(px), S, Np(sl), Np(tgt), ORDER_TIME_SPECIFIED, exp, cm);
      if(!sent)                                          // algunos brokers no aceptan vencimiento: se borra a mano en Gestionar
         sent = dr == 1 ? trade.BuyLimit(lots, Np(px), S, Np(sl), Np(tgt), ORDER_TIME_GTC, 0, cm)
                        : trade.SellLimit(lots, Np(px), S, Np(sl), Np(tgt), ORDER_TIME_GTC, 0, cm);
      if(sent)
      {
         SetGV(key + "exp", (double)exp);
         SetGV(key + "stop", sl);
         Say("ORDEN", StringFormat("%s límite %s lote %.2f | entrada %s stop %s objetivo %s | stop %.0f pips, objetivo %.0f pips (%.1fR) | %s",
             nom, DoubleToString(px, _Digits), lots, DoubleToString(px, _Digits), DoubleToString(sl, _Digits), DoubleToString(tgt, _Digits),
             Pips(dist), Pips(MathAbs(tgt - px)), MathAbs(tgt - px) / dist, info));
      }
      else Say("ERROR", StringFormat("%s: la orden no salió (%d %s)", nom, trade.ResultRetcode(), trade.ResultRetcodeDescription()));
   }
}

//=============================================================== gestión: borrar órdenes vencidas o con el stop tocado; cierres por tiempo
void Gestionar()
{
   double bid = SymbolInfoDouble(S, SYMBOL_BID), ask = SymbolInfoDouble(S, SYMBOL_ASK);
   bool viernes = CierreViernes();
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong t = OrderGetTicket(i);
      if(!OrderSelect(t)) continue;
      if(OrderGetString(ORDER_SYMBOL) != S || OrderGetInteger(ORDER_MAGIC) != Magic) continue;
      bool buy = OrderGetInteger(ORDER_TYPE) == ORDER_TYPE_BUY_LIMIT;
      string key = buy ? "mB" : "mS";
      double sl = OrderGetDouble(ORDER_SL);
      string por = "";
      if(viernes) por = "viernes " + IntegerToString(FridayCloseNY) + ":00 NY";
      else if(buy && bid <= sl) por = "el precio tocó el stop antes de la entrada";
      else if(!buy && ask >= sl) por = "el precio tocó el stop antes de la entrada";
      else if(GV(key + "exp") > 0 && TimeTradeServer() >= (datetime)GV(key + "exp")) por = "venció (8 h)";
      if(por != "" && trade.OrderDelete(t)) Say("ORDEN BORRADA", por);
   }
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(!PositionSelectByTicket(t)) continue;
      if(PositionGetString(POSITION_SYMBOL) != S || PositionGetInteger(POSITION_MAGIC) != Magic) continue;
      datetime abierta = (datetime)PositionGetInteger(POSITION_TIME);
      string por = "";
      if(viernes) por = "viernes " + IntegerToString(FridayCloseNY) + ":00 NY";
      else if(TimeTradeServer() - abierta >= MaxHoldHours * 3600) por = IntegerToString(MaxHoldHours) + " h";
      if(por == "") continue;
      double pe = PositionGetDouble(POSITION_PRICE_OPEN), sl = PositionGetDouble(POSITION_SL);
      bool buy = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY;
      double now = buy ? bid : ask;
      double R = sl > 0 && MathAbs(pe - sl) > 0 ? (buy ? now - pe : pe - now) / MathAbs(pe - sl) : 0;
      if(trade.PositionClose(t)) Say("CIERRE", StringFormat("%s: %.1f pips (%+.2fR)", por, Pips(buy ? now - pe : pe - now), R));
   }
}

void Panel()
{
   if(!ShowPanel) return;
   Comment(StringFormat("Cueto & Co. FVG a FVG v1.10 (demo) | %s | riesgo %.2f %% | tope %s | cierre %d h y viernes %d:00 NY\n%s",
                        S, RiskPct, TargetCapR > 0 ? DoubleToString(TargetCapR, 1) + "R" : "no", MaxHoldHours, FridayCloseNY, estado));
}

int OnInit()
{
   if(!CuetoOK()) return INIT_PARAMETERS_INCORRECT;
   S = _Symbol;
   PIPSZ = PipSize(S);
   gvp = StringFormat("F2F_%I64d_%s_%I64d_", AccountInfoInteger(ACCOUNT_LOGIN), S, Magic);
   if(RiskPct <= 0 || RiskPct > 1) { Alert("CC_FVG2FVG: RiskPct entre 0 y 1 (prueba: 0.1)"); return INIT_PARAMETERS_INCORRECT; }
   trade.SetExpertMagicNumber(Magic);
   trade.SetTypeFillingBySymbol(S);
   Say("START", StringFormat("version=1.22-fvg2fvg modo=%s retraso=%d objetivo=%s riesgo=%.2f tope=%.1f horas=%d magic=%I64d pip=%s", SweepMode == SWEEP_KZP ? "KZP" : "32", FVGDelay, TargetLiquidity ? "liquidez" : "FVG", RiskPct, TargetCapR, MaxHoldHours, Magic, DoubleToString(PIPSZ, 4)));
   EventSetTimer(MQLInfoInteger(MQL_TESTER) ? 60 : 5);              // v1.22: en el Probador, 1 revisión por minuto
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason) { EventKillTimer(); Comment(""); Log("FIN", StringFormat("razón %d", reason)); }
void OnTick() {}
void OnTimer()
{
   Gestionar();
   datetime b = iTime(S, PERIOD_M15, 0);
   if(b != 0 && b != lastBar)
   {
      lastBar = b;
      Evaluar();
      estado = StringFormat("última revisión %s NY", TimeToString(ServerToNY(TimeTradeServer()), TIME_DATE | TIME_MINUTES));
   }
   if(!MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_VISUAL_MODE)) Panel();
}
//+------------------------------------------------------------------+

//=============================================================== CUETO_BOTS: control del gráfico y resumen de la prueba
bool CuetoOK()
{
   string u = _Symbol; string p[]; StringToUpper(u); bool ok = false;
   int k = StringSplit("US500,SPX500,SP500,US.500", ',', p);
   for(int i = 0; i < k; i++) if(StringFind(u, p[i]) == 0) ok = true;
   if(!ok) { string m = "CC_US500: grafico equivocado (" + _Symbol + "). Este bot solo va en US500,SPX500,SP500,US.500."; Print("CUETO - ERROR: ", m); Alert(m); return false; }
   if(MQLInfoInteger(MQL_TESTER))
   {
      Print("CUETO - INICIO CC_US500 en ", _Symbol, "; deposito ", DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE), 2), "; apalancamiento 1:", AccountInfoInteger(ACCOUNT_LEVERAGE),
            "; contrato ", SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE), "; tick ", SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE), " vale ", SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE),
            "; $ por punto de precio usado ", MoneyPerPrice(_Symbol));
      if(AccountInfoInteger(ACCOUNT_LEVERAGE) < 30) { Print("CUETO - ERROR: APALANCAMIENTO_BAJO. Pon 1:100."); return false; }
   }
   return true;
}
double OnTester()                          // al final de la prueba: una línea por operación y un veredicto
{
   if(!HistorySelect(0, TimeCurrent() + 86400)) return 0;
   int n = 0, w = 0, mal = 0; double bal = 0, pips = 0, peor = 0;
   ulong pid[]; double px[]; double bb[]; double net[]; double vol[]; int dir[]; datetime ti[];
   for(int i = 0; i < HistoryDealsTotal(); i++)
   {
      ulong d = HistoryDealGetTicket(i); long e = HistoryDealGetInteger(d, DEAL_ENTRY), ty = HistoryDealGetInteger(d, DEAL_TYPE);
      double r = HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_COMMISSION);
      if(ty != DEAL_TYPE_BUY && ty != DEAL_TYPE_SELL) { bal += r; continue; }
      ulong id = (ulong)HistoryDealGetInteger(d, DEAL_POSITION_ID);
      if(e == DEAL_ENTRY_IN)
      {
         ArrayResize(pid, n + 1); ArrayResize(px, n + 1); ArrayResize(bb, n + 1); ArrayResize(net, n + 1); ArrayResize(vol, n + 1); ArrayResize(dir, n + 1); ArrayResize(ti, n + 1);
         pid[n] = id; px[n] = HistoryDealGetDouble(d, DEAL_PRICE); bb[n] = bal; net[n] = r; vol[n] = HistoryDealGetDouble(d, DEAL_VOLUME);
         dir[n] = ty == DEAL_TYPE_BUY ? 1 : -1; ti[n] = (datetime)HistoryDealGetInteger(d, DEAL_TIME); n++;
      }
      else
      {
         int j = n - 1; while(j >= 0 && pid[j] != id) j--;
         if(j >= 0)
         {
            net[j] += r; double pp = (HistoryDealGetDouble(d, DEAL_PRICE) - px[j]) * dir[j] / 0.1, pct = bb[j] > 0 ? 100 * net[j] / bb[j] : 0;
            pips += pp; if(net[j] > 0) w++; if(pct < peor) peor = pct; if(pct < -1.5 * 1.0) mal++;
            Print("CUETO - OP ", TimeToString(ti[j]), " ", dir[j] == 1 ? "compra" : "venta", " ", vol[j], " lotes de ", px[j], " a ", HistoryDealGetDouble(d, DEAL_PRICE), " = ", DoubleToString(pp, 0), " pips; $", DoubleToString(net[j], 2), " (", DoubleToString(pct, 2), " % del saldo)");
         }
      }
      bal += r;
   }
   Print("CUETO - RESUMEN CC_US500: ", n, " operaciones; ganadoras ", n > 0 ? DoubleToString(100.0 * w / n, 0) : "0", " %; saldo final ", DoubleToString(bal, 2), "; peor caida ", DoubleToString(TesterStatistics(STAT_EQUITY_DDREL_PERCENT), 1),
         " %; peor operacion ", DoubleToString(peor, 2), " % del saldo (normal hasta -1.0 %)");
   Print("CUETO - VEREDICTO: ", mal == 0 ? "lotes correctos" : "HAY " + IntegerToString(mal) + " OPERACIONES QUE PERDIERON MAS DE LO PREVISTO: revisar datos o lote");
   return bal;
}
