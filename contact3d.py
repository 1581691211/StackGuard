"""Axis-aligned boxes in metres, bottom and top corners, g=1."""
from itertools import product
import numpy as np
from scipy.optimize import linprog

def capacity(boxes, masses, mu, angle, sides=16, outer=False):
    """Maximum pallet acceleration in g along angle (degrees from +x)."""
    boxes=np.asarray(boxes,float)
    m=np.asarray(masses,float)
    n=len(m)
    if (boxes.shape!=(n,2,3) or m.shape!=(n,) or n==0 or
        not np.isfinite(boxes).all() or not np.isfinite(m).all() or
        min(m)<=0 or not np.isfinite([mu,angle]).all() or mu<0 or
        not isinstance(sides,int) or sides<4 or sides%4):
        raise ValueError("Invalid geometry, mass or cone parameters")
    low,high=boxes[:,0],boxes[:,1]
    centre=(low+high)/2
    if np.any(low>=high) or min(low[:,2])<0:
        raise ValueError("Invalid dimensions or elevation")
    phi=2*np.pi*(np.arange(sides)+.5*outer)/sides
    radius=mu/(np.cos(np.pi/sides) if outer else 1)
    rays=np.stack([radius*np.cos(phi),radius*np.sin(phi),np.ones(sides)],axis=1)
    blocks=[]
    for i in range(n):
        for j in range(n+1):
            if i==j: continue
            lo=low[i] if j==n else np.maximum(low[i],low[j])
            hi=high[i] if j==n else np.minimum(high[i],high[j])
            if j<n and np.all(hi-lo>1e-10): raise ValueError("Overlap")
            if abs(low[i,2]-(0 if j==n else high[j,2]))>1e-10: continue
            if min((hi-lo)[:2])<=1e-10: continue
            for x,y in product([lo[0],hi[0]],[lo[1],hi[1]]):
                point=np.array([x,y,low[i,2]])
                W=np.zeros((n,6,sides))
                for k,sign in [(i,1),(j,-1)]:
                    if k<n:
                        W[k,:3]=sign*rays.T
                        W[k,3:]=sign*np.cross(point-centre[k],rays).T
                blocks.append(W.reshape(6*n,sides))
    theta=np.deg2rad(angle)
    b=np.zeros((n,6)); b[:,2]=m
    a=np.zeros_like(b); a[:,:2]=-m[:,None]*[np.cos(theta),np.sin(theta)]
    A=np.column_stack(blocks+[a.ravel()])
    c=np.zeros(A.shape[1]); c[-1]=-1
    # A stack may need acceleration to balance. Reject it even if the peak LP succeeds.
    for bound in (0,None):
        r=linprog(c,A_eq=A,b_eq=b.ravel(),bounds=[(0,None)]*(len(c)-1)+[(0,bound)],
                  method='highs',options={'dual_feasibility_tolerance':1e-9,'primal_feasibility_tolerance':1e-9})
        if r.status==2 and bound==0: raise ValueError("No equilibrium at rest")
        if not r.success: raise RuntimeError(r.message)
        if max(abs(A@r.x-b.ravel()))>1e-7 or min(r.x)<-1e-7: raise ArithmeticError("Residual")
    dual=r.eqlin.marginals
    if max(A.T@dual-c)>1e-7 or abs(b.ravel()@dual-r.fun)>1e-7: raise ArithmeticError("Dual")
    return r.x[-1]

def bracket(boxes,masses,mu,angle,sides=16):
    return tuple(capacity(boxes,masses,mu,angle,sides,o) for o in (False,True))
