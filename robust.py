"""Exact corner reduction for centred rectangles on horizontal supports."""
from itertools import product
from time import perf_counter
from bridge import solve, B, E, V
import numpy as np

def robust(boxes,limits,mu,d,prune=True):
    # Precondition: every corner is stable at rest. Verify separately before use.
    assert len(boxes)==len(limits) and all(0<l<=h for l,h in limits)
    lo=tuple(l for l,h in limits)
    cache={}
    def capacity(m):
        if m not in cache: cache[m]=solve(boxes,m,mu,d)[0]
        return cache[m]
    bound=capacity(lo)
    choices=[]; fixed=[]
    for i,((l,r,z,h),interval) in enumerate(zip(boxes,limits)):
        if prune and z==0 and bound+1e-8 < (r-l)/(h-z):
            choices.append((interval[0],)); fixed.append(i)
        else: choices.append(interval)
    a,m=min((capacity(m),m) for m in product(*choices))
    return a,m,len(cache),fixed

def cases():
    yield 'math', B,[(.8,1.2)]*2+[(1,3)],1.5
    yield 'engineering',E,[(4,6)]*2+[(6,10)],.4
    yield 'stack',V,[(8,12),(5,9),(3,5)],.8
    yield 'fallback',[(0,1,0,2)],[(1,2)],1.5
    for n in [3,5,7]:
        # Each lower rectangle is 1 wide, 0.6 high; centred bridge spans all.
        floor=[(1.1*i,1.1*i+1,0,.6) for i in range(n)]
        yield 'span'+str(n),floor+[(0,1.1*n-.1,.6,1.2)],[(1,2)]*n+[(n,2*n)],.75

    yield "high",B,[(1,2),(1,2),(1,3)],2.0
    yield "offset",[(0,1,0,1),(1.3,2.3,0,1),(.5,2.3,1,2.5)],[(1,2),(1,2),(3,6)],1.6
    yield "fallback4",[(0,1,0,.6),(1.1,2.1,0,.6),(2.2,3.2,0,.6),(0,3.2,.6,1.2)],[(1,2)]*3+[(3,6)],2.0
if __name__=='__main__':
    from platform import python_version
    import scipy
    print(python_version(),np.__version__,scipy.__version__)
    print('case direction full reduced capacity abs_error full_ms reduced_ms fixed_indices worst_retained_corner')
    for name,b,limits,mu in cases():
        # Every box centre is inside its support hull. For these specific
        # geometries rest feasibility follows by vertical load paths/splitting.
        for d in (1,-1):
            t=perf_counter()
            a,m,n,fixed=robust(b,limits,mu,d)
            u=perf_counter()
            ref,_,N,_=robust(b,limits,mu,d,False)
            v=perf_counter()
            assert N==2**len(b) and n==2**(len(b)-len(fixed))
            assert abs(ref-a)<1e-7
            print(name,d,N,n,round(a,9),abs(ref-a),round(1000*(v-u),2),round(1000*(u-t),2),fixed,m)
