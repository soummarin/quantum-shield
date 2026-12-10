"""Quantum states, gates, simulator and circuit-executor tests."""
import unittest

import numpy as np

from src import quantum_states as qs
from src.circuit_builder import (Circuit, bb84_alice_circuit, bb84_transmission_circuit, bell_pair_circuit,
                                 bob_measure_circuit, e91_circuit, run_circuit, statevector)
from src.simulator import BatchStateVector


class TestStatesAndGates(unittest.TestCase):
    def test_basis_states_normalised_and_orthogonal(self):
        for ket in (qs.KET_0, qs.KET_1, qs.KET_PLUS, qs.KET_MINUS):
            self.assertTrue(qs.is_normalized(ket))
        self.assertAlmostEqual(abs(np.vdot(qs.KET_0, qs.KET_1)), 0.0)
        self.assertAlmostEqual(abs(np.vdot(qs.KET_PLUS, qs.KET_MINUS)), 0.0)
        self.assertAlmostEqual(qs.fidelity(qs.KET_0, qs.KET_PLUS), 0.5)   # non-orthogonal across bases

    def test_gates_are_unitary_and_satisfy_identities(self):
        for U in (qs.X, qs.Y, qs.Z, qs.H, qs.S_GATE, qs.CNOT, qs.ry(0.7)):
            self.assertTrue(qs.is_unitary(U))
        np.testing.assert_allclose(qs.H @ qs.H, qs.I2, atol=1e-12)
        np.testing.assert_allclose(qs.H @ qs.Z @ qs.H, qs.X, atol=1e-12)     # H Z H = X
        np.testing.assert_allclose(qs.X @ qs.Z, -qs.Z @ qs.X, atol=1e-12)    # anticommute
        np.testing.assert_allclose(qs.Y, 1j * qs.X @ qs.Z, atol=1e-12)

    def test_hadamard_basis_encoding(self):
        np.testing.assert_allclose(qs.basis_state(0, qs.X_BASIS), qs.KET_PLUS, atol=1e-12)
        np.testing.assert_allclose(qs.basis_state(1, qs.X_BASIS), qs.KET_MINUS, atol=1e-12)
        np.testing.assert_allclose(qs.basis_state(1, qs.Z_BASIS), qs.KET_1, atol=1e-12)
        self.assertEqual(len(qs.bb84_states()), 4)

    def test_measurement_probabilities_all_basis_combinations(self):
        for (bit, a_basis), ket in qs.bb84_states().items():
            for b_basis in (0, 1):
                p = qs.measurement_probabilities(ket, b_basis)
                if a_basis == b_basis:           # deterministic
                    self.assertAlmostEqual(p[bit], 1.0)
                else:                            # unbiased
                    np.testing.assert_allclose(p, [0.5, 0.5], atol=1e-12)

    def test_bloch_vectors(self):
        np.testing.assert_allclose(qs.bloch_vector(qs.KET_0), [0, 0, 1], atol=1e-12)
        np.testing.assert_allclose(qs.bloch_vector(qs.KET_PLUS), [1, 0, 0], atol=1e-12)
        np.testing.assert_allclose(qs.bloch_vector(qs.ry(0.9) @ qs.KET_0), [np.sin(0.9), 0, np.cos(0.9)], atol=1e-12)

    def test_no_cloning(self):
        self.assertAlmostEqual(qs.cnot_copier_fidelity(qs.KET_0), 1.0)
        self.assertAlmostEqual(qs.cnot_copier_fidelity(qs.KET_1), 1.0)
        self.assertAlmostEqual(qs.cnot_copier_fidelity(qs.KET_PLUS), 0.5)    # CNOT "copier" fails on |+>
        c, c2 = qs.cloning_overlap_constraint(qs.KET_0, qs.KET_PLUS)
        self.assertNotAlmostEqual(c, c2)                                      # c != c^2 -> cannot clone both
        c, c2 = qs.cloning_overlap_constraint(qs.KET_0, qs.KET_1)
        self.assertAlmostEqual(c, c2)

    def test_pauli_channel_kraus_is_trace_preserving(self):
        K = qs.pauli_channel_kraus([0.7, 0.1, 0.15, 0.05])
        np.testing.assert_allclose(sum(k.conj().T @ k for k in K), qs.I2, atol=1e-12)


class TestSimulator(unittest.TestCase):
    def test_initial_state_and_gates(self):
        reg = BatchStateVector(5, 1)
        np.testing.assert_allclose(reg.amplitudes(), np.tile([1, 0], (5, 1)))
        reg.apply_gate(qs.H, 0)
        np.testing.assert_allclose(reg.amplitudes(), np.tile(qs.KET_PLUS, (5, 1)), atol=1e-12)

    def test_masked_and_per_sample_gates(self):
        reg = BatchStateVector(4, 1)
        reg.apply_gate(qs.X, 0, np.array([True, False, True, False]))
        np.testing.assert_allclose(np.abs(reg.amplitudes()[:, 1]), [1, 0, 1, 0])
        reg = BatchStateVector(2, 1)
        reg.apply_gate(np.array([qs.X, qs.H]), 0)                      # different unitary per register
        np.testing.assert_allclose(reg.amplitudes()[0], qs.KET_1, atol=1e-12)
        np.testing.assert_allclose(reg.amplitudes()[1], qs.KET_PLUS, atol=1e-12)

    def test_born_rule_statistics(self):
        n = 100_000
        reg = BatchStateVector(n, 1)
        reg.apply_gate(qs.ry(2 * np.arcsin(np.sqrt(0.3))), 0)         # P(1) = 0.3
        out = reg.measure(0, np.random.default_rng(1).random(n))
        self.assertLess(abs(out.mean() - 0.3), 5 * np.sqrt(0.3 * 0.7 / n))

    def test_measurement_collapses_and_is_repeatable(self):
        n = 2000
        reg = BatchStateVector(n, 1)
        reg.apply_gate(qs.H, 0)
        rng = np.random.default_rng(2)
        first = reg.measure(0, rng.random(n))
        second = reg.measure(0, rng.random(n))
        np.testing.assert_array_equal(first, second)                  # collapse -> same outcome
        np.testing.assert_allclose(reg.norms(), 1.0, atol=1e-12)

    def test_mask_measurement_leaves_others_untouched(self):
        reg = BatchStateVector(3, 1)
        reg.apply_gate(qs.H, 0)
        mask = np.array([True, False, True])
        reg.measure(0, np.full(3, 0.5), mask)
        np.testing.assert_allclose(reg.amplitudes()[1], qs.KET_PLUS, atol=1e-12)

    def test_bell_state_and_correlations(self):
        reg = BatchStateVector(1, 2)
        reg.apply_gate(qs.H, 0)
        reg.apply_cnot(0, 1)
        np.testing.assert_allclose(reg.amplitudes()[0], qs.bell_state(), atol=1e-12)
        n = 20_000
        reg = BatchStateVector(n, 2)
        reg.apply_gate(qs.H, 0); reg.apply_cnot(0, 1)
        rng = np.random.default_rng(3)
        a, b = reg.measure(0, rng.random(n)), reg.measure(1, rng.random(n))
        np.testing.assert_array_equal(a, b)                           # perfectly correlated
        self.assertLess(abs(a.mean() - 0.5), 5 * 0.5 / np.sqrt(n))

    def test_validation(self):
        with self.assertRaises(ValueError):
            BatchStateVector(0, 1)
        with self.assertRaises(ValueError):
            BatchStateVector(2, 2).apply_cnot(0, 0)


class TestCircuits(unittest.TestCase):
    def test_alice_circuits_prepare_bb84_states(self):
        for (bit, basis), ket in qs.bb84_states().items():
            sv = statevector(bb84_alice_circuit(bit, basis))
            self.assertAlmostEqual(qs.fidelity(sv, ket), 1.0)

    def test_batched_equals_circuit_executor_amplitudes(self):
        for (bit, basis), ket in qs.bb84_states().items():
            reg = BatchStateVector(1, 1)
            if bit: reg.apply_gate(qs.X, 0)
            if basis: reg.apply_gate(qs.H, 0)
            np.testing.assert_allclose(reg.amplitudes()[0], statevector(bb84_alice_circuit(bit, basis)), atol=1e-12)

    def test_bob_measurement_matches_basis_rules(self):
        rng = np.random.default_rng(4)
        for bit in (0, 1):
            for basis in (0, 1):
                circ = bb84_transmission_circuit(bit, basis, basis)    # matched bases
                self.assertTrue(np.all(run_circuit(circ, 200, rng).memory[:, 0] == bit))
        circ = bb84_transmission_circuit(0, 0, 1)                      # mismatched bases -> unbiased
        m = run_circuit(circ, 20_000, rng).memory[:, 0].mean()
        self.assertLess(abs(m - 0.5), 5 * 0.5 / np.sqrt(20_000))

    def test_circuit_validation_and_introspection(self):
        c = Circuit(1, 1).h(0).measure(0, 0)
        self.assertEqual(c.count_ops(), {"h": 1, "measure": 1})
        self.assertEqual(c.size(), 2)
        with self.assertRaises(IndexError):
            Circuit(1, 1).x(3)
        with self.assertRaises(IndexError):
            Circuit(1, 1).measure(0, 2)
        with self.assertRaises(ValueError):
            statevector(c)

    def test_counts_use_qiskit_bit_order_and_bell_statistics(self):
        res = run_circuit(Circuit(2, 2).x(0).measure(0, 0).measure(1, 1), 10)    # q0=1, q1=0 -> c0=1, c1=0
        self.assertEqual(res.counts, {"01": 10})
        np.testing.assert_allclose(statevector(bell_pair_circuit()), qs.bell_state(), atol=1e-12)
        res = run_circuit(e91_circuit(0.0, 0.0), 4000, np.random.default_rng(5))
        self.assertEqual(set(res.counts) - {"00", "11"}, set())                  # perfectly correlated


if __name__ == "__main__":
    unittest.main()
