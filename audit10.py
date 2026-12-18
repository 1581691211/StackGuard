"""Reproduce selected DeepSeek review claims without changing V0.9 policies."""

from itertools import product
import json
import math
import platform

import numpy as np
import scipy
from scipy.integrate import solve_ivp

from bridge import solve
from contact3d import bracket, capacity
from directional10 import disk_bounds
from robust import robust


def report(kind, **values):
    print(json.dumps(dict(kind=kind, **values)), flush=True)


def audit_oblique():
    boxes = [((0,0,0),(.4,.4,1)), ((2.6,2.6,0),(3,3,1)), ((0,0,1),(3,3,2.1))]
    for top_mass in (4, 1000):
        masses = [1, 1, top_mass]
        axial = disk_bounds(boxes, masses, 1, directions=4, sides=16)
        diagonal = disk_bounds(boxes, masses, 1, directions=8, sides=16)
        assert axial['lower'] <= diagonal['upper'] + 1e-7
        assert diagonal['lower'] <= axial['upper'] + 1e-7
        ratio_bounds = [axial['sampled_inner_min']/diagonal['upper'],
                        axial['sampled_inner_min']/diagonal['lower']]
        assert ratio_bounds[0] > 1.1
        report('oblique', boxes=boxes, masses=masses, axial=axial, diagonal=diagonal,
               ratio_bounds=ratio_bounds, support_fraction=2*.4*.4/9)


def audit_mass():
    planar = [(0,1,0,1),(.1,.9,1,2)]
    limits = [(1,3)]*2
    corners = [(m, solve(planar,m,1,1)[0]) for m in product(*limits)]
    trimmed = robust(planar, limits, 1, 1)
    full = robust(planar, limits, 1, 1, False)
    assert trimmed[3] == [0] and abs(trimmed[0] - full[0]) < 1e-7
    assert corners[2][1] > corners[0][1]
    report('planar_nondecreasing_ground', boxes=planar, limits=limits, corners=corners,
           reduced=trimmed, full=full)

    boxes = [((0,0,0),(.2,1,.5)), ((.5,0,0),(2.5,1,.5)), ((0,.3,.5),(2.4,.7,1.1))]
    values = [(m, capacity(boxes,[m,2,2],.7,0), capacity(boxes,[m,2,2],.7,90))
              for m in (.5,1,2,4,8,16)]
    assert values[-1][1] < values[0][1]
    report('narrow_ground', boxes=boxes, sweep=values, x_independent_threshold=.2/.5)

    # Direct verification of the componentwise 3D ground-mass pruning theorem.
    cases = [('narrow_bridge', boxes, [(.5,16),(1,4),(1,4)], .7),
             ('wide_stack', [((0,0,0),(1,1,.5)),((.2,.2,.5),(.8,.8,1.3))],
              [(1,3),(1,3)], .75),
             ('offset_bridge', [((0,-.5,0),(1,.5,1)),((1.3,-.5,0),(2.3,.5,1)),
                                ((0,-.3,1),(2,.5,2))], [(1,3),(1,3),(1,4)], 1.5)]
    for label, layout, intervals, mu in cases:
        low = tuple(lo for lo,_ in intervals)
        for angle in (0,45,90,135,180,225,270,315):
            direction = np.abs([math.cos(math.radians(angle)), math.sin(math.radians(angle))])
            for outer in (False,True):
                cap = {m:capacity(layout,m,mu,angle,16,outer) for m in product(*intervals)}
                u = cap[low]
                eligible = []
                for i,(p,q) in enumerate(layout):
                    if p[2] == 0 and np.all(u*direction+1e-8 < np.array([q[0]-p[0],q[1]-p[1]])/(q[2]-p[2])):
                        eligible.append(i)
                retained = {m:v for m,v in cap.items() if all(m[i]==low[i] for i in eligible)}
                expected = min(cap.values())
                reduced = min(retained.values())
                assert abs(expected-reduced) < 1e-7
                report('ground_pruning', case=label, boxes=layout, intervals=intervals, mu=mu,
                       angle=angle, outer=outer, all_low=u, eligible=eligible,
                       full=len(cap), reduced=len(retained), capacity=reduced, error=abs(expected-reduced))


def audit_ramp():
    omega = 2*math.pi
    for theta in (.0628, .314, .628, 1.257, math.pi, 2*math.pi, 4*math.pi):
        ramp_time = theta/omega
        stop = ramp_time+4*math.pi/omega
        def dynamics(t, y):
            return [y[1], min(t/ramp_time,1)-omega**2*y[0]]
        solution = solve_ivp(dynamics,(0,stop),[0,0],rtol=1e-11,atol=1e-13,dense_output=True)
        assert solution.success
        peak = float(max(omega**2*solution.sol(np.linspace(0,stop,20001))[0]))
        analytic = 1+2*abs(math.sin(theta/2))/theta
        assert abs(analytic-peak) < 1e-6
        report('ramp', theta=theta, numeric=peak, analytic=analytic,
               error=abs(analytic-peak))


if __name__ == '__main__':
    report('environment', python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
           baseline='b13b47a4000acece126e929d5fc2acc156cee031')
    audit_oblique()
    audit_mass()
    audit_ramp()
