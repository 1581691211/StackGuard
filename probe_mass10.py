"""A frozen, small development benchmark of directional mass-corner pruning."""

import json
import platform

import numpy as np
import scipy

from robust3d10 import worst_capacity


def fixtures():
    narrow = [((0,0,0),(.2,1,.5)),((.5,0,0),(2.5,1,.5)),((0,.3,.5),(2.4,.7,1.1))]
    yield 'narrow_bridge', narrow, [(.5,16),(1,4),(1,4)], .7
    separated = [((0,0,0),(.2,.2,.8))]
    separated.extend(((.4,0,.2*i),(1.2,.8,.2*(i+1))) for i in range(4))
    yield 'two_columns', separated, [(1,3)]*5, .75
    connected = [((0,0,0),(.4,.8,.3)),((.6,0,0),(1,.8,.3)),((0,0,.3),(1,.8,.5)),
                 ((.3,.2,.5),(.7,.6,.7)),((.4,.3,.7),(.6,.5,1.3))]
    yield 'connected_bridge', connected, [(1,3)]*5, .75
    with open('diagnosis08.jsonl',encoding='utf-8') as source:
        first = next(row for row in map(json.loads,source) if row['status']=='witness')
    layout = first['path']
    boxes = [((x/5,y/5,z/5),((x+a)/5,(y+b)/5,(z+h)/5)) for x,y,z,a,b,h,m in layout]
    yield f"witness_{first['case']}", boxes, [(m*.9,m*1.1) for *_,m in layout], .75


def main():
    print(json.dumps(dict(type='environment', python=platform.python_version(), numpy=np.__version__,
                          scipy=scipy.__version__, directions=list(range(0,360,45)),sides=16,outer=False)))
    methods = ('full','ground','split_ground','unit')
    for name,boxes,intervals,mu in fixtures():
        for angle in range(0,360,45):
            # Alternate measurement order, no shared LP cache between methods.
            shift = (angle//45) % len(methods)
            results = {}
            for method in methods[shift:]+methods[:shift]:
                results[method] = worst_capacity(boxes,intervals,mu,angle,mode=method)
            reference = results['full']['value']
            assert all(abs(r['value']-reference)<1e-7 for r in results.values())
            print(json.dumps(dict(type='result',case=name,boxes=boxes,intervals=intervals,mu=mu,
                                  angle=angle,results=results)),flush=True)


if __name__ == '__main__':
    main()
