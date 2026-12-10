"""Intercept-resend attack: the ~25 % QBER must emerge from the simulation."""
import unittest

import numpy as np

from src import theory
from src.bb84 import run_bb84
from src.eavesdropping import InterceptResendEve
from src.quantum_channel import ChannelNoise


def tol(p, n_sifted):
    return 5 * np.sqrt(p * (1 - p) / n_sifted)


class TestInterceptResend(unittest.TestCase):
    N = 80_000

    def test_full_attack_gives_about_25_percent(self):
        r = run_bb84(n_qubits=self.N, seed=1, eve=InterceptResendEve(1.0))
        self.assertLess(abs(r.qber_sifted - 0.25), tol(0.25, r.n_sifted))
        # symmetric in both bases
        self.assertLess(abs(r.qber_z - 0.25), tol(0.25, r.n_z))
        self.assertLess(abs(r.qber_x - 0.25), tol(0.25, r.n_x))

    def test_partial_attack_scales_with_probability(self):
        for f in (0.2, 0.5, 0.8):
            r = run_bb84(n_qubits=self.N, seed=2, eve=InterceptResendEve(f))
            self.assertLess(abs(r.qber_sifted - f / 4), tol(f / 4, r.n_sifted), msg=f"f={f}")

    def test_qber_correlates_linearly_with_attack_intensity(self):
        fs = np.linspace(0, 1, 11)
        q = [np.mean([run_bb84(n_qubits=20_000, seed=s, eve=InterceptResendEve(f)).qber_sifted for s in range(3)]) for f in fs]
        r = np.corrcoef(fs, q)[0, 1]
        slope = np.polyfit(fs, q, 1)[0]
        self.assertGreater(r, 0.99)
        self.assertLess(abs(slope - 0.25), 0.02)

    def test_no_attack_and_zero_probability_attack_are_identical(self):
        a = run_bb84(n_qubits=5000, seed=3)
        b = run_bb84(n_qubits=5000, seed=3, eve=InterceptResendEve(0.0))
        np.testing.assert_array_equal(a.bob_bits, b.bob_bits)

    def test_attacked_fraction_matches_probability(self):
        r = run_bb84(n_qubits=40_000, seed=4, eve=InterceptResendEve(0.3))
        self.assertLess(abs(r.eve_record.attacked.mean() - 0.3), 5 * np.sqrt(0.3 * 0.7 / 40_000))

    def test_eve_learns_75_percent_of_attacked_sifted_bits(self):
        r = run_bb84(n_qubits=self.N, seed=5, eve=InterceptResendEve(1.0))
        self.assertLess(abs(r.eve_error_rate - 0.25), tol(0.25, r.n_sifted))

    def test_state_fidelity_under_attack(self):
        r = run_bb84(n_qubits=self.N, seed=6, eve=InterceptResendEve(1.0), track_fidelity=True)
        self.assertLess(abs(r.mean_fidelity - theory.intercept_resend_fidelity(1.0)), 0.01)
        r0 = run_bb84(n_qubits=1000, seed=6, track_fidelity=True)
        self.assertAlmostEqual(r0.mean_fidelity, 1.0, places=9)

    def test_fixed_basis_strategies(self):
        rz = run_bb84(n_qubits=self.N, seed=7, eve=InterceptResendEve(1.0, "z"))
        self.assertEqual(rz.qber_z, 0.0)                                    # Z-basis states untouched by Z measurement
        self.assertLess(abs(rz.qber_x - 0.5), tol(0.5, rz.n_x))             # X-basis states fully randomised
        rx = run_bb84(n_qubits=self.N, seed=7, eve=InterceptResendEve(1.0, "x"))
        self.assertEqual(rx.qber_x, 0.0)
        self.assertLess(abs(rx.qber_z - 0.5), tol(0.5, rx.n_z))
        self.assertLess(abs(rz.qber_sifted - 0.25), tol(0.25, rz.n_sifted))

    def test_eve_does_not_change_alice_data_or_sifting(self):
        a, b = run_bb84(n_qubits=4000, seed=8), run_bb84(n_qubits=4000, seed=8, eve=InterceptResendEve(1.0))
        np.testing.assert_array_equal(a.alice_bits, b.alice_bits)
        np.testing.assert_array_equal(a.sift_mask, b.sift_mask)

    def test_attack_and_noise_errors_combine(self):
        noise = ChannelNoise(depolarizing=0.1)
        r = run_bb84(n_qubits=self.N, seed=9, eve=InterceptResendEve(0.6), noise=noise)
        expected = theory.bb84_expected_qber(noise, 0.6)
        self.assertLess(abs(r.qber_sifted - expected), tol(expected, r.n_sifted))

    def test_validation(self):
        with self.assertRaises(ValueError):
            InterceptResendEve(1.2)
        with self.assertRaises(ValueError):
            InterceptResendEve(0.5, "diagonal")


if __name__ == "__main__":
    unittest.main()
