"""Crea descargas/CUETO_BOTS: un bot por mercado con los valores ya puestos (no necesita preset).

Mismo código que los EAs de mql5/; se cambian los valores por defecto y se añade el control de gráfico y el resumen de la prueba.
    python mql5/hacer_bots.py
"""
import os
import re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(REPO, "descargas/CUETO_BOTS")          # CC_ va a REAL, GFT_ va a GFT
# nombre: EA, preset, cambios, prefijos del gráfico, riesgo máximo normal por operación (%), pip
BOTS = {
    "CC_USTEC": ("CC_Sesion", None, dict(RiskPct="1.5", DiarioRiskPct="1.5", Magic="7714811"), "USTEC,NAS100,US100,NDX100", 1.5, 0.1),
    "CC_US500": ("CC_Sesion", None, dict(RiskPct="1.0", SenalSimbolo="USTEC,NAS100,US100,NDX100", DiarioRiskPct="1.0", DiarioSalidaAlto="true", Magic="7714821"), "US500,SPX500,SP500,US.500", 1.0, 0.1),
    "CC_PLATA": ("CC_Diario", None, dict(RetrocesoRSI="false", RoturaDias="10", SalidaDias="0", StopATR="2.0", TrailATR="2.5", MaxCapas="3", PasoATR="0.5", SpreadMaxATR="0.15", RiskPct="0.5", FiltroSimbolo="XAUUSD", Magic="7714803"), "XAGUSD,SILVER", 0.5, 0.01),
    "CC_ORO": ("CC_M1_Asistente", "UltimateC_XAUUSD_AMD_M15", dict(AMDRiskPct="1.0"), "XAUUSD,GOLD", 1.0, 0.1),
    "CC_BTC": ("CC_Mezcla", "BTC", dict(RiskProfile="BTC", SymbolsToTrade="CHART", UseDailySetups="false", UseH4Setups="false", Magic="7714670", BSLRiskPct="3.0", DDBrakeRiskPct="0.6"), "BTCUSD", 3.0, 1.0),
    "GFT_USTEC": ("CC_Sesion", None, dict(RiskPct="0.25", LimiteCaidaPct="5", LimiteDiaPct="2", Magic="7714903"), "USTEC,NAS100,US100,NDX100", 0.25, 0.1),
    "GFT_US500": ("CC_Sesion", None, dict(RiskPct="0.10", SenalSimbolo="USTEC,NAS100,US100,NDX100", LimiteCaidaPct="5", LimiteDiaPct="2", Magic="7714904"), "US500,SPX500,SP500,US.500", 0.1, 0.1),
    "GFT_ORO": ("CC_M1_Asistente", "UltimateC_XAUUSD_AMD_M15", dict(AMDRiskPct="0.60", AMDFrenoPct="3.0", AMDFrenoRiskPct="0.30", Magic="7714901"), "XAUUSD,GOLD", 0.6, 0.1),
    "GFT_BTC": ("CC_Mezcla", "BTC", dict(RiskProfile="GFT-BTC", SymbolsToTrade="CHART", UseDailySetups="false", UseH4Setups="false", Magic="7714902", RiskPct="0.25",
                BSLRiskPct="0.25", BSLNoWeekend="true", StartBalance="100000", CompoundOnBalance="false", MinLotIfBelow="false", MaxLossPct="6", TrailOnEquity="true",
                DailyLossPct="3", MaxOpenRiskPct="1", BrakeAfterLosses="0", DDBrakePct="0"), "BTCUSD", 0.25, 1.0),
}
EXTRA = '''
//=============================================================== CUETO_BOTS: control del gráfico y resumen de la prueba
bool CuetoOK()
{
   string u = _Symbol; string p[]; StringToUpper(u); bool ok = false;
   int k = StringSplit("@PREF@", ',', p);
   for(int i = 0; i < k; i++) if(StringFind(u, p[i]) == 0) ok = true;
   if(!ok) { string m = "@NOM@: grafico equivocado (" + _Symbol + "). Este bot solo va en @PREF@."; Print("CUETO - ERROR: ", m); Alert(m); return false; }
   if(MQLInfoInteger(MQL_TESTER))
   {
      Print("CUETO - INICIO @NOM@ (paquete 7) en ", _Symbol, "; deposito ", DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE), 2), "; apalancamiento 1:", AccountInfoInteger(ACCOUNT_LEVERAGE),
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
            net[j] += r; double pp = (HistoryDealGetDouble(d, DEAL_PRICE) - px[j]) * dir[j] / @PIP@, pct = bb[j] > 0 ? 100 * net[j] / bb[j] : 0;
            pips += pp; if(net[j] > 0) w++; if(pct < peor) peor = pct; if(pct < -1.5 * @RIESGO@) mal++;
            Print("CUETO - OP ", TimeToString(ti[j]), " ", dir[j] == 1 ? "compra" : "venta", " ", vol[j], " lotes de ", px[j], " a ", HistoryDealGetDouble(d, DEAL_PRICE), " = ", DoubleToString(pp, 0), " pips; $", DoubleToString(net[j], 2), " (", DoubleToString(pct, 2), " % del saldo)");
         }
      }
      bal += r;
   }
   Print("CUETO - RESUMEN @NOM@: ", n, " operaciones; ganadoras ", n > 0 ? DoubleToString(100.0 * w / n, 0) : "0", " %; saldo final ", DoubleToString(bal, 2), "; peor caida ", DoubleToString(TesterStatistics(STAT_EQUITY_DDREL_PERCENT), 1),
         " %; peor operacion ", DoubleToString(peor, 2), " % del saldo (normal hasta -@RIESGO@ %)");
   string mo = Motivo(); if(mo != "") Print("CUETO - DETALLE: ", mo);
   if(n == 0) Print("CUETO - VEREDICTO: 0 OPERACIONES. La linea DETALLE dice por que. Mandame estas lineas.");
   else Print("CUETO - VEREDICTO: ", mal == 0 ? "lotes correctos" : "HAY " + IntegerToString(mal) + " OPERACIONES QUE PERDIERON MAS DE LO PREVISTO: revisar datos o lote");
   return bal;
}
'''


def preset(n):
    if not n: return {}
    t = open(os.path.join(REPO, f"mql5/base_bots/{n}.set"), encoding="utf-8").read()
    return dict(l.split("=", 1) for l in t.splitlines() if l and not l.startswith(";"))


for d in ("REAL", "GFT"): os.makedirs(os.path.join(DEST, d), exist_ok=True)
for nom, (ea, base, cambios, pref, riesgo, pip) in BOTS.items():
    s = open(os.path.join(REPO, f"mql5/{ea}.mq5"), encoding="utf-8").read()
    assert "OnTester" not in s
    for k, v in {**preset(base), **cambios}.items():
        m = re.search(rf'^input\s+(\w+)\s+{k}\s*=\s*("[^"]*"|[^;]+);', s, flags=re.M); assert m, (nom, k)
        if m[1].startswith("ENUM_"):                        # solo cambian Mode (oro) y ExitMode (plata); los demás ya valen eso
            if k not in ("Mode", "ExitMode"): continue
            v = {"Mode": "MODE_CC_AMD", "ExitMode": "EXIT_CHANDELIER"}[k]
        s = s[:m.start(2)] + (f'"{v}"' if m[1] == "string" else v) + s[m.end(2):]
    s, n = re.subn(r"int OnInit\(\)\s*\n\{\n", lambda m: m[0] + "   if(!CuetoOK()) return INIT_PARAMETERS_INCORRECT;\n", s); assert n == 1, nom
    x = EXTRA
    if "string Motivo()" not in s: x = x.replace("bool CuetoOK()", 'string Motivo() { return ""; }\nbool CuetoOK()', 1)
    for a, b in (("@PREF@", pref), ("@NOM@", nom), ("@PIP@", str(pip)), ("@RIESGO@", str(riesgo))): x = x.replace(a, b)
    s = re.sub(r'CabezaPanel\("(SESION NY|DIARIO)"', f'CabezaPanel("{nom} (paquete 7)"', s)
    L = (s.rstrip() + "\n" + x).split("\n"); i = next(q for q, l in enumerate(L) if l.startswith("//|"))
    L[i] = f"//|  Cueto & Co. - {nom}: valores ya puestos, no necesita preset. Grafico: {pref.split(',')[0]}"
    open(os.path.join(DEST, "GFT" if nom.startswith("GFT_") else "REAL", f"{nom}.mq5"), "w", encoding="utf-8-sig", newline="\r\n").write("\n".join(L))

# avisador de retiros: no opera; uno por cartera con su modo ya puesto
s = open(os.path.join(REPO, "mql5/CC_Retiros.mq5"), encoding="utf-8").read()
for d, f, v in (("GFT", "AVISO_RETIROS_GFT", "true"), ("REAL", "AVISO_RETIROS_REAL", "false")):
    t, n = re.subn(r"(input bool\s+EsFondeo\s*=\s*)true", rf"\g<1>{v}", s); assert n == 1
    open(os.path.join(DEST, d, f"{f}.mq5"), "w", encoding="utf-8-sig", newline="\r\n").write(t)
