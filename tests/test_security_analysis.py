"""Statistics, hypothesis tests, entropy bounds, abort rules."""
import unittest

import numpy as np

from src import security_analysis as sa


class TestQBERAndIntervals(unittest.TestCase):
    def test_qber(self):
        self.assertEqual(sa.qber([0, 1, 1, 0], [0, 1, 0, 0]), 0.25)
        self.assertTrue(np.isnan(sa.qber([], [])))
        with self.assertRaises(ValueError):
            sa.qber([0, 1], [0])

    def test_clopper_pearson_known_values(self):
        lo, hi = sa.clopper_pearson_interval(0, 10, 0.95)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 1 - 0.025 ** (1 / 10), places=9)      # closed form for k = 0
        lo, hi = sa.clopper_pearson_interval(10, 10, 0.95)
        self.assertEqual(hi, 1.0)
        lo, hi = sa.clopper_pearson_interval(50, 100, 0.95)
        self.assertTrue(lo < 0.5 < hi)
        self.assertAlmostEqual(lo, 0.3983, places=3)                      # standard reference value
        self.assertAlmostEqual(hi, 0.6017, places=3)

    def test_wilson_known_value_and_containment(self):
        lo, hi = sa.wilson_interval(50, 100, 0.95)
        self.assertAlmostEqual(lo, 0.4038, places=3)
        self.assertAlmostEqual(hi, 0.5962, places=3)
        self.assertTrue(np.isnan(sa.wilson_interval(0, 0)[0]))

    def test_interval_coverage_is_nominal(self):
        rng = np.random.default_rng(0)
        n, p, reps = 400, 0.1, 4000
        k = rng.binomial(n, p, reps)
        for method, floor in (("clopper-pearson", 0.95), ("wilson", 0.93)):
            hit = np.mean([sa.confidence_interval(int(x), n, 0.95, method)[0] <= p <= sa.confidence_interval(int(x), n, 0.95, method)[1] for x in k])
            self.assertGreaterEqual(hit, floor - 0.01, msg=method)
            self.assertLessEqual(hit, 0.99)

    def test_intervals_shrink_with_sample_size(self):
        w = [np.diff(sa.clopper_pearson_interval(int(0.1 * n), n))[0] for n in (100, 1000, 10000)]
        self.assertTrue(w[0] > w[1] > w[2])


class TestHypothesisTests(unittest.TestCase):
    def test_binomial_excess(self):
        self.assertAlmostEqual(sa.binomial_excess_test(0, 100, 0.05)["p_value"], 1.0)
        self.assertTrue(sa.binomial_excess_test(250, 1000, 0.05)["reject"])
        self.assertFalse(sa.binomial_excess_test(50, 1000, 0.05)["reject"])

    def test_false_positive_rate_is_controlled(self):
        rng = np.random.default_rng(1)
        k = rng.binomial(2000, 0.05, 3000)
        rate = np.mean([sa.binomial_excess_test(int(x), 2000, 0.05, 0.05)["reject"] for x in k])
        self.assertLessEqual(rate, 0.06)           # exact test is conservative

    def test_two_proportion_test(self):
        self.assertFalse(sa.two_proportion_z_test(100, 1000, 102, 1000)["reject"])
        self.assertTrue(sa.two_proportion_z_test(200, 1000, 20, 1000)["reject"])
        self.assertEqual(sa.two_proportion_z_test(0, 100, 0, 100)["p_value"], 1.0)


class TestInformationBounds(unittest.TestCase):
    def test_binary_entropy(self):
        self.assertAlmostEqual(float(sa.binary_entropy(0.5)), 1.0)
        self.assertEqual(float(sa.binary_entropy(0.0)), 0.0)
        self.assertEqual(float(sa.binary_entropy(1.0)), 0.0)
        self.assertAlmostEqual(float(sa.binary_entropy(0.11)), 0.4999, places=3)

    def test_tolerable_qber_and_key_fraction(self):
        t = sa.tolerable_qber()
        self.assertAlmostEqual(t, 0.1100, places=3)                          # the well-known ~11 % figure
        self.assertAlmostEqual(sa.asymptotic_key_fraction(t), 0.0, places=6)
        self.assertEqual(sa.asymptotic_key_fraction(0.2), 0.0)
        self.assertEqual(sa.asymptotic_key_fraction(0.0), 1.0)
        self.assertGreater(sa.asymptotic_key_fraction(0.02), sa.asymptotic_key_fraction(0.05))
        self.assertLess(sa.tolerable_qber(1.2), t)                          # worse error correction -> lower tolerance


class TestDecisionsAndEstimation(unittest.TestCase):
    def test_threshold_decision(self):
        self.assertFalse(sa.threshold_decision(0.05, 0.11).abort)
        self.assertTrue(sa.threshold_decision(0.25, 0.11).abort)
        self.assertTrue(sa.threshold_decision(float("nan")).abort)
        self.assertTrue(sa.threshold_decision(0.08, 0.11, ci_upper=0.13, conservative=True).abort)

    def test_parameter_estimation_split(self):
        rng = np.random.default_rng(2)
        a = rng.integers(0, 2, 1000)
        b = a.copy(); b[:100] ^= 1
        idx, errs, a_rem, b_rem = sa.parameter_estimation_split(a, b, 0.3, rng)
        self.assertEqual(len(idx), 300)
        self.assertEqual(len(a_rem), 700)
        self.assertEqual(errs, int(np.sum(a[idx] != b[idx])))
        self.assertEqual(int(np.sum(a_rem != b_rem)) + errs, 100)           # all 100 errors accounted for
        with self.assertRaises(ValueError):
            sa.parameter_estimation_split(a, b, 1.0, rng)

    def test_analyze_report(self):
        rep = sa.analyze(10_000, 5000, 1000, 250, threshold=0.11, baseline=0.02)
        self.assertAlmostEqual(rep.qber_estimate, 0.25)
        self.assertTrue(rep.abort)
        self.assertTrue(rep.reject_baseline)
        self.assertEqual(rep.asymptotic_key_fraction, 0.0)
        self.assertTrue(rep.ci_low < 0.25 < rep.ci_high)
        ok = sa.analyze(10_000, 5000, 1000, 10, threshold=0.11)
        self.assertFalse(ok.abort)
        self.assertGreater(ok.asymptotic_key_fraction, ok.asymptotic_key_fraction_conservative)   # conservative < point estimate


if __name__ == "__main__":
    unittest.main()
