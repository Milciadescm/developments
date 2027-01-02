import sys; Q=sys.argv[1]; s=open('/tmp/claude-0/s/006726243663/scratchpad/cmp5.py').read().replace("CUETO_PRUEBAS/'","CUETO_BOTS/'").split("if Q=='sp':")[0]; exec(s)
n=dict(D1=M+'NASD1.csv'); sp=dict(D1=M+'SPD1.csv',G1=M+'NAS100.csv')
if Q=='gsp':
    e=sim('GFT/GFT_US500','US500.csv','US500','2022-11-01',100000,.5,.01,1,15,sp); exact(e,cruz2(m15('NAS100'),m15('US500')),.1,'GFT_US500'); print('pips/anio',round(100*e.pct.sum()/.1/4.1)); print('horas max', 'cierra 15:59 NY')
if Q=='gnq':
    e=sim('GFT/GFT_USTEC','NAS100.csv','USTEC','2022-11-01',100000,1.5,.01,1,15); print('pips/anio',round(100*e.pct.sum()/.25/4.1)); sim('REAL/CC_USTEC','NAS100.csv','USTEC','2022-11-01',100000,1.5,.01,1,15,n)
if Q=='rsp':
    sim('REAL/CC_US500','US500.csv','US500','2022-11-01',100000,.5,.01,1,15,sp); sim('REAL/CC_PLATA','XAG.csv','XAGUSD','2022-11-01',100000,.03,.01,5000,15,dict(D1=M+'XAGD1.csv',G1=M+'XAUD1.csv',DIG='3'))
