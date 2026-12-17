import json
from pilot09 import orders,cases
from reserve import fresh
assert not (set(dict(orders()).values()) & (set(dict(cases()).values()) | set(dict(fresh()).values())))
with open('pilot09.jsonl') as f: rows=list(map(json.loads,f))
assert [r['case'] for r in rows]==list(range(96))
for i,name in enumerate(['Reserve','Uniform','Empirical']):
    n=[r['counts'][i] for r in rows]
    d=[x-r['counts'][0] for x,r in zip(n,rows)]
    print(name,sum(n),sum(x==r['n'] for x,r in zip(n,rows)),sum(r['g'][i] for r in rows)/len(rows),sum(x>0 for x in d),sum(x<0 for x in d))
