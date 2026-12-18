# StackGuard V1.0 — 3D Simscape Multibody Calibration Protocol (Pre-Registered)

Status: **Frozen before MATLAB Online Simscape execution** (`experiments/v10_simscape/simscape_fixtures.json`, schema `v10_simscape_1.0`).
Active online policy baseline remains **V0.9** (`b13b47a`).

## 1. Contact Model & Inertial Excitation Formulation

- **4-Corner Patch Sphere Contact Proxy**: To eliminate degenerate single-point contact between flat parallel `Brick Solid` faces in Simscape Multibody `Spatial Contact Force`, every horizontal contact patch `(upper_box, lower_body)` exported from `contact3d.py` mounts 4 rigid `Sphere Solid` contact probes (massless/negligible inertia, radius $r \in [2, 5]\text{ mm}$, $r \le 0.02 \min(\Delta x, \Delta y)$) at the 4 patch corners. Each probe interacts with the supporting `Brick Solid` (box below or fixed pallet) via `Spatial Contact Force`.
- **Center of Pressure Observability**: Normal forces $N_1(t),\dots,N_4(t)$ at the 4 corners directly yield the live pressure center $\mathbf{p}(t) = \sum \mathbf{x}_k N_k(t) / \sum N_k(t)$.
- **Inertial Acceleration Formulation**: The pallet is fixed to World; each box $i$ receives D'Alembert body force $\mathbf{F}_i(t) = -m_i a(t)[\cos\theta, \sin\theta, 0]$ at its center of mass (`External Force and Torque` in World resolution). Sign convention matches `contact3d.py` L42: pallet acceleration $+a(t)[\cos\theta,\sin\theta]$ corresponds to inertial force $-m_i a(t)[\cos\theta,\sin\theta]$ (e.g., `edge_0_m20` tips off its `+x` overhang under `180°` acceleration).
- **Baseline Numerical Parameters (to be verified by Stage 1 Self-Checks)**:
  - Solver: `ode23t`, `RelTol = 1e-6`, `AbsTol = 1e-8`, `MaxStep = 2e-4 s` (convergence check at `MaxStep = 1e-4 s` requiring `< 5%` change in $A_{\text{crit}}$).
  - Contact stiffness $k = 10^6\text{ N/m}$ (swept over $\{10^5, 10^6, 10^7\}$ in Self-Check 1), critical damping ratio $\zeta = 0.4$ ($c = 2\zeta\sqrt{k m_{\text{eff}}}$), friction transition velocity $v_{\text{th}} = 10^{-4}\text{ m/s}$ (swept over $\{10^{-5}, 10^{-4}, 10^{-3}\}$ in Self-Check 1), transition region width $w_{\text{tr}} = 10^{-4}\text{ m}$.
  - Initial settling phase: `0.25 s` at $a = 0$ before loading begins.

## 2. Stage 1 Mandatory Analytic Self-Checks (Gate Before Multi-Box Runs)

All checks must pass before multi-box calibration results are accepted:

1. **SC1 — Single-Box Coulomb Sliding & Parameter Invariance**:
   - Box `0.60 × 0.60 × 0.30 m`, `m = 30 kg`, `mu = 0.50`, slow horizontal ramp `0 -> 0.70 g` over `t_r = 1.4 s` after `0.25 s` settling.
   - Theoretical onset: $a^* = \mu g = 4.905\text{ m/s}^2$ (`0.500 g`, tolerance `±2%`).
   - Invariance sweep: `k ∈ {1e5, 1e6, 1e7} N/m` and `v_th ∈ {1e-5, 1e-4, 1e-3} m/s`; measured onset spread must be `< 2%` (no artificial stiffening/sticking bias).
2. **SC2 — Tall Block Quasi-Static Overturning, Housner Free Rocking & Impulse Capacity**:
   - Box `0.15 × 0.15 × 0.60 m`, `m = 2.0 kg`, `mu = 0.50` ($b/h = 0.25 < \mu$, tipping-governed; $R = 0.309233\text{ m}$, $\alpha = 14.0362^\circ$, $\kappa = 0.1275\text{ m}^2$).
   - **SC2a (Quasi-static tipping)**: Slow ramp `0 -> 0.35 g` over `1.4 s` → tipping onset $a^* = g b/h = 2.4525\text{ m/s}^2$ (`0.2500 g`, tolerance `±3%`).
   - **SC2b (Housner free rocking quarter-period)**: Release from initial tilt $\theta_0 = 2.0^\circ$ at rest → exact nonlinear ODE time to first impact at $\theta = 0$ is $t_{1/4} = 0.11706\text{ s}$ (tolerance `±6%`, checked at `k = 1e6` and `1e7` to confirm $k$-independence).
   - **SC2c (Short-pulse impulse overturning)**: Half-sine pulse of width `t_p = 0.04 s` ($\ll t_{1/4}$); theoretical impulse velocity $\Delta v_c = \sqrt{2g\kappa(R-h)}/h = 0.5066\text{ m/s}$ (bisection threshold within `±8%`).
3. **SC3 — 4-Fixture Static Settling Audit**:
   - `bridge_0`, `bridge_1`, `edge_0_m20`, `diag_band` settled for `0.30 s` at $a = 0$.
   - Pass criterion: vertical settling `< 0.5 mm`, horizontal drift `< 0.2 mm`, max tilt `< 0.15°` (no premature tipping or numerical drift).

## 3. Frozen 4-Fixture Multi-Box Set (`simscape_fixtures.json`)

| ID | Boxes | Patches | `mu` | `rest_margin_mm` | `socp_worst` 32-dir Disk (g) | Weakest Angle | `M4 / rho` | Role |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `bridge_0` | 4 | 5 | 0.5152 | 130.00 | `[0.5127, 0.5152]` | 168.8° | 1.0000 | Friction-limited bridge |
| `bridge_1` | 4 | 5 | 0.7460 | 130.00 | `[0.6516, 0.6516]` | 270.0° | 1.0000 | Anisotropic tipping bridge |
| `edge_0_m20` | 3 | 3 | 0.6421 | 22.59 | `[0.0566, 0.0566]` | 180.0° | 1.0000 | Non-marginal overhang tipping |
| `diag_band` | 3 | 4 | 0.6500 | 113.14 | `[0.1945, 0.1945]` | 315.0° | **1.3499** | Diagonal narrow-band counterexample |

*Reference only (`marginal: true`)*: `edge_0_orig` (`rest_margin = 2.58 mm`, `disk = 0.0065 g`).

## 4. State Classification & Elimination Criteria (Stage 2)

- **5-State Outcome** (using geometry-derived $\theta_c = \arctan(\text{rest\_margin}/z_{\text{com}})$ and post-load `1.0 s` settle window):
  - `settled`: final $|\theta| < 0.1\theta_c$ and max net slip `< 0.1 · min_patch_side` (and `< 10 mm`).
  - `rocked`: returns to rest without toppling, but residual tilt $\in [0.1\theta_c, \theta_c)$ or permanent corner unloading.
  - `slipped`: net horizontal slip exceeds `10 mm` (or `0.15 · min_patch_side`) while $|\theta| < \theta_c$.
  - `toppled`: $|\theta| > \theta_c$ (or $> 15^\circ$ irrecoverable capsize).
  - `separated`: sustained lift-off with $|\theta| > 0.5\theta_c$.
- **Pre-Registered Elimination Gates (E1–E6)**:
  - **E1**: Any slow-ramp threshold `< 0.90 · disk_lower` triggers immediate contact/solver model audit (not a disk refutation).
  - **E2**: Slow-ramp thresholds within `[disk_lower, 1.10 · disk_upper]` on ≥ 80% of tested directions.
  - **E3**: Rank ordering of the 4 layouts under slow ramp agrees with `disk_lower` (Spearman ≥ 0.80, same minimum layout).
  - **E4**: Compare `all_low`, `all_high`, and `socp_worst`/`sweep_heavy` under both slow ramp and `0.2 s` half-sine pulse; if pulse argmin differs from ramp argmin, report per-corner tuples and eliminate single-worst-corner reduction for dynamic pulses.
  - **E5**: Slip onset metric must be stiffness-invariant (`≥ 0.1 mm` or load fraction, never `0.01 mm` elastic artifact).
  - **E6**: On `diag_band`, 4-axis score (`0.2625 g`) must exceed `1.25 ×` measured `135°/315°` ramp threshold (confirming 4-axis failure in 3D Simscape while omnidirectional SOCP lower bound holds).
- **Rocking-Ratchet Boundary Test**: Apply $N = 1..10$ sub-disk pulses ($A = 0.8 \cdot \text{disk\_lower}$) on `edge_0_m20` to explicitly document multi-pulse ratchet limits of quasi-static certificates.
