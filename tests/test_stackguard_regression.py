"""Fast deterministic regression tests for StackGuard (#254, MathWorks GSC 2026)."""

import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from contact3d import capacity
from online import CASES, pack, verify
from experiments.v10_online.eval_v10_online import (
    true_omni_16,
    v10_cert_reserve,
)


class TestStackGuardRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures_path = ROOT / "experiments" / "v10_simscape" / "simscape_fixtures.json"
        cls.fixtures = json.loads(fixtures_path.read_text(encoding="utf-8"))
        cls.by_id = {L["id"]: L for L in cls.fixtures["layouts"]}

    def test_contact3d_diag_band_and_bridge0_parity(self):
        """Verify 3D LP solver matches frozen Simscape reference JSON within 1e-6 g."""
        diag = self.by_id["diag_band"]
        mp = diag["mass_points"]["socp_worst"]
        c0 = capacity(diag["boxes"], mp["masses"], diag["mu"], 0.0, sides=16, outer=False)
        c315 = capacity(diag["boxes"], mp["masses"], diag["mu"], 315.0, sides=16, outer=False)
        self.assertGreater(c0, 0.26)
        self.assertLess(c315, 0.20)
        self.assertAlmostEqual(c0, mp["axis4_min_socp"], places=5)
        self.assertAlmostEqual(c315, mp["weakest_socp_g"], places=5)

        b0 = self.by_id["bridge_0"]
        mp0 = b0["mass_points"]["all_low"]
        cb0 = capacity(b0["boxes"], mp0["masses"], b0["mu"], 0.0, sides=16, outer=False)
        self.assertGreater(cb0, 0.45)
        self.assertLessEqual(cb0, b0["mu"] + 1e-7)

    def test_online_verify_and_certificate_monotonicity(self):
        """Ensure strictly online packing obeys geometry verify() and cert16 <= m16 <= m4."""
        for items in CASES[:3]:
            s_guard = pack(items, "guard")
            verify(s_guard, items)
            cert16, m16, m4 = true_omni_16(s_guard)
            self.assertGreater(cert16, 0.0)
            self.assertLessEqual(cert16, m16 + 1e-9)
            self.assertLessEqual(m16, m4 + 1e-9)

            s_v10 = ()
            for it in items:
                p = v10_cert_reserve(s_v10, it)
                if p is None:
                    break
                s_v10 += (p,)
            verify(s_v10, items)
            c10, m16_10, m4_10 = true_omni_16(s_v10)
            self.assertLessEqual(c10, m16_10 + 1e-9)
            self.assertLessEqual(m16_10, m4_10 + 1e-9)

    def test_archived_experiment_invariants(self):
        """Verify archived MATLAB/Python experimental artifacts parse cleanly and preserve invariants."""
        stage2 = json.loads((ROOT / "matlab/simscape/stage2_results/stage2_results.json").read_text(encoding="utf-8"))
        self.assertEqual(stage2["status"], "completed")
        self.assertTrue(stage2["gates"]["E1_pass"])
        self.assertTrue(stage2["gates"]["E3_pass"])
        self.assertTrue(stage2["gates"]["conv_pass"])
        self.assertEqual(stage2["gates"]["E2_bracket_frac"], 1)
        # Honest pre-registered E6 record must remain preserved (< 1.25)
        self.assertFalse(stage2["gates"]["E6_pass"])
        self.assertLess(stage2["gates"]["E6_diag_ratio"], 1.25)

        trackb = json.loads((ROOT / "matlab/trackb/trackb_results/trackb_results.json").read_text(encoding="utf-8"))
        self.assertEqual(trackb["status"], "completed")
        self.assertTrue(trackb["final_6box_simscape"]["survived"])
        self.assertGreater(trackb["hero_diag_replan"]["after_cert_g"], trackb["hero_diag_replan"]["before_cert_g"])

        trackc = json.loads((ROOT / "matlab/simscape/trackc_results/trackc_results.json").read_text(encoding="utf-8"))
        self.assertEqual(trackc["status"], "completed")
        self.assertAlmostEqual(trackc["overall_sg_catch_rate"], 1.0, places=9)

        online_sum = json.loads((ROOT / "experiments/v10_online/v10_online_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(online_sum["v09_frozen_96"]["policies"]["v10_cert_forecast"]["completed_orders"], 36)

        bedbpp = json.loads((ROOT / "experiments/v10_bedbpp/bedbpp_summary.json").read_text(encoding="utf-8"))
        for pol, pdata in bedbpp["policies"].items():
            for reg, rdata in pdata["sensitivity"].items():
                self.assertEqual(rdata["n_unstable_at_rest"], 0, f"Unexpected rest instability in {pol}/{reg}")

        pool24 = json.loads((ROOT / "experiments/v10_simscape/genai_3d_hypotheses_pool24.json").read_text(encoding="utf-8"))
        self.assertEqual(len(pool24["hypotheses"]), 24)
        self.assertTrue(pool24["frozen_before_execution"])

        trackc_v2 = json.loads((ROOT / "matlab/simscape/trackc_v2_results/trackc_v2_stats.json").read_text(encoding="utf-8"))
        self.assertEqual(trackc_v2["status"], "completed")
        self.assertEqual(len(trackc_v2["seeds"]), 5)
        self.assertAlmostEqual(trackc_v2["unique_sg_catch_rate"], 1.0, places=9)
        self.assertEqual(trackc_v2["unique_fail_total"], 86)
        for row in trackc_v2["aggregate"]:
            self.assertLess(row["dup_rate_max"], 0.10, f"Near-dup gate violated for {row['method']}")
            self.assertEqual(row["total_invalid"], 0)
        self.assertEqual(trackc_v2["paired_tests"]["GenAI_vs_Physics"]["distinct_families"]["n_positive"], 5)

    def test_v11_joint_uncertainty_exact_counterexample_and_archives(self):
        """Verify V1.1 exact rational counterexample (7/10 vs 9/13, gap 1/130) and seed 90254 audit."""
        from fractions import Fraction as F
        from experiments.v11_joint_uncertainty.exact_counterexample import verify as verify_exact

        exact_data = json.loads((ROOT / "experiments/v11_joint_uncertainty/exact_counterexample.json").read_text(encoding="utf-8"))
        out = verify_exact(exact_data)
        self.assertTrue(out["exact"])
        self.assertEqual(F(out["nominal_disk_lower"]), F(7, 10))
        self.assertEqual(F(out["reduced_disk_upper"]), F(9, 13))
        self.assertEqual(F(out["exact_shortcut_gap_at_least"]), F(1, 130))
        self.assertEqual(F(out["exact_shortcut_gap_at_least"]) / F(out["reduced_disk_upper"]), F(1, 90))

        rethr = json.loads((ROOT / "experiments/v11_joint_uncertainty/rethreshold.json").read_text(encoding="utf-8"))
        self.assertEqual(rethr["unique_runs"], 384)
        self.assertEqual(rethr["counts"]["new"]["tp"], 86)
        self.assertEqual(rethr["counts"]["new"]["fn"], 0)
        self.assertEqual(rethr["counts"]["new"]["fp"], 198)
        self.assertEqual(len(rethr["changed"]), 5)

        ceil_rows = [
            json.loads(ln)
            for ln in (ROOT / "experiments/v10_online/offline_ceiling_seed90254.jsonl").read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
        self.assertEqual(len(ceil_rows), 96)
        self.assertEqual(sum(1 for r in ceil_rows if r["status"] == "volume"), 24)
        self.assertEqual(sum(1 for r in ceil_rows if r["status"] == "no_supported_path"), 20)
        self.assertEqual(sum(1 for r in ceil_rows if r["status"] == "witness"), 52)

    def test_trackc_v2_genai_attribution_and_matlab_joint_interface(self):
        """Verify zero-rerun Track C v2 GenAI stage ablation, MATLAB joint-gate contract, and hull-radius parity."""
        import numpy as np
        from scipy.spatial import ConvexHull
        from experiments.v11_joint_uncertainty.audit_joint_bounds import hull_radius

        attr_path = ROOT / "experiments/v10_simscape/trackc_v2_genai_attribution.json"
        attr = json.loads(attr_path.read_text(encoding="utf-8"))
        self.assertTrue(attr["zero_rerun_posthoc"])
        self.assertEqual(attr["unique_simulations"], 384)
        self.assertEqual(attr["family_union_count_by_method"], {
            "Random_LHS": 2,
            "Physics_Rules": 3,
            "Adaptive_BO": 4,
            "GenAI_Hybrid": 6,
        })
        st_g1 = attr["stage_decomposition"]["GenAI_Hybrid"]["stage1_llm_prior_12"]
        st_a1 = attr["stage_decomposition"]["Adaptive_BO"]["stage1_lhs_12"]
        self.assertEqual(st_g1["total_evals"], 60)
        self.assertEqual(st_g1["total_failures"], 35)
        self.assertEqual(st_g1["distinct_families_union_count"], 6)
        self.assertEqual(st_a1["total_evals"], 60)
        self.assertEqual(st_a1["total_failures"], 4)
        self.assertEqual(attr["summary_highlights"]["families_unique_to_genai_hybrid"], ["bridge_1:slipped"])

        # Verify MATLAB opt-in joint-gate contract & demo bugfix
        gate_m = (ROOT / "matlab/trackb/stackguard_gate_lp.m").read_text(encoding="utf-8")
        self.assertIn("function out = stackguard_gate_lp(boxes, masses, mu, angles_deg, sides, outer, jointOpts)", gate_m)
        self.assertIn("enumerate_mass_corners", gate_m)
        self.assertIn("compute_hull_radius", gate_m)
        demo_m = (ROOT / "Run_StackGuard_Demo.m").read_text(encoding="utf-8")
        self.assertNotIn("min_radial_g", demo_m)
        self.assertIn("gate.min_sampled_g", demo_m)
        self.assertIn("mu_min", demo_m)

        # Verify MATLAB compute_hull_radius geometric formula matches SciPy ConvexHull to <1e-12
        def matlab_hull_radius_equiv(radial, angles_deg):
            th = np.deg2rad(angles_deg)
            pts = np.vstack((np.column_stack((np.array(radial) * np.cos(th), np.array(radial) * np.sin(th))), [0.0, 0.0]))
            hull = ConvexHull(pts)
            verts = list(hull.vertices) + [hull.vertices[0]]
            x1, y1 = pts[verts[:-1], 0], pts[verts[:-1], 1]
            x2, y2 = pts[verts[1:], 0], pts[verts[1:], 1]
            cross_z = x1 * y2 - y1 * x2
            if np.sum(cross_z) < 0:
                verts = verts[::-1]
                x1, y1 = pts[verts[:-1], 0], pts[verts[:-1], 1]
                x2, y2 = pts[verts[1:], 0], pts[verts[1:], 1]
                cross_z = x1 * y2 - y1 * x2
            elen = np.hypot(x2 - x1, y2 - y1)
            keep = elen > 1e-12
            return max(0.0, float(np.min(cross_z[keep] / elen[keep])))

        angs = [k * 11.25 for k in range(32)]
        diag = self.by_id["diag_band"]
        mp = diag["mass_points"]["socp_worst"]
        r_diag = [capacity(diag["boxes"], mp["masses"], 0.8 * diag["mu"], a, 32, False) for a in angs]
        self.assertAlmostEqual(matlab_hull_radius_equiv(r_diag, angs), hull_radius(r_diag, angs), places=12)

        ce_boxes = [[[0.0, 0.0, 0.0], [1.0, 4.0, 1.0]], [[1.3, 0.0, 0.0], [2.3, 4.0, 1.0]], [[0.0, 0.0, 1.0], [2.0, 4.0, 2.0]]]
        r_ce_red = [capacity(ce_boxes, [1.0, 4.0, 4.0], 1.2, a, 32, False) for a in angs]
        self.assertAlmostEqual(matlab_hull_radius_equiv(r_ce_red, angs), hull_radius(r_ce_red, angs), places=12)
        self.assertAlmostEqual(matlab_hull_radius_equiv(r_ce_red, angs), 9.0 / 13.0, places=9)


if __name__ == "__main__":
    unittest.main()
