"""Paired online benchmark: V0.9 baselines vs V1.0 Certified Omnidirectional policies.

Evaluates strictly online (zero access to future items or order length) on:
  1. Frozen 96 V0.9 orders (seed 90254, 672 boxes)
  2. Held-out 48 OOD heavy-top / high-aspect orders (seed 2026121899)
"""

from collections import Counter
import json
import math
from multiprocessing import Pool
from pathlib import Path
import random
import sys
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from online import candidates, limit, place, score, verify, W, D
from pilot09 import forecast as v09_forecast, orders as v09_orders, uniform
from reserve import choose as v09_reserve, room

COS_22_5 = math.cos(math.radians(22.5))
COS_11_25 = math.cos(math.radians(11.25))


def cert_score(stack, step=45, sides=16):
    """Certified omnidirectional lower bound M * cos(step/2) (DeepSeek Theorem 1)."""
    m = score(stack, step=step, sides=sides)
    return m * math.cos(math.radians(step / 2.0))


def true_omni_16(stack):
    """High-resolution 16-direction (22.5 deg) certified lower bound and 4-axis score."""
    r16 = [limit(stack, t, 16) for t in [22.5 * k for k in range(16)]]
    m16 = min(r16)
    cert16 = m16 * COS_11_25
    m4 = min(r16[0], r16[4], r16[8], r16[12])
    return cert16, m16, m4


def v10_cert_reserve(s, item):
    """Reserve with certified 8-direction (step=45, sides=16) omnidirectional lower bound."""
    e = place(s, item, "edge")
    if e is None:
        return None
    z = e[2]
    keep = room(s + (e,), z)
    opts = []
    for p, support in candidates(s, item):
        S = s + (p,)
        if p[2] != z or room(S, z) < keep:
            continue
        try:
            val = cert_score(S, step=45, sides=16)
        except ValueError as ex:
            if str(ex) != "No equilibrium at rest":
                raise
            continue
        opts.append(((-round(val, 8), -support, p[1], p[0]), p))
    return min(opts)[1] if opts else None


def v10_cert_forecast(s, item, base, draws, min_floor=0.25):
    """1-step uniform forecast gated by V1.0 certified omnidirectional stability floor."""
    if base is None:
        return None
    base_cert = cert_score(s + (base,), step=45, sides=16)
    req_floor = min(min_floor, base_cert - 1e-8)
    opts = []
    for p, r in candidates(s, item):
        if p[2] != base[2]:
            continue
        S = s + (p,)
        fits = sum(weight for q, weight in draws if next(candidates(S, q), None))
        opts.append(((-fits, p != base, -r, p), p))
    for _, p in sorted(opts):
        S = s + (p,)
        try:
            c_val = cert_score(S, step=45, sides=16)
        except ValueError as ex:
            if str(ex) != "No equilibrium at rest":
                raise
            continue
        if c_val >= req_floor:
            return p
    return base


def eval_order(args):
    suite, idx, items = args
    policies = ("v09_reserve", "v09_forecast", "v10_cert_reserve", "v10_cert_forecast")
    stacks = {}
    times = {}

    for pol in policies:
        t0 = perf_counter()
        rng = random.Random(90000 + idx)
        s = ()
        for item in items:
            if pol == "v09_reserve":
                p = v09_reserve(s, item)
            elif pol == "v09_forecast":
                base = v09_reserve(s, item)
                draws = list(Counter(rng.choices(uniform, k=36)).items())
                p = v09_forecast(s, item, base, draws)
            elif pol == "v10_cert_reserve":
                p = v10_cert_reserve(s, item)
            elif pol == "v10_cert_forecast":
                base = v10_cert_reserve(s, item)
                draws = list(Counter(rng.choices(uniform, k=36)).items())
                p = v10_cert_forecast(s, item, base, draws, min_floor=0.25)
            if p is None:
                break
            s += (p,)
        verify(s, items)
        stacks[pol] = s
        times[pol] = perf_counter() - t0

    k_common = min(len(stacks[p]) for p in policies)
    rec = {
        "suite": suite,
        "case": idx,
        "n_items": len(items),
        "common_prefix": k_common,
        "policies": {},
    }
    for pol in policies:
        s = stacks[pol]
        c_pref, m16_pref, m4_pref = true_omni_16(s[:k_common]) if k_common > 0 else (0.0, 0.0, 0.0)
        c_fin, m16_fin, m4_fin = true_omni_16(s) if len(s) > 0 else (0.0, 0.0, 0.0)
        rec["policies"][pol] = {
            "loaded": len(s),
            "completed": int(len(s) == len(items)),
            "prefix_cert16": c_pref,
            "prefix_m16": m16_pref,
            "prefix_m4": m4_pref,
            "prefix_m4_overest": max(0.0, m4_pref - m16_pref),
            "final_cert16": c_fin,
            "final_m16": m16_fin,
            "final_m4": m4_fin,
            "final_m4_overest": max(0.0, m4_fin - m16_fin),
            "elapsed_s": times[pol],
        }
    return rec


def ood_heavy_orders():
    """48 held-out OOD tall/heavy-top orders (seed 2026121899) testing stability stress."""
    rng = random.Random(2026121899)
    # Mix of small pedestals (1x1, 1x2) and taller/wider heavy cartons
    pool = [
        (1, 1, 2), (1, 2, 2), (1, 2, 3), (2, 2, 2),
        (2, 2, 3), (2, 3, 2), (3, 2, 2), (3, 3, 1),
    ]
    for i in range(48):
        n = 6 + (i % 2) * 2
        items = []
        for k in range(n):
            w, d, h = rng.choice(pool)
            # Later items tend heavier to stress upper-layer tipping
            m = rng.randint(1, 4) if k < 2 else rng.randint(4, 12)
            items.append((w, d, h, m))
        yield i, tuple(items)


def bootstrap_ci(diffs, n_boot=4000, seed=42):
    rng = np.random.default_rng(seed)
    arr = np.asarray(diffs, float)
    means = [float(np.mean(rng.choice(arr, size=len(arr), replace=True))) for _ in range(n_boot)]
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(np.mean(arr)), float(lo), float(hi)


def summarize_suite(name, rows):
    policies = ("v09_reserve", "v09_forecast", "v10_cert_reserve", "v10_cert_forecast")
    print(f"\n================ {name} ({len(rows)} orders) ================")
    summary = {}
    for pol in policies:
        loaded = [r["policies"][pol]["loaded"] for r in rows]
        comp = [r["policies"][pol]["completed"] for r in rows]
        p_c16 = [r["policies"][pol]["prefix_cert16"] for r in rows]
        f_c16 = [r["policies"][pol]["final_cert16"] for r in rows]
        f_ov = [r["policies"][pol]["final_m4_overest"] for r in rows]
        tm = [r["policies"][pol]["elapsed_s"] for r in rows]
        summary[pol] = {
            "completed_orders": int(sum(comp)),
            "total_loaded": int(sum(loaded)),
            "mean_prefix_cert16": float(np.mean(p_c16)),
            "p05_prefix_cert16": float(np.percentile(p_c16, 5)),
            "min_prefix_cert16": float(np.min(p_c16)),
            "mean_final_cert16": float(np.mean(f_c16)),
            "min_final_cert16": float(np.min(f_c16)),
            "max_m4_overest": float(np.max(f_ov)),
            "n_m4_overest_gt1e3": int(sum(1 for x in f_ov if x > 1e-3)),
            "mean_time_s": float(np.mean(tm)),
        }
        s = summary[pol]
        print(
            f"  {pol:18s} | comp={s['completed_orders']:2d}/{len(rows)} loaded={s['total_loaded']:3d} "
            f"| pref_cert16={s['mean_prefix_cert16']:.5f}g (p05={s['p05_prefix_cert16']:.4f}g, min={s['min_prefix_cert16']:.4f}g) "
            f"| fin_cert16={s['mean_final_cert16']:.5f}g | M4_ov>1e-3:{s['n_m4_overest_gt1e3']:2d} (max={s['max_m4_overest']:.4f}g) "
            f"| {s['mean_time_s']:.3f}s/ord"
        )

    print("  -- Paired differences (95% bootstrap CI) --")
    pairs = [
        ("v10_cert_reserve", "v09_reserve"),
        ("v10_cert_forecast", "v09_forecast"),
        ("v10_cert_forecast", "v09_reserve"),
    ]
    paired = {}
    for a, b in pairs:
        d_load = [r["policies"][a]["loaded"] - r["policies"][b]["loaded"] for r in rows]
        d_pref = [r["policies"][a]["prefix_cert16"] - r["policies"][b]["prefix_cert16"] for r in rows]
        d_fin = [r["policies"][a]["final_cert16"] - r["policies"][b]["final_cert16"] for r in rows]
        ml, ll, hl = bootstrap_ci(d_load)
        mp, lp, hp = bootstrap_ci(d_pref)
        mf, lf, hf = bootstrap_ci(d_fin)
        key = f"{a}_minus_{b}"
        paired[key] = {
            "delta_loaded": [ml, ll, hl],
            "delta_prefix_cert16": [mp, lp, hp],
            "delta_final_cert16": [mf, lf, hf],
        }
        print(
            f"    {a} - {b:12s}: d_load={ml:+.4f} [{ll:+.4f},{hl:+.4f}] | "
            f"d_pref_cert16={mp:+.5f}g [{lp:+.5f},{hp:+.5f}] | "
            f"d_fin_cert16={mf:+.5f}g [{lf:+.5f},{hf:+.5f}]"
        )
    return {"policies": summary, "paired": paired}


def main():
    out_dir = Path(__file__).resolve().parent
    tasks_v09 = [("v09_frozen_96", i, items) for i, items in v09_orders()]
    tasks_ood = [("ood_heavy_48", i, items) for i, items in ood_heavy_orders()]

    t0 = perf_counter()
    with Pool(6) as pool:
        rows_v09 = list(pool.map(eval_order, tasks_v09))
        rows_ood = list(pool.map(eval_order, tasks_ood))
    elapsed = perf_counter() - t0

    sum_v09 = summarize_suite("Frozen V0.9 96 Orders (seed 90254)", rows_v09)
    sum_ood = summarize_suite("Held-Out OOD 48 Heavy-Top Orders (seed 2026121899)", rows_ood)

    (out_dir / "v10_online_results.jsonl").write_text(
        "\n".join(json.dumps(r) for r in rows_v09 + rows_ood) + "\n", encoding="utf-8"
    )
    (out_dir / "v10_online_summary.json").write_text(
        json.dumps({"elapsed_s": elapsed, "v09_frozen_96": sum_v09, "ood_heavy_48": sum_ood}, indent=2),
        encoding="utf-8",
    )
    print(f"\nCompleted 144 paired orders in {elapsed:.1f} s -> {out_dir}")


if __name__ == "__main__":
    main()
