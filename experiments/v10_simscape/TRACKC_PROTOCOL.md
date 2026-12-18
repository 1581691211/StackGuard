# Track C Protocol — Equal-Budget 3D Simscape False-Safe Failure Discovery

Status: **Pre-registered & frozen before MATLAB Online execution** (`genai_3d_hypotheses.json`, seed `2026121802`).
Follows Muse Round 4 guidance (`coordination/muse_simscape_review.md`): evaluate GenAI on discrete-continuous failure hypothesis generation + local optimizer refinement under an **identical 3D Simscape Multibody simulation budget**, with explicit kill criteria.

## 1. Common Parameter Space (Nominal 4-Axis "Safe" Region)

Every evaluation across all 4 methods tests a candidate strictly inside the nominal 4-axis heuristic safe threshold $M_4^{\text{nom}}$ (`a_peak_g = a_frac * M4_nom`, `a_frac ∈ [0.65, 0.98]`):

- `layout`: `{bridge_0 (M4=0.5152g), bridge_1 (M4=0.7335g), edge_0_m20 (M4=0.0622g), diag_band (M4=0.2650g)}`
- `mass_mode`: `{all_low, all_high, socp_worst, sweep_heavy}`
- `mu_scale`: `[0.80, 1.00]` (real surface/humidity friction degradation up to `-20%`)
- `angle_deg`: `[0, 360)`
- `wave_type`: `{ramp_hold (0.60s ramp + 0.45s hold), half_sine (0.20s), ratchet_5 (5 x 0.20s pulses @ 0.45s)}`
- `a_frac`: `[0.65, 0.98]`

Because `a_peak_g < M4_nom` for every single test, any 3D Simscape failure (`toppled` or `slipped`) is a verified **false-safe failure** of the baseline nominal 4-axis heuristic.

## 2. Four Equal-Budget Methods (`B = 24` 3D Simscape Runs Each; 96 Total)

1. **`Random_LHS`**: 24 Latin Hypercube samples (`rng(2026121802)`).
2. **`Physics_Rules`**: 24 deterministic engineering worst-case rules cycling layouts, worst axial/45° directions, worst/heavy mass corners, `mu_scale = 0.80`, and `ramp_hold` / `half_sine` at `a_frac = 0.95` & `0.85`.
3. **`Adaptive_BO`**: 12 LHS warmup runs + 12 adaptive elite-exploitation mutations targeting highest failure severity and deeper (lower `a_frac`) failures.
4. **`GenAI_Hybrid`**: 12 frozen GenAI semantic failure-hypothesis seeds (`genai_3d_hypotheses.json`, written prior to MATLAB execution using only static/LP geometry descriptions) covering 4 distinct physical mechanisms, followed by 12 local refinement runs inside active hypothesis families to maximize distinct `(layout, mode)` coverage and minimize `a_frac` among true failures.

## 3. Metrics & Kill Criteria

- **Primary metrics**:
  1. Distinct `(layout, failure_mode)` families discovered (max 8: 4 layouts × `{slipped, toppled}`).
  2. Total false-safe 3D Simscape failures discovered out of 24 budget.
  3. Deepest false-safe severity: `min(a_frac)` among confirmed 3D failures (lower = deeper breach inside nominal 4-axis safe zone).
  4. Invalid / duplicate proposal rate (budget penalty if `> 0`; kill gate `> 30%`).
- **Closed-Loop Defense Metric**: Fraction of all discovered 3D false-safe failures across all 96 runs that are caught by StackGuard's omnidirectional robust certificate (`min(disk_socp_lower_32(socp_worst), 0.80 * mu)`).
- **Kill Criterion**: If `GenAI_Hybrid` fails to exceed both `Physics_Rules` and `Adaptive_BO` on distinct failure families or deepest severity (`min a_frac`), or exceeds `30%` invalid/duplicate proposals, report the mixed/negative outcome transparently and narrow GenAI claims to explanation/hypothesis drafting rather than search superiority.
