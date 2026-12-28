//+------------------------------------------------------------------+
//|  Cueto & Co. - CC_Retiros: AVISA cuando toca retirar. NO opera.   |
//|  Un solo grafico por cuenta (cualquier simbolo). Aviso en         |
//|  pantalla y en el telefono (MT5 > Opciones > Notificaciones).     |
//|  FONDEO: retirar todo menos el colchon cuando nuestra parte llega |
//|  al umbral, con 14 dias y 5 dias rentables desde el ultimo.       |
//|  REAL: al cerrar cada mes con maximo nuevo, un % de lo ganado.    |
//+------------------------------------------------------------------+
#property copyright "Cueto & Co."
#property version   "1.00"
input bool   EsFondeo       = false;      // true = cuenta GFT; false = cuenta real
input double SaldoInicial   = 100000;    // fondeo: saldo inicial de la cuenta
input double NuestraParte   = 0.80;      // fondeo: reparto (80 %)
input double Umbral         = 3000;      // fondeo: avisa cuando nuestra parte llega a esto ($)
input double Colchon        = 1000;      // fondeo: nuestra parte que se queda en la cuenta ($)
input int    DiasEntrePagos = 14;        // fondeo: dias desde el ultimo retiro
input int    DiasRentables  = 5;         // fondeo: dias con ganancia minima
input double DiaRentablePct = 0.5;       // fondeo: ganancia minima del dia, % del saldo inicial
input double RetiroRealPct  = 30;        // real: % de la ganancia nueva del mes que se retira
input bool   AvisoTelefono  = true;      // enviar tambien al telefono

// --- calculo puro: t = hora, v = importe neto, mov = deposito o retiro; en orden cronologico
double CalcFondeo(const datetime &t[], const double &v[], const bool &mov[], int n, datetime ahora)
{
   if(n < 1) return 0;
   double gan = 0, dia = 0; int buenos = 0; long d0 = 0; datetime ult = t[0]; bool ini = false;
   for(int i = 0; i < n; i++)
   {
      long d = (long)t[i] / 86400;
      if(d != d0) { if(dia >= DiaRentablePct / 100.0 * SaldoInicial - 0.005) buenos++; dia = 0; d0 = d; }
      if(mov[i])
      {
         if(!ini && v[i] > 0) { ini = true; ult = t[i]; continue; }           // deposito inicial de la firma
         gan += v[i];
         if(v[i] < 0) { ult = t[i]; buenos = 0; dia = 0; }                    // retiro: empieza otro periodo
         continue;
      }
      gan += v[i]; dia += v[i];
   }
   if(dia >= DiaRentablePct / 100.0 * SaldoInicial - 0.005) buenos++;
   if((long)ahora / 86400 - (long)ult / 86400 < DiasEntrePagos || buenos < DiasRentables) return 0;
   double nuestra = NuestraParte * gan;
   return nuestra >= Umbral ? nuestra - Colchon : 0;
}
long MesDe(datetime x) { MqlDateTime q; TimeToStruct(x, q); return (long)q.year * 12 + q.mon; }
double CalcReal(const datetime &t[], const double &v[], const bool &mov[], int n, datetime ahora)
{
   if(n < 1) return 0;
   double b = 0, alto = 0, nuevo = 0; long m = MesDe(t[0]), hoy = MesDe(ahora); bool retirado = false;
   for(int i = 0; i <= n; i++)
   {
      long k = i < n ? MesDe(t[i]) : hoy;
      if(k != m) { nuevo = k - m == 1 ? MathMax(0, b - alto) : 0; alto = MathMax(alto, b); m = k; retirado = false; }
      if(i == n) break;
      b += v[i];
      if(mov[i]) { alto += v[i]; if(v[i] < 0) retirado = true; }
   }
   return retirado ? 0 : nuevo * RetiroRealPct / 100.0;
}
// --- fin del calculo
double Calcula()
{
   if(!HistorySelect(0, TimeCurrent() + 86400)) return -1;
   int n = HistoryDealsTotal(), k = 0;
   datetime t[]; double v[]; bool mov[];
   ArrayResize(t, n); ArrayResize(v, n); ArrayResize(mov, n);
   for(int i = 0; i < n; i++)
   {
      ulong d = HistoryDealGetTicket(i); if(d == 0) continue;
      long tipo = HistoryDealGetInteger(d, DEAL_TYPE);
      t[k] = (datetime)HistoryDealGetInteger(d, DEAL_TIME);
      v[k] = HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_COMMISSION) + HistoryDealGetDouble(d, DEAL_FEE);
      mov[k] = tipo == DEAL_TYPE_BALANCE || tipo == DEAL_TYPE_CREDIT;
      k++;
   }
   return EsFondeo ? CalcFondeo(t, v, mov, k, TimeCurrent()) : CalcReal(t, v, mov, k, TimeCurrent());
}
long avisado = 0;
void Revisa()
{
   double q = Calcula();
   string que = EsFondeo ? "GFT" : "cuenta real";
   if(q < 0) { Comment("CC_Retiros: esperando el historial..."); return; }
   if(q < 1)
   {
      Comment("CC_Retiros (" + que + "): todavia no toca retirar.");
      return;
   }
   string m = "RETIRO " + que + ": pide $" + DoubleToString(q, 0) + (EsFondeo ? " (nuestra parte)" : "") + ". Saldo $" + DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE), 0);
   if(PositionsTotal() > 0) m += ". Espera a que no haya operaciones abiertas";
   Comment("CC_Retiros: " + m);
   long hoy = (long)TimeCurrent() / 86400;
   if(hoy == avisado) return;                                                // un aviso por dia hasta que se retire
   avisado = hoy; Alert(m); if(AvisoTelefono) SendNotification(m);
}
int OnInit() { EventSetTimer(60); Revisa(); return INIT_SUCCEEDED; }
void OnDeinit(const int r) { EventKillTimer(); Comment(""); }
void OnTimer() { Revisa(); }
void OnTick() {}
