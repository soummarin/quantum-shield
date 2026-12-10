"""Tests of the coverage-validation machinery (src/validation.py)."""
import unittest
import tempfile
from pathlib import Path

import numpy as np
from scipy import stats

from src import security_analysis as sa
from src import validation as V
from src.experiments import ResultsPaths


class TestExactCoverage(unittest.TestCase):
    def test_vectorised_formula_equals_the_scalar_implementation(self):
        """exact_cp_coverage re-derives the intervals in vectorised form; it must agree with sa.clopper_pearson_interval."""
        for n in (5, 30, 120):
            for q in (0.05, 0.25, 0.5):
                brute = sum(stats.binom.pmf(k, n, q) for k in range(n + 1)
                            if sa.clopper_pearson_interval(k, n, 0.95)[0] <= q <= sa.clopper_pearson_interval(k, n, 0.95)[1])
                self.assertAlmostEqual(V.exact_cp_coverage(n, q), brute, places=10, msg=(n, q))

    def test_nominal_coverage_is_guaranteed(self):
        for n in (1, 2, 3, 10, 50, 300, 2000):
            for q in (0.001, 0.05, 0.25, 0.5, 0.9):
                self.assertGreaterEqual(V.exact_cp_coverage(n, q), 0.95 - 1e-9, msg=(n, q))

    def test_coverage_is_not_wildly_conservative_for_large_n(self):
        self.assertLess(V.exact_cp_coverage(10_000, 0.25), 0.96)
        self.assertTrue(np.isnan(V.exact_cp_coverage(0, 0.1)))

    def test_cell_coverage_mixture(self):
        for N, q in ((200, 0.05), (10_000, 0.25)):
            c = V.expected_coverage_for_cell(N, q)
            self.assertTrue(0.95 <= c < 1.0, msg=(N, q, c))
        # a mixture over sample sizes cannot be outside the range of the component coverages
        comp = [V.exact_cp_coverage(m, 0.25) for m in range(960, 1041)]
        self.assertTrue(min(comp) - 1e-9 <= V.expected_coverage_for_cell(10_000, 0.25) <= max(comp) + 1e-9)


class TestMinimumCoverageProbability(unittest.TestCase):
    def test_limits(self):
        self.assertEqual(V.prob_min_coverage_at_most([1.0] * 8, 200, 0.9, n_sims=2000), 0.0)
        self.assertEqual(V.prob_min_coverage_at_most([0.5] * 4, 200, 1.0, n_sims=2000), 1.0)

    def test_more_cells_make_a_low_minimum_more_likely(self):
        few = V.prob_min_coverage_at_most([0.955] * 2, 200, 0.93, n_sims=40_000, seed=1)
        many = V.prob_min_coverage_at_most([0.955] * 16, 200, 0.93, n_sims=40_000, seed=1)
        self.assertLess(few, many)

    def test_reported_case_is_unremarkable(self):
        """16 informative cells, 200 runs each, exact coverage ~0.95-0.96: a minimum <= 0.93 is a common outcome."""
        p = V.prob_min_coverage_at_most([0.9540] * 16, 200, 0.93, n_sims=40_000, seed=2)
        self.assertGreater(p, 0.25)


class TestSupplementaryExperiment(unittest.TestCase):
    def test_small_run_executes_and_is_calibrated(self):
        with tempfile.TemporaryDirectory() as d:
            paths = ResultsPaths(Path(d)).ensure()
            cells, disp, runs = V.experiment_f2_coverage_validation(sizes=(200, 2000), runs_small=300, runs_large=100, large_from=10**9,
                                                                    paths=paths)
            self.assertEqual(len(cells), 4)
            self.assertTrue(((cells.exact_coverage >= 0.95) & (cells.exact_coverage <= 1)).all())
            self.assertTrue((cells.z_vs_exact.abs() < 4.5).all())
            self.assertTrue((paths.tables / "table_F2_coverage_validation.csv").exists())
            self.assertTrue((paths.logs / "experiment_F2_coverage_validation.json").exists())
            self.assertAlmostEqual(float(np.average(disp.var_z, weights=disp.runs)), 1.0, delta=0.15)


if __name__ == "__main__":
    unittest.main()
