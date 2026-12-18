# V1.0 restart — feasibility probe

Baseline: `b13b47a4000acece126e929d5fc2acc156cee031` (V0.9). The superseded correlated pilot is excluded. The current probe is developmental, with fixed analytic cases and archived geometries, and does not tune an online placement policy.

Run from the repository root with Python, NumPy and SciPy:

```powershell
python probe10.py > experiments/v10_reopen/directional.jsonl
```

The records include versions, inputs, directional radial capacities, numerical bounds and elapsed time. Use 4, 8, 16 and 32 equally spaced directions with 16 friction rays, then 64 directions and 32 rays as a refinement. Test analytic friction-limited and tipping-limited single boxes, zero friction, two bridge cases, and the first three V0.8 offline witnesses by case ID. These archived layouts are development fixtures. No future-order information is used by any online decision in this probe.

## Inclusion argument

At a fixed rigid stack geometry, mass and friction coefficient, let `A f = b + C a`, where `f` contains nonnegative contact ray coefficients and `a` is the two-component horizontal pallet acceleration in units of g. For the circular Coulomb cone replace the nonnegative coefficients with contact forces in that cone. The feasible acceleration set is the projection of a convex set, and contains the origin for a rest-feasible stack. The inner and outer force cones induce nested acceleration sets.

Let `r*` be the largest centered Euclidean disk radius included in the circular-cone acceleration set. For sampled unit directions `u_i`, let `l_i` and `h_i` be the inner and outer radial maxima. The convex hull of the feasible points `l_i u_i` and the origin is contained in the circular-cone feasible set. Its centered disk radius `L`, computed from hull facet distances, therefore satisfies `L <= r*`. Since an included disk must be feasible in each sampled direction, `r* <= U = min_i(h_i)`. A simpler lower bound is `min_i(l_i) cos(pi/K)` for K equal angular intervals. This follows by inclusion of the regular polygon of that circumradius. Degenerate hulls have radius zero. The argument is valid in exact arithmetic; the implementation relies on floating-point LP and hull tolerances.

For nested directional grids and a fixed inner cone the hull can only expand and the sampled outer upper bound can only decrease. Doubling the number of sides in these particular inscribed and rotated circumscribed regular cone constructions also preserves inclusion. The 64-direction refinement is a tighter numerical bracket, not a continuous-angle independent truth.

## Scope and reproducibility

These are quasi-static rigid-body feasibility bounds under the assumptions of `contact3d.py`, with centered masses, a fixed geometry and horizontal contact surfaces. The interval describes a mathematical acceleration disk. The solver does not model vibration, compliance, dynamic friction, collisions, side supports or robot trajectories. No originality or physical safety conclusion follows from the probe.

## Results

All 32 directional-grid checks and 8 refined brackets passed. The following intervals use 8 directions and 16 friction rays. The analytic single-box values are 0.3, 0.4 and 0 g respectively.

| Geometry | Lower (g) | Upper (g) |
|---|---:|---:|
| Single friction-limited | 0.277164 | 0.300000 |
| Single tipping-limited | 0.400000 | 0.400000 |
| Zero friction | 0.000000 | 0.000000 |
| Centered bridge | 0.500000 | 0.500000 |
| Offset bridge | 0.450000 | 0.450000 |
| Witness 102 | 0.169643 | 0.169643 |
| Witness 107 | 0.201923 | 0.201923 |
| Witness 109 | 0.261831 | 0.261905 |

The 64-direction, 32-ray friction-limited single-box interval is [0.298555, 0.300000] g. Witness 109 still has a nonzero bracket width. The earlier 4- and 8-direction minima are sampled radial scores, so treating those numbers as universal disk radii is unjustified. In particular, the friction-limited analytic case has a conservative hull lower bound strictly below its known radius.

## Small generative stress probe

Run `python stress10.py --brief` to regenerate the fixed input (seed 110254). The three synthetic multisets each contain six distinct boxes with total volume at most the pallet volume. The generator is local Antigravity Gemini 4 Neon Low, prompted once using `coordination/gemini_stress_task.md`; its four full permutations per multiset and physical hypotheses are recorded in `gemini_permutations.json`. The generator sees the multiset and frozen Reserve rule. The placement rule sees only each arriving item and its current stack. This is retrospective stress testing on developmental synthetic multisets.

Run `python stress10.py > experiments/v10_reopen/stress.jsonl`. Each method contributes four distinct permutations per multiset. Compare uniform random permutations (seed 110354 + case ID), deterministic volume/mass/height sorting, and Gemini. The primary adversarial objective is minimum loaded count, with terminal lower bound used only among runs tied in count within the same multiset. Full per-run layouts, bound intervals, decision times, and first rejection causes are in the log. The methods run sequentially and share the LP cache, so timings are diagnostic only.

| Method | Loaded boxes (of 72) | Completed cases (of 12) | Geometry rejections | Worst count across cases 0/1/2 |
|---|---:|---:|---:|---|
| Random | 58 | 2 | 10 | 5 / 4 / 4 |
| Deterministic sorting | 57 | 5 | 7 | 2 / 3 / 3 |
| Gemini | 52 | 1 | 11 | 2 / 4 / 3 |

All 28 rejections were geometric; none lacked equilibrium after geometry admitted a placement. Gemini discovered more rejections than random or sorting in this small batch, but deterministic sorting matched or beat Gemini's worst loaded count on every multiset. Gemini and sorting shared one permutation in case 1. In case 0, Gemini predicted that the final large box in `[1,4,5,2,3,0]` would be rejected, yet Reserve packed all six. Its generated rationale is a hypothesis, not an observed mechanism. Since permutations have different item identities in their prefixes, this probe does not compare common-prefix stability across them. A held-out data split, distribution constraints, an adaptive non-LLM search baseline and dynamic failure labels are needed before testing a feedback loop. These results do not support expanding the current open-loop generator.

## Baseline replay

`baseline09_replay.jsonl` is a complete Windows replay of `python pilot09.py`. All 96 archived order-level count vectors agreed, with maximum absolute difference among 288 eight-direction capacity values 1.26e-14 g. Archived `report08.py`, `report09.py`, `report10.py`, `summary07.py`, `compare071.py` and `stress_summary.py` summaries were checked, and `test3d.py` and `robust.py` passed under Python 3.13.14, NumPy 2.5.3 and SciPy 1.17.0. The old correlated pilot is included only in the historical audit.
