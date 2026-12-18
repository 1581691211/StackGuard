# StackGuard: Certified Omnidirectional Stability, 3D Simscape Verification & Adaptive UR10e Palletizing

**MathWorks Global Student Challenge 2026 — Project #254 (*Adaptive Palletizing with Simulation Optimization*)**

> *"StackGuard enables a palletizing workflow not only to pack variable boxes, but to identify hidden weak horizontal directions under a modeled load and reject risky placements before execution."*

---

## 1. Overview & Closed-Loop Architecture

Standard heuristic palletizers check only static gravity equilibrium or 4 axial directions (`0°/90°/180°/270°`). In convex geometry, uniform 4-direction radial sampling of a convex feasible acceleration set containing the origin can overestimate the inscribed omnidirectional capacity by up to **41.4%** (`sec 45° − 1`). On our frozen axis-aligned diagonal-pier layout (`diag_band`), 4-axis scoring overestimates the true omnidirectional quasi-static SOCP limit by **35.0%** (`0.2625 g` vs `0.1945 g`) and the 3D Simscape slow-ramp collapse threshold by **24.0%** (`0.2625 g` vs `0.2118 g`).

StackGuard connects **four integrated MATLAB/Simulink pillars** (all archived in MATLAB Online **R2026b Update 2**):

```mermaid
flowchart LR
    A["Variable Box Stream"] --> B["Online Palletizer + UR10e IK & Sampled Collision Check\n(Robotics System Toolbox)"]
    B --> C{"Native MATLAB LP Gate\nM·cos(Delta/2), 16-ray Inner Cone\n(Optimization Toolbox)"}
    C -- "Rejected (cert < a_req)" --> B
    C -- "Certified" --> D["3D Multi-Body Contact Cross-Check\n4-Corner Sphere Proxy\n(Simscape Multibody)"]
    E["Frozen GenAI Hypotheses\n+ Local Refinement\n(Track C Stress Tester)"] --> D
    D -- "Slip / Tipping / Polar A_crit(theta,tau)" --> C
```

| Pillar | MATLAB/Simulink Toolboxes | Verified Archived Evidence |
|---|---|---|
| **Certified Stability Gate** | `Optimization Toolbox` (`linprog`) + Python `CVXPY/Clarabel` circular SOCP cross-check | MATLAB `linprog` vs Python identical 16-ray inner polyhedral LP max diff **`≈ 7.23e-13 g`** (`≤ 7.24e-13 g`); **`0.066 s`** (`diag_band`) / **`0.082 s`** (`bridge_1`) for 16 directions; 256 held-out direction/cone solves (`1280` SOCP corners/grid within `2e-6 g`) & 732 primal witnesses (`≈ 8.88e-16` max residual) |
| **3D Multi-Body Dynamic Cross-Check** | `Simscape`, `Simscape Multibody`, `Simulink` (MATLAB Function waveform via `Stateflow`/EMChart) | 4-corner `Spherical Solid` patch proxy; 4-layout rank **`Spearman ρ = 1.000`**, `MaxStep/2` max diff **`≈ 1.02%` (`≤ 1.03%`, `< 5%` gate)**, 16-dir (`diag_band`) & 8-dir (`bridge_1`) polar calibration |
| **#254 Robot Execution Prototype** | `Robotics System Toolbox` (`universalUR10e`) + 3D Simscape stack replay | 6 boxes (3 sizes) placed with **`< 0.001 mm`** waypoint IK error (`3.5e-5 mm` max) & `0` sampled collision flags; live Box 5 gate rejection (`0.1540 g < 0.25 g`) → alternative (`0.5543 g`); separate `diag_band` replan cuts 315° `0.23 g` ramp tilt from **`6.64°` → `0.002°`** |
| **Equal-Budget GenAI Stress Testing** | Frozen semantic failure hypotheses + shared tabu deduplication on 3D Simscape | **Track C v2 (`5` seeds, `384` unique 3D sims, `0.0%` near-dup)**: **`4.40 ± 0.55` (`/8`)** distinct families (`5/5` seeds beat `Physics_Rules` `3.00`, one-sided exact permutation $p = 0.0312$, $d_z = +2.56$); deepest breach `0.823 ± 0.003` vs `0.850` (`5/5` seeds, $p_1 = 0.0312$); raw failure rate tied (`10.40` vs `11.00`, $p_2 = 0.875$); **`86/86` (`100%`)** discovered failures exceeded StackGuard's conservative robust gate (`193/298` non-failures also rejected) |

---

## 2. Key Verified Results (MATLAB Online R2026b Update 2 & Python Benchmarks)

### 2.1 Analytic Self-Checks & 3D Simscape Multibody Calibration (Stage 1 & Stage 2)

Before multi-box calibration, we ran single-box and static settling self-checks ([Stage 1 archive](experiments/v10_simscape/README.md)):

- **SC1 (Coulomb Sliding & Sensitivity)**: Across 5 one-factor-at-a-time `(k, v_th)` runs (`k ∈ {1e5, 1e6, 1e7}`, `v_th ∈ {1e-5, 1e-4, 1e-3}` sharing center `1e6, 1e-4`), onset spread = **`0.62%`** (`< 2%` gate; absolute onset `3.91%–4.53%` above `0.5 g` due to the `5 mm/s` detection velocity threshold); total slip matched exact `133.25 mm` within **`+0.02%–0.72%`**.
- **SC2 (Tall-Block Overturning & Housner Rocking)**: Quasi-static ramp tipping `0.2543 g` (`+1.72%` vs `0.2500 g`, PASS); `2.0°` Housner free-rocking quarter-period `0.11271 s` (`k=1e6`) vs `0.11267 s` (`k=1e7`) (`0.04%` $k$-spread; `-3.72%/-3.75%` vs exact nonlinear ODE `0.11706 s`, within `±6%` gate, PASS). Diagnostic `SC2c` finite `0.04 s` pulse exceeded the no-slip Dirac velocity by `+10.38%` (`0.5592` vs `0.5066 m/s`) due to stick-slip energy dissipation at `2.2 g > μ`.
- **SC3 (Static Settling at `k = 1e6`)**: `bridge_0`, `bridge_1`, `diag_band` passed (`dz ≤ 0.172 mm`, `slip ≤ 0.009 mm`, `tilt ≤ 0.0024°`); `edge_0_m20` initially failed the `0.2 mm` static slip gate (`pass = false`, `0.707 mm` elastic lean at `k = 1e6`), motivating the Stage 2 stiffness upgrade to **`k = 5e6 N/m`** (`ode23t`, `ζ = 0.4`, `v_th = 1e-4 m/s`, `MaxStep = 1.5e-4 s`).
- **Stage 2 Calibration (`16` matrix rows: 4 layouts × 3 mass points weakest direction + 4 `socp_worst` axial checks, each under slow ramp & `0.2 s` half-sine pulse)**:
  - **E1 (No ramp failure below `0.90·disk_lower`)**: **PASS** (`min A_ramp / disk_lower = 1.0001`, `0/16` violations).
  - **E2 (Ramp-to-SOCP Bracket — Protocol Deviation Disclosed)**: Executed `evaluate_gates()` checked directional `A_ramp / SOCP ∈ [0.90, 1.15]` and scored **`16/16 (100.0%)`** (log string printed `[0.95, 1.15]`). Under the stricter earlier `PROTOCOL.md` literal bracket `[disk_lower, 1.10·disk_upper]` (gate `≥ 80%`), re-evaluating the 16 Part A matrix rows yields **`13/16 (81.25%)`**. Both numbers and the protocol deviation are preserved transparently.
  - **E3 (4-Layout Weakest-Direction Rank Correlation at `socp_worst`)**: **PASS** (`Spearman ρ = 1.000`, `≥ 0.80` gate; weakest layout matches `edge_0_m20`).
  - **`MaxStep/2` Sensitivity (`75 µs` vs `150 µs` on 4 layouts)**: **PASS** (`0.47%–1.0225%`, i.e., **`≤ 1.03%`**, well below `5%` gate).
  - **E6 (`diag_band` 4-axis vs 3D 315° ramp — Honest Pre-Registered Miss)**: `M4 / A_ramp(315°) = 1.2395` (`1.240 < 1.25` pre-registered threshold, **`E6_pass = false`**). See §4.1.

![Polar Calibration: SOCP vs 3D Simscape Multibody](matlab/simscape/stage2_results/fig_polar_calibration.png)

*Figure 1: 16-direction `diag_band` (left) and 8-direction `bridge_1` (right) polar calibration in MATLAB R2026b. The 3D Simscape slow-ramp threshold (green; `sim_ramp / SOCP` in `1.038–1.091` on `diag_band`, `0.985–1.012` on `bridge_1`) tracks the circular SOCP envelope (blue), while the naive 4-axis circle (red dashed, `0.2625 g`) protrudes outside the physical safe region at `135°/315°` and the certified SOCP disk (blue dotted, `0.1945 g`) stays inside.*

![Quasi-Static vs Short Pulse & Rocking Ratchet](matlab/simscape/stage2_results/fig_ratchet_and_mass.png)

*Figure 2: Quasi-static SOCP vs 3D Simscape slow ramp and `0.2 s` half-sine dynamic reserve (left), and multi-pulse (`N ∈ {1, 3, 5, 8, 10}`) sub-uplift rocking-ratchet verification at `0.85·disk_lower` on `edge_0_m20` and `diag_band` (right; all 10 runs `settled`; note protocol originally listed `0.80·disk_lower` on `edge_0_m20`).*

---

### 2.2 Track B: Project #254 UR10e Adaptive Palletizing Prototype (`35.4 s` script runtime)

- **Native MATLAB `linprog` Polyhedral LP Parity**: [stackguard_gate_lp.m](matlab/trackb/stackguard_gate_lp.m) matches Python `contact3d.py` (identical 16-ray inner friction-cone LP) to **`7.23e-13 g`** (`bridge_1`, `0.082 s`) and **`3.03e-13 g`** (`diag_band`, **`0.066 s`**) for 16 directions; circular SOCP bracketing is verified independently in Python (`2e-6 g`).
- **6-Box Variable-Size UR10e Kinematic Demo (`a_req = 0.25 g`, 3 distinct box sizes, 8-direction candidate gate)**: All 6 boxes placed with max waypoint IK position error **`3.5e-5 mm` (`< 0.001 mm`)** and **`0` collision flags** across sampled trajectory checks (every 3rd waypoint, `IgnoreSelfCollision='on'`, placed collision boxes shrunk `4 mm` for clearance; script uses a fallback `try/catch` around `checkCollision`), with computed `trapveltraj` horizontal end-effector acceleration `0.034–0.064 g`. On **Box 5**, preset Candidate 1 (statically feasible overhang, `cert = 0.1540 g < 0.25 g`) was **rejected by StackGuard**, selecting Candidate 2 (`cert = 0.5543 g`). The final 6-box stack survived a separate 3D Simscape `0.25 g` (`270°`) slow `ramp_hold` test with **`max_tilt = 0.003°`, `max_slip = 0.03 mm`** ([sg_trackb_6box_final.slx](matlab/trackb/trackb_results/sg_trackb_6box_final.slx)).
- **Hero Replan Comparison (`diag_band`, `315° @ 0.23 g` identical `ramp_hold` load)**:
  - **Before Replan**: 4-axis score = `0.2625 g` (false pass), StackGuard 16-dir certificate = `0.1907 g` (rejects) → 3D Simscape **`max_tilt = 6.64°`, `max_slip = 72.4 mm`** (exceeds `5°` failure criterion; separate Stage 1 smoke test at `k=1e6` recorded `10.21° / 111.7 mm`).
  - **After Replan** (heavy box on base, light boxes on top): Certificate rises `2.06×` (`+105.7%`) to **`0.3923 g`** → identical `315° @ 0.23 g` `ramp_hold` test yields negligible motion (**`max_tilt = 0.002°`, `max_slip = 0.028 mm`**, [sg_hero_diag_replanned.slx](matlab/trackb/trackb_results/sg_hero_diag_replanned.slx)).

---

### 2.3 Track C (v2): 5-Seed Deduplicated Equal-Budget 3D Simscape Failure Discovery (`384` Unique Sims, `1,018.7 s`)

Every candidate across all 4 methods lies strictly inside the nominal `all_low` 4-axis safe threshold (`a_peak = a_frac × M4_nom`, `a_frac ∈ [0.65, 0.98]`, with friction degradation `mu_scale ∈ [0.80, 1.00]` and 4 mass corners). Following our multi-agent audit, **Track C v2** ([v2 protocol](experiments/v10_simscape/TRACKC_V2_PROTOCOL.md), [run_trackc_stress3d_v2.m](matlab/simscape/run_trackc_stress3d_v2.m)) pre-registered **5 independent seeds** (`[2026121802, 2026121812, 2026121822, 2026121832, 2026121842]`), stratified 12-seed sampling per run from an offline-frozen 24-hypothesis pool ([genai_3d_hypotheses_pool24.json](experiments/v10_simscape/genai_3d_hypotheses_pool24.json)), and an **identical shared tabu deduplication filter** (`is_near_dup_candidate`) for both `Adaptive Search` and `GenAI_Hybrid`. Deterministic `Physics_Rules` was evaluated once (`24` sims) and paired across all 5 seeds (`384` unique 3D Simscape runs total; single-seed v1 archive preserved in `matlab/simscape/trackc_results/`).

| Method (`B = 24`/seed × `5` seeds) | Distinct `(Layout, Mode)` Families (`/8`) | Simulated Failure Runs (`/24`) | Deepest Breach `min(a / M4)` | Max Near-Dup / Invalid |
|---|---:|---:|---:|---:|
| `Random_LHS` | `1.00 ± 0.71` (`[0, 2]`) | `1.20 ± 0.84` (`[0, 2]`) | `0.869 ± 0.067` | `0.0% / 0` |
| `Adaptive Search` (`Adaptive_BO`: `12 LHS + 12 dedup mut`) | `2.20 ± 0.84` (`[1, 3]`) | `3.40 ± 1.67` (`[1, 5]`) | `0.873 ± 0.067` | `0.0% / 0` |
| `Physics_Rules` (deterministic; `ramp_hold`/`half_sine`) | `3.00 ± 0.00` (`[3, 3]`) | `11.00 ± 0.00` (`[11, 11]`) | `0.850 ± 0.000` | `0.0% / 0` |
| **`GenAI_Hybrid` (`12 pool24 + 12 dedup refine`)** | **`4.40 ± 0.55` (`[4, 5]`)** | **`10.40 ± 2.97` (`[6, 13]`)** | **`0.823 ± 0.003`** | **`0.0% / 0`** |

- **Exact $2^5$ Paired Sign-Flip Permutation Tests & Honest Claim Scope**:
  - **Distinct Failure Families**: `GenAI_Hybrid` beat `Physics_Rules` (`+1.40`, $d_z = +2.56$), `Adaptive Search` (`+2.20`, $d_z = +2.01$), and `Random_LHS` (`+3.40`, $d_z = +2.98$) on **5/5 seeds** (one-sided exact permutation $p_1 = 0.0312$, two-sided $p_2 = 0.0625$ — the minimum attainable for $n = 5$).
  - **Deepest False-Safe Breach**: `GenAI_Hybrid` probed strictly deeper than `Physics_Rules` on **5/5 seeds** (`0.823 ± 0.003` vs `0.850`, `Δ = +0.0273`, $p_1 = 0.0312$).
  - **Raw Failure Count (Honest Null vs `Physics_Rules`)**: `GenAI_Hybrid` substantially exceeded `Adaptive Search` (`+7.00` failures, `5/5` seeds, $p_1 = 0.0312$, $d_z = +2.11$) and `Random_LHS` (`+9.20`, `5/5` seeds, $p_1 = 0.0312$, $d_z = +2.88$), while **tying `Physics_Rules`** (`10.40` vs `11.00`, `Δ = -0.60`, $p_2 = 0.875$, $d_z = -0.20$). Per our pre-committed claim boundary, we claim **broader distinct failure-family coverage, deeper breach probing, and interpretable structured hypothesis generation**—not higher raw failure count over hand-tuned physics rules.
- **Full 2×2 Contingency Table Across All 384 Unique 3D Runs**:
  - **Recall**: **`86 / 86` (`100.0%`)** discovered simulated failures (`61` `toppled` + `25` `slipped`) exceeded StackGuard's conservative robust gate (`min(disk_socp_lower_32(socp_worst), 0.80·μ)`, `FN = 0`).
  - **Conservative Rejection Cost**: **`193 / 298` (`64.8%`)** non-failing stress runs were also rejected (`279/384` total rejected; `TN = 105`), quantifying the explicit conservatism trade-off of worst-mass/degraded-friction screening.

![Track C v2 5-Seed Deduplicated 3D Failure Discovery](matlab/simscape/trackc_v2_results/fig_trackc_v2_5seeds.png)

*Figure 3: Track C v2 (`5` independent seeds, `B = 24` 3D Simscape runs/method/seed, `0.0%` near-duplicate rate): distinct `(layout, mode)` families discovered (left), total 3D failures per seed (center), and deepest breach below nominal `M4` with tabu deduplication annotations (right). Individual seed outcomes shown as gold markers over mean ± SD bars.*

---

### 2.4 Online Policy Paired Benchmark (`144` Synthetic Orders, Zero Future Foresight)

Evaluated strictly online (`v10_cert_forecast` uses a soft relative floor `min(0.25, base_cert - 1e-8)` with fallback to `base`) on the frozen 96 V0.9 orders (`seed = 90254`, 672 items — where offline fixed-order supported-drop diagnosis [diagnose08.py](diagnose08.py) proved `16/96` orders exceed pallet volume, `28/96` have no supported path, and **`52/96`** is the restricted offline diagnostic ceiling) plus 48 held-out OOD heavy-top orders (`seed = 2026121899`, 336 items) ([details](experiments/v10_online/README.md)):

- **V0.9 Frozen 96 Orders**: `v10_cert_forecast` retains **`36 / 96` (`37.5%` absolute; `69.2%` of the `52/96` offline diagnostic ceiling)** and **`484 / 485`** loaded boxes vs `v09_forecast`, while improving common-prefix 16-dir certified capacity by **`+0.00631 g` (95% CI `[+0.00156, +0.01280]`)** and lifting 5th-percentile `p05` by **`+7.46%`** (`0.17060 → 0.18333 g`; runtime `0.096 s/order` vs `0.057 s/order`, `1.69×`).
- **Held-Out OOD 48 Heavy-Top Orders**: `v10_cert_forecast` lifts prefix `p05` by **`+13.26%`** (`0.16325 → 0.18489 g`, paired mean `+0.00561 g`, 95% CI `[0.00000, +0.01310]`), with a packing trade-off of `11/48` vs `12/48` completions, `222` vs `224` items, and `0.164` vs `0.082 s/order`.

---

### 2.5 External Dataset Validation: BED-BPP Real Warehouse Order Prefixes & ±20% Parameter Sensitivity

Using **BED-BPP** ([official dataset page](https://floriankagerer.github.io/dataset/); Kagerer et al., *IJRR* 2023, `doi:10.1177/02783649231193048`; raw 78.3 MB JSON cached externally and never redistributed in this repo; [protocol](experiments/v10_bedbpp/PROTOCOL.md), [manifest](experiments/v10_bedbpp/bedbpp_order_manifest.json)), we sampled **`64` frozen eight-item `euro-pallet` order prefixes** (`512` items, `seed = 2026121801`) plus a strictly disjoint `256`-order empirical forecast prior, quantized dimensions conservatively onto the `200 mm` grid (`4×3×6` half-Euro pallet), and kept exact continuous item weights (`kg`).

| Policy (`64` BED-BPP Prefixes, `104.5 s` total) | Completed (`/64`) | Packed (`/512`) | Prefix Mean / p05 (g) | Final Nominal Mean / p05 (g) | Combined Stress (`μ=0.60` + Upper +20%) Mean / p05 (g) | Stacks `< 0.25 g` (Nom / Stress) | Runtime (`s/ord`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `v09_reserve` | `26` (`40.6%`) | `417` | `0.36339 / 0.24652` | `0.35702 / 0.24652` | `0.33206 / 0.23086` | `4 / 11` | `0.707` |
| `v09_forecast` | `26` (`40.6%`) | `421` | `0.33896 / 0.23294` | `0.33789 / 0.22918` | `0.31374 / 0.21513` | `7 / 14` | `0.028` |
| `v10_cert_reserve` | `26` (`40.6%`) | `417` | `0.36339 / 0.24652` | `0.35702 / 0.24652` | `0.33206 / 0.23086` | `4 / 11` | `1.309` |
| **`v10_cert_forecast`** | **`26` (`40.6%`)** | **`420`** | **`0.34158 / 0.24520`** | **`0.34050 / 0.24520`** | **`0.31632 / 0.23086`** | **`5 / 13`** | **`0.061`** |

On these 64 frozen eight-item prefixes from BED-BPP projected onto a `200 mm` grid, `v10_cert_forecast` completed `26` prefixes and packed `420` of `512` items, versus `26` and `421` for `v09_forecast`, while lifting common-prefix `p05` from `0.23294 g` to `0.24520 g` (`+5.26%`) and final-stack `p05` by `+6.99%`. Across all 6 sensitivity regimes (`nominal`, `μ ∈ {0.60, 0.90}`, `upper_heavy_20`, `lower_heavy_20`, `combined_worst`), **zero stacks became statically unstable at rest (`0/64` across all policies)**. Under combined `-20%` friction reduction and upper-heavy (`+20%` upper / `-20%` lower) mass perturbation, final-stack `p05` improved from `0.21513 g` to `0.23086 g` (`+7.31%`, matching `v09_reserve` at `11.6×` faster runtime), though `13/64` candidate stacks remained below `0.25 g`, paired mean CIs included zero (`[0.00000, +0.00701]`), and `v09_reserve` remained higher in mean stability (`-0.02181 g` vs `v09_reserve`). Crucially, we observed **no material 4-axis overestimate (`0/64` > `1e-3 g`)** on these projected grocery prefixes—characterizing a clear **regime boundary** where omnidirectional gains concentrate on narrow/anisotropic supports and heavy-top stacks rather than wide, uniform grocery boxes.

![BED-BPP Sensitivity Sweep](experiments/v10_bedbpp/fig_bedbpp_sensitivity.svg)

*Figure 4: BED-BPP 64 real-order prefix stability across 6 out-of-model `±20%` friction and mass perturbation regimes (mean cert, `p05` tail, and `< 0.25 g` rate).*

---

## 3. Quick Reproduction & Repository Verification

### Python Environment & Automated Regression Checks
Minimal dependencies are pinned in [requirements.txt](requirements.txt) (`numpy>=1.26.0`, `scipy>=1.12.0`; no `matplotlib` required).
```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/verify_reproducibility.py
python verify_independent10.py
python experiments/v10_simscape/compute_simscape_ref.py
python experiments/v10_online/eval_v10_online.py
# External BED-BPP benchmark (download bed-bpp_v1.json from https://floriankagerer.github.io/dataset/ outside repo):
python experiments/v10_bedbpp/eval_bedbpp_sensitivity.py --bedbpp-json /path/to/bed-bpp_v1.json
```

### MATLAB Online / Desktop R2026b (`Simscape Multibody`, `Robotics System Toolbox`, `Optimization Toolbox`)
```matlab
addpath('matlab', 'matlab/simscape', 'matlab/trackb');
res1 = run_simscape_stage1('experiments/v10_simscape/simscape_fixtures.json', 'stage1_results');
res2 = run_simscape_stage2('experiments/v10_simscape/simscape_fixtures.json', 'stage2_results');
outB = run_trackb_ur10e('experiments/v10_simscape/simscape_fixtures.json', 'trackb_results');
outC = run_trackc_stress3d_v2('experiments/v10_simscape/simscape_fixtures.json', 'experiments/v10_simscape/genai_3d_hypotheses_pool24.json', 'trackc_v2_results');
```

---

## 4. Scope, Pre-Registered Misses & Honest Limitations

Following multi-agent adversarial audits ([DeepSeek](coordination/deepseek_simscape_review.md), [Muse](coordination/muse_simscape_review.md), [Claude Opus 5.5](coordination/claude_global_audit.md), and [Codex Submission Audit](coordination/codex_submission_audit.md)):

1. **Pre-registered `E6` miss & `E2` protocol deviation**: `M4 / A_ramp(315°) = 1.240` missed our pre-registered `1.25` threshold by `0.0105` (`E6_pass = false`; the `3.2 mm` contact spheres are a plausible contributor to the `3.8%–9.1%` angular ramp offset, while measured 3D anisotropy `A_ramp(0°)/A_ramp(315°) = 1.350` matches exact SOCP `1.350`). The threshold was never altered post-hoc. For `E2`, both the executed directional `[0.90, 1.15]·SOCP` score (`16/16`) and the literal earlier protocol `[disk_lower, 1.10·disk_upper]` score (`13/16 = 81.25%`) are disclosed.
2. **Track C v2 statistical scope & conservative false-rejection cost**: Across 5 seeds (`384` unique 3D runs, `0.0%` near-duplicates), `GenAI_Hybrid` consistently outperforms `Physics_Rules` on distinct failure families (`4.40 ± 0.55` vs `3.00`, `5/5` seeds, $p_1 = 0.0312$) and deepest breach (`0.823` vs `0.850`, `5/5` seeds, $p_1 = 0.0312$), but ties `Physics_Rules` on raw failure count (`10.40` vs `11.00`, $p_2 = 0.875$; note `Physics_Rules` omits `ratchet_5`, and `GenAI_Hybrid` samples from one shared frozen 24-hypothesis pool). StackGuard's `86/86` (`100%`) failure recall comes with `193/298` (`64.8%`) non-failure rejections under the worst-corner conservative gate.
3. **Simulation-to-reality & Project #254 integration gap**: All benchmarks model rigid axis-aligned cartons without cardboard crush, stretch wrap, continuous collision sweep, gripper dynamics, or URSim/RTDE physical hardware validation. BED-BPP validation covers 64 eight-item `200 mm`-quantized prefixes rather than full-length 43-item warehouse pallets. V0.9 (`b13b47a`) remains the documented historical baseline alongside V1.0 candidate `v10_cert_forecast`.
