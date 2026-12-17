"""One-step geometry forecasts. No access to actual suffix or order length."""
from reserve import choose
from online import candidates,limit,score,verify
from stress import cases
from multiprocessing import Pool
import random,json
uniform=[(a,b,h,1) for a in range(1,4) for b in range(a,4) for h in range(1,4)]
history=sorted((*p[:3],1) for _,items in cases() for p in items)

def forecast(s,item,base,draws):
    if base is None:return None
    opts=[]
    for p,r in candidates(s,item):
        if p[2]!=base[2]:continue
        S=s+(p,)
        fits=sum(weight for q,weight in draws if next(candidates(S,q),None))
        opts.append(((-fits,p!=base,-r,p),p))
    for _,p in sorted(opts):
        try:limit(s+(p,),0,8)
        except ValueError as e:
            if str(e)!='No equilibrium at rest':raise
            continue
        return p
    raise AssertionError

def run(pair):
    i,items=pair
    stacks=[]
    for pool in (None,uniform,history):
        rng=random.Random(90000+i)
        s=()
        for item in items:
            p=choose(s,item)
            if pool:
                from collections import Counter
                draws=Counter(rng.choices(pool,k=36))
                p=forecast(s,item,p,list(draws.items()))
            if p is None:break
            s+=(p,)
        verify(s,items)
        stacks.append(s)
    k=min(map(len,stacks))
    return dict(case=i,n=len(items),counts=list(map(len,stacks)),g=[score(s[:k],45,16) for s in stacks])

def orders():
    rng=random.Random(90254)
    for i in range(96):
        yield i,tuple((*rng.choice(uniform)[:3],rng.randint(1,10)) for _ in range(6+i%2*2))
if __name__=='__main__':
    with Pool(7) as workers:
        for row in workers.imap(run,orders()):print(json.dumps(row),flush=True)
