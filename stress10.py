"""Development-only, equal-budget permutation stress test of frozen Reserve."""

import argparse
import json
import random
from pathlib import Path
from time import perf_counter

from directional10 import disk_bounds
from online import MU, W, D, H, candidates, verify, score
from pilot09 import uniform
from reserve import choose

SEED = 110254
BUDGET = 4
ROOT = Path('experiments/v10_reopen')


def development_orders():
    rng = random.Random(SEED)
    orders = []
    while len(orders) < 3:
        items = [(*rng.choice(uniform)[:3], rng.randint(1, 10)) for _ in range(6)]
        if len(set(items)) == len(items) and sum(a*b*h for a,b,h,m in items) <= W*D*H:
            orders.append(items)
    return orders


def make_brief():
    return dict(seed=SEED, budget=BUDGET, pallet=[W,D,H], cases=development_orders())


def permutations(items, case, proposals):
    ids = tuple(range(len(items)))
    rng = random.Random(SEED + 100 + case)
    random_orders = []
    while len(random_orders) < BUDGET:
        p = tuple(rng.sample(ids, len(ids)))
        if p not in random_orders:
            random_orders.append(p)
    def volume(i):
        return items[i][0] * items[i][1] * items[i][2]

    heuristic_orders = []
    for key in (volume, lambda i: -volume(i), lambda i: items[i][3],
                lambda i: -items[i][2], lambda i: -items[i][3], lambda i: items[i][2]):
        p = tuple(sorted(ids, key=key))
        if p not in heuristic_orders:
            heuristic_orders.append(p)
        if len(heuristic_orders) == BUDGET:
            break
    if len(heuristic_orders) != BUDGET:
        raise ValueError(f'Insufficient distinct heuristic permutations for case {case}')
    gen_orders = [tuple(row['permutation']) for row in proposals[case]['proposals']]
    if len(gen_orders) != BUDGET or len(set(gen_orders)) != BUDGET or any(sorted(p) != list(ids) for p in gen_orders):
        raise ValueError(f'Invalid generated permutations for case {case}')
    return dict(random=random_orders, heuristic=heuristic_orders, gemini=gen_orders)


def evaluate(items, permutation):
    order = tuple(items[i] for i in permutation)
    stack = ()
    failure = None
    start = perf_counter()
    # The online decision receives only the current stack and arriving item.
    for item in order:
        p = choose(stack, item)
        if p is None:
            failure = dict(item=item, reason='equilibrium' if next(candidates(stack,item),None)
                           else 'geometry')
            break
        stack += (p,)
    elapsed = perf_counter() - start
    verify(stack, order)
    boxes = [((x/5,y/5,z/5),((x+a)/5,(y+b)/5,(z+h)/5)) for x,y,z,a,b,h,m in stack]
    bounds = disk_bounds(boxes, [p[-1] for p in stack], MU, directions=8, sides=16)
    return dict(packed=len(stack), requested=len(order), lower=bounds['lower'], upper=bounds['upper'],
                sampled_min=score(stack,45,16), decision_s=elapsed, layout=stack,
                order=order, permutation=permutation, failure=failure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--brief', action='store_true')
    args = parser.parse_args()
    brief = make_brief()
    if args.brief:
        print(json.dumps(brief, indent=2))
        return
    with (ROOT / 'gemini_permutations.json').open(encoding='utf-8-sig') as source:
        proposals = json.load(source)
    if [row['case'] for row in proposals] != list(range(len(brief['cases']))):
        raise ValueError('Generated case IDs must match the brief')
    for case, items in enumerate(brief['cases']):
        for method, orders in permutations(items, case, proposals).items():
            for p in orders:
                print(json.dumps(dict(case=case, method=method, **evaluate(items,p))), flush=True)


if __name__ == '__main__':
    main()
