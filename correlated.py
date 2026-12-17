from pilot09 import uniform,forecast,choose,verify,score,Pool,random,json
from collections import Counter
def orders(seed,n):
    rng=random.Random(seed)
    for i in range(n):
        seq=[]
        for k in range(6+i%2*2):
            shape=seq[-1][:2] if k and rng.random()<.65 else rng.choice(uniform)[:2]
            seq.append((*shape,rng.randint(1,3),rng.randint(1,10)))
        yield i,tuple(seq)
training=[s for _,s in orders(1001,96)]
history=sorted((*p[:3],1) for s in training for p in s)
conditional={q[:2]:sorted((*b[:3],1) for s in training for a,b in zip(s,s[1:]) if a[:2]==q[:2]) for q in uniform}
def run(pair):
    i,items=pair
    stacks=[]
    for mode in range(4):
        s=()
        rng=random.Random(9000+i)
        for item in items:
            p=choose(s,item)
            if p is None:break
            if mode:
                pool=history if mode==1 else conditional[item[:2]]
                q=forecast(s,item,p,list(Counter(rng.choices(pool,k=36)).items()))
                if mode!=3 or score(s+(q,))+1e-8>=score(s+(p,)):p=q
            s+=(p,)
        verify(s,items)
        stacks.append(s)
    k=min(map(len,stacks))
    return dict(i=i,n=len(items),counts=list(map(len,stacks)),g=[score(s[:k],45,16) for s in stacks])
if __name__=='__main__':
    with Pool(7) as pool:
        for r in pool.imap(run,orders(1002,96)): print(json.dumps(r),flush=True)
