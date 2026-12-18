"""Numerical bounds on the centered acceleration disk for a fixed stack."""

import math

import numpy as np
from scipy.spatial import ConvexHull

from contact3d import bracket


def disk_bounds(boxes, masses, mu, directions=8, sides=16):
    """Return inner-hull lower and sampled outer upper bounds in units of g.

    The inclusion argument assumes exact equilibrium and arithmetic. The LP
    and convex hull computations here have finite numerical precision.
    """
    if directions < 4 or directions % 4:
        raise ValueError("directions must be a positive multiple of four")
    angles = np.arange(directions) * (360.0 / directions)
    radial = np.array([bracket(boxes, masses, mu, a, sides) for a in angles])
    inner, outer = radial.T
    if np.any(inner > outer + 1e-7):
        raise ArithmeticError("Friction cone brackets are inverted")
    unit = np.column_stack((np.cos(np.deg2rad(angles)), np.sin(np.deg2rad(angles))))
    points = np.vstack((inner[:, None] * unit, [0.0, 0.0]))
    # The origin may be on the boundary or the hull may be a segment/point.
    if np.linalg.matrix_rank(points, tol=1e-10) < 2:
        lower = 0.0
    else:
        equations = ConvexHull(points).equations
        lower = max(0.0, float(min(-equations[:, 2] / np.linalg.norm(equations[:, :2], axis=1))))
    simple_lower = float(min(inner) * math.cos(math.pi / directions))
    upper = float(min(outer))
    if lower + 1e-7 < simple_lower or lower > upper + 1e-7:
        raise ArithmeticError("Inconsistent acceleration bounds")
    return dict(lower=lower, upper=upper, regular_polygon_lower=simple_lower,
                sampled_inner_min=float(min(inner)), angles=angles.tolist(),
                inner=inner.tolist(), outer=outer.tolist())
