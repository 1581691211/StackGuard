# StackGuard — 3-Minute Competition Video Storyboard & Recording Guide

**Competition**: MathWorks Global Student Challenge 2026 (`#GlobalStudentChallenge2026`)
**Published Video (1080p, 3:31)**: https://youtu.be/8uGq6s2md90
**Project**: `#254 — Adaptive Palletizing with Simulation Optimization`
**Target Duration**: `3:00` (`180 s`; official guidance 3–5 min, hard cutoff >6 min)
**Rubric Alignment**: Depth (20) · GenAI (20) · Utility (15) · Originality (15) · Code/Docs (15) · Video (15)
**Audited & Fact-Checked Against**: [codex_submission_audit.md](../coordination/codex_submission_audit.md) (all numbers verified against archived JSONs; see that report for Top 8 Judge Q&A defense scripts).

> **Color & Visual Discipline**: Consistent color coding across all scenes — **Red** = rejected / simulated failure, **Green** = model pass, **Blue** = StackGuard certificate. Avoid tiny terminal walls; keep every chart and number readable for at least 3–4 seconds at 1080p/30fps with English captions.

---

## 1. Audited 180-Second Shot-by-Shot Storyboard

| Time / Dur | Visual Scene & Rubric Target | Audited English Voiceover Script | Clean On-Screen Data Card |
|---|---|---|---|
| **0:00–0:20 (20 s)** | **Hook (Split-Screen Mechanics Explorer)**: Side-by-side real Simscape recordings of `sg_diag_0deg.slx` vs `sg_diag_315deg.slx` under the identical `0.23 g` slow `ramp_hold` clock + direction arrows; closing inset of polar curve. *(Depth / Video)* | *"The same stack, the same 0.23 g braking ramp, two very different outcomes. At zero degrees, it survives. At 315 degrees, the simulated stack tilts more than ten degrees and slips 112 millimeters. Yet the four-axis score gives both directions a green light. StackGuard exposes this hidden directional weakness."* | `0.23 g ramp-hold` · `0°: 0.04°` · `315°: 10.21°, 111.7 mm` · `4-axis M4 = 0.2625 g` |
| **0:20–0:45 (25 s)** | **Math & Native MATLAB Gate**: Zoom on convex polar envelope showing 4-axis sampling circle vs inscribed certified disk `M·cos(Δ/2)` and `inner LP ⊂ circular SOCP ⊂ outer LP`. Live run of `stackguard_gate_lp.m` (`linprog`). *(Depth / Originality)* | *"Four-direction sampling can overestimate a convex acceleration envelope by up to 41.4 percent in theory. We compute directional limits using equilibrium and inner friction cones, then inscribe a conservative disk. MATLAB's native linear program evaluates sixteen directions in 66 milliseconds on this layout, agreeing with the Python polyhedral reference to numerical precision."* | `Theoretical bound: +41.4%` · `diag_band SOCP gap: +35.0%` · `M·cos(Δ/2)` · `MATLAB vs Python LP: ≈ 7.23e-13 g` |
| **0:45–1:20 (35 s)** | **Simulink / Simscape Multibody Calibration**: Open `.slx` block diagram → zoom into 4-corner `Spherical Solid`, `Spatial Contact Force`, and `TimeVarying` apparent-gravity input → flash Mechanics Explorer → show `fig_polar_calibration.png` & `fig_ratchet_and_mass.png`. *(Depth / Code)* | *"In Simscape Multibody, we model compliant corner contacts and apply direction-dependent loads. Analytical sliding and rocking checks precede four-layout calibration. Across these layouts, the order of the weakest ramp thresholds matches the quasi-static prediction. The largest step-halving change is about 1.02 percent. One preregistered directional ratio missed its target, and we retain that result."* | `4 layouts · 16 matrix entries` · `ρ = 1.000 (4 layouts)` · `MaxStep/2 ≈ 1.02%` · `E6: 1.240 < 1.25 (miss)` · `16/16 within executed 0.90–1.15×SOCP*` *(footnote: protocol deviation in README)* |
| **1:20–2:00 (40 s)** | **GenAI Equal-Budget Stress Testing (20-pt Core)**: Show frozen `genai_3d_hypotheses_pool24.json` rationale → parameter fields (`layout, mass_mode, mu_scale, angle, wave`) → 3D Simscape 5-pulse capsize trace (`179.94°`) → `fig_trackc_v2_5seeds.png` (5 seeds, `0%` duplicates, shared tabu dedup). *(GenAI / Originality)* | *"Generative AI proposes structured, physically motivated stress tests combining contact topology, friction, mass, and load history, evaluated by the same Simscape backend with zero duplicates. Across five independent seeds and 384 unique 3D simulations, the hybrid matched physics rules on raw failure count, but beat every baseline on distinct failure-family coverage in all five seeds—averaging 4.4 versus 3.0 families—and probed deeper at 0.823 of the nominal margin. All 86 discovered failures exceeded our conservative robust gate."* | `5 seeds · 384 unique 3D sims · 0% near-dup` · `Families: 4.4 vs 3.0 (5/5 seeds, p1=0.0312)` · `Fails: 10.4 vs 11.0 (tied)` · `Deepest: 0.823×M4` · `86/86 failures rejected (193/298 non-failures also rejected)` |
| **2:00–2:45 (45 s)** | **#254 UR10e Closed-Loop Decision & Hero Replan**: Robotics System Toolbox UR10e 6-box trajectory view + side-by-side Box 5 Candidate 1 (red dashed, rejected) vs Candidate 2 (solid, selected) → final 6-box stack → independent hero `diag_band` Before vs After under identical `315°, 0.23 g` `ramp_hold` + time-history traces. *(Utility / Depth / Video)* | *"Now the certificate changes a robot placement decision. In our six-box UR10e simulation, the first candidate for box five scores 0.154 g, below the 0.25 g requirement. The alternative scores 0.554 g and is selected. Sampled trajectory checks report no collision flags. In a separate diagonal test, replanning more than doubles the certificate. Under the same 315-degree, 0.23 g ramp, the simulated response changes from large tilt and slip to negligible motion."* | `Reject 0.1540 < 0.25 g → Select 0.5543 g` · `6 boxes · sampled collision flags = 0` · `Hero ramp: cert 0.1907 → 0.3923 g; tilt 6.64° → 0.002°; slip 72.4 → 0.028 mm` |
| **2:45–3:00 (15 s)** | **Online Benchmarks, BED-BPP & Reproducible Closing**: Dual summary card (Synthetic 144 orders + BED-BPP 64 real-order prefixes), archived `.slx` & regression suite snapshot, public GitHub URL + `#GlobalStudentChallenge2026`. *(Utility / Code / Video)* | *"On synthetic orders, the candidate improves the certificate's lower tail. On 64 projected BED-BPP order prefixes, it retains 26 completions and improves prefix p05 by 5.26 percent. These are simulation and dataset results. StackGuard connects mathematical bounds, AI stress testing, and adaptive placement in a reproducible MATLAB workflow."* | `Synthetic: 36/96 (offline ceiling 52); p05 +7.46% / OOD +13.26%` · `BED-BPP: 26/64 prefixes, 420/512 items, p05 +5.26% (13/64 < 0.25 g under stress)` · `No hardware validation` |

*Rubric Coverage Check*: Simulink/Simscape >55 s (0:00–0:20 + 0:45–1:20 + hero replay), GenAI 40 s (1:20–2:00, Track C v2 5-seed deduplicated results verified), UR10e #254 Robot Loop 45 s (2:00–2:45).

---

## 2. Desktop Recording Commands (MATLAB R2026b Mechanics Explorer, 1080p @ 30 fps)

Record directly from archived `.slx` models into an **isolated output folder** (never overwrite archived result folders):

1. **Hook Split-Screen (`0:00–0:20`)**:
   - Open `matlab/simscape/stage1_results/sg_diag_0deg.slx` and `matlab/simscape/stage1_results/sg_diag_315deg.slx`.
   - Simulate (`StopTime = 1.50 s`), lock identical isometric camera angle in **Mechanics Explorer**, export 30 fps MP4 (`File -> Export Animation`).
2. **UR10e Closed-Loop & Hero Replan (`2:00–2:45`)**:
   - Run `run_trackb_ur10e('experiments/v10_simscape/simscape_fixtures.json', 'video_capture_trackb')` on Desktop MATLAB (or use exported `fig_trackb_ur10e_pallet.png` + `fig_hero_diag_replan.png`).
   - Export Mechanics Explorer MP4s of `sg_trackb_6box_final.slx` and `sg_hero_diag_replanned.slx`.
3. **Archived Figures Ready for Overlay**:
   - `matlab/simscape/stage2_results/fig_polar_calibration.png`
   - `matlab/simscape/stage2_results/fig_ratchet_and_mass.png`
   - `matlab/simscape/trackc_v2_results/fig_trackc_v2_5seeds.png` *(5-seed deduplicated primary chart; v1 preserved in `trackc_results/`)*
   - `experiments/v10_bedbpp/fig_bedbpp_sensitivity.svg`

---

## 3. Pre-Publication Guardrails (From Codex Audit)

- Confirm GitHub repository visibility is switched to **Public** with English root `README.md` before embedding the final URL/QR code.
- Never claim `"100% industrial prevention"`, `"zero IK error"`, `"Clarabel SOCP parity"` for MATLAB LP, or `"real hardware validation"`.
- Always distinguish Stage 1 (`10.21° / 111.7 mm`) from Track B Hero (`6.64° / 72.4 mm`), and `H01` (`0.820×M4` slip) from `H09` (`179.94°` 5-pulse capsize).
