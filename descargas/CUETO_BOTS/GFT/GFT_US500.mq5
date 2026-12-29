//+------------------------------------------------------------------+
//|  Cueto & Co. - GFT_US500: valores ya puestos, no necesita preset. Grafico: US500
//|  Fuerza de la sesion de Nueva York, 9:30-16:00, velas M15.        |
//|  Zona normal = apertura (o cierre de ayer) +/- Mult x movimiento  |
//|     medio de los 14 dias anteriores a esa misma hora.             |
//|  Entra cuando una vela CIERRA fuera de la zona, solo a favor de   |
//|     la tendencia (cierre de ayer contra su media de 20 sesiones). |
//|  v1.20: stop 0.25 (antes 0.35) y segunda pieza opcional: compra    |
//|     del retroceso diario (Magic + 1), solo cuenta real.           |
//|  v1.30: SenalSimbolo = la zona, la tendencia y la salida se leen en |
//|     otro mercado (US500 con la senal del Nasdaq); el stop es propio.|
//|  Sale al volver a la zona o a la media de precio del dia, por     |
//|     stop (StopRango x rango medio) o a las 15:59 NY. Nada queda   |
//|     abierto por la noche. Prueba: investigacion/diario/n2.py      |
//+------------------------------------------------------------------+
#property copyright "Cueto & Co."
#property version   "1.31"
#property strict
#include <Trade/Trade.mqh>
CTrade trade;

input double RiskPct       = 0.10;       // % del saldo por operacion
input double Mult          = 1.5;       // ancho de la zona normal
input double StopRango     = 0.25;      // stop = esta parte del rango medio de la sesion
input string SenalSimbolo  = "USTEC,NAS100,US100,NDX100";        // mercado que da la senal ("" = el del grafico); lista de nombres posibles
input int    HorasServidor = 7;         // servidor menos Nueva York (IC = 7 todo el anio)
input double LimiteCaidaPct = 5;        // fondeo: no abre si el saldo cae este % desde el maximo de la cuenta (0 = apagado)
input double LimiteDiaPct  = 2;         // fondeo: no abre si hoy ya perdio este % (0 = apagado)
input double DiarioRiskPct = 0;         // retroceso diario: % por operacion (0 = apagado; dura varios dias, NO usar en fondeo)
input double DiarioRSIMax  = 25;        // retroceso diario: RSI(2) por debajo de esto
input double DiarioIBSMax  = 0.3;       // retroceso diario: cierre en esta parte baja del rango del dia
input double DiarioStopATR = 2.0;       // retroceso diario: stop en ATR(20)
input bool   DiarioSalidaAlto = false;  // retroceso diario: true = sale con cierre sobre el alto de ayer; false = sobre la media de 5
input long   Magic         = 7714904;

#define VELAS 3600
datetime pVela = 0; int pSenal = 0;         // solo para el panel
datetime vela = 0;                      // ultima vela M15 ya evaluada
bool tenia = false;                     // habia posicion al evaluar la vela anterior
double maximo = 0, saldoDia = 0; long diaSaldo = 0;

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
// r = velas M15 cerradas (0 = la mas vieja, n-1 = la ultima cerrada). desf = segundos servidor - NY.
// senal: 1 compra, -1 venta, 0 nada. salL / salS: cerrar compra / venta. rk = distancia del stop.
bool Evaluar(MqlRates &r[], int n, long desf, int &senal, bool &salL, bool &salS, double &rk)
{
   senal = 0; salL = false; salS = false; rk = 0;
   long hoy = (r[n - 1].time - desf) / 86400;
   int minu = (int)(((r[n - 1].time - desf) % 86400) / 60);
   if(minu < 570 || minu >= 960) return false;
   // sesion de hoy
   double o0 = 0, vw = 0; int q = -1;
   int i = n - 1;
   while(i >= 0 && (r[i].time - desf) / 86400 == hoy)
   {
      int m = (int)(((r[i].time - desf) % 86400) / 60);
      if(m >= 570 && m < 960) { o0 = r[i].open; vw += (r[i].high + r[i].low + r[i].close) / 3.0; q++; }
      i--;
   }
   if(q < 1) return false;
   vw /= (q + 1);
   // sesiones anteriores completas (20 velas o mas)
   double pc = 0, sma = 0, rango = 0, mov = 0; int dias = 0, movs = 0;
   while(i >= 0 && dias < 20)
   {
      long d = (r[i].time - desf) / 86400;
      double hi = -DBL_MAX, lo = DBL_MAX, cl = 0, op = 0, enHora = 0; int k = 0; bool hay = false;
      while(i >= 0 && (r[i].time - desf) / 86400 == d)
      {
         int m = (int)(((r[i].time - desf) % 86400) / 60);
         if(m >= 570 && m < 960)
         {
            if(k == 0) cl = r[i].close;
            hi = MathMax(hi, r[i].high); lo = MathMin(lo, r[i].low); op = r[i].open;
            if(m == minu) { enHora = r[i].close; hay = true; }
            k++;
         }
         i--;
      }
      if(k < 20) continue;
      if(dias == 0) pc = cl;
      sma += cl;
      if(dias < 14) { rango += hi - lo; if(hay) { mov += MathAbs(enHora / op - 1.0); movs++; } }
      dias++;
   }
   if(dias < 20 || movs < 14) return false;
   sma /= 20.0; rango /= 14.0; mov = mov / 14.0 * Mult;
   double up = MathMax(o0, pc) * (1.0 + mov), dn = MathMin(o0, pc) * (1.0 - mov), c = r[n - 1].close;
   rk = StopRango * rango;
   salL = c < MathMax(up, vw);
   salS = c > MathMin(dn, vw);
   if(minu < 915)                              // ultima entrada: apertura de las 15:15
   {
      if(c > up && pc > sma) senal = 1;
      if(c < dn && pc < sma) senal = -1;
   }
   return true;
}
int NDia(int y, int mes, int ds, int num)      // dia del mes del num-esimo ds (0 = domingo); num 9 = el ultimo
{
   MqlDateTime t; int dd = 0, k = 0;
   for(int d = 1; d <= 31; d++)
   {
      datetime f = StringToTime(StringFormat("%04d.%02d.%02d", y, mes, d));
      TimeToStruct(f, t);
      if(t.mon != mes || t.day != d) break;
      if(t.day_of_week == ds) { k++; dd = d; if(k == num) return d; }
   }
   return dd;
}
bool SesionCorta(datetime ny)                  // festivos y medias sesiones de EE. UU.: no abre
{
   MqlDateTime t; TimeToStruct(ny, t);
   int m = t.mon, d = t.day, w = t.day_of_week, y = t.year;
   if(w == 0 || w == 6) return true;
   if(m == 1 && (d == 1 || (d == 2 && w == 1) || d == NDia(y, 1, 1, 3))) return true;
   if(m == 2 && d == NDia(y, 2, 1, 3)) return true;
   if(m == 5 && d == NDia(y, 5, 1, 9)) return true;
   if(m == 6 && (d == 19 || (d == 18 && w == 5) || (d == 20 && w == 1))) return true;
   if(m == 7 && (d == 3 || d == 4 || (d == 5 && w == 1))) return true;
   if(m == 9 && d == NDia(y, 9, 1, 1)) return true;
   if(m == 11 && (d == NDia(y, 11, 4, 4) || d == (NDia(y, 11, 4, 4) + 1))) return true;
   if(m == 12 && (d == 24 || d == 25 || (d == 26 && w == 1))) return true;
   return false;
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
ulong MiPosicion(long mag)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(PositionSelectByTicket(t) && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == mag) return t;
   }
   return 0;
}
datetime hechoD = 0, minD = 0;
void Diario()                              // sobre la media de 200 dias, RSI(2) bajo y cierre en la parte baja -> compra; sale con cierre sobre la media de 5
{
   datetime ahora = TimeCurrent(), hoy = iTime(_Symbol, PERIOD_D1, 0);
   if(hoy == 0 || hoy == hechoD || ahora < hoy + 7200 || ahora / 60 == minD) return;
   minD = ahora / 60;
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_D1, 1, 320, r);
   if(n < 210) return;
   double c = r[n - 1].close, al = r[n - 1].high - r[n - 1].low;
   ulong pos = MiPosicion(Magic + 1);
   if(pos > 0)
   {
      PositionSelectByTicket(pos);
      if((datetime)PositionGetInteger(POSITION_TIME) >= hoy || c <= (DiarioSalidaAlto ? r[n - 2].high : Media(r, n, 5))) { hechoD = hoy; return; }
      if(trade.PositionClose(pos)) { hechoD = hoy; Print("CIERRE retroceso diario"); }
      return;
   }
   if(!(c > Media(r, n, 200) && RSI2(r, n) < DiarioRSIMax && al > 0 && (c - r[n - 1].low) / al < DiarioIBSMax)) { hechoD = hoy; return; }
   double a = ATR20(r, n), ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask <= 0 || bid <= 0 || ask - bid > 0.05 * a) return;
   double sl = NormalizeDouble(ask - DiarioStopATR * a, _Digits), mg = 0;
   double lots = LotsFor(_Symbol, AccountInfoDouble(ACCOUNT_BALANCE) * DiarioRiskPct / 100.0, ask - sl);
   if(lots <= 0) { hechoD = hoy; cLote++; ultLote = DatosLote(ask - sl); return; }
   if(OrderCalcMargin(ORDER_TYPE_BUY, _Symbol, lots, ask, mg) && mg > AccountInfoDouble(ACCOUNT_MARGIN_FREE) * 0.9) { hechoD = hoy; cMargen++; return; }
   trade.SetExpertMagicNumber(Magic + 1);
   if(trade.Buy(lots, _Symbol, 0, sl, 0, "CC_Diario")) { hechoD = hoy; Print("COMPRA retroceso diario ", lots, " lotes, stop ", sl); }
   else { cRech++; ultRech = trade.ResultRetcodeDescription(); }
   trade.SetExpertMagicNumber(Magic);
}
string fuente = "";                     // simbolo que da la senal
bool BuscaFuente()
{
   fuente = _Symbol;
   if(SenalSimbolo == "") return true;
   int k = StringFind(_Symbol, "."); string suf = k > 0 ? StringSubstr(_Symbol, k) : "";
   string p[];
   int m = StringSplit(SenalSimbolo, ',', p);
   for(int i = 0; i < m; i++)
   {
      if(SymbolSelect(p[i] + suf, true)) { fuente = p[i] + suf; return true; }
      if(SymbolSelect(p[i], true)) { fuente = p[i]; return true; }
   }
   Print("CUETO - ERROR: no encuentro el mercado de la senal: ", SenalSimbolo);
   return false;
}
bool Frenado()
{
   double b = AccountInfoDouble(ACCOUNT_BALANCE), e = AccountInfoDouble(ACCOUNT_EQUITY);
   long d = (TimeCurrent() - HorasServidor * 3600) / 86400;
   if(d != diaSaldo) { diaSaldo = d; saldoDia = b; }
   string g = "CUETO_MAX_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_" + IntegerToString(Magic);
   if(maximo == 0 && !MQLInfoInteger(MQL_TESTER) && GlobalVariableCheck(g)) maximo = GlobalVariableGet(g);
   if(b > maximo) { maximo = b; if(!MQLInfoInteger(MQL_TESTER)) GlobalVariableSet(g, maximo); }
   if(LimiteCaidaPct > 0 && e < maximo * (1.0 - LimiteCaidaPct / 100.0)) return true;
   if(LimiteDiaPct > 0 && e < saldoDia * (1.0 - LimiteDiaPct / 100.0)) return true;
   return false;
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
   datetime ahora = TimeCurrent(), ny = ahora - HorasServidor * 3600;
   int minu = (int)((ny % 86400) / 60);
   string t = CabezaPanel("GFT_US500 (paquete 7)", DoubleToString(RiskPct, 2) + " % sesion" + (DiarioRiskPct > 0 ? " + " + DoubleToString(DiarioRiskPct, 2) + " % retroceso diario" : ""));
   int velas = Bars(fuente, PERIOD_M15);
   t += "Hora NY " + TimeToString(ny, TIME_DATE | TIME_MINUTES) + "; senal de " + fuente + "; velas M15 " + IntegerToString(velas) + (velas < 2500 ? " (FALTAN: hacen falta 2500)" : " (bien)") + "\n";
   string e = "";
   if(MiPosicion(Magic) > 0) e = "OPERACION ABIERTA; cierra como tarde a las 15:59 NY";
   else if(SesionCorta(ny)) e = "hoy no abre (fin de semana, festivo o media sesion)";
   else if(minu < 570) e = "espera la apertura de las 9:30 NY";
   else if(minu < 930) e = "vigilando: decide al cerrar cada vela de 15 minutos";
   else e = "sesion terminada; vuelve en la proxima, a las 9:30 NY";
   t += "Sesion: " + e + "\n";
   if(pVela > 0) t += "Ultima vela revisada " + TimeToString(pVela - HorasServidor * 3600, TIME_DATE | TIME_MINUTES) + " NY: " + (pSenal > 0 ? "senal de compra" : pSenal < 0 ? "senal de venta" : "sin senal") + "\n";
   if(DiarioRiskPct > 0)
   {
      datetime hoy = iTime(_Symbol, PERIOD_D1, 0);
      string q = "pendiente de revisar hoy";
      if(hoy > 0 && hechoD == hoy) q = "revisado hoy, sin compra abierta";
      if(MiPosicion(Magic + 1) > 0) q = "COMPRA ABIERTA";
      t += "Retroceso diario: " + q + "\n";
   }
   t += "Desde que se cargo: " + Motivo();
   Comment(t);
}
void OnTimer() { Panel(); }
void OnDeinit(const int r) { EventKillTimer(); Comment(""); }
int OnInit()
{
   if(!CuetoOK()) return INIT_PARAMETERS_INCORRECT;
   trade.SetExpertMagicNumber(Magic);
   trade.SetTypeFillingBySymbol(_Symbol);
   trade.SetDeviationInPoints(100);
   if(DiarioRiskPct > 0 && AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING) { Print("CUETO - ERROR: hace falta una cuenta hedging (cobertura)."); return INIT_FAILED; }
   if(!BuscaFuente()) return INIT_FAILED;
   if(!MQLInfoInteger(MQL_TESTER)) { EventSetTimer(5); Panel(); }
   return INIT_SUCCEEDED;
}
void OnTick()
{
   datetime ahora = TimeCurrent(), ny = ahora - HorasServidor * 3600;
   int minu = (int)((ny % 86400) / 60);
   if(DiarioRiskPct > 0) Diario();
   ulong pos = MiPosicion(Magic);
   if(pos > 0)                                 // fin de la sesion, o posicion de otro dia
   {
      PositionSelectByTicket(pos);
      datetime ab = (datetime)PositionGetInteger(POSITION_TIME) - HorasServidor * 3600;
      if(minu >= 959 || minu < 570 || ab / 86400 != ny / 86400)
      {
         if(trade.PositionClose(pos)) { tenia = false; Print("CIERRE fin de sesion"); }
         return;
      }
   }
   datetime v0 = iTime(_Symbol, PERIOD_M15, 0);
   if(v0 == 0 || v0 == vela) return;
   vela = v0;
   if(minu < 585 || minu >= 959) { tenia = false; return; }
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M15, 1, VELAS, r);
   MqlRates x[]; ArraySetAsSeries(x, false);
   int nx = 0;
   if(fuente != _Symbol)                       // por hora, no por posicion: el otro mercado puede no tener aun tick en esta vela
   {
      nx = CopyRates(fuente, PERIOD_M15, (datetime)(v0 - 1), VELAS, x);
      if(nx < 2500 || x[nx - 1].time < v0 - 900)
      {
         if(ahora < v0 + 60) { vela = 0; return; }        // espera hasta un minuto a que llegue la vela
         cVelas++; if(cVelas % 500 == 1) Print("Faltan velas M15 de ", fuente, ": ", nx); tenia = pos > 0; return;
      }
   }
   if(n < 2500) { cVelas++; if(cVelas % 500 == 1) Print("Faltan velas M15: ", n); return; }
   bool stop = tenia && pos == 0;              // la vela que acaba de cerrar toco el stop: no reentra en ella
   tenia = pos > 0;
   if(stop) return;
   int senal; bool salL, salS; double rk;
   if(!Evaluar(r, n, HorasServidor * 3600, senal, salL, salS, rk)) return;
   if(nx > 0) { double nada; if(!Evaluar(x, nx, HorasServidor * 3600, senal, salL, salS, nada)) return; }     // senal y salida del otro mercado; rk se queda
   pVela = v0; pSenal = senal;
   if(pos > 0)
   {
      PositionSelectByTicket(pos);
      bool larga = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY;
      if(!(larga ? salL : salS)) return;
      if(!trade.PositionClose(pos)) { vela = 0; return; }      // reintenta en el proximo tick
      Print("CIERRE: volvio a la zona");
      tenia = false;
   }
   cEval++;
   bool freno = Frenado();                     // siempre: mantiene el maximo y el saldo del dia
   if(senal == 0) return;
   cSenal++;
   if(freno || SesionCorta(ny)) { cPausa++; return; }
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask <= 0 || bid <= 0 || rk <= 3 * (ask - bid)) { cSpread++; return; }
   double lots = LotsFor(_Symbol, AccountInfoDouble(ACCOUNT_BALANCE) * RiskPct / 100.0, rk + ask - bid);
   if(lots <= 0) { cLote++; ultLote = DatosLote(rk + ask - bid); if(cLote <= 5) Print("SALTADA: el lote minimo arriesga mas de ", RiskPct, " %: ", ultLote); return; }
   double mg = 0;
   if(OrderCalcMargin(senal > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, lots, ask, mg) && mg > AccountInfoDouble(ACCOUNT_MARGIN_FREE) * 0.9) { cMargen++; if(cMargen <= 5) Print("SALTADA: falta margen"); return; }
   double sl = NormalizeDouble(senal > 0 ? bid - rk : ask + rk, _Digits);
   bool ok = senal > 0 ? trade.Buy(lots, _Symbol, 0, sl, 0, "CC_Sesion") : trade.Sell(lots, _Symbol, 0, sl, 0, "CC_Sesion");
   if(!ok) { cRech++; ultRech = trade.ResultRetcodeDescription(); if(cRech <= 5) Print("ORDEN RECHAZADA: ", ultRech); }
   if(ok) { tenia = true; Print(senal > 0 ? "COMPRA " : "VENTA ", lots, " lotes, stop ", sl); }
}

//=============================================================== CUETO_BOTS: control del gráfico y resumen de la prueba
bool CuetoOK()
{
   string u = _Symbol; string p[]; StringToUpper(u); bool ok = false;
   int k = StringSplit("US500,SPX500,SP500,US.500", ',', p);
   for(int i = 0; i < k; i++) if(StringFind(u, p[i]) == 0) ok = true;
   if(!ok) { string m = "GFT_US500: grafico equivocado (" + _Symbol + "). Este bot solo va en US500,SPX500,SP500,US.500."; Print("CUETO - ERROR: ", m); Alert(m); return false; }
   if(MQLInfoInteger(MQL_TESTER))
   {
      Print("CUETO - INICIO GFT_US500 (paquete 7) en ", _Symbol, "; deposito ", DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE), 2), "; apalancamiento 1:", AccountInfoInteger(ACCOUNT_LEVERAGE),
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
            pips += pp; if(net[j] > 0) w++; if(pct < peor) peor = pct; if(pct < -1.5 * 0.1) mal++;
            Print("CUETO - OP ", TimeToString(ti[j]), " ", dir[j] == 1 ? "compra" : "venta", " ", vol[j], " lotes de ", px[j], " a ", HistoryDealGetDouble(d, DEAL_PRICE), " = ", DoubleToString(pp, 0), " pips; $", DoubleToString(net[j], 2), " (", DoubleToString(pct, 2), " % del saldo)");
         }
      }
      bal += r;
   }
   Print("CUETO - RESUMEN GFT_US500: ", n, " operaciones; ganadoras ", n > 0 ? DoubleToString(100.0 * w / n, 0) : "0", " %; saldo final ", DoubleToString(bal, 2), "; peor caida ", DoubleToString(TesterStatistics(STAT_EQUITY_DDREL_PERCENT), 1),
         " %; peor operacion ", DoubleToString(peor, 2), " % del saldo (normal hasta -0.1 %)");
   string mo = Motivo(); if(mo != "") Print("CUETO - DETALLE: ", mo);
   if(n == 0) Print("CUETO - VEREDICTO: 0 OPERACIONES. La linea DETALLE dice por que. Mandame estas lineas.");
   else Print("CUETO - VEREDICTO: ", mal == 0 ? "lotes correctos" : "HAY " + IntegerToString(mal) + " OPERACIONES QUE PERDIERON MAS DE LO PREVISTO: revisar datos o lote");
   return bal;
}
