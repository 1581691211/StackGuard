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
