import json
from statistics import mean
from reserve import fresh,cases
R=[json.loads(x) for x in open('test071/stdout.txt')]
assert [v['case'] for v in R]==[15]+list(range(97,193))
assert not set(dict(cases()).values()).intersection(dict(fresh()).values())
print('case 15',R.pop(0)['counts'])
def wtl(values):
    return [sum(int(v>1e-7)-int(v< -1e-7)==i for v in values) for i in (1,0,-1)]
for i in range(3):
    print(i,sum(r['counts'][i] for r in R),sum(r['counts'][i]==r['requested'] for r in R))
for j in [0,1]:
    print('count vs',j,wtl([r['counts'][2]-r['counts'][j] for r in R]))
for data in [R,[r for r in R if r['k']==r['requested']]]:
    print(len(data),[mean(r['capacities'][i] for r in data) for i in range(3)])
    for j in [0,1]:
        print('strength vs',j,wtl([r['capacities'][2]-r['capacities'][j] for r in data]))
