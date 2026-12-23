import unittest

from subnet_sentinel.core import analyze, cosine, gini, hhi, normalize_weights
from subnet_sentinel.demo import demo_snapshot
from subnet_sentinel.sim import run_epoch, softmax, stress_test


class TestMetrics(unittest.TestCase):
    def test_hhi_bounds(self):
        self.assertAlmostEqual(hhi([1, 1, 1, 1]), 0.25)
        self.assertAlmostEqual(hhi([10, 0, 0]), 1.0)
        self.assertEqual(hhi([]), 0.0)

    def test_gini(self):
        self.assertAlmostEqual(gini([1, 1, 1]), 0.0)
        self.assertGreater(gini([0, 0, 10]), 0.6)

    def test_cosine_identical_and_orthogonal(self):
        self.assertAlmostEqual(cosine({1: 0.5, 2: 0.5}, {1: 0.5, 2: 0.5}), 1.0)
        self.assertAlmostEqual(cosine({1: 1.0}, {2: 1.0}), 0.0)

    def test_normalize(self):
        w = normalize_weights({"0": {"5": 2, "7": 2}})
        self.assertAlmostEqual(sum(w[0].values()), 1.0)


class TestAnalyze(unittest.TestCase):
    def test_demo_detects_planted_anomalies(self):
        report = analyze(demo_snapshot())
        kinds = {f.kind for f in report.findings}
        self.assertIn("weight_copying", kinds)
        self.assertIn("inactive_validator", kinds)
        self.assertIn("emission_without_incentive", kinds)
        self.assertTrue(0 <= report.health_score <= 100)

    def test_clean_snapshot_no_critical(self):
        snap = {"netuid": 1, "block": 1, "neurons": [
            {"uid": i, "stake": 100, "incentive": 0.03, "emission": 10,
             "validator_permit": i < 2, "active": True} for i in range(16)],
            "weights": {"0": {"5": 1.0}, "1": {"6": 1.0}}}
        report = analyze(snap)
        self.assertFalse([f for f in report.findings if f.severity == "critical"])


class TestSim(unittest.TestCase):
    def test_softmax_sums_to_one(self):
        self.assertAlmostEqual(sum(softmax([0.1, 0.5, 0.9], 0.5)), 1.0)

    def test_epoch_incentive_sums_to_one(self):
        out = run_epoch([[0.9, 0.1], [0.8, 0.2]], [1000, 1000])
        self.assertAlmostEqual(sum(out["incentive"]), 1.0)
        self.assertGreater(out["incentive"][0], out["incentive"][1])

    def test_stress_test_shape(self):
        result = stress_test()
        for key in ("sybil_target_gain_pct", "collusion_boosted_gain_pct", "verdict"):
            self.assertIn(key, result)


if __name__ == "__main__":
    unittest.main()
