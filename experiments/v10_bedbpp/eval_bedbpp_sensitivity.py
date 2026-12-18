"""BED-BPP real warehouse order validation + +-20% friction/mass sensitivity sweep.

Strictly follows experiments/v10_bedbpp/PROTOCOL.md:
  - Reads bed-bpp_v1.json in-place from external cache (NEVER copied into git repo).
  - Filters euro-pallet orders with first 8 items <= 800x600x600 mm and weight > 0 (4,529 orders).
  - Draws 64 frozen test orders + disjoint 256-order empirical forecast prior (seed 2026121801).
  - Conservative ceil(mm/200) grid quantization onto 4x3x6 half-Euro pallet, preserving exact continuous mass.
  - Evaluates v09_reserve, v09_forecast, v10_cert_reserve, v10_cert_forecast strictly online.
  - Sweeps out-of-model perturbations on the exact final stacks:
      nominal (mu=0.75), mu_m20 (mu=0.60), mu_p20 (mu=0.90),
      upper_heavy_20 (z==0 x0.8, z>0 x1.2), lower_heavy_20 (z==0 x1.2, z>0 x0.8),
      combined_worst (mu=0.60 + upper_heavy_20).
"""

import argparse
from collections import Counter
import hashlib
import json
import math
from multiprocessing import Pool
from pathlib import Path
import random
import sys
from time import perf_counter

import numpy as np

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    HAS_MPL = True
except ImportError:
    HAS_MPL = False

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from contact3d import capacity
from online import verify
from pilot09 import forecast as v09_forecast
from reserve import choose as v09_reserve
from experiments.v10_online.eval_v10_online import (
    COS_11_25,
    bootstrap_ci,
    true_omni_16,
    v10_cert_forecast,
    v10_cert_reserve,
)

POLICIES = ("v09_reserve", "v09_forecast", "v10_cert_reserve", "v10_cert_forecast")
REGIMES = ("nominal", "mu_m20", "mu_p20", "upper_heavy_20", "lower_heavy_20", "combined_worst")
DEFAULT_CACHE = Path(r"D:\Projects\bed_bpp_cache\bed-bpp_v1.json")
SEED_SAMPLE = 2026121801
N_TEST = 64
N_PRIOR = 256
PREFIX_K = 8


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def quantize_item(it: dict):
    w = min(4, max(1, math.ceil(float(it["length/mm"]) / 200.0)))
    d = min(3, max(1, math.ceil(float(it["width/mm"]) / 200.0)))
    h = min(3, max(1, math.ceil(float(it["height/mm"]) / 200.0)))
    m = round(float(it["weight/kg"]), 4)
    return (w, d, h, m)


def load_bedbpp_slices(json_path: Path):
    digest = sha256_file(json_path)
    raw = json.loads(json_path.read_text(encoding="utf-8"))
    eligible_ids = []
    for k in sorted(raw.keys()):
        v = raw[k]
        if v.get("properties", {}).get("target") != "euro-pallet":
            continue
        seq = v.get("item_sequence", {})
        if len(seq) < PREFIX_K:
            continue
        ordered = [it for _, it in sorted(seq.items(), key=lambda kv: int(kv[0]))[:PREFIX_K]]
        ok = all(
            0 < float(it["length/mm"]) <= 800.0
            and 0 < float(it["width/mm"]) <= 600.0
            and 0 < float(it["height/mm"]) <= 600.0
            and float(it["weight/kg"]) > 0.0
            for it in ordered
        )
        if ok:
            eligible_ids.append(k)

    rng = random.Random(SEED_SAMPLE)
    sampled = rng.sample(eligible_ids, N_TEST + N_PRIOR)
    test_ids = sampled[:N_TEST]
    prior_ids = sampled[N_TEST:]
    assert set(test_ids).isdisjoint(set(prior_ids))

    def extract_items(oid):
        seq = raw[oid]["item_sequence"]
        ordered = [it for _, it in sorted(seq.items(), key=lambda kv: int(kv[0]))[:PREFIX_K]]
        return tuple(quantize_item(it) for it in ordered)

    test_orders = [(idx, oid, extract_items(oid)) for idx, oid in enumerate(test_ids)]
    prior_pool = []
    for oid in prior_ids:
        for w, d, h, _ in extract_items(oid):
            prior_pool.append((w, d, h, 1))

    manifest = {
        "schema_version": "bedbpp_manifest_1.0",
        "source_url": "https://floriankagerer.github.io/assets/bed-bpp/bed-bpp_v1.json",
        "citation": "Kagerer F, Beinhofer M, Stricker S, Nuechter A. (2023). BED-BPP: Benchmarking dataset for robotic bin packing problems. IJRR, 42(11), 1007-1014.",
        "dataset_sha256": digest,
        "total_orders_in_file": len(raw),
        "eligible_euro_prefix8": len(eligible_ids),
        "sample_seed": SEED_SAMPLE,
        "prefix_k": PREFIX_K,
        "grid_cell_mm": 200,
        "pallet_grid": [4, 3, 6],
        "n_test_orders": len(test_ids),
        "n_prior_orders": len(prior_ids),
        "test_order_ids": test_ids,
        "prior_order_ids": prior_ids,
    }
    return manifest, test_orders, tuple(prior_pool)


def perturbed_cert16(stack, mu_true: float, mass_mode: str):
    """Evaluate exact 16-direction certified lower bound under physical (mu, mass) perturbation."""
    if not stack:
        return {"cert16": 0.0, "m16": 0.0, "unstable_at_rest": True}
    boxes = [((x / 5.0, y / 5.0, z / 5.0), ((x + a) / 5.0, (y + b) / 5.0, (z + h) / 5.0)) for x, y, z, a, b, h, m in stack]
    masses = []
    for x, y, z, a, b, h, m in stack:
        if mass_mode == "nominal":
            masses.append(m)
        elif mass_mode == "upper_heavy_20":
            masses.append(m * (0.80 if z == 0 else 1.20))
        elif mass_mode == "lower_heavy_20":
            masses.append(m * (1.20 if z == 0 else 0.80))
        else:
            raise ValueError(mass_mode)
    angles = [22.5 * k for k in range(16)]
    try:
        vals = [capacity(boxes, masses, mu_true, ang, sides=16, outer=False) for ang in angles]
    except ValueError as ex:
        if str(ex) == "No equilibrium at rest":
            return {"cert16": 0.0, "m16": 0.0, "unstable_at_rest": True}
        raise
    m16 = min(vals)
    return {"cert16": m16 * COS_11_25, "m16": m16, "unstable_at_rest": False}


def eval_bedbpp_order(args):
    idx, oid, items, prior_pool = args
    stacks = {}
    times = {}

    for pol in POLICIES:
        t0 = perf_counter()
        rng = random.Random(90000 + idx)
        s = ()
        for item in items:
            if pol == "v09_reserve":
                p = v09_reserve(s, item)
            elif pol == "v09_forecast":
                base = v09_reserve(s, item)
                draws = list(Counter(rng.choices(prior_pool, k=36)).items())
                p = v09_forecast(s, item, base, draws)
            elif pol == "v10_cert_reserve":
                p = v10_cert_reserve(s, item)
            elif pol == "v10_cert_forecast":
                base = v10_cert_reserve(s, item)
                draws = list(Counter(rng.choices(prior_pool, k=36)).items())
                p = v10_cert_forecast(s, item, base, draws, min_floor=0.25)
            if p is None:
                break
            s += (p,)
        verify(s, items)
        stacks[pol] = s
        times[pol] = perf_counter() - t0

    k_common = min(len(stacks[p]) for p in POLICIES)
    rec = {
        "case": idx,
        "order_id": oid,
        "n_items": len(items),
        "common_prefix": k_common,
        "policies": {},
    }

    regime_specs = {
        "nominal": (0.75, "nominal"),
        "mu_m20": (0.60, "nominal"),
        "mu_p20": (0.90, "nominal"),
        "upper_heavy_20": (0.75, "upper_heavy_20"),
        "lower_heavy_20": (0.75, "lower_heavy_20"),
        "combined_worst": (0.60, "upper_heavy_20"),
    }

    for pol in POLICIES:
        s = stacks[pol]
        c_pref, m16_pref, m4_pref = true_omni_16(s[:k_common]) if k_common > 0 else (0.0, 0.0, 0.0)
        c_fin, m16_fin, m4_fin = true_omni_16(s) if len(s) > 0 else (0.0, 0.0, 0.0)
        sens = {}
        for rname, (mu_t, mmode) in regime_specs.items():
            sens[rname] = perturbed_cert16(s, mu_t, mmode)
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
            "sensitivity": sens,
        }
    return rec


def summarize(rows):
    n = len(rows)
    pol_summary = {}
    print(f"\n================ BED-BPP Frozen Euro-Pallet Benchmark ({n} Real Orders, Prefix-8) ================")
    for pol in POLICIES:
        loaded = [r["policies"][pol]["loaded"] for r in rows]
        comp = [r["policies"][pol]["completed"] for r in rows]
        p_c16 = [r["policies"][pol]["prefix_cert16"] for r in rows]
        f_c16 = [r["policies"][pol]["final_cert16"] for r in rows]
        f_ov = [r["policies"][pol]["final_m4_overest"] for r in rows]
        tm = [r["policies"][pol]["elapsed_s"] for r in rows]

        sens_sum = {}
        for reg in REGIMES:
            vals = [r["policies"][pol]["sensitivity"][reg]["cert16"] for r in rows]
            unst = [int(r["policies"][pol]["sensitivity"][reg]["unstable_at_rest"]) for r in rows]
            below25 = [int(v < 0.25) for v in vals]
            sens_sum[reg] = {
                "mean_cert16": float(np.mean(vals)),
                "p05_cert16": float(np.percentile(vals, 5)),
                "min_cert16": float(np.min(vals)),
                "frac_below_025g": float(np.mean(below25)),
                "n_below_025g": int(sum(below25)),
                "n_unstable_at_rest": int(sum(unst)),
            }

        pol_summary[pol] = {
            "completed_orders": int(sum(comp)),
            "total_loaded": int(sum(loaded)),
            "mean_prefix_cert16": float(np.mean(p_c16)),
            "p05_prefix_cert16": float(np.percentile(p_c16, 5)),
            "min_prefix_cert16": float(np.min(p_c16)),
            "mean_final_cert16": float(np.mean(f_c16)),
            "p05_final_cert16": float(np.percentile(f_c16, 5)),
            "min_final_cert16": float(np.min(f_c16)),
            "n_m4_overest_gt1e3": int(sum(1 for x in f_ov if x > 1e-3)),
            "max_m4_overest": float(np.max(f_ov)),
            "mean_time_s": float(np.mean(tm)),
            "sensitivity": sens_sum,
        }
        s = pol_summary[pol]
        print(
            f"  {pol:18s} | comp={s['completed_orders']:2d}/{n} loaded={s['total_loaded']:3d}/{n*PREFIX_K} "
            f"| pref_cert16={s['mean_prefix_cert16']:.5f}g (p05={s['p05_prefix_cert16']:.4f}g, min={s['min_prefix_cert16']:.4f}g) "
            f"| M4_ov>1e-3:{s['n_m4_overest_gt1e3']:2d} (max={s['max_m4_overest']:.4f}g) | {s['mean_time_s']:.3f}s/ord"
        )

    print("\n  -- Paired Differences (95% Bootstrap CI, 4000 resamples) --")
    paired = {}
    for a, b in [
        ("v10_cert_reserve", "v09_reserve"),
        ("v10_cert_forecast", "v09_forecast"),
        ("v10_cert_forecast", "v09_reserve"),
    ]:
        d_load = [r["policies"][a]["loaded"] - r["policies"][b]["loaded"] for r in rows]
        d_pref = [r["policies"][a]["prefix_cert16"] - r["policies"][b]["prefix_cert16"] for r in rows]
        d_fin = [r["policies"][a]["final_cert16"] - r["policies"][b]["final_cert16"] for r in rows]
        d_comb = [
            r["policies"][a]["sensitivity"]["combined_worst"]["cert16"]
            - r["policies"][b]["sensitivity"]["combined_worst"]["cert16"]
            for r in rows
        ]
        ml, ll, hl = bootstrap_ci(d_load)
        mp, lp, hp = bootstrap_ci(d_pref)
        mf, lf, hf = bootstrap_ci(d_fin)
        mc, lc, hc = bootstrap_ci(d_comb)
        paired[f"{a}_minus_{b}"] = {
            "delta_loaded": [ml, ll, hl],
            "delta_prefix_cert16": [mp, lp, hp],
            "delta_final_cert16": [mf, lf, hf],
            "delta_combined_worst_cert16": [mc, lc, hc],
        }
        print(
            f"    {a} - {b:12s}: d_load={ml:+.4f} [{ll:+.4f},{hl:+.4f}] | "
            f"d_pref={mp:+.5f}g [{lp:+.5f},{hp:+.5f}] | "
            f"d_comb_worst={mc:+.5f}g [{lc:+.5f},{hc:+.5f}]"
        )

    print("\n  -- Out-of-Model Physical Sensitivity Sweep (Final Stacks, 16-dir Certified g) --")
    for reg in REGIMES:
        parts = []
        for pol in POLICIES:
            sr = pol_summary[pol]["sensitivity"][reg]
            parts.append(f"{pol}: mean={sr['mean_cert16']:.4f} p05={sr['p05_cert16']:.4f} (<0.25g:{sr['n_below_025g']:2d}, unst:{sr['n_unstable_at_rest']})")
        print(f"    [{reg:14s}] " + " | ".join(parts))

    return {"policies": pol_summary, "paired": paired}


def plot_figure(out_path: Path, summary: dict):
    pol_labels = ["V0.9 Reserve", "V0.9 Forecast", "V1.0 Cert-Res", "V1.0 Cert-Fcst"]
    colors = ["#6b7280", "#d97706", "#2563eb", "#059669"]
    reg_order = ["nominal", "mu_m20", "mu_p20", "upper_heavy_20", "lower_heavy_20", "combined_worst"]
    reg_labels = ["Nominal", "mu -20%", "mu +20%", "Upper +20%", "Lower +20%", "Combined Worst"]

    if not HAS_MPL:
        svg_path = out_path.with_suffix(".svg")
        _write_svg_figure(svg_path, summary, pol_labels, colors, reg_order, reg_labels)
        print(f"  [plot] matplotlib unavailable -> wrote vector SVG: {svg_path}")
        return

    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.8), dpi=200)

    # Panel 1: Mean 16-dir certified stability across sensitivity regimes
    x = np.arange(len(reg_order))
    w = 0.19
    for idx, pol in enumerate(POLICIES):
        means = [summary["policies"][pol]["sensitivity"][r]["mean_cert16"] for r in reg_order]
        axes[0].bar(x + (idx - 1.5) * w, means, width=w, label=pol_labels[idx], color=colors[idx], alpha=0.9)
    axes[0].axhline(0.25, color="#dc2626", linestyle="--", linewidth=1.2, label="0.25 g floor")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(reg_labels, fontsize=8)
    axes[0].set_ylabel("Mean 16-Dir Certified Stability (g)")
    axes[0].set_title("BED-BPP (64 Real Orders): Mean Cert Across Perturbations")
    axes[0].grid(axis="y", alpha=0.3)
    axes[0].legend(fontsize=7.5, loc="upper right")

    # Panel 2: p05 Tail 16-dir certified stability across sensitivity regimes
    for idx, pol in enumerate(POLICIES):
        p05s = [summary["policies"][pol]["sensitivity"][r]["p05_cert16"] for r in reg_order]
        axes[1].bar(x + (idx - 1.5) * w, p05s, width=w, label=pol_labels[idx], color=colors[idx], alpha=0.9)
    axes[1].axhline(0.25, color="#dc2626", linestyle="--", linewidth=1.2)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(reg_labels, fontsize=8)
    axes[1].set_ylabel("5th-Percentile (p05) Certified Stability (g)")
    axes[1].set_title("Worst-5% Tail Robustness Under +-20% mu & Mass")
    axes[1].grid(axis="y", alpha=0.3)

    # Panel 3: Fraction of real-order pallets dropping below 0.25g gate
    for idx, pol in enumerate(POLICIES):
        fracs = [100.0 * summary["policies"][pol]["sensitivity"][r]["frac_below_025g"] for r in reg_order]
        axes[2].plot(x, fracs, marker="o", linewidth=2.0, markersize=5, label=pol_labels[idx], color=colors[idx])
    axes[2].set_xticks(x)
    axes[2].set_xticklabels(reg_labels, fontsize=8)
    axes[2].set_ylabel("Orders Below 0.25 g Stability Floor (%)")
    axes[2].set_title("Safety-Floor Breach Rate (Lower is Safer)")
    axes[2].grid(True, alpha=0.3)
    axes[2].legend(fontsize=7.5, loc="upper left")

    fig.tight_layout()
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def _write_svg_figure(svg_path: Path, summary: dict, pol_labels, colors, reg_order, reg_labels):
    W, H = 1320, 440
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<style>text{font-family:Segoe UI,Arial,sans-serif;fill:#1f2937}.t{font-size:13px;font-weight:700}.a{font-size:10px}.l{font-size:10px}</style>',
    ]
    panels = [
        ("Mean 16-Dir Certified Stability (g)", "mean_cert16", 0.80, False),
        ("p05 Tail Certified Stability (g)", "p05_cert16", 0.50, False),
        ("Orders Below 0.25 g Gate (%)", "frac_below_025g", 100.0, True),
    ]
    for pi, (title, key, ymax, is_pct) in enumerate(panels):
        x0 = 55 + pi * 430
        y0, pw, ph = 55, 360, 290
        parts.append(f'<text x="{x0 + pw/2:.1f}" y="28" text-anchor="middle" class="t">{title}</text>')
        parts.append(f'<rect x="{x0}" y="{y0}" width="{pw}" height="{ph}" fill="#fafafa" stroke="#d1d5db"/>')
        for gy in range(5):
            yv = y0 + ph - gy * ph / 4
            val = ymax * gy / 4
            parts.append(f'<line x1="{x0}" y1="{yv:.1f}" x2="{x0+pw}" y2="{yv:.1f}" stroke="#e5e7eb"/>')
            lbl = f"{val:.0f}%" if is_pct else f"{val:.2f}"
            parts.append(f'<text x="{x0-6}" y="{yv+3:.1f}" text-anchor="end" class="a">{lbl}</text>')
        if not is_pct and 0.25 <= ymax:
            y25 = y0 + ph - (0.25 / ymax) * ph
            parts.append(f'<line x1="{x0}" y1="{y25:.1f}" x2="{x0+pw}" y2="{y25:.1f}" stroke="#dc2626" stroke-dasharray="5,4" stroke-width="1.4"/>')
        gw = pw / len(reg_order)
        bw = gw * 0.19
        for ri, reg in enumerate(reg_order):
            cx = x0 + (ri + 0.5) * gw
            parts.append(f'<text x="{cx:.1f}" y="{y0+ph+16}" text-anchor="middle" class="a">{reg_labels[ri]}</text>')
            for idx, pol in enumerate(POLICIES):
                v = summary["policies"][pol]["sensitivity"][reg][key] * (100.0 if is_pct else 1.0)
                bh = max(0.0, min(ph, (v / ymax) * ph))
                bx = cx + (idx - 2) * bw + 1
                by = y0 + ph - bh
                parts.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw-1:.1f}" height="{bh:.1f}" fill="{colors[idx]}" opacity="0.9"/>')
    # Legend
    lx = 360
    for idx, lbl in enumerate(pol_labels):
        px = lx + idx * 160
        parts.append(f'<rect x="{px}" y="396" width="14" height="12" fill="{colors[idx]}"/>')
        parts.append(f'<text x="{px+20}" y="406" class="l">{lbl}</text>')
    parts.append("</svg>")
    svg_path.write_text("\n".join(parts), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bedbpp-json", type=Path, default=DEFAULT_CACHE)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    out_dir = Path(__file__).resolve().parent
    t0 = perf_counter()
    manifest, test_orders, prior_pool = load_bedbpp_slices(args.bedbpp_json)

    # Persist only IDs + dataset SHA256 (never raw BED-BPP JSON content)
    (out_dir / "bedbpp_order_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    tasks = [(idx, oid, items, prior_pool) for idx, oid, items in test_orders]
    with Pool(args.workers) as pool:
        rows = list(pool.map(eval_bedbpp_order, tasks))
    elapsed = perf_counter() - t0

    summary = summarize(rows)
    summary["elapsed_s"] = elapsed
    summary["manifest_meta"] = {k: v for k, v in manifest.items() if not k.endswith("_ids")}

    (out_dir / "bedbpp_results.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    (out_dir / "bedbpp_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    plot_figure(out_dir / "fig_bedbpp_sensitivity.png", summary)
    print(f"\nCompleted BED-BPP 64-order + 6-regime sensitivity benchmark in {elapsed:.1f} s -> {out_dir}")


if __name__ == "__main__":
    main()
