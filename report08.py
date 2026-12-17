import json
from online import score,candidates,limit
from reserve import fresh
orders=dict(fresh())
values=[]
with open('diagnosis08.jsonl') as f:
    for row in map(json.loads,f):
        if row['status']!='witness':continue
        s=tuple(map(tuple,row['path']))
        items=orders[row['case']]
        assert len(s)==len(items)
        for k,p in enumerate(s):
            assert any(q==p for q,_ in candidates(s[:k],items[k]))
            limit(s[:k+1],0,8)
        values.append(score(s,45,16))
print(len(values),min(values),sum(x>=.2 for x in values))
