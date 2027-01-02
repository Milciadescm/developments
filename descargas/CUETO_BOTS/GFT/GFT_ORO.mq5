//+------------------------------------------------------------------+
//|  Cueto & Co. - GFT_ORO: valores ya puestos, no necesita preset. Grafico: XAUUSD
//|  Cueto & Co. - asistente de ejecución de las reglas manuales     |
//|  CC-M1 (docs/CC-M1_REGLAS.md).                                   |
//|                                                                  |
//|  El ojo lo pone el trader: dirección, alto y bajo del rango,     |
//|  OB de origen, hora de la noticia y objetivo.                    |
//|  La disciplina la pone el EA:                                    |
//|   1. Solo vende en la mitad cara del rango (compra en la barata).|
//|   2. Exige el barrido de la liquidez (precio fuera del rango).   |
//|   3. En noticias espera a que termine la mecha (variante B       |
//|      probada en 33 FOMC: hasta las 17:00 NY del día siguiente).  |
//|   4. Entra al cierre M15 de vuelta dentro del rango.             |
//|   5. Stop fuera de toda la mecha + spread + colchón de ATR.      |
//|   6. Lote por riesgo; si sale menos que el mínimo, no opera.     |
//|   7. Stop bloqueado: si alguien lo aleja, lo devuelve.           |
//|   8. Avisa (o cierra) operaciones manuales que rompen la regla.  |
//|  Modo CC-AMD (Mode=1): Asia (20-24 NY) crea el rango; si Londres |
//|  (02-05 NY) toma un solo lado y a las 09:30 NY el precio sigue   |
//|  fuera de Asia de ese lado, opera a favor (con sesgo W y D),     |
//|  stop en el medio de Asia, 2R, cierra a las 16:00 NY.            |
//|  Modo Origen (Mode=2, solo oro): compra el primer regreso a un   |
//|  +OB, +RB o +FVG H4 en discount (bajo el equilibrio de la semana |
//|  anterior), stop bajo la zona - 0.1 ATR, objetivo = alto de las  |
//|  últimas 20 velas H4 (>= 1.5R), máximo 5 días. Sin venta de      |
//|  vuelta (la prueba la rechazó). fibfvg/vuelta.py, 13 dic 2026.   |
//|  Modo BSL (Mode=3, BTC): el precio barre un alto fractal H4 en   |
//|  premium; si en las 2 h siguientes una vela M15 cierra bajo el    |
//|  mínimo de las 8 velas previas al barrido (MSS), vende; stop en  |
//|  el alto desde el barrido, objetivo 2R, cierre a las 24 h.       |
//|  fibfvg/framework.py, 13 dic 2026.                               |
//|  Log : MQL5\Files\CC_M1_Asistente_<cuenta>.csv                   |
//|  Uso : primero en la demo de IC. Un plan = una instancia.        |
//+------------------------------------------------------------------+
#property copyright "Cueto & Co."
#property version   "1.23"
#property strict
#include <Trade/Trade.mqh>
CTrade trade;

enum ENUM_DIR  { DIR_SELL = -1,    // Venta (barrido del alto)
                 DIR_BUY  = 1 };   // Compra (barrido del bajo)
enum ENUM_MODE { MODE_CC_M1 = 0,   // CC-M1: plan manual (tú marcas los niveles)
                 MODE_CC_AMD = 1,   // CC-AMD: Asia -> Londres -> NY, automático (prueba en demo)
                 MODE_ORIGEN = 2,   // Origen: compra el regreso al OB/RB/FVG H4 en discount (oro, prueba en demo)
                 MODE_BSL = 3 };    // BSL: barrido del alto H4 en premium + MSS M15 -> venta 2R, 24 h (BTC, prueba en demo)
enum ENUM_WAIT { WAIT_NEXT_DAY_17NY = 0,   // Noticia: esperar a las 17:00 NY del día siguiente (probada, variante B)
                 WAIT_MINUTES = 1 };       // Noticia: esperar N minutos después (no probada)

input ENUM_MODE Mode            = MODE_CC_AMD;   // qué hace esta instancia
input string    PlanName        = "ULTIMATE-AMD-XAUUSD";      // nombre del plan (aparece en el log)
input ENUM_DIR  Direction       = DIR_SELL;
input double    RangeHigh       = 0;            // HH del rango (marcado por el trader)
input double    RangeLow        = 0;            // LL del rango
input double    OBOrigin        = 0;            // OB de origen (0 = no usar). Si el precio lo pasa antes de entrar, el plan se cancela
input double    TakeProfit      = 0;            // objetivo del trader (0 = usar TargetR)
input double    TargetR         = 3.0;          // objetivo en R si TakeProfit = 0 (3R fue el probado)
input double    MinRR           = 2.0;          // no entra si el objetivo da menos de esto
input double    RiskPct         = 0.1;          // % del saldo por entrada
input int       MaxEntries      = 2;            // entrada + una reentrada
input string    NewsTimeNY      = "";           // hora de la noticia en NY, p. ej. "2027.01.27 14:00" ("" = sin noticia)
input int       BlockBeforeMin  = 15;           // sin entradas desde N minutos antes de la noticia
input ENUM_WAIT WaitMode        = WAIT_NEXT_DAY_17NY;
input int       WaitMinutes     = 180;          // si WaitMode = WAIT_MINUTES
input int       WindowHoursAfterWait = 24;      // tiempo para entrar después de la espera; luego el plan vence
input double    BufferATR       = 0.10;         // colchón del stop = spread + esta fracción del ATR diario de 14 días
input double    BreakevenAtR    = 0;            // 0 = no mover el stop (como la prueba); 1 = breakeven en +1R
input int       MaxHoldDays     = 5;            // salida por tiempo (como la prueba)
input double    AMDRiskPct      = 0.60;          // CC-AMD: % del saldo por operación (probado 1 % y 2 %)
input double    AMDTargetR      = 2.0;          // CC-AMD: objetivo en R (probado 2R)
input double    AMDFrenoPct     = 3.0;            // CC-AMD: freno: si la cuenta cae este % desde su máximo (0 = apagado)...
input double    AMDFrenoRiskPct = 0.30;         // ...el riesgo baja a este % hasta que se recupere
input bool      AMDUseBias      = true;         // CC-AMD: solo a favor del sesgo semanal y diario (probado)
input double    AMDGoldMinBalance = 5000;       // CC-AMD: en oro solo con la cuenta >= este saldo (regla de cuentas pequeñas)
input double    OrigenRiskPct   = 0.5;          // Origen: % del saldo por operación (Billetera 2)
input double    OrigenMinRR     = 1.5;          // Origen: objetivo mínimo en R (probado 1.5)
input double    OrigenStopATR   = 0.10;         // Origen: stop = bajo de la zona - esta fracción del ATR diario (probado 0.10)
input int       OrigenMaxOpen   = 2;            // Origen: máximo de compras abiertas a la vez
input int       OrigenDays      = 5;            // Origen: vida de la zona y salida por tiempo (días, probado 5)
input double    OrigenMinBalance = 5000;        // Origen: solo con la cuenta >= este saldo (oro, regla de cuentas pequeñas)
input bool      OrigenOnlyGold  = true;         // Origen: solo en oro (solo se probó positivo en oro)
input double    BSLRiskPct      = 0.75;         // BSL: % del saldo por operación (cuenta de fondeo)
input double    BSLTargetR      = 2.0;          // BSL: objetivo en R (probado 2R)
input int       BSLMaxHours     = 24;           // BSL: cierre por tiempo (probado 24 h = 96 velas M15)
input bool      BSLNoWeekend    = true;         // BSL: sin entradas del viernes 16:00 al domingo 18:00 NY y cierre el viernes 16:45 (regla GFT; no estaba en la prueba)
input bool      BSLOnlyBTC      = true;         // BSL: solo en BTC (solo se probó positivo en BTC)
input bool      LockStop        = true;         // devolver el stop si alguien lo aleja
input bool      GuardManual     = true;         // revisar operaciones manuales del mismo símbolo
input bool      CloseManualViolations = false;  // true = cerrar las manuales que rompen la regla (false = solo avisar)
input int       ServerGMTOffset = 99;           // horas del servidor sobre GMT (99 = automático; en el Probador: NY + 7 h)
input bool      WriteLog        = true;
input bool      ShowPanel       = true;
input bool      ResetPlan       = false;        // poner true una vez para reiniciar el estado del plan
input long      Magic           = 7714901;

string   S;
double   PIPSZ = 0.1;
string   gvp;
datetime newsSrv = 0, waitEndSrv = 0;
string   estado = "";

//=============================================================== tiempo NY
int NthSunday(int y, int mon, int n)
{
   MqlDateTime t; t.year = y; t.mon = mon; t.day = 1; t.hour = 0; t.min = 0; t.sec = 0;
   datetime d = StructToTime(t); TimeToStruct(d, t);
   int first = 1 + (7 - t.day_of_week) % 7;
   return first + 7 * (n - 1);
}
int NYOffsetForLocal(datetime ny)        // horas a sumar al tiempo NY para obtener GMT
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
datetime NYToServer(datetime ny)
{
   if(ServerGMTOffset == 99 && MQLInfoInteger(MQL_TESTER)) return (datetime)(ny + 7 * 3600);    // v1.21: probador, servidor = NY + 7 h todo el año (IC)
   datetime gmt = ny + NYOffsetForLocal(ny) * 3600;
   long srvMinusGmt = SrvOffset();
   return (datetime)(gmt + srvMinusGmt);
}
datetime ServerToNY(datetime srv)
{
   if(ServerGMTOffset == 99 && MQLInfoInteger(MQL_TESTER)) return (datetime)(srv - 7 * 3600);   // v1.21
   long srvMinusGmt = SrvOffset();
   datetime gmt = (datetime)(srv - srvMinusGmt);
   datetime ny = gmt - 5 * 3600;
   return gmt - NYOffsetForLocal(ny) * 3600;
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
double ATRDaily()
{
   MqlRates r[]; ArraySetAsSeries(r, true);
   if(CopyRates(S, PERIOD_D1, 1, 15, r) < 15) return 0;
   double sum = 0;
   for(int i = 0; i < 14; i++)
   {
      double tr = MathMax(r[i].high - r[i].low, MathMax(MathAbs(r[i].high - r[i + 1].close), MathAbs(r[i].low - r[i + 1].close)));
      sum += tr;
   }
   return sum / 14;
}
double Eq() { return (RangeHigh + RangeLow) / 2.0; }
double Pips(double d) { return d / PIPSZ; }

string LogName() { return StringFormat("CC_M1_Asistente_%I64d.csv", AccountInfoInteger(ACCOUNT_LOGIN)); }
void Log(string ev, string detail)
{
   if(!WriteLog) return;
   int h = FileOpen(LogName(), FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_SHARE_READ | FILE_SHARE_WRITE, ',');
   if(h == INVALID_HANDLE) return;
   bool fresh = FileSize(h) == 0;
   FileSeek(h, 0, SEEK_END);
   StringReplace(detail, ",", ";");
   if(fresh) FileWrite(h, "server_time", "ny_time", "plan", "symbol", "event", "detail");
   FileWrite(h, TimeToString(TimeTradeServer(), TIME_DATE | TIME_SECONDS), TimeToString(ServerToNY(TimeTradeServer()), TIME_DATE | TIME_MINUTES),
             PlanName, S, ev, detail);
   FileClose(h);
}
void Say(string ev, string detail) { Log(ev, detail); Print("[CC-M1 ", PlanName, "] ", ev, ": ", detail); }

//=============================================================== estado persistente
double GV(string k, double def = 0) { string n = gvp + k; return GlobalVariableCheck(n) ? GlobalVariableGet(n) : def; }
void   SetGV(string k, double v)    { GlobalVariableSet(gvp + k, v); }

// swept: 0/1 ; ext: extremo de la mecha ; entries ; cancelled ; lastBar (tiempo de la última vela M15 revisada)

//=============================================================== posiciones del EA
int MyPositions(ulong &tk)
{
   int n = 0; tk = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(!PositionSelectByTicket(t)) continue;
      if(PositionGetString(POSITION_SYMBOL) != S || PositionGetInteger(POSITION_MAGIC) != Magic) continue;
      n++; tk = t;
   }
   return n;
}

//=============================================================== validación de entradas
bool InputsOK(string &why)
{
   if(RangeHigh <= 0 || RangeLow <= 0 || RangeHigh <= RangeLow) { why = "marca RangeHigh y RangeLow (HH > LL)"; return false; }
   if(OBOrigin > 0 && Direction == DIR_SELL && OBOrigin <= RangeHigh) { why = "en venta el OB de origen va por encima del HH"; return false; }
   if(OBOrigin > 0 && Direction == DIR_BUY && OBOrigin >= RangeLow) { why = "en compra el OB de origen va por debajo del LL"; return false; }
   if(TakeProfit > 0 && Direction == DIR_SELL && TakeProfit >= Eq()) { why = "en venta el objetivo va por debajo del equilibrio"; return false; }
   if(TakeProfit > 0 && Direction == DIR_BUY && TakeProfit <= Eq()) { why = "en compra el objetivo va por encima del equilibrio"; return false; }
   if(RiskPct <= 0 || RiskPct > 2) { why = "RiskPct entre 0 y 2"; return false; }
   return true;
}

//=============================================================== lógica del plan
void TryEntry(double closePx, double ext, double atr, double sp);
double LastResult()                       // resultado de la última operación cerrada del EA en este símbolo
{
   if(!HistorySelect(TimeTradeServer() - 60 * 86400, TimeTradeServer() + 60)) return 0;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
   {
      ulong t = HistoryDealGetTicket(i);
      if(HistoryDealGetString(t, DEAL_SYMBOL) != S || HistoryDealGetInteger(t, DEAL_MAGIC) != Magic) continue;
      if(HistoryDealGetInteger(t, DEAL_ENTRY) != DEAL_ENTRY_OUT) continue;
      return HistoryDealGetDouble(t, DEAL_PROFIT) + HistoryDealGetDouble(t, DEAL_SWAP) + HistoryDealGetDouble(t, DEAL_COMMISSION);
   }
   return 0;
}
void Evaluate()
{
   if(GV("cancelled") > 0) { estado = "Plan cancelado (ver log). ResetPlan=true para reiniciar."; return; }
   int entries = (int)GV("entries");
   ulong tk; int open = MyPositions(tk);
   if(open > 0) { estado = "Operación abierta: gestionando (stop bloqueado)."; return; }
   if(entries >= MaxEntries) { estado = StringFormat("Plan completo (%d entradas).", entries); return; }
   if(entries > 0 && LastResult() > 0) { estado = "Plan cumplido: la operación cerró en ganancia. No se reentra."; return; }

   datetime now = TimeTradeServer();
   if(newsSrv > 0)
   {
      if(now >= newsSrv - BlockBeforeMin * 60 && now < newsSrv) { estado = "Bloqueado: noticia a las " + NewsTimeNY + " NY. No se entra antes de la decisión."; }
      if(now > waitEndSrv + WindowHoursAfterWait * 3600)
      {
         SetGV("cancelled", 1); Say("VENCIDO", "pasó la ventana de entrada sin señal válida"); return;
      }
   }

   // revisar velas M15 cerradas que faltan
   MqlRates r[]; ArraySetAsSeries(r, false);
   datetime last = (datetime)GV("lastBar");
   datetime from = last > 0 ? last + 1 : (newsSrv > 0 ? newsSrv : now - 15 * 60 * 4);
   int n = CopyRates(S, PERIOD_M15, from, now, r);
   if(n <= 0) { if(estado == "") estado = "Esperando datos M15."; return; }
   double atr = ATRDaily();
   double sp = SymbolInfoInteger(S, SYMBOL_SPREAD) * SymbolInfoDouble(S, SYMBOL_POINT);
   int d = (int)Direction;
   for(int i = 0; i < n; i++)
   {
      if(r[i].time + PeriodSeconds(PERIOD_M15) > now) break;      // vela aún abierta
      SetGV("lastBar", (double)r[i].time);
      bool swept = GV("swept") > 0;
      double ext = GV("ext", d == DIR_SELL ? 0 : 1e12);
      // en noticias, el barrido cuenta desde la hora de la noticia
      if(newsSrv > 0 && r[i].time < newsSrv) continue;
      // OB de origen: si lo pasa antes de entrar, la estructura cambió
      if(OBOrigin > 0 && ((d == DIR_SELL && r[i].high > OBOrigin) || (d == DIR_BUY && r[i].low < OBOrigin)))
      {
         SetGV("cancelled", 1);
         Say("CANCELADO", StringFormat("el precio pasó el OB de origen %.2f (%s %.2f). La tesis ya no aplica.", OBOrigin, d == DIR_SELL ? "alto" : "bajo", d == DIR_SELL ? r[i].high : r[i].low));
         return;
      }
      if(d == DIR_SELL && r[i].high > RangeHigh) { if(!swept) Say("BARRIDO", StringFormat("alto %.2f pasó el HH %.2f", r[i].high, RangeHigh)); swept = true; ext = MathMax(ext, r[i].high); }
      if(d == DIR_BUY  && r[i].low  < RangeLow)  { if(!swept) Say("BARRIDO", StringFormat("bajo %.2f pasó el LL %.2f", r[i].low, RangeLow)); swept = true; ext = MathMin(ext, r[i].low); }
      SetGV("swept", swept ? 1 : 0); SetGV("ext", ext);
      if(!swept) continue;
      bool inside = d == DIR_SELL ? r[i].close < RangeHigh : r[i].close > RangeLow;
      if(!inside) continue;
      if(newsSrv > 0 && r[i].time + PeriodSeconds(PERIOD_M15) < waitEndSrv) continue;   // la mecha aún se está formando
      // vela de confirmación: intentar la entrada
      TryEntry(r[i].close, ext, atr, sp);
      if(GV("cancelled") > 0 || (int)GV("entries") >= MaxEntries) return;
      ulong t2; if(MyPositions(t2) > 0) return;
   }
   if(estado == "")
   {
      bool swept = GV("swept") > 0;
      if(newsSrv > 0 && now < waitEndSrv)
         estado = StringFormat("Esperando que termine la mecha hasta %s (hora servidor). Barrido: %s.", TimeToString(waitEndSrv, TIME_DATE | TIME_MINUTES), swept ? "sí" : "todavía no");
      else
         estado = swept ? "Barrido hecho: esperando cierre M15 de vuelta dentro del rango." : "Esperando el barrido de la liquidez.";
   }
}

void TryEntry(double closePx, double ext, double atr, double sp)
{
   int d = (int)Direction;
   MqlTick tk; if(!SymbolInfoTick(S, tk)) return;
   double px = d == DIR_SELL ? tk.bid : tk.ask;
   // 1. mitad correcta del rango
   if((d == DIR_SELL && px < Eq()) || (d == DIR_BUY && px > Eq()))
   {
      if(GV("warnHalf") == 0) Say("BLOQUEADO", StringFormat("precio %.2f en la mitad equivocada del rango (equilibrio %.2f). No se persigue el precio; se espera a que vuelva.", px, Eq()));
      SetGV("warnHalf", 1); return;
   }
   // 2. stop fuera de toda la mecha
   double stop = d == DIR_SELL ? ext + sp + BufferATR * atr : ext - sp - BufferATR * atr;
   stop = NormalizeDouble(stop, (int)SymbolInfoInteger(S, SYMBOL_DIGITS));
   double dist = MathAbs(px - stop);
   if(dist <= 0) return;
   // 3. objetivo
   double tp = TakeProfit > 0 ? TakeProfit : px - d * TargetR * dist;
   double rr = MathAbs(tp - px) / dist;
   if(d * (tp - px) <= 0 || rr < MinRR)
   {
      Say("SIN ENTRADA", StringFormat("objetivo %.2f da %.2fR (< %.1fR) con stop %.2f", tp, rr, MinRR, stop));
      return;
   }
   tp = NormalizeDouble(tp, (int)SymbolInfoInteger(S, SYMBOL_DIGITS));
   // 4. lote por riesgo
   double risk = AccountInfoDouble(ACCOUNT_BALANCE) * RiskPct / 100.0;
   double lots = LotsFor(S, risk, dist);
   if(lots <= 0) { Say("SIN ENTRADA", StringFormat("lote mínimo arriesga más de %.2f %% (stop %.1f pips)", RiskPct, Pips(dist))); SetGV("cancelled", 1); return; }
   trade.SetExpertMagicNumber(Magic);
   trade.SetDeviationInPoints(30);
   string cm = StringFormat("CC-M1 %s", PlanName);
   bool ok = d == DIR_SELL ? trade.Sell(lots, S, 0, stop, tp, cm) : trade.Buy(lots, S, 0, stop, tp, cm);
   if(!ok) { Say("ERROR", StringFormat("orden rechazada: %d %s", trade.ResultRetcode(), trade.ResultRetcodeDescription())); return; }
   double fill = trade.ResultPrice() > 0 ? trade.ResultPrice() : px;
   SetGV("entries", GV("entries") + 1);
   SetGV("stop0", stop); SetGV("risk0", MathAbs(fill - stop)); SetGV("entry0", fill); SetGV("t0", (double)TimeTradeServer());
   SetGV("swept", 0); SetGV("ext", d == DIR_SELL ? 0 : 1e12);    // una reentrada necesita un barrido nuevo
   Say("ENTRADA", StringFormat("%s %.2f lotes en %.2f | stop %.2f (%.1f pips) | objetivo %.2f (%.1f pips, %.2fR) | riesgo $%.2f | mecha %.2f",
       d == DIR_SELL ? "venta" : "compra", lots, fill, stop, Pips(MathAbs(fill - stop)), tp, Pips(MathAbs(tp - fill)), rr, lots * MathAbs(fill - stop) * MoneyPerPrice(S), ext));
}

//=============================================================== gestión
void Manage()
{
   ulong tk; if(MyPositions(tk) == 0 || !PositionSelectByTicket(tk)) return;
   int d = (int)Direction;
   double sl = PositionGetDouble(POSITION_SL), tp = PositionGetDouble(POSITION_TP), e = PositionGetDouble(POSITION_PRICE_OPEN);
   double stop0 = GV("stop0", sl), risk0 = GV("risk0", MathAbs(e - sl));
   double cur = d == DIR_SELL ? SymbolInfoDouble(S, SYMBOL_ASK) : SymbolInfoDouble(S, SYMBOL_BID);
   // stop bloqueado: nunca más lejos que el original; sin stop no se queda
   if(LockStop && (sl == 0 || (d == DIR_SELL && sl > stop0 + _Point) || (d == DIR_BUY && sl < stop0 - _Point)))
   {
      if(trade.PositionModify(tk, stop0, tp)) Say("STOP DEVUELTO", StringFormat("alguien movió el stop a %.2f; vuelve a %.2f", sl, stop0));
      return;
   }
   // breakeven opcional
   if(BreakevenAtR > 0 && risk0 > 0 && d * (e - cur) >= BreakevenAtR * risk0 && ((d == DIR_SELL && sl > e) || (d == DIR_BUY && sl < e)))
      if(trade.PositionModify(tk, NormalizeDouble(e, (int)SymbolInfoInteger(S, SYMBOL_DIGITS)), tp)) { SetGV("stop0", e); Say("BREAKEVEN", StringFormat("stop a %.2f en +%.1fR", e, BreakevenAtR)); }
   // salida por tiempo
   datetime t0 = (datetime)GV("t0", (double)PositionGetInteger(POSITION_TIME));
   if(Mode == MODE_CC_M1 && MaxHoldDays > 0 && TimeTradeServer() - t0 > MaxHoldDays * 86400)
   {
      double pnl = PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
      if(trade.PositionClose(tk)) Say("SALIDA TIEMPO", StringFormat("%d días; %.1f pips; $%.2f", MaxHoldDays, Pips(d * (e - cur)), pnl));
   }
}

//=============================================================== guardián de las operaciones manuales
void GuardManualTrades()
{
   if(!GuardManual) return;
   datetime now = TimeTradeServer();
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(!PositionSelectByTicket(t)) continue;
      if(PositionGetString(POSITION_SYMBOL) != S || PositionGetInteger(POSITION_MAGIC) == Magic) continue;
      string k = "warn_" + (string)t;
      if(GV(k) > 0) continue;
      long type = PositionGetInteger(POSITION_TYPE);
      double e = PositionGetDouble(POSITION_PRICE_OPEN), sl = PositionGetDouble(POSITION_SL);
      datetime ot = (datetime)PositionGetInteger(POSITION_TIME);
      string why = "";
      if(type == POSITION_TYPE_SELL && e < Eq()) why += StringFormat("venta en la mitad barata (%.2f < equilibrio %.2f); ", e, Eq());
      if(type == POSITION_TYPE_BUY  && e > Eq()) why += StringFormat("compra en la mitad cara (%.2f > equilibrio %.2f); ", e, Eq());
      if(sl == 0) why += "sin stop; ";
      if(type == POSITION_TYPE_SELL && sl > 0 && sl <= RangeHigh) why += StringFormat("stop %.2f dentro del rango (HH %.2f): ahí está la liquidez; ", sl, RangeHigh);
      if(type == POSITION_TYPE_BUY  && sl > 0 && sl >= RangeLow)  why += StringFormat("stop %.2f dentro del rango (LL %.2f): ahí está la liquidez; ", sl, RangeLow);
      if(newsSrv > 0 && ot >= newsSrv - BlockBeforeMin * 60 && ot < waitEndSrv) why += "abierta antes de que termine la mecha de la noticia; ";
      if(why == "") { SetGV(k, 1); continue; }
      SetGV(k, 1);
      string msg = StringFormat("ticket %I64u: %s", t, why);
      Say("REGLA ROTA", msg);
      Alert("CC-M1 ", PlanName, ": operación manual rompe la regla - ", why);
      if(CloseManualViolations && trade.PositionClose(t)) Say("MANUAL CERRADA", msg);
   }
}

//=============================================================== CC-AMD
bool RangeNY(datetime nyFrom, datetime nyTo, double &hi, double &lo)
{
   MqlRates r[];
   int n = CopyRates(S, PERIOD_M15, NYToServer(nyFrom), NYToServer(nyTo) - 1, r);
   if(n < 4) return false;
   hi = -DBL_MAX; lo = DBL_MAX;
   for(int i = 0; i < n; i++) { hi = MathMax(hi, r[i].high); lo = MathMin(lo, r[i].low); }
   return true;
}
int BiasW()
{
   double c[]; ArraySetAsSeries(c, true);
   if(CopyClose(S, PERIOD_W1, 1, 4, c) < 4) return 0;
   double m = (c[0] + c[1] + c[2] + c[3]) / 4.0;
   return c[0] > m ? 1 : c[0] < m ? -1 : 0;
}
int BiasD()
{
   double c[]; ArraySetAsSeries(c, true);
   if(CopyClose(S, PERIOD_D1, 1, 20, c) < 20) return 0;
   double m = 0; for(int i = 0; i < 20; i++) m += c[i]; m /= 20.0;
   return c[0] > m ? 1 : c[0] < m ? -1 : 0;
}
bool IsGold() { string u = S; StringToUpper(u); return StringFind(u, "XAU") == 0 || StringFind(u, "GOLD") == 0; }
// --- freno: caída del saldo desde su máximo, en %. Un retiro o depósito mueve también el máximo (no cuenta como caída)
double CaidaPct(const double &v[], const bool &mov[], int n)
{
   double b = 0, pk = 0;
   for(int i = 0; i < n; i++) { b += v[i]; if(mov[i]) pk += v[i]; pk = MathMax(pk, b); }
   return pk > 0 ? 100.0 * (pk - b) / pk : 0;
}
// --- fin del freno
double RiesgoAMD()
{
   if(AMDFrenoPct <= 0 || AMDFrenoRiskPct >= AMDRiskPct) return AMDRiskPct;
   if(!HistorySelect(0, TimeCurrent() + 86400)) return AMDFrenoRiskPct;      // sin historial: lo prudente
   int n = HistoryDealsTotal(); double v[]; bool mov[];
   ArrayResize(v, n); ArrayResize(mov, n);
   for(int i = 0; i < n; i++)
   {
      ulong d = HistoryDealGetTicket(i);
      long tipo = HistoryDealGetInteger(d, DEAL_TYPE);
      v[i] = HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_COMMISSION) + HistoryDealGetDouble(d, DEAL_FEE);
      mov[i] = tipo == DEAL_TYPE_BALANCE || tipo == DEAL_TYPE_CREDIT;
   }
   double c = CaidaPct(v, mov, n);
   if(c < AMDFrenoPct) return AMDRiskPct;
   Print("FRENO: la cuenta va ", DoubleToString(c, 2), " % bajo su maximo; riesgo ", DoubleToString(AMDFrenoRiskPct, 2), " %");
   return AMDFrenoRiskPct;
}
void AMDLogic()
{
   datetime ny = ServerToNY(TimeTradeServer());
   MqlDateTime t; TimeToStruct(ny, t);
   ulong tk; int open = MyPositions(tk);
   int mins = t.hour * 60 + t.min;
   if(open > 0)
   {
      if(mins >= 16 * 60 && PositionSelectByTicket(tk))
      {
         double e = PositionGetDouble(POSITION_PRICE_OPEN), pnl = PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
         long type = PositionGetInteger(POSITION_TYPE);
         double cur = type == POSITION_TYPE_BUY ? SymbolInfoDouble(S, SYMBOL_BID) : SymbolInfoDouble(S, SYMBOL_ASK);
         if(trade.PositionClose(tk)) Say("AMD CIERRE 16:00", StringFormat("%.1f pips; $%.2f", Pips((type == POSITION_TYPE_BUY ? 1 : -1) * (cur - e)), pnl));
      }
      estado = "CC-AMD: operación abierta; cierra a las 16:00 NY si no toca stop u objetivo.";
      return;
   }
   if(t.day_of_week == 0 || t.day_of_week == 6) { estado = "CC-AMD: fin de semana."; return; }
   int hoy = t.year * 10000 + t.mon * 100 + t.day;
   if((int)GV("amdDay") == hoy) { estado = "CC-AMD: hoy ya se evaluó. Mañana a las 09:30 NY."; return; }
   if(mins < 9 * 60 + 30) { estado = "CC-AMD: esperando las 09:30 NY (Asia y Londres se están formando)."; return; }
   if(mins >= 9 * 60 + 45) { SetGV("amdDay", hoy); estado = "CC-AMD: pasó la ventana de las 09:30; mañana."; return; }
   SetGV("amdDay", hoy);
   MqlDateTime d0 = t; d0.hour = 0; d0.min = 0; d0.sec = 0;
   datetime medianoche = StructToTime(d0);
   double ah, al, lh, ll;
   if(!RangeNY(medianoche - 4 * 3600, medianoche, ah, al) || !RangeNY(medianoche + 2 * 3600, medianoche + 5 * 3600, lh, ll))
   { Say("AMD SIN DATOS", "faltan velas M15 de Asia o Londres"); return; }
   bool arriba = lh > ah, abajo = ll < al;
   if(arriba == abajo) { Say("AMD SIN JUGADA", StringFormat("Londres %s Asia (Asia %.2f-%.2f, Londres %.2f-%.2f)", arriba ? "tomó ambos lados de" : "se quedó dentro de", al, ah, ll, lh)); return; }
   int dir = arriba ? 1 : -1;
   MqlTick q; if(!SymbolInfoTick(S, q)) return;
   double e = dir == 1 ? q.ask : q.bid;
   if(e > al && e < ah) { Say("AMD SIN JUGADA", StringFormat("Londres tomó el %s de Asia pero a las 09:30 el precio %.2f volvió dentro (manipulación: sin ventaja probada)", arriba ? "alto" : "bajo", e)); return; }
   if((dir == 1 && e < ah) || (dir == -1 && e > al)) { Say("AMD SIN JUGADA", "el precio cruzó al otro lado de Asia"); return; }
   if(AMDUseBias)
   {
      int bw = BiasW(), bd = BiasD();
      if(bw != dir || bd != dir) { Say("AMD SIN JUGADA", StringFormat("contra el sesgo (semanal %d, diario %d, jugada %d)", bw, bd, dir)); return; }
   }
   if(IsGold() && AccountInfoDouble(ACCOUNT_BALANCE) < AMDGoldMinBalance) { Say("AMD SIN JUGADA", StringFormat("oro solo con la cuenta >= $%.0f", AMDGoldMinBalance)); return; }
   int dg = (int)SymbolInfoInteger(S, SYMBOL_DIGITS);
   double stop = NormalizeDouble((ah + al) / 2.0, dg);
   double dist = MathAbs(e - stop);
   double sp = SymbolInfoInteger(S, SYMBOL_SPREAD) * SymbolInfoDouble(S, SYMBOL_POINT);
   if(dist <= 2 * sp) { Say("AMD SIN JUGADA", "stop demasiado cerca del precio"); return; }
   double tp = NormalizeDouble(e + dir * AMDTargetR * dist, dg);
   double riesgo = RiesgoAMD(), lots = LotsFor(S, AccountInfoDouble(ACCOUNT_BALANCE) * riesgo / 100.0, dist);
   if(lots <= 0) { Say("AMD SIN JUGADA", StringFormat("0.01 lote arriesga más de %.2f %% (stop %.1f pips)", riesgo, Pips(dist))); return; }
   trade.SetExpertMagicNumber(Magic); trade.SetDeviationInPoints(30);
   bool ok = dir == 1 ? trade.Buy(lots, S, 0, stop, tp, "CC-AMD") : trade.Sell(lots, S, 0, stop, tp, "CC-AMD");
   if(!ok) { Say("ERROR", StringFormat("orden rechazada: %d %s", trade.ResultRetcode(), trade.ResultRetcodeDescription())); return; }
   double fill = trade.ResultPrice() > 0 ? trade.ResultPrice() : e;
   SetGV("stop0", stop); SetGV("risk0", MathAbs(fill - stop)); SetGV("entry0", fill); SetGV("t0", (double)TimeTradeServer());
   Say("AMD ENTRADA", StringFormat("%s %.2f lotes en %.2f | Asia %.2f-%.2f | Londres tomó el %s | stop %.2f (%.1f pips) | objetivo %.2f (%.1f pips) | riesgo $%.2f",
       dir == 1 ? "compra" : "venta", lots, fill, al, ah, arriba ? "alto" : "bajo", stop, Pips(MathAbs(fill - stop)), tp, Pips(MathAbs(tp - fill)), lots * MathAbs(fill - stop) * MoneyPerPrice(S)));
}


//=============================================================== Origen (Mode=2)
// Velas H4 propias desde H1, alineadas como la prueba: 18, 22, 02, 06, 10, 14 h NY.
struct Bar4 { datetime t; double o, h, l, c; };   // t = inicio en hora NY
int BuildH4(Bar4 &b[], int nH1)
{
   MqlRates r[];
   int n = CopyRates(S, PERIOD_H1, 0, nH1, r);
   ArrayResize(b, 0);
   if(n < 50) return 0;
   datetime nowNY = ServerToNY(TimeTradeServer());
   long cur = -1; int k = -1;
   for(int i = 0; i < n; i++)
   {
      datetime ny = ServerToNY(r[i].time);
      long key = ((long)ny + 6 * 3600) / (4 * 3600);
      if(key != cur)
      {
         cur = key; k++; ArrayResize(b, k + 1);
         b[k].t = (datetime)(key * 4 * 3600 - 6 * 3600);
         b[k].o = r[i].open; b[k].h = r[i].high; b[k].l = r[i].low; b[k].c = r[i].close;
      }
      else { b[k].h = MathMax(b[k].h, r[i].high); b[k].l = MathMin(b[k].l, r[i].low); b[k].c = r[i].close; }
   }
   int m = k + 1;
   if(m > 0 && nowNY < b[m - 1].t + 4 * 3600) m--;          // la vela en curso no cuenta
   ArrayResize(b, m);
   return m;
}
// Equilibrio de la semana anterior a la semana que contiene tNY (semana = domingo 18:00 a viernes 18:00 NY)
double PrevWeekEQ(datetime tNY)
{
   long sh = (long)tNY + 6 * 3600;                           // domingo 18:00 -> lunes 00:00
   MqlDateTime d; TimeToStruct((datetime)sh, d);
   int dow = d.day_of_week == 0 ? 7 : d.day_of_week;         // lunes = 1
   long lunes = sh - (sh % 86400) - (dow - 1) * 86400L;
   datetime ws = (datetime)(lunes - 6 * 3600);               // domingo 18:00 NY
   MqlRates r[];
   int n = CopyRates(S, PERIOD_H1, NYToServer(ws - 7 * 86400), NYToServer(ws) - 1, r);
   if(n < 20) return 0;
   double hi = -DBL_MAX, lo = DBL_MAX;
   for(int i = 0; i < n; i++) { hi = MathMax(hi, r[i].high); lo = MathMin(lo, r[i].low); }
   return (hi + lo) / 2.0;
}
// ATR diario como la prueba: promedio del rango (alto - bajo) de los 14 días de trading anteriores (día = 18:00 a 18:00 NY)
double ATRTrading()
{
   MqlRates r[];
   int n = CopyRates(S, PERIOD_H1, 0, 24 * 25, r);
   if(n < 24 * 15) return 0;
   datetime nowNY = ServerToNY(TimeTradeServer());
   long hoy = ((long)nowNY + 6 * 3600) / 86400;
   double hs[], ls[]; long ks[]; int m = 0;
   for(int i = 0; i < n; i++)
   {
      long key = ((long)ServerToNY(r[i].time) + 6 * 3600) / 86400;
      if(key >= hoy) continue;
      MqlDateTime d; TimeToStruct((datetime)(key * 86400), d);
      if(d.day_of_week == 0 || d.day_of_week == 6) continue;
      if(m == 0 || ks[m - 1] != key)
      { m++; ArrayResize(hs, m); ArrayResize(ls, m); ArrayResize(ks, m); ks[m - 1] = key; hs[m - 1] = r[i].high; ls[m - 1] = r[i].low; }
      else { hs[m - 1] = MathMax(hs[m - 1], r[i].high); ls[m - 1] = MathMin(ls[m - 1], r[i].low); }
   }
   if(m < 14) return 0;
   double s = 0; for(int i = m - 14; i < m; i++) s += hs[i] - ls[i];
   return s / 14.0;
}
struct Zona { string tipo; double lo, hi; datetime tav; };   // tav = hora NY en que la zona existe
int ZonasCompra(Bar4 &b[], int n, Zona &z[])
{
   ArrayResize(z, 0); int k = 0;
   bool sh[], sl[]; ArrayResize(sh, n); ArrayResize(sl, n);
   for(int i = 0; i < n; i++) { sh[i] = false; sl[i] = false; }
   for(int i = 2; i < n - 2; i++)
   {
      sh[i] = b[i].h > MathMax(b[i - 2].h, b[i - 1].h) && b[i].h >= MathMax(b[i + 1].h, b[i + 2].h);
      sl[i] = b[i].l < MathMin(b[i - 2].l, b[i - 1].l) && b[i].l <= MathMin(b[i + 1].l, b[i + 2].l);
   }
   for(int i = 2; i < n - 2; i++)
      if(sl[i])
      {
         double rng = b[i].h - b[i].l, cuerpo = MathMin(b[i].o, b[i].c);
         if(rng > 0 && cuerpo - b[i].l >= 0.5 * rng)
         { ArrayResize(z, k + 1); z[k].tipo = "RB"; z[k].lo = b[i].l; z[k].hi = cuerpo; z[k].tav = b[i + 2].t + 4 * 3600; k++; }
      }
   bool hay = false; double ult = 0;
   for(int i = 3; i < n; i++)
   {
      if(sh[i - 2]) { hay = true; ult = b[i - 2].h; }
      datetime tav = b[i].t + 4 * 3600;
      if(hay && b[i].c > ult)
      {
         for(int j = i - 1; j > MathMax(i - 6, 0); j--)
            if(b[j].c < b[j].o) { ArrayResize(z, k + 1); z[k].tipo = "OB"; z[k].lo = b[j].l; z[k].hi = b[j].o; z[k].tav = tav; k++; break; }
         hay = false;
      }
      if(b[i - 2].h < b[i].l) { ArrayResize(z, k + 1); z[k].tipo = "FVG"; z[k].lo = b[i - 2].h; z[k].hi = b[i].l; z[k].tav = tav; k++; }
   }
   return k;
}
// cierre H4 de la vela que termina en tav (precio cuando la zona aparece)
double CloseAt(Bar4 &b[], int n, datetime tav)
{
   for(int i = n - 1; i >= 0; i--) if(b[i].t + 4 * 3600 == tav) return b[i].c;
   return 0;
}
string ZonaId(Zona &z) { return StringFormat("OR %s %I64d", z.tipo, (long)z.tav); }
bool TieneOrdenOPos(string id, ulong &ord)
{
   ord = 0;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong t = OrderGetTicket(i);
      if(OrderSelect(t) && OrderGetInteger(ORDER_MAGIC) == Magic && OrderGetString(ORDER_SYMBOL) == S && OrderGetString(ORDER_COMMENT) == id) { ord = t; return true; }
   }
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(PositionSelectByTicket(t) && PositionGetInteger(POSITION_MAGIC) == Magic && PositionGetString(POSITION_SYMBOL) == S && PositionGetString(POSITION_COMMENT) == id) return true;
   }
   return false;
}
int PendientesOrigen()
{
   int n = 0;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong t = OrderGetTicket(i);
      if(OrderSelect(t) && OrderGetInteger(ORDER_MAGIC) == Magic && OrderGetString(ORDER_SYMBOL) == S) n++;
   }
   return n;
}
void BorrarPendientes(string motivo)
{
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong t = OrderGetTicket(i);
      if(!OrderSelect(t) || OrderGetInteger(ORDER_MAGIC) != Magic || OrderGetString(ORDER_SYMBOL) != S) continue;
      string c = OrderGetString(ORDER_COMMENT);
      if(trade.OrderDelete(t)) Say("ORIGEN BORRADA", c + ": " + motivo);
   }
}
datetime lastOrigenBar = 0;
void OrigenLogic()
{
   ulong tk; int abiertas = MyPositions(tk);
   // 1) salida por tiempo de las compras abiertas
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(!PositionSelectByTicket(t) || PositionGetInteger(POSITION_MAGIC) != Magic || PositionGetString(POSITION_SYMBOL) != S) continue;
      if(TimeTradeServer() - (datetime)PositionGetInteger(POSITION_TIME) > OrigenDays * 86400)
      {
         double e = PositionGetDouble(POSITION_PRICE_OPEN), pnl = PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
         if(trade.PositionClose(t)) Say("ORIGEN SALIDA TIEMPO", StringFormat("%d días; %.1f pips; $%.2f", OrigenDays, Pips(SymbolInfoDouble(S, SYMBOL_BID) - e), pnl));
      }
      else if(PositionGetDouble(POSITION_SL) == 0 && LockStop)
         Say("ORIGEN SIN STOP", "la compra no tiene stop; revisa");
   }
   abiertas = MyPositions(tk);
   if(abiertas >= OrigenMaxOpen) { if(PendientesOrigen() > 0) BorrarPendientes("máximo de compras abiertas"); estado = StringFormat("Origen: %d compras abiertas (máximo %d).", abiertas, OrigenMaxOpen); return; }
   // 2) reglas de la cuenta
   if(OrigenOnlyGold && !IsGold()) { estado = "Origen: solo en oro (OrigenOnlyGold=true)."; return; }
   if(AccountInfoDouble(ACCOUNT_BALANCE) < OrigenMinBalance) { if(PendientesOrigen() > 0) BorrarPendientes("saldo bajo"); estado = StringFormat("Origen: saldo menor a $%.0f; no opera oro.", OrigenMinBalance); return; }
   // 3) se recalcula al cerrar cada vela M15
   datetime bar = iTime(S, PERIOD_M15, 0);
   if(bar == lastOrigenBar) return;
   lastOrigenBar = bar;
   Bar4 b[]; int n = BuildH4(b, 24 * 60);
   if(n < 40) { estado = "Origen: faltan velas H1."; return; }
   double atr = ATRTrading();
   if(atr <= 0) { estado = "Origen: falta el ATR diario."; return; }
   double tp = -DBL_MAX; for(int i = n - 20; i < n; i++) tp = MathMax(tp, b[i].h);
   Zona z[]; int nz = ZonasCompra(b, n, z);
   datetime nowNY = ServerToNY(TimeTradeServer());
   int dg = (int)SymbolInfoInteger(S, SYMBOL_DIGITS);
   int vivas = 0, puestas = 0;
   string resumen = "";
   for(int i = 0; i < nz; i++)
   {
      if(z[i].tav > nowNY || nowNY - z[i].tav >= OrigenDays * 86400) continue;
      string id = ZonaId(z[i]);
      ulong ord; bool mia = TieneOrdenOPos(id, ord);
      double top = NormalizeDouble(z[i].hi, dg);
      // el precio debe estar arriba de la zona cuando aparece
      double c0 = CloseAt(b, n, z[i].tav);
      if(c0 <= top) continue;
      // discount: mitad de la zona bajo el equilibrio de la semana anterior
      double eq = PrevWeekEQ(z[i].tav);
      if(eq <= 0 || (z[i].lo + z[i].hi) / 2.0 >= eq) continue;
      // ¿ya la tocó desde que existe? (primer toque solamente)
      MqlRates r[];
      int nr = CopyRates(S, PERIOD_M15, NYToServer(z[i].tav), TimeTradeServer(), r);
      bool tocada = false;
      for(int q = 0; q < nr; q++) if(r[q].low <= top) { tocada = true; break; }
      if(tocada && !mia) continue;                           // ya pasó su primer toque
      if(tocada && mia && ord == 0) continue;                // ya es una compra abierta
      vivas++;
      double stop = NormalizeDouble(z[i].lo - OrigenStopATR * atr, dg);
      double risk = top - stop;
      double rr = risk > 0 ? (tp - top) / risk : 0;
      if(rr < OrigenMinRR)
      {
         if(ord > 0 && trade.OrderDelete(ord)) Say("ORIGEN BORRADA", StringFormat("%s: objetivo %.2f da %.2fR (< %.1fR)", id, tp, rr, OrigenMinRR));
         resumen += StringFormat("\n  %s %.2f-%.2f: objetivo %.2f = %.1fR, no alcanza %.1fR", z[i].tipo, z[i].lo, z[i].hi, tp, rr, OrigenMinRR);
         continue;
      }
      double tpN = NormalizeDouble(tp, dg);
      double ask = SymbolInfoDouble(S, SYMBOL_ASK);
      if(ord > 0)
      {
         if(OrderSelect(ord) && (MathAbs(OrderGetDouble(ORDER_TP) - tpN) > _Point || MathAbs(OrderGetDouble(ORDER_SL) - stop) > _Point))
            if(trade.OrderModify(ord, top, stop, tpN, (ENUM_ORDER_TYPE_TIME)OrderGetInteger(ORDER_TYPE_TIME), (datetime)OrderGetInteger(ORDER_TIME_EXPIRATION)))
               Say("ORIGEN AJUSTE", StringFormat("%s: stop %.2f, objetivo %.2f (%.1f pips, %.1fR)", id, stop, tpN, Pips(tpN - top), rr));
         puestas++;
         resumen += StringFormat("\n  %s %.2f-%.2f: compra limitada %.2f, stop %.2f (%.0f pips), objetivo %.2f (%.0f pips, %.1fR)", z[i].tipo, z[i].lo, z[i].hi, top, stop, Pips(risk), tpN, Pips(tpN - top), rr);
         continue;
      }
      if(ask <= top) continue;                               // el precio ya está dentro: la prueba entra en el borde, no después
      if(abiertas + puestas >= OrigenMaxOpen) { resumen += StringFormat("\n  %s %.2f-%.2f: en espera (máximo de órdenes)", z[i].tipo, z[i].lo, z[i].hi); continue; }
      double lots = LotsFor(S, AccountInfoDouble(ACCOUNT_BALANCE) * OrigenRiskPct / 100.0, risk);
      if(lots <= 0) { Say("ORIGEN SIN JUGADA", StringFormat("%s: 0.01 lote arriesga más de %.2f %% (stop %.0f pips)", id, OrigenRiskPct, Pips(risk))); continue; }
      trade.SetExpertMagicNumber(Magic); trade.SetDeviationInPoints(30);
      datetime vence = NYToServer(z[i].tav + OrigenDays * 86400);
      if(trade.BuyLimit(lots, top, S, stop, tpN, ORDER_TIME_SPECIFIED, vence, id))
      {
         puestas++;
         Say("ORIGEN ORDEN", StringFormat("%s: compra limitada %.2f lotes en %.2f | zona %.2f-%.2f | stop %.2f (%.0f pips) | objetivo %.2f (%.0f pips, %.1fR) | riesgo $%.2f | vence %s",
             id, lots, top, z[i].lo, z[i].hi, stop, Pips(risk), tpN, Pips(tpN - top), rr, lots * risk * MoneyPerPrice(S), TimeToString(vence, TIME_DATE | TIME_MINUTES)));
      }
      else if(trade.ResultRetcode() == TRADE_RETCODE_INVALID_EXPIRATION && trade.BuyLimit(lots, top, S, stop, tpN, ORDER_TIME_GTC, 0, id))
      {
         puestas++;
         Say("ORIGEN ORDEN", StringFormat("%s: compra limitada (sin vencimiento del broker; el EA la borra a los %d días) %.2f lotes en %.2f | stop %.2f | objetivo %.2f", id, OrigenDays, lots, top, stop, tpN));
      }
      else Say("ERROR", StringFormat("orden rechazada: %d %s", trade.ResultRetcode(), trade.ResultRetcodeDescription()));
   }
   // 4) borrar órdenes de zonas vencidas (si el broker no admite vencimiento)
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong t = OrderGetTicket(i);
      if(!OrderSelect(t) || OrderGetInteger(ORDER_MAGIC) != Magic || OrderGetString(ORDER_SYMBOL) != S) continue;
      string c = OrderGetString(ORDER_COMMENT); string p[];
      if(StringSplit(c, ' ', p) == 3 && nowNY - (datetime)StringToInteger(p[2]) >= OrigenDays * 86400)
         if(trade.OrderDelete(t)) Say("ORIGEN VENCIDA", c);
   }
   estado = StringFormat("Origen: %d compras abiertas, %d zonas vivas, %d órdenes. Objetivo (alto 20 velas H4) %.2f. ATR %.2f.%s",
                         abiertas, vivas, PendientesOrigen(), tp, atr, resumen);
}


//=============================================================== BSL (Mode=3)
bool IsBTC() { string u = S; StringToUpper(u); return StringFind(u, "BTC") == 0; }
bool YaOperado(string id)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(PositionSelectByTicket(t) && PositionGetInteger(POSITION_MAGIC) == Magic && PositionGetString(POSITION_COMMENT) == id) return true;
   }
   if(!HistorySelect(TimeTradeServer() - 15 * 86400, TimeTradeServer() + 60)) return false;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
   {
      ulong t = HistoryDealGetTicket(i);
      if(HistoryDealGetInteger(t, DEAL_MAGIC) == Magic && HistoryDealGetString(t, DEAL_COMMENT) == id) return true;
   }
   return false;
}
bool FinDeSemanaNY(datetime ny, int &mins)
{
   MqlDateTime t; TimeToStruct(ny, t); mins = t.hour * 60 + t.min;
   if(t.day_of_week == 6) return true;
   if(t.day_of_week == 5 && mins >= 16 * 60) return true;
   if(t.day_of_week == 0 && mins < 18 * 60) return true;
   return false;
}
datetime lastBSLBar = 0;
void BSLLogic()
{
   datetime nowNY = ServerToNY(TimeTradeServer());
   int mins; bool finde = FinDeSemanaNY(nowNY, mins);
   MqlDateTime tn; TimeToStruct(nowNY, tn);
   // 1) cierres: 24 h, o viernes 16:45 NY
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(!PositionSelectByTicket(t) || PositionGetInteger(POSITION_MAGIC) != Magic || PositionGetString(POSITION_SYMBOL) != S) continue;
      bool porTiempo = TimeTradeServer() - (datetime)PositionGetInteger(POSITION_TIME) >= BSLMaxHours * 3600;
      bool viernes = BSLNoWeekend && tn.day_of_week == 5 && mins >= 16 * 60 + 45;
      if(porTiempo || viernes)
      {
         double e = PositionGetDouble(POSITION_PRICE_OPEN), pnl = PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
         if(trade.PositionClose(t)) Say(porTiempo ? "BSL SALIDA 24H" : "BSL CIERRE VIERNES", StringFormat("%.1f pips; $%.2f", Pips(e - SymbolInfoDouble(S, SYMBOL_ASK)), pnl));
      }
   }
   ulong tk; int abiertas = MyPositions(tk);
   if(BSLOnlyBTC && !IsBTC()) { estado = "BSL: solo en BTC (BSLOnlyBTC=true)."; return; }
   datetime bar = iTime(S, PERIOD_M15, 0);
   if(bar == lastBSLBar) return;
   lastBSLBar = bar;
   Bar4 b[]; int n = BuildH4(b, 24 * 40);
   if(n < 30) { estado = "BSL: faltan velas H1."; return; }
   // velas M15 cerradas de los últimos 6 días (hora NY)
   MqlRates r[];
   int nr = CopyRates(S, PERIOD_M15, 1, 4 * 24 * 7, r);
   if(nr < 100) { estado = "BSL: faltan velas M15."; return; }
   datetime tny[]; ArrayResize(tny, nr);
   for(int q = 0; q < nr; q++) tny[q] = ServerToNY(r[q].time);
   int dg = (int)SymbolInfoInteger(S, SYMBOL_DIGITS);
   string resumen = ""; int vivos = 0;
   for(int i = 2; i < n - 2; i++)
   {
      bool sh = b[i].h > MathMax(b[i - 2].h, b[i - 1].h) && b[i].h >= MathMax(b[i + 1].h, b[i + 2].h);
      if(!sh) continue;
      double nivel = b[i].h;
      datetime tav = b[i + 2].t + 4 * 3600;
      if(nowNY - tav >= 5 * 86400 || tav > nowNY) continue;
      if(b[i + 2].c >= nivel) continue;                          // el precio debe estar debajo cuando el alto aparece
      // primer toque desde tav
      int j = -1;
      for(int q = 0; q < nr; q++) if(tny[q] >= tav && r[q].high >= nivel) { j = q; break; }
      if(j < 0) { vivos++; resumen += StringFormat("\n  alto %.2f (desde %s NY): esperando el barrido", nivel, TimeToString(tav, TIME_DATE | TIME_MINUTES)); continue; }
      if(j < 8) continue;
      double eq = PrevWeekEQ(tny[j]);
      if(eq <= 0 || nivel <= eq) continue;                       // solo premium
      string id = StringFormat("BSL %I64d", (long)tav);
      if(YaOperado(id)) continue;
      double ref = DBL_MAX; for(int q = j - 8; q < j; q++) ref = MathMin(ref, r[q].low);
      int ultima = nr - 1;                                       // última vela M15 cerrada
      if(ultima > j + 7) continue;                               // ventana de 2 h pasada
      // ¿alguna vela desde el toque ya cerró bajo ref antes de la última? Entonces la entrada era entonces (ya pasó)
      bool antes = false;
      for(int q = j; q < ultima; q++) if(r[q].close < ref) { antes = true; break; }
      if(antes) continue;
      vivos++;
      if(r[ultima].close >= ref) { resumen += StringFormat("\n  alto %.2f barrido; esperando MSS: cierre M15 bajo %.2f (hasta %s NY)", nivel, ref, TimeToString(tny[j] + 2 * 3600, TIME_DATE | TIME_MINUTES)); continue; }
      // MSS en la última vela cerrada: vender
      if(BSLNoWeekend && finde) { Say("BSL SIN JUGADA", id + ": fin de semana (regla GFT)"); continue; }
      if(abiertas > 0) { Say("BSL SIN JUGADA", id + ": ya hay una venta abierta"); continue; }
      double stop = -DBL_MAX; for(int q = j; q <= ultima; q++) stop = MathMax(stop, r[q].high);
      double bid = SymbolInfoDouble(S, SYMBOL_BID);
      double risk = stop - bid;
      if(risk <= 0) { Say("BSL SIN JUGADA", id + ": el precio ya está sobre el stop"); continue; }
      stop = NormalizeDouble(stop, dg);
      double tp = NormalizeDouble(bid - BSLTargetR * risk, dg);
      double lots = LotsFor(S, AccountInfoDouble(ACCOUNT_BALANCE) * BSLRiskPct / 100.0, risk);
      if(lots <= 0) { Say("BSL SIN JUGADA", StringFormat("%s: 0.01 lote arriesga más de %.2f %% (stop %.0f pips)", id, BSLRiskPct, Pips(risk))); continue; }
      trade.SetExpertMagicNumber(Magic); trade.SetDeviationInPoints(300);
      if(!trade.Sell(lots, S, 0, stop, tp, id)) { Say("ERROR", StringFormat("orden rechazada: %d %s", trade.ResultRetcode(), trade.ResultRetcodeDescription())); continue; }
      double fill = trade.ResultPrice() > 0 ? trade.ResultPrice() : bid;
      abiertas++;
      Say("BSL ENTRADA", StringFormat("venta %.2f lotes en %.2f | alto H4 barrido %.2f (equilibrio sem. anterior %.2f) | MSS: cierre %.2f bajo %.2f | stop %.2f (%.0f pips) | objetivo %.2f (%.0f pips) | riesgo $%.2f",
          lots, fill, nivel, eq, r[ultima].close, ref, stop, Pips(stop - fill), tp, Pips(fill - tp), lots * (stop - fill) * MoneyPerPrice(S)));
   }
   estado = StringFormat("BSL: %d ventas abiertas, %d altos vigilados.%s", abiertas, vivos, resumen);
}

//=============================================================== panel
void Panel()
{
   if(!ShowPanel) return;
   if(Mode == MODE_BSL)
   {
      Comment(StringFormat("BSL (BTC)  |  %s  |  riesgo %.2f %%  |  objetivo %.1fR  |  cierre %d h  |  fin de semana: %s\nEstado: %s\nPaciencia: el EA vende solo si el alto H4 en premium se barre y llega el MSS en M15 en 2 h.",
              S, BSLRiskPct, BSLTargetR, BSLMaxHours, BSLNoWeekend ? "no opera" : "opera", estado));
      return;
   }
   if(Mode == MODE_ORIGEN)
   {
      Comment(StringFormat("ORIGEN (oro)  |  %s  |  riesgo %.2f %%  |  mínimo %.1fR  |  máximo %d compras  |  %d días\nEstado: %s\nPaciencia: el EA pone compras limitadas en el borde alto de la zona; sin venta de vuelta.",
              S, OrigenRiskPct, OrigenMinRR, OrigenMaxOpen, OrigenDays, estado));
      return;
   }
   if(Mode == MODE_CC_AMD)
   {
      Comment(StringFormat("CC-AMD  |  %s  |  riesgo %.2f %%  |  objetivo %.1fR  |  sesgo W+D: %s\nSesgo semanal %d   diario %d\nEstado: %s\nPaciencia: el EA entra solo a las 09:30 NY y cierra a las 16:00.",
              S, AMDRiskPct, AMDTargetR, AMDUseBias ? "sí" : "no", BiasW(), BiasD(), estado));
      return;
   }
   string t = StringFormat("CC-M1 Asistente  |  %s  |  %s %s\n", PlanName, Direction == DIR_SELL ? "VENTA" : "COMPRA", S);
   t += StringFormat("HH %.2f   Equilibrio %.2f   LL %.2f%s\n", RangeHigh, Eq(), RangeLow, OBOrigin > 0 ? StringFormat("   OB origen %.2f", OBOrigin) : "");
   t += StringFormat("Riesgo %.2f %%   Objetivo %s   Entradas %d/%d\n", RiskPct, TakeProfit > 0 ? DoubleToString(TakeProfit, 2) : DoubleToString(TargetR, 1) + "R", (int)GV("entries"), MaxEntries);
   if(newsSrv > 0) t += StringFormat("Noticia %s NY   Fin de la espera %s (servidor)\n", NewsTimeNY, TimeToString(waitEndSrv, TIME_DATE | TIME_MINUTES));
   t += "Estado: " + estado + "\n";
   t += "Paciencia: el EA entra solo. No muevas el stop.";
   Comment(t);
}

//=============================================================== eventos
int OnInit()
{
   if(!CuetoOK()) return INIT_PARAMETERS_INCORRECT;
   S = _Symbol;
   string u = S; StringToUpper(u);
   if(StringFind(u, "XAU") == 0 || StringFind(u, "GOLD") == 0) PIPSZ = 0.1;
   else if(StringFind(u, "XAG") == 0 || StringFind(u, "SILVER") == 0) PIPSZ = 0.01;
   else if(StringFind(u, "BTC") == 0) PIPSZ = 1.0;
   else PIPSZ = 0.1;
   gvp = StringFormat("CCM1_%I64d_", Magic);
   string why;
   if(Mode == MODE_CC_M1 && !InputsOK(why)) { Alert("CC-M1 Asistente: ", why); return INIT_PARAMETERS_INCORRECT; }
   if(ResetPlan)
   {
      string ks[] = {"swept", "ext", "entries", "cancelled", "lastBar", "stop0", "risk0", "entry0", "t0", "warnHalf", "amdDay"};
      for(int i = 0; i < ArraySize(ks); i++) GlobalVariableDel(gvp + ks[i]);
   }
   if(NewsTimeNY != "")
   {
      datetime ny = StringToTime(NewsTimeNY);
      if(ny <= 0) { Alert("CC-M1 Asistente: NewsTimeNY con formato AAAA.MM.DD HH:MM"); return INIT_PARAMETERS_INCORRECT; }
      newsSrv = NYToServer(ny);
      if(WaitMode == WAIT_NEXT_DAY_17NY)
      {
         MqlDateTime t; TimeToStruct(ny + 86400, t);
         if(t.day_of_week == 6) TimeToStruct(ny + 3 * 86400, t);       // viernes -> lunes
         else if(t.day_of_week == 0) TimeToStruct(ny + 2 * 86400, t);
         t.hour = 17; t.min = 0; t.sec = 0;
         waitEndSrv = NYToServer(StructToTime(t));
      }
      else waitEndSrv = newsSrv + WaitMinutes * 60;
   }
   Say("INICIO", StringFormat("%s HH %.2f LL %.2f eq %.2f OB %.2f TP %.2f riesgo %.2f%% noticia '%s' (servidor %s, espera hasta %s)",
       Direction == DIR_SELL ? "venta" : "compra", RangeHigh, RangeLow, Eq(), OBOrigin, TakeProfit, RiskPct, NewsTimeNY,
       newsSrv > 0 ? TimeToString(newsSrv, TIME_DATE | TIME_MINUTES) : "-", waitEndSrv > 0 ? TimeToString(waitEndSrv, TIME_DATE | TIME_MINUTES) : "-"));
   EventSetTimer(MQLInfoInteger(MQL_TESTER) ? 60 : 5);              // v1.22: en el Probador, 1 revisión por minuto
   return INIT_SUCCEEDED;
}
void OnDeinit(const int r) { EventKillTimer(); Comment(""); Log("FIN", StringFormat("razón %d", r)); }
void OnTick() {}
void OnTimer()
{
   estado = "";
   if(Mode == MODE_CC_M1 || Mode == MODE_CC_AMD) Manage();
   if(Mode == MODE_BSL) BSLLogic();
   else if(Mode == MODE_ORIGEN) OrigenLogic();
   else if(Mode == MODE_CC_AMD) AMDLogic();
   else { GuardManualTrades(); Evaluate(); }
   if(!MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_VISUAL_MODE)) Panel();
}
//+------------------------------------------------------------------+

//=============================================================== CUETO_BOTS: control del gráfico y resumen de la prueba
string Motivo() { return ""; }
bool CuetoOK()
{
   string u = _Symbol; string p[]; StringToUpper(u); bool ok = false;
   int k = StringSplit("XAUUSD,GOLD", ',', p);
   for(int i = 0; i < k; i++) if(StringFind(u, p[i]) == 0) ok = true;
   if(!ok) { string m = "GFT_ORO: grafico equivocado (" + _Symbol + "). Este bot solo va en XAUUSD,GOLD."; Print("CUETO - ERROR: ", m); Alert(m); return false; }
   if(MQLInfoInteger(MQL_TESTER))
   {
      Print("CUETO - INICIO GFT_ORO (paquete 7) en ", _Symbol, "; deposito ", DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE), 2), "; apalancamiento 1:", AccountInfoInteger(ACCOUNT_LEVERAGE),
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
            pips += pp; if(net[j] > 0) w++; if(pct < peor) peor = pct; if(pct < -1.5 * 0.6) mal++;
            Print("CUETO - OP ", TimeToString(ti[j]), " ", dir[j] == 1 ? "compra" : "venta", " ", vol[j], " lotes de ", px[j], " a ", HistoryDealGetDouble(d, DEAL_PRICE), " = ", DoubleToString(pp, 0), " pips; $", DoubleToString(net[j], 2), " (", DoubleToString(pct, 2), " % del saldo)");
         }
      }
      bal += r;
   }
   Print("CUETO - RESUMEN GFT_ORO: ", n, " operaciones; ganadoras ", n > 0 ? DoubleToString(100.0 * w / n, 0) : "0", " %; saldo final ", DoubleToString(bal, 2), "; peor caida ", DoubleToString(TesterStatistics(STAT_EQUITY_DDREL_PERCENT), 1),
         " %; peor operacion ", DoubleToString(peor, 2), " % del saldo (normal hasta -0.6 %)");
   string mo = Motivo(); if(mo != "") Print("CUETO - DETALLE: ", mo);
   if(n == 0) Print("CUETO - VEREDICTO: 0 OPERACIONES. La linea DETALLE dice por que. Mandame estas lineas.");
   else Print("CUETO - VEREDICTO: ", mal == 0 ? "lotes correctos" : "HAY " + IntegerToString(mal) + " OPERACIONES QUE PERDIERON MAS DE LO PREVISTO: revisar datos o lote");
   return bal;
}
