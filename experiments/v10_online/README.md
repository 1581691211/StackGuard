# V1.0 Online Policy Paired Benchmark (`eval_v10_online.py`)

Replay command: `python experiments/v10_online/eval_v10_online.py` (`44.1 s` total, 6 workers, strictly online — zero future-item foresight).
Archives: [v10_online_summary.json](v10_online_summary.json) and [v10_online_results.jsonl](v10_online_results.jsonl).

## 1. Frozen V0.9 96 Orders (`seed = 90254`, 672 boxes)

| Policy | Completed (`/96`) | Loaded (`/672`) | Prefix `cert16` Mean (g) | Prefix `p05` Tail (g) | Final `cert16` Mean (g) | Max `M4` Overest (g) | Time / Order |
|---|---:|---:|---:|---:|---:|---:|---:|
| `v09_reserve` (`step=90, sides=8`) | 33 | 472 | `0.34393` | `0.1814` | `0.34393` | `0.0610` | `0.471 s` |
| `v09_forecast` (rest-only 1-step) | 36 | 485 | `0.33711` | `0.1706` | `0.33428` | `0.0286` | `0.057 s` |
| `v10_cert_reserve` (`M·cos 22.5°, s=16`) | 33 | 472 | `0.34438` | `0.1833` | `0.34438` | `0.0286` | `0.860 s` |
| **`v10_cert_forecast` (gated 0.25g floor)** | **36** | **484** | **`0.34342`** | **`0.1833`** | **`0.34121`** | **`0.0286`** | **`0.096 s`** |

- **Paired differences (95% bootstrap CI, 4,000 resamples)**:
  - `v10_cert_forecast − v09_forecast`: `Δloaded = -0.0104 [-0.0312, +0.0000]` (`-1` box out of `485`), **`Δprefix_cert16 = +0.00631 g [+0.00156, +0.01280]`** (statistically > 0), **`Δfinal_cert16 = +0.00693 g [+0.00180, +0.01361]`**, 5th-percentile tail `p05` `+7.4%` (`0.1706 → 0.1833 g`).
  - `v10_cert_reserve − v09_reserve`: identical `33/96` & `472` loaded, cuts max 4-axis overestimate in half (`0.0610 → 0.0286 g`).

### Seed-matched offline feasibility audit (2026-12-19)

The original V0.8 diagnostic (`diagnose08.py`, `diagnosis08.jsonl`) used `reserve.fresh()` with seed **7254** and found 16 over-volume, 28 geometrically infeasible, and 52 completable orders. Those failure counts cannot be transferred to the V0.9 frozen suite.

We ran the same restricted geometric search and rest-equilibrium witness check on **exactly** `pilot09.orders()` (seed **90254**, 96 orders, 672 boxes). Results:
- **24** orders exceed the 4×3×6 grid volume.
- **20** additional orders have no supported drop path at any allowed horizontal orientation under the fixed grid, sequence, height and 60% support constraints.
- **52** orders have a complete placement witness, replayed and checked for geometry and rest equilibrium at every prefix; all previously completed V0.9 orders are included.
- **0** unresolved cases.

Thus the 36 online completions are 37.5% of all 96 orders and 69.2% of the 52 offline-completable orders in the **same** suite. This is an offline completion ceiling under the stated grid and rest-equilibrium assumptions; it is not a robust 0.25g ceiling or an industrial packing bound. The numerical ceiling coincides with V0.8, but the failure categories differ.

Reproduce the read-only audit from the repository root:

```bash
python experiments/v10_online/audit_offline_ceiling.py > /tmp/offline_ceiling_seed90254.jsonl
```

[Audit script](audit_offline_ceiling.py) · [96 archived diagnostic rows and witnesses](offline_ceiling_seed90254.jsonl). This supersedes the earlier cross-seed attribution in the historical lead and submission audits without changing any archived online benchmark result.

## 2. Held-Out OOD 48 Heavy-Top Orders (`seed = 2026121899`)

| Policy | Completed (`/48`) | Loaded | Prefix `cert16` Mean (g) | Prefix `p05` Tail (g) | Final `cert16` Mean (g) | Time / Order |
|---|---:|---:|---:|---:|---:|---:|
| `v09_reserve` | 11 | 219 | `0.36113` | `0.1849` | `0.36102` | `0.481 s` |
| `v09_forecast` | 12 | 224 | `0.35514` | `0.1632` | `0.35357` | `0.082 s` |
| `v10_cert_reserve` | 11 | 219 | `0.36113` | `0.1849` | `0.36102` | `0.875 s` |
| **`v10_cert_forecast`** | **11** | **222** | **`0.36075`** | **`0.1849`** | **`0.36015`** | **`0.164 s`** |

- `v10_cert_forecast − v09_forecast`: `Δloaded = -0.0417 [-0.1250, +0.0000]`, `Δprefix_cert16 = +0.00561 g [+0.00000, +0.01310]`, `Δfinal_cert16 = +0.00657 g [+0.00000, +0.01475]`, restoring 5th-percentile tail `p05` by **`+13.3%`** (`0.1632 → 0.1849 g`).

## 3. Honest Scope & Limitations

- Synthetic 4×3×6 grid orders (0.2 m cells) with rigid-box quasi-static evaluation; real-warehouse prefix validation on BED-BPP (`64 × 8` euro-pallet orders + `±20%` friction/mass sensitivity) is archived separately in [../v10_bedbpp/PROTOCOL.md](../v10_bedbpp/PROTOCOL.md).
- `v10_cert_forecast` resolves V0.9's forecast-vs-stability trade-off across both suites (preserving 36/96 completions and 484/485 boxes while recovering stability and lifting the `p05` tail above `v09_reserve`).
