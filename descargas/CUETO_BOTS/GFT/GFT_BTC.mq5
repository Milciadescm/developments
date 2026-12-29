//+------------------------------------------------------------------+
//|  Cueto & Co. - GFT_BTC: valores ya puestos, no necesita preset. Grafico: BTCUSD
//|  Cueto & Co. - MEZCLA: Bot 24 h V2 + BSL BTC en un solo EA.       |
//|  Dos perfiles (13 dic 2026, fibfvg/balance.py y mezcla2500.py):   |
//|   GFT $100K : Bot 24 h 0.6 % + BSL 0.3 % (flotante <= 0.9 %).     |
//|   Real $2,500: Bot 24 h 1 % + BSL 1.5 % del saldo actual,         |
//|                stop duro 10 % (Billetera 2). Hipotético: ~+21 %/año. |
//|  BSL (Magic+30): barrido de un alto fractal H4 (velas 18-22-02-  |
//|   06-10-14 NY) en premium (sobre el equilibrio de la semana      |
//|   anterior) + cierre M15 bajo el mínimo de las 8 velas previas    |
//|   al barrido en 2 h -> venta, stop en el alto desde el barrido,   |
//|   objetivo 2R, cierre a las 24 h (y viernes 16:00 NY).            |
//|  --- motor original del Bot 24 h V2 ---                          |
//|  Drop on ONE chart. Trades BTC, S&P 500 and Nasdaq 100 from it.  |
//|                                                                  |
//|  Direction : monthly + weekly ranges agree (premium/discount).   |
//|  Setup A   : daily chart - 20-day breakout leg >= 1.5 ATR with a |
//|              fair value gap; limit at the 0.705 Fibonacci level; |
//|              stop at the leg origin; take profit +1R.            |
//|  Setup B   : same pattern on the 4-hour chart; no target.        |
//|  Exit      : every trade closed 24 h after the fill or at the    |
//|              Friday 16:00 New York close, whichever is first.    |
//|  Guard     : drawdown + open stop-risk kept under MaxLoss-1%     |
//|              (6% firm line -> 5%); trades shrink near the line.  |
//|  Score     : the bot keeps its OWN virtual account (StartBalance |
//|              + its own closed and open P&L, by magic number), so |
//|              it can share a demo account with the Hold bot.      |
//|  Log       : MQL5\Files\FibFVG_Prop24V2_<account>.csv            |
//|  V2 (26 nov 2026): entradas solo 08:00-18:00 hora de Nueva York  |
//|     (fuera de horario la orden se estaciona); freno opcional     |
//|     para cuentas reales: riesgo a la mitad tras N pérdidas       |
//|     seguidas y riesgo mínimo si el saldo cae X % desde su máximo. |
//|  v3.12 (26 dic 2026): si el lote pasa del máximo por orden del  |
//|     broker (IC: 250 en USTEC/US500), se parte en varias órdenes  |
//|     iguales con el mismo stop y objetivo. Riesgo total igual.     |
//|  v3.13 (26 dic 2026): Probador rapido (1 revision por minuto),    |
//|     lote limitado al 90 % del margen libre, avisos claros en el   |
//|     Journal y BSL partido que ya no se repite en el mismo nivel.  |
//+------------------------------------------------------------------+
#property copyright "Cueto & Co."
#property version   "3.15"
#property strict
#include <Trade/Trade.mqh>
CTrade trade;

input string RiskProfile       = "GFT-BTC";   // label in the log: Normal (Exness) or Aggressive (Vantage)
input double RiskPct           = 0.25;        // % of StartBalance per trade: Normal 0.5, Aggressive 0.75
input double StartBalance      = 100000;     // the virtual account this bot trades and is judged on
input double MaxLossPct        = 6;          // firm max loss
input bool   TrailingMaxLoss   = true;       // FundedNext Instant: trailing, stops rising once it reaches the start balance
input double GuardBufferPct    = 1;          // bot line = MaxLoss - buffer (5% of start)
input double DailyLossPct      = 3;          // firm daily loss limit (0 = none)
input double MaxOpenRiskPct    = 1;          // floating-loss limit of all open trades (0 = none). Goat Funded Instant Premium: 1
input bool   TrailOnEquity     = true;      // true = the trailing line follows the equity peak (Goat Funded "intraday trailing")
input string SymbolsToTrade    = "CHART";     // AUTO or your broker's names, e.g. BTCUSDm,US500m,USTECm
input bool   UseDailySetups    = false;       // setup A
input bool   UseH4Setups       = false;       // setup B
input int    MaxHoldHours      = 24;         // prop rule
input int    FridayCloseHourNY = 16;         // flat before the weekend (New York time)
input int    KeepAliveDays     = 0;         // FundedNext 60-day inactivity rule: tiny open/close trade after this many idle days (0 = off)
input bool   WriteLog          = true;
input bool   ShowPanel         = true;
input long   Magic             = 7714902;    // A = Magic, B = Magic + 1
input bool   CompoundOnBalance = false;      // real money: risk is a % of the CURRENT account balance (deposits and profits count)
input bool   MinLotIfBelow     = false;      // small accounts: open at the broker minimum lot when the % size is smaller...
input double MaxRiskPctAtMinLot = 6;         // ...but only if that minimum lot risks at most this % of the balance
input int    EntryFromHourNY   = 8;          // entradas solo desde esta hora de Nueva York (0 y 24 = todo el día)
input int    EntryToHourNY     = 18;         // ...hasta esta hora (sin incluir). GFT 26 nov 2026: 8 a 18 (pasó los 4 controles)
input int    MaxOpenTrades     = 0;          // TOPE DURO: operaciones abiertas a la vez en TODOS los mercados juntos (1 = una sola)
input bool   TesterServerNYplus7 = true;     // Probador de Estrategias: la hora del servidor = Nueva York + 7 h (la mayoria de brokers)
input int    BrakeAfterLosses  = 0;          // cuenta real: tras esta cantidad de pérdidas seguidas, riesgo x BrakeFactor (0 = apagado; GFT: 0)
input double BrakeFactor       = 0.5;        // ...multiplicador del riesgo durante el freno
input double DDBrakePct        = 0;          // cuenta real: si el saldo cae este % desde su máximo, riesgo = DDBrakeRiskPct (0 = apagado)
input double DDBrakeRiskPct    = 0.8;          // ...riesgo % durante esa caída
input bool   B24OnBTC          = false;      // v3.11 (16 dic 2026): el Bot 24 h NO opera BTC (2018-2026: -0.16R); BTC queda solo para el BSL
input bool   UseBSL            = true;       // MEZCLA: activar BSL BTC (barrido del alto H4 en premium + MSS M15)
input double BSLRiskPct        = 0.25;        // MEZCLA: % de riesgo por venta BSL (GFT 0.3; Real $2,500: 1.5)
input double BSLTargetR        = 2.0;        // MEZCLA: objetivo BSL en R (probado 2R)
input bool   BSLNoWeekend      = true;       // MEZCLA: sin entradas BSL del viernes 16:00 al domingo 18:00 NY (GFT true; real false)
input int    MaxSplitOrders    = 20;         // v3.12: si el lote pasa del máximo por orden, se parte en hasta N órdenes (1 = sin partir)

#define MAXS 6
const string BOT = "Mezcla";
const double OTE = 0.705;
const int    BRK = 20;

string   Sym[MAXS]; int Fam[MAXS]; int NS = 0;       // family 2 BTC, 3 S&P 500, 4 Nasdaq 100
datetime lastD1[MAXS], lastH4[MAXS];
double   startBal = 0, closedPnL = 0;
datetime t0 = 0;
bool     halted = false;
int      lastDayKey = 0;
// órdenes "estacionadas" fuera del horario de entrada: se vuelven a poner al abrir el horario
#define MAXP 20
string pSym[MAXP]; long pMg[MAXP]; int pDir[MAXP]; double pEntry[MAXP], pSl[MAXP], pTp[MAXP], pLots[MAXP]; datetime pExp[MAXP]; string pCm[MAXP]; int NP = 0;
bool guardOk = true;

string GV(string k) { return "FFP24_" + IntegerToString(Magic) + "_" + k; }
bool   Ours(long mg) { return mg == Magic || mg == Magic + 1 || mg == Magic + 9 || mg == Magic + 30; }
string SetupName(long mg) { return mg == Magic ? "A-daily" : mg == Magic + 9 ? "keep-alive" : mg == Magic + 30 ? "BSL-btc" : "B-4h"; }

//=============================================================== market data helpers
double H(string s, ENUM_TIMEFRAMES tf, int i) { return iHigh(s, tf, i); }
double L(string s, ENUM_TIMEFRAMES tf, int i) { return iLow(s, tf, i); }
double C(string s, ENUM_TIMEFRAMES tf, int i) { return iClose(s, tf, i); }
double HH(string s, ENUM_TIMEFRAMES tf, int from, int n) { int i = iHighest(s, tf, MODE_HIGH, n, from); return i < 0 ? 0 : H(s, tf, i); }
double LL(string s, ENUM_TIMEFRAMES tf, int from, int n) { int i = iLowest(s, tf, MODE_LOW, n, from); return i < 0 ? 0 : L(s, tf, i); }
double ATRw(string s, ENUM_TIMEFRAMES tf, int len, int shift)
{
   double a = 0; bool init = false;
   for(int k = shift + len * 5; k >= shift; k--)
   {
      double c1 = C(s, tf, k + 1); if(c1 <= 0) continue;
      double tr = MathMax(H(s, tf, k), c1) - MathMin(L(s, tf, k), c1);
      if(!init) { a = tr; init = true; } else a += (tr - a) / len;
   }
   return a;
}
int Bias(string s, ENUM_TIMEFRAMES tf, int look)
{
   double hi = HH(s, tf, 1, look), lo = LL(s, tf, 1, look), c = C(s, tf, 1);
   if(hi <= 0 || lo <= 0 || c <= 0) return 0;
   double mid = (hi + lo) / 2;
   return c > mid ? 1 : c < mid ? -1 : 0;
}
double Norm(string s, double p) { return NormalizeDouble(p, (int)SymbolInfoInteger(s, SYMBOL_DIGITS)); }
double MoneyPerPrice(string s)            // $ por 1.0 de precio y lote: por valor del tick y por OrderCalcProfit; manda el mayor (nunca un lote de más)
{
   double tv = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_VALUE_LOSS), ts = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_SIZE);
   if(tv <= 0) tv = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_VALUE);
   double a = ts > 0 ? tv / ts : 0, px = SymbolInfoDouble(s, SYMBOL_ASK), b = 0;
   if(px > 0 && OrderCalcProfit(ORDER_TYPE_BUY, s, 1.0, px, px * 0.99, b)) b = MathAbs(b) / (px * 0.01); else b = 0;
   return MathMax(a, b);
}
// v3.14: pérdida real de 1 lote hasta el stop. Se calcula de dos formas (valor del tick y OrderCalcProfit) y manda la mayor
string avisoTick = "|";
double LossPerLot(string s, double dist)
{
   double ts = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_SIZE), a = ts > 0 ? dist * SymbolInfoDouble(s, SYMBOL_TRADE_TICK_VALUE) / ts : 0, px = SymbolInfoDouble(s, SYMBOL_ASK), b = 0;
   if(px <= dist || !OrderCalcProfit(ORDER_TYPE_BUY, s, 1.0, px, px - dist, b)) return dist * MoneyPerPrice(s);
   b = MathAbs(b);
   if(a > 0 && b > 0 && MathAbs(a / b - 1) > 0.05 && StringFind(avisoTick, "|" + s + "|") < 0)
   { avisoTick += s + "|"; Print("ULTIMATE C - AVISO VALOR DEL TICK en ", s, ": por tick ", a, " y por contrato ", b, " por lote. Se usa el mayor."); }
   return MathMax(a, b);
}
// v3.14: no se abre nada con datos rotos (huecos o precio que no cuadra con las últimas velas)
string avisoDatos = "";
bool DataOK(string s)
{
   datetime now = TimeTradeServer(); datetime h[]; double bid = SymbolInfoDouble(s, SYMBOL_BID), c = iClose(s, PERIOD_M15, 1);
   int n = CopyTime(s, PERIOD_H1, now - 10 * 86400, now, h);
   bool ok = bid > 0 && c > 0 && MathAbs(bid / c - 1) <= 0.10 && n >= 60;
   if(!ok)
   {
      string k = s + TimeToString(now, TIME_DATE);
      if(k != avisoDatos) { avisoDatos = k; Print("ULTIMATE C - DATOS MALOS en ", s, ": precio ", bid, ", cierre M15 anterior ", c, ", velas H1 en 10 dias ", n, ". No se abre la operacion."); }
      Log("SKIP", s, StringFormat("reason=bad data; bid=%.2f; prev_m15_close=%.2f; h1_bars_10d=%d", bid, c, n));
   }
   return ok;
}
double LotsFor(string s, double riskMoney, double dist)
{
   double lpl = LossPerLot(s, dist), step = SymbolInfoDouble(s, SYMBOL_VOLUME_STEP), vmin = SymbolInfoDouble(s, SYMBOL_VOLUME_MIN), vmax = SymbolInfoDouble(s, SYMBOL_VOLUME_MAX);
   if(lpl <= 0 || dist <= 0 || step <= 0 || riskMoney <= 0) return 0;
   double lots = MathFloor(riskMoney / lpl / step) * step;
   if(lots < vmin)
   {
      double base = CompoundOnBalance ? AccountInfoDouble(ACCOUNT_BALANCE) : startBal;
      if(!MinLotIfBelow || vmin * lpl > MaxRiskPctAtMinLot / 100.0 * base) return 0;   // never oversize past the cap
      lots = vmin;
   }
   double cap = vmax * MathMax(1, MaxSplitOrders), vlim = SymbolInfoDouble(s, SYMBOL_VOLUME_LIMIT);
   if(vlim > 0) cap = MathMin(cap, vlim);
   if(lots > cap) { Log("CAP", s, StringFormat("lots %.2f above the broker limit; capped at %.2f (max per order %.2f x %d, volume limit %.2f)", lots, cap, vmax, MaxSplitOrders, vlim)); lots = MathFloor(cap / step) * step; }
   return NormalizeDouble(lots, 2);
}
// v3.13: el margen de la operación no pasa del 90 % del margen libre (evita "not enough money")
double FitMargin(string s, int dir, double lots)
{
   double px = SymbolInfoDouble(s, dir == 1 ? SYMBOL_ASK : SYMBOL_BID), vmin = SymbolInfoDouble(s, SYMBOL_VOLUME_MIN), step = SymbolInfoDouble(s, SYMBOL_VOLUME_STEP), m = 0;
   if(px <= 0 || step <= 0 || vmin <= 0) return lots;
   if(!OrderCalcMargin(dir == 1 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, s, vmin, px, m) || m <= 0) return lots;
   double top = 0.9 * AccountInfoDouble(ACCOUNT_MARGIN_FREE) / m * vmin;
   if(lots <= top) return lots;
   double fit = MathFloor(top / step) * step;
   if(fit < vmin) fit = 0;
   Log("MARGIN", s, StringFormat("lots %.2f need more than 90%% of the free margin; sent %.2f (leverage 1:%d)", lots, fit, (int)AccountInfoInteger(ACCOUNT_LEVERAGE)));
   return NormalizeDouble(fit, 2);
}
// v3.12: envía la operación en varias órdenes si el lote pasa del máximo por orden del broker. Devuelve true si salió al menos una.
bool SendSplit(string s, int dir, bool limit, double lots, double entry, double sl, double tp, string cm)
{
   if(!DataOK(s)) return false;
   lots = FitMargin(s, dir, lots);
   if(lots <= 0) return false;
   double vmax = SymbolInfoDouble(s, SYMBOL_VOLUME_MAX), step = SymbolInfoDouble(s, SYMBOL_VOLUME_STEP);
   if(vmax <= 0 || step <= 0) vmax = lots;
   int n = (int)MathCeil(lots / vmax - 1e-9); if(n < 1) n = 1;
   double piece = MathFloor(lots / n / step) * step, sent = 0; int okN = 0;
   for(int q = 0; q < n; q++)
   {
      double v = NormalizeDouble(q == n - 1 ? lots - sent : piece, 2);
      if(v < SymbolInfoDouble(s, SYMBOL_VOLUME_MIN)) break;
      string c = n > 1 ? StringFormat("%s %d/%d", cm, q + 1, n) : cm;
      bool ok;
      if(!limit) ok = dir == 1 ? trade.Buy(v, s, 0, Norm(s, sl), tp > 0 ? Norm(s, tp) : 0, c) : trade.Sell(v, s, 0, Norm(s, sl), tp > 0 ? Norm(s, tp) : 0, c);
      else       ok = dir == 1 ? trade.BuyLimit(v, Norm(s, entry), s, Norm(s, sl), tp > 0 ? Norm(s, tp) : 0, ORDER_TIME_GTC, 0, c)
                               : trade.SellLimit(v, Norm(s, entry), s, Norm(s, sl), tp > 0 ? Norm(s, tp) : 0, ORDER_TIME_GTC, 0, c);
      if(ok) { okN++; sent += v; }
      else { Log("ERROR", s, StringFormat("piece %d/%d (%.2f lots) rejected: %d %s", q + 1, n, v, trade.ResultRetcode(), trade.ResultRetcodeDescription())); break; }
   }
   if(n > 1) Log("SPLIT", s, StringFormat("%.2f lots sent as %d of %d orders (max %.2f per order)", sent, okN, n, vmax));
   return okN > 0;
}
bool MarketOpen(string s)
{
   if(!MQLInfoInteger(MQL_TESTER)) if(!TerminalInfoInteger(TERMINAL_CONNECTED) || !TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || !MQLInfoInteger(MQL_TRADE_ALLOWED)) return false;
   long mode = SymbolInfoInteger(s, SYMBOL_TRADE_MODE);
   if(mode == SYMBOL_TRADE_MODE_DISABLED || mode == SYMBOL_TRADE_MODE_CLOSEONLY) return false;
   datetime now = TimeTradeServer();
   if(now - (datetime)SymbolInfoInteger(s, SYMBOL_TIME) > 600) return false;
   MqlDateTime t; TimeToStruct(now, t);
   int sec = t.hour * 3600 + t.min * 60 + t.sec;
   datetime from, to;
   for(int i = 0; i < 10; i++)
   {
      if(!SymbolInfoSessionTrade(s, (ENUM_DAY_OF_WEEK)t.day_of_week, i, from, to)) break;
      int f = (int)((long)from % 86400), e = (int)((long)to % 86400);
      if(e == 0) e = 86400;
      if(sec >= f && sec < e) return true;
   }
   return false;
}

//=============================================================== New York time
datetime NthSunday(int year, int mon, int n)
{
   MqlDateTime t; t.year = year; t.mon = mon; t.day = 1; t.hour = 0; t.min = 0; t.sec = 0;
   datetime d = StructToTime(t); TimeToStruct(d, t);
   return d + ((7 - t.day_of_week) % 7 + 7 * (n - 1)) * 86400;
}
int NYOffset(datetime gmt)
{
   MqlDateTime t; TimeToStruct(gmt, t);
   datetime ds = NthSunday(t.year, 3, 2) + 7 * 3600, de = NthSunday(t.year, 11, 1) + 6 * 3600;
   return (gmt >= ds && gmt < de) ? -4 : -5;
}
int ServerOffset()
{
   if(MQLInfoInteger(MQL_TESTER) && TesterServerNYplus7)                 // en el probador TimeGMT() = hora del servidor
   { datetime sv = TimeTradeServer(); return (7 + NYOffset(sv - 2 * 3600)) * 3600; }
   return (int)(MathRound((double)(TimeTradeServer() - TimeGMT()) / 900.0) * 900);
}
// the first Friday 16:00 New York after a server time, returned as server time
datetime FridayCloseAfter(datetime server)
{
   int so = ServerOffset();
   datetime g = server - so; int off = NYOffset(g);
   datetime ny = g + off * 3600;
   MqlDateTime t; TimeToStruct(ny, t);
   datetime day0 = ny - (t.hour * 3600 + t.min * 60 + t.sec);
   datetime fri = day0 + ((5 - t.day_of_week + 7) % 7) * 86400 + FridayCloseHourNY * 3600;
   if(fri <= ny) fri += 7 * 86400;
   return fri - off * 3600 + so;
}

bool InEntryWindow()
{
   if(EntryFromHourNY <= 0 && EntryToHourNY >= 24) return true;
   datetime g = TimeTradeServer() - ServerOffset(); MqlDateTime t; TimeToStruct(g + NYOffset(g) * 3600, t);
   return t.hour >= EntryFromHourNY && t.hour < EntryToHourNY;
}

//=============================================================== symbols
bool Match(string name, string pat) { string u = name; StringToUpper(u); return StringFind(u, pat) == 0; }
int FamilyOf(string n)
{
   string p2[] = {"BTCUSD"};
   string p3[] = {"US500", "SPX500", "SP500", "USA500", "US.500"};
   string p4[] = {"NAS100", "USTEC", "US100", "NDX100", "USTECH"};
   for(int i = 0; i < ArraySize(p2); i++) if(Match(n, p2[i])) return 2;
   for(int i = 0; i < ArraySize(p3); i++) if(Match(n, p3[i])) return 3;
   for(int i = 0; i < ArraySize(p4); i++) if(Match(n, p4[i])) return 4;
   return -1;
}
void AddSym(string n)
{
   int f = FamilyOf(n); if(f < 0 || NS >= MAXS) { if(SymbolsToTrade != "AUTO") Print("Prop24 V2: ", n, " no es BTC, S&P 500 ni Nasdaq 100 (nombre no reconocido)"); return; }
   for(int i = 0; i < NS; i++) if(Fam[i] == f) return;                  // one symbol per market
   if(!SymbolSelect(n, true)) { if(SymbolsToTrade != "AUTO") Print("Prop24 V2: el simbolo ", n, " no existe en este broker"); return; }
   if(SymbolInfoInteger(n, SYMBOL_TRADE_MODE) == SYMBOL_TRADE_MODE_DISABLED) { Print("Prop24 V2: ", n, " existe pero el broker NO permite operarlo (Trade: Disabled)"); return; }
   Sym[NS] = n; Fam[NS] = f; lastD1[NS] = 0; lastH4[NS] = 0; NS++;
}
void ResolveSymbols()
{
   NS = 0;
   if(SymbolsToTrade == "CHART") { AddSym(_Symbol); return; }              // solo el mercado del gráfico
   if(SymbolsToTrade != "AUTO")
   {
      string parts[]; int k = StringSplit(SymbolsToTrade, ',', parts);
      for(int i = 0; i < k; i++) { StringTrimLeft(parts[i]); StringTrimRight(parts[i]); AddSym(parts[i]); }
      return;
   }
   AddSym(_Symbol);
   for(int i = 0; i < SymbolsTotal(true) && NS < 3; i++) AddSym(SymbolName(i, true));     // Market Watch first
   for(int i = 0; i < SymbolsTotal(false) && NS < 3; i++) AddSym(SymbolName(i, false));
}

//=============================================================== the bot's own (virtual) account
void CalcClosed()
{
   if(!HistorySelect(t0, TimeCurrent() + 86400)) return;
   double s = 0;
   for(int i = 0; i < HistoryDealsTotal(); i++)
   {
      ulong d = HistoryDealGetTicket(i);
      if(!Ours(HistoryDealGetInteger(d, DEAL_MAGIC))) continue;
      s += HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_COMMISSION);
   }
   closedPnL = s;
}
double Floating()
{
   double s = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i); if(!PositionSelectByTicket(tk)) continue;
      if(!Ours(PositionGetInteger(POSITION_MAGIC))) continue;
      s += PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
   }
   return s;
}
double VBal() { return startBal + closedPnL; }
double VEq()  { return VBal() + Floating(); }
double Peak() { return GlobalVariableCheck(GV("peak")) ? GlobalVariableGet(GV("peak")) : startBal; }
double OpenRisk()
{
   double tot = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i); if(!PositionSelectByTicket(tk)) continue;
      if(!Ours(PositionGetInteger(POSITION_MAGIC))) continue;
      string s = PositionGetString(POSITION_SYMBOL);
      double sl = PositionGetDouble(POSITION_SL), op = PositionGetDouble(POSITION_PRICE_OPEN);
      if(sl <= 0) continue;
      int d = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1;
      double dist = (op - sl) * d; if(dist <= 0) continue;
      tot += dist * MoneyPerPrice(s) * PositionGetDouble(POSITION_VOLUME);
   }
   return tot;
}
// base del riesgo: saldo actual si es compuesto, si no el saldo inicial
double RiskBase() { return CompoundOnBalance ? AccountInfoDouble(ACCOUNT_BALANCE) : startBal; }
// operaciones abiertas del bot en todos los mercados (sin la de keep-alive)
int OpenTrades()
{
   int n = 0; string seen = "|";                                           // v3.12: las piezas de una misma operación cuentan como una
   for(int i = PositionsTotal() - 1; i >= 0; i--) { ulong tk = PositionGetTicket(i); if(PositionSelectByTicket(tk)) { long m = PositionGetInteger(POSITION_MAGIC); if(Ours(m) && m != Magic + 9 && m != Magic + 30)
      { string key = PositionGetString(POSITION_SYMBOL) + "_" + IntegerToString(m) + "|"; if(StringFind(seen, "|" + key) < 0) { seen += key; n++; } } } }
   return n;
}
// riesgo % efectivo (V2): freno por racha de pérdidas y por caída desde el máximo del saldo
double EffRiskPct()
{
   double r = RiskPct;
   double bal = AccountInfoDouble(ACCOUNT_BALANCE);
   double pk = MathMax(GlobalVariableCheck(GV("bpeak")) ? GlobalVariableGet(GV("bpeak")) : bal, bal);
   GlobalVariableSet(GV("bpeak"), pk);
   if(DDBrakePct > 0 && bal < (1 - DDBrakePct / 100.0) * pk) return MathMin(r, DDBrakeRiskPct);
   if(BrakeAfterLosses > 0 && GlobalVariableGet(GV("streak")) >= BrakeAfterLosses) r *= BrakeFactor;
   return r;
}
double DDpct() { double ref = TrailingMaxLoss ? Peak() : startBal; return startBal > 0 ? (ref - VEq()) / startBal * 100 : 0; }
// the firm's loss line: static = start - MaxLoss; trailing = balance peak - MaxLoss, never above the start balance (FundedNext)
double Floor() { double f = startBal - MaxLossPct / 100.0 * startBal; if(TrailingMaxLoss) f = MathMin(Peak() - MaxLossPct / 100.0 * startBal, startBal); return f; }
double DayStart() { return GlobalVariableCheck(GV("day")) ? GlobalVariableGet(GV("day")) : VBal(); }
double Room()
{
   double room = VEq() - Floor() - GuardBufferPct / 100.0 * startBal - OpenRisk();
   if(DailyLossPct > 0) room = MathMin(room, (DailyLossPct - 0.5) / 100.0 * startBal - (DayStart() - VEq()) - OpenRisk());
   return room;
}

//=============================================================== log (CSV, one row per event)
string LogName() { return "FibFVG_" + BOT + "_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + ".csv"; }
void Log(string ev, string s, string detail)
{
   if(!WriteLog) return;
   int h = FileOpen(LogName(), FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_SHARE_READ | FILE_SHARE_WRITE, ',');
   if(h == INVALID_HANDLE) return;
   bool fresh = FileSize(h) == 0;
   FileSeek(h, 0, SEEK_END);
   string broker = AccountInfoString(ACCOUNT_COMPANY); StringReplace(broker, ",", " ");
   StringReplace(detail, ",", ";");
   if(fresh) FileWrite(h, "server_time", "utc_time", "bot", "profile", "broker", "account", "event", "symbol", "detail",
                       "v_balance", "v_equity", "v_peak", "drawdown_pct", "open_risk");
   FileWrite(h, TimeToString(TimeTradeServer(), TIME_DATE | TIME_SECONDS), TimeToString(TimeGMT(), TIME_DATE | TIME_SECONDS), BOT, RiskProfile,
             broker, IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)), ev, s, detail, DoubleToString(VBal(), 2), DoubleToString(VEq(), 2),
             DoubleToString(Peak(), 2), DoubleToString(DDpct(), 2), DoubleToString(OpenRisk(), 2));
   FileClose(h);
}
string Stats()
{
   double n = GlobalVariableGet(GV("n")), w = GlobalVariableGet(GV("w")), sr = GlobalVariableGet(GV("sr")), sw = GlobalVariableGet(GV("sw")), sl = GlobalVariableGet(GV("sl"));
   double aw = w > 0 ? sw / w : 0, al = n - w > 0 ? sl / (n - w) : 0;
   return StringFormat("closed=%.0f; win_rate=%.1f%%; avg_win_R=%.2f; avg_loss_R=%.2f; RR=%.2f; avg_R=%.3f",
                       n, n > 0 ? w / n * 100 : 0, aw, al, al < 0 ? aw / -al : 0, n > 0 ? sr / n : 0);
}

//=============================================================== orders and positions
int PosCount(string s, long mg)
{
   int n = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--) { ulong tk = PositionGetTicket(i); if(PositionSelectByTicket(tk) && PositionGetString(POSITION_SYMBOL) == s && PositionGetInteger(POSITION_MAGIC) == mg) n++; }
   return n;
}
void DeleteOrders(string s, long mg, string why)
{
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong tk = OrderGetTicket(i);
      if(OrderSelect(tk) && OrderGetString(ORDER_SYMBOL) == s && OrderGetInteger(ORDER_MAGIC) == mg)
         if(trade.OrderDelete(tk)) Log("CANCEL", s, StringFormat("setup=%s; order=%I64u; reason=%s", SetupName(mg), tk, why));
   }
}
void ClosePos(ulong tk, int code, string why)
{
   if(!PositionSelectByTicket(tk)) return;
   GlobalVariableSet(GV("why_" + IntegerToString(PositionGetInteger(POSITION_IDENTIFIER))), code);
   if(!trade.PositionClose(tk)) Log("ERROR", PositionGetString(POSITION_SYMBOL), StringFormat("close failed (%s): %d", why, trade.ResultRetcode()));
}
void CloseAll(string why)
{
   NP = 0;                                                                 // las órdenes estacionadas también se descartan
   for(int i = PositionsTotal() - 1; i >= 0; i--) { ulong tk = PositionGetTicket(i); if(PositionSelectByTicket(tk) && Ours(PositionGetInteger(POSITION_MAGIC))) ClosePos(tk, 4, why); }
   for(int k = 0; k < NS; k++) { DeleteOrders(Sym[k], Magic, why); DeleteOrders(Sym[k], Magic + 1, why); }
}

// v3.14: con el bot detenido, sigue intentando cerrar lo que quedó abierto (p. ej. el mercado estaba cerrado)
void CloseRest()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   { ulong tk = PositionGetTicket(i); if(PositionSelectByTicket(tk) && Ours(PositionGetInteger(POSITION_MAGIC)) && MarketOpen(PositionGetString(POSITION_SYMBOL))) ClosePos(tk, 4, "halted"); }
   for(int k = 0; k < NS; k++) if(OrdersTotal() > 0 && MarketOpen(Sym[k])) { DeleteOrders(Sym[k], Magic, "halted"); DeleteOrders(Sym[k], Magic + 1, "halted"); }
}

//=============================================================== guard
bool Guard()
{
   if(!MQLInfoInteger(MQL_TESTER)) CalcClosed();                         // en el probador se actualiza en cada cierre
   if(VBal() > Peak()) GlobalVariableSet(GV("peak"), VBal());
   if(TrailOnEquity && VEq() > Peak()) GlobalVariableSet(GV("peak"), VEq());
   MqlDateTime t; TimeToStruct(TimeTradeServer(), t);
   int key = t.year * 1000 + t.day_of_year;
   if(key != lastDayKey)
   {
      if(lastDayKey != 0) Log("DAY", "", Stats());
      lastDayKey = key; GlobalVariableSet(GV("day"), VEq());
   }
   if(halted) { CloseRest(); return false; }
   if(VEq() - Floor() <= 0.5 / 100.0 * startBal)
   {
      CloseAll("max-loss emergency line"); halted = true; GlobalVariableSet(GV("halt"), 1);
      Print("ULTIMATE C - STOP DURO: caida de ", DoubleToString(DDpct(), 1), " % del saldo inicial. El bot deja de operar; saldo ", DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE), 2));
      Log("HALT", "", StringFormat("drawdown %.2f%% reached the emergency line", DDpct())); return false;
   }
   if(DailyLossPct > 0 && DayStart() - VEq() >= (DailyLossPct - 0.3) / 100.0 * startBal) { CloseAll("daily emergency line"); return false; }
   return true;
}

//=============================================================== horario de entrada (órdenes estacionadas)
void Unpark(int i) { for(int j = i; j < NP - 1; j++) { pSym[j] = pSym[j + 1]; pMg[j] = pMg[j + 1]; pDir[j] = pDir[j + 1]; pEntry[j] = pEntry[j + 1]; pSl[j] = pSl[j + 1]; pTp[j] = pTp[j + 1]; pLots[j] = pLots[j + 1]; pExp[j] = pExp[j + 1]; pCm[j] = pCm[j + 1]; } NP--; }
void DropParked(string s, long mg) { for(int i = NP - 1; i >= 0; i--) if(pSym[i] == s && pMg[i] == mg) Unpark(i); }
void Park(string s, long mg, int dir, double entry, double sl, double tp, double lots, datetime exp, string cm, bool add = false)
{
   if(add) for(int i = 0; i < NP; i++) if(pSym[i] == s && pMg[i] == mg && MathAbs(pEntry[i] - entry) < 1e-9) { pLots[i] = NormalizeDouble(pLots[i] + lots, 2); return; }   // v3.12: piezas de la misma orden
   DropParked(s, mg);
   if(NP >= MAXP) return;
   pSym[NP] = s; pMg[NP] = mg; pDir[NP] = dir; pEntry[NP] = entry; pSl[NP] = sl; pTp[NP] = tp; pLots[NP] = lots; pExp[NP] = exp; pCm[NP] = cm; NP++;
   Log("PARK", s, StringFormat("setup=%s; reason=outside entry hours %d-%d NY; entry=%s; sl=%s", SetupName(mg), EntryFromHourNY, EntryToHourNY,
                               DoubleToString(entry, (int)SymbolInfoInteger(s, SYMBOL_DIGITS)), DoubleToString(sl, (int)SymbolInfoInteger(s, SYMBOL_DIGITS))));
}
// fuera del horario: las órdenes límite pendientes se quitan y se guardan
void ParkPending(string s)
{
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong tk = OrderGetTicket(i); if(!OrderSelect(tk)) continue;
      long mg = OrderGetInteger(ORDER_MAGIC);
      if(OrderGetString(ORDER_SYMBOL) != s || !Ours(mg)) continue;
      int dir = OrderGetInteger(ORDER_TYPE) == ORDER_TYPE_BUY_LIMIT ? 1 : -1;
      double e = OrderGetDouble(ORDER_PRICE_OPEN), sl = OrderGetDouble(ORDER_SL), tp = OrderGetDouble(ORDER_TP), lots = OrderGetDouble(ORDER_VOLUME_CURRENT);
      string cm = OrderGetString(ORDER_COMMENT);
      int sp = StringFind(cm, " ", 4); if(StringFind(cm, "/") > 0 && sp > 0) { int k2 = StringLen(cm) - 1; while(k2 > 0 && StringGetCharacter(cm, k2) != ' ') k2--; if(k2 > 0) cm = StringSubstr(cm, 0, k2); }   // quitar " i/n"
      datetime exp = (datetime)GlobalVariableGet(GV("exp_" + s + "_" + IntegerToString(mg)));
      if(trade.OrderDelete(tk)) Park(s, mg, dir, e, sl, tp, lots, exp, cm, true);
   }
}
// dentro del horario: volver a poner lo estacionado si sigue vigente
void ReleaseParked(string s)
{
   for(int i = NP - 1; i >= 0; i--)
   {
      if(pSym[i] != s) continue;
      string tag = SetupName(pMg[i]);
      double ask = SymbolInfoDouble(s, SYMBOL_ASK), bid = SymbolInfoDouble(s, SYMBOL_BID), px = pDir[i] == 1 ? ask : bid;
      string why = "";
      if(pExp[i] > 0 && TimeTradeServer() >= pExp[i]) why = "expired";
      else if((px - pSl[i]) * pDir[i] <= 0) why = "price went through the stop";
      else if(PosCount(s, pMg[i]) > 0) why = "a trade of this setup is already open";
      else if(MaxOpenRiskPct > 0 && pLots[i] * MathAbs(pEntry[i] - pSl[i]) * MoneyPerPrice(s) > (MaxOpenRiskPct - 0.1) / 100.0 * RiskBase() - OpenRisk()) why = "floating-loss limit";
      else if(MaxOpenTrades > 0 && OpenTrades() >= MaxOpenTrades) why = "another trade is already open (MaxOpenTrades)";
      if(why != "") { Log("CANCEL", s, StringFormat("setup=%s; parked order; reason=%s", tag, why)); Unpark(i); continue; }
      trade.SetExpertMagicNumber(pMg[i]); trade.SetTypeFillingBySymbol(s);
      bool ok; string how;
      if((px - pEntry[i]) * pDir[i] <= 0)
      { ok = SendSplit(s, pDir[i], false, pLots[i], pEntry[i], pSl[i], pTp[i], pCm[i]); how = "market"; }
      else
      {
         ok = SendSplit(s, pDir[i], true, pLots[i], pEntry[i], pSl[i], pTp[i], pCm[i]);
         how = "limit";
         if(ok) GlobalVariableSet(GV("exp_" + s + "_" + IntegerToString(pMg[i])), (double)pExp[i]);
      }
      if(ok) Log("ORDER", s, StringFormat("setup=%s; type=%s; parked order released (entry hours %d-%d NY)", tag, how, EntryFromHourNY, EntryToHourNY));
      else Log("ERROR", s, StringFormat("setup=%s; parked order rejected: %d %s", tag, trade.ResultRetcode(), trade.ResultRetcodeDescription()));
      Unpark(i);
   }
}

//=============================================================== setups A (D1) and B (H4)
void NewBar(int k, ENUM_TIMEFRAMES tf, long mg)
{
   string s = Sym[k];
   if(Fam[k] == 2 && !B24OnBTC) return;                                    // v3.11: sin Bot 24 h en BTC
   if(PosCount(s, mg) > 0) return;                                         // one trade per setup and market
   int dir = Bias(s, PERIOD_W1, 4); if(dir == 0 || dir != Bias(s, PERIOD_MN1, 6)) return;
   double N = ATRw(s, tf, 20, 2); if(N <= 0) return;
   bool brk = dir == 1 ? H(s, tf, 1) >= HH(s, tf, 2, BRK) : L(s, tf, 1) <= LL(s, tf, 2, BRK);
   if(!brk) return;
   int ext = dir == 1 ? iLowest(s, tf, MODE_LOW, BRK, 1) : iHighest(s, tf, MODE_HIGH, BRK, 1);
   if(ext < 1) return;
   double origin = dir == 1 ? L(s, tf, ext) : H(s, tf, ext), extreme = dir == 1 ? H(s, tf, 1) : L(s, tf, 1);
   double rng = MathAbs(extreme - origin);
   if(rng < 1.5 * N) return;
   bool fvg = false;
   for(int j = ext - 2; j >= 1 && !fvg; j--) fvg = dir == 1 ? L(s, tf, j) > H(s, tf, j + 2) : H(s, tf, j) < L(s, tf, j + 2);
   if(!fvg) return;
   double entry = extreme - dir * OTE * rng, sl = origin, dist = MathAbs(entry - sl);
   double ask = SymbolInfoDouble(s, SYMBOL_ASK), bid = SymbolInfoDouble(s, SYMBOL_BID);
   if(dist < 3 * (ask - bid)) return;
   double px = dir == 1 ? ask : bid;
   if((px - sl) * dir <= 0) return;                                        // already through the stop
   if(MaxOpenTrades > 0 && OpenTrades() >= MaxOpenTrades) { Log("SKIP", s, StringFormat("setup=%s; reason=%d trade(s) already open (MaxOpenTrades)", SetupName(mg), OpenTrades())); return; }
   double riskPct = EffRiskPct();
   double riskMoney = (CompoundOnBalance ? AccountInfoDouble(ACCOUNT_BALANCE) : startBal) * riskPct / 100.0, room = Room();
   if(riskPct < RiskPct) Log("BRAKE", s, StringFormat("setup=%s; risk %.2f%% instead of %.2f%% (losses in a row %.0f)", SetupName(mg), riskPct, RiskPct, GlobalVariableGet(GV("streak"))));
   if(MaxOpenRiskPct > 0)                                                  // floating-loss limit: all open stops together
   {
      double left = (MaxOpenRiskPct - 0.1) / 100.0 * RiskBase() - OpenRisk();
      if(riskMoney > left) { Log("SKIP", s, StringFormat("setup=%s; reason=floating-loss limit (open risk %.2f)", SetupName(mg), OpenRisk())); return; }
   }
   if(riskMoney > 0.5 * room) riskMoney = MathMax(0, 0.5 * room);         // shrink near the line
   double lots = LotsFor(s, riskMoney, dist);
   string tag = SetupName(mg);
   if(lots <= 0) { Log("SKIP", s, StringFormat("setup=%s; dir=%d; reason=lot below minimum or no room; room=%.2f", tag, dir, room)); return; }
   double tp = (tf == PERIOD_D1) ? entry + dir * dist : 0;
   DeleteOrders(s, mg, "replaced by a newer setup");
   DropParked(s, mg);
   if(!InEntryWindow())
   {
      Park(s, mg, dir, entry, sl, tp, lots, TimeTradeServer() + (tf == PERIOD_D1 ? 15 * 86400 : 24 * 3600),
           StringFormat("P24%s r=%.0f", mg == Magic ? "A" : "B", lots * dist * MoneyPerPrice(s)));
      return;
   }
   trade.SetExpertMagicNumber(mg);
   trade.SetTypeFillingBySymbol(s);
   string cm = StringFormat("P24%s r=%.0f", mg == Magic ? "A" : "B", lots * dist * MoneyPerPrice(s));
   bool ok;
   string how;
   if((px - entry) * dir <= 0)                                             // price already at the 0.705 level: enter now
   {
      ok = SendSplit(s, dir, false, lots, entry, sl, tp, cm);
      how = "market";
   }
   else
   {
      ok = SendSplit(s, dir, true, lots, entry, sl, tp, cm);
      how = "limit";
      datetime exp = TimeTradeServer() + (tf == PERIOD_D1 ? 15 * 86400 : 24 * 3600);
      if(ok) GlobalVariableSet(GV("exp_" + s + "_" + IntegerToString(mg)), (double)exp);
   }
   int dg = (int)SymbolInfoInteger(s, SYMBOL_DIGITS);
   if(ok) Log("ORDER", s, StringFormat("setup=%s; type=%s; dir=%s; entry=%s; sl=%s; tp=%s; lots=%.2f; risk_usd=%.2f; leg=%s-%s",
                                       tag, how, dir == 1 ? "buy" : "sell", DoubleToString(entry, dg), DoubleToString(sl, dg),
                                       tp > 0 ? DoubleToString(tp, dg) : "none", lots, lots * dist * MoneyPerPrice(s),
                                       DoubleToString(origin, dg), DoubleToString(extreme, dg)));
   else Log("ERROR", s, StringFormat("setup=%s; order rejected: %d %s", tag, trade.ResultRetcode(), trade.ResultRetcodeDescription()));
}

void Manage(int k)
{
   string s = Sym[k];
   if(!InEntryWindow()) ParkPending(s); else if(guardOk && !halted) ReleaseParked(s);
   // pending orders: expiry and price through the stop
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong tk = OrderGetTicket(i); if(!OrderSelect(tk)) continue;
      long mg = OrderGetInteger(ORDER_MAGIC);
      if(OrderGetString(ORDER_SYMBOL) != s || !Ours(mg)) continue;
      datetime exp = (datetime)GlobalVariableGet(GV("exp_" + s + "_" + IntegerToString(mg)));
      double sl = OrderGetDouble(ORDER_SL);
      bool buy = OrderGetInteger(ORDER_TYPE) == ORDER_TYPE_BUY_LIMIT;
      double px = buy ? SymbolInfoDouble(s, SYMBOL_BID) : SymbolInfoDouble(s, SYMBOL_ASK);
      string why = "";
      if(exp > 0 && TimeTradeServer() >= exp) why = "expired";
      else if(sl > 0 && (buy ? px <= sl : px >= sl)) why = "price went through the stop";
      if(why != "" && trade.OrderDelete(tk)) Log("CANCEL", s, StringFormat("setup=%s; order=%I64u; reason=%s", SetupName(mg), tk, why));
   }
   // open trades: 24 h and Friday close
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i); if(!PositionSelectByTicket(tk)) continue;
      if(PositionGetString(POSITION_SYMBOL) != s || !Ours(PositionGetInteger(POSITION_MAGIC))) continue;
      datetime ot = (datetime)PositionGetInteger(POSITION_TIME);
      if(TimeTradeServer() - ot >= MaxHoldHours * 3600) ClosePos(tk, 1, "24 hours");
      else if(TimeTradeServer() >= FridayCloseAfter(ot)) ClosePos(tk, 2, "Friday close");
   }
}

// FundedNext deactivates an account after 60 days without a trade: open and close the smallest position
void KeepAlive()
{
   if(KeepAliveDays <= 0 || NS == 0) return;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(PositionSelectByTicket(tk) && PositionGetInteger(POSITION_MAGIC) == Magic + 9 && TimeCurrent() - (datetime)PositionGetInteger(POSITION_TIME) >= 60) ClosePos(tk, 8, "keep-alive");
   }
   if(TimeCurrent() - (datetime)GlobalVariableGet(GV("last_open")) < KeepAliveDays * 86400) return;
   for(int k = 0; k < NS; k++)
   {
      string s = Sym[k]; if(!MarketOpen(s)) continue;
      trade.SetExpertMagicNumber(Magic + 9); trade.SetTypeFillingBySymbol(s);
      if(trade.Buy(SymbolInfoDouble(s, SYMBOL_VOLUME_MIN), s, 0, 0, 0, "keep-alive"))
      { GlobalVariableSet(GV("last_open"), (double)TimeCurrent()); Log("KEEPALIVE", s, StringFormat("no trade for %d days: minimum position opened, closed after 1 minute", KeepAliveDays)); }
      return;
   }
}


//=============================================================== MEZCLA: BSL BTC (Magic + 30)
bool     XTester() { return MQLInfoInteger(MQL_TESTER) && TesterServerNYplus7; }
datetime XNY(datetime srv) { if(XTester()) return srv - 7 * 3600; datetime g = srv - ServerOffset(); return g + NYOffset(g) * 3600; }
datetime XSrv(datetime ny) { if(XTester()) return ny + 7 * 3600; datetime g = ny + 5 * 3600; g = ny - NYOffset(g) * 3600; return g + ServerOffset(); }
struct XBar { datetime t; double o, h, l, c; };
int XBuildH4(string s, XBar &b[], int nH1)
{
   MqlRates r[];
   int n = CopyRates(s, PERIOD_H1, 0, nH1, r);
   ArrayResize(b, 0);
   if(n < 50) return 0;
   datetime nowNY = XNY(TimeTradeServer());
   long cur = -1; int k = -1;
   for(int i = 0; i < n; i++)
   {
      long key = ((long)XNY(r[i].time) + 6 * 3600) / (4 * 3600);
      if(key != cur)
      {
         cur = key; k++; ArrayResize(b, k + 1);
         b[k].t = (datetime)(key * 4 * 3600 - 6 * 3600);
         b[k].o = r[i].open; b[k].h = r[i].high; b[k].l = r[i].low; b[k].c = r[i].close;
      }
      else { b[k].h = MathMax(b[k].h, r[i].high); b[k].l = MathMin(b[k].l, r[i].low); b[k].c = r[i].close; }
   }
   int m = k + 1;
   if(m > 0 && nowNY < b[m - 1].t + 4 * 3600) m--;          // la vela H4 en curso no cuenta
   ArrayResize(b, m);
   return m;
}
// equilibrio (alto + bajo) / 2 de la semana anterior a la que contiene tNY (semana = domingo 18:00 a viernes 18:00 NY)
double XPrevWeekEQ(string s, datetime tNY)
{
   long sh = (long)tNY + 6 * 3600;
   MqlDateTime d; TimeToStruct((datetime)sh, d);
   int dow = d.day_of_week == 0 ? 7 : d.day_of_week;
   long lunes = sh - (sh % 86400) - (dow - 1) * 86400L;
   datetime ws = (datetime)(lunes - 6 * 3600);
   MqlRates r[];
   int n = CopyRates(s, PERIOD_H1, XSrv(ws - 7 * 86400), XSrv(ws) - 1, r);
   if(n < 20) return 0;
   double hi = -DBL_MAX, lo = DBL_MAX;
   for(int i = 0; i < n; i++) { hi = MathMax(hi, r[i].high); lo = MathMin(lo, r[i].low); }
   return (hi + lo) / 2.0;
}
bool XMismoId(string c, string id) { return c == id || StringFind(c, id + " ") == 0; }   // v3.13: la orden partida lleva " i/n"
bool XYaOperado(string id)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(PositionSelectByTicket(t) && PositionGetInteger(POSITION_MAGIC) == Magic + 30 && XMismoId(PositionGetString(POSITION_COMMENT), id)) return true;
   }
   if(!HistorySelect(TimeTradeServer() - 15 * 86400, TimeTradeServer() + 60)) return false;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
   {
      ulong t = HistoryDealGetTicket(i);
      if(HistoryDealGetInteger(t, DEAL_MAGIC) == Magic + 30 && XMismoId(HistoryDealGetString(t, DEAL_COMMENT), id)) return true;
   }
   return false;
}
datetime xLastBar = 0;
string   xEstado = "";
void BSLTick()
{
   if(!UseBSL) { xEstado = "BSL apagado"; return; }
   int kb = -1; for(int k = 0; k < NS; k++) if(Fam[k] == 2) kb = k;
   if(kb < 0) { xEstado = "BSL: no hay BTC en los mercados del bot"; return; }
   string s = Sym[kb];
   if(!MarketOpen(s)) { xEstado = "BSL: mercado cerrado"; return; }
   datetime bar = iTime(s, PERIOD_M15, 0);
   if(bar == 0 || bar == xLastBar) return;
   xLastBar = bar;
   XBar b[]; int n = XBuildH4(s, b, 24 * 40);
   if(n < 30) { xEstado = "BSL: faltan velas H1"; return; }
   MqlRates r[];
   int nr = CopyRates(s, PERIOD_M15, 1, 4 * 24 * 7, r);
   if(nr < 100) { xEstado = "BSL: faltan velas M15"; return; }
   datetime tny[]; ArrayResize(tny, nr);
   for(int q = 0; q < nr; q++) tny[q] = XNY(r[q].time);
   datetime nowNY = XNY(TimeTradeServer());
   MqlDateTime tn; TimeToStruct(nowNY, tn);
   int mins = tn.hour * 60 + tn.min;
   bool finde = tn.day_of_week == 6 || (tn.day_of_week == 5 && mins >= 16 * 60) || (tn.day_of_week == 0 && mins < 18 * 60);
   int vig = 0; string res = "";
   for(int i = 2; i < n - 2; i++)
   {
      if(!(b[i].h > MathMax(b[i - 2].h, b[i - 1].h) && b[i].h >= MathMax(b[i + 1].h, b[i + 2].h))) continue;
      double nivel = b[i].h;
      datetime tav = b[i + 2].t + 4 * 3600;
      if(tav > nowNY || nowNY - tav >= 5 * 86400) continue;
      if(b[i + 2].c >= nivel) continue;                         // el precio debe estar debajo cuando el alto aparece
      int j = -1;
      for(int q = 0; q < nr; q++) if(tny[q] >= tav && r[q].high >= nivel) { j = q; break; }
      if(j < 0) { vig++; res += StringFormat(" | alto %.0f sin barrer", nivel); continue; }
      if(j < 8) continue;
      int ult = nr - 1;
      if(ult > j + 7) continue;                                 // pasaron las 2 h
      double eq = XPrevWeekEQ(s, tny[j]);
      if(eq <= 0 || nivel <= eq) continue;                      // solo premium
      string id = StringFormat("BSL %I64d", (long)tav);
      if(XYaOperado(id)) continue;
      double ref = DBL_MAX; for(int q = j - 8; q < j; q++) ref = MathMin(ref, r[q].low);
      bool antes = false; for(int q = j; q < ult; q++) if(r[q].close < ref) { antes = true; break; }
      if(antes) continue;
      vig++;
      if(r[ult].close >= ref) { res += StringFormat(" | alto %.0f barrido, MSS bajo %.0f", nivel, ref); continue; }
      // MSS confirmado en la última vela M15 cerrada
      if(!guardOk || halted) { Log("SKIP", s, "setup=BSL-btc; reason=guard"); continue; }
      if(BSLNoWeekend && finde) { Log("SKIP", s, "setup=BSL-btc; reason=weekend (GFT)"); continue; }
      if(PosCount(s, Magic + 30) > 0) { Log("SKIP", s, "setup=BSL-btc; reason=a BSL trade is already open"); continue; }
      double stop = -DBL_MAX; for(int q = j; q <= ult; q++) stop = MathMax(stop, r[q].high);
      double bid = SymbolInfoDouble(s, SYMBOL_BID);
      double dist = stop - bid;
      if(dist <= 3 * (SymbolInfoDouble(s, SYMBOL_ASK) - bid)) { Log("SKIP", s, "setup=BSL-btc; reason=stop too close"); continue; }
      // v3.10: el freno (racha de pérdidas y caída desde el máximo) también reduce el BSL en la misma proporción
      double riskMoney = RiskBase() * BSLRiskPct / 100.0 * (RiskPct > 0 ? EffRiskPct() / RiskPct : 1.0);
      if(MaxOpenRiskPct > 0)
      {
         double left = (MaxOpenRiskPct - 0.1) / 100.0 * RiskBase() - OpenRisk();
         if(riskMoney > left) { Log("SKIP", s, StringFormat("setup=BSL-btc; reason=floating-loss limit (open risk %.2f)", OpenRisk())); continue; }
      }
      double room = Room();
      if(riskMoney > 0.5 * room) riskMoney = MathMax(0, 0.5 * room);
      double lots = LotsFor(s, riskMoney, dist);
      if(lots <= 0) { Log("SKIP", s, StringFormat("setup=BSL-btc; reason=lot below minimum or no room; room=%.2f", room)); continue; }
      double tp = bid - BSLTargetR * dist;
      trade.SetExpertMagicNumber(Magic + 30); trade.SetTypeFillingBySymbol(s);
      if(SendSplit(s, -1, false, lots, 0, stop, tp, id))
         Log("ORDER", s, StringFormat("setup=BSL-btc; type=market; dir=sell; level=%.2f; week_eq=%.2f; mss_close=%.2f<%.2f; sl=%.2f; tp=%.2f; lots=%.2f; risk_usd=%.2f; stop_pips=%.0f",
             nivel, eq, r[ult].close, ref, stop, tp, lots, lots * dist * MoneyPerPrice(s), dist));
      else Log("ERROR", s, StringFormat("setup=BSL-btc; order rejected: %d %s", trade.ResultRetcode(), trade.ResultRetcodeDescription()));
   }
   xEstado = StringFormat("BSL %s: %d altos vigilados%s", s, vig, res);
}

//=============================================================== events
int OnInit()
{
   if(!CuetoOK()) return INIT_PARAMETERS_INCORRECT;
   startBal = StartBalance > 0 ? StartBalance : AccountInfoDouble(ACCOUNT_BALANCE);
   if(!GlobalVariableCheck(GV("t0"))) GlobalVariableSet(GV("t0"), (double)TimeCurrent());
   t0 = (datetime)GlobalVariableGet(GV("t0"));
   halted = GlobalVariableCheck(GV("halt")) && GlobalVariableGet(GV("halt")) > 0;
   ResolveSymbols();
   trade.SetDeviationInPoints(100);
   CalcClosed();
   if(!GlobalVariableCheck(GV("peak"))) GlobalVariableSet(GV("peak"), startBal);
   if(!GlobalVariableCheck(GV("last_open"))) GlobalVariableSet(GV("last_open"), (double)TimeCurrent());
   if(NS == 0)
   {
      Print("ULTIMATE C - ERROR: no encuentro los simbolos '", SymbolsToTrade, "' en este broker. Revisa SymbolsToTrade.");
      if(MQLInfoInteger(MQL_TESTER)) return INIT_PARAMETERS_INCORRECT;
   }
   if(MQLInfoInteger(MQL_TESTER))
   {
      Print("ULTIMATE C - PROBADOR: deposito ", DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE), 2), "; apalancamiento 1:", AccountInfoInteger(ACCOUNT_LEVERAGE), "; riesgo ", RiskPct, " % / BSL ", BSLRiskPct, " %");
      if(AccountInfoInteger(ACCOUNT_LEVERAGE) < 30) { Print("ULTIMATE C - ERROR: APALANCAMIENTO_BAJO. Pon 1:100 o mas en el Probador."); return INIT_PARAMETERS_INCORRECT; }
      if(StartBalance > 0 && MathAbs(StartBalance / AccountInfoDouble(ACCOUNT_BALANCE) - 1) > 0.05) Print("ULTIMATE C - AVISO: StartBalance ", StartBalance, " no coincide con el deposito: el riesgo se calcula sobre StartBalance.");
   }
   EventSetTimer(MQLInfoInteger(MQL_TESTER) ? 60 : 5);
   string list = ""; for(int k = 0; k < NS; k++) list += (k ? " " : "") + Sym[k];
   Log("START", "", StringFormat("bsl=%s %.2f%% noweekend=%s; profile=%s; risk=%.2f%%; start=%.0f; symbols=%s; server_offset_h=%.1f; entry_hours_NY=%d-%d; brake=%d losses x%.2f, dd %.0f%% -> %.2f%%; max_open_trades=%d; version=3.15-mezcla", UseBSL ? "on" : "off", BSLRiskPct, BSLNoWeekend ? "yes" : "no", RiskProfile, RiskPct, startBal, list, ServerOffset() / 3600.0, EntryFromHourNY, EntryToHourNY, BrakeAfterLosses, BrakeFactor, DDBrakePct, DDBrakeRiskPct, MaxOpenTrades));
   if(NS < 3 && SymbolsToTrade == "AUTO") Print("FibFVG Prop24: only ", NS, " of 3 markets found. Set SymbolsToTrade to your broker's names.");
   return INIT_SUCCEEDED;
}
void OnDeinit(const int r) { EventKillTimer(); Comment(""); Log("STOP", "", StringFormat("reason=%d; %s", r, Stats())); }
void OnTick() {}
void OnTimer()
{
   bool ok = Guard(); guardOk = ok;
   KeepAlive();
   for(int k = 0; k < NS; k++)
   {
      if(!MarketOpen(Sym[k])) continue;
      Manage(k);
      if(!ok) continue;
      datetime d1 = iTime(Sym[k], PERIOD_D1, 0), h4 = iTime(Sym[k], PERIOD_H4, 0);
      if(d1 == 0 || h4 == 0) continue;                                     // history still loading
      if(d1 != lastD1[k]) { bool first = lastD1[k] == 0; lastD1[k] = d1; if(UseDailySetups && !first) NewBar(k, PERIOD_D1, Magic); }
      if(h4 != lastH4[k]) { bool first = lastH4[k] == 0; lastH4[k] = h4; if(UseH4Setups && !first) NewBar(k, PERIOD_H4, Magic + 1); }
   }
   BSLTick();
   if(ShowPanel && (!MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_VISUAL_MODE))) Panel();
}
void OnTradeTransaction(const MqlTradeTransaction &tr, const MqlTradeRequest &rq, const MqlTradeResult &rs)
{
   if(tr.type != TRADE_TRANSACTION_DEAL_ADD || !HistoryDealSelect(tr.deal)) return;
   long mg = HistoryDealGetInteger(tr.deal, DEAL_MAGIC); if(!Ours(mg)) return;
   string s = HistoryDealGetString(tr.deal, DEAL_SYMBOL);
   long entry = HistoryDealGetInteger(tr.deal, DEAL_ENTRY), pid = HistoryDealGetInteger(tr.deal, DEAL_POSITION_ID);
   double px = HistoryDealGetDouble(tr.deal, DEAL_PRICE), vol = HistoryDealGetDouble(tr.deal, DEAL_VOLUME);
   string id = IntegerToString(pid);
   if(entry == DEAL_ENTRY_IN)
   {
      double sl = 0, risk = 0;
      if(PositionSelectByTicket((ulong)pid)) { sl = PositionGetDouble(POSITION_SL); risk = MathAbs(px - sl) * MoneyPerPrice(s) * vol; }
      GlobalVariableSet(GV("risk_" + id), risk);
      GlobalVariableSet(GV("last_open"), (double)TimeCurrent());
      if((MaxOpenRiskPct > 0 || (MaxOpenTrades > 0 && OpenTrades() >= MaxOpenTrades)) && mg != Magic + 9 && mg != Magic + 30)   // una operacion abierta: se cancelan las demas ordenes pendientes
      {
         for(int i = OrdersTotal() - 1; i >= 0; i--)
         {
            ulong tk = OrderGetTicket(i); if(!OrderSelect(tk) || !Ours(OrderGetInteger(ORDER_MAGIC))) continue;
            string os = OrderGetString(ORDER_SYMBOL); long om = OrderGetInteger(ORDER_MAGIC);
            if(os == s && om == mg) continue;                                // v3.12: piezas de la misma operación
            if(trade.OrderDelete(tk)) Log("CANCEL", os, StringFormat("setup=%s; order=%I64u; reason=one trade at a time: another trade is open", SetupName(om), tk));
         }
         NP = 0;
      }
      if(MQLInfoInteger(MQL_TESTER)) Print("ULTIMATE C - ABRE ", s, " ", SetupName(mg), " lotes ", vol, " a ", px, " stop ", sl, " riesgo $", DoubleToString(risk, 2), " saldo ", DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE), 2),
         " contrato ", SymbolInfoDouble(s, SYMBOL_TRADE_CONTRACT_SIZE), " tick ", SymbolInfoDouble(s, SYMBOL_TRADE_TICK_SIZE), "/", SymbolInfoDouble(s, SYMBOL_TRADE_TICK_VALUE));
      Log("FILL", s, StringFormat("setup=%s; dir=%s; price=%s; lots=%.2f; sl=%s; risk_usd=%.2f; position=%s", SetupName(mg),
                                  HistoryDealGetInteger(tr.deal, DEAL_TYPE) == DEAL_TYPE_BUY ? "buy" : "sell", DoubleToString(px, (int)SymbolInfoInteger(s, SYMBOL_DIGITS)),
                                  vol, DoubleToString(sl, (int)SymbolInfoInteger(s, SYMBOL_DIGITS)), risk, id));
   }
   else if(entry == DEAL_ENTRY_OUT || entry == DEAL_ENTRY_OUT_BY)
   {
      double pnl = HistoryDealGetDouble(tr.deal, DEAL_PROFIT) + HistoryDealGetDouble(tr.deal, DEAL_SWAP) + HistoryDealGetDouble(tr.deal, DEAL_COMMISSION);
      double risk = GlobalVariableGet(GV("risk_" + id)), R = risk > 0 ? pnl / risk : 0;
      int code = (int)GlobalVariableGet(GV("why_" + id));
      long rsn = HistoryDealGetInteger(tr.deal, DEAL_REASON);
      string why = code == 1 ? "24 hours" : code == 2 ? "Friday close" : code == 4 ? "guard" : code == 8 ? "keep-alive" :
                   rsn == DEAL_REASON_SL ? "stop loss" : rsn == DEAL_REASON_TP ? "take profit +1R" : rsn == DEAL_REASON_SO ? "stop out" : "other";
      // v3.12: una operación partida en varias órdenes cuenta una sola vez (al cerrar la última pieza)
      string gk = "grp_" + s + "_" + IntegerToString(mg);
      double gp = GlobalVariableGet(GV(gk + "_p")) + pnl, gr = GlobalVariableGet(GV(gk + "_r")) + risk;
      if(PosCount(s, mg) > 0) { GlobalVariableSet(GV(gk + "_p"), gp); GlobalVariableSet(GV(gk + "_r"), gr); }
      else
      {
         GlobalVariableDel(GV(gk + "_p")); GlobalVariableDel(GV(gk + "_r"));
         double GR = gr > 0 ? gp / gr : 0;
         GlobalVariableSet(GV("n"), GlobalVariableGet(GV("n")) + 1); GlobalVariableSet(GV("sr"), GlobalVariableGet(GV("sr")) + GR);
         if(gp > 0) { GlobalVariableSet(GV("w"), GlobalVariableGet(GV("w")) + 1); GlobalVariableSet(GV("sw"), GlobalVariableGet(GV("sw")) + GR); }
         else GlobalVariableSet(GV("sl"), GlobalVariableGet(GV("sl")) + GR);
         if(code != 8) GlobalVariableSet(GV("streak"), gp < 0 ? GlobalVariableGet(GV("streak")) + 1 : 0);   // racha de pérdidas (freno V2)
      }
      CalcClosed();
      if(risk > 0 && R < -1.5) Print("ULTIMATE C - ALERTA: ", s, " perdio ", DoubleToString(-R, 1), " veces el riesgo ($", DoubleToString(pnl, 2), "). Salida ", px, ", motivo ", why);
      Log("EXIT", s, StringFormat("setup=%s; price=%s; lots=%.2f; pnl=%.2f; R=%.2f; reason=%s; position=%s", SetupName(mg),
                                  DoubleToString(px, (int)SymbolInfoInteger(s, SYMBOL_DIGITS)), vol, pnl, R, why, id));
      GlobalVariableDel(GV("why_" + id));
   }
}

//=============================================================== panel
void Panel()
{
   string t = StringFormat("CC Mezcla | BSL BTC %.2f%% %s | Bot 24 h %s |", BSLRiskPct, UseBSL ? "encendido" : "apagado", UseDailySetups || UseH4Setups ? "encendido" : "apagado");
   t += StringFormat(" | %s | risk %.2f%% (now %.2f%%) | entries %02d-%02d NY%s\n", RiskProfile, RiskPct, EffRiskPct(), EntryFromHourNY, EntryToHourNY, halted ? " | HALTED" : "");
   t += StringFormat("virtual balance %.2f  equity %.2f  peak %.2f  drawdown %.2f%% (bot line %.1f%%)\n", VBal(), VEq(), Peak(), DDpct(), MaxLossPct - GuardBufferPct);
   t += StringFormat("open stop-risk %.2f  room %.2f\n%s\n", OpenRisk(), Room(), Stats());
   for(int k = 0; k < NS; k++)
   {
      string s = Sym[k]; int a = PosCount(s, Magic), b = PosCount(s, Magic + 1);
      t += StringFormat("%-10s %s  open A:%d B:%d  bias W %d / M %d\n", s, MarketOpen(s) ? "open  " : "closed", a, b, Bias(s, PERIOD_W1, 4), Bias(s, PERIOD_MN1, 6));
   }
   if(NS == 0) t += "!! NINGUN MERCADO ENCONTRADO: el bot no analiza nada. Revisa SymbolsToTrade y la pestana Expertos\n";
   if(NS > 0) t += StringFormat("Lote minimo %.2f, paso %.2f; 1 lote = $%.2f por punto de precio\n", SymbolInfoDouble(Sym[0], SYMBOL_VOLUME_MIN), SymbolInfoDouble(Sym[0], SYMBOL_VOLUME_STEP), MoneyPerPrice(Sym[0]));
   t += xEstado + "\n";
   t += "log: MQL5\\Files\\" + LogName();
   Comment(t);
}
//+------------------------------------------------------------------+

//=============================================================== CUETO_BOTS: control del gráfico y resumen de la prueba
string Motivo() { return ""; }
bool CuetoOK()
{
   string u = _Symbol; string p[]; StringToUpper(u); bool ok = false;
   int k = StringSplit("BTCUSD", ',', p);
   for(int i = 0; i < k; i++) if(StringFind(u, p[i]) == 0) ok = true;
   if(!ok) { string m = "GFT_BTC: grafico equivocado (" + _Symbol + "). Este bot solo va en BTCUSD."; Print("CUETO - ERROR: ", m); Alert(m); return false; }
   if(MQLInfoInteger(MQL_TESTER))
   {
      Print("CUETO - INICIO GFT_BTC (paquete 7) en ", _Symbol, "; deposito ", DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE), 2), "; apalancamiento 1:", AccountInfoInteger(ACCOUNT_LEVERAGE),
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
            net[j] += r; double pp = (HistoryDealGetDouble(d, DEAL_PRICE) - px[j]) * dir[j] / 1.0, pct = bb[j] > 0 ? 100 * net[j] / bb[j] : 0;
            pips += pp; if(net[j] > 0) w++; if(pct < peor) peor = pct; if(pct < -1.5 * 0.25) mal++;
            Print("CUETO - OP ", TimeToString(ti[j]), " ", dir[j] == 1 ? "compra" : "venta", " ", vol[j], " lotes de ", px[j], " a ", HistoryDealGetDouble(d, DEAL_PRICE), " = ", DoubleToString(pp, 0), " pips; $", DoubleToString(net[j], 2), " (", DoubleToString(pct, 2), " % del saldo)");
         }
      }
      bal += r;
   }
   Print("CUETO - RESUMEN GFT_BTC: ", n, " operaciones; ganadoras ", n > 0 ? DoubleToString(100.0 * w / n, 0) : "0", " %; saldo final ", DoubleToString(bal, 2), "; peor caida ", DoubleToString(TesterStatistics(STAT_EQUITY_DDREL_PERCENT), 1),
         " %; peor operacion ", DoubleToString(peor, 2), " % del saldo (normal hasta -0.25 %)");
   string mo = Motivo(); if(mo != "") Print("CUETO - DETALLE: ", mo);
   if(n == 0) Print("CUETO - VEREDICTO: 0 OPERACIONES. La linea DETALLE dice por que. Mandame estas lineas.");
   else Print("CUETO - VEREDICTO: ", mal == 0 ? "lotes correctos" : "HAY " + IntegerToString(mal) + " OPERACIONES QUE PERDIERON MAS DE LO PREVISTO: revisar datos o lote");
   return bal;
}
