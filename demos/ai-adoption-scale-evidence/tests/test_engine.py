import copy
import json
import unittest
from pathlib import Path

from scale_evidence.engine import evaluate
from scale_evidence.render import dashboard

ROOT = Path(__file__).resolve().parents[1]
AS_OF = "2026-11-29T00:00:00Z"


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "data/synthetic_markets.json").read_text())
        self.policy = json.loads((ROOT / "data/policy.json").read_text())

    def run_case(self):
        return evaluate(self.data, self.policy, AS_OF)

    def test_four_different_management_decisions(self):
        cases = self.run_case()["markets"]
        self.assertEqual({m["market"]: m["recommendation"] for m in cases},
                         {"TR": "SCALE", "UK": "ADAPT", "SA": "HOLD", "DE": "RETIRE"})

    def test_no_scale_with_missing_clearance_even_if_value_positive(self):
        self.data["markets"][0]["approvals"].pop("privacy")
        m = self.run_case()["markets"][0]
        self.assertGreater(m["metrics"]["modeled_net_capacity_value_usd"], 0)
        self.assertEqual(m["recommendation"], "HOLD")

    def test_scope_and_expiry_must_both_match(self):
        for change in ({"expires_at": AS_OF}, {"market": "UK"},
                       {"product_version": "old"}, {"issued_at": "2026-12-01T00:00:00Z"}):
            with self.subTest(change=change):
                data = copy.deepcopy(self.data)
                data["markets"][0]["approvals"]["legal"].update(change)
                self.assertEqual(evaluate(data, self.policy, AS_OF)["markets"][0]["recommendation"], "HOLD")

    def test_zero_attempts_does_not_create_success_or_divide_by_zero(self):
        self.data["markets"][0]["events"] = []
        m = self.run_case()["markets"][0]
        self.assertEqual(m["recommendation"], "HOLD")
        self.assertIsNone(m["metrics"]["acceptance"])
        self.assertIsNone(m["metrics"]["cost_per_accepted_output_usd"])

    def test_rejected_attempt_retains_effort_and_has_no_baseline_credit(self):
        before = self.run_case()["markets"][0]["metrics"]["net_capacity_hours"]
        self.data["markets"][0]["events"][0]["accepted"] = False
        after = self.run_case()["markets"][0]["metrics"]["net_capacity_hours"]
        self.assertAlmostEqual(before - after, 45/60, places=3)

    def test_repeated_user_activity_does_not_inflate_adoption(self):
        baseline = self.run_case()["markets"][0]["metrics"]["adoption"]
        extra = copy.deepcopy(self.data["markets"][0]["events"][0])
        extra["event_id"] = "TR-extra-attempt"
        self.data["markets"][0]["events"].append(extra)
        self.assertEqual(self.run_case()["markets"][0]["metrics"]["adoption"], baseline)

    def test_duplicate_events_are_rejected_instead_of_double_counted(self):
        self.data["markets"][0]["events"].append(copy.deepcopy(self.data["markets"][0]["events"][0]))
        with self.assertRaisesRegex(ValueError, "globally unique"):
            self.run_case()

    def test_attempt_from_user_outside_cohort_is_rejected(self):
        self.data["markets"][0]["events"][0]["user_id"] = "unknown"
        with self.assertRaisesRegex(ValueError, "outside eligible cohort"):
            self.run_case()

    def test_accepted_output_requires_real_review_record(self):
        self.data["markets"][0]["events"][0]["human_reviewed"] = False
        with self.assertRaisesRegex(ValueError, "require human review"):
            self.run_case()

    def test_input_window_and_event_dates_cannot_be_future_or_stale(self):
        with self.assertRaisesRegex(ValueError, "stale"):
            evaluate(self.data, self.policy, "2027-01-01T00:00:00Z")
        with self.assertRaisesRegex(ValueError, "at or before"):
            evaluate(self.data, self.policy, "2026-11-28T00:00:00Z")
        self.data["markets"][0]["events"][0]["occurred_at"] = self.data["window_end"]
        with self.assertRaisesRegex(ValueError, "outside the observation"):
            self.run_case()

    def test_timezone_offsets_produce_same_metrics(self):
        a = self.run_case()["markets"]
        b = evaluate(self.data, self.policy, "2026-11-29T03:00:00+03:00")["markets"]
        self.assertEqual(a, b)

    def test_negative_or_nonfinite_effort_is_rejected(self):
        for value in (-1, float("nan"), float("inf"), True):
            with self.subTest(value=value):
                self.data["markets"][0]["events"][0]["review_minutes"] = value
                with self.assertRaises(ValueError):
                    self.run_case()

    def test_large_cost_increase_changes_recommendation_without_changing_usage(self):
        before = self.run_case()["markets"][0]
        self.policy["cost_assumptions_usd"]["output_per_million"] = 100_000
        after = self.run_case()["markets"][0]
        self.assertEqual(after["metrics"]["adoption"], before["metrics"]["adoption"])
        self.assertEqual(after["recommendation"], "ADAPT")

    def test_hashes_change_when_source_or_policy_changes(self):
        before = self.run_case()
        self.policy["thresholds"]["adoption"] = 0.61
        after = self.run_case()
        self.assertNotEqual(before["policy_sha256"], after["policy_sha256"])
        self.assertEqual(before["dataset_sha256"], after["dataset_sha256"])

    def test_single_negative_window_does_not_trigger_retirement(self):
        self.data["markets"][3]["negative_value_windows"] = 1
        self.assertEqual(self.run_case()["markets"][3]["recommendation"], "ADAPT")

    def test_dashboard_escapes_source_text(self):
        self.data["markets"][0]["business_owner"] = "<script>alert('x')</script>"
        page = dashboard(self.run_case())
        self.assertNotIn("<script>alert", page)
        self.assertIn("&lt;script&gt;", page)

    def test_reproducible_output(self):
        self.assertEqual(self.run_case(), self.run_case())

    def test_real_data_is_outside_demo_scope(self):
        self.data["synthetic"] = False
        with self.assertRaisesRegex(ValueError, "synthetic"):
            self.run_case()


if __name__ == "__main__":
    unittest.main()
