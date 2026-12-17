"""Online pallet layout benchmark. One grid unit = 0.2 m."""
from itertools import product
from functools import lru_cache
import json
from contact3d import capacity
W,D,H=4,3,6
MU=.75
def candidates(stack,item):
    w,d,h,m=item
    for a,b in sorted({(w,d),(d,w)}):
        for x,y in product(range(W-a+1),range(D-b+1)):
            under=[]
            for i,j,k,u,v,t,_ in stack:
                area=max(0,min(x+a,i+u)-max(x,i))*max(0,min(y+b,j+v)-max(y,j))
                if area: under.append((k+t,area))
            z=max((k for k,_ in under),default=0)
            support=sum(s for k,s in under if k==z)/(a*b) if z else 1.
            if z+h<=H and support>=.60:
                yield (x,y,z,a,b,h,m),support

@lru_cache(maxsize=20000)
def limit(stack,angle,sides):
    boxes=[((x/5,y/5,z/5),((x+a)/5,(y+b)/5,(z+h)/5)) for x,y,z,a,b,h,m in stack]
    return capacity(boxes,[p[-1] for p in stack],MU,angle,sides)

def score(stack,step=90,sides=8):
    return min(limit(stack,t,sides) for t in range(0,360,step))

def place(stack,item,policy):
    options=[]
    for p,s in candidates(stack,item):
        x,y,z,a,b,h,m=p
        dist=(2*x+a-W)**2+(2*y+b-D)**2
        S=stack+(p,)
        try:
            # capacity() rejects layouts with no static equilibrium.
            limit(S,0,8)
        except ValueError as e:
            if str(e)!='No equilibrium at rest': raise
            continue
        key={'corner':(z,y,x),'support':(z,-s,dist),'guard':(z,),'edge':(z,-s,y,x)}[policy]
        if policy=='guard':key+=( -round(score(S),8),-s,y,x)
        options.append((key,p))
    return min(options)[1] if options else None

def pack(items,policy):
    s=()
    for item in items:
        p=place(s,item,policy)
        if p is None:break
        s+=(p,)
    return s

A,B,C,D1,E,F=(2,2,2,4),(2,1,2,3),(3,2,1,5),(1,2,3,3),(2,2,1,2),(3,1,1,2)
CASES=[(A,A,C,B,E),(C,C,D1,B,A),(A,B,D1,E,F,C),(F,C,A,D1,B,E),(B,A,E,C,D1,F),(E,D1,A,C,F,B)]
def verify(s,items):
    for i,(x,y,z,a,b,h,m) in enumerate(s):
        u,v,t,q=items[i]
        assert sorted((u,v))==sorted((a,b)) and (t,q)==(h,m)
        assert min(x,y,z)>=0 and x+a<=W and y+b<=D and z+h<=H
        for X,Y,Z,U,V,T,_ in s[:i]:
            assert x+a<=X or X+U<=x or y+b<=Y or Y+V<=y or z+h<=Z or Z+T<=z

if __name__=='__main__':
    import random
    rng=random.Random(254)
    extra=[tuple(rng.sample([A,B,C,D1,E,F],6)) for _ in range(12)]
    for i,items in enumerate(CASES+extra,1):
        runs={p:pack(iter(items),p) for p in ('corner','edge','guard')}
        k=min(map(len,runs.values()))
        for p,s in runs.items():
            verify(s,items)
            q=s[:k]
            vals=[limit(q,t,16) for t in range(0,360,45)]
            assert min(vals)>=-1e-8 and max(vals)<=MU+1e-7
            print(json.dumps(dict(case=i,policy=p,requested=len(items),packed=len(s),
                volume=sum(a*b*h for x,y,z,a,b,h,m in s),common=k,
                common_height=max(z+h for x,y,z,a,b,h,m in q),
                minimum=min(vals),directions=vals,layout=s)),flush=True)
