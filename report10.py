import json
from correlated import orders,training
from reserve import fresh
assert not set(training).intersection(dict(orders(1002,96)).values())
with open('correlated.jsonl') as f: rows=list(map(json.loads,f))
assert [r['i'] for r in rows]==list(range(96))
for i,name in enumerate(['Reserve','History','Conditional','Gate']):
    n=[r['counts'][i] for r in rows]
    d=[x-r['counts'][0] for x,r in zip(n,rows)]
    print(name,sum(n),sum(x==r['n'] for x,r in zip(n,rows)),sum(r['g'][i] for r in rows)/len(rows),sum(x>0 for x in d),sum(x<0 for x in d))
