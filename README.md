# StackGuard: Certified Omnidirectional Stability, 3D Simscape Verification & Adaptive UR10e Palletizing

[![MathWorks Global Student Challenge 2026](https://img.shields.io/badge/MathWorks_GSC_2026-Project_%23254-0076A8?style=for-the-badge)](https://github.com/mathworks/MATLAB-Simulink-Challenge-Project-Hub)
[![Watch Demo Video](https://img.shields.io/badge/YouTube-Watch_3%3A31_Demo-FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://youtu.be/8uGq6s2md90)
[![CI](https://github.com/1581691211/StackGuard/actions/workflows/ci.yml/badge.svg)](https://github.com/1581691211/StackGuard/actions/workflows/ci.yml)
[![MATLAB R2026b](https://img.shields.io/badge/MATLAB_%2F_Simscape-R2026b_Update_2-E16737?style=for-the-badge)](matlab/README.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-2EA44F?style=for-the-badge)](LICENSE)

**MathWorks Global Student Challenge 2026 — Project #254 (*Adaptive Palletizing with Simulation Optimization*)**

> *"StackGuard enables a palletizing workflow not only to pack variable boxes, but to identify hidden weak horizontal directions under a modeled load and reject risky placements before execution."*

<p align="center">
  <a href="https://youtu.be/8uGq6s2md90" title="Watch Full 3:31 StackGuard Demo on YouTube">
    <img src="docs/media/hook_0vs315_demo.gif" alt="StackGuard 0 deg vs 315 deg 3D Simscape Multibody Split-Screen Demo" width="88%">
  </a>
</p>

<p align="center">
  <strong><a href="https://youtu.be/8uGq6s2md90">▶ Watch Full 3:31 Competition Video on YouTube (1080p)</a></strong><br>
  <em>Archived 3D Simscape Multibody R2026b replay (0.23 g ramp-hold): 4-axis heuristics approve both directions (0.2625 g), yet 315° tilts 10.21° and slips 111.7 mm while 0° survives (0.04°). See the <a href="docs/VIDEO_SCRIPT_3MIN.md">Video Storyboard</a> · <a href="coordination/codex_submission_audit.md">Independent Judge Audit &amp; Top-8 Q&amp;A</a> · <a href="docs/RESEARCH_LOG.md">Historical Dev Log (V0.4–V0.9)</a>.</em>
</p>

**Quick Navigation**: [1. Overview](#1-overview--closed-loop-architecture) · [2. Project #254 Mapping & Repo Map](#2-project-254-requirement-mapping--repository-structure) · [3. Verified Results](#3-key-verified-results-matlab-online-r2026b-update-2--python-benchmarks) · [4. GenAI Transparency](#4-generative-ai-transparency--verification-statement) · [5. 3-Second Quickstart & Reproduction](#5-quick-reproduction--automated-verification) · [6. Limitations](#6-scope-pre-registered-misses--honest-limitations)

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
    E["Frozen GenAI Hypotheses\n+ Shared Tabu Dedup\n(Track C v2 Stress Tester)"] --> D
    D -- "Slip / Tipping / Polar A_crit(theta,tau)" --> C
```

| Pillar | MATLAB/Simulink Toolboxes | Verified Archived Evidence |
|---|---|---|
| **Certified Stability Gate** | `Optimization Toolbox` (`linprog`) + Python `CVXPY/Clarabel` circular SOCP cross-check | MATLAB `linprog` vs Python identical 16-ray inner polyhedral LP max diff **`≈ 7.23e-13 g`** (`≤ 7.24e-13 g`); **`0.066 s`** (`diag_band`) / **`0.082 s`** (`bridge_1`) for 16 directions; 256 held-out direction/cone solves (`1280` SOCP corners/grid within `2e-6 g`) & 732 primal witnesses (`≈ 8.88e-16` max residual) |
| **3D Multi-Body Dynamic Cross-Check** | `Simscape`, `Simscape Multibody`, `Simulink` (MATLAB Function waveform via `Stateflow`/EMChart) | 4-corner `Spherical Solid` patch proxy; 4-layout rank **`Spearman ρ = 1.000`**, `MaxStep/2` max diff **`≈ 1.02%` (`≤ 1.03%`, `< 5%` gate)**, 16-dir (`diag_band`) & 8-dir (`bridge_1`) polar calibration |
| **#254 Robot Execution Prototype** | `Robotics System Toolbox` (`universalUR10e`) + 3D Simscape stack replay | 6 boxes (3 sizes) placed with **`< 0.001 mm`** waypoint IK error (`3.5e-5 mm` max) & `0` sampled collision flags; live Box 5 gate rejection (`0.1540 g < 0.25 g`) → alternative (`0.5543 g`); separate `diag_band` replan cuts 315° `0.23 g` ramp tilt from **`6.64°` → `0.002°`** |
| **Equal-Budget GenAI Stress Testing** | Frozen semantic failure hypotheses + shared tabu deduplication on 3D Simscape | **Track C v2 (`5` seeds, `384` unique 3D sims, `0.0%` near-dup)**: **`4.40 ± 0.55` (`/8`)** distinct families (`5/5` seeds beat `Physics_Rules` `3.00`, one-sided exact permutation $p = 0.0312$, $d_z = +2.56$); deepest breach `0.823 ± 0.003` vs `0.850` (`5/5` seeds, $p_1 = 0.0312$); no supported raw failure-rate superiority (`10.40` vs `11.00`, $p_2 = 0.875$); **`86/86` (`100%`)** discovered failures exceeded StackGuard's conservative robust gate (`193/298` non-failures also rejected) |

---

## 2. Project #254 Requirement Mapping & Repository Structure

### Official Project #254 Alignment

| Official Project #254 Component | StackGuard Implementation & Verified Evidence | Primary Path |
|---|---|---|
| **3D Multi-Body Palletizing Simulation** | Compliant 4-corner `Spherical Solid` + `Spatial Contact Force` models in Simscape Multibody R2026b | [`matlab/simscape/build_simscape_stack.m`](matlab/simscape/build_simscape_stack.m) |
| **Variable-Size Box Stream & Layout Optimization** | Strictly online stability-certified palletizer (`144` synthetic + `64` BED-BPP real-order prefixes) + native MATLAB `linprog` gate | [`matlab/trackb/stackguard_gate_lp.m`](matlab/trackb/stackguard_gate_lp.m) |
| **Robot Trajectory & Collision Checking** | `universalUR10e` 6-box IK (`< 0.001 mm`), `trapveltraj`, sampled `checkCollision` (`0` flags), live Box 5 rejection & replan | [`matlab/trackb/run_trackb_ur10e.m`](matlab/trackb/run_trackb_ur10e.m) |
| **Simulink Integration & Dynamic Stress Verification** | Programmatic `.slx` models with `TimeVarying` apparent gravity & ramp/half-sine/5-pulse ratchet excitations | [`matlab/simscape/run_simscape_stage2.m`](matlab/simscape/run_simscape_stage2.m) |
| **Generative AI Innovation (20-pt Rubric)** | Offline-frozen 24-hypothesis semantic pool + shared tabu dedup (`0.0%` near-dup, 5 seeds, 384 unique 3D runs) | [`matlab/simscape/run_trackc_stress3d_v2.m`](matlab/simscape/run_trackc_stress3d_v2.m) |
| **Sim3D / URSim / Physical RTDE Deployment** | **Explicitly scoped as future work** (prioritized physical contact fidelity & multi-seed calibration over Unreal visuals) | See [§6 Limitations](#6-scope-pre-registered-misses--honest-limitations) |

### Repository Structure (Judge Navigation Map)

| Path | Role & Contents |
|---|---|
| **[`Run_StackGuard_Demo.m`](Run_StackGuard_Demo.m)** | **< 5-second MATLAB judge quickstart**: runs native `linprog` gate on `diag_band`, verifies LP parity, replays Box 5 rejection (`0.1540 → 0.5543 g`), demonstrates opt-in V1.1 joint mass-friction certification (`exact_counterexample` + 8-corner `diag_band`), and plots the polar blind spot. |
| **[`matlab/simscape/`](matlab/simscape/)** | Core 3D Simscape Multibody R2026b builders (`sm_util.m`, `build_simscape_stack.m`), Stage 1/2 calibration scripts & archived `.slx`/JSON/PNG results, and Track C v1/v2 (`run_trackc_stress3d_v2.m`, `trackc_v2_results/`). |
| **[`matlab/trackb/`](matlab/trackb/)** | Native MATLAB `linprog` stability gate (`stackguard_gate_lp.m`), Project #254 UR10e 6-box adaptive palletizing demo (`run_trackb_ur10e.m`), and archived `.slx`/JSON outputs. |
| **[`matlab/video/`](matlab/video/)** | Native MATLAB Online video asset exporter (`record_all_video_assets.m`) for 1080p Mechanics Explorer & UR10e playback. |
| **[`experiments/`](experiments/)** | Frozen protocols & reproducible benchmarks: `v10_independent/` (held-out SOCP & witnesses), `v10_simscape/` (fixtures, `TRACKC_V2_PROTOCOL.md`, frozen `genai_3d_hypotheses_pool24.json`), `v10_online/` (144 synthetic orders), and `v10_bedbpp/` (64 BED-BPP real-order prefixes + `±20%` sensitivity). |
| **[`tests/`](tests/) & [`scripts/`](scripts/)** | Fast deterministic regression suite (`tests/test_stackguard_regression.py`), repo link/hygiene verifier (`scripts/verify_reproducibility.py`), and 3-min video builder (`scripts/build_competition_video.py`). |
| **[`docs/`](docs/) & [`coordination/`](coordination/)** | 3-minute storyboard (`docs/VIDEO_SCRIPT_3MIN.md`), hero demo GIF (`docs/media/`), archived historical log (`docs/RESEARCH_LOG.md`), and multi-agent adversarial review records (`coordination/`). |
| *Root `*.py` (`contact3d.py`, `online.py`, `reserve.py`, `pilot09.py`, etc.)* | Core Python 3D equilibrium solver & preserved V0.4–V0.9 historical baseline scripts (kept at root for zero-breakage backward reproducibility). |

---

## 3. Key Verified Results (MATLAB Online R2026b Update 2 & Python Benchmarks)

### 3.1 Analytic Self-Checks & 3D Simscape Multibody Calibration (Stage 1 & Stage 2)

Before multi-box calibration, we ran single-box and static settling self-checks ([Stage 1 archive](experiments/v10_simscape/README.md)):

- **SC1 (Coulomb Sliding & Sensitivity)**: Across 5 one-factor-at-a-time `(k, v_th)` runs (`k ∈ {1e5, 1e6, 1e7}`, `v_th ∈ {1e-5, 1e-4, 1e-3}` sharing center `1e6, 1e-4`), onset spread = **`0.62%`** (`< 2%` gate; absolute onset `3.91%–4.53%` above `0.5 g` due to the `5 mm/s` detection velocity threshold); total slip matched exact `133.25 mm` within **`+0.02%–0.72%`**.
- **SC2 (Tall-Block Overturning & Housner Rocking)**: Quasi-static ramp tipping `0.2543 g` (`+1.72%` vs `0.2500 g`, PASS); `2.0°` Housner free-rocking quarter-period `0.11271 s` (`k=1e6`) vs `0.11267 s` (`k=1e7`) (`0.04%` $k$-spread; `-3.72%/-3.75%` vs exact nonlinear ODE `0.11706 s`, within `±6%` gate, PASS). Diagnostic `SC2c` finite `0.04 s` pulse exceeded the no-slip Dirac velocity by `+10.38%` (`0.5592` vs `0.5066 m/s`) due to stick-slip energy dissipation at `2.2 g > μ`.
- **SC3 (Static Settling at `k = 1e6`)**: `bridge_0`, `bridge_1`, `diag_band` passed (`dz ≤ 0.172 mm`, `slip ≤ 0.009 mm`, `tilt ≤ 0.0024°`); `edge_0_m20` initially failed the `0.2 mm` static slip gate (`pass = false`, `0.707 mm` elastic lean at `k = 1e6`), motivating the Stage 2 stiffness upgrade to **`k = 5e6 N/m`** (`ode23t`, `ζ = 0.4`, `v_th = 1e-4 m/s`, `MaxStep = 1.5e-4 s`).
- **Stage 2 Calibration (`16` matrix rows: 4 layouts × 3 mass points weakest direction + 4 `socp_worst` axial checks, each under slow ramp & `0.2 s` half-sine pulse)**:
  - **E1 (No ramp failure below `0.90·disk_lower`)**: **PASS** (`min A_ramp / disk_lower = 1.0001`, `0/16` violations).
  - **E2 (Ramp-to-SOCP Bracket — Protocol Deviation Disclosed)**: Executed `evaluate_gates()` checked directional `A_ramp / SOCP ∈ [0.90, 1.15]` and scored **`16/16 (100.0%)`** (log string printed `[0.95, 1.15]`). Under the stricter earlier `PROTOCOL.md` literal bracket `[disk_lower, 1.10·disk_upper]` (gate `≥ 80%`), re-evaluating the 16 Part A matrix rows yields **`13/16 (81.25%)`**. Both numbers and the protocol deviation are preserved transparently.
  - **E3 (4-Layout Weakest-Direction Rank Correlation at `socp_worst`)**: **PASS** (`Spearman ρ = 1.000`, `≥ 0.80` gate; weakest layout matches `edge_0_m20`).
  - **`MaxStep/2` Sensitivity (`75 µs` vs `150 µs` on 4 layouts)**: **PASS** (`0.47%–1.0225%`, i.e., **`≤ 1.03%`**, well below `5%` gate).
  - **E6 (`diag_band` 4-axis vs 3D 315° ramp — Honest Pre-Registered Miss)**: `M4 / A_ramp(315°) = 1.2395` (`1.240 < 1.25` pre-registered threshold, **`E6_pass = false`**). See §6.1.

![Polar Calibration: SOCP vs 3D Simscape Multibody](matlab/simscape/stage2_results/fig_polar_calibration.png)

*Figure 1: 16-direction `diag_band` (left) and 8-direction `bridge_1` (right) polar calibration in MATLAB R2026b. The 3D Simscape slow-ramp threshold (green; `sim_ramp / SOCP` in `1.038–1.091` on `diag_band`, `0.985–1.012` on `bridge_1`) tracks the circular SOCP envelope (blue), while the naive 4-axis circle (red dashed, `0.2625 g`) protrudes outside the physical safe region at `135°/315°` and the certified SOCP disk (blue dotted, `0.1945 g`) stays inside.*

![Quasi-Static vs Short Pulse & Rocking Ratchet](matlab/simscape/stage2_results/fig_ratchet_and_mass.png)

*Figure 2: Quasi-static SOCP vs 3D Simscape slow ramp and `0.2 s` half-sine dynamic reserve (left), and multi-pulse (`N ∈ {1, 3, 5, 8, 10}`) sub-uplift rocking-ratchet verification at `0.85·disk_lower` on `edge_0_m20` and `diag_band` (right; all 10 runs `settled`).*

---

### 3.2 Track B: Project #254 UR10e Adaptive Palletizing Prototype (`35.4 s` script runtime)

- **Native MATLAB `linprog` Polyhedral LP Parity**: [stackguard_gate_lp.m](matlab/trackb/stackguard_gate_lp.m) matches Python `contact3d.py` (identical 16-ray inner friction-cone LP) to **`7.23e-13 g`** (`bridge_1`, `0.082 s`) and **`3.03e-13 g`** (`diag_band`, **`0.066 s`**) for 16 directions; circular SOCP bracketing is verified independently in Python (`2e-6 g`).
- **6-Box Variable-Size UR10e Kinematic Demo (`a_req = 0.25 g`, 3 distinct box sizes, 8-direction candidate gate)**: All 6 boxes placed with max waypoint IK position error **`3.5e-5 mm` (`< 0.001 mm`)** and **`0` collision flags** across sampled trajectory checks (every 3rd waypoint, `IgnoreSelfCollision='on'`, placed collision boxes shrunk `4 mm` for clearance), with computed `trapveltraj` horizontal end-effector acceleration `0.034–0.064 g`. On **Box 5**, preset Candidate 1 (statically feasible overhang, `cert = 0.1540 g < 0.25 g`) was **rejected by StackGuard**, selecting Candidate 2 (`cert = 0.5543 g`). The final 6-box stack survived a separate 3D Simscape `0.25 g` (`270°`) slow `ramp_hold` test with **`max_tilt = 0.003°`, `max_slip = 0.03 mm`** ([sg_trackb_6box_final.slx](matlab/trackb/trackb_results/sg_trackb_6box_final.slx)).
- **Hero Replan Comparison (`diag_band`, `315° @ 0.23 g` identical `ramp_hold` load)**:
  - **Before Replan**: 4-axis score = `0.2625 g` (false pass), StackGuard 16-dir certificate = `0.1907 g` (rejects) → 3D Simscape **`max_tilt = 6.64°`, `max_slip = 72.4 mm`** (exceeds `5°` failure criterion; separate Stage 1 smoke test at `k=1e6` recorded `10.21° / 111.7 mm`).
  - **After Replan** (heavy box on base, light boxes on top): Certificate rises `2.06×` (`+105.7%`) to **`0.3923 g`** → identical `315° @ 0.23 g` `ramp_hold` test yields negligible motion (**`max_tilt = 0.002°`, `max_slip = 0.028 mm`**, [sg_hero_diag_replanned.slx](matlab/trackb/trackb_results/sg_hero_diag_replanned.slx)).

![Track B UR10e Gate Rejection & Hero 3D Simscape Replan](matlab/trackb/trackb_results/fig_trackb_hero_and_ur10e.png)

*Figure 3: Project #254 Track B verified visual evidence — (a) live UR10e 6-box kinematic replay showing Box 5 Candidate 1 rejected in red dashed outline (`0.1540 g < 0.25 g`) prior to replanning (`0.5543 g`); (b) archived 3D Simscape Multibody tilt and displacement traces on `diag_band` (`315° @ 0.23 g` ramp-hold) before (`6.64° / 72.4 mm`) vs after StackGuard replanning (`0.002° / 0.028 mm`).*

---

### 3.3 Track C (v2): 5-Seed Deduplicated Equal-Budget 3D Simscape Failure Discovery (`384` Unique Sims, `1,018.7 s`)

Every candidate across all 4 methods lies strictly inside the nominal `all_low` 4-axis safe threshold (`a_peak = a_frac × M4_nom`, `a_frac ∈ [0.65, 0.98]`, with friction degradation `mu_scale ∈ [0.80, 1.00]` and 4 mass corners). Following multi-agent audit, **Track C v2** ([v2 protocol](experiments/v10_simscape/TRACKC_V2_PROTOCOL.md), [run_trackc_stress3d_v2.m](matlab/simscape/run_trackc_stress3d_v2.m)) pre-registered **5 independent seeds** (`[2026121802, 2026121812, 2026121822, 2026121832, 2026121842]`), stratified 12-seed sampling per run from an offline-frozen 24-hypothesis pool ([genai_3d_hypotheses_pool24.json](experiments/v10_simscape/genai_3d_hypotheses_pool24.json)), and an **identical shared tabu deduplication filter** (`is_near_dup_candidate`) for both `Adaptive Search` and `GenAI_Hybrid`. Deterministic `Physics_Rules` was evaluated once (`24` sims) and paired across all 5 seeds (`384` unique 3D Simscape runs total; single-seed v1 archive preserved in `matlab/simscape/trackc_results/`).

| Method (`B = 24`/seed × `5` seeds) | Distinct `(Layout, Mode)` Families (`/8`) | Simulated Failure Runs (`/24`) | Deepest Breach `min(a / M4)` | Max Near-Dup / Invalid |
|---|---:|---:|---:|---:|
| `Random_LHS` | `1.00 ± 0.71` (`[0, 2]`) | `1.20 ± 0.84` (`[0, 2]`) | `0.869 ± 0.067` | `0.0% / 0` |
| `Adaptive Search` (`Adaptive_BO`: `12 LHS + 12 dedup mut`) | `2.20 ± 0.84` (`[1, 3]`) | `3.40 ± 1.67` (`[1, 5]`) | `0.873 ± 0.067` | `0.0% / 0` |
| `Physics_Rules` (deterministic; `ramp_hold`/`half_sine`) | `3.00 ± 0.00` (`[3, 3]`) | `11.00 ± 0.00` (`[11, 11]`) | `0.850 ± 0.000` | `0.0% / 0` |
| **`GenAI_Hybrid` (`12 pool24 + 12 dedup refine`)** | **`4.40 ± 0.55` (`[4, 5]`)** | **`10.40 ± 2.97` (`[6, 13]`)** | **`0.823 ± 0.003`** | **`0.0% / 0`** |

- **Exact $2^5$ Paired Sign-Flip Permutation Tests & Honest Claim Scope**:
  - **Distinct Failure Families**: `GenAI_Hybrid` beat `Physics_Rules` (`+1.40`, $d_z = +2.56$), `Adaptive Search` (`+2.20`, $d_z = +2.01$), and `Random_LHS` (`+3.40`, $d_z = +2.98$) on **5/5 seeds** (one-sided exact permutation $p_1 = 0.0312$, two-sided $p_2 = 0.0625$ — minimum attainable for $n = 5$).
  - **Deepest False-Safe Breach**: `GenAI_Hybrid` probed strictly deeper than `Physics_Rules` on **5/5 seeds** (`0.823 ± 0.003` vs `0.850`, `Δ = +0.0273`, $p_1 = 0.0312$).
  - **Raw Failure Count (Honest Null vs `Physics_Rules`)**: `GenAI_Hybrid` exceeded `Adaptive Search` (`+7.00` failures, `5/5` seeds, $p_1 = 0.0312$, $d_z = +2.11$) and `Random_LHS` (`+9.20`, `5/5` seeds, $p_1 = 0.0312$, $d_z = +2.88$), while showing **no raw failure-count advantage over `Physics_Rules`** (`10.40` vs `11.00`, `Δ = -0.60`, $p_2 = 0.875$, $d_z = -0.20$). Per our pre-committed claim boundary, we claim **broader distinct failure-family coverage, deeper breach probing, and interpretable structured hypothesis generation**—not higher raw failure count over hand-tuned physics rules.
- **Full 2×2 Contingency Table Across All 384 Unique 3D Runs**: **`86 / 86` (`100.0%`)** discovered simulated failures (`61` `toppled` + `25` `slipped`, `FN = 0`) exceeded StackGuard's conservative robust gate (`min(disk_socp_lower_32(socp_worst), 0.80·μ)`), while **`193 / 298` (`64.8%`)** non-failing stress runs were also conservatively rejected (`279/384` total rejected; `TN = 105`).

![Track C v2 5-Seed Deduplicated 3D Failure Discovery](matlab/simscape/trackc_v2_results/fig_trackc_v2_5seeds.png)

*Figure 4: Track C v2 (`5` independent seeds, `B = 24` 3D Simscape runs/method/seed, `0.0%` near-duplicate rate): distinct `(layout, mode)` families discovered (left), total 3D failures per seed (center), and deepest breach below nominal `M4` with tabu deduplication annotations (right).*

---

### 3.4 Online Policy Paired Benchmark (`144` Synthetic Orders) & External BED-BPP Validation (`64` Real-Order Prefixes)

- **Synthetic Paired Benchmark (`144` orders, zero future foresight, [details](experiments/v10_online/README.md))**:
  - **V0.9 Frozen 96 Orders** (`seed = 90254`; [seed-matched offline audit](experiments/v10_online/README.md#seed-matched-offline-feasibility-audit-2026-12-19) proves `24/96` over-volume, `20/96` no supported path, **`52/96`** restricted offline diagnostic ceiling; [96 archived rows](experiments/v10_online/offline_ceiling_seed90254.jsonl) include all 52 rest-equilibrium witnesses): `v10_cert_forecast` retains **`36 / 96` (`37.5%` absolute; `69.2%` of the `52/96` ceiling)** and **`484 / 485`** loaded boxes vs `v09_forecast`, recovering **`+0.00631 g` (95% CI `[+0.00156, +0.01280]`)** in common-prefix 16-dir certified capacity and lifting `p05` by **`+7.46%`** (`0.17060 → 0.18333 g`, `0.096 s/order`). The ceiling is for fixed-order geometry and rest equilibrium; V0.8 used seed `7254` and its `16/28` failure split is separate.
  - **Held-Out OOD 48 Heavy-Top Orders** (`seed = 2026121899`): `v10_cert_forecast` lifts prefix `p05` by **`+13.26%`** (`0.16325 → 0.18489 g`, paired mean `+0.00561 g`, 95% CI `[0.00000, +0.01310]`), with a packing trade-off of `11/48` vs `12/48` completions (`222` vs `224` items).
- **External BED-BPP Real Warehouse Order Prefixes & `±20%` Sensitivity ([protocol](experiments/v10_bedbpp/PROTOCOL.md), [manifest](experiments/v10_bedbpp/bedbpp_order_manifest.json))**:
  - Source: [BED-BPP Dataset](https://floriankagerer.github.io/dataset/) (Kagerer et al., *IJRR* 2023, `doi:10.1177/02783649231193048`; raw 78.3 MB JSON cached externally and never redistributed). `64` frozen eight-item `euro-pallet` prefixes (`512` items, `seed = 2026121801`) + disjoint `256`-order prior, `200 mm` grid quantization, exact continuous weights (`kg`).

| Policy (`64` BED-BPP Prefixes, `104.5 s` total) | Completed (`/64`) | Packed (`/512`) | Prefix Mean / p05 (g) | Final Nominal Mean / p05 (g) | Combined Stress (`μ=0.60` + Upper +20%) Mean / p05 (g) | Stacks `< 0.25 g` (Nom / Stress) | Runtime (`s/ord`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `v09_reserve` | `26` (`40.6%`) | `417` | `0.36339 / 0.24652` | `0.35702 / 0.24652` | `0.33206 / 0.23086` | `4 / 11` | `0.707` |
| `v09_forecast` | `26` (`40.6%`) | `421` | `0.33896 / 0.23294` | `0.33789 / 0.22918` | `0.31374 / 0.21513` | `7 / 14` | `0.028` |
| `v10_cert_reserve` | `26` (`40.6%`) | `417` | `0.36339 / 0.24652` | `0.35702 / 0.24652` | `0.33206 / 0.23086` | `4 / 11` | `1.309` |
| **`v10_cert_forecast`** | **`26` (`40.6%`)** | **`420`** | **`0.34158 / 0.24520`** | **`0.34050 / 0.24520`** | **`0.31632 / 0.23086`** | **`5 / 13`** | **`0.061`** |

`v10_cert_forecast` matched `26/64` completions (`420` vs `421` items), lifted prefix `p05` by `+5.26%` and combined-stress `p05` by `+7.31%` (`0/64` rest instabilities across all 6 perturbation regimes; `11.6×` faster than `v09_reserve`), while honestly disclosing a clear **regime boundary**: `13/64` stacks remained `< 0.25 g` under combined stress, paired mean CIs included zero (`[0.00000, +0.00701]`), `v09_reserve` had higher mean stability, and `0/64` projected grocery prefixes exhibited material 4-axis overestimates (`> 1e-3 g`).

![BED-BPP Sensitivity Sweep](experiments/v10_bedbpp/fig_bedbpp_sensitivity.svg)

*Figure 5: BED-BPP 64 real-order prefix stability across 6 out-of-model `±20%` friction and mass perturbation regimes.*

---

## 4. Generative AI Transparency & Verification Statement

StackGuard uses generative AI to improve engineering decisions, particularly which transport-load scenarios should be simulated to expose weak pallet layouts. The deterministic MATLAB and Simscape models evaluate every proposed case. Our workflow follows the [Challenge judging guidance](https://www.mathworks.com/academia/students/competitions/student-challenge/global-student-challenge.html) and [MathWorks Generative AI Guidelines](https://github.com/mathworks/MATLAB-Simulink-Challenge-Project-Hub/wiki/Generative-AI-Guidelines).

### 4.1 From AI hypothesis to measurable engineering evidence

1. **Propose.** The [frozen 24-hypothesis pool](experiments/v10_simscape/genai_3d_hypotheses_pool24.json) records candidate layouts, mass modes, friction factors, acceleration directions, waveforms, amplitudes and physical rationales. For example, P01 probes the 315° weakness of `diag_band` at 0.82 times its nominal four-axis capacity; P03 adds repeated diagonal pulses to probe cumulative rocking.
2. **Constrain and simulate.** [Track C v2](experiments/v10_simscape/TRACKC_V2_PROTOCOL.md) samples 12 frozen hypotheses per seed and allocates 12 additional evaluations for local refinement, with the same deduplication filter as adaptive search. Each of the four methods has a 24-simulation budget per seed. Five pre-registered seeds and reuse of the deterministic physics baseline yield 384 unique Simscape runs. The [MATLAB runner](matlab/simscape/run_trackc_stress3d_v2.m) constrains the candidate space and records slip, tilt, failure labels and stability-gate decisions.
3. **Evaluate and refine.** Use simulated failure observations and the conservative omnidirectional gate to identify risky loading conditions and guide further layout checks; see the separate UR10e replan demonstration in §3.2. The hypothesis pool is an offline, frozen input. No live LLM call is required to reproduce the benchmark or run the placement gate.

| Equal-budget stress testing (5 seeds, mean per seed) | Random LHS | Adaptive search | Physics rules | GenAI hybrid |
|---|---:|---:|---:|---:|
| Distinct failure families (layout and failure mode, max 8) | 1.00 | 2.20 | 3.00 | **4.40** |
| Simulated failures (out of 24) | 1.20 | 3.40 | 11.00 | 10.40 |
| Lowest failure amplitude, fraction of nominal four-axis capacity | 0.869 | 0.873 | 0.850 | **0.823** |

The hybrid found more distinct families than physics rules in all five seeds (one-sided exact paired test `p = 0.03125`, two-sided `p = 0.0625`). These results support broader failure discovery and deeper probing relative to the physics rules. Raw failure-count superiority was not established (`p_two-sided = 0.875`). Across all methods, the robust gate rejected 86/86 simulated failures and 193/298 non-failing cases. These are model-specific results with a small number of seeds and a conservative rejection trade-off, not industrial safety evidence or a comparison of entire AI-system computational cost.

**Zero-rerun symmetric 12+12 stage ablation & failure-family attribution** ([audit_genai_ablation.py](experiments/v10_simscape/audit_genai_ablation.py), [trackc_v2_genai_attribution.json](experiments/v10_simscape/trackc_v2_genai_attribution.json)): Because `Adaptive_BO` (`12` LHS + `12` deduplicated local mutations) and `GenAI_Hybrid` (`12` frozen LLM hypotheses from `P01..P24` + `12` deduplicated local refinements) share the exact same 12+12 budget split and near-duplicate tabu filter, slicing the archived 384 runs by `source` isolates the contribution of the GenAI semantic prior without rerunning Simscape:

| Archived Stage / Method Slice (5 seeds) | Sim Budget / Seed | Simulated Failures (Hit Rate) | Families / Seed (Mean ± SD) | Union Families Covered (`/6` Observed) |
|---|---:|---:|---:|---:|
| `Adaptive_BO` Stage 1 (`lhs` init only) | `12` | `4 / 60` (`6.7%`) | `0.80 ± 0.45` | `3 / 6` |
| `Adaptive_BO` Stage 2 (`adaptive_mut`) | `12` | `13 / 60` (`21.7%`) | — | `4 / 6` (misses `edge_0_m20:toppled`, `bridge_1:slipped`) |
| `Physics_Rules` (deterministic full budget) | `24` | `11 / 24` (`45.8%`) | `3.00 ± 0.00` | `3 / 6` (misses both `diag_band` modes & `bridge_1:slipped`) |
| **`GenAI_Hybrid` Stage 1 (`P01..P24` LLM prior only)** | **`12`** | **`35 / 60` (`58.3%`, `8.75×` LHS)** | **`4.20 ± 0.84` (`[4,3,5,4,5]`)** | **`6 / 6` (all observed families)** |
| `GenAI_Hybrid` Stage 2 (`refine_cov` + `refine_deep`) | `12` | `17 / 60` (`28.3%`) | lifts total to **`4.40 ± 0.55`** | adds a missing family in `1/5` seeds & deepens `min(a/M4)` in `3/5` seeds |

- **Unique failure-family attribution**: Across all 5 seeds, `GenAI_Hybrid` is the **only** method that covers all **`6/6`** observed `(layout, mode)` failure families (`Random_LHS`: `2/6`, `Physics_Rules`: `3/6`, `Adaptive_BO`: `4/6`). In particular, `bridge_1:slipped` is discovered exclusively by LLM hypothesis `P19` (`270°`, worst mass corner), while `Physics_Rules` misses both `diag_band:toppled` and `diag_band:slipped` (`0/5` seeds) and `Adaptive_BO` misses `edge_0_m20:toppled` (`0/5` seeds).

**Reproduction evidence:** [raw simulation CSV](matlab/simscape/trackc_v2_results/trackc_v2_runs.csv), [per-seed summary](matlab/simscape/trackc_v2_results/trackc_v2_seed_summary.csv), [statistics JSON](matlab/simscape/trackc_v2_results/trackc_v2_stats.json), [zero-rerun ablation JSON](experiments/v10_simscape/trackc_v2_genai_attribution.json).

### 4.2 Documented AI assistance during development

| Tool | Recorded contribution and evidence |
|---|---|
| ChatGPT / Codex | Assisted derivation, prototype implementation, counterexamples, test design and numerical/documentation review. See [research log](docs/RESEARCH_LOG.md) and [submission audit](coordination/codex_submission_audit.md). |
| Gemini via Antigravity | Literature reconnaissance, V1.0 redesign and experimental controls. See [review](coordination/gemini_review.md); distinguish abstract-level findings from full-text verification. |
| Muse | Proposed the stability/robot/dynamics narrative and an equal-budget failure-family test. See [review](coordination/muse_simscape_review.md). |
| DeepSeek | Examined geometric bounds, contact mechanics and assumptions; supplied diagnostic checks. See [review](coordination/deepseek_simscape_review.md). |
| Claude | Challenged single-seed and near-duplicate bias; recommended the five-seed deduplicated benchmark. See [audit](coordination/claude_global_audit.md) and [decision record](coordination/lead_global_audit.md). |

### 4.3 Verification, traceability and responsibility

Reported results are based on archived solver and simulation outputs, with the [regression suite](tests/test_stackguard_regression.py), seeds, protocols and raw logs available for inspection. Known misses (E6), protocol deviations (E2), the null failure-count comparison and conservative rejections remain disclosed. Preserve original AI prompts/replies where available and record the actual generating model/version if known; the frozen pool currently identifies the generator role. The student author is responsible for reviewing, understanding, explaining and reproducing the submitted work, and should confirm that responsibility has been fulfilled before submission.

---

## 5. Quick Reproduction & Automated Verification

### Python Environment & Regression Suite (`Python 3.11+`, pinned in [requirements.txt](requirements.txt))
```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/verify_reproducibility.py
python verify_independent10.py
python experiments/v10_simscape/compute_simscape_ref.py
python experiments/v10_simscape/audit_genai_ablation.py
python experiments/v10_online/eval_v10_online.py
# External BED-BPP benchmark (download bed-bpp_v1.json from https://floriankagerer.github.io/dataset/ outside repo):
python experiments/v10_bedbpp/eval_bedbpp_sensitivity.py --bedbpp-json /path/to/bed-bpp_v1.json
```

### MATLAB Online / Desktop R2026b (`Simscape Multibody`, `Robotics System Toolbox`, `Optimization Toolbox`)
```matlab
% 3-second Judge Quickstart (native linprog gate, parity check, Box 5 decision & polar plot):
Run_StackGuard_Demo

% Full archival suites:
addpath('matlab', 'matlab/simscape', 'matlab/trackb', 'matlab/video');
res1 = run_simscape_stage1('experiments/v10_simscape/simscape_fixtures.json', 'stage1_results');
res2 = run_simscape_stage2('experiments/v10_simscape/simscape_fixtures.json', 'stage2_results');
outB = run_trackb_ur10e('experiments/v10_simscape/simscape_fixtures.json', 'trackb_results');
outC = run_trackc_stress3d_v2('experiments/v10_simscape/simscape_fixtures.json', 'experiments/v10_simscape/genai_3d_hypotheses_pool24.json', 'trackc_v2_results');
```

---

## 6. Scope, Pre-Registered Misses & Honest Limitations

1. **Pre-registered `E6` miss & `E2` protocol deviation**: `M4 / A_ramp(315°) = 1.240` missed our pre-registered `1.25` threshold by `0.0105` (`E6_pass = false`; the `3.2 mm` contact spheres are a plausible contributor to the `3.8%–9.1%` angular ramp offset, while measured 3D anisotropy `A_ramp(0°)/A_ramp(315°) = 1.350` matches exact SOCP `1.350`). For `E2`, both the executed directional `[0.90, 1.15]·SOCP` score (`16/16`) and the literal earlier protocol `[disk_lower, 1.10·disk_upper]` score (`13/16 = 81.25%`) are disclosed.
2. **Track C v2 statistical scope & conservative false-rejection cost**: Across 5 seeds (`384` unique 3D runs, `0.0%` near-duplicates), `GenAI_Hybrid` outperforms `Physics_Rules` on distinct failure families (`4.40 ± 0.55` vs `3.00`, `5/5` seeds, $p_1 = 0.0312$) and deepest breach (`0.823` vs `0.850`, `5/5` seeds, $p_1 = 0.0312$), but shows no raw failure-count advantage over `Physics_Rules` (`10.40` vs `11.00`, $p_2 = 0.875$; `Physics_Rules` omits `ratchet_5`, and `GenAI_Hybrid` draws from one frozen 24-hypothesis pool). StackGuard's `86/86` (`100%`) failure recall carries `193/298` (`64.8%`) non-failure rejections under the worst-corner conservative gate.
3. **Simulation-to-reality & Project #254 integration gap**: All benchmarks model rigid axis-aligned cartons without cardboard crush, stretch wrap, continuous collision sweep, gripper dynamics, or URSim/RTDE physical hardware validation. BED-BPP validation covers 64 eight-item `200 mm`-quantized prefixes rather than full-length 43-item warehouse pallets. V0.9 (`b13b47a`) remains the documented historical baseline alongside V1.0 candidate `v10_cert_forecast`.

### Claims & Limitations At-a-Glance

| Topic | Verified Claim | Explicit Limitation / Counter-Evidence |
|---|---|---|
| **Omnidirectional Gate** | `≈ 7.23e-13 g` MATLAB vs Python polyhedral LP parity (`66 ms` / 16 dirs); circular SOCP bracketed within `2e-6 g` | Assumes rigid axis-aligned boxes, fixed contact geometry, and quasi-static Coulomb friction without crush or force caps |
| **3D Simscape Calibration** | `E1 PASS` (`min ratio = 1.0001`), `E3 ρ = 1.000`, `MaxStep/2 ≤ 1.03%`, 3D `diag_band` anisotropy `1.350` matches SOCP | Pre-registered **`E6` missed** (`1.240 < 1.25`, retained); **`E2` protocol deviation** (`16/16` executed `[0.90,1.15]` vs `13/16 = 81.25%` literal earlier bracket) |
| **GenAI Track C v2 (`5` seeds)** | `0.0%` near-dup (`384` unique sims); beat all baselines `5/5` seeds on distinct families (`4.40` vs `3.00` for physics rules, $p_1=0.0312, d_z=+2.56$); symmetric Stage-1 ablation shows 12 frozen LLM hypotheses alone hit `58.3%` (`35/60`) and `4.20` families/seed (`6/6` union) vs `6.7%` (`4/60`) for 12 LHS seeds; deepest breach improves `5/5` against physics rules (`0.823` vs `0.850`) | Two-sided exact permutation $p_2 = 0.0625$ ($n=5$ floor); no supported raw failure-count superiority over `Physics_Rules` (`10.40` vs `11.00`, $p_2=0.875$); Stage-1/Stage-2 attribution is a post-hoc slice of the frozen archive rather than a newly simulated live-LLM loop |
| **Conservative Screening** | `86/86` (`100.0%`) discovered 3D failures rejected (`FN = 0`) at the baseline `γ = 1.00` screening threshold | `193/298` (`64.8%`) non-failing stress runs also rejected at `γ = 1.00` (see tunable operating-point curve below) |
| **External BED-BPP (`64 × 8`)** | `v10_cert_forecast` kept `26/64` completions (`420/512` items), lifted prefix `p05 +5.26%` & combined-stress `p05 +7.31%` (`0/64` rest instabilities) | `13/64` stacks `< 0.25 g` under combined stress; paired mean CI includes `0`; `0/64` material `M4` overestimates on wide `200 mm`-projected grocery boxes (regime boundary) |
| **Project #254 Robot Loop** | UR10e 6-box kinematic loop rejects Box 5 Cand 1 (`0.1540 g`) → Cand 2 (`0.5543 g`); Hero `315° @ 0.23 g` ramp tilt `6.64° → 0.002°` | Sampled collision checks (every 3rd waypoint, `IgnoreSelfCollision='on'`); separate Simscape replay; no physical robot / URSim RTDE deployment yet |

### Supplemental joint mass/friction uncertainty audit (2026-12-19, V1.1)

[Joint uncertainty proof and reproducible evidence](experiments/v11_joint_uncertainty/README.md) reduce the fixed-geometry quasi-static model to the minimum admissible friction coefficient and all mass-box vertices, then bound the common all-direction disk using inscribed/circumscribed cones (independently verified against [Claude Opus 5.5 review](coordination/claude_v11_audit.md) and enforced in CI via `tests/test_stackguard_regression.py`). An [exact rational three-box counterexample](experiments/v11_joint_uncertainty/exact_counterexample.json) proves a nominal disk of at least `7/10 g` (`0.7000 g`) drops to at most `9/13 g` (`≈ 0.69231 g`) under reduced friction `6/5` — an exact shortcut overestimate of `1/130 g` (`1/90 ≈ 1.11%` exact rational gap; `1.75%` in 32-ray numerical LP). Thus the nominal-capacity/friction-cap shortcut is not generally a joint-uncertainty certificate within the stated rigid-body model.

For the four existing Simscape fixtures (48 mass corners, 32 directions and 32-ray cones at `0.8·μ`), the numerical joint disk lower bounds are `0.41019683` (`bridge_0`), `0.59394535` (`bridge_1`), `0.05658347` (`edge_0_m20`), and `0.19445436 g` (`diag_band`). On the two slip-limited bridges, `L/U = cos(π/32) ≈ 0.995185` (`-0.48%`) reflects 32-ray friction-cone discretization (verified across 32/128/256 directions), whereas tipping-limited `edge_0_m20` and `diag_band` have `L = U`. No overestimate beyond numerical tolerance was established for the previous screen on these four fixtures. Applying the new conservative lower bounds to the **same archived 384 simulated runs** retains `86/86` failure rejections (`FN = 0` follows monotonically from tighter thresholds) while increasing non-failure rejections from `193/298` (`64.8%`) to `198/298` (`66.4%`, +5 `settled` bridge runs). **Opt-in MATLAB integration**: [`matlab/trackb/stackguard_gate_lp.m`](matlab/trackb/stackguard_gate_lp.m) now exposes an optional, default-off 7th argument `jointOpts` (`mu_min`/`mu_scale`, `mass_intervals`/`mass_rel_bound`, exact vertex enumeration, and 2D convex-hull inradius matching `audit_joint_bounds.py`), demonstrated in [`Run_StackGuard_Demo.m`](Run_StackGuard_Demo.m) §3 on both the 3-box exact counterexample and 8-corner `diag_band`. Default nominal MATLAB gate behavior, archived Simscape runs, and online policies remain frozen and unchanged.

### Gate Conservatism Operating-Point Trade-Off (Archived 384 Unique 3D Sims)

Re-thresholding the archived `384` unique Track C v2 runs against `a_peak_g > γ · cert_robust` shows an observed zero-false-negative operating point at **`γ = 1.00`**; relaxing this screening threshold by `+5%` misses `9` simulated failures in this archive. The threshold `cert_robust = min(disk_socp_lower_32(socp_worst), 0.80·μ)` combines a quasi-static bound and a friction cap. Applying the scalar cap alone does not prove joint feasibility under reduced friction and perturbed masses; that requires independent contact-equilibrium verification at the changed parameters. The re-thresholding results are empirical within the stated models:

| Threshold Multiplier `γ` | Failure Recall (`TP / 86`) | Missed Simulated Failures (`FN`) | Non-Failure Rejection (`FP / 298`) | Total Rejected (`/ 384`) |
|---:|---:|---:|---:|---:|
| `0.95` | `86 / 86` (`100.0%`) | `0` | `229 / 298` (`76.8%`) | `315 / 384` |
| **`1.00` (Baseline Screen)** | **`86 / 86` (`100.0%`)** | **`0`** | **`193 / 298` (`64.8%`)** | **`279 / 384`** |
| `1.05` | `77 / 86` (`89.5%`) | `9` | `137 / 298` (`46.0%`) | `214 / 384` |
| `1.10` | `59 / 86` (`68.6%`) | `27` | `85 / 298` (`28.5%`) | `144 / 384` |
| `1.15` | `42 / 86` (`48.8%`) | `44` | `60 / 298` (`20.1%`) | `102 / 384` |
| `1.20` | `21 / 86` (`24.4%`) | `65` | `29 / 298` (`9.7%`) | `50 / 384` |
