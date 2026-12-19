"""Constructed bridge falsifies a nominal-capacity/friction-cap shortcut."""
from audit_joint_bounds import audit, emit, TOL

# The existing planar bridge B extruded by 4 m along y.
# Chosen deliberately for this counterexample, not an independent test set.
boxes = [
    [[0, 0, 0], [1, 4, 1]],
    [[1.3, 0, 0], [2.3, 4, 1]],
    [[0, 0, 1], [2, 4, 2]],
]
intervals = [[1, 1], [4, 4], [4, 4]]

nominal = audit(boxes, intervals, 1.5, "constructed_bridge_nominal")
assert nominal["status"] == "bracketed"
emit(nominal)
shortcut = min(nominal["lower"], 1.2)
low = audit(boxes, intervals, 1.2, "constructed_bridge_low_friction", shortcut)
assert low["status"] == "bracketed" and shortcut > low["upper"]+TOL
emit(low)
emit(dict(kind="counterexample", boxes=boxes, intervals=intervals,
          nominal_mu=1.5, reduced_mu=1.2,
          nominal_disk_lower=nominal["lower"], shortcut=shortcut,
          reduced_disk_upper=low["upper"], gap=shortcut-low["upper"],
          violating_direction_deg=low["limiting_upper_angle_deg"]))
