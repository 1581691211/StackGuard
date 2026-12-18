"""Replay unit feasibility witnesses and check cone inclusion per mass corner."""

import json
from pathlib import Path

import numpy as np

from contact3d import capacity
from robust3d10 import wrench_matrix

ROOT = Path('experiments/v10_independent')


def read_records(path):
    with path.open(encoding='utf-8-sig') as source:
        return list(map(json.loads,source))


def main():
    cases = {c['id']:c for c in json.loads((ROOT/'layouts.json').read_text())['cases']}
    rows = read_records(ROOT/'validation.jsonl')
    matrices = {}
    solved = 0
    max_residual = 0.0
    max_cone_error = 0.0
    for row in rows:
        if row['type']!='direction':
            continue
        case = cases[row['case']]
        full_group = list(range(len(case['boxes'])))
        evidence = [dict(group=full_group,checks=row['results']['unit']['evidence'])]
        evidence.extend(row['results']['split_unit']['evidence'])
        for group in evidence:
            key = (row['case'],row['outer'],tuple(group['group']))
            if key not in matrices:
                matrices[key] = wrench_matrix([case['boxes'][i] for i in group['group']],
                                               case['mu'],16,row['outer'])
            matrix = matrices[key]
            for check in group['checks']:
                if check['status']!='feasible':
                    continue
                x = np.zeros(matrix.shape[1])
                for j,value in check['nonzero_coefficients']:
                    x[j] = value
                load = np.zeros((len(group['group']),6))
                load[check['box'],:3] = (*check['acceleration'],1)
                residual = float(max(abs(matrix@x-load.ravel())))
                max_residual = max(max_residual,residual)
                max_cone_error = max(max_cone_error,float(-min(x)))
                assert residual<=1e-8 and min(x)>=-1e-9
                solved += 1
    output = ROOT/'witness_check.json'
    output.write_text(json.dumps(dict(feasible_witnesses=solved,max_equilibrium_residual=max_residual,
                                      max_negative_ray_coefficient=max_cone_error),indent=2)+'\n')
    count = 0
    with (ROOT/'corner_brackets.jsonl').open('w',encoding='utf-8') as result:
        for row in rows:
            if row['type']!='socp':
                continue
            case = cases[row['case']]
            for ref in row['results']:
                m = ref['mass']
                inner = capacity(case['boxes'],m,case['mu'],row['angle'],16,False)
                outer = capacity(case['boxes'],m,case['mu'],row['angle'],16,True)
                assert inner-2e-6<=ref['value']<=outer+2e-6
                result.write(json.dumps(dict(case=row['case'],angle=row['angle'],mass=m,
                                             inner=inner,socp=ref['value'],outer=outer))+'\n')
                count += 1
    print(f'Replayed {solved} primal unit-load witnesses, checked {count} corner brackets')


if __name__=='__main__':
    main()
