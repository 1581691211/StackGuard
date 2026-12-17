"""Frozen v0.7 comparison. Run python stress.py > results.jsonl."""
import random,json
from multiprocessing import Pool
from online import pack,verify,score
def run(pair):
    i,items=pair
    stacks=[pack(iter(items),p) for p in ('corner','edge','guard')]
    for s in stacks: verify(s,items)
    n=min(len(s) for s in stacks[1:])
    return dict(case=i,items=items,counts=list(map(len,stacks)),layouts=stacks,
                pair_prefix=n,edge_guard=[score(s[:n],45,16) for s in stacks[1:]])
def cases():
    r=random.Random(25408)
    for i in range(1,97):
        n=6 if i<=48 else 8
        shapes=[(1,1),(1,2),(1,3),(2,2),(2,3),(3,3)]
        yield i,tuple((*r.choice(shapes),r.randint(1,3),r.randint(1,10)) for _ in range(n))
if __name__=='__main__':
    with Pool(7) as pool:
        for data in pool.imap(run,cases()):print(json.dumps(data),flush=True)
