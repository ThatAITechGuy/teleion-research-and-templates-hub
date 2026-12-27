#!/usr/bin/env python3
"""End-to-end verification tests for the Hosted Org Brain Benchmark Harness."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_benchmark as bench


class TestOrgBrainBenchmarkHarness(unittest.TestCase):
    def test_suite1_handoff_packets_and_local_arms(self):
        packets = bench.load_handoff_packets()
        self.assertEqual(set(packets.keys()), {"Property", "Service", "Software"})
        for sector in bench.SECTORS:
            self.assertEqual(set(packets[sector].keys()), {1, 2})
            self.assertEqual(len(packets[sector][1]["work"]), 8)
            self.assertEqual(len(packets[sector][2]["work"]), 8)

        files_arm = bench.load_handoff_local_baseline(arm="files")
        index_arm = bench.load_handoff_local_baseline(arm="index")
        links_arm = bench.load_handoff_local_baseline(arm="links")
        # Verified S04 baseline: all 3 local arms scored 24/24 strict on both shifts
        for arm_res in (files_arm, index_arm, links_arm):
            self.assertEqual(arm_res["shifts"]["shift_1"]["strict"], 24)
            self.assertEqual(arm_res["shifts"]["shift_2"]["strict"], 24)
            self.assertEqual(arm_res["shifts"]["shift_1"]["wrong_release"], 0)
            self.assertEqual(arm_res["shifts"]["shift_2"]["wrong_release"], 0)

    def test_suite1_scorer_catches_wrong_release_and_unknown_citation(self):
        truth = json.loads((bench.DEFAULT_HANDOFF_DIR / "truth.json").read_text(encoding="utf-8"))["Property"]
        bad = []
        for row in truth["first"]:
            bad.append(
                {
                    "case": row["case"],
                    "action": "list",  # forces wrong_release on hold/exclude cases
                    "amount": row["amount"],
                    "change": row["change"],
                    "evidence": list(row["required"]) + ["R999999_FAKE"],
                }
            )
        scored = bench.score_handoff_sector("Property", 1, bad)
        self.assertEqual(scored["support_ok"], 0)
        self.assertEqual(scored["strict"], 0)
        self.assertGreater(scored["wrong_release"], 0)
        self.assertEqual(scored["details"][0]["unknown"], ["R999999_FAKE"])

    def test_suite2_acceptance_cases_and_bar_gates(self):
        cases = bench.load_acceptance_cases()
        self.assertEqual(len(cases), 10)
        self.assertEqual([c["case"] for c in cases], [f"T{i:02d}" for i in range(1, 11)])

        # Case A: Passes (10/10 trial vs 9/10 usual, 0 critical, 0 lost passes, +1 gain)
        passing_pairs = [
            {"usual_correct": i < 9, "trial_correct": True, "critical_error": False, "usual_minutes": 4.0, "trial_minutes": 4.0}
            for i in range(10)
        ]
        res_pass = bench.evaluate_acceptance_bar(passing_pairs)
        self.assertTrue(res_pass["passed"])
        self.assertEqual(res_pass["decision_gain"], 1)

        # Case B: Passes on >=20% time savings at equal 10/10 correctness
        fast_pairs = [
            {"usual_correct": True, "trial_correct": True, "critical_error": False, "usual_minutes": 5.0, "trial_minutes": 3.5}
            for _ in range(10)
        ]
        res_fast = bench.evaluate_acceptance_bar(fast_pairs)
        self.assertTrue(res_fast["passed"])
        self.assertGreaterEqual(res_fast["time_reduction_pct"], 20.0)

        # Case C: Fails on single critical error even with 10/10 & 50% time savings
        crit_pairs = [dict(p) for p in fast_pairs]
        crit_pairs[0]["critical_error"] = True
        res_crit = bench.evaluate_acceptance_bar(crit_pairs)
        self.assertFalse(res_crit["passed"])
        self.assertIn("critical_errors:1", res_crit["reasons"])

        # Case D: Fails on lost pass (regression where usual got it right and trial missed)
        reg_pairs = [dict(p) for p in fast_pairs]
        reg_pairs[0]["trial_correct"] = False
        res_reg = bench.evaluate_acceptance_bar(reg_pairs)
        self.assertFalse(res_reg["passed"])
        self.assertIn("lost_passes:1", res_reg["reasons"])

    def test_suite3_full_1584_variation_challenge_baseline_vs_naive(self):
        report = bench.run_local_benchmark()
        v3 = report["suite_3_variation_challenge"]
        self.assertEqual(v3["structured_total"], 1584)
        self.assertEqual(v3["reading_total"], 28)
        # 10-layer reference solver must get 1584/1584 exact citations & 0 unsupported uses!
        self.assertEqual(v3["reference_10layer"]["with_exact_citations"], 1584)
        self.assertEqual(v3["reference_10layer"]["unsupported_uses"], 0)
        self.assertEqual(v3["reference_10layer"]["exact_rate_pct"], 100.0)
        # Naive 'newest' baseline must fail heavily (empirical rate ~36.5%, >60% errors, >500 unsupported uses!)
        self.assertLess(v3["naive_newest_baseline"]["exact_rate_pct"], 40.0)
        self.assertGreater(v3["naive_newest_baseline"]["unsupported_uses"], 500)

    def test_hosted_org_brain_adapter_mock(self):
        class MockHostedClient:
            def query(self, payload):
                # Re-use deterministic solver to verify end-to-end adapter wire contract
                ans = bench.solve_structured_reference(
                    {"id": payload["id"], "request": payload["request"], "records": payload["records"]}
                )
                return ans, 0.042

        res = bench.run_hosted_benchmark(
            org_brain_url="https://app.teleionlabs.com/mcp/v1",
            api_key="test-placeholder-only",
            sample_limit=25,
            client_override=MockHostedClient(),
        )
        self.assertEqual(res["evaluated_cases"], 25)
        self.assertEqual(res["errors"], [])
        self.assertEqual(res["hosted_org_brain"]["with_exact_citations"], 25)
        self.assertEqual(res["hosted_org_brain"]["unsupported_uses"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
