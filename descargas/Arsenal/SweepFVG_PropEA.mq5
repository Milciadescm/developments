//+------------------------------------------------------------------+
//| SweepFVG_PropEA.mq5  v1.1  -  Cueto & Co. Arsenal                |
//| ES: modelo ICT por reglas para oro M5: barrido de liquidez (Asia |
//| o maximo/minimo de ayer) -> cambio de estructura -> FVG, orden   |
//| limite al 50 %, solo en descuento/premium, objetivo = liquidez   |
//| opuesta >= 2R, sesgo EMA50 4H, kill zones Londres y Nueva York.  |
//| v1.1: limites por debajo de la firma (2.5 % diario, 5 % total,   |
//| trailing), memoria persistente tras reinicios, registro CSV,     |
//| base de riesgo fija opcional (cuenta virtual).                   |
//| ESTADO: SIN VALIDAR - pendiente backtest con los 4 controles.    |
//| Rendimiento pasado o simulado no garantiza resultados futuros.   |
//| Rule-based ICT model: liquidity sweep -> MSS -> FVG limit entry  |
//| Single position, fixed-% risk, NO martingale / grid / hedging    |
//| Built-in prop-firm guard (daily loss, max loss, Friday close)    |
//+------------------------------------------------------------------+
#property copyright "Cueto & Co"
#property version   "1.10"
#property strict
#include <Trade\Trade.mqh>

//--- Risk
input group "=== Risk ==="
input double RiskPercent       = 0.5;    // % of balance risked per trade
input double RiskBaseBalance   = 0;      // 0 = saldo actual de la cuenta; >0 = base fija (ej. 100000) para no mezclar con otros bots
input double MinRR             = 2.0;    // minimum reward:risk to a liquidity target
input double MaxLot            = 50.0;   // hard lot cap (prop firm limit)
input int    MaxTradesPerDay   = 2;
input int    MaxSpreadPoints   = 40;
input double BE_R              = 1.0;    // move SL to breakeven at X R (0 = off)
input int    MaxHoldHours      = 8;      // time stop (0 = off)

//--- Prop firm guard
input group "=== Prop firm guard ==="
input double DailyLossLimitPct = 2.5;    // halt for the day (below a 3% firm limit)
input double MaxTotalLossPct   = 5.0;    // halt forever (below a 6% firm limit)
input bool   TrailingTotalDD   = true;   // true = measured from equity high-water mark (GFT-style trailing)
input double InitialBalance    = 0;      // 0 = balance at EA start
input int    FridayNoNewHour   = 16;     // server hour: no new trades Friday after
input int    FridayCloseHour   = 21;     // server hour: flatten Friday

//--- Sessions (BROKER SERVER hours). Default assumes server = NY close (GMT+2/+3):
//--- NY 02-05 -> 09-12 | NY 07-10 -> 14-17 | Asia range NY 20-00 -> 03-07
input group "=== Sessions (server time) ==="
input int AsiaStartHour = 3;
input int AsiaEndHour   = 7;
input int LdnStartHour  = 9;
input int LdnEndHour    = 12;
input int NYStartHour   = 14;
input int NYEndHour     = 17;

//--- Model
input group "=== Model ==="
input ENUM_TIMEFRAMES ExecTF = PERIOD_M5;
input ENUM_TIMEFRAMES BiasTF = PERIOD_H4;
input bool   UseBias         = true;     // require HTF bias agreement
input int    BiasEMA         = 50;
input int    SweepLookback   = 12;       // bars to look back for sweep
input int    MSSBars         = 5;        // bars before sweep that define swing high
input double DispATR         = 0.8;      // displacement candle body >= x ATR
input double MinGapATR       = 0.2;      // min FVG size in ATR
input double SLBufferATR     = 0.2;
input int    RangeBars       = 48;       // dealing range for premium/discount
input int    MinSLPoints     = 200;      // XAUUSD 2-digit: 100 points = $1
input int    MaxSLPoints     = 1500;
input int    PendingExpiryBars = 12;
input long   Magic           = 777001;
input bool   WriteLog        = true;     // CSV en MQL5\\Files\\SweepFVG_<cuenta>.csv

CTrade trade;
MqlRates R[];
int hATR = INVALID_HANDLE, hEMA = INVALID_HANDLE;
datetime lastBar = 0, lastSweepTime = 0;
int dayKey = -1;
double dayStartBal = 0, initBal = 0, hwEquity = 0;
bool haltDay = false, haltAll = false;

//--- memoria persistente (sobrevive reinicios de MT5)
string GVK(string k) { return "SWFVG_" + IntegerToString(Magic) + "_" + _Symbol + "_" + k; }
void   SaveState()
{
   GlobalVariableSet(GVK("hw"), hwEquity); GlobalVariableSet(GVK("init"), initBal);
   GlobalVariableSet(GVK("haltAll"), haltAll ? 1 : 0); GlobalVariableSet(GVK("haltDay"), haltDay ? 1 : 0);
   GlobalVariableSet(GVK("dayKey"), dayKey); GlobalVariableSet(GVK("dayBal"), dayStartBal);
}
void Log(string ev, string detail)
{
   if(!WriteLog) return;
   int h = FileOpen("SweepFVG_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + ".csv", FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_SHARE_READ | FILE_SHARE_WRITE, ',');
   if(h == INVALID_HANDLE) return;
   bool fresh = FileSize(h) == 0; FileSeek(h, 0, SEEK_END);
   StringReplace(detail, ",", ";");
   if(fresh) FileWrite(h, "server_time", "event", "symbol", "detail", "balance", "equity");
   FileWrite(h, TimeToString(TimeCurrent(), TIME_DATE | TIME_SECONDS), ev, _Symbol, detail, DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE), 2), DoubleToString(AccountInfoDouble(ACCOUNT_EQUITY), 2));
   FileClose(h);
}

//+------------------------------------------------------------------+
int OnInit()
{
   trade.SetExpertMagicNumber(Magic);
   trade.SetDeviationInPoints(30);
   hATR = iATR(_Symbol, ExecTF, 14);
   hEMA = iMA(_Symbol, BiasTF, BiasEMA, 0, MODE_EMA, PRICE_CLOSE);
   if(hATR == INVALID_HANDLE || hEMA == INVALID_HANDLE) return INIT_FAILED;
   initBal = (InitialBalance > 0) ? InitialBalance : AccountInfoDouble(ACCOUNT_BALANCE);
   hwEquity = initBal;
   dayStartBal = AccountInfoDouble(ACCOUNT_BALANCE);
   if(GlobalVariableCheck(GVK("init")))                       // restaurar memoria tras un reinicio
   {
      if(InitialBalance <= 0) initBal = GlobalVariableGet(GVK("init"));
      hwEquity = MathMax(hwEquity, GlobalVariableGet(GVK("hw")));
      haltAll = GlobalVariableGet(GVK("haltAll")) > 0; haltDay = GlobalVariableGet(GVK("haltDay")) > 0;
      dayKey = (int)GlobalVariableGet(GVK("dayKey")); dayStartBal = GlobalVariableGet(GVK("dayBal"));
   }
   SaveState();
   Log("START", StringFormat("risk=%.2f%%; daily=%.1f%%; total=%.1f%%; trailing=%s; init=%.2f; halted=%s; version=1.1", RiskPercent, DailyLossLimitPct, MaxTotalLossPct, TrailingTotalDD ? "true" : "false", initBal, haltAll ? "yes" : "no"));
   ArraySetAsSeries(R, true);
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason)
{
   if(hATR != INVALID_HANDLE) IndicatorRelease(hATR);
   if(hEMA != INVALID_HANDLE) IndicatorRelease(hEMA);
}

//--- signed-space helpers: direction d=+1 long, -1 short (mirrors price so one logic fits both)
double SLo(int i, int d) { return d > 0 ? R[i].low  : -R[i].high; }
double SHi(int i, int d) { return d > 0 ? R[i].high : -R[i].low;  }
double SCl(int i, int d) { return d * R[i].close; }
double SOp(int i, int d) { return d * R[i].open;  }

//+------------------------------------------------------------------+
bool IsMine(const string sym, const long magic) { return (sym == _Symbol && magic == Magic); }

void DeleteOrders()
{
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong tk = OrderGetTicket(i);
      if(tk == 0) continue;
      if(IsMine(OrderGetString(ORDER_SYMBOL), OrderGetInteger(ORDER_MAGIC))) trade.OrderDelete(tk);
   }
}

void CloseAll()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(IsMine(PositionGetString(POSITION_SYMBOL), PositionGetInteger(POSITION_MAGIC))) trade.PositionClose(tk);
   }
   DeleteOrders();
}

bool HasPosOrOrder()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk != 0 && IsMine(PositionGetString(POSITION_SYMBOL), PositionGetInteger(POSITION_MAGIC))) return true;
   }
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong tk = OrderGetTicket(i);
      if(tk != 0 && IsMine(OrderGetString(ORDER_SYMBOL), OrderGetInteger(ORDER_MAGIC))) return true;
   }
   return false;
}

//+------------------------------------------------------------------+
void NewDayCheck()
{
   MqlDateTime t; TimeToStruct(TimeCurrent(), t);
   int key = t.year * 1000 + t.day_of_year;
   if(key != dayKey)
   {
      dayKey = key;
      dayStartBal = AccountInfoDouble(ACCOUNT_BALANCE);
      haltDay = false;
      SaveState();
   }
}

void Guard()
{
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq > hwEquity) { hwEquity = eq; GlobalVariableSet(GVK("hw"), hwEquity); }
   double floorLvl = TrailingTotalDD ? hwEquity * (1.0 - MaxTotalLossPct / 100.0)
                                     : initBal  * (1.0 - MaxTotalLossPct / 100.0);
   if(!haltAll && eq <= floorLvl)
   {
      CloseAll(); haltAll = true; SaveState();
      Print("GUARD: max total loss reached. EA halted."); Log("HALT", "max total loss reached");
   }
   if(!haltDay && (dayStartBal - eq) >= dayStartBal * DailyLossLimitPct / 100.0)
   {
      CloseAll(); haltDay = true; SaveState();
      Print("GUARD: daily loss limit reached. Halted until next day."); Log("HALT_DAY", "daily loss limit reached");
   }
}

void ManageOpen()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(!IsMine(PositionGetString(POSITION_SYMBOL), PositionGetInteger(POSITION_MAGIC))) continue;
      long type   = PositionGetInteger(POSITION_TYPE);
      double open = PositionGetDouble(POSITION_PRICE_OPEN);
      double sl   = PositionGetDouble(POSITION_SL);
      double tp   = PositionGetDouble(POSITION_TP);
      double bid  = SymbolInfoDouble(_Symbol, SYMBOL_BID);
      double ask  = SymbolInfoDouble(_Symbol, SYMBOL_ASK);

      if(MaxHoldHours > 0 && TimeCurrent() - (datetime)PositionGetInteger(POSITION_TIME) > MaxHoldHours * 3600)
      { trade.PositionClose(tk); continue; }

      if(BE_R > 0)
      {
         if(type == POSITION_TYPE_BUY && sl < open)
         {
            double risk = open - sl;
            if(bid - open >= BE_R * risk) trade.PositionModify(tk, NormalizeDouble(open + 2 * _Point, _Digits), tp);
         }
         else if(type == POSITION_TYPE_SELL && sl > open)
         {
            double risk = sl - open;
            if(open - ask >= BE_R * risk) trade.PositionModify(tk, NormalizeDouble(open - 2 * _Point, _Digits), tp);
         }
      }
   }
}

bool InKillZone(int h)
{
   return (h >= LdnStartHour && h < LdnEndHour) || (h >= NYStartHour && h < NYEndHour);
}

int TradesToday()
{
   datetime start = StringToTime(TimeToString(TimeCurrent(), TIME_DATE));
   if(!HistorySelect(start, TimeCurrent())) return 0;
   int n = 0;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
   {
      ulong tk = HistoryDealGetTicket(i);
      if(tk == 0) continue;
      if(HistoryDealGetInteger(tk, DEAL_MAGIC) == Magic &&
         HistoryDealGetString(tk, DEAL_SYMBOL) == _Symbol &&
         HistoryDealGetInteger(tk, DEAL_ENTRY) == DEAL_ENTRY_IN) n++;
   }
   return n;
}

//+------------------------------------------------------------------+
double CalcLot(double entry, double sl, bool buy)
{
   double riskMoney = (RiskBaseBalance > 0 ? RiskBaseBalance : AccountInfoDouble(ACCOUNT_BALANCE)) * RiskPercent / 100.0;
   double profit = 0;
   if(!OrderCalcProfit(buy ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, entry, sl, profit)) return 0;
   double lossPerLot = MathAbs(profit);
   if(lossPerLot <= 0) return 0;
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double minL = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxL = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double lot = MathFloor((riskMoney / lossPerLot) / step) * step;
   if(lot < minL) return 0;               // cannot size within risk -> skip trade
   lot = MathMin(lot, MathMin(maxL, MaxLot));
   return NormalizeDouble(lot, 2);
}

bool AsiaRange(double &hi, double &lo)
{
   MqlDateTime cur; TimeToStruct(R[0].time, cur);
   hi = -DBL_MAX; lo = DBL_MAX; int cnt = 0;
   for(int k = 1; k < ArraySize(R); k++)
   {
      MqlDateTime b; TimeToStruct(R[k].time, b);
      if(b.year == cur.year && b.day_of_year == cur.day_of_year &&
         b.hour >= AsiaStartHour && b.hour < AsiaEndHour)
      { hi = MathMax(hi, R[k].high); lo = MathMin(lo, R[k].low); cnt++; }
   }
   return cnt >= 6;
}

int HTFBias()
{
   double e[];
   ArraySetAsSeries(e, true);
   if(CopyBuffer(hEMA, 0, 0, 8, e) < 8) return 0;
   double px = iClose(_Symbol, BiasTF, 1);
   if(px > e[1] && e[1] > e[7]) return 1;
   if(px < e[1] && e[1] < e[7]) return -1;
   return 0;
}

//+------------------------------------------------------------------+
bool Setup(int d, double atr, double aH, double aL, double pdh, double pdl)
{
   // 1) liquidity sweep (signed space: sweep goes "below" a level, then reclaims)
   int sIdx = -1; double sLow = DBL_MAX;
   for(int k = 1; k <= SweepLookback; k++)
   { double v = SLo(k, d); if(v < sLow) { sLow = v; sIdx = k; } }
   if(sIdx < 3) return false;
   double lv1 = d > 0 ? aL : -aH;
   double lv2 = d > 0 ? pdl : -pdh;
   bool swept = false;
   if(sLow < lv1 && SCl(1, d) > lv1) swept = true;
   if(sLow < lv2 && SCl(1, d) > lv2) swept = true;
   if(!swept) return false;
   if(R[sIdx].time == lastSweepTime) return false;

   // 2) market structure shift: a close above the pre-sweep swing high
   double mss = -DBL_MAX;
   for(int k = sIdx + 1; k <= sIdx + MSSBars; k++) mss = MathMax(mss, SHi(k, d));
   bool ok = false;
   for(int k = 1; k < sIdx; k++) if(SCl(k, d) > mss) { ok = true; break; }
   if(!ok) return false;

   // 3) displacement FVG after the sweep (most recent first)
   int f = -1; double gT = 0, gB = 0;
   for(int i = 2; i < sIdx; i++)
   {
      double top = SLo(i - 1, d), bot = SHi(i + 1, d);
      if(top > bot && (SCl(i, d) - SOp(i, d)) >= DispATR * atr && (top - bot) >= MinGapATR * atr)
      { f = i; gT = top; gB = bot; break; }
   }
   if(f < 0) return false;

   double sEntry = gB + 0.5 * (gT - gB);                       // 50% of the gap
   double sCur = (d > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : -SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(sCur <= sEntry) return false;                            // price already through entry

   double sSL = sLow - SLBufferATR * atr;
   double risk = sEntry - sSL;
   if(risk <= 0) return false;
   double riskPts = risk / _Point;
   if(riskPts < MinSLPoints || riskPts > MaxSLPoints) return false;

   // 4) premium / discount: entry must be in the discount half of the dealing range
   double sRH = -DBL_MAX;
   for(int k = 1; k <= RangeBars; k++) sRH = MathMax(sRH, SHi(k, d));
   double eqLvl = (sLow + sRH) / 2.0;
   if(sEntry > eqLvl) return false;

   // 5) target = nearest opposing liquidity giving >= MinRR
   double c[3];
   c[0] = d > 0 ? aH : -aL;
   c[1] = d > 0 ? pdh : -pdl;
   c[2] = sRH;
   double sTP = DBL_MAX;
   for(int j = 0; j < 3; j++)
      if(c[j] - sEntry >= MinRR * risk && c[j] < sTP) sTP = c[j];
   if(sTP == DBL_MAX) return false;

   double entry = NormalizeDouble(d * sEntry, _Digits);
   double sl    = NormalizeDouble(d * sSL, _Digits);
   double tp    = NormalizeDouble(d * sTP, _Digits);

   double lot = CalcLot(entry, sl, d > 0);
   if(lot <= 0) return false;

   // respect remaining daily loss room
   double room = dayStartBal * DailyLossLimitPct / 100.0 - (dayStartBal - AccountInfoDouble(ACCOUNT_EQUITY));
   if((RiskBaseBalance > 0 ? RiskBaseBalance : AccountInfoDouble(ACCOUNT_BALANCE)) * RiskPercent / 100.0 > room) return false;

   datetime exp = TimeCurrent() + PendingExpiryBars * PeriodSeconds(ExecTF);
   bool res = (d > 0) ? trade.BuyLimit(lot, entry, _Symbol, sl, tp, ORDER_TIME_SPECIFIED, exp, "SweepFVG")
                      : trade.SellLimit(lot, entry, _Symbol, sl, tp, ORDER_TIME_SPECIFIED, exp, "SweepFVG");
   if(res) { lastSweepTime = R[sIdx].time; Log("ORDER", StringFormat("%s limit; entry=%s; sl=%s; tp=%s; lots=%.2f", d > 0 ? "buy" : "sell", DoubleToString(entry, _Digits), DoubleToString(sl, _Digits), DoubleToString(tp, _Digits), lot)); }
   return res;
}

void TryEntry()
{
   if(CopyRates(_Symbol, ExecTF, 0, 400, R) < 300) return;
   double a[];
   ArraySetAsSeries(a, true);
   if(CopyBuffer(hATR, 0, 0, 3, a) < 3) return;
   double atr = a[1];
   if(atr <= 0) return;

   double aH, aL;
   if(!AsiaRange(aH, aL)) return;
   double pdh = iHigh(_Symbol, PERIOD_D1, 1);
   double pdl = iLow(_Symbol, PERIOD_D1, 1);

   int bias = UseBias ? HTFBias() : 0;
   if(UseBias && bias == 0) return;                // mixed bias -> no trade

   for(int d = 1; d >= -1; d -= 2)
   {
      if(UseBias && bias != d) continue;
      if(Setup(d, atr, aH, aL, pdh, pdl)) return;
   }
}

void OnTradeTransaction(const MqlTradeTransaction &tr, const MqlTradeRequest &rq, const MqlTradeResult &rs)
{
   if(tr.type != TRADE_TRANSACTION_DEAL_ADD || !HistoryDealSelect(tr.deal)) return;
   if(HistoryDealGetInteger(tr.deal, DEAL_MAGIC) != Magic || HistoryDealGetString(tr.deal, DEAL_SYMBOL) != _Symbol) return;
   long en = HistoryDealGetInteger(tr.deal, DEAL_ENTRY);
   double pnl = HistoryDealGetDouble(tr.deal, DEAL_PROFIT) + HistoryDealGetDouble(tr.deal, DEAL_SWAP) + HistoryDealGetDouble(tr.deal, DEAL_COMMISSION);
   Log(en == DEAL_ENTRY_IN ? "FILL" : "EXIT", StringFormat("price=%s; lots=%.2f; pnl=%.2f; position=%I64d", DoubleToString(HistoryDealGetDouble(tr.deal, DEAL_PRICE), _Digits),
       HistoryDealGetDouble(tr.deal, DEAL_VOLUME), pnl, HistoryDealGetInteger(tr.deal, DEAL_POSITION_ID)));
}

//+------------------------------------------------------------------+
void OnTick()
{
   NewDayCheck();
   Guard();
   ManageOpen();

   MqlDateTime t; TimeToStruct(TimeCurrent(), t);
   if(t.day_of_week == 5 && t.hour >= FridayCloseHour) CloseAll();

   datetime bt = iTime(_Symbol, ExecTF, 0);
   if(bt == lastBar) return;
   lastBar = bt;

   if(haltAll || haltDay) { DeleteOrders(); return; }
   if(HasPosOrOrder()) return;
   if(t.day_of_week == 0 || t.day_of_week == 6) return;
   if(!InKillZone(t.hour)) return;
   if(t.day_of_week == 5 && t.hour >= FridayNoNewHour) return;
   if(SymbolInfoInteger(_Symbol, SYMBOL_SPREAD) > MaxSpreadPoints) return;
   if(TradesToday() >= MaxTradesPerDay) return;

   TryEntry();
}
//+------------------------------------------------------------------+
