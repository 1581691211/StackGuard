# Track C v2 Protocol — Multi-Seed Deduplicated 3D Simscape Failure Discovery

Status: **Pre-registered & frozen before MATLAB Online execution** (superseding single-seed Track C v1 after Claude Opus 5.5 global-prize audit `coordination/claude_global_audit.md` and user sign-off `coordination/lead_global_audit.md`).

## 1. Motivation for v2 Hardening

Track C v1 (`seed=2026121802`, `B=24`) showed `GenAI_Hybrid` doubling distinct failure-family coverage (`6/8` vs `3/8` for `Physics_Rules`) with deepest breach `0.820×M4` and `100%` (28/28) StackGuard catch rate, but had two judge-visible vulnerabilities:
1. Single-seed failure count (`14/24` vs `11/24`) was statistically underpowered ($p \approx 0.5$).
2. `GenAI_Hybrid` exhibited `25%` (`6/24`) near-duplicate proposals during local refinement (passing the `30%` kill gate, but below strong search hygiene).

## 2. Pre-Registered v2 Experimental Design

- **Common parameter space**: Identical to v1 (`a_frac ∈ [0.65, 0.98]`, `mu_scale ∈ [0.80, 1.00]`, 4 layouts, 4 mass corners, 3 waveforms `{ramp_hold, half_sine, ratchet_5}`), strictly inside the nominal 4-axis safe threshold $M_4^{\text{nom}}$.
- **5 Independent Pre-Registered Seeds**: `seeds = [2026121802, 2026121812, 2026121822, 2026121832, 2026121842]`.
- **Budget per seed per method**: `B = 24` 3D Simscape Multibody simulations (same `k=5e6`, `ode23t`, `MaxStep=1.5e-4 s`).
- **Four Methods**:
  1. **`Random_LHS`**: 24 stratified LHS samples per seed (`5 × 24 = 120` sims).
  2. **`Physics_Rules`**: 24 deterministic engineering worst-case rules (identical across seeds; evaluated once and paired against each seed without loss of generality, saving 96 redundant deterministic runs).
  3. **`Adaptive_BO`**: 12 LHS warmup + 12 adaptive elite-exploitation mutations per seed (`5 × 24 = 120` sims), wrapped in the **shared tabu deduplication filter**.
  4. **`GenAI_Hybrid`**: 12 seed hypotheses sampled without replacement per seed from a **frozen 24-hypothesis semantic pool** (`genai_3d_hypotheses_pool24.json`, stratified 3 per layout across 4 physical mechanisms, written strictly before execution) + 12 local refinement evaluations per seed (`5 × 24 = 120` sims), wrapped in the **identical shared tabu deduplication filter**.
- **Shared Tabu Deduplication Filter (Fairness Gate)**:
  - Before executing any refinement/adaptive proposal (`Adaptive_BO` and `GenAI_Hybrid` use the exact same helper function `is_near_dup_candidate`), check against all prior evaluations in that method+seed run using a strict margin (`same layout & mass_mode & wave_type`, `|Δangle| < 6.0°`, `|Δmu_scale| < 0.025`, `|Δa_frac| < 0.025` — strictly tighter than the evaluation near-dup metric `5.0° / 0.02 / 0.02`).
  - Up to 40 re-proposals are drawn with expanding perturbation radius before falling back to a novel stratified sample, guaranteeing near-duplicate rate **`< 10%`**.

## 3. Pre-Registered Statistical Tests & Claim Boundaries

For each metric (`n_distinct_families`, `n_failures`, `min_fail_a_frac`), report mean ± SD and median [min, max] across the 5 seeds, plus paired exact sign-flip permutation test ($2^5 = 32$ exact permutations; minimum possible two-sided $p = 0.0625$, one-sided $p = 0.03125$) and Cohen's $d_z$ paired effect size for `GenAI_Hybrid` vs `Physics_Rules` and `GenAI_Hybrid` vs `Adaptive_BO`.

- **Pre-committed Claim Discipline (User Sign-Off #1)**:
  - Near-duplicate rate must be `< 10%` and invalid rate `0%` for `GenAI_Hybrid`.
  - If `GenAI_Hybrid` exceeds `Physics_Rules` and `Adaptive_BO` on distinct failure families across all 5 seeds (one-sided exact permutation $p = 0.03125$) **and** on failure count, report both honestly with exact $p$-values and effect sizes.
  - If failure count does **not** reach significance (or overlaps `Physics_Rules`), **narrow the GenAI claim strictly** to *broader distinct failure-family coverage + structured interpretable failure hypothesis generation*, never claiming raw failure-rate superiority.
  - StackGuard robust omnidirectional certificate catch rate is reported across **all** discovered 3D false-safe failures over all 384 unique simulations.
