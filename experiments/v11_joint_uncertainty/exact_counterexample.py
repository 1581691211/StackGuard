"""Exact rational replay of the constructed bridge counterexample.

Default mode verifies a stored primal/dual certificate using only Fraction.
Option --generate searches for witnesses using SciPy and SymPy, then verifies
the resulting rational values. Generation is unnecessary for verification.
"""
import json
import sys
from fractions import Fraction as F
from itertools import product
from pathlib import Path

FILE = Path(__file__).with_name("exact_counterexample.json")
RAW_BOXES = [
    [["0","0","0"],["1","4","1"]],
    [["13/10","0","0"],["23/10","4","1"]],
    [["0","0","1"],["2","4","2"]],
]
BOXES = [[tuple(map(F,p)) for p in box] for box in RAW_BOXES]
M = (F(1),F(4),F(4))
MU_HIGH = F(3,2)
MU_LOW = F(6,5)
R = F(7,10)
N = len(M)
CENTERS = [tuple((lo[k]+hi[k])/2 for k in range(3)) for lo,hi in BOXES]


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def patches():
    for i,(lo,hi) in enumerate(BOXES):
        for j in range(N+1):
            if i==j:continue
            if j==N:
                if lo[2]!=0:continue
                x0,y0=lo[:2];x1,y1=hi[:2]
            else:
                low,high=BOXES[j]
                if lo[2]!=high[2]:continue
                x0,y0=max(lo[0],low[0]),max(lo[1],low[1])
                x1,y1=min(hi[0],high[0]),min(hi[1],high[1])
            if x0<x1 and y0<y1:
                yield i,j,(x0,x1),(y0,y1),lo[2]


def points():
    return [(i,j,(x,y,z)) for i,j,xs,ys,z in patches()
            for x,y in product(xs,ys)]


def wrench(i,j,p,force):
    w=[F(0)]*(6*N)
    for k,sign in ((i,1),(j,-1)):
        if k==N:continue
        v=force+cross(sub(p,CENTERS[k]),force)
        w[6*k:6*k+6]=[sign*x for x in v]
    return tuple(w)


def loads(ax,ay):
    return tuple(q for m in M for q in (m*ax,m*ay,m,F(0),F(0),F(0)))


def planar_problem():
    # Projection is onto x-z; moment row uses the negative y-moment.
    cols=[]
    for i,j,xs,_,z in patches():
        for x,tx in product(xs,(-MU_LOW,MU_LOW)):
            w=[F(0)]*(3*N)
            for k,sign in ((i,1),(j,-1)):
                if k==N:continue
                cx,_,cz=CENTERS[k]
                w[3*k:3*k+3]=[sign*tx,F(sign),sign*(x-cx-(z-cz)*tx)]
            cols.append(tuple(w))
    cols.append(tuple(q for m in M for q in (-m,F(0),F(0))))
    b=tuple(q for m in M for q in (F(0),m,F(0)))
    c=[F(0)]*(len(cols)-1)+[F(-1)]
    return cols,b,c


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def verify(data):
    assert data["boxes"]==RAW_BOXES
    assert list(map(F,data["masses"]))==list(M)
    assert F(data["mu_nominal"])==MU_HIGH and F(data["mu_reduced"])==MU_LOW
    force_points=points()
    seen=set()
    for witness in data["nominal_square_witnesses"]:
        a=tuple(map(F,witness["acceleration"]))
        assert a in set(product((-R,R),repeat=2)) and a not in seen
        seen.add(a)
        forces=[tuple(map(F,f)) for f in witness["forces_in_contact_point_order"]]
        assert len(forces)==len(force_points)
        net=[F(0)]*(6*N)
        for (i,j,p),f in zip(force_points,forces):
            assert len(f)==3 and f[2]>=0
            assert f[0]**2+f[1]**2 <= MU_HIGH**2*f[2]**2
            net=[x+y for x,y in zip(net,wrench(i,j,p,f))]
        assert tuple(net)==loads(*a)
    assert seen==set(product((-R,R),repeat=2))
    cols,b,c=planar_problem()
    dual=tuple(map(F,data["planar_dual_reduced_friction"]))
    assert len(dual)==len(b)
    for col,ci in zip(cols,c):
        assert dot(col,dual)<=ci
    upper=-dot(b,dual)
    assert upper==F(data["reduced_disk_upper"])==F(9,13)
    assert min(R,MU_LOW)>upper
    return {"nominal_disk_lower":str(R),"reduced_disk_upper":str(upper),
            "exact_shortcut_gap_at_least":str(min(R,MU_LOW)-upper),
            "verified_nominal_vertices":len(seen),"exact":True}


def generate():
    import numpy as np
    import sympy as sp
    from scipy.optimize import linprog
    ray_dirs=set()
    for k in range(21):
        t=F(k,20)
        u=(1-t*t)/(1+t*t);v=2*t/(1+t*t)
        for sx,sy in product((-1,1),repeat=2):
            ray_dirs.add((sx*u,sy*v))
    rays=sorted((MU_HIGH*x,MU_HIGH*y,F(1)) for x,y in ray_dirs)
    pts=points()
    cols=[wrench(i,j,p,ray) for i,j,p in pts for ray in rays]
    A=np.array(cols,float).T
    witnesses=[]
    for a in product((-R,R),repeat=2):
        b=loads(*a)
        result=linprog(np.zeros(len(cols)),A_eq=A,b_eq=np.array(b,float),
                       bounds=(0,None),method="highs")
        if not result.success:
            raise RuntimeError(result.message)
        active=np.flatnonzero(result.x>1e-10)
        # Reconstruct an exact basic solution from rational columns.
        mat=sp.Matrix([[sp.Rational(cols[j][k].numerator,cols[j][k].denominator)
                       for j in active] for k in range(len(b))])
        rhs=sp.Matrix([sp.Rational(q.numerator,q.denominator) for q in b])
        solution,params=mat.gauss_jordan_solve(rhs)
        assert not params.rows
        coeff=[F(int(q.p),int(q.q)) for q in solution]
        assert min(coeff)>=0
        forces=[[F(0)]*3 for _ in pts]
        for j,v in zip(active,coeff):
            i,k=divmod(int(j),len(rays))
            forces[i]=[x+v*y for x,y in zip(forces[i],rays[k])]
        witnesses.append(dict(acceleration=list(map(str,a)),
                              forces_in_contact_point_order=[list(map(str,f)) for f in forces]))
    cols,b,c=planar_problem()
    res=linprog(np.array(c,float),A_eq=np.array(cols,float).T,
                b_eq=np.array(b,float),bounds=(0,None),method="highs")
    assert res.success
    dual=[str(F(float(y)).limit_denominator(1000000)) for y in res.eqlin.marginals]
    data=dict(boxes=RAW_BOXES,masses=list(map(str,M)),mu_nominal=str(MU_HIGH),
              mu_reduced=str(MU_LOW),nominal_square_witnesses=witnesses,
              planar_dual_reduced_friction=dual,reduced_disk_upper="9/13")
    print(json.dumps(verify(data)))
    FILE.write_text(json.dumps(data,indent=2)+"\n")


if __name__=="__main__":
    if "--generate" in sys.argv:
        generate()
    else:
        print(json.dumps(verify(json.loads(FILE.read_text())),indent=2))
