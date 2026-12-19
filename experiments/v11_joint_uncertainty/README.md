# Joint mass–friction uncertainty: quasi-static certification audit

**Scope (2026-12-19, V1.1):** quasi-static rigid-body equilibrium certification under joint box-bounded mass and friction uncertainty, extending fixed-friction mass-corner and angular bounds while preserving archived V0.9/V1.0 policies and Track C logs unchanged.

## 1. Model and exact reduction

Let acceleration a be a horizontal two-vector in units of g. For fixed box geometry, contact points and centered masses, write equilibrium as

```text
W f = b(m,a),     f ∈ K(μ).
```

W is the fixed contact wrench matrix. The normal force at each contact is nonnegative and the tangential force lies in its circular Coulomb cone. For fixed a, the load b(m,a) is affine (in fact linear) in the mass vector m. For fixed m, it is affine in a. We assume rigid horizontal contacts, fixed centers of mass, no contact-force caps or adhesion and independent bounds m_i ∈ [l_i,h_i] with positive masses. The existing solver uses a common friction coefficient μ ∈ [μ_min, μ_max]. The same argument handles separate contact coefficients if a solver implements their separate cones.

The certification quantifier is "for every admissible (μ,m,a), there exists a feasible contact-force vector." Forces may change with the realization.

1. Friction cones are nested when μ increases. Thus it is necessary and sufficient to consider μ_min for all friction realizations. With independent per-contact bounds this becomes their componentwise lower endpoint.
2. For fixed a at μ_min, express m as a convex combination of the mass-box vertices. If the corner loads have feasible contact forces, the same convex combination of those forces satisfies equilibrium at m and stays in the convex cone. The converse holds because each corner is admissible.
3. For each corner m_v, the acceleration feasibility set is convex (projection of linear equilibrium and convex contact constraints). If it contains the origin and feasible directional endpoints from an inscribed polyhedral friction cone, their convex hull is an inner set. Let L_v be its centered inradius. Let U_v be the minimum sampled radial capacity using a circumscribed polyhedral friction cone. The circular-cone robust disk radius lies between L = min_v L_v and U = min_v U_v. A corner's individual hull need not be the same polygon as another's.
4. Any proven rest-infeasible admissible corner forbids a feasible acceleration disk containing the origin. An inner-cone rest failure alone is insufficient evidence of circular-cone infeasibility, so the audit reports it separately.

These reductions follow from cone inclusion and convexity, independent of the numerical experiment. LPs use floating-point primal/dual residual checks; reported numerical brackets are not interval-arithmetic certificates. They concern equilibrium existence with the stated geometry; they do not establish contact selection by real dynamics, resistance to vibration, carton deformation, or hardware safety.

## 2. Exact counterexample to a scalar friction cap

The previous Track C screen takes the minimum of a nominal-friction quasi-static disk bound for one selected mass corner and 0.8 times the nominal friction coefficient. A friction cap alone cannot generally replace equilibrium at the changed coefficient.

The constructed bridge uses the existing planar B geometry extruded 4 m in y:

| Box | Lower corner (x,y,z), m | Upper corner (x,y,z), m | Mass, kg |
|---|---|---|---:|
| 1 | (0,0,0) | (1,4,1) | 1 |
| 2 | (1.3,0,0) | (2.3,4,1) | 4 |
| 3 | (0,0,1) | (2,4,2) | 4 |

- At nominal μ = 3/2, rational contact forces verify all four square vertices (±7/10, ±7/10) exactly. All exact force and moment balances and squared circular friction inequalities pass. Convexity gives a centered disk of radius at least **7/10 g**.
- At reduced μ = 6/5, project any feasible 3D force solution onto the x-z plane. It necessarily satisfies the planar equilibrium and endpoint friction constraints. A rational dual certificate proves the +x acceleration is at most **9/13 g**. Consequently the omnidirectional disk is no larger than 9/13 g.
- Therefore even a valid nominal disk bound of 7/10 would give min(7/10, 6/5) = 7/10, exceeding the reduced-friction upper bound by **1/130 g** (an exact relative overestimate of **1/90 ≈ 1.11%** over 9/13 g). This is an exact contradiction using degenerate positive mass intervals. It also disproves the unrestricted joint-mass/friction shortcut.
- Separately, numerical 32-ray, 32-direction LP brackets give nominal radius approximately 0.70443350 g and reduced radius approximately 0.69230769 g, a numerical gap of 0.01212581 g (about 1.75% of the reduced radius). The exact proof only needs the weaker rational lower bound of 0.7000 g (1.11% exact relative gap); it does not depend on numerical LP optimality.

See [exact rational forces and dual](exact_counterexample.json), [standalone exact verifier](exact_counterexample.py) and [numerical rows](counterexample.jsonl). The included verifier checks every contact force, equilibrium row and dual inequality using Python Fraction. Witness generation uses SciPy/SymPy; verification uses only the standard library. This is a deliberately constructed counterexample, not a held-out industrial layout. Uniformly scaling every dimension preserves the ideal equilibrium acceleration ratios; for example, scale 0.3 gives a 0.69 × 1.2 m base envelope and 0.6 m height.

## 3. Four frozen Simscape fixtures at minimum friction

We kept the existing fixture geometries and mass intervals unchanged and used μ_min = 0.8 μ. All 48 distinct mass corners of the four non-marginal fixtures were checked at 32 equally spaced directions, each with inscribed and circumscribed 32-ray cones. Positive rest feasibility is checked by the existing LP. The two single-box analytic cases bracketed their exact radii (0.2 and 0.5 g); both previously held-out rest-failure controls had an outer-cone infeasible corner, correctly rejecting the centered disk.

| Layout | Previous screen (g) | Joint-model numerical lower (g) | Joint-model numerical upper (g) |
|---|---:|---:|---:|
| bridge_0 | 0.41218160 | 0.41019683 | 0.41218160 |
| bridge_1 | 0.59681920 | 0.59394535 | 0.59681920 |
| edge_0_m20 | 0.05658347 | 0.05658347 | 0.05658347 |
| diag_band | 0.19445436 | 0.19445436 | 0.19445436 |

There is no resolved overestimate by the previous threshold on these four fixtures. The bridge thresholds lie at their numerical upper bounds; their `0.48%` lower-bound gap (`L/U = 0.99518473 = cos(π/32)` to `1e-11`, verified invariant across `32 → 128 → 256` directions) comes specifically from the 32-ray inscribed/circumscribed friction-cone ratio on these slip-limited layouts. Conversely, `edge_0_m20` and `diag_band` are tipping-limited (normal-force boundary), so their inscribed and circumscribed cone bounds collapse to `L = U` within numerical tolerance. The constructed bridge establishes the general mathematical issue separately.

Source geometry [simscape_fixtures.json](../v10_simscape/simscape_fixtures.json), source negative controls [layouts.json](../v10_independent/layouts.json). [All numerical results, per-corner radial values and summaries](bounds.jsonl).

## 4. Re-thresholding the existing Track C archive

The new fixed per-layout screen uses the numerical lower bounds above for the entire stated mass/friction interval. No new Simscape simulations were run. Deterministic Physics_Rules copies are verified identical apart from seed and counted once. The replay also matches all prior recorded gate decisions.

| Screening threshold | Simulated failures rejected (TP/86) | Missed failures | Non-failures rejected (FP/298) | Non-failures accepted |
|---|---:|---:|---:|---:|
| Archived screen | 86 | 0 | 193 | 105 |
| Joint-model lower bound | 86 | 0 | 198 | 100 |

Five additional non-failing archived runs are rejected; none changes from rejected to accepted, reflecting the expected conservatism trade-off on the archived 384-run Simscape suite. [Exact changed-row IDs and counts](rethreshold.json).

## 5. Reproduction

From the repository root (the audit uses the frozen prior solver and fixtures):

```bash
python experiments/v11_joint_uncertainty/audit_joint_bounds.py > experiments/v11_joint_uncertainty/bounds.jsonl
python experiments/v11_joint_uncertainty/counterexample.py > experiments/v11_joint_uncertainty/counterexample.jsonl
python experiments/v11_joint_uncertainty/exact_counterexample.py
python experiments/v11_joint_uncertainty/rethreshold_archive.py > experiments/v11_joint_uncertainty/rethreshold.json
```

**Opt-in MATLAB interface (`v1.1.2`, verified live in MATLAB Online R2026b Update 2)**: [`matlab/trackb/stackguard_gate_lp.m`](../../matlab/trackb/stackguard_gate_lp.m) provides an optional, default-off 7th argument `jointOpts` (`mu_min`/`mu_scale`, `mass_intervals`/`mass_rel_bound`) that builds the contact wrench matrix once at `μ_min`, enumerates mass-box vertices, checks rest feasibility at every vertex, and computes the exact 2D convex-hull inradius matching `audit_joint_bounds.py`. End-to-end execution in MATLAB Online ([archived log](../../docs/matlab_online_demo_run.txt)) confirms the 3-box counterexample (`0.7010 g > 0.6923 g`), 8-corner `diag_band` joint bound (`0.1945 g`, `1.151 s`), and 6-argument backward compatibility, while keeping all archived Simscape logs, V0.9 baseline, and V1.0 online candidate unchanged.
