# StackGuard: Certified Omnidirectional Stability, 3D Simscape Verification & Adaptive UR10e Palletizing

**MathWorks Global Student Challenge 2026 — Project #254 (*Adaptive Palletizing with Simulation Optimization*)**

> *"StackGuard enables a palletizing robot not only to fit variable boxes, but to know **when and in which direction** a stack will fail—and change its mind before placing."*

---

## 1. Overview & Closed-Loop Architecture

Standard heuristic palletizers check only gravity equilibrium or 4 axial directions (`0°/90°/180°/270°`). We prove mathematically—and verify in **3D Simscape Multibody (MATLAB R2026b)**—that 4-axis scoring can overestimate true omnidirectional horizontal acceleration capacity by up to **41.4%** (`1/cos 45°`) on legal axis-aligned stacks with diagonal support bands.

StackGuard closes the loop across **four integrated MATLAB/Simulink pillars**:

```mermaid
flowchart LR
    A["Variable Box Stream"] --> B["Online Palletizer + UR10e IK & Collision Check\n(Robotics System Toolbox)"]
    B --> C{"Native MATLAB LP Gate\nM·cos(Delta/2), 16-cone\n(Optimization Toolbox)"}
    C -- "Rejected (cert < a_req)" --> B
    C -- "Certified Safe" --> D["3D Multi-Body Oracle\n4-Corner Sphere Contact\n(Simscape Multibody)"]
    E["GenAI Semantic Hypothesis\n+ Local Refinement\n(Track C Stress Tester)"] --> D
    D -- "Slip / Tipping / Polar A_crit(theta,tau)" --> C
```

| Pillar | MATLAB/Simulink Toolboxes | Verified Evidence |
|---|---|---|
| **Certified Stability Gate** | `Optimization Toolbox` (`linprog`) + Python `CVXPY/Clarabel` SOCP cross-check | `≤ 7.23e-13 g` MATLAB-Python parity; `0.066 s` for 16 directions; 256 held-out direction solves & 732 primal witnesses (`≤ 8.88e-16` residual) |
| **3D Multi-Body Dynamic Oracle** | `Simscape`, `Simscape Multibody`, `Simulink`, `Stateflow` | 4-corner `Spherical Solid` patch proxy eliminating flat-face single-point degeneracy; `Spearman ρ = 1.000`, `MaxStep/2 ≤ 1.02%`, 16-dir polar calibration |
| **#254 Robot Execution Closed-Loop** | `Robotics System Toolbox` (`universalUR10e`) | 6 variable boxes placed with `0.00 mm` IK error, `0` collisions; real Box 5 gate rejection & replan; `diag_band` collapse (`6.64°`) turned into `0.00°` survival |
| **Equal-Budget GenAI Failure Discovery** | Pre-registered GenAI hypothesis families + local refinement on 3D Simscape | 96 real 3D Simscape runs (`B = 24/method`): `6/8` distinct `(layout, mode)` families (`2×` physics baseline), deepest breach `0.820 × M4`, `28/28` (`100%`) caught by StackGuard robust certificate |

---

## 2. Key Verified Results (MATLAB Online R2026b Update 2)

### 2.1 Analytic Self-Checks & 3D Simscape Multibody Calibration (Stage 1 & Stage 2)

Before multi-box calibration, the 4-corner `Spherical Solid` contact proxy (`ode23t`, `k = 5e6 N/m`, `ζ = 0.4`, `v_th = 1e-4 m/s`, `MaxStep = 1.5e-4 s`) passed mandatory analytic gates ([details](experiments/v10_simscape/README.md)):

- **SC1 (Coulomb Sliding & Invariance)**: Across `k ∈ {1e5, 1e6, 1e7}` and `v_th ∈ {1e-5, 1e-4, 1e-3}`, onset spread = **`0.62%`** (`< 2%` gate); total slip matched exact analytical `133.25 mm` within `+0.02%–0.72%`.
- **SC2 (Tall-Block Overturning & Housner Rocking)**: Quasi-static tipping `0.2543 g` (`+1.72%` vs `0.2500 g`); `2.0°` Housner free-rocking quarter-period `0.11271 s` (`k=1e6`) vs `0.11267 s` (`k=1e7`) (`0.04%` $k$-spread vs exact nonlinear ODE `0.11706 s`).
- **Stage 2 Full Calibration (4 Frozen Layouts × 3 Mass Points × Slow Ramp vs 0.2 s Pulse)**:
  - **E1 (No false-safe below `0.90·disk_lower`)**: **PASS** (`min A_ramp / disk_lower = 1.000`, 0 violations).
  - **E2 (Ramp within `[0.90, 1.15] · SOCP`)**: **PASS (`100.0%`, 16/16)**.
  - **E3 (4-Layout Rank Correlation)**: **PASS (`Spearman ρ = 1.000`, same weakest layout `edge_0_m20`)**.
  - **`MaxStep/2` Convergence (`75 µs` vs `150 µs`)**: **PASS (`0.47%–1.02%` across all 4 layouts, `< 5%` gate)**.

![Polar Calibration: SOCP vs 3D Simscape Multibody](matlab/simscape/stage2_results/fig_polar_calibration.png)

*Figure 1: 16-direction `diag_band` (left) and 8-direction `bridge_1` (right) polar calibration in MATLAB R2026b. The 3D Simscape ramp boundary (green) overlays the circular SOCP boundary (blue) across 360°, while the naive 4-axis circle (red dashed, `0.263 g`) visibly protrudes outside the physical safe region at `135°/315°` and the certified SOCP disk (blue dotted, `0.195 g`) stays strictly inside.*

![Quasi-Static vs Short Pulse & Rocking Ratchet](matlab/simscape/stage2_results/fig_ratchet_and_mass.png)

*Figure 2: Quasi-static SOCP vs 3D Simscape slow ramp and `0.2 s` short-pulse dynamic reserve (left), and sub-uplift (`0.85·disk_lower`) multi-pulse rocking-ratchet boundary verification (right).*

---

### 2.2 Track B: Official #254 UR10e Adaptive Palletizing Closed-Loop (`35.4 s`)

- **Native MATLAB `linprog` Gate Parity**: [stackguard_gate_lp.m](matlab/trackb/stackguard_gate_lp.m) matches Python `contact3d.py` within **`7.23e-13 g`** (`bridge_1`) and **`3.03e-13 g`** (`diag_band`, **`0.066 s`** for 16 directions).
- **6-Box Variable-Size UR10e Pick-and-Place (`a_req = 0.25 g`)**: All 6 boxes placed with **`0.00 mm` IK error** and **`0` collisions** (`checkCollision`), with actual UR10e horizontal end-effector acceleration `0.034–0.064 g` (`trapveltraj`). On **Box 5**, Candidate 1 (statically rest-feasible overhang, `cert = 0.1540 g < 0.25 g`) was **rejected by StackGuard and automatically replanned** to Candidate 2 (`cert = 0.5543 g`). Final 6-box stack verified in 3D Simscape at `0.25 g` (`270°`): **`max_tilt = 0.003°`, `max_slip = 0.03 mm` (SURVIVED)** ([sg_trackb_6box_final.slx](matlab/trackb/trackb_results/sg_trackb_6box_final.slx)).
- **Hero Replan Verification (`diag_band`, `315° @ 0.23 g`)**:
  - **Before Replan**: 4-axis heuristic = `0.2625 g` (false green light), StackGuard certificate = `0.1907 g` (rejects) → 3D Simscape **`max_tilt = 6.64°`, `slip = 72.4 mm` (`TOPPLED`)**.
  - **After StackGuard Replan**: Certificate rises `+105.7%` to **`0.3923 g`** → identical `315° @ 0.23 g` 3D Simscape pulse: **`max_tilt = 0.00°`, `slip = 0.0 mm` (`SURVIVED`)** ([sg_hero_diag_replanned.slx](matlab/trackb/trackb_results/sg_hero_diag_replanned.slx)).

---

### 2.3 Track C: Equal-Budget 3D Simscape False-Safe Failure Discovery (`96` Runs, `253.0 s`)

Every candidate across all 4 methods is constrained strictly inside the nominal 4-axis safe zone (`a_peak = a_frac × M4_nom`, `a_frac ∈ [0.65, 0.98]`). All 12 GenAI semantic hypotheses were frozen in [genai_3d_hypotheses.json](experiments/v10_simscape/genai_3d_hypotheses.json) **prior to execution** ([protocol](experiments/v10_simscape/TRACKC_PROTOCOL.md)).

| Method (`B = 24` 3D Simscape Runs) | False-Safe Failures | Distinct `(Layout, Mode)` Families (`/8`) | Deepest Breach `min(a / M4)` | StackGuard Cert Caught | Near-Dup / Invalid |
|---|---:|---:|---:|---:|---:|
| `Random_LHS` (`seed=2026121802`) | `2 / 24` (`8.3%`) | `2 / 8` | `0.901` | `2 / 2` (`100%`) | `0 / 0` |
| `Adaptive_BO` (`12 LHS + 12 mut`) | `1 / 24` (`4.2%`) | `1 / 8` | `0.843` | `1 / 1` (`100%`) | `1 / 0` |
| `Physics_Rules` (deterministic) | `11 / 24` (`45.8%`) | `3 / 8` | `0.850` | `11 / 11` (`100%`) | `0 / 0` |
| **`GenAI_Hybrid` (`12 frozen + 12 refine`)** | **`14 / 24` (`58.3%`)** | **`6 / 8`** | **`0.820`** | **`14 / 14` (`100%`)** | `6 / 0` (`25% < 30%`) |

- **100% Closed-Loop Prevention**: Across all **28** real 3D false-safe collapses found by all 4 methods, StackGuard's robust omnidirectional certificate (`min(disk_socp_lower_32(socp_worst), 0.80·μ)`) caught **`28 / 28` (`100.0%`)**.

![Track C Equal-Budget 3D Failure Discovery](matlab/simscape/trackc_results/fig_trackc_equal_budget.png)

*Figure 3: Equal-budget (24 3D Simscape runs/method) false-safe discovery comparison: failure count & distinct `(layout, mode)` family coverage (left), deepest false-safe breach below nominal `M4` (center), and cumulative discovery curve (right).*

---

### 2.4 Online Policy Paired Benchmark (`144` Synthetic Orders, Zero Future Foresight)

On the frozen 96 V0.9 orders (`seed = 90254`, 672 items — where offline diagnosis `diagnose08.py` previously proved `16/96` orders are mathematically over-volume and **`52/96`** is the offline-feasible upper bound) plus 48 held-out OOD heavy-top orders (`seed = 2026121899`) ([details](experiments/v10_online/README.md)):

- **`v10_cert_forecast`** retains **`36 / 96`** completions (**`69.2%`** of the `52/96` offline-feasible ceiling) and **`484 / 485`** loaded boxes of `v09_forecast`, while recovering **`+0.00631 g` (95% CI `[+0.00156, +0.01280]`)** in common-prefix 16-direction certified capacity and lifting 5th-percentile tail safety `p05` by **`+7.4%`** (`0.1706 → 0.1833 g`, `0.096 s/order`)—and **`+13.3%`** (`0.1632 → 0.1849 g`) on OOD heavy-top orders.

---

## 3. Quick Reproduction

### Python (Held-Out SOCP, Witnesses & Online Paired Benchmark)
```bash
python verify_independent10.py
python experiments/v10_simscape/compute_simscape_ref.py
python experiments/v10_online/eval_v10_online.py
```

### MATLAB Online / Desktop R2026b (`Simscape Multibody`, `Robotics System Toolbox`, `Optimization Toolbox`)
```matlab
addpath('matlab', 'matlab/simscape', 'matlab/trackb');
res1 = run_simscape_stage1('experiments/v10_simscape/simscape_fixtures.json', 'stage1_results');
res2 = run_simscape_stage2('experiments/v10_simscape/simscape_fixtures.json', 'stage2_results');
outB = run_trackb_ur10e('experiments/v10_simscape/simscape_fixtures.json', 'trackb_results');
outC = run_trackc_stress3d('experiments/v10_simscape/simscape_fixtures.json', 'experiments/v10_simscape/genai_3d_hypotheses.json', 'trackc_results');
```

---

## 4. Scope, Pre-Registered Misses & Honest Limitations

Following strict scientific and adversarial audit discipline (see [DeepSeek](coordination/deepseek_simscape_review.md), [Muse](coordination/muse_simscape_review.md), and [Claude Opus 5.5](coordination/claude_global_audit.md)):

1. **Pre-registered gate `E6` miss**: `M4 / A_ramp(315°) = 1.240` fell slightly below our pre-registered `1.25` threshold because the `3.2 mm` contact spheres uniformly raised ramp thresholds by `~9%` across all angles (while the measured 3D axial-to-diagonal ratio `A_ramp(0°)/A_ramp(315°) = 1.350` matched the exact SOCP anisotropy `1.350`). The pre-registered threshold was not altered post-hoc.
2. **Track C statistical scope**: Current Track C results (`14/24` vs `11/24` failures; `6/8` vs `3/8` distinct families; `6/24 = 25%` near-duplicate refinement evaluations, `< 30%` kill gate) are from a single seed (`2026121802`). Multi-seed (`≥ 5` seeds) deduplicated (`< 10%`) replication is scheduled next before making statistical superiority claims; current claims are scoped to broader distinct-family discovery, deeper false-safe probing, and interpretable hypothesis generation.
3. **Simulation-to-reality boundary**: All multi-body and online benchmarks assume rigid axis-aligned cartons without corrugated wall crushing, plastic wrap, or physical hardware trials; real warehouse order validation (e.g., BED-BPP after license verification) is planned next. V0.9 (`b13b47a`) remains the documented historical baseline alongside the V1.0 candidate `v10_cert_forecast`.
