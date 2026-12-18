# Mathematical review and directional mass screening

Development-only results following the V1.0 restart. V0.9 online policies and baseline solver remain frozen. Read the [independent audit](../../coordination/deepseek_review.md), [lead review with corrections](../../coordination/lead_math_review_v10.md), [Gemini follow-up](../../coordination/gemini_followup_review.md), and [frozen mass screening protocol](mass_protocol.md).

## Mathematical verification

Run `python audit10.py > experiments/v10_math_audit/verification.jsonl` from the root. Under Python 3.13.14 / NumPy 2.5.3 / SciPy 1.17.0:

- In the 3-box diagonal-support example supplied by DeepSeek with masses [1,1,1000], the ratio of the 4-axis inner-cone score to the all-direction circular-cone radius is within [1.41280217, 1.41280288]. Its support ratio is only 3.56% and its dimensions and masses are outside the V0.9 online benchmark. This verifies a contact-model counterexample without establishing a corresponding error rate in admissible online layouts.
- A ground-box mass can increase or decrease a directional capacity. The planar ground-screening argument preserves the worst mass corner without requiring monotonicity. The three-dimensional directional extension was tested on 3 geometries, 8 directions, and both 16-ray cones. All 48 comparisons agreed, with maximum absolute capacity difference 3.75e-13 g. The complete corner sets contained 320 corners and the reduced sets 120. These counts are computed by a validation run that enumerated the complete sets.
- Seven prescribed acceleration ramps in an undamped linear oscillator agreed with the analytic peak force ratio `1 + 2 |sin(theta/2)| / theta` within 2.52e-8. This models transient force demand before contact-mode changes, without predicting actual slide distance or carton damage.

## Extending mass screening beyond ground boxes

For every fixed acceleration, the contact wrench set is a convex cone in the ideal model. For box i, let `w_i(a)` denote the unit incremental weight and inertial wrench assigned to that box, with zero load increments on the others. Suppose `w_i(0)` and `w_i(Uu)` are feasible through the stack, where `U` is the directional maximum capacity at all-low masses. Then all intermediate increments are feasible by convexity. The worst capacity of a retained mass-corner set cannot exceed U, because it includes all-low. At that worst capacity, add feasible contact forces for the omitted mass increments to the retained corner force solution. The resulting feasible forces preserve the worst value under the full mass box. This criterion can eliminate some upper-box mass uncertainties. It assumes fixed contact geometry and friction, freely adjustable feasible forces per uncertainty realization, independent mass intervals, and no contact-force caps. No novelty conclusion follows from conic superposition alone.

`robust3d10.py` uses the existing `contact3d.capacity` for physical positive-mass corners. It uses a separate unit-load feasibility LP for screening because increments have zero load on the other bodies. `probe_mass10.py` compares four methods in 32 direction/layout combinations. All agree with full enumeration within 1e-7 g, with maximum absolute discrepancy 1.73e-12 g. These are fixed developmental examples; outcomes are not general speedups.

| Geometry | Full LPs | Ground LPs | Split-ground LPs | Unit-screen LPs | Unit-screen time (s) | Fastest baseline time (s) |
|---|---:|---:|---:|---:|---:|---:|
| Connected bridge | 512 | 128 | 128 | 80 | 0.317 | 0.590 |
| Narrow bridge | 128 | 56 | 56 | 60 | 0.186 | 0.191 |
| Two columns | 512 | 256 | 160 | 96 | 0.329 | 0.512 |
| Witness 102 | 1024 | 256 | 128 | 132 | 0.535 | 0.380 |
| Totals | 2176 | 696 | 472 | 368 | 1.368 | 1.673* |

*Total split-ground time, the strongest aggregate baseline. Single local runs with alternated execution order. There are two LPs per evaluated positive-mass corner (rest and peak). Unit-load screening used 204 extra feasibility LPs and evaluated 82 physical mass corners, for 368 total LPs. Full enumeration evaluated 1088 physical corners. The connected bridge removed two upper-box mass variables in all eight directions. The narrow bridge required more LP calls than ground screening, and witness 102 was slower than contact-component splitting. Preserve those negative results. A later validation can compare split-and-screen and a budget-aware screening rule, with larger previously unseen connected geometries and independent dynamic tests.

The mathematical and small computational findings motivate the V1.0 candidate of efficient uncertainty-aware quasi-static acceleration envelopes. Before changing the online policy, we will need separate geometry development/validation/test sets, a physically motivated uncertainty model, feasible runtime, a comparable full-enumeration baseline, and independent dynamics with Simulink/Simscape. Results presently cover only the inner 16-ray model in the mass-screening probe; its outer-cone and continuous-angle use requires further validation.
