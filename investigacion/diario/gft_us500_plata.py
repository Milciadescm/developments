import sys; Q=sys.argv[1]; src=open('/tmp/claude-0/s/006726243663/scratchpad/m7.py').read().split("\nif W=='sp':")[0]; sys.argv=['m7','none']; exec(src)
import pickle; P='/tmp/claude-0/s/006726243663/scratchpad/'
if Q=='plata':
    b=d1('XAGUSD'); g=d1('XAUUSD'); b=b[b.index>='2004-01-01']; I=ind(b); c=b.Close; gc=g.Close.reindex(b.index,method='ffill'); gu=gc>gc.rolling(200).mean(); a=I['atr'].shift(); 
    for nn in(5,10,20):
        s=((c>b.High.shift().rolling(nn).max())&gu).shift().fillna(False).astype(bool)
        for k in(.5,1,2):
            z=b[s]; r=np.where(z.Low<=z.Open-k*a[s],-1,(z.Close-z.Open)/(k*a[s]))-z.Open*C0['XAGUSD']/(k*a[s]); print(f'rot{nn} cierra el mismo dia stop{k}',st(pd.DataFrame(dict(t=z.index,R=r)).reset_index(drop=True)))
    x=m15('XAGUSD'); o=m15('XAUUSD')
    for sk in(.25,.35,.5): 
        for m in(1,1.5): print(f'plata con senal de sesion del oro sk{sk} m{m}',st(cruz2(o,x,sk,m,c=C0['XAGUSD'])))
    import types; m=types.ModuleType('fibfvg.r25'); m.__file__='fibfvg/real_2500.py'; m.__package__='fibfvg'; exec(compile(open('fibfvg/real_2500.py').read(),'r25','exec'),m.__dict__); d=pd.DataFrame(m.amd_trades('XAGUSD')); d['t']=pd.to_datetime(d.t).dt.tz_localize(None); print('plata AMD (regla del oro)',st(d)); d.to_pickle(P+'amd_xag.pkl')
if Q=='cart':
    ops=[o for o in pickle.load(open(P+'ops4.pkl','rb')) if o[1]!='US500']
    for t in cruz2(m15('NAS100'),m15('US500')).itertuples(): q=t.t.tz_localize('America/New_York').tz_convert('UTC'); ops.append((q,'SPS',t.R,(t.rk+1)*.01,q+pd.Timedelta(hours=3)))
    ops.sort(key=lambda o:o[4]); pickle.dump(ops,open(P+'ops6.pkl','wb')); g=open(P+'sim/gft4.py').read().replace('/ops4.pkl','/ops6.pkl'); i=g.index('for w in(dict('); j=g.index('):\n',i)
    g=g[:i]+'for w in(dict(USTEC=.25,ORO=.35,BTC=.25),dict(USTEC=.25,ORO=.35,BTC=.25,SPS=.1),dict(USTEC=.25,ORO=.35,BTC=.25,SPS=.15),dict(USTEC=.15,ORO=.35,BTC=.25,SPS=.1),dict(USTEC=.15,ORO=.35,BTC=.25,SPS=.15),dict(ORO=.35,BTC=.25,SPS=.25),dict(SPS=.25),dict(SPS=.15))'+g[j:]; g=g.replace("'retiros',fu['pagos']","'retiros',len(fu['pagos']),round(sum(z[1] for z in fu['pagos']))"); exec(g)
