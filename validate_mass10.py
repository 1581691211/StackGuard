"""Held-out geometry validation: polyhedral screening and direct SOCP."""

from itertools import product
import argparse
import json
import math
from pathlib import Path
import platform
from time import perf_counter

import cvxpy as cp
import numpy as np
import scipy
from scipy.spatial import ConvexHull

from circular3d10 import CircularCapacity
from contact3d import capacity
from robust3d10 import worst_capacity

MODES = ('full','ground','split_ground','unit','split_unit','search')
ANGLES = tuple(range(0,360,45))
PATH = Path('experiments/v10_independent/layouts.json')


def output(**record):
    print(json.dumps(record),flush=True)


def search(boxes, intervals, mu, angle, outer):
    """Cached coordinate descent under a fixed distinct-corner budget."""
    start = perf_counter()
    low = tuple(lo for lo,_ in intervals)
    current = low
    cache = {}
    budget = min(2**len(intervals),2*len(intervals)+1)
    def evaluate(m):
        if m not in cache:
            cache[m] = capacity(boxes,m,mu,angle,16,outer)
        return cache[m]
    evaluate(current)
    for _ in range(2):
        for i,(lo,hi) in enumerate(intervals):
            candidate = list(current)
            candidate[i] = hi if current[i]==lo else lo
            candidate = tuple(candidate)
            if candidate not in cache and len(cache)==budget:
                continue
            if evaluate(candidate)<evaluate(current)-1e-8:
                current = candidate
    return dict(value=min(cache.values()),corners=len(cache),lp_calls=2*len(cache),
                unit_checks=0,elapsed_s=perf_counter()-start,budget=budget)


def method(boxes,intervals,mu,angle,outer,mode):
    start = perf_counter()
    try:
        result = search(boxes,intervals,mu,angle,outer) if mode=='search' else worst_capacity(
            boxes,intervals,mu,angle,16,outer,mode,record_evidence=True)
        return dict(status='accepted',**result)
    except ValueError as error:
        if str(error) != 'No equilibrium at rest':
            raise
        return dict(status='rejected',elapsed_s=perf_counter()-start)


def hull_radius(radial):
    vectors = np.array([[math.cos(math.radians(a)),math.sin(math.radians(a))] for a in ANGLES])
    points = np.vstack((np.zeros((1,2)),np.array(radial)[:,None]*vectors))
    if np.linalg.matrix_rank(points,tol=1e-10)<2:
        return 0.0
    facets = ConvexHull(points).equations
    return float(max(0,min(-facets[:,2]/np.linalg.norm(facets[:,:2],axis=1))))


def validate(case):
    case_id = case['id']
    boxes,intervals,mu = [case[k] for k in ('boxes','intervals','mu')]
    corners = list(product(*intervals))
    circular = CircularCapacity(boxes,mu)
    rest = []
    for mass in corners:
        poly = {}
        for outer in (False,True):
            try:
                capacity(boxes,mass,mu,0,16,outer)
                poly[str(outer)] = True
            except ValueError as error:
                if str(error)!='No equilibrium at rest':
                    raise
                poly[str(outer)] = False
        reference = circular.rest(mass)
        accepted = reference['value'] is not None
        rest.append(dict(mass=mass,inner=poly['False'],outer=poly['True'],reference=reference))
        assert not poly['False'] or accepted
        assert not accepted or poly['True']
    output(type='rest',case=case_id,corners=rest)
    valid = all(r['reference']['value'] is not None for r in rest)
    if not valid:
        for outer in (False,True):
            results = {mode:method(boxes,intervals,mu,0,outer,mode) for mode in MODES}
            assert all(results[m]['status']==results['full']['status'] for m in MODES[:-1])
            output(type='rejected',case=case_id,outer=outer,angle=0,results=results)
        return
    assert all(r['inner'] and r['outer'] for r in rest)
    radial = dict(inner=[],outer=[],socp=[])
    for angle in ANGLES:
        shift = ANGLES.index(angle)%len(MODES)
        methods = MODES[shift:]+MODES[:shift]
        peak = []
        start = perf_counter()
        for mass in corners:
            result = circular.peak(mass,angle)
            assert result['value'] is not None
            peak.append(dict(mass=mass,**result))
        elapsed = perf_counter()-start
        true = min(p['value'] for p in peak)
        radial['socp'].append(true)
        output(type='socp',case=case_id,angle=angle,results=peak,elapsed_s=elapsed,value=true)
        for outer in (False,True):
            results = {mode:method(boxes,intervals,mu,angle,outer,mode) for mode in methods}
            ref = results['full']['value']
            for m in MODES[:-1]:
                assert results[m]['status']=='accepted' and abs(results[m]['value']-ref)<=1e-7
            assert results['search']['value'] >= ref-1e-7
            assert ref >= true-2e-6 if outer else ref <= true+2e-6
            reference_by_mass = {tuple(p['mass']):p['value'] for p in peak}
            for corner in results['full']['corner_values']:
                reference_value = reference_by_mass[tuple(corner['mass'])]
                assert corner['value'] >= reference_value-2e-6 if outer else corner['value'] <= reference_value+2e-6
            radial['outer' if outer else 'inner'].append(ref)
            output(type='direction',case=case_id,angle=angle,outer=outer,results=results,reference_socp=true)
    output(type='disk',case=case_id,lower=hull_radius(radial['inner']),upper=min(radial['outer']),
           socp_lower=hull_radius(radial['socp']),socp_upper=min(radial['socp']),radial=radial)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offset',type=float,default=0.0)
    args = parser.parse_args()
    ANGLES = tuple(a+args.offset for a in ANGLES)
    data = json.loads(PATH.read_text(encoding='utf-8'))
    output(type='environment',seed=data['seed'],python=platform.python_version(),numpy=np.__version__,
           scipy=scipy.__version__,cvxpy=cp.__version__,angle_offset=args.offset)
    for case in data['cases']:
        validate(case)
