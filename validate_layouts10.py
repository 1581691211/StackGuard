"""Freeze held-out synthetic geometries before evaluating any solver."""

import json
from pathlib import Path
import random

SEED = 2026121801
PATH = Path('experiments/v10_independent/layouts.json')


def generate():
    rng = random.Random(SEED)
    rows = []

    def add(case, family, boxes, intervals=None):
        if intervals is None:
            masses = [rng.uniform(1,5) for _ in boxes]
            intervals = [[round(.75*m,6),round(1.25*m,6)] for m in masses]
        rows.append(dict(id=case, family=family, boxes=boxes, intervals=intervals,
                         mu=round(rng.uniform(.45,.8),6)))

    for i in range(2):
        size = rng.uniform(.65,.9)
        h = rng.uniform(.18,.28)
        boxes = []
        for j in range(4+i):
            s = size-.065*j
            offset = rng.uniform(-.018,.018)
            boxes.append(((-s/2+offset,-s/2,j*h),(s/2+offset,s/2,(j+1)*h)))
        add(f'chain_{i}','connected',boxes)

    for i in range(2):
        # Two separated piers, a shared slab, and a narrow off-center top box.
        w = rng.uniform(.27,.38)
        span = rng.uniform(.8,1.05)
        h = rng.uniform(.22,.32)
        offset = rng.uniform(-.06,.06)
        boxes = [((0,0,0),(w,.55,h)),((span-w,0,0),(span,.55,h)),
                 ((0,0,h),(span,.55,h+.18)),
                 ((span/2-.13+offset,.08,h+.18),(span/2+.13+offset,.47,h+.53))]
        add(f'bridge_{i}','connected',boxes)

    for i in range(2):
        h = rng.uniform(.22,.33)
        w = rng.uniform(.36,.5)
        boxes = [((0,0,0),(w,w,h)),((.03,.03,h),(w-.03,w-.03,2*h)),
                 ((w+.15,0,0),(2*w+.15,w,.8*h)),
                 ((w+.18,.03,.8*h),(2*w+.12,w-.03,1.8*h)),
                 ((w+.21,.06,1.8*h),(2*w+.09,w-.06,2.8*h))]
        add(f'separate_{i}','disconnected',boxes)

    for i in range(2):
        eps = rng.uniform(.003,.014)
        x = .8-eps
        h = rng.uniform(.22,.32)
        # Upper pair COM stays barely within the bottom-middle support
        # regardless of the independent positive masses.
        boxes = [((0,0,0),(.8,.6,h)),((x-.25,.02,h),(x+.25,.58,2*h)),
                 ((x+.6*eps-.1,.12,2*h),(x+.6*eps+.1,.48,3*h))]
        add(f'edge_{i}','near_boundary',boxes)

    for i in range(2):
        eps = rng.uniform(.009,.018)
        x = .8-eps
        h = rng.uniform(.20,.30)
        # At all-low, combined upper COM shifts by eps/2. At the high
        # top mass and low middle mass it shifts beyond eps.
        boxes = [((0,0,0),(.8,.6,h)),((x-.24,.02,h),(x+.24,.58,2*h)),
                 ((x+1.5*eps-.1,.12,2*h),(x+1.5*eps+.1,.48,3*h))]
        add(f'rest_failure_{i}','rest_failure',boxes,[[1,2],[2,3],[1,6]])
    return dict(seed=SEED, split='held_out_synthetic', cases=rows)


if __name__ == '__main__':
    PATH.parent.mkdir(parents=True, exist_ok=True)
    data = generate()
    if PATH.exists():
        assert json.loads(PATH.read_text(encoding='utf-8')) == json.loads(json.dumps(data))
        print(f'{PATH} already frozen; unchanged')
    else:
        PATH.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
        print(f'Frozen {len(data["cases"])} layouts at {PATH}')
