"""Fixed mathematical feasibility probe, independent of online policy tuning."""

import json
import platform
from time import perf_counter

import numpy as np
import scipy

from bridge import B
from directional10 import disk_bounds


def fixtures():
    yield 'single_friction', [((0, 0, 0), (0.4, 0.7, 1))], [1], 0.3, 0.3
    yield 'single_tilt', [((0, 0, 0), (0.4, 0.7, 1))], [1], 1.5, 0.4
    yield 'zero_friction', [((0, 0, 0), (0.4, 0.7, 1))], [1], 0.0, 0.0
    bridge = [((l, -0.5, z), (r, 0.5, h)) for l, r, z, h in B]
    yield 'bridge_center', bridge[:-1] + [((0, -0.4, 1), (2, 0.4, 2))], [1, 1, 2], 1.5, None
    yield 'bridge_offset', bridge[:-1] + [((0, -0.3, 1), (2, 0.5, 2))], [1, 1, 2], 1.5, None
    # First three archived, verified offline witnesses by case ID; no selection by score.
    with open('diagnosis08.jsonl', encoding='utf-8') as source:
        witnesses = sorted((row for row in map(json.loads, source) if row['status'] == 'witness'),
                           key=lambda row: row['case'])
    for row in witnesses[:3]:
        stack = row['path']
        boxes = [((x/5, y/5, z/5), ((x+a)/5, (y+b)/5, (z+h)/5)) for x,y,z,a,b,h,m in stack]
        yield f"witness_{row['case']}", boxes, [p[-1] for p in stack], 0.75, None


def main():
    print(json.dumps(dict(type='environment', python=platform.python_version(), numpy=np.__version__,
                          scipy=scipy.__version__, platform=platform.platform(),
                          baseline='b13b47a4000acece126e929d5fc2acc156cee031')))
    for name, boxes, masses, mu, exact in fixtures():
        last = None
        for count in (4, 8, 16, 32):
            start = perf_counter()
            result = disk_bounds(boxes, masses, mu, directions=count, sides=16)
            if last is not None:
                assert result['lower'] >= last['lower'] - 1e-7
                assert result['upper'] <= last['upper'] + 1e-7
            if exact is not None:
                assert result['lower'] - 1e-7 <= exact <= result['upper'] + 1e-7
            print(json.dumps(dict(type='result', case=name, directions=count, sides=16,
                                  mu=mu, masses=masses, boxes=boxes, analytic=exact,
                                  elapsed_s=perf_counter()-start, **result)), flush=True)
            last = result
        # Independent angular/cone refinement, not a continuous-angle ground truth.
        ref = disk_bounds(boxes, masses, mu, directions=64, sides=32)
        assert ref['lower'] >= last['lower'] - 1e-7
        assert ref['upper'] <= last['upper'] + 1e-7
        if exact is not None:
            assert ref['lower'] - 1e-7 <= exact <= ref['upper'] + 1e-7
        print(json.dumps(dict(type='reference', case=name, directions=64, sides=32, **ref)), flush=True)


if __name__ == '__main__':
    main()
