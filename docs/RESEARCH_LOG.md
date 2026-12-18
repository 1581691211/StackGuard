# Current research status

> **Competition Showcase & Full Verified Results**: See [SUBMISSION_README.md](SUBMISSION_README.md) (English overview with verified MATLAB R2026b figures, reproduction commands, and honest limitations) and [docs/VIDEO_SCRIPT_3MIN.md](docs/VIDEO_SCRIPT_3MIN.md) (3-minute competition video storyboard).

V0.9 is the historical baseline (`b13b47a`); `v10_cert_forecast` is the verified V1.0 online candidate (`experiments/v10_online/README.md`, pending real-order BED-BPP validation per [Claude Opus 5.5 global audit](coordination/claude_global_audit.md)). The previous V1.0 correlated pilot is superseded at the user's request and remains only for historical audit. See [HANDOFF.md](HANDOFF.md) and [AGENTS.md](AGENTS.md) for local desktop collaboration.

## V1.0 restart development probes

The V0.9 benchmark was independently replayed on Windows with identical loaded counts for all 96 orders. Two preliminary probes investigate a centered horizontal acceleration disk and generative stress scenarios. `directional10.py` bounds the disk using the convex hull of feasible acceleration samples and outer-cone radial maxima. `probe10.py` checked eight fixed geometries. `stress10.py` compares Gemini-generated permutations with random permutations and deterministic sorting, using an equal evaluation budget on three developmental synthetic multisets. Gemini found 11 geometry rejections in 12 trials, compared with 10 and 7 for random and sorting, but did not improve the worst loaded count over sorting. No mechanical rejection was found. Details, replay commands and limitations are in [experiments/v10_reopen](experiments/v10_reopen/README.md).

Generative AI contributed independent desk research (Gemini), innovation assessment (Muse), mathematical review (DeepSeek), and a recorded set of proposed stress scenarios with physical hypotheses (Gemini). Codex verified source papers, re-ran the baseline and independently corrected the mathematical review's objection to mass-corner screening. Further work will examine physics-informed failure discovery, and independent MATLAB/Simulink and dynamic validation. No online policy change is accepted yet.

## V1.0 mathematical audit and mass-corner screening

`audit10.py` reproduces the directional sampling counterexample and verifies 48 three-dimensional analytic ground-mass corner reductions and a transient force-demand formula. `robust3d10.py` extends the mass-corner reduction with a unit-increment load feasibility condition. For 32 fixed development layout/direction combinations, full enumeration, geometric ground screening, contact-component splitting and unit-increment screening agree within 1e-7 g. Total LP calls including screening are 2176 / 696 / 472 / 368; results are mixed across geometries, and the model excludes force caps and compliance. See [mathematical audit and reproducible development results](experiments/v10_math_audit/README.md). The online V0.9 policy is still the accepted baseline.

A focused Claude Opus 5.5 independent review confirmed the mass-corner proof under its assumptions and challenged its sufficiency as a standalone research contribution. Two additional boundary fixtures (rest-infeasible uncertainty and zero acceleration margin) were verified with all four methods in `audit_claude10.py`. The reviewed screening condition remains a candidate computational lemma in a wider uncertainty-aware acceleration and dynamic-validation workflow. [Review and lead decision](coordination/lead_claude_gate_review.md).

## V1.0 independent held-out validation and MATLAB/Simulink R2026b verification

Ten independent synthetic geometries (seed `2026121801`) were validated with `validate_layouts10.py`, `validate_mass10.py`, `circular3d10.py` (direct circular Coulomb SOCP via CVXPY/Clarabel), and `verify_independent10.py` on both 0° and 11.25° offset 8-direction grids. All five exact polyhedral methods matched within `1e-7 g` across 256 total direction solves and rejected both partial-corner rest-failure fixtures; 732 primal unit-load witnesses replayed to `8.88e-16` residual and 1,280 circular SOCP corners per grid stayed inside the inner/outer polyhedral brackets within `2e-6 g`. On these held-out layouts, contact-component splitting with analytic ground screening (`split_ground`, 1,664 LPs, 9.94–11.43 s) was the fastest exact method, outperforming `unit` (2,312–2,348 LPs) and `split_unit` (2,184–2,220 LPs).

A controlled single-axis elasto-viscoplastic dynamic proxy (`dynamic10.py`, `dynamic_stress10.py`) was built and executed natively in **MATLAB Online R2026b Update 2 + Simulink** (`matlab/build_stackguard_dynamic.m`, `matlab/run_stackguard_dynamic.m`, `matlab/results/stackguard_dynamic_proxy_v10.slx`). All 29 frozen scenarios (`max |ΔF| = 2.884e-4 N`, `max |Δpeak_slip| = 4.441e-8 m`) and 48 exploratory burst-stress scenarios (`max |ΔF| = 2.079e-4 N`, `max |Δpeak_slip| = 2.908e-7 m`) matched the Python reference with identical onset/failure labels (`1/29` positive-control failure, `0/48` sub-static >5 mm failures; Gemini proposals reached the largest peak slip in both synthetic burst settings under the equal 6-simulation budget: `3.960 mm` vs `3.771 mm` and `1.715 mm` vs `1.644 mm`). The campus MATLAB Online license was verified to include `Simscape Multibody`, `Robotics System Toolbox`, `Simulink 3D Animation`, and `Optimization Toolbox`, enabling 3D multi-box contact and #254 trajectory validation next. See [independent validation summary](experiments/v10_independent/README.md) and [MATLAB README](matlab/README.md). V0.9 remains the active online policy baseline.

## V1.0 3D Simscape Multibody calibration & Track B (#254 UR10e closed-loop)

Following independent physics/math review ([DeepSeek](coordination/deepseek_simscape_review.md)) and judge-perspective review ([Muse](coordination/muse_simscape_review.md)), a 4-corner patch `Spherical Solid` contact proxy with time-varying apparent gravity was built and verified natively in **MATLAB Online R2026b Update 2 + Simscape Multibody + Robotics System Toolbox + Optimization Toolbox** ([full report & figures](experiments/v10_simscape/README.md)):

- **Stage 1 Analytic Self-Checks (`44.9 s`, 20 runs)**: Coulomb sliding stiffness/regularization spread `0.62%` (total slip within `+0.02%–0.72%` of exact `133.25 mm`); tall-block quasi-static tipping `0.2543 g` (`+1.72%` vs `0.2500 g`); corrected Housner `2°` free-rocking quarter-period `0.1127 s` (`k`-spread `0.04%`); `diag_band` at `0.23 g` survived `0°` (`0.04°`) and toppled at `315°` (`10.21°`, `111.7 mm`).
- **Stage 2 Full Calibration (`1,268.2 s`)**: Across 4 frozen layouts (`bridge_0`, `bridge_1`, `edge_0_m20`, `diag_band`) × 3 mass points × slow ramp vs `0.2 s` pulse, **E1 passed** (`min A_ramp/disk_lower = 1.000`, 0 false-safe cases), **E2 reached `100.0%`** (16/16 inside `[0.90, 1.15]·SOCP`), **E3 reached `Spearman ρ = 1.000`**, and `MaxStep/2` convergence stayed within **`1.02%`** (`< 5%` gate). 16-direction `diag_band` and 8-direction `bridge_1` polar curves (`matlab/simscape/stage2_results/fig_polar_calibration.png`) match the SOCP boundary tightly while exposing the 4-axis diagonal overestimate (`A_ramp(0°)/A_ramp(315°) = 1.350`; honest note: `M4/A_ramp(315°) = 1.240` vs `1.25` pre-registered threshold, and sub-uplift `0.85·disk_lower` multi-pulse ratchet runs stayed settled).
- **Track B (#254 UR10e Closed-Loop, `35.4 s`)**: Native MATLAB `linprog` gate (`matlab/trackb/stackguard_gate_lp.m`) matched Python `contact3d.py` to `≤ 7.23e-13 g` (`0.066 s` for 16 directions); `UR10e` placed 6 variable boxes with `0.00 mm` IK error and `0` collisions, triggering a real gate rejection & automatic replan on Box 5 (`0.1540 g → 0.5543 g`) with final 6-box Simscape verification (`0.003° / 0.03 mm` survived); on `diag_band` (`315° @ 0.23 g`), replanning lifted the certificate from `0.1907 g` to `0.3923 g` and turned a `6.64° / 72.4 mm` 3D collapse into `0.00° / 0.0 mm` survival.
- **Track C (Equal-Budget 3D Simscape False-Safe Failure Discovery, `253.0 s`, 96 runs)**: Under an equal 24-simulation 3D Simscape budget strictly inside the nominal 4-axis safe zone (`a/M4 ∈ [0.65, 0.98]`), pre-registered `GenAI_Hybrid` (12 frozen semantic hypotheses + 12 local refinements; `0` invalid, `6/24 = 25%` near-duplicates `< 30%` kill gate) found **`14/24` false-safe 3D failures across `6/8` distinct `(layout, mode)` families** and reached the deepest breach (`0.820 × M4`), outperforming `Physics_Rules` (`11/24`, `3/8`, `0.850`), `Random_LHS` (`2/24`, `2/8`, `0.901`), and `Adaptive_BO` (`1/24`, `1/8`, `0.843`). StackGuard's robust omnidirectional certificate caught **`28/28` (`100.0%`)** of all 3D false-safe failures discovered (`matlab/simscape/trackc_results/fig_trackc_equal_budget.png`). V0.9 remains the active online policy baseline; no physical carton-crushing or industrial throughput claim is made.

# StackGuard v0.7.1 | Preserving room for future boxes

This is a second policy, not a replacement. Run python3 stress.py for frozen V0.7 and python3 reserve.py for validation. Both print JSON lines (7 processes). Run stress_summary.py and compare071.py to summarize the archived logs. Contract and manifest pairs: stress.json / stress07, reserve.json / test071. Local audit revisions differ from GitHub snapshots.

Seed 25408: 96 synthetic orders, 48 each of length six and eight. Stop at first rejection. Guard loaded 470 boxes vs 479 for Edge. In case 15 the third placement improved prefix capacity from 0.54545 to 0.66667 g but split the floor available to the next box. Guard accepted only three of six. Reserve requires the largest clear rectangular area on the landing plane to be at least as large as after the Edge choice on the same current stack. It uses no future items. It packs all six in case 15. Free area does not guarantee support or future fit.

Fresh seed 7254, same distribution, 96 other orders, 672 items. Exclude case 15 replay. Edge / Guard / Reserve loaded 455 / 451 / 455. Each finished 23 orders. Compare eight-direction inner capacities on the shortest shared prefix of each order. Means 0.38653 / 0.40169 / 0.39271 g. Reserve tied Edge in count on every order, won 10 and tied 86 in capacity at tolerance 1e-7. Against Guard it gained boxes twice but lost capacity nine times. On 23 common completions the means are 0.30622 / 0.32382 / 0.31262 g. These are synthetic single-pallet results with a shared quasi-static evaluator. Volume, dynamic transport and industrial throughput are not inferred. AI assisted counterexample interpretation, policy implementation and tests.

# StackGuard v0.7 | Online grid placement

Python research benchmark. Run python3 online.py for JSON lines, python3 summary07.py to summarize the archived test07/stdout.txt. Cases 1-6 are development orders. Cases 7-18 shuffle the same six known items with Python seed 254. No robot trajectory, dynamic test or uncertain mass optimization.

Each item arrives once. Allow two horizontal orientations, vertical lowering on a 4 x 3 grid (0.2 m cells), maximum six layers of grid height. Require 60% support and static equilibrium. Stop on first rejection. All policies prioritize the lowest landing surface. Corner breaks ties by y then x. Edge maximizes support first, then uses that tie break. Guard scores the worst of four axial directions using an 8-sided inner friction cone before applying edge rules. Evaluation uses eight directions and 16 sides at common prefix length. All three policies placed every requested item in this run.

On 12 shuffled orders, mean minimum capacity in g was 0.32357 (corner), 0.34175 (edge), 0.36391 (guard). Guard beat edge on four and tied on eight at 1e-7 tolerance. Case 13 contributes about 63% of aggregate gain. Small synthetic benchmark with shared LP evaluation. No broad performance claim.

Pilot07 (directory pilot07) preserves the earlier centering tie break which stranded two sequences after one box. The change was informed by those six cases. AI assisted design, implementation and reporting.

# StackGuard v0.6 | 3D contact equilibrium

Run `python3 test3d.py` and `python3 robust.py` for the planar regression. Dependencies below. See checked3d/stdout.txt and contract3d.json. The manifest refers to the local audit workspace before publication.

Use contact3d.bracket(boxes, masses, mu, angle, sides=32). Box coordinates are opposite lower/upper corners in metres. Angles are degrees from +x toward +y for pallet acceleration. The return values bound the ideal circular-cone capacity in units of g, subject to LP tolerances. The inner polygon uses inscribed force rays. The outer polygon uses rotated rays scaled by sec(pi/sides). Each horizontal contact patch uses four corner forces with equal and opposite reactions. Every body balances three forces and three moments. Rest equilibrium is checked separately.

Only rigid axis-aligned boxes with centered mass, horizontal supports, common Coulomb coefficient, unlimited level floor and no side forces. Geometry tolerance 1e-10 m. No dynamics, robot, MATLAB, arbitrary rotation, 3D interval mass reduction or real transport certification. AI assisted implementation, test design and review.

## Bridge benchmark
Extending the V04 bridge along y reproduces its x thresholds. Holding top width at 0.8 m and changing its lateral centre from 0 to +0.1 m moves +y capacity from 0.50 to 0.55 g and -y from 0.50 to 0.45 g. Equal masses across layouts (1,1,2 kg), synthetic mu=1.5. This is a directional trade-off. The 24-direction sweep is discrete. Global COM places an upper bound of 0.45 g in -y for the offset case, consistent with the LP.

# StackGuard v0.5
Planar quasi-static pallet stability research prototype for MathWorks #254. No dynamic safety guarantee, no MATLAB integration yet.

Run with Python 3.12, NumPy 2.3.5 and SciPy 1.17.0 using python bridge.py then python robust.py. See V04.md for contact conventions. The checked directory contains the local benchmark and manifest. Local audit commit IDs differ from GitHub snapshot IDs.

## When can base masses be fixed at their lower limits?
Assume horizontal full floor support, centred rectangular boxes, common friction coefficient, no contact force caps, positive independent mass intervals and feasibility at rest at all corners. Fix a direction. Evaluate capacity U at all minimum masses. The worst capacity is at most U. Total horizontal balance also gives U <= mu in units of g.

For a ground box of width w and height h with U < w/h, an added mass at its centre can be supported independently by the floor for every acceleration a in [0,U]. Place its incremental pressure centre a*h/2 from the base midpoint opposite pallet acceleration. Split the normal load between endpoints by linear interpolation and give each reaction the same signed shear-to-normal ratio of magnitude a. This balances force and moment. Adding these forces preserves every contact cone without changing forces on the upper boxes.

Consequently the minimum over corners with all such masses low is also feasible at every omitted corner. Interpolation covers the mass box. With k eligible boxes only 2^(N-k) LPs are required, including the cached all-low solve. With none eligible use full enumeration. The implementation uses a 1e-8 numerical guard. The solver assumes valid inputs and does not check rest stability automatically.

## Evidence
10 fixed geometries or parameter sets, both directions. Compare to full enumeration within 1e-7. Timings are single runs, reduced first, and do not establish general speedups. Both methods share the LP backend. See checked/stdout.txt for the counts and values. The span cases are friction limited. No novelty claim.

Generative AI assisted with derivation, implementation, review and test selection. Independent review and physical validation remain pending.

## V0.8 offline diagnosis
Run `python3 diagnose08.py > diagnosis08.jsonl`, then `python3 report08.py`.
Among 73 incomplete Reserve orders, 16 exceed volume and 28 others have no supported path even before equilibrium checks (fixed sequence, integer grid, horizontal rotation, vertical drop, 60% support). The skyline determines all future geometric options at a fixed depth. The other 29 have replayable witnesses passing equilibrium at every step. Together with 23 completed orders, exactly 52/96 can finish under these assumptions with full foresight. This is an offline ceiling, not an online result.
First witnesses only: 23/29 reach 0.2 g final eight-direction quasi-static capacity (exploratory threshold, no safety claim), minimum 0.07296 g. Future experiment: sample possible continuations using training orders only, rank placements by simulated completion and capacity, compare with empirical sampling on new seeds. Never feed actual future boxes into the online policy.

## V0.9 one-step pilot
Run `python3 pilot09.py > pilot09.jsonl` then `python3 report09.py`.
Seed 90254, 96 IID synthetic orders (includes the initial 32 pilot orders), 672 boxes. Columns are Reserve, uniform, empirical. Forecasts sample 36 hypothetical next shapes including height using shared random quantiles, from 18 equiprobable types or frequencies in seed 25408. At Reserve's landing height maximize hypothetical next geometric fit, preferring Reserve on ties. Current placements require rest equilibrium. This can override Reserve's room and stability preferences. No future mass or actual suffix used.
Boxes 472/485/485, completions 33/36/36, mean eight-direction capacity on shortest shared order prefixes 0.35073/0.34378/0.34378 g. Exploratory single seed. No evidence here for learned sequence prediction. Test a capacity floor and correlated orders separately before model training.

## Archived V1.0 correlated pilot (superseded, not accepted)
Run python3 correlated.py > correlated.jsonl then python3 report10.py.
96 train and 96 test orders (1001/1002). Copy previous footprint with probability .65, otherwise redraw uniformly. Reserve, unconditional history, conditional history by current footprint, and conditional with local four-direction score veto. Boxes 503/507/509/509, completions 42/43/44/44. The veto does not guarantee improved eight-direction shared-prefix capacity. Single synthetic seed, no industrial claim.
