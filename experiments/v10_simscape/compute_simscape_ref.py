"""Freeze 4 Simscape 3D layouts, exact contact patches, rest margins, and 0/11.25-deg SOCP bounds."""

from itertools import product
import json
import math
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import ConvexHull

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from circular3d10 import CircularCapacity
from contact3d import capacity

ANGLES_16 = [22.5 * k for k in range(16)]
ANGLES_16_OFF = [11.25 + 22.5 * k for k in range(16)]
ANGLES_4 = [0.0, 90.0, 180.0, 270.0]


def hull_radius(radial, angles):
    vectors = np.array([[math.cos(math.radians(a)), math.sin(math.radians(a))] for a in angles])
    points = np.vstack((np.zeros((1, 2)), np.array(radial)[:, None] * vectors))
    if np.linalg.matrix_rank(points, tol=1e-10) < 2:
        return 0.0
    facets = ConvexHull(points).equations
    return float(max(0.0, min(-facets[:, 2] / np.linalg.norm(facets[:, :2], axis=1))))


def extract_patches(boxes):
    """Extract exact horizontal contact patches matching contact3d.py (j=-1 is pallet/ground)."""
    arr = np.asarray(boxes, float)
    low, high = arr[:, 0], arr[:, 1]
    n = len(boxes)
    patches = []
    for i in range(n):
        for j in range(-1, n):
            if i == j:
                continue
            lo = low[i] if j == -1 else np.maximum(low[i], low[j])
            hi = high[i] if j == -1 else np.minimum(high[i], high[j])
            if j >= 0 and np.all(hi - lo > 1e-10):
                raise ValueError(f"Overlap between box {i} and {j}")
            z_ref = 0.0 if j == -1 else high[j, 2]
            if abs(low[i, 2] - z_ref) > 1e-10:
                continue
            if min((hi - lo)[:2]) <= 1e-10:
                continue
            x0, y0 = float(lo[0]), float(lo[1])
            x1, y1 = float(hi[0]), float(hi[1])
            z = float(low[i, 2])
            patches.append({
                "upper": i,
                "lower": j,  # -1 means pallet
                "x0": x0, "y0": y0, "x1": x1, "y1": y1, "z": z,
                "dx": x1 - x0, "dy": y1 - y0,
                "corners": [[x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]],
            })
    return patches


def static_rest_margin_mm(boxes, masses, patches):
    """Compute minimum horizontal clearance (mm) of cumulative supported sub-stack COM to support hull."""
    arr = np.asarray(boxes, float)
    centres = 0.5 * (arr[:, 0] + arr[:, 1])
    n = len(boxes)
    # Build support graph: upper -> lower
    children = {k: [] for k in range(-1, n)}
    for p in patches:
        children[p["lower"]].append(p["upper"])

    # Compute clearance at every interface z-level (all boxes strictly above z supported by patches at z)
    z_levels = sorted({round(p["z"], 9) for p in patches})
    min_margin_m = 1e9
    for zl in z_levels:
        lvl_patches = [p for p in patches if abs(p["z"] - zl) < 1e-8]
        # Connected components of upper boxes at/above zl
        above = [i for i in range(n) if arr[i, 0, 2] >= zl - 1e-8]
        # Overall COM of boxes above zl vs convex hull of patch corners at zl
        tot_m = sum(masses[i] for i in above)
        com_xy = sum(masses[i] * centres[i, :2] for i in above) / tot_m
        pts = np.array([[c[0], c[1]] for p in lvl_patches for c in p["corners"]])
        hull = ConvexHull(pts)
        # Signed distance to each halfspace (eq: a*x + b*y + c <= 0 inside)
        dists = -(hull.equations[:, :2] @ com_xy + hull.equations[:, 2]) / np.linalg.norm(
            hull.equations[:, :2], axis=1
        )
        margin = float(np.min(dists))
        if margin < min_margin_m:
            min_margin_m = margin
    return min_margin_m * 1000.0


def eval_mass_point(boxes, masses, mu, patches):
    cc = CircularCapacity(boxes, mu)
    if cc.rest(masses)["value"] is None:
        raise ValueError(f"Infeasible at rest for masses={masses}")
    socp0 = [float(cc.peak(masses, a)["value"]) for a in ANGLES_16]
    socp_off = [float(cc.peak(masses, a)["value"]) for a in ANGLES_16_OFF]
    inner0 = [float(capacity(boxes, masses, mu, a, 16, False)) for a in ANGLES_16]
    outer0 = [float(capacity(boxes, masses, mu, a, 16, True)) for a in ANGLES_16]

    # Union 32-direction curve (0 and 11.25 offset interleaved)
    angles_32 = []
    socp_32 = []
    for k in range(16):
        angles_32.append(ANGLES_16[k])
        socp_32.append(socp0[k])
        angles_32.append(ANGLES_16_OFF[k])
        socp_32.append(socp_off[k])

    m4 = min(socp0[ANGLES_16.index(a)] for a in ANGLES_4)
    r_min = min(socp_32)
    weak_idx = int(np.argmin(socp_32))
    strong_idx = int(np.argmax(socp_32))

    arr = np.asarray(boxes, float)
    centres = 0.5 * (arr[:, 0] + arr[:, 1])
    z_com = float(sum(masses[i] * centres[i, 2] for i in range(len(masses))) / sum(masses))
    margin_mm = static_rest_margin_mm(boxes, masses, patches)
    theta_c_deg = math.degrees(math.atan2(max(margin_mm / 1000.0, 0.0), z_com))

    return {
        "masses": [float(x) for x in masses],
        "rest_margin_mm": round(margin_mm, 3),
        "z_com_m": round(z_com, 4),
        "theta_c_deg": round(theta_c_deg, 3),
        "angles_16": ANGLES_16,
        "radial_socp_16": socp0,
        "radial_inner16": inner0,
        "radial_outer16": outer0,
        "disk_socp_lower_32": hull_radius(socp_32, angles_32),
        "disk_socp_upper_32": r_min,
        "disk_inner16_lower": hull_radius(inner0, ANGLES_16),
        "disk_outer16_upper": min(outer0),
        "axis4_min_socp": m4,
        "axis4_overestimate_ratio": float(m4 / r_min) if r_min > 1e-12 else None,
        "weakest_angle_deg": angles_32[weak_idx],
        "weakest_socp_g": r_min,
        "strongest_angle_deg": angles_32[strong_idx],
        "strongest_socp_g": float(socp_32[strong_idx]),
    }


def build_layout_record(cid, role, marginal, boxes, intervals, mu):
    patches = extract_patches(boxes)
    low = [lo for lo, _ in intervals]
    high = [hi for _, hi in intervals]
    mid = [0.5 * (lo + hi) for lo, hi in intervals]
    # Find heaviest box index (by upper bound) for sweep_heavy
    heavy_idx = int(np.argmax([hi for _, hi in intervals]))
    sweep_heavy = list(mid)
    sweep_heavy[heavy_idx] = high[heavy_idx]

    # Also find worst SOCP mass corner across 8 directions
    cc = CircularCapacity(boxes, mu)
    corners = list(product(*intervals))
    worst_val = 1e9
    worst_corner = low
    for ang in [45.0 * k for k in range(8)]:
        for m in corners:
            v = cc.peak(m, ang)["value"]
            if v < worst_val:
                worst_val = v
                worst_corner = list(m)

    mass_points = {
        "all_low": eval_mass_point(boxes, low, mu, patches),
        "all_high": eval_mass_point(boxes, high, mu, patches),
        "socp_worst": eval_mass_point(boxes, worst_corner, mu, patches),
        "sweep_heavy": eval_mass_point(boxes, sweep_heavy, mu, patches),
    }
    min_patch_side = min(min(p["dx"], p["dy"]) for p in patches)
    # Recommended contact sphere radius r <= 0.02 * min_patch_side, clipped to [0.002, 0.005] m
    rec_radius = min(0.005, max(0.002, round(0.02 * min_patch_side, 4)))

    return {
        "id": cid,
        "role": role,
        "marginal": marginal,
        "boxes": boxes,
        "intervals": intervals,
        "mu": float(mu),
        "patches": patches,
        "min_patch_side_m": round(min_patch_side, 5),
        "contact_sphere_radius_m": rec_radius,
        "worst_rest_margin_mm": min(mp["rest_margin_mm"] for mp in mass_points.values()),
        "mass_points": mass_points,
    }


def main():
    root = Path(__file__).resolve().parents[2]
    layouts = json.loads((root / "experiments/v10_independent/layouts.json").read_text(encoding="utf-8"))
    by_id = {c["id"]: c for c in layouts["cases"]}

    e0 = by_id["edge_0"]
    e0_m20_boxes = [
        e0["boxes"][0],
        [[e0["boxes"][1][0][0] - 0.02, e0["boxes"][1][0][1], e0["boxes"][1][0][2]],
         [e0["boxes"][1][1][0] - 0.02, e0["boxes"][1][1][1], e0["boxes"][1][1][2]]],
        [[e0["boxes"][2][0][0] - 0.02, e0["boxes"][2][0][1], e0["boxes"][2][0][2]],
         [e0["boxes"][2][1][0] - 0.02, e0["boxes"][2][1][1], e0["boxes"][2][1][2]]],
    ]

    # Frozen diagonal-band counterexample (DeepSeek §2.6 scaled x0.4 -> 1.2m x 1.2m x 0.84m pallet)
    s = 0.4
    diag_boxes = [
        [[0.0, 0.0, 0.0], [0.4 * s, 0.4 * s, 1.0 * s]],
        [[2.6 * s, 2.6 * s, 0.0], [3.0 * s, 3.0 * s, 1.0 * s]],
        [[0.0, 0.0, 1.0 * s], [3.0 * s, 3.0 * s, 2.1 * s]],
    ]
    diag_intervals = [[0.8, 1.2], [0.8, 1.2], [10.0, 16.0]]
    diag_mu = 0.65

    records = [
        build_layout_record("bridge_0", "friction_limited_bridge", False,
                            by_id["bridge_0"]["boxes"], by_id["bridge_0"]["intervals"], by_id["bridge_0"]["mu"]),
        build_layout_record("bridge_1", "anisotropic_tipping_bridge", False,
                            by_id["bridge_1"]["boxes"], by_id["bridge_1"]["intervals"], by_id["bridge_1"]["mu"]),
        build_layout_record("edge_0_m20", "overhang_tipping_nonmarginal", False,
                            e0_m20_boxes, e0["intervals"], e0["mu"]),
        build_layout_record("diag_band", "diagonal_narrow_band_counterexample", False,
                            diag_boxes, diag_intervals, diag_mu),
        build_layout_record("edge_0_orig", "static_marginal_reference_only", True,
                            e0["boxes"], e0["intervals"], e0["mu"]),
    ]

    out = {
        "schema_version": "v10_simscape_1.0",
        "gravity_m_s2": 9.81,
        "layouts": records,
    }
    out_path = Path(__file__).resolve().parent / "simscape_fixtures.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Wrote {out_path} ({len(records)} layouts)")
    for r in records:
        wc = r["mass_points"]["socp_worst"]
        print(
            f"{r['id']:12s} | marginal={str(r['marginal']):5s} | patches={len(r['patches'])} "
            f"| r_sph={r['contact_sphere_radius_m']*1e3:.1f}mm | rest_margin={r['worst_rest_margin_mm']:6.2f}mm "
            f"| worst_disk=[{wc['disk_socp_lower_32']:.4f},{wc['disk_socp_upper_32']:.4f}]g "
            f"| weak={wc['weakest_socp_g']:.4f}@{wc['weakest_angle_deg']:5.1f}deg "
            f"| M4/rho={wc['axis4_overestimate_ratio']:.4f}"
        )


if __name__ == "__main__":
    main()
