import sys; src=open('/tmp/claude-0/s/006726243663/scratchpad/m2.py').read().split("if w=='sp':")[0]; sys.argv=['m2','none']; exec(src)
S='/tmp/claude-0/s/006726243663/scratchpad/'; ops=[o for o in pickle.load(open(S+'ops.pkl','rb')) if o[1] in('ORO','BTC')]; pickle.dump(pickle.load(open(S+'ops.pkl','rb')),open(S+'ops_v31.pkl','wb'))
for t in ruido(m15('NAS100'),'NAS100',sk=.25).itertuples(): q=t.t.tz_localize('America/New_York').tz_convert('UTC'); ops.append((q,'USTEC',t.R,(t.rk+2)*.01,q+pd.Timedelta(hours=3)))
def dia(s,n,sale):
    b=d1(s); I=ind(b); c=b.Close; z=corre(b,I['atr'],(I['rsi']<25)&(I['ibs']<.3)&(c>I['m200']),sale(b,I),2,C0[s]); a=I['atr'].shift().reindex(z.t).values
    for t,r,k in zip(z.t,z.R,a): q=t.tz_localize('UTC'); ops.append((q,n,r,2*k*.01,q+pd.Timedelta(days=3)))
dia('US500','US500',lambda b,I:b.Close>b.High.shift()); dia('NAS100','UDIA',lambda b,I:b.Close>I['m5']); ops.sort(key=lambda o:o[4]); pickle.dump(ops,open(S+'ops4.pkl','wb'))
