import json
from statistics import mean
from stress import cases
rows=[json.loads(l) for l in open('stress07/stdout.txt')]
assert [[v['case'],v['items']] for v in rows]==json.loads(json.dumps(list(cases())))
def diff(r):return r['edge_guard'][1]-r['edge_guard'][0]
def count(r):return r['counts'][2]-r['counts'][1]
def wtl(data,key):
    return [sum((key(v)>1e-7)-(key(v)<-1e-7)==i for v in data) for i in (1,0,-1)]
for i in range(3):
    print(('corner','edge','guard')[i],sum(v['counts'][i] for v in rows),sum(v['counts'][i]==len(v['items']) for v in rows))
print('count W/T/L',wtl(rows,count))
for title,data in [('prefix',rows),('equal',[r for r in rows if count(r)==0]),('complete',[r for r in rows if r['pair_prefix']==len(r['items'])])]:
    print(title,len(data),wtl(data,diff),[mean(r['edge_guard'][i] for r in data) for i in (0,1)])
    if title=='complete':print(min(data,key=diff))
print('largest count loss',min(rows,key=count))
