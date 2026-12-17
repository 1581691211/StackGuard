"""Compare three policies without using upcoming items to make a decision."""
from online import candidates,limit,place,verify,score,W,D
from stress import cases
from multiprocessing import Pool
import random,json

def room(stack,z):
    # Largest free rectangle at level z with no box protruding above it.
    top=[0]*W
    best=0
    for y in range(D):
        for x in range(W):
            busy=any(i<=x<i+a and j<=y<j+b and k+h>z for i,j,k,a,b,h,_ in stack)
            top[x]=0 if busy else top[x]+1
            for u in range(x+1):
                best=max(best,(x-u+1)*min(top[u:x+1]))
    return best

def choose(s,item):
    e=place(s,item,'edge')
    if e is None:return None
    z=e[2]
    keep=room(s+(e,),z)
    opts=[]
    for p,support in candidates(s,item):
        S=s+(p,)
        if p[2]!=z or room(S,z)<keep:continue
        try: val=score(S)
        except ValueError as ex:
            if str(ex)!='No equilibrium at rest':raise
            continue
        opts.append(((-round(val,8),-support,p[1],p[0]),p))
    return min(opts)[1]

def simulate(pair):
    i,items=pair
    stacks=[]
    for rule in ('edge','guard','reserve'):
        s=()
        for item in items:
            p=choose(s,item) if rule=='reserve' else place(s,item,rule)
            if p is None:break
            s+=(p,)
        verify(s,items)
        stacks.append(s)
    n=min(map(len,stacks))
    return dict(case=i,requested=len(items),counts=list(map(len,stacks)),k=n,
                capacities=[score(s[:n],45,16) for s in stacks],reserve=stacks[-1])
def fresh():
    rng=random.Random(7254)
    for i in range(97,193):
        yield i,tuple((*rng.choice([(1,1),(1,2),(1,3),(2,2),(2,3),(3,3)]),
                        rng.randint(1,3),rng.randint(1,10)) for _ in range(6 if i<=144 else 8))
if __name__=='__main__':
    with Pool(7) as pool:
        for r in pool.imap(simulate,[list(cases())[14]]+list(fresh())):print(json.dumps(r),flush=True)
