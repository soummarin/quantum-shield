"""E91-style simulation: Bell correlations, CHSH violation, effect of Eve and noise."""
import unittest

import numpy as np

from src import theory
from src.e91 import ALICE_ANGLES, BOB_ANGLES, run_e91
from src.eavesdropping import InterceptResendEve
from src.quantum_channel import ChannelNoise


class TestE91(unittest.TestCase):
    N = 60_000

    def test_ideal_chsh_violation_near_tsirelson_bound(self):
        S = [run_e91(n_pairs=self.N, seed=s).chsh_S for s in range(8)]
        self.assertAlmostEqual(np.mean(S), 2 * np.sqrt(2), delta=0.04)
        self.assertGreater(np.mean(S), 2.0)

    def test_correlators_follow_cos_of_angle_difference(self):
        r = run_e91(n_pairs=self.N, seed=1)
        for i, a in enumerate(ALICE_ANGLES):
            for j, b in enumerate(BOB_ANGLES):
                se = np.sqrt(max(1 - np.cos(a - b) ** 2, 1e-4) / r.counts[i, j])
                self.assertAlmostEqual(r.correlators[i, j], np.cos(a - b), delta=5 * se + 1e-9)

    def test_key_pairs_are_perfectly_correlated_when_ideal(self):
        r = run_e91(n_pairs=self.N, seed=2)
        self.assertEqual(r.key_qber, 0.0)
        self.assertAlmostEqual(r.key_fraction, 2 / 9, delta=0.01)

    def test_eve_destroys_the_violation(self):
        S = [run_e91(n_pairs=self.N, seed=s, eve=InterceptResendEve(1.0)).chsh_S for s in range(5)]
        self.assertAlmostEqual(np.mean(S), theory.e91_expected_chsh(0, 1.0), delta=0.05)     # ~ sqrt(2)
        self.assertLess(np.mean(S), 2.0)
        r = run_e91(n_pairs=self.N, seed=3, eve=InterceptResendEve(1.0))
        self.assertGreater(r.key_qber, 0.2)

    def test_depolarizing_noise_scales_chsh(self):
        nz = ChannelNoise(depolarizing=0.2)
        S = [run_e91(n_pairs=self.N, seed=s, noise=nz).chsh_S for s in range(8)]
        self.assertAlmostEqual(np.mean(S), theory.e91_expected_chsh(0.2), delta=0.04)

    def test_enough_noise_removes_violation(self):
        r = run_e91(n_pairs=self.N, seed=4, noise=ChannelNoise(depolarizing=0.4))
        self.assertFalse(r.violates_bell_inequality)

    def test_reproducible(self):
        self.assertEqual(run_e91(n_pairs=5000, seed=9).chsh_S, run_e91(n_pairs=5000, seed=9).chsh_S)


if __name__ == "__main__":
    unittest.main()
