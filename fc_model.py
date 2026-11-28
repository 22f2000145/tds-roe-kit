import pandas as pd, numpy as np, json, sys
d = sys.argv[1] if len(sys.argv) > 1 else 'fc'
h = pd.read_csv(f'{d}/history.csv'); u = pd.read_csv(f'{d}/upcoming.csv')
T = json.load(open(f'{d}/task_forecast.json'))['task']; items = {i['item']: i for i in T['items']}
for df in (h, u): df['event'] = df['event'].fillna('none')
slots = sorted(h.slot.unique()); events = sorted(set(h.event) | set(u.event)); days = sorted(h.day.unique())
def X(df):
    a = df.attendance.values / 1000.0
    cols = [a, a * df.temp_c.values / 30, a * df.rain_mm.values / 10, a * df.price.values / 100]
    cols += [a * (df.slot.values == s) for s in slots[1:]]
    cols += [a * (df.event.values == e) for e in events if e != 'none']
    cols += [a * (df.day.values == dd) for dd in days[1:]]
    cols += [np.ones(len(df))]
    return np.column_stack(cols).astype(float)
out = []; report = []
for it in items:
    hi = h[h.item == it]; ui = u[u.item == it]
    cens = hi.sold >= hi.prepared                     # sold out -> demand >= sold
    Xh = X(hi); sold = hi.sold.values.astype(float); c = cens.values
    lam = 0.05 * np.eye(Xh.shape[1]); y = sold.copy()
    from math import erf, exp, sqrt, pi
    for _ in range(30):   # EM for censored (Tobit-style) regression
        beta = np.linalg.solve(Xh.T @ Xh + lam, Xh.T @ y)
        mu = Xh @ beta; sig = max(1.0, float(np.std((sold - mu)[~c]))) if (~c).sum() > 5 else max(1.0, float(np.std(sold - mu)))
        for i in np.where(c)[0]:
            a = (sold[i] - mu[i]) / sig; pdf = exp(-a*a/2)/sqrt(2*pi); sf = max(1e-6, 0.5*(1-erf(a/sqrt(2))))
            y[i] = max(sold[i], mu[i] + sig * pdf / sf)
    res = (y - Xh @ beta)[~c] if (~c).sum() > 5 else (y - Xh @ beta)
    p, uc, lv = items[it]['price'], items[it]['unit_cost'], items[it]['leftover_value']
    cr = (p - uc) / (p - lv)
    from statistics import NormalDist
    q = (np.quantile(res, cr) if c.sum() < 5 else sig * NormalDist().inv_cdf(cr))
    pred = X(ui) @ beta + q
    report.append((it, round(cr, 2), int(cens.sum()), round(float(np.std(res)), 1)))
    for (_, r), v in zip(ui.iterrows(), pred):
        out.append((r.date, r.slot, it, max(0, int(round(v))), r.slot))
plan = pd.DataFrame(out, columns=['date', 'slot', 'item', 'quantity', 's'])
cap = T.get('capacity')
if cap:
    pm = {k: v['prep_minutes'] for k, v in items.items()}
    margin = {k: (v['price'] - v['unit_cost']) / v['prep_minutes'] for k, v in items.items()}
    for (dt, sl), g in plan.groupby(['date', 'slot']):
        tot = sum(pm[r.item] * r.quantity for r in g.itertuples())
        while tot > cap:
            # trim lowest margin-per-minute item first
            idx = min((i for i in g.index if plan.at[i, 'quantity'] > 0), key=lambda i: margin[plan.at[i, 'item']])
            plan.at[idx, 'quantity'] -= 1; tot -= pm[plan.at[idx, 'item']]
# keep upcoming order
plan = u[['date', 'slot', 'item']].merge(plan[['date', 'slot', 'item', 'quantity']], on=['date', 'slot', 'item'], how='left').fillna(0)
plan['quantity'] = plan.quantity.astype(int)
plan.to_csv(f'{d}/plan.csv', index=False)
print(report); print(plan.head(8).to_string())
