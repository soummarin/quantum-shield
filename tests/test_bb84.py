"""BB84: transmission, basis reconciliation, sifting, parameter estimation."""
import unittest

import numpy as np

from src.bb84 import BB84Config, run_bb84, sift_keys
from src.eavesdropping import InterceptResendEve
from src.quantum_channel import ChannelNoise


class TestSifting(unittest.TestCase):
    def test_sift_keys_hand_example(self):
        mask, a, b, bases = sift_keys([0, 1, 1, 0, 1], [0, 0, 1, 1, 0], [0, 1, 1, 0, 0], [0, 1, 1, 1, 1])
        np.testing.assert_array_equal(mask, [True, False, True, False, True])
        np.testing.assert_array_equal(a, [0, 1, 1])
        np.testing.assert_array_equal(b, [0, 1, 1])
        np.testing.assert_array_equal(bases, [0, 1, 0])


class TestIdealBB84(unittest.TestCase):
    def test_ideal_run_has_zero_qber_and_consistent_keys(self):
        for seed, n in [(0, 500), (1, 5000), (2, 20000)]:
            r = run_bb84(n_qubits=n, seed=seed)
            self.assertEqual(r.qber_sifted, 0.0)
            np.testing.assert_array_equal(r.alice_sifted_key, r.bob_sifted_key)
            self.assertEqual(len(r.alice_sifted_key), r.n_sifted)
            self.assertTrue(np.all(r.alice_bases[r.sift_mask] == r.bob_bases[r.sift_mask]))
            np.testing.assert_array_equal(r.alice_sifted_key, r.alice_bits[r.sift_mask])
            self.assertEqual(r.security.sample_errors, 0)
            self.assertFalse(r.aborted)

    def test_sifting_efficiency_is_one_half_statistically(self):
        n = 40_000
        r = run_bb84(n_qubits=n, seed=3)
        self.assertLess(abs(r.sifting_efficiency - 0.5), 5 * np.sqrt(0.25 / n))
        self.assertLess(r.n_sifted, r.n_sent)

    def test_raw_agreement_about_three_quarters(self):
        # matched bases agree always (1/2), mismatched bases agree with prob 1/2 -> 3/4 overall
        n = 40_000
        r = run_bb84(n_qubits=n, seed=4)
        self.assertLess(abs(r.raw_agreement_rate - 0.75), 5 * np.sqrt(0.75 * 0.25 / n))
        self.assertEqual(r.key_agreement_rate, 1.0)

    def test_bits_and_bases_are_uniform(self):
        r = run_bb84(n_qubits=40_000, seed=5)
        for arr in (r.alice_bits, r.alice_bases, r.bob_bases):
            self.assertLess(abs(arr.mean() - 0.5), 5 * 0.5 / np.sqrt(40_000))

    def test_reproducibility(self):
        a, b, c = run_bb84(n_qubits=3000, seed=11), run_bb84(n_qubits=3000, seed=11), run_bb84(n_qubits=3000, seed=12)
        np.testing.assert_array_equal(a.bob_bits, b.bob_bits)
        self.assertFalse(np.array_equal(a.alice_bits, c.alice_bits))

    def test_parameter_estimation_sizes(self):
        r = run_bb84(n_qubits=10_000, seed=6, sample_fraction=0.25)
        self.assertEqual(r.security.n_sample, round(0.25 * r.n_sifted))
        self.assertEqual(len(r.alice_remaining_key), r.n_sifted - r.security.n_sample)
        self.assertEqual(len(np.unique(r.sample_idx)), len(r.sample_idx))

    def test_no_final_secret_key_is_claimed(self):
        r = run_bb84(n_qubits=100, seed=7)
        names = " ".join(dir(r)).lower()
        for forbidden in ("final_key", "secret_key", "secure_key"):
            self.assertNotIn(forbidden, names)

    def test_config_validation(self):
        with self.assertRaises(ValueError):
            BB84Config(n_qubits=0)
        with self.assertRaises(ValueError):
            BB84Config(engine="gpu")
        with self.assertRaises(ValueError):
            run_bb84(n_qubits=100, sample_fraction=1.5)


class TestEngineEquivalence(unittest.TestCase):
    """The batched engine must reproduce the explicit one-Circuit-per-qubit engine trajectory by trajectory."""

    def test_bit_for_bit_identical(self):
        noise = ChannelNoise(depolarizing=0.1, bit_flip=0.05, readout_01=0.03, readout_10=0.06)
        for kw in [{}, {"eve": InterceptResendEve(1.0)}, {"eve": InterceptResendEve(0.5), "noise": noise},
                   {"eve": InterceptResendEve(1.0, "z")}, {"noise": noise}]:
            a = run_bb84(n_qubits=1000, seed=21, engine="batched", **kw)
            b = run_bb84(n_qubits=1000, seed=21, engine="circuit", **kw)
            np.testing.assert_array_equal(a.bob_bits, b.bob_bits)
            self.assertEqual(a.qber_sifted, b.qber_sifted)


if __name__ == "__main__":
    unittest.main()
