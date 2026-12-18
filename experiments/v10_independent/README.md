# V1.0 Independent Geometry, Direct SOCP, and MATLAB/Simulink Validation

## Scope and Protocol

- Independent geometry & mass-corner protocol: [PROTOCOL.md](PROTOCOL.md) (seed `2026121801`, 10 synthetic layouts: 2 chains, 2 bridges, 2 separated multi-component stacks, 2 near-edge stacks, 2 partial-corner rest-failure stacks; independent of V0.9 orders and the 4 development geometries).
- Single-axis elasto-viscoplastic dynamic proxy protocol: [matlab/dynamic_protocol.md](../../matlab/dynamic_protocol.md) (29 frozen cases) and [DYNAMIC_STRESS_PROTOCOL.md](DYNAMIC_STRESS_PROTOCOL.md) (48 exploratory burst-excitation cases, equal 6-simulation budget per method/setting).
- Active online policy baseline remains **V0.9** (`b13b47a`). No real transport safety or industrial throughput claim is made from these synthetic fixtures or reduced single-axis proxy simulations.

## 1. Held-Out Geometry & Direct Circular Coulomb SOCP Verification

Replay command: `python verify_independent10.py` (verifies `validation.jsonl` witnesses and corner brackets).

- **Exactness & rest rejection**:
  - Both the 0° grid (`validation.jsonl`, 128 directions) and 11.25° offset grid (`validation_offset.jsonl`, 128 directions) achieved **0 mismatches (> 1e-7 g)** across all five exact methods (`full`, `ground`, `split_ground`, `unit`, `split_unit`).
  - Both designed partial-corner rest-failure layouts (`rest_failure_0`, `rest_failure_1`) were consistently rejected by all exact methods and by direct circular Coulomb SOCP (CVXPY / Clarabel).
  - **732 primal unit-load witnesses** replayed with maximum equilibrium residual `8.88e-16` and minimum ray coefficient `0.0` ([witness_check.json](witness_check.json)).
  - **1,280 circular-cone SOCP corners** per grid solved with **0 non-optimal statuses**, and every corner satisfied `inner <= circular <= outer` within `2e-6 g` ([corner_brackets.jsonl](corner_brackets.jsonl)).
- **Computational cost & honest mixed/negative findings**:
  - 0° grid totals (128 directions): `full` **5,120 LPs / 33.113 s**, `ground` **1,792 LPs / 11.708 s**, `split_ground` **1,664 LPs / 9.942 s**, `unit` **2,312 LPs / 14.032 s**, `split_unit` **2,184 LPs / 11.998 s**, heuristic `search` **1,472 LPs / 8.914 s**.
  - 11.25° offset grid totals (128 directions): `full` **5,120 LPs / 39.568 s**, `ground` **1,792 LPs / 13.333 s**, `split_ground` **1,664 LPs / 11.433 s**, `unit` **2,348 LPs / 16.403 s**, `split_unit` **2,220 LPs / 14.476 s**, heuristic `search` **1,476 LPs / 11.105 s**.
  - **Key finding**: On these held-out layouts, **`split_ground` (contact-component splitting + analytic ground screening) was the fastest exact method** (~67% fewer LPs and ~70% less wall time than `full`), whereas `unit` and `split_unit` required **more LPs and wall time than `split_ground`** because unit-increment screening overhead was not recovered on non-ground boxes in these fixtures.
  - The budget-limited coordinate `search` heuristic showed 0 overestimates (>1e-7 g) and 0 rejected false-accepts on these 10 fixtures, though it provides no general safety guarantee.

## 2. Controlled Single-Box Dynamic Proxy & MATLAB/Simulink R2026b Execution

Executed on **MATLAB 26.2.0.3468271 (R2026b) Update 2** (MATLAB Online, Linux x86_64) via [build_stackguard_dynamic.m](../../matlab/build_stackguard_dynamic.m) and [run_stackguard_dynamic.m](../../matlab/run_stackguard_dynamic.m), generating the verified model [stackguard_dynamic_proxy_v10.slx](../../matlab/results/stackguard_dynamic_proxy_v10.slx) and archived run log [matlab_run_log.txt](../../matlab/results/matlab_run_log.txt) (license ID redacted).

- **Verified MATLAB Online toolbox entitlements**: `MATLAB`, `Simulink`, `Optimization Toolbox`, `Global Optimization Toolbox`, `Simscape`, `Simscape Multibody`, `Robotics System Toolbox`, `Simulink 3D Animation`, `Stateflow`, `Control System Toolbox`, `Reinforcement Learning Toolbox`, `Parallel Computing Toolbox`.
- **Frozen 29-case suite** ([matlab/results/dynamic_matlab_results.csv](../../matlab/results/dynamic_matlab_results.csv) vs [matlab/dynamic_python_reference.csv](../../matlab/dynamic_python_reference.csv)):
  - All analytic no-yield checks (`analytic_fast`, `analytic_slow`) and supercritical positive control (`positive_control`, `73.665 mm` slip) passed.
  - Cross-engine parity (Python `solve_ivp` vs Simulink `.slx` `ode45`, total Simulink sim time `4.26 s`):
    - `max |Δpeak_force| = 2.884e-4 N`
    - `max |Δpeak_slip| = 4.441e-8 m`
    - `max |Δfinal_slip| = 4.437e-8 m`
    - `max |Δpeak_disp| = 5.079e-8 m`
  - Outcomes identical across engines: `12/29` slip onsets (`11/28` below static threshold + `1` positive control), `1/29` proxy failure (> 5 mm, only `positive_control`; largest sub-static slip `4.305 mm` in `stiffness_0.5`).
- **Exploratory 48-case burst stress comparison** ([matlab/stress_results/dynamic_matlab_results.csv](../../matlab/stress_results/dynamic_matlab_results.csv) vs [matlab/dynamic_stress_python_reference.csv](../../matlab/dynamic_stress_python_reference.csv)):
  - Cross-engine parity (total Simulink sim time `4.95 s`):
    - `max |Δpeak_force| = 2.079e-4 N`
    - `max |Δpeak_slip| = 2.908e-7 m`
    - `max |Δfinal_slip| = 2.908e-7 m`
    - `max |Δpeak_disp| = 2.738e-7 m`
  - Equal-budget (6 simulations/setting) max simulated plastic slip (all 48 onset > 0.01 mm, **0/48 exceeded 5 mm proxy failure threshold**):
    - **Setting 0** (`k=4000, zeta=0.03, mu=0.40`): Gemini `3.960 mm` > deterministic physics `3.771 mm` = adaptive search `3.771 mm` > random `3.101 mm`.
    - **Setting 1** (`k=8000, zeta=0.15, mu=0.45`): Gemini `1.715 mm` > deterministic physics `1.644 mm` = adaptive search `1.644 mm` > random `1.514 mm`.
  - Limitation: Developmental single-axis model with synthetic parameters and only 2 settings; does not establish general GenAI superiority or physical carton failure.

## 3. Next Stage Enabled by Verified Toolboxes

With **Simscape Multibody**, **Robotics System Toolbox**, **Simulink 3D Animation**, and **Optimization Toolbox** now verified available in MATLAB Online R2026b, the next stage can move beyond the single-axis proxy to:
1. **3D multi-box Simscape Multibody contact & tipping validation** against the omnidirectional quasi-static acceleration disk (comparing inner/SOCP/outer bounds against 3D sliding and rocking failure).
2. **Closed-loop official #254 integration** with Robotics System Toolbox / Sim3D robot palletizing trajectory verification and equal-budget failure-discovery benchmarking.
