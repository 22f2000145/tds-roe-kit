import pandas as pd, numpy as np, sys
h=pd.read_csv('fc/history.csv'); u=pd.read_csv('fc/upcoming.csv'); p=pd.read_csv('fc/plan.csv')
f=float(sys.argv[1]) if len(sys.argv)>1 else 1.2
h['dem']=np.where(h.sold>=h.prepared, h.sold*f, h.sold)
h['ev']=h.event.fillna('none'); u['ev']=u.event.fillna('none')
h['r']=h.dem/h.attendance
base=h.groupby(['item','slot']).r.median()
evf=(h.groupby(['item','ev']).r.mean()/h.groupby('item').r.mean()).to_dict()
q=[]
for r in u.itertuples():
    e=evf.get((r.item,r.ev),1.0)
    q.append(base[(r.item,r.slot)]*r.attendance*e)
u['quantity']=np.round(0.5*np.array(q)+0.5*p.quantity.values).astype(int)
u[['date','slot','item','quantity']].to_csv('fc/plan.csv',index=False)
print(u.groupby('item').quantity.mean())
