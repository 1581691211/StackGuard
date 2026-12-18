"""Freeze and integrate single-box dynamic proxy scenarios for MATLAB parity."""

import argparse
import csv
import math
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

G = 9.81
ROOT = Path('matlab')
CASE_FILE = ROOT/'dynamic_cases.csv'
REFERENCE = Path('experiments/v10_independent/dynamic_python_reference.csv')


def scenarios():
    rows = []
    def add(case_id, profile, ratio, duration, zeta, mass=2.0, stiffness=8000.0,
            mu=.4, eta=10.0, hold=.6):
        rows.append(dict(case_id=case_id, profile=profile, mass=mass, k=stiffness,
                         zeta=zeta, mu=mu, eta=eta, peak_g=ratio*mu,
                         duration=duration, hold=hold, dt=.0005))
    add('analytic_fast','ramp',.2,.015,0,mu=1.2)
    add('analytic_slow','ramp',.2,.16,0,mu=1.2)
    for ratio in (.55,.75,.9):
        for tr in (.015,.10,.35):
            for zeta in (.03,.15):
                add(f'ramp_{ratio:g}_{tr:g}_{zeta:g}','ramp',ratio,tr,zeta)
    for tr in (.035,.10,.35):
        for zeta in (.03,.15):
            add(f'pulse_{tr:g}_{zeta:g}','pulse',.9,tr,zeta)
    for factor in (.5,2):
        add(f'stiffness_{factor:g}','ramp',.9,.015,.03,stiffness=8000*factor)
    add('positive_control','ramp',1.15,.10,.15,hold=.8)
    return rows


def freeze():
    rows = scenarios()
    if CASE_FILE.exists():
        assert read_cases()==rows, 'Frozen cases differ from generator'
    else:
        with CASE_FILE.open('w',newline='',encoding='utf-8') as dst:
            writer = csv.DictWriter(dst,rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
    print(f'{len(rows)} fixed scenarios: {CASE_FILE}')


def read_cases():
    with CASE_FILE.open(newline='',encoding='utf-8') as src:
        return [{k:v if k in ('case_id','profile') else float(v) for k,v in row.items()}
                for row in csv.DictReader(src)]


def input_signal(case):
    t_end = case['duration']+case['hold']
    steps = round(t_end/case['dt'])
    t = np.linspace(0,t_end,steps+1)
    phase = t/case['duration']
    if case['profile']=='ramp':
        shape = np.minimum(phase,1)
    elif case['profile']=='pulse':
        shape = np.where(phase<=1,np.sin(np.pi*phase),0)
    elif case['profile']=='burst':
        shape = np.where(phase<=1,np.sin(2*np.pi*case['cycles']*phase),0)
    else:
        raise ValueError('Unknown input profile')
    return t,G*case['peak_g']*shape


def simulate(case, max_step_factor=1):
    m,k,zeta,mu,eta = [case[key] for key in ('mass','k','zeta','mu','eta')]
    c = 2*zeta*math.sqrt(m*k)
    fy = mu*m*G
    times,input_acc = input_signal(case)
    def contact(v,e):
        trial = k*e+c*v
        rate = np.sign(trial)*np.maximum(abs(trial)-fy,0)/(eta+c)
        return trial-c*rate,rate
    def ode(t,state):
        v,e,_ = state
        force,plastic_rate = contact(v,e)
        return [np.interp(t,times,input_acc)-force/m,v-plastic_rate,plastic_rate]
    solution = solve_ivp(ode,(0,times[-1]),[0,0,0],t_eval=times,rtol=1e-7,atol=1e-9,
                         max_step=case['dt']*max_step_factor)
    if not solution.success:
        raise RuntimeError(solution.message)
    v,e,p = solution.y
    force,_ = contact(v,e)
    q = e+p
    peak_force = float(max(abs(force)))
    peak_slip = float(max(abs(p)))
    peak_displacement = float(max(abs(q)))
    analytic = None
    if case['case_id'].startswith('analytic'):
        theta = math.sqrt(k/m)*case['duration']
        analytic = m*G*case['peak_g']*(1+2*abs(math.sin(theta/2))/theta)
        assert abs(peak_force-analytic)/analytic<.005 and peak_slip<1e-8
    return dict(case_id=case['case_id'],static_ratio=case['peak_g']/mu,
                peak_force_n=peak_force,peak_force_ratio=peak_force/fy,
                peak_slip_m=peak_slip,final_slip_m=float(p[-1]),peak_displacement_m=peak_displacement,
                slip_onset=int(peak_slip>1e-5),proxy_failure=int(peak_slip>.005),
                analytic_force_n=analytic)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--freeze',action='store_true')
    arguments = parser.parse_args()
    if arguments.freeze:
        freeze()
        return
    cases = read_cases()
    results = [simulate(case) for case in cases]
    assert next(r for r in results if r['case_id']=='positive_control')['proxy_failure']
    REFERENCE.parent.mkdir(parents=True,exist_ok=True)
    with REFERENCE.open('w',newline='',encoding='utf-8') as dst:
        writer = csv.DictWriter(dst,results[0].keys())
        writer.writeheader()
        writer.writerows(results)
    safe = [r for r in results if r['static_ratio']<1]
    print(len(results),'cases;',sum(r['proxy_failure'] for r in safe),
          'proxy slip failures under static threshold out of',len(safe))


if __name__=='__main__':
    main()
