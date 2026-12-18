"""Equal-evaluation-budget developmental stress search of the proxy model."""

import argparse
import csv
import json
from pathlib import Path
import math
import random
from time import perf_counter

from dynamic10 import ROOT as MATLAB_ROOT, simulate

ROOT = Path('experiments/v10_independent')
SEED = 2026121802
BUDGET = 6
SETTINGS = (dict(mass=2,k=4000,zeta=.03,mu=.4,eta=10),
            dict(mass=2,k=8000,zeta=.15,mu=.45,eta=10))


def check(p):
    r,f,cycles = p
    if not (.6<=r<=.95 and .6<=f<=1.4 and int(cycles)==cycles and 1<=cycles<=5):
        raise ValueError(f'Invalid scenario {p}')


def make_case(setting,method,index,p):
    check(p)
    ratio,frequency,cycles = p
    case = dict(SETTINGS[setting],case_id=f'{setting}_{method}_{index}',profile='burst',
                peak_g=ratio*SETTINGS[setting]['mu'],hold=.6,cycles=cycles,dt=.0005)
    fn = math.sqrt(case['k']/case['mass'])/(2*math.pi)
    case['duration'] = cycles/(frequency*fn)
    return case


def evaluate(setting,method,index,p,rationale=None):
    case = make_case(setting,method,index,p)
    ratio,frequency,cycles = p
    start = perf_counter()
    result = simulate(case)
    row = dict(setting=setting,method=method,index=index,r=ratio,f_ratio=frequency,
               cycles=cycles,rationale=rationale,elapsed_s=perf_counter()-start,**result)
    print(json.dumps(row),flush=True)
    return row


def fixed_sequences(setting):
    rng = random.Random(SEED+setting)
    uniform = [(rng.uniform(.6,.95),rng.uniform(.6,1.4),rng.randint(1,5)) for _ in range(BUDGET)]
    physics = [(.95,f,5) for f in (.8,.9,1.0,1.1,1.2)]+[(.95,1.,3)]
    return uniform,physics


def adaptive(setting):
    best = evaluate(setting,'adaptive',0,(.8,1.,3))
    for i,(index,value) in enumerate(((0,.95),(2,5),(1,.8),(1,1.2),(1,.9)),start=1):
        p = [best['r'],best['f_ratio'],best['cycles']]
        p[index] = value
        row = evaluate(setting,'adaptive',i,p)
        if row['peak_slip_m']>best['peak_slip_m']:
            best = row


def main():
    text = (ROOT/'gemini_dynamic_proposals.json').read_text(encoding='utf-8-sig').strip()
    proposals = json.loads(text)
    assert [row['setting'] for row in proposals] == [0,1]
    for setting,row in enumerate(proposals):
        gen = row['proposals']
        perms = [(p['r'],p['f_ratio'],p['cycles']) for p in gen]
        assert len(perms)==len(set(perms))==BUDGET
        for p in perms:
            check(p)
        for method,seq in zip(('random','physics'),fixed_sequences(setting)):
            for i,p in enumerate(seq):
                evaluate(setting,method,i,p)
        adaptive(setting)
        for i,p in enumerate(perms):
            evaluate(setting,'gemini',i,p,gen[i]['rationale'])


def export_matlab():
    rows = [json.loads(l) for l in (ROOT/'dynamic_stress.jsonl').read_text(encoding='utf-8-sig').splitlines()]
    assert len(rows)==48
    cases = [make_case(r['setting'],r['method'],r['index'],(r['r'],r['f_ratio'],r['cycles'])) for r in rows]
    with (MATLAB_ROOT/'dynamic_stress_cases.csv').open('w',encoding='utf-8',newline='') as dst:
        writer = csv.DictWriter(dst,cases[0].keys())
        writer.writeheader()
        writer.writerows(cases)
    fields = ('case_id','static_ratio','peak_force_n','peak_force_ratio','peak_slip_m',
              'final_slip_m','peak_displacement_m','slip_onset','proxy_failure','analytic_force_n')
    with (MATLAB_ROOT/'dynamic_stress_python_reference.csv').open('w',encoding='utf-8',newline='') as dst:
        writer = csv.DictWriter(dst,fields,extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export-matlab',action='store_true')
    args = parser.parse_args()
    if args.export_matlab:
        export_matlab()
    else:
        main()
