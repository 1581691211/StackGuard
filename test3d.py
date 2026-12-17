from contact3d import bracket,capacity
from bridge import B,solve
import numpy as np
def contains(pair,x):
    assert pair[0]-1e-7<=x<=pair[1]+1e-7,(pair,x)
single=[((0,0,0),(.4,.7,1))]
for mu in (.3,1.5):
    for angle in range(0,360,5):
        t=np.radians(angle)
        exact=min(mu,1/max(abs(np.cos(t))/.4,abs(np.sin(t))/.7))
        contains(bracket(single,[1],mu,angle),exact)
print('144 analytic single-box checks passed')
for case in (single*2, [((0,0,1),(1,1,2))], [((0,0,0),(1,1,1)),((.9,0,1),(2,1,2))]):
    try: capacity(case,[1]*len(case),.5,0)
    except ValueError: continue
    raise AssertionError('invalid layout accepted')
print('Overlap, floating and unbalanced cases rejected')
b=[((l,-.5,z),(r,.5,h)) for l,r,z,h in B]
m=[1,1,2]
for d,angle in [(1,0),(-1,180)]:
    ref=solve(B,m,1.5,d)[0]
    assert max(abs(np.array(bracket(b,m,1.5,angle))-ref))<1e-7
    print('planar',angle,ref)
# Offset bridge in y; transverse width of top is 0.8.
b[-1]=((0,-.3,1),(2,.5,2))
print('degrees inner16 outer16 inner32 outer32')
for deg in range(0,360,15):
    x,y=bracket(b,m,1.5,deg)
    p,q=bracket(b,m,1.5,deg,32)
    assert x-1e-7<=p<=q+1e-7 and q<=y+1e-7
    print(deg,*[round(v,8) for v in (x,y,p,q)])
    rotated=[((-r[1],l[0],l[2]),(-l[1],r[0],r[2])) for l,r in b]
    assert abs(capacity(rotated,m,1.5,deg+90,32)-p)<1e-7
print('24 rotation and cone refinement checks passed')
b[-1]=((0,-.4,1),(2,.4,2))
for deg in [0,90,180,270]:
    print('centred',deg,*bracket(b,m,1.5,deg,32))
