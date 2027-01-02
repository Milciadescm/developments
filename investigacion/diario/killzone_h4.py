# Seller/Buyer model en velas de 4 h (hora del servidor = NY+7): vela 16:00 = 9:00-13:00 NY (contiene NYAM); se entra a su cierre (13:00) y se sale a las 17:00 NY o un dia despues
import pandas as pd,numpy as np,glob
f=glob.glob('/root/.claude/uploads/*/7e1d8382-XAUUSD_H4_*.csv')[0]; d=pd.read_csv(f,sep='\t'); d.columns=[x.strip('<>') for x in d.columns]
d.index=pd.to_datetime(d.DATE+' '+d.TIME); d=d[['OPEN','HIGH','LOW','CLOSE']].astype(float); d=d[d.index>='2004-01-01']
g=d.groupby(d.index.hour).size(); print('velas por hora',g.to_dict())
D=d.groupby(d.index.normalize()).agg({'HIGH':'max','LOW':'min','CLOSE':'last'}); D=D[D.index.dayofweek<5]
h3,l3=D.HIGH.rolling(3).max().shift(),D.LOW.rolling(3).min().shift(); atr=(D.HIGH-D.LOW).rolling(20).mean().shift(); ph=D.HIGH.shift(); pl=D.LOW.shift()
P={k:d[d.index.hour==k].set_axis(d[d.index.hour==k].index.normalize()) for k in(12,16,20)}
def F(sd,nivel,sal):
    o=[]
    for x in D.index[25:]:
        if any(x not in P[k].index for k in(12,16,20)): continue
        a,b,c=P[12].loc[x],P[16].loc[x],P[20].loc[x]
        n={'antes':a.HIGH if sd<0 else a.LOW,'ayer':ph[x] if sd<0 else pl[x],'tres':h3[x] if sd<0 else l3[x]}[nivel]
        pv=d.loc[x:x+pd.Timedelta(hours=12)]
        if nivel!='antes' and (pv.HIGH.max()>n if sd<0 else pv.LOW.min()<n): continue
        ok=(b.HIGH>n and b.CLOSE<n) if sd<0 else (b.LOW<n and b.CLOSE>n)
        if not ok: continue
        e=b.CLOSE; st=b.HIGH if sd<0 else b.LOW; rk=abs(st-e)
        if rk<max(.54,.1*atr[x]): continue
        if sal=='17h': W=c.to_frame().T
        else:
            i=D.index.get_loc(x)
            if i+1>=len(D): continue
            W=d.loc[x+pd.Timedelta(hours=20):D.index[i+1]+pd.Timedelta(hours=23)]
        r=None
        for t,k in W.iterrows():
            if (k.HIGH>=st if sd<0 else k.LOW<=st): r=-max(1,(k.OPEN-e)*-sd/rk); break
        if r is None: r=(W.CLOSE.iloc[-1]-e)*sd/rk
        o.append((x,r-.27/rk,rk,(W.CLOSE.iloc[-1]-e)*sd/atr[x]))
    return pd.DataFrame(o,columns=['t','R','rk','mov'])
s=lambda g:f'n {len(g):4d} gana {100*(g>0).mean():.0f}% R {g.mean():+.3f} t {g.mean()/g.std()*len(g)**.5:+.2f}'
for sd,n in((-1,'VENTA'),(1,'COMPRA')):
    for nv in('antes','ayer','tres'):
        for sal in('17h','1dia'):
            z=F(sd,nv,sal); a=z[z.t<'2022-11-01']; m=z[(z.t>='2015')&(z.t<'2022-11-01')]; b=z[z.t>='2022-11-01']
            print(f'{n:6s} barre {nv:5s} sale {sal:4s} | 2004-oct22 {s(a.R)} | 2015-oct22 {s(m.R)} | nov22-26 {s(b.R)} | stop {b.rk.median()*10:.0f} pips')
