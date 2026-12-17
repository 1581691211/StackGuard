import json
from statistics import mean
rows=[json.loads(line) for line in open('test07/stdout.txt')]
assert len(rows)==54
for r in (rows[:18],rows[18:]):
    for i in range(3):
        s=r[i::3]
        print(s[0]['policy'],sum(v['packed'] for v in s),sum(v['requested'] for v in s),mean(v['minimum'] for v in s))
    for a,b,c in zip(r[::3],r[1::3],r[2::3]):
        print(a['case'],c['common'],*[round(x['minimum'],5) for x in (a,b,c)],b['layout']==c['layout'])
