"""Channel-noise models: Pauli algebra, trajectory vs density-matrix agreement, QBER effects."""
import unittest

import numpy as np

from src import quantum_states as qs
from src import theory
from src.bb84 import run_bb84
from src.quantum_channel import ChannelNoise


def tol(p, n):
    return 5 * np.sqrt(max(p * (1 - p), 1e-4) / n)


class TestPauliChannels(unittest.TestCase):
    def test_probability_vectors(self):
        np.testing.assert_allclose(ChannelNoise().pauli_probabilities(), [1, 0, 0, 0])
        np.testing.assert_allclose(ChannelNoise(bit_flip=0.2).pauli_probabilities(), [0.8, 0.2, 0, 0])
        np.testing.assert_allclose(ChannelNoise(phase_flip=0.3).pauli_probabilities(), [0.7, 0, 0.3, 0])
        np.testing.assert_allclose(ChannelNoise(depolarizing=0.4).pauli_probabilities(), [0.7, 0.1, 0.1, 0.1])
        for nz in (ChannelNoise(bit_flip=.1, phase_flip=.2, depolarizing=.3),):
            p = nz.pauli_probabilities()
            self.assertAlmostEqual(p.sum(), 1.0)
            self.assertTrue(np.all(p >= 0))
            self.assertGreater(p[3], 0)           # X then Z composes to a Y component

    def test_kraus_completeness_and_depolarizing_form(self):
        nz = ChannelNoise(bit_flip=.1, phase_flip=.2, depolarizing=.3)
        np.testing.assert_allclose(sum(k.conj().T @ k for k in nz.kraus_operators()), qs.I2, atol=1e-12)
        lam = 0.35
        rho = qs.density_matrix(qs.KET_PLUS)
        out = ChannelNoise(depolarizing=lam).apply_to_density_matrix(rho)
        np.testing.assert_allclose(out, (1 - lam) * rho + lam * qs.I2 / 2, atol=1e-12)   # (1-l) rho + l I/2

    def test_sampled_trajectories_reproduce_the_channel(self):
        nz = ChannelNoise(bit_flip=0.1, phase_flip=0.15, depolarizing=0.2)
        psi = qs.ry(1.1) @ qs.KET_0
        n = 120_000
        codes = nz.sample_pauli_codes(np.random.default_rng(1).random(n))
        rho = np.zeros((2, 2), dtype=complex)
        for c in range(4):
            P = qs.PAULI_BY_CODE[c]
            v = P @ psi
            rho += (codes == c).sum() / n * np.outer(v, v.conj())
        np.testing.assert_allclose(rho, nz.apply_to_density_matrix(qs.density_matrix(psi)), atol=0.01)

    def test_validation(self):
        with self.assertRaises(ValueError):
            ChannelNoise(bit_flip=-0.1)
        with self.assertRaises(ValueError):
            ChannelNoise(depolarizing=1.5)
        self.assertTrue(ChannelNoise().is_noiseless)
        self.assertFalse(ChannelNoise(readout_01=0.01).is_noiseless)


class TestNoiseInBB84(unittest.TestCase):
    N = 100_000

    def test_noise_free_baseline_is_zero(self):
        self.assertEqual(run_bb84(n_qubits=20_000, seed=1, noise=ChannelNoise()).qber_sifted, 0.0)

    def test_bit_flip_only_hits_z_basis(self):
        r = run_bb84(n_qubits=self.N, seed=2, noise=ChannelNoise(bit_flip=0.2))
        self.assertLess(abs(r.qber_z - 0.2), tol(0.2, r.n_z))
        self.assertEqual(r.qber_x, 0.0)                         # |+>,|-> are X eigenstates

    def test_phase_flip_only_hits_x_basis(self):
        r = run_bb84(n_qubits=self.N, seed=3, noise=ChannelNoise(phase_flip=0.2))
        self.assertEqual(r.qber_z, 0.0)
        self.assertLess(abs(r.qber_x - 0.2), tol(0.2, r.n_x))

    def test_depolarizing_is_symmetric_and_matches_theory(self):
        nz = ChannelNoise(depolarizing=0.3)
        r = run_bb84(n_qubits=self.N, seed=4, noise=nz)
        self.assertLess(abs(r.qber_sifted - 0.15), tol(0.15, r.n_sifted))   # QBER = lambda/2
        self.assertLess(abs(r.qber_z - r.qber_x), 4 * tol(0.15, r.n_x))

    def test_readout_errors_symmetric_and_asymmetric(self):
        r = run_bb84(n_qubits=self.N, seed=5, noise=ChannelNoise.with_symmetric_readout(0.07))
        self.assertLess(abs(r.qber_sifted - 0.07), tol(0.07, r.n_sifted))
        nz = ChannelNoise(readout_01=0.02, readout_10=0.10)
        r = run_bb84(n_qubits=self.N, seed=6, noise=nz)
        self.assertLess(abs(r.qber_sifted - 0.06), tol(0.06, r.n_sifted))     # average of the two flip rates

    def test_simulation_matches_analytic_model_for_mixed_noise(self):
        nz = ChannelNoise(bit_flip=0.05, phase_flip=0.1, depolarizing=0.1, readout_01=0.02, readout_10=0.04)
        r = run_bb84(n_qubits=self.N, seed=7, noise=nz)
        e = theory.bb84_expected_qber(nz)
        self.assertLess(abs(r.qber_sifted - e), tol(e, r.n_sifted))
        eZ, eX = theory.bb84_expected_qber_by_basis(nz)
        self.assertLess(abs(r.qber_z - eZ), tol(eZ, r.n_z))
        self.assertLess(abs(r.qber_x - eX), tol(eX, r.n_x))

    def test_noise_leaves_sifting_efficiency_unchanged(self):
        r = run_bb84(n_qubits=40_000, seed=8, noise=ChannelNoise(depolarizing=0.5, bit_flip=0.3))
        self.assertLess(abs(r.sifting_efficiency - 0.5), 5 * np.sqrt(0.25 / 40_000))

    def test_fidelity_matches_exact_kraus_value(self):
        for nz in (ChannelNoise(depolarizing=0.2), ChannelNoise(bit_flip=0.2), ChannelNoise(phase_flip=0.1, depolarizing=0.1)):
            exact = np.mean([nz.exact_fidelity(s) for s in qs.bb84_states().values()])
            r = run_bb84(n_qubits=self.N, seed=9, noise=nz, track_fidelity=True)
            self.assertLess(abs(r.mean_fidelity - exact), 0.005)
        self.assertAlmostEqual(ChannelNoise(depolarizing=0.2).exact_fidelity(qs.KET_0), 0.9)

    def test_error_is_monotone_in_noise_strength(self):
        q = [run_bb84(n_qubits=30_000, seed=10, noise=ChannelNoise(depolarizing=l)).qber_sifted for l in (0, .1, .2, .3, .4)]
        self.assertTrue(all(q[i] < q[i + 1] for i in range(len(q) - 1)))


if __name__ == "__main__":
    unittest.main()
