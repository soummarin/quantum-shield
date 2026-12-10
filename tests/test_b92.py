"""B92: non-orthogonal states, conclusive-result sifting, attack and noise behaviour."""
import unittest

import numpy as np

from src import quantum_states as qs
from src import theory
from src.b92 import B92Config, b92_sift, run_b92
from src.circuit_builder import b92_alice_circuit, b92_transmission_circuit, run_circuit, statevector
from src.eavesdropping import InterceptResendEve
from src.quantum_channel import ChannelNoise


def tol(p, n):
    return 5 * np.sqrt(max(p * (1 - p), 1e-4) / n)


class TestB92(unittest.TestCase):
    N = 100_000

    def test_states_are_nonorthogonal(self):
        s0, s1 = statevector(b92_alice_circuit(0)), statevector(b92_alice_circuit(1))
        self.assertAlmostEqual(qs.fidelity(s0, qs.KET_0), 1.0)
        self.assertAlmostEqual(qs.fidelity(s1, qs.KET_PLUS), 1.0)
        self.assertAlmostEqual(qs.fidelity(s0, s1), 0.5)

    def test_impossible_outcomes_never_occur(self):
        rng = np.random.default_rng(1)
        # |0> measured in Z can never give 1; |+> measured in X can never give 1 (|-> is orthogonal to |+>)
        self.assertEqual(run_circuit(b92_transmission_circuit(0, 0), 2000, rng).memory[:, 0].sum(), 0)
        self.assertEqual(run_circuit(b92_transmission_circuit(1, 1), 2000, rng).memory[:, 0].sum(), 0)
        # the other two combinations give outcome 1 half the time -> conclusive
        for bit, basis in ((1, 0), (0, 1)):
            m = run_circuit(b92_transmission_circuit(bit, basis), 20_000, rng).memory[:, 0].mean()
            self.assertLess(abs(m - 0.5), 5 * 0.5 / np.sqrt(20_000))

    def test_sift_rule_on_hand_example(self):
        mask, a, b = b92_sift([0, 1, 1, 0], [0, 0, 1, 1], [0, 1, 0, 1])
        np.testing.assert_array_equal(mask, [False, True, False, True])
        np.testing.assert_array_equal(a, [1, 0])
        np.testing.assert_array_equal(b, [1, 0])          # Z-basis click -> bit 1; X-basis click -> bit 0

    def test_ideal_b92_is_error_free_with_quarter_efficiency(self):
        r = run_b92(n_qubits=self.N, seed=2)
        self.assertEqual(r.qber_sifted, 0.0)
        self.assertLess(abs(r.sifting_efficiency - 0.25), tol(0.25, self.N))
        np.testing.assert_array_equal(r.alice_sifted_key, r.bob_sifted_key)
        self.assertEqual(r.n_sifted, int(r.conclusive_mask.sum()))

    def test_b92_is_less_efficient_than_bb84_sifting(self):
        from src.bb84 import run_bb84
        self.assertLess(run_b92(n_qubits=40_000, seed=3).sifting_efficiency,
                        run_bb84(n_qubits=40_000, seed=3).sifting_efficiency)

    def test_intercept_resend_matches_exact_enumeration(self):
        for f in (0.5, 1.0):
            r = run_b92(n_qubits=self.N, seed=4, eve=InterceptResendEve(f))
            th = theory.b92_expected(f)
            self.assertLess(abs(r.sifting_efficiency - th["sifting_efficiency"]), tol(th["sifting_efficiency"], self.N))
            self.assertLess(abs(r.qber_sifted - th["qber"]), tol(th["qber"], r.n_sifted))
        self.assertAlmostEqual(theory.b92_expected(1.0)["qber"], 1 / 3)

    def test_noise_induces_errors(self):
        r = run_b92(n_qubits=self.N, seed=5, noise=ChannelNoise(depolarizing=0.2))
        self.assertGreater(r.qber_sifted, 0.05)

    def test_engines_identical(self):
        kw = dict(eve=InterceptResendEve(0.6), noise=ChannelNoise(depolarizing=0.1))
        a = run_b92(n_qubits=800, seed=6, **kw)
        b = run_b92(n_qubits=800, seed=6, engine="circuit", **kw)
        np.testing.assert_array_equal(a.bob_outcomes, b.bob_outcomes)

    def test_no_final_key_claimed(self):
        self.assertNotIn("final_key", " ".join(dir(run_b92(n_qubits=100, seed=1))).lower())


if __name__ == "__main__":
    unittest.main()
