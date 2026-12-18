"""Developmental mass-corner screening for the fixed 3D contact model.

The established positive-mass LP stays in contact3d. Unit load feasibility
requires zero load on other boxes, so its contact matrix is built separately.
"""

from itertools import product
import math
from time import perf_counter

import numpy as np
from scipy.optimize import linprog

from contact3d import capacity

GEOMETRY_TOL = 1e-10
SCREEN_GUARD = 1e-8


def contacts(boxes):
    """Return contact rectangles, using the same geometry as contact3d."""
    boxes = np.asarray(boxes, dtype=float)
    low, high = boxes[:,0], boxes[:,1]
    n = len(boxes)
    for i in range(n):
        for j in range(n+1):
            if i == j:
                continue
            lo = low[i] if j == n else np.maximum(low[i],low[j])
            hi = high[i] if j == n else np.minimum(high[i],high[j])
            level = 0 if j == n else high[j,2]
            if abs(low[i,2]-level) <= GEOMETRY_TOL and min((hi-lo)[:2]) > GEOMETRY_TOL:
                yield i,j,lo,hi


def wrench_matrix(boxes, mu, sides, outer):
    boxes = np.asarray(boxes, dtype=float)
    n = len(boxes)
    centers = boxes.mean(axis=1)
    phi = 2*np.pi*(np.arange(sides)+.5*outer)/sides
    radius = mu / (math.cos(math.pi/sides) if outer else 1)
    rays = np.array([radius*np.cos(phi),radius*np.sin(phi),np.ones(sides)]).T
    columns = []
    for upper,lower,lo,hi in contacts(boxes):
        for x,y in product((lo[0],hi[0]),(lo[1],hi[1])):
            point = np.array([x,y,boxes[upper,0,2]])
            wrench = np.zeros((n,6,sides))
            for index,sign in ((upper,1),(lower,-1)):
                if index < n:
                    wrench[index,:3] = sign*rays.T
                    wrench[index,3:] = sign*np.cross(point-centers[index],rays).T
            columns.append(wrench.reshape(6*n,sides))
    return np.column_stack(columns)


def unit_feasible(matrix, index, acceleration, evidence=None):
    """Feasibility of the increment's load on one box, zero load on others."""
    load = np.zeros((matrix.shape[0]//6,6))
    load[index,:3] = (*acceleration,1.0)
    rhs = load.ravel()
    result = linprog(np.zeros(matrix.shape[1]), A_eq=matrix, b_eq=rhs,
                     bounds=(0,None), method='highs',
                     options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
    if result.status == 2:
        if evidence is not None:
            evidence.append(dict(box=index,acceleration=list(acceleration),status='infeasible'))
        return False
    if not result.success:
        raise RuntimeError(result.message)
    residual = float(np.max(abs(matrix@result.x-rhs)))
    minimum = float(min(result.x))
    if residual > 1e-8 or minimum < -1e-9:
        raise ArithmeticError('Unit-load residual')
    if evidence is not None:
        evidence.append(dict(box=index,acceleration=list(acceleration),status='feasible',
                             residual=residual,min_coefficient=minimum,columns=matrix.shape[1],
                             nonzero_coefficients=[[int(i),float(result.x[i])] for i in np.flatnonzero(result.x)]))
    return True


def independent_components(boxes):
    """Box-contact components share no force variable, except fixed ground."""
    groups = [{i} for i in range(len(boxes))]
    for i,j,_,_ in contacts(boxes):
        if j == len(boxes):
            continue
        a = next(g for g in groups if i in g)
        b = next(g for g in groups if j in g)
        if a is not b:
            a.update(b)
            groups.remove(b)
    return [sorted(group) for group in groups]


def worst_capacity(boxes, intervals, mu, angle, sides=16, outer=False, mode='unit', record_evidence=False):
    """Worst directional capacity and actual evaluation counts for one method.

    A retained rest-infeasible corner rejects the layout. All other corners
    follow by nonnegative load addition and interpolation in exact arithmetic.
    """
    if mode not in ('full','ground','unit','split_ground','split_unit'):
        raise ValueError('Unknown method')
    if not len(boxes) or len(boxes) != len(intervals) or any(not (0<lo<=hi and np.isfinite([lo,hi]).all()) for lo,hi in intervals):
        raise ValueError('Invalid mass intervals')
    start = perf_counter()
    if mode in ('split_ground','split_unit'):
        geometry = np.asarray(boxes,dtype=float)
        if geometry.shape != (len(boxes),2,3) or not np.isfinite(geometry).all() or np.any(geometry[:,0]>=geometry[:,1]):
            raise ValueError('Invalid geometry')
        for i,j in product(range(len(boxes)),repeat=2):
            if i<j and np.all(np.minimum(geometry[i,1],geometry[j,1])-np.maximum(geometry[i,0],geometry[j,0]) > GEOMETRY_TOL):
                raise ValueError('Overlap')
        groups = independent_components(boxes)
        method = 'unit' if mode == 'split_unit' else 'ground'
        results = [worst_capacity([boxes[i] for i in group],[intervals[i] for i in group],
                                  mu,angle,sides,outer,method,record_evidence) for group in groups]
        return dict(value=min(r['value'] for r in results),
                    corners=sum(r['corners'] for r in results),
                    unit_checks=sum(r['unit_checks'] for r in results),lp_calls=sum(r['lp_calls'] for r in results),
                    groups=groups, fixed=[group[i] for group,r in zip(groups,results) for i in r['fixed']],
                    evidence=[dict(group=group,checks=r['evidence']) for group,r in zip(groups,results)] if record_evidence else None,
                    elapsed_s=perf_counter()-start)
    low = tuple(lo for lo,_ in intervals)
    cache = {}
    def evaluate(m):
        if m not in cache:
            cache[m] = capacity(boxes,m,mu,angle,sides,outer)
        return cache[m]
    upper = evaluate(low)
    direction = np.array([math.cos(math.radians(angle)),math.sin(math.radians(angle))])
    fixed = []
    for i,(p,q) in enumerate(boxes):
        if mode != 'full' and p[2] == 0 and np.all(upper*abs(direction)+SCREEN_GUARD <
                np.subtract(q[:2],p[:2])/(q[2]-p[2])):
            fixed.append(i)
    ground_fixed = list(fixed)
    checks = 0
    evidence = [] if record_evidence else None
    if mode == 'unit':
        remaining = [i for i,(lo,hi) in enumerate(intervals) if i not in fixed and lo<hi]
        if remaining:
            matrix = wrench_matrix(boxes,mu,sides,outer)
            for i in remaining:
                checks += 1
                if unit_feasible(matrix,i,(0,0),evidence):
                    checks += 1
                    if unit_feasible(matrix,i,(upper+SCREEN_GUARD)*direction,evidence):
                        fixed.append(i)
    choices = [(lo,) if i in fixed or lo == hi else (lo,hi) for i,(lo,hi) in enumerate(intervals)]
    value, worst = min((evaluate(m),m) for m in product(*choices))
    return dict(value=value, worst=worst, all_low=upper, fixed=sorted(fixed),
                ground_fixed=ground_fixed, corners=len(cache), unit_checks=checks,
                lp_calls=2*len(cache)+checks, evidence=evidence,
                corner_values=[dict(mass=m,value=v) for m,v in cache.items()]
                if record_evidence and mode=='full' else None,
                elapsed_s=perf_counter()-start)
