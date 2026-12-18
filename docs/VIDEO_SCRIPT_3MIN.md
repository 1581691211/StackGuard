# StackGuard — 3-Minute Competition Video Shot-by-Shot Script

Target: **MathWorks Global Student Challenge 2026 — Project #254** (3:00 max; demonstrates **Simulink / Simscape Multibody ≥ 45 s**, **GenAI ≥ 40 s**, and **Robotics System Toolbox UR10e #254 closed-loop ≥ 45 s**).

Core One-Line Narrative (from Muse Round 4):
> **"StackGuard lets a palletizing robot not only fit variable boxes, but know when and in which direction a stack will fail—and change its mind before placing."**

---

## Shot List & Timing (Total 180 s)

| Time | Duration | Visual / Screen Recording | Voiceover (EN) | On-Screen Data Callout |
|---|---:|---|---|---|
| **0:00–0:25** | 25 s | **Hook — Split-Screen 3D Simscape Mechanics Explorer**: Left plays `sg_diag_0deg.slx` (survives `0.04°`); Right plays `sg_diag_315deg.slx` (**topples `10.21°`, `111.7 mm`**) under the exact same `0.23 g` acceleration! Overlay `fig_polar_calibration.png` (left panel). | *"Warehouse palletizing robots check gravity or 4 axial directions and flash green. Yet under the exact same 0.23 g braking load, this axis-aligned stack survives along 0 degrees—and collapses along 315 degrees. We proved 4-axis scoring can overestimate true omnidirectional stability by up to 41%."* | `4-Axis Score: 0.263 g (FALSE SAFE)` / `Simscape 3D @ 315°: 10.21° TOPPLE` |
| **0:25–0:55** | 30 s | **Math + Native MATLAB Certificate Gate**: Show convex feasible acceleration disk + `M·cos(Δ/2)` formula, then quick terminal/MATLAB overlay of `stackguard_gate_lp.m` (`Optimization Toolbox` `linprog`) running in `0.066 s` (`7.23e-13 g` parity vs direct Clarabel circular SOCP). | *"StackGuard replaces fragile 4-axis heuristics with a certified omnidirectional acceleration disk—proven via inner/outer friction cones and sampling bounds `M·cos(Δ/2)`. Running natively in MATLAB Optimization Toolbox, it evaluates 16 directions in 66 milliseconds with 1e-13 g exactness."* | `MATLAB linprog: 0.066 s (16-dir)` / `Parity vs SOCP: ≤ 7.2e-13 g` |
| **0:55–1:40** | 45 s | **Simulink / Simscape Multibody 3D Calibration (Stage 1 + Stage 2)**: Show `sg_settle_bridge_1.slx` block diagram (4-corner `Spherical Solid` patch contact proxy + `Spatial Contact Force` + `Mechanism Configuration` time-varying apparent gravity), pan to Mechanics Explorer 3D view, then zoom into `fig_polar_calibration.png` (`diag_band` + `bridge_1`) and `fig_ratchet_and_mass.png`. | *"To validate quasi-static bounds against true 3D multi-body contact without flat-face single-point degeneracy, we built a 4-corner sphere-contact proxy in Simscape Multibody R2026b. After passing analytical Coulomb sliding and Housner rocking self-checks, 3D Simscape matches our SOCP polar boundary across all 360 degrees with Spearman rank correlation 1.00 and under 1.02% solver-step sensitivity."* | `E1: 0 False-Safe` · `E2: 100% (16/16)` · `Spearman ρ = 1.000` · `MaxStep/2 ≤ 1.02%` |
| **1:40–2:20** | 40 s | **GenAI Equal-Budget 3D Failure Discovery (Track C)**: Show `genai_3d_hypotheses.json` rationale snippet (diagonal narrow-band + low friction + 5-pulse ratchet) feeding `run_trackc_stress3d.m` -> zoom into `fig_trackc_equal_budget.png` (all 3 panels) + highlight `28/28 (100%)` StackGuard catch rate. | *"Where does Generative AI genuinely add engineering value? Rather than replacing numerical optimizers on continuous tuning, GenAI reads contact topology and proposes interpretable discrete-continuous failure families—like 5-pulse diagonal ratchets—which a local optimizer refines inside Simscape. Under an equal 24-simulation budget inside the 4-axis safe zone, GenAI-Hybrid uncovered twice as many distinct failure families as deterministic physics rules—and StackGuard's robust certificate caught 28 out of 28 failures."* | `Equal Budget B=24` · `Distinct Families: 6/8 vs 3/8 (2×)` · `Cert Caught: 28/28 (100%)` |
| **2:20–2:50** | 30 s | **Track B (#254 UR10e Closed-Loop + Hero Replan)**: Show UR10e placing 6 variable boxes (`sg_trackb_6box_final.slx`), callout Box 5 rejection (`0.154 g < 0.25 g`) → automatic replan (`0.554 g`, `0.00 mm` IK error, `0` collisions), then split-screen Mechanics Explorer of `sg_hero_diag_replanned.slx` surviving the exact `315° @ 0.23 g` pulse (`0.00°` vs `6.64°` collapse)! | *"Finally, we close the loop on MathWorks Project #254 with a UR10e cobot in Robotics System Toolbox. On Box 5, our gate rejects a statically-balanced cantilever and replans a collision-free placement—and on the diagonal counterexample, replanning doubles the certified margin so the exact same 315-degree pulse that collapsed the stack now produces zero tilt."* | `UR10e: 6 Boxes, 0 Collisions` · `diag_band Replan: 6.64° -> 0.00°` |
| **2:50–3:00** | 10 s | **Closing Card**: V1.0 online paired summary (`+7.4%` / `+13.3%` tail safety recovery on 144 orders), transparent limitations note, GitHub repo QR/link & MathWorks #254 badge. | *"StackGuard—certified stability, 3D Simscape truth, and GenAI stress testing in one reproducible MATLAB workflow. Full code and `.slx` models are open on GitHub."* | `GitHub: StackGuard` · `All .slx & Seeds Reproducible` |

---

## Recording Checklist (MATLAB Desktop / Mechanics Explorer)

Run these commands locally in MATLAB (with GPU/OpenGL enabled) to capture crisp 1080p clips & UR10e figures:

```matlab
% 1. Mechanics Explorer 3D clips (export via Mechanics Explorer -> File -> Export Video, 30 fps)
open_system('matlab/simscape/stage1_results/sg_diag_0deg.slx');       sim('sg_diag_0deg');
open_system('matlab/simscape/stage1_results/sg_diag_315deg.slx');     sim('sg_diag_315deg');
open_system('matlab/trackb/trackb_results/sg_hero_diag_replanned.slx'); sim('sg_hero_diag_replanned');
open_system('matlab/trackb/trackb_results/sg_trackb_6box_final.slx'); sim('sg_trackb_6box_final');

% 2. High-res Track B UR10e 3D figure & hero time-history (MATLAB Desktop OpenGL)
addpath('matlab', 'matlab/simscape', 'matlab/trackb');
run_trackb_ur10e('experiments/v10_simscape/simscape_fixtures.json', 'matlab/trackb/trackb_results');
```
