# BED-BPP Real Warehouse Order Validation & Parameter Sensitivity Protocol

Status: **Pre-registered & frozen before execution** (following Claude Opus 5.5 global-prize audit `coordination/claude_global_audit.md` and user sign-off `coordination/lead_global_audit.md`).

## 1. Official Data Source, Licensing & Redistribution Hygiene

- **Dataset**: BED-BPP (*Benchmarking Dataset for Robotic Bin Packing Problems*), `bed-bpp_v1.json` (78,279,099 bytes, 10,003 real grocery/logistics orders).
- **Official Source**: `https://floriankagerer.github.io/dataset/` (`https://floriankagerer.github.io/assets/bed-bpp/bed-bpp_v1.json`).
- **SHA-256 Verified**: `6ECC91D92B9CE88DE113AC66C45A450AC3EEC303018F14CD73E4BD0EAF8EB3CC`.
- **License & Redistribution Policy**: The companion `floriankagerer/bed-bpp-env` repository is MIT-licensed (Copyright 2024 Florian Enzenhofer), while `bed-bpp_v1.json` requests academic citation without an explicit redistribution license. Therefore, **raw BED-BPP JSON data is NEVER committed to this repository**. Only the frozen `order_id` manifest, deterministic download/verification helper, evaluation script, and aggregate benchmark metrics are version-controlled.
- **Required Citation**:
  > Kagerer F, Beinhofer M, Stricker S, Nüchter A. (2023). *BED-BPP: Benchmarking dataset for robotic bin packing problems.* The International Journal of Robotics Research, 42(11), 1007–1014. doi:10.1177/02783649231193048.

## 2. Transparent Projection Rules (No Cherry-Picking, Strictly Online)

To test V0.9 (`v09_reserve`, `v09_forecast`) vs V1.0 (`v10_cert_reserve`, `v10_cert_forecast`) without altering `online.py` grid physics (`W=4, D=3, H=6`, `0.2 m` per cell → `800 × 600 × 1200 mm` half-Euro pallet footprint):
1. Filter BED-BPP to real orders with `properties.target == "euro-pallet"` (`4,532` orders).
2. Retain orders whose first `8` arriving items (`sequence 1..8`) satisfy `0 < length/mm <= 800`, `0 < width/mm <= 600`, `0 < height/mm <= 600`, and `weight/kg > 0` (`4,529 / 4,532 = 99.93%` eligible).
3. Draw **`64` frozen orders** without replacement using `random.Random(2026121801)` sorted by key before sampling.
4. For each arriving item `(L_mm, W_mm, H_mm, mass_kg)`:
   - Quantize dimensions upward conservatively onto the `200 mm` pallet grid: `w = min(4, max(1, ceil(L_mm / 200)))`, `d = min(3, max(1, ceil(W_mm / 200)))`, `h = min(3, max(1, ceil(H_mm / 200)))`. (If `w > d` exceeds `D=3`, `online.candidates` already allows 90° planar rotation and checks bounds cleanly.)
   - Preserve exact real continuous item mass `m = round(weight_kg, 4)` (never quantized).
   - Strictly online: policies observe only the current item; future items and remaining order length are completely hidden.
   - Forecast prior for `v09_forecast` and `v10_cert_forecast` uses **only an empirical out-of-sample pool** built from a separate disjoint training slice of `256` other `euro-pallet` orders (`seed=2026121801`, strictly disjoint from the 64 test orders — zero data leakage).

## 3. Physical Parameter Sensitivity Sweep (±20% Friction & Mass Uncertainty)

Using the exact final stacks produced online at nominal assumptions (`mu_nom = 0.75`, nominal reported masses), re-evaluate true 16-direction certified omnidirectional stability (`contact3d.capacity(..., sides=16) * cos(11.25°)`) under out-of-model physical perturbations:
1. **Friction sweep**: `mu_true ∈ {0.60 (-20%), 0.75 (nominal), 0.90 (+20%)}`.
2. **Adverse mass perturbation (±20%)**:
   - `upper_heavy_20`: bottom-layer boxes (`z == 0`) scaled by `0.80×`, elevated boxes (`z > 0`) scaled by `1.20×` (worst-case COM rise).
   - `lower_heavy_20`: bottom-layer boxes scaled by `1.20×`, elevated boxes scaled by `0.80×`.
3. **Combined worst stress**: `mu_true = 0.60 (-20%)` + `upper_heavy_20`.

## 4. Scope & Reporting Discipline

- Report paired differences (`v10_cert_reserve - v09_reserve`, `v10_cert_forecast - v09_forecast`) with 95% bootstrap CIs (`4000` resamples, `seed=42`), completion rate, total packed boxes, prefix/final 16-dir certified stability (mean, p05, min), `M4` overestimation frequency, and per-order runtime.
- Explicitly disclose the `200 mm` grid quantization and prefix-8 scope; never claim industrial warehouse throughput or physical crush/cardboard strength.
- Hold formal V0.9 → `v10_cert_forecast` baseline promotion until these results are reviewed and verified.
