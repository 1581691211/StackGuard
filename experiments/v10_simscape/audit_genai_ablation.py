"""Zero-rerun post-hoc ablation and family attribution on archived Track C v2 runs.

Reads the frozen 5-seed Simscape archive:
    matlab/simscape/trackc_v2_results/trackc_v2_runs.csv
    experiments/v10_simscape/genai_3d_hypotheses_pool24.json

Because Adaptive_BO (12 LHS + 12 deduplicated local refinement) and GenAI_Hybrid
(12 frozen LLM hypotheses P01..P24 + 12 deduplicated local refinement) share the
same 12+12 stage budget and identical near-duplicate tabu filter, slicing the
archived runs by stage (`source`) provides an exact, zero-rerun attribution of
what the GenAI prior contributes relative to random/adaptive initialization and
deterministic physics rules.
"""

from __future__ import annotations

import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNS_CSV = ROOT / "matlab" / "simscape" / "trackc_v2_results" / "trackc_v2_runs.csv"
POOL_JSON = ROOT / "experiments" / "v10_simscape" / "genai_3d_hypotheses_pool24.json"
OUT_JSON = ROOT / "experiments" / "v10_simscape" / "trackc_v2_genai_attribution.json"

METHODS = ["Random_LHS", "Physics_Rules", "Adaptive_BO", "GenAI_Hybrid"]


def mean_sd(vals: list[float]) -> tuple[float, float]:
    n = len(vals)
    mu = sum(vals) / n
    if n < 2:
        return mu, 0.0
    var = sum((x - mu) ** 2 for x in vals) / (n - 1)
    return mu, math.sqrt(var)


def classify_stage(method: str, source: str) -> str:
    if method == "GenAI_Hybrid":
        if source.startswith("P") and source[1:].isdigit():
            return "stage1_llm_prior_12"
        if source.startswith("genai_refine_cov"):
            return "stage2_refine_cov_6"
        if source.startswith("genai_refine_deep"):
            return "stage2_refine_deep_6"
        return "other"
    if method == "Adaptive_BO":
        return "stage1_lhs_12" if source == "lhs" else "stage2_adaptive_mut_12"
    if method == "Physics_Rules":
        return "physics_rule_24"
    return "lhs_24"


def main() -> None:
    with RUNS_CSV.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    pool = json.loads(POOL_JSON.read_text(encoding="utf-8"))
    pool_ids = {h["id"] for h in pool["hypotheses"]}

    seeds = sorted({int(r["seed"]) for r in rows})
    all_families = sorted({r["family_key"] for r in rows if r["failed"] == "1"})

    # 1. Method x Family coverage matrix across 5 seeds
    family_matrix: dict[str, dict[str, dict[str, int]]] = {}
    for fam in all_families:
        family_matrix[fam] = {}
        for m in METHODS:
            hits = [r for r in rows if r["method"] == m and r["failed"] == "1" and r["family_key"] == fam]
            family_matrix[fam][m] = {
                "seeds_hit": len({int(r["seed"]) for r in hits}),
                "total_failures": len(hits),
            }

    # 2. Symmetric 12+12 stage decomposition for GenAI_Hybrid vs Adaptive_BO
    stage_summary: dict[str, dict[str, object]] = {}
    for m in ["Adaptive_BO", "GenAI_Hybrid"]:
        m_rows = [r for r in rows if r["method"] == m]
        by_stage: dict[str, list[dict[str, str]]] = defaultdict(list)
        for r in m_rows:
            by_stage[classify_stage(m, r["source"])].append(r)

        stage_summary[m] = {}
        for st, st_rows in sorted(by_stage.items()):
            fails = [r for r in st_rows if r["failed"] == "1"]
            per_seed_fams = []
            per_seed_fails = []
            for s in seeds:
                sf = [r for r in fails if int(r["seed"]) == s]
                per_seed_fams.append(len({r["family_key"] for r in sf}))
                per_seed_fails.append(len(sf))
            fam_mu, fam_sd = mean_sd(per_seed_fams)
            fail_mu, fail_sd = mean_sd(per_seed_fails)
            stage_summary[m][st] = {
                "total_evals": len(st_rows),
                "total_failures": len(fails),
                "hit_rate": len(fails) / len(st_rows) if st_rows else 0.0,
                "failures_per_seed_mean": fail_mu,
                "failures_per_seed_sd": fail_sd,
                "distinct_families_union": sorted({r["family_key"] for r in fails}),
                "distinct_families_union_count": len({r["family_key"] for r in fails}),
                "distinct_families_per_seed": per_seed_fams,
                "distinct_families_per_seed_mean": fam_mu,
                "distinct_families_per_seed_sd": fam_sd,
                "min_fail_a_frac": min((float(r["a_frac"]) for r in fails), default=None),
            }

    # 3. Incremental contribution of Stage-2 refinement on top of Stage-1 LLM prior
    per_seed_genai_incremental = []
    for s in seeds:
        s_rows = [r for r in rows if r["method"] == "GenAI_Hybrid" and int(r["seed"]) == s]
        st1_fails = [r for r in s_rows if r["failed"] == "1" and r["source"] in pool_ids]
        st2_fails = [r for r in s_rows if r["failed"] == "1" and r["source"] not in pool_ids]
        st1_fams = sorted({r["family_key"] for r in st1_fails})
        all_fams = sorted({r["family_key"] for r in st1_fails + st2_fails})
        added_fams = sorted(set(all_fams) - set(st1_fams))
        st1_min = min((float(r["a_frac"]) for r in st1_fails), default=None)
        all_min = min((float(r["a_frac"]) for r in st1_fails + st2_fails), default=None)
        per_seed_genai_incremental.append({
            "seed": s,
            "stage1_llm_failures": len(st1_fails),
            "stage2_refine_failures": len(st2_fails),
            "stage1_llm_families": st1_fams,
            "stage1_llm_family_count": len(st1_fams),
            "stage2_added_families": added_fams,
            "total_family_count": len(all_fams),
            "stage1_min_a_frac": st1_min,
            "total_min_a_frac": all_min,
            "stage2_improved_depth": (
                st1_min is not None and all_min is not None and all_min < st1_min - 1e-12
            ),
        })

    # 4. Per-hypothesis hit statistics for P01..P24
    hyp_stats = []
    for h in pool["hypotheses"]:
        hid = h["id"]
        h_rows = [r for r in rows if r["method"] == "GenAI_Hybrid" and r["source"] == hid]
        h_fails = [r for r in h_rows if r["failed"] == "1"]
        hyp_stats.append({
            "id": hid,
            "layout": h["layout"],
            "times_sampled": len(h_rows),
            "times_failed": len(h_fails),
            "observed_families": sorted({r["family_key"] for r in h_fails}),
            "a_frac": h["a_frac"],
        })

    st1_fam_counts = [x["stage1_llm_family_count"] for x in per_seed_genai_incremental]
    tot_fam_counts = [x["total_family_count"] for x in per_seed_genai_incremental]
    st1_mu, st1_sd = mean_sd(st1_fam_counts)
    tot_mu, tot_sd = mean_sd(tot_fam_counts)

    # Note: Physics_Rules was executed once (deterministic 24 sims) and paired across all 5 seeds
    # so unique simulations across the archive = 24 + 5*(24+24+24) = 384, while CSV has 480 paired rows.
    out = {
        "schema_version": "trackc_v2_genai_attribution_1.0",
        "source_csv": "matlab/simscape/trackc_v2_results/trackc_v2_runs.csv",
        "pool_json": "experiments/v10_simscape/genai_3d_hypotheses_pool24.json",
        "zero_rerun_posthoc": True,
        "paired_rows": len(rows),
        "unique_simulations": 384,
        "seeds": seeds,
        "observed_failure_families": all_families,
        "family_union_count_by_method": {
            m: sum(1 for fam in all_families if family_matrix[fam][m]["seeds_hit"] > 0)
            for m in METHODS
        },
        "family_matrix": family_matrix,
        "stage_decomposition": stage_summary,
        "genai_incremental_by_seed": per_seed_genai_incremental,
        "summary_highlights": {
            "stage1_llm_only_budget12_families_mean": st1_mu,
            "stage1_llm_only_budget12_families_sd": st1_sd,
            "stage1_llm_only_budget12_beats_physics_b24_seeds": sum(1 for c in st1_fam_counts if c > 3),
            "stage1_llm_only_budget12_ties_or_beats_physics_b24_seeds": sum(1 for c in st1_fam_counts if c >= 3),
            "full_genai_hybrid_budget24_families_mean": tot_mu,
            "full_genai_hybrid_budget24_families_sd": tot_sd,
            "stage2_added_family_seeds": sum(1 for x in per_seed_genai_incremental if x["stage2_added_families"]),
            "stage2_improved_depth_seeds": sum(1 for x in per_seed_genai_incremental if x["stage2_improved_depth"]),
            "families_missed_by_physics_rules": [
                fam for fam in all_families if family_matrix[fam]["Physics_Rules"]["seeds_hit"] == 0
            ],
            "families_missed_by_adaptive_bo": [
                fam for fam in all_families if family_matrix[fam]["Adaptive_BO"]["seeds_hit"] == 0
            ],
            "families_unique_to_genai_hybrid": [
                fam for fam in all_families
                if family_matrix[fam]["GenAI_Hybrid"]["seeds_hit"] > 0
                and all(family_matrix[fam][m]["seeds_hit"] == 0 for m in METHODS if m != "GenAI_Hybrid")
            ],
        },
        "hypothesis_hit_table": hyp_stats,
    }

    OUT_JSON.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    # Print concise report
    h = out["summary_highlights"]
    st_g1 = stage_summary["GenAI_Hybrid"]["stage1_llm_prior_12"]
    st_a1 = stage_summary["Adaptive_BO"]["stage1_lhs_12"]
    st_a2 = stage_summary["Adaptive_BO"]["stage2_adaptive_mut_12"]
    print(f"[audit_genai_ablation] Wrote {OUT_JSON.relative_to(ROOT)}")
    print(f"  Observed failure families (union={len(all_families)}): {all_families}")
    print(f"  Method union coverage: {out['family_union_count_by_method']}")
    print(
        f"  Stage-1 (B=12) LLM Prior: {st_g1['total_failures']}/{st_g1['total_evals']} fails "
        f"({100*st_g1['hit_rate']:.1f}%), families/seed = {st1_mu:.2f} +/- {st1_sd:.2f} "
        f"{st1_fam_counts}, union = {st_g1['distinct_families_union_count']}/6"
    )
    print(
        f"  Stage-1 (B=12) Adaptive LHS: {st_a1['total_failures']}/{st_a1['total_evals']} fails "
        f"({100*st_a1['hit_rate']:.1f}%), families/seed = "
        f"{st_a1['distinct_families_per_seed_mean']:.2f} +/- {st_a1['distinct_families_per_seed_sd']:.2f}, "
        f"union = {st_a1['distinct_families_union_count']}/6"
    )
    print(
        f"  Stage-2 (B=12) Adaptive Mut: {st_a2['total_failures']}/{st_a2['total_evals']} fails "
        f"({100*st_a2['hit_rate']:.1f}%), union = {st_a2['distinct_families_union_count']}/6"
    )
    print(
        f"  GenAI Stage-2 incremental: added families in {h['stage2_added_family_seeds']}/5 seeds; "
        f"deepened min(a/M4) in {h['stage2_improved_depth_seeds']}/5 seeds"
    )
    print(f"  Missed by Physics_Rules: {h['families_missed_by_physics_rules']}")
    print(f"  Missed by Adaptive_BO  : {h['families_missed_by_adaptive_bo']}")
    print(f"  Unique to GenAI_Hybrid : {h['families_unique_to_genai_hybrid']}")


if __name__ == "__main__":
    main()
