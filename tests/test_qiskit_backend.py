"""Qiskit / Aer backend tests.

Most tests are SKIPPED when Qiskit and Qiskit Aer are not installed (as in the sandbox where this project was built) - a skipped
test is *not* a passed test.  The comprehensive cross-validation lives in ``tools/validate_qiskit.py``.  The last class always runs
and pins the honesty guarantees (the backend declares itself unverified; the harness refuses to write a report without Qiskit).
"""
import subprocess
import sys
import unittest
from pathlib import Path

import numpy as np

from src import qiskit_backend as qb
from src.circuit_builder import (Circuit, bb84_alice_circuit, bb84_transmission_circuit, bell_pair_circuit, e91_circuit,
                                 statevector)
from src.quantum_channel import ChannelNoise
from tests import reference_models as ref

ROOT = Path(__file__).resolve().parents[1]
HAVE_QISKIT = qb.qiskit_available()


def z_ok(k, n, p, zmax=4.5):
    if p < 1e-9 or p > 1 - 1e-9:
        return k == (n if p > 0.5 else 0)
    return abs(k / n - p) <= zmax * np.sqrt(p * (1 - p) / n)


@unittest.skipUnless(HAVE_QISKIT, "Qiskit / Qiskit Aer not installed")
class TestAerAgreesWithIndependentReference(unittest.TestCase):
    def test_conversion_preserves_structure(self):
        for c in (bb84_transmission_circuit(1, 1, 0, error_code=3), bell_pair_circuit(), e91_circuit(0.3, 0.9)):
            qc = c.to_qiskit()
            self.assertEqual((qc.num_qubits, qc.num_clbits, dict(qc.count_ops())), (c.n_qubits, c.n_clbits, c.count_ops()))

    def test_statevectors_match_after_endianness_conversion(self):
        from qiskit.quantum_info import Statevector
        rng = np.random.default_rng(0)
        for _ in range(30):
            c = Circuit(2, 0)
            for _ in range(10):
                g, q = rng.choice(["h", "x", "y", "z", "s", "ry", "cx"]), int(rng.integers(0, 2))
                c.cx(q, 1 - q) if g == "cx" else (c.ry(float(rng.uniform(0, 6)), q) if g == "ry" else getattr(c, g)(q))
            a = Statevector.from_instruction(c.to_qiskit()).data
            b = statevector(c).reshape(2, 2).T.reshape(-1)          # big-endian -> little-endian for 2 qubits
            self.assertAlmostEqual(abs(np.vdot(a, b)) ** 2, 1.0, places=10)

    def test_ideal_bb84_frequencies(self):
        shots = 40_000
        for bit in (0, 1):
            for a in (0, 1):
                for b in (0, 1):
                    k = qb.run_on_aer(bb84_transmission_circuit(bit, a, b), shots, seed=1).get("1", 0)
                    self.assertTrue(z_ok(k, shots, ref.bb84_outcome_prob(bit, a, b)), msg=(bit, a, b, k))

    def test_exported_noise_model_matches_exact_reference(self):
        shots = 40_000
        cases = {"bf": dict(bf=0.2), "dep": dict(dep=0.3), "composite": dict(bf=0.1, pf=0.1, dep=0.2, r01=0.03, r10=0.05)}
        for name, kw in cases.items():
            noise = ChannelNoise(bit_flip=kw.get("bf", 0), phase_flip=kw.get("pf", 0), depolarizing=kw.get("dep", 0),
                                 readout_01=kw.get("r01", 0), readout_10=kw.get("r10", 0))
            for bit in (0, 1):
                for a in (0, 1):
                    for b in (0, 1):
                        k = qb.run_on_aer(bb84_transmission_circuit(bit, a, b), shots, seed=2, noise=noise).get("1", 0)
                        self.assertTrue(z_ok(k, shots, ref.bb84_outcome_prob(bit, a, b, **kw)), msg=(name, bit, a, b, k / shots))

    def test_explicit_mode_session_matches_exact_qber(self):
        s = qb.run_bb84_session_on_aer(1500, ChannelNoise(depolarizing=0.2), 0.5, seed=3, noise_mode="explicit")
        exact = ref.bb84_exact(f=0.5, dep=0.2)
        self.assertTrue(z_ok(s["errors"], s["n_sifted"], exact["qber"]))

    def test_same_seed_same_counts(self):
        c = bb84_transmission_circuit(0, 0, 1)
        self.assertEqual(qb.run_on_aer(c, 4000, seed=9), qb.run_on_aer(c, 4000, seed=9))


class TestBackendHonesty(unittest.TestCase):
    """Always runs."""

    def test_backend_declares_itself_unverified(self):
        self.assertIn("UNVERIFIED", qb.BACKEND_STATUS)
        self.assertIn("UNVERIFIED", qb.__doc__)

    def test_availability_flags(self):
        self.assertIsInstance(qb.qiskit_available(), bool)
        self.assertEqual(set(qb.qiskit_versions()), {"qiskit", "qiskit_aer"})

    @unittest.skipIf(HAVE_QISKIT, "only meaningful when Qiskit is absent")
    def test_harness_refuses_to_report_without_qiskit(self):
        out = ROOT / "results" / "qiskit_validation"
        before = out.exists()
        r = subprocess.run([sys.executable, "tools/validate_qiskit.py", "--quick"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("UNAVAILABLE", r.stderr)
        self.assertEqual(out.exists(), before)                     # nothing was written

    @unittest.skipIf(HAVE_QISKIT, "only meaningful when Qiskit is absent")
    def test_backend_calls_fail_loudly_without_qiskit(self):
        with self.assertRaises(ImportError):
            qb.run_on_aer(bb84_transmission_circuit(0, 0, 0), 10)

    def test_no_aer_validation_report_is_shipped_unless_it_was_generated_with_qiskit(self):
        rep = ROOT / "results" / "qiskit_validation" / "qiskit_validation_report.json"
        if rep.exists():
            import json
            versions = json.loads(rep.read_text())["meta"]["versions"]
            self.assertNotEqual(versions["qiskit"], "not installed")
            self.assertFalse(any("STUB" in str(v) for v in versions.values()))


if __name__ == "__main__":
    unittest.main()
