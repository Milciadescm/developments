"""MT5 simulado: traduce un EA simple (CC_Sesion / CC_Diario) a C++ y lo ejecuta completo tick a tick.
uso: mt5sim.py EA.mq5 datos.csv simbolo desde deposito spread vmin tickvalue"""
import re,sys,subprocess,os,hashlib
PRE=r'''
#include <bits/stdc++.h>
using namespace std; typedef long long LL; typedef unsigned long ulong; typedef long datetime;
struct MqlRates{datetime time;double open,high,low,close;}; struct MqlDateTime{int year,mon,day,hour,min,sec,day_of_week,day_of_year;};
enum{PERIOD_M15=15,PERIOD_H1=60,PERIOD_D1=1440}; enum{SYMBOL_ASK=1,SYMBOL_BID,SYMBOL_TRADE_TICK_VALUE_LOSS,SYMBOL_TRADE_TICK_SIZE,SYMBOL_TRADE_TICK_VALUE,SYMBOL_VOLUME_STEP,SYMBOL_VOLUME_MIN,SYMBOL_VOLUME_MAX,SYMBOL_TRADE_CONTRACT_SIZE};
enum{ACCOUNT_BALANCE=1,ACCOUNT_EQUITY,ACCOUNT_MARGIN_FREE,ACCOUNT_LOGIN,ACCOUNT_LEVERAGE,ACCOUNT_MARGIN_MODE,ACCOUNT_MARGIN_MODE_RETAIL_HEDGING=2,POSITION_PRICE_OPEN=1,POSITION_SL=2}; enum{POSITION_SYMBOL=1,POSITION_MAGIC,POSITION_TIME,POSITION_TYPE,POSITION_COMMENT};
enum{POSITION_TYPE_BUY=0,POSITION_TYPE_SELL=1,ORDER_TYPE_BUY=0,ORDER_TYPE_SELL=1,DEAL_TYPE_BUY=0,DEAL_TYPE_SELL=1}; enum{INIT_SUCCEEDED=0,INIT_PARAMETERS_INCORRECT=32767,INIT_FAILED=1}; enum{MQL_TESTER=1};
enum{DEAL_ENTRY=1,DEAL_TYPE,DEAL_PROFIT,DEAL_SWAP,DEAL_COMMISSION,DEAL_POSITION_ID,DEAL_PRICE,DEAL_VOLUME,DEAL_TIME,DEAL_ENTRY_IN=0,DEAL_ENTRY_OUT=1,STAT_EQUITY_DDREL_PERCENT=1};
#define MathMax(a,b) max<double>(a,b)
#define MathMin(a,b) min<double>(a,b)
#define MathAbs(a) fabs(a)
#define MathFloor(a) floor(a)
string _Symbol; int _Digits=2; double BAL,BID=0,ASK=0,SPR,VMIN,TV; datetime AHORA; double PEAK,DDR=0;
vector<MqlRates> M15,D1,G1;  
struct Pos{ulong id;int d;double v,px,sl;long mg;datetime t;}; vector<Pos> P; Pos SEL; 
struct Deal{int e,ty;double pr,px,v;ulong id;datetime t;}; vector<Deal> DL; ulong NX=1;
double Pl(Pos&p){return ((p.d>0?BID:ASK)-p.px)*p.d*p.v*TV;}
template<class...A> void Print(A...a){cout<<"["; {time_t t=AHORA; char b[32]; strftime(b,32,"%Y.%m.%d %H:%M",gmtime(&t)); cout<<b;} cout<<"] "; ((cout<<a),...); cout<<"\n";}
template<class...A> void Alert(A...a){} 
string DoubleToString(double x,int d=8){char b[64];snprintf(b,64,"%.*f",d,x);return b;} string IntegerToString(long x){return to_string(x);} string TimeToString(datetime t){char b[32];time_t q=t;strftime(b,32,"%Y.%m.%d %H:%M",gmtime(&q));return b;}
template<class...A> string StringFormat(const char*f,A...a){char b[256];snprintf(b,256,f,a...);return b;}
datetime StringToTime(string s){struct tm t{};int y,m,d;sscanf(s.c_str(),"%d.%d.%d",&y,&m,&d);t.tm_year=y-1900;t.tm_mon=m-1;t.tm_mday=d;return timegm(&t);}
void TimeToStruct(datetime x,MqlDateTime&o){time_t q=x;struct tm t;gmtime_r(&q,&t);o={t.tm_year+1900,t.tm_mon+1,t.tm_mday,t.tm_hour,t.tm_min,t.tm_sec,t.tm_wday,t.tm_yday};}
int StringLen(string s){return s.size();} string StringSubstr(string s,int a,int n=-1){return a>=(int)s.size()?"":s.substr(a,n<0?string::npos:n);} void StringToUpper(string&s){for(auto&c:s)c=toupper(c);} int StringFind(string a,string b){auto p=a.find(b);return p==string::npos?-1:(int)p;}
int StringSplit(string s,char c,vector<string>&o){o.clear();stringstream q(s);string x;while(getline(q,x,c))o.push_back(x);return o.size();}
template<class T> void ArrayResize(vector<T>&v,int n){v.resize(n);} template<class T> void ArraySetAsSeries(vector<T>&,bool){} int INICIA=0;
enum{MQL_TRADE_ALLOWED=2,TERMINAL_TRADE_ALLOWED=1,TERMINAL_CONNECTED=2,ACCOUNT_TRADE_ALLOWED=101,ACCOUNT_TRADE_EXPERT=102,TIME_DATE=1,TIME_MINUTES=2}; long TerminalInfoInteger(int){return 1;} void EventSetTimer(int){} void EventKillTimer(){} string TimeToString(datetime t,int){return TimeToString(t);} string COMENT; void Comment(string s){COMENT=s;}
bool SymbolSelect(string,bool){return true;} datetime TimeCurrent(){return AHORA;} long MQLInfoInteger(int k){return k==MQL_TESTER&&getenv("PANEL")?0:1;}   // PANEL=1: como en un grafico en vivo
double NormalizeDouble(double x,int d){double k=pow(10,d);return round(x*k)/k;}
double SymbolInfoDouble(string,int k){switch(k){case SYMBOL_ASK:return ASK;case SYMBOL_BID:return BID;case SYMBOL_TRADE_TICK_SIZE:return .01;case SYMBOL_TRADE_TICK_VALUE:case SYMBOL_TRADE_TICK_VALUE_LOSS:return .01*TV;case SYMBOL_VOLUME_STEP:case SYMBOL_VOLUME_MIN:return VMIN;case SYMBOL_VOLUME_MAX:return 250;default:return 1;}}
double Eq(){double e=BAL;for(auto&p:P)e+=Pl(p);return e;}
double AccountInfoDouble(int k){return k==ACCOUNT_BALANCE?BAL:Eq();} long AccountInfoInteger(int k){return k==ACCOUNT_LEVERAGE?100:k==ACCOUNT_MARGIN_MODE?2:12345;}
bool OrderCalcProfit(int,string,double v,double a,double b,double&r){r=(b-a)*v*TV;return true;} bool OrderCalcMargin(int,string,double v,double p,double&r){r=v*p*TV/20;return true;}
bool GlobalVariableCheck(string){return false;} double GlobalVariableGet(string){return 0;} void GlobalVariableSet(string,double){}
int PositionsTotal(){return P.size();} ulong PositionGetTicket(int i){SEL=P[i];return SEL.id;} bool PositionSelectByTicket(ulong t){for(auto&p:P)if(p.id==t){SEL=p;return true;}return false;}
string PositionGetString(int){return _Symbol;} long PositionGetInteger(int k){return k==POSITION_MAGIC?SEL.mg:k==POSITION_TIME?SEL.t:(SEL.d>0?0:1);}
void cierra(int i,double px){Pos p=P[i];double r=(px-p.px)*p.d*p.v*TV;BAL+=r;DL.push_back({1,p.d>0?1:0,r,px,p.v,p.id,AHORA});P.erase(P.begin()+i);}
struct CTrade{long mg=0;void SetExpertMagicNumber(long m){mg=m;}void SetTypeFillingBySymbol(string){}void SetDeviationInPoints(int){}
 bool ab(int d,double v,double sl){double px=d>0?ASK:BID; if(sl>0&&d*(px-sl)<=0){Print("RECHAZO stop invalido");return false;} P.push_back({NX,d,v,px,sl,mg,AHORA});DL.push_back({0,d>0?0:1,0,px,v,NX,AHORA});NX++;return true;}
 bool Buy(double v,string,double,double sl,double,string){return ab(1,v,sl);} bool Sell(double v,string,double,double sl,double,string){return ab(-1,v,sl);}
 string ResultRetcodeDescription(){return "stop invalido";}
 bool PositionModify(ulong t,double sl,double){for(auto&p:P)if(p.id==t){p.sl=sl;return true;}return false;}
 bool PositionClose(ulong t){for(size_t i=0;i<P.size();i++)if(P[i].id==t){cierra(i,P[i].d>0?BID:ASK);return true;}return false;}};
size_t cnt(vector<MqlRates>&v){return upper_bound(v.begin(),v.end(),AHORA,[](datetime a,const MqlRates&b){return a<b.time;})-v.begin();}
datetime iTime(string,int p,int){auto&v=p==PERIOD_D1?D1:M15;size_t c=cnt(v);return c?v[c-1].time:0;}
double PositionGetDouble(int k){return k==POSITION_SL?SEL.sl:SEL.px;}
int CopyRates(string sy,int p,int ini,int n,vector<MqlRates>&o){auto&v=sy!=_Symbol?G1:p==PERIOD_D1?D1:M15;long f=(long)cnt(v)-ini;long a=max(0L,f-n);if(f<=0)return -1;o.assign(v.begin()+a,v.begin()+f);return o.size();}
int CopyRates(string sy,int p,datetime h,int n,vector<MqlRates>&o){auto&v=sy!=_Symbol?G1:p==PERIOD_D1?D1:M15;datetime t=min(h,AHORA);long f=upper_bound(v.begin(),v.end(),t,[](datetime a,const MqlRates&b){return a<b.time;})-v.begin();long a=max(0L,f-n);if(f<=0)return -1;o.assign(v.begin()+a,v.begin()+f);return o.size();}
int Bars(string sy,int p){return cnt(sy!=_Symbol?G1:p==PERIOD_D1?D1:M15);}
bool HistorySelect(datetime,datetime){return true;} int HistoryDealsTotal(){return DL.size()+1;} ulong HistoryDealGetTicket(int i){return i;} double DEP;
double HistoryDealGetDouble(ulong i,int k){if(i==0)return k==DEAL_PROFIT?DEP:0;auto&d=DL[i-1];return k==DEAL_PROFIT?d.pr:k==DEAL_PRICE?d.px:k==DEAL_VOLUME?d.v:0;}
long HistoryDealGetInteger(ulong i,int k){if(i==0)return k==DEAL_TYPE?2:0;auto&d=DL[i-1];return k==DEAL_ENTRY?d.e:k==DEAL_TYPE?d.ty:k==DEAL_TIME?d.t:(long)d.id;}
double TesterStatistics(int){return DDR;}
'''
MAIN=r'''
void tick(datetime t,double b,bool ap=false){AHORA=t;BID=b;ASK=b+SPR;for(int i=(int)P.size()-1;i>=0;i--){auto&p=P[i];double q=p.d>0?BID:ASK;if(p.sl>0&&p.d*(q-p.sl)<=0)cierra(i,ap?q:p.sl);}OnTick();double e=Eq();PEAK=max(PEAK,e);DDR=max(DDR,100*(1-e/PEAK));}
int main(int c,char**a){_Symbol=a[2];datetime des=atol(a[3]);BAL=DEP=PEAK=atof(a[4]);SPR=atof(a[5]);VMIN=atof(a[6]);TV=atof(a[7]);ifstream f(a[1]);MqlRates r;char k;int paso=atoi(a[8]);
 while(f>>r.time>>k>>r.open>>k>>r.high>>k>>r.low>>k>>r.close){M15.push_back(r);datetime d=r.time/86400*86400;if(D1.empty()||D1.back().time!=d)D1.push_back({d,r.open,r.high,r.low,r.close});else{auto&x=D1.back();x.high=max(x.high,r.high);x.low=min(x.low,r.low);x.close=r.close;}}
 if(getenv("G1")){ifstream g(getenv("G1"));while(g>>r.time>>k>>r.open>>k>>r.high>>k>>r.low>>k>>r.close)G1.push_back(r);} if(getenv("D1")){vector<MqlRates>q;ifstream g(getenv("D1"));while(g>>r.time>>k>>r.open>>k>>r.high>>k>>r.low>>k>>r.close)if(r.time<D1[0].time)q.push_back(r);D1.insert(D1.begin(),q.begin(),q.end());} if(getenv("DIG"))_Digits=atoi(getenv("DIG"));
 size_t i=0;while(i<M15.size()&&M15[i].time<des)i++;AHORA=M15[i].time;ASK=(BID=M15[i].open)+SPR;int z=OnInit();if(z){Print("OnInit fallo ",z);return 1;}
 for(;i<M15.size();i++){auto&x=M15[i];bool up=x.close>=x.open;long g=paso*60;tick(x.time,x.open,true);if(getenv("APERTURA"))continue;tick(x.time+g/3,up?x.low:x.high);tick(x.time+g*2/3,up?x.high:x.low);tick(x.time+g-1,x.close);}
 if(getenv("PANEL")){OnTimer();cout<<"PANEL\n"<<COMENT<<"\n";}while(!P.empty())cierra(0,BID);OnTester();}
'''
def construir(src):
    s=open(src,encoding='utf-8-sig').read().replace('\r',''); s=re.sub(r'^#(property|include).*$','',s,flags=re.M); s=re.sub(r'^input ','',s,flags=re.M)
    s=re.sub(r'(\w+)\s*&(\w+)\[\]',r'vector<\1> &\2',s); s=re.sub(r'\b(MqlRates|string|double|int|ulong|datetime) (\w+)\[\];',r'vector<\1> \2;',s)
    if 'void OnTimer()' not in s: s+='\nvoid OnTimer(){}\n'
    prot='\n'.join(f'{m[1]} {m[2]}({m[3]});' for m in re.finditer(r'^(bool|double|int|void|string|ulong)\s+(\w+)\(([^)]*)\)\s*\n?(?=\{)',s,flags=re.M))
    c=PRE+prot+'\n'+s+MAIN; h='/tmp/claude-0/s/006726243663/scratchpad/mt/'+hashlib.md5(c.encode()).hexdigest()[:10]
    if not os.path.exists(h):
        open(h+'.cpp','w').write(c); p=subprocess.run(['g++','-std=c++17','-O2','-w','-fpermissive',h+'.cpp','-o',h],capture_output=True,text=True); 
        if p.returncode: print(p.stderr[:3000]); sys.exit(1)
    return h
if __name__=='__main__':
    import pandas as pd
    src,dat,sym,des,dep,spr,vmin,tv,paso=sys.argv[1:]; h=construir(src); d=int(pd.Timestamp(des).timestamp())
    print(subprocess.run([h,dat,sym,str(d),dep,spr,vmin,tv,paso],capture_output=True,text=True).stdout)
