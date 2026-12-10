"""Independent verification of theory.py and of the simulator against exact density-matrix references.

``tests/reference_models.py`` imports nothing from ``src``; agreement here therefore cannot come from a bug that is
shared between the simulator and ``src/theory.py``.
"""
import unittest

import numpy as np
from scipy import stats

from src import quantum_states as qs
from src import security_analysis as sa
from src import theory
from src.b92 import run_b92
from src.bb84 import run_bb84
from src.e91 import run_e91
from src.eavesdropping import InterceptResendEve
from src.quantum_channel import ChannelNoise
from tests import reference_models as ref

NOISE_GRID = [dict(), dict(bf=0.2), dict(pf=0.15), dict(dep=0.3), dict(r01=0.02, r10=0.08),
              dict(bf=0.1, pf=0.1, dep=0.2, r01=0.03, r10=0.05)]


def to_noise(kw):
    return ChannelNoise(bit_flip=kw.get("bf", 0.0), phase_flip=kw.get("pf", 0.0), depolarizing=kw.get("dep", 0.0),
                        readout_01=kw.get("r01", 0.0), readout_10=kw.get("r10", 0.0))


class TestReferenceModelItself(unittest.TestCase):
    """Pin the reference model to hand-derived values so that it is a trustworthy judge."""

    def test_bb84_hand_values(self):
        r = ref.bb84_exact(f=1.0)
        for key, val in (("qber", 0.25), ("qber_z", 0.25), ("qber_x", 0.25), ("fidelity", 0.75), ("eve_error", 0.25)):
            self.assertAlmostEqual(r[key], val, places=12)
        r = ref.bb84_exact(bf=0.2)
        self.assertAlmostEqual(r["qber_z"], 0.2); self.assertAlmostEqual(r["qber_x"], 0.0); self.assertAlmostEqual(r["fidelity"], 0.9)
        r = ref.bb84_exact(dep=0.2)
        self.assertAlmostEqual(r["qber"], 0.1); self.assertAlmostEqual(r["fidelity"], 0.9)
        a = ref.bb84_exact(f=0.4, dep=0.1, r01=0.02, r10=0.06)["qber"]
        e = lambda x, y: x + y - 2 * x * y
        self.assertAlmostEqual(a, e(e(0.1, 0.05), 0.04))

    def test_b92_and_e91_hand_values(self):
        self.assertAlmostEqual(ref.b92_exact(0)["sifting_efficiency"], 0.25)
        self.assertAlmostEqual(ref.b92_exact(1)["sifting_efficiency"], 3 / 8)
        self.assertAlmostEqual(ref.b92_exact(1)["qber"], 1 / 3)
        self.assertAlmostEqual(ref.e91_exact()["S"], 2 * np.sqrt(2), places=12)
        self.assertAlmostEqual(ref.e91_exact(f=1)["S"], np.sqrt(2), places=12)
        self.assertAlmostEqual(ref.e91_exact(dep=0.2)["S"], 2 * np.sqrt(2) * 0.8, places=12)
        self.assertAlmostEqual(ref.e91_exact(f=1)["key_qber"], 0.25, places=12)


class TestTheoryModuleMatchesReference(unittest.TestCase):
    def test_bb84_expectations(self):
        for kw in NOISE_GRID:
            for f in (0.0, 0.3, 1.0):
                r = ref.bb84_exact(f=f, **kw)
                nz = to_noise(kw)
                self.assertAlmostEqual(theory.bb84_expected_qber(nz, f), r["qber"], places=12, msg=(kw, f))
                zx = theory.bb84_expected_qber_by_basis(nz, f)
                self.assertAlmostEqual(zx[0], r["qber_z"], places=12)
                self.assertAlmostEqual(zx[1], r["qber_x"], places=12)

    def test_fidelity_expectation(self):
        for f in (0.0, 0.25, 1.0):
            self.assertAlmostEqual(theory.intercept_resend_fidelity(f), ref.bb84_exact(f=f)["fidelity"], places=12)

    def test_b92_enumeration(self):
        for f in (0.0, 0.25, 0.5, 1.0):
            a, b = theory.b92_expected(f), ref.b92_exact(f)
            self.assertAlmostEqual(a["sifting_efficiency"], b["sifting_efficiency"], places=12)
            if f > 0:
                self.assertAlmostEqual(a["qber"], b["qber"], places=12)

    def test_e91_chsh_formula(self):
        for lam in (0.0, 0.1, 0.293, 0.5):
            for f in (0.0, 0.5, 1.0):
                self.assertAlmostEqual(theory.e91_expected_chsh(lam, f), ref.e91_exact(dep=lam, f=f)["S"], places=12, msg=(lam, f))

    def test_composite_pauli_channel_equals_sequential_channels(self):
        """src's convolution-on-the-Pauli-group composite must equal applying the three channels one after another."""
        rng = np.random.default_rng(0)
        for _ in range(6):
            v = rng.normal(size=2) + 1j * rng.normal(size=2); v /= np.linalg.norm(v)
            rho = np.outer(v, v.conj())
            for kw in (dict(bf=0.1, pf=0.2, dep=0.3), dict(bf=0.35, pf=0.0, dep=0.5), dict(bf=0.05, pf=0.4, dep=0.0)):
                got = to_noise(kw).apply_to_density_matrix(rho)
                np.testing.assert_allclose(got, ref.noise_chain(rho, **{"bf": kw["bf"], "pf": kw["pf"], "dep": kw["dep"]}), atol=1e-12)


class TestSimulationMatchesReference(unittest.TestCase):
    """The simulator must agree with the independent exact model within statistical error (5 sigma)."""

    N = 120_000

    def test_bb84(self):
        configs = [(0.0, {}), (1.0, {}), (0.5, dict(dep=0.1)), (0.0, dict(bf=0.2)), (0.0, dict(pf=0.2)),
                   (0.3, dict(bf=0.1, pf=0.1, dep=0.2, r01=0.03, r10=0.05))]
        for i, (f, kw) in enumerate(configs):
            eve = InterceptResendEve(f) if f > 0 else None
            r = run_bb84(n_qubits=self.N, seed=100 + i, eve=eve, noise=to_noise(kw), track_fidelity=True)
            exact = ref.bb84_exact(f=f, **kw)
            for key, n, sim in (("qber", r.n_sifted, r.qber_sifted), ("qber_z", r.n_z, r.qber_z), ("qber_x", r.n_x, r.qber_x)):
                se = np.sqrt(max(exact[key] * (1 - exact[key]), 1e-6) / n)
                self.assertLess(abs(sim - exact[key]), 5 * se + 1e-12, msg=f"config {i} {key}: {sim} vs {exact[key]}")
            self.assertLess(abs(r.mean_fidelity - exact["fidelity"]), 5 * 0.5 / np.sqrt(self.N), msg=f"config {i} fidelity")
            if f == 1.0:
                se = np.sqrt(0.25 * 0.75 / r.n_sifted)
                self.assertLess(abs(r.eve_error_rate - exact["eve_error"]), 5 * se)

    def test_b92(self):
        for i, (f, kw) in enumerate([(0.0, {}), (1.0, {}), (0.5, dict(dep=0.1)), (0.0, dict(r01=0.02, r10=0.08))]):
            r = run_b92(n_qubits=self.N, seed=200 + i, eve=InterceptResendEve(f) if f > 0 else None, noise=to_noise(kw))
            exact = ref.b92_exact(f=f, **kw)
            se_eff = np.sqrt(exact["sifting_efficiency"] * (1 - exact["sifting_efficiency"]) / self.N)
            self.assertLess(abs(r.sifting_efficiency - exact["sifting_efficiency"]), 5 * se_eff, msg=f"B92 config {i} efficiency")
            se_q = np.sqrt(max(exact["qber"] * (1 - exact["qber"]), 1e-6) / max(r.n_sifted, 1))
            self.assertLess(abs(r.qber_sifted - exact["qber"]), 5 * se_q + 1e-12, msg=f"B92 config {i} qber")

    def test_e91(self):
        n = 90_000
        for i, (lam, f) in enumerate([(0.0, 0.0), (0.2, 0.0), (0.0, 1.0), (0.1, 0.5)]):
            r = run_e91(n_pairs=n, seed=300 + i, noise=ChannelNoise(depolarizing=lam), eve=InterceptResendEve(f) if f > 0 else None)
            exact = ref.e91_exact(dep=lam, f=f)
            self.assertLess(abs(r.chsh_S - exact["S"]), 5 * r.chsh_stderr, msg=f"E91 config {i}: S {r.chsh_S} vs {exact['S']}")
            se_k = np.sqrt(max(exact["key_qber"] * (1 - exact["key_qber"]), 1e-6) / max(r.key_length, 1))
            self.assertLess(abs(r.key_qber - exact["key_qber"]), 5 * se_k + 1e-12)
            for a in range(3):
                for b in range(3):
                    se = np.sqrt(max(1 - exact["E"][a, b] ** 2, 1e-6) / r.counts[a, b])
                    self.assertLess(abs(r.correlators[a, b] - exact["E"][a, b]), 5 * se + 1e-12, msg=f"E91 correlator ({a},{b}) config {i}")


class TestE91StandardErrorCalibration(unittest.TestCase):
    """The CHSH standard error reported by run_e91 must match the empirical spread of S, and S must be unbiased."""

    def test_reported_stderr_matches_empirical_spread(self):
        for label, kw in (("ideal", {}), ("eve", dict(eve=InterceptResendEve(1.0)))):
            rs = [run_e91(n_pairs=20_000, rng=np.random.default_rng(np.random.SeedSequence([55, k])), **kw) for k in range(120)]
            S = np.array([r.chsh_S for r in rs]); se = np.array([r.chsh_stderr for r in rs])
            exact = ref.e91_exact(f=1.0 if kw else 0.0)["S"]
            self.assertAlmostEqual(S.std(ddof=1) / se.mean(), 1.0, delta=0.2, msg=label)          # ~ +/- 7 % sampling error expected
            self.assertLess(abs(S.mean() - exact), 5 * S.std(ddof=1) / np.sqrt(len(S)), msg=label)  # unbiased


class TestConfidenceIntervalImplementation(unittest.TestCase):
    def test_clopper_pearson_equals_scipy_exact_method(self):
        for n in (1, 2, 5, 20, 100, 1000):
            for k in sorted({0, 1, n // 3, n // 2, n - 1, n}):
                if not 0 <= k <= n:
                    continue
                for conf in (0.9, 0.95, 0.99):
                    mine = sa.clopper_pearson_interval(k, n, conf)
                    theirs = stats.binomtest(k, n).proportion_ci(confidence_level=conf, method="exact")
                    self.assertAlmostEqual(mine[0], theirs.low, places=9, msg=(k, n, conf))
                    self.assertAlmostEqual(mine[1], theirs.high, places=9, msg=(k, n, conf))

    def test_exact_coverage_is_at_least_nominal(self):
        """Clopper-Pearson is guaranteed to cover >= 95 % for every n and q; verify the *implementation* by exact summation."""
        for n in (10, 25, 50, 100, 200, 400):
            iv = [sa.clopper_pearson_interval(k, n, 0.95) for k in range(n + 1)]
            for q in (0.01, 0.05, 0.1, 0.25, 0.5):
                cover = sum(stats.binom.pmf(k, n, q) for k, (lo, hi) in enumerate(iv) if lo <= q <= hi)
                self.assertGreaterEqual(cover, 0.95 - 1e-9, msg=f"n={n}, q={q}: exact coverage {cover}")


if __name__ == "__main__":
    unittest.main()
