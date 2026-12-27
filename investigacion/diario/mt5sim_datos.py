import pandas as pd
o='/tmp/claude-0/s/006726243663/scratchpad/mt/'
def w(x,f): x=x[['Open','High','Low','Close']].copy(); x.insert(0,'t',((x.index-pd.Timestamp('1970-01-01'))//pd.Timedelta(seconds=1))); x.to_csv(o+f,header=False,index=False)
for s in('NAS100','US500'):
    x=pd.read_csv(f'data/ic/{s}_M15.csv',index_col=0,parse_dates=True); x.index=x.index.tz_convert('America/New_York').tz_localize(None)+pd.Timedelta(hours=7); w(x[~x.index.duplicated()],s+'.csv')
x=pd.read_csv('data/mt5/US500_H4.csv.gz',sep='\t'); x.index=pd.to_datetime(x['<DATE>']+' '+x['<TIME>'],format='%Y.%m.%d %H:%M:%S'); x.columns=[c.strip('<>').title() for c in x.columns]; w(x[~x.index.duplicated()],'US500H4.csv')
