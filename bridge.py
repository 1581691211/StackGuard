"""2D horizontal contacts, centered masses, no side contacts. Units g=1."""
import numpy as np
from scipy.optimize import linprog
from itertools import product

def solve(boxes,m,mu,d,method='highs-ds'):
    # boxes: left,right,bottom,top. Shared force rays (T,N)=(+/-mu,1).
    n=len(m)
    cols=[]; labels=[]
    load=np.zeros((n,3)); load[:,0]=-d*np.array(m)
    rhs=np.zeros_like(load); rhs[:,1]=m
    for i,(l,r,z,h) in enumerate(boxes):
        for j,(a,b,c,t) in enumerate(boxes+[(l,r,-1,0)]):
            if abs(z-t)>1e-9 or min(r,b)-max(l,a)<1e-9: continue
            for x in [max(l,a),min(r,b)]:
                for f in [-mu,mu]:
                    col=np.zeros_like(load)
                    for k,s in [(i,1),(j,-1)]:
                        if k==n: continue
                        L,R,Z,H=boxes[k]
                        col[k]=s*np.array([f,1,x-(L+R)/2-(z-(Z+H)/2)*f])
                    cols.append(col.ravel()); labels.append((i,j,x,f))
    A=np.array(cols+[load.ravel()]).T
    res=linprog(np.r_[np.zeros(len(cols)),-1],A_eq=A,b_eq=rhs.ravel(),method=method,
                options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
    assert res.success,res.message
    assert np.max(abs(A@res.x-rhs.ravel()))<1e-7 and res.x.min()>-1e-8
    assert np.max(A.T@res.eqlin.marginals-np.r_[np.zeros(len(cols)),-1])<1e-7
    assert abs(rhs.ravel()@res.eqlin.marginals-res.fun)<1e-7
    return -res.fun,[(i,j,x,f*v,v) for (i,j,x,f),v in zip(labels,res.x) if v>1e-8]

B=[(0,1,0,1),(1.3,2.3,0,1),(0,2,1,2)]
E=[(-.41,-.01,0,.3),(.01,.41,0,.3),(-.12,.18,.3,.6)]
V=[(-.3,.3,0,.4),(-.2,.2,.4,.8),(-.15,.15,.8,1)]
def run(title,b,m,mu):
    vals=[]
    for d in (1,-1):
        a,forces=solve(b,m,mu,d)
        assert abs(a-solve(b,m,mu,d,'highs-ipm')[0])<1e-7
        vals.append(a)
        if title=='math':
            print('direction',d,'upper,lower (ground=3), x, T, N')
            for row in forces: print(*[round(v,8) for v in row])
    print(title,m,mu,*np.round(vals,9))
    return np.array(vals)
if __name__=='__main__':
    for mu in (.25,1.5):
        assert np.allclose(run('single',[(0,1,0,1)],[1],mu),min(mu,1))
    a=run('math',B,[1,1,2],1.5)
    assert np.allclose(a,run('scaled',B,[3,3,6],1.5))
    assert np.allclose(a[::-1],run('mirror',[(-r,-l,z,h) for l,r,z,h in B],[1,1,2],1.5))
    run('engineering',E,[5,5,8],.4)
    for b in [V,[V[0],(-.24,.16,.4,.8),(-.24,.06,.8,1)],[V[0],(-.16,.24,.4,.8),(-.06,.24,.8,1)]]:
        v=np.min([run('stack',b,m,.8) for m in product([8,12],[5,9],[3,5])],axis=0)
        print('robust multiplier',min(v/[.6,.45]))
    print('bridge minima',np.min([run('vertex',B,m,1.5) for m in product([.8,1.2],[.8,1.2],[1,3])],axis=0))
    same=[(-2,2,0,1),(-.5,.5,1,2),(-.5,.5,2,3)]
    for m,v in [([1,3,1],2/3),([2,1,2],3/7)]:
        assert np.allclose(run('sameCOM',same,m,1.5),v)
