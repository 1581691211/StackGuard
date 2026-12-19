"""Mass-box + common-friction interval audit of existing StackGuard fixtures.

Python 3 + NumPy/SciPy; uses the unchanged contact3d inner/outer LP.
Run from repository root:
    python experiments/v11_joint_uncertainty/audit_joint_bounds.py
The output is a JSONL archive. No online policy or Track C labels are changed.
"""
import json
import math
import platform
import sys
from itertools import product
from pathlib import Path

import numpy as np
import scipy
from scipy.spatial import ConvexHull

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from contact3d import capacity

DIRECTIONS = 32
SIDES = 32
MU_FACTOR = 0.8
TOL = 1e-7


def emit(row):
    print(json.dumps(row, separators=(",", ":"), allow_nan=False), flush=True)


def hull_radius(radial, angles):
    theta = np.deg2rad(angles)
    points = np.vstack((np.array(radial)[:, None] *
                       np.column_stack((np.cos(theta), np.sin(theta))), [0, 0]))
    if np.linalg.matrix_rank(points, tol=1e-10) < 2:
        return 0.0
    eq = ConvexHull(points).equations
    return max(0.0, float(min(-eq[:, 2] / np.linalg.norm(eq[:, :2], axis=1))))


def rest_checked_capacity(boxes, m, mu, angle, sides, outer):
    try:
        return float(capacity(boxes, m, mu, angle, sides, outer))
    except ValueError as exc:
        if str(exc) == "No equilibrium at rest":
            return None
        raise


def audit(boxes, intervals, mu_min, name, old_gate=None, angles=None, sides=SIDES):
    """Both cone bounds in exact arithmetic; numerically approximate LP solves."""
    if angles is None:
        angles = [k*360.0/DIRECTIONS for k in range(DIRECTIONS)]
    assert len(intervals) == len(boxes)
    assert all(0 < lo <= hi for lo, hi in intervals)
    assert mu_min >= 0
    corners = list(product(*[sorted(set(x)) for x in intervals]))
    inner_hulls, inners, outers = [], [], []
    for m in corners:
        outer0 = rest_checked_capacity(boxes, m, mu_min, angles[0], sides, True)
        if outer0 is None:
            # Outer cone contains the circular cone, so this corner is a
            # counterexample to joint rest feasibility.
            return dict(kind="summary", case=name, status="outer_rest_infeasible",
                        mu_min=mu_min, rest_counterexample=m, old_gate=old_gate)
        inner0 = rest_checked_capacity(boxes, m, mu_min, angles[0], sides, False)
        if inner0 is None:
            # An inner approximation failing does not prove physical infeasibility.
            return dict(kind="summary", case=name, status="inner_rest_unverified",
                        mu_min=mu_min, unresolved_mass=m, old_gate=old_gate)
        inner, outer = [inner0], [outer0]
        for angle in angles[1:]:
            inner.append(rest_checked_capacity(boxes, m, mu_min, angle, sides, False))
            outer.append(rest_checked_capacity(boxes, m, mu_min, angle, sides, True))
        if any(x is None for x in inner + outer):
            raise ArithmeticError("Inconsistent rest status")
        if np.any(np.array(inner) > np.array(outer)+TOL):
            raise ArithmeticError("Inner/outer brackets inverted")
        rho = hull_radius(inner, angles)
        if rho > min(outer)+TOL:
            raise ArithmeticError("Disk bracket inverted")
        inner_hulls.append(rho)
        inners.append(inner)
        outers.append(outer)
        emit(dict(kind="corner", case=name, masses=m,
                  inner_hull_lower=rho, outer_sample_upper=min(outer),
                  inner=inner, outer=outer))
    # Each corner's convex hull contains a disk. The smallest disk is common
    # to all corners; the interpolation proof extends it to the whole mass box.
    lower = float(min(inner_hulls))
    robust_radial_lower = np.min(inners, axis=0)
    common_polygon_lower = hull_radius(robust_radial_lower, angles)
    upper = float(np.min(outers))
    ix, jx = np.unravel_index(np.argmin(outers), np.shape(outers))
    assert common_polygon_lower <= lower + TOL <= upper + 2*TOL
    summary = dict(kind="summary", case=name, status="bracketed",
                   mu_min=mu_min, corners=len(corners),
                   directions=len(angles), sides=sides,
                   lower=lower, common_polygon_lower=common_polygon_lower,
                   upper=upper, limiting_upper_mass=corners[ix],
                   limiting_upper_angle_deg=angles[jx], old_gate=old_gate,
                   old_gate_minus_upper=(old_gate-upper if old_gate is not None else None),
                   old_gate_certified_at_numeric_tolerance=(
                       old_gate <= lower+TOL if old_gate is not None else None),
                   old_gate_exceeds_outer_upper=(
                       old_gate > upper+TOL if old_gate is not None else None))
    return summary


def main():
    emit(dict(kind="meta", python=platform.python_version(), numpy=np.__version__,
              scipy=scipy.__version__, friction_lower_factor=MU_FACTOR,
              angles_deg=[k*360.0/DIRECTIONS for k in range(DIRECTIONS)],
              sides=SIDES, numerical_comparison_tolerance=TOL,
              source="experiments/v10_simscape/simscape_fixtures.json"))
    # Analytic check with an isolated square cuboid. The exact acceleration
    # disk is min(mu_min, width/height), independently of positive mass.
    for mu in (0.2, 0.8):
        test = audit([[[0,0,0],[1,1,2]]], [[1,3]], mu, f"single_box_mu{mu}")
        assert test["status"] == "bracketed"
        exact = min(mu, 0.5)
        assert test["lower"] <= exact+TOL <= test["upper"]+2*TOL
        assert exact-test["lower"] < 0.01
        emit(dict(test, analytic_exact=exact))
    # The existing held-out rest-failure fixtures are negative controls.
    held = json.loads((ROOT/"experiments/v10_independent/layouts.json").read_text())
    for c in held["cases"]:
        if c["id"].startswith("rest_failure_"):
            result = audit(c["boxes"], c["intervals"], MU_FACTOR*c["mu"],
                           c["id"], angles=[0,90,180,270], sides=16)
            assert result["status"] == "outer_rest_infeasible"
            emit(result)

    data = json.loads((ROOT/"experiments/v10_simscape/simscape_fixtures.json").read_text())
    for c in data["layouts"]:
        if c["marginal"]:
            continue
        old_gate = min(c["mass_points"]["socp_worst"]["disk_socp_lower_32"],
                       MU_FACTOR*c["mu"])
        result = audit(c["boxes"], c["intervals"], MU_FACTOR*c["mu"], c["id"], old_gate)
        emit(result)


if __name__ == "__main__":
    main()
