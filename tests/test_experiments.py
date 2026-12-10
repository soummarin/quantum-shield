"""Experiment infrastructure: reproducibility, saved tables/logs, and figure smoke tests."""
import json
import tempfile
import unittest
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import numpy as np
import pandas as pd

from src import experiments as exp
from src import visualization as viz
from src.bb84 import run_bb84
from src.circuit_builder import Circuit


class TestInfrastructure(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.paths = exp.ResultsPaths(Path(self.tmp.name)).ensure()

    def tearDown(self):
        self.tmp.cleanup()

    def test_run_rng_is_deterministic_and_independent(self):
        a, b = exp.run_rng(1, 2, 3).random(5), exp.run_rng(1, 2, 3).random(5)
        np.testing.assert_array_equal(a, b)
        self.assertFalse(np.array_equal(a, exp.run_rng(1, 2, 4).random(5)))
        self.assertFalse(np.array_equal(a, exp.run_rng(1, 3, 3).random(5)))
        self.assertFalse(np.array_equal(a, exp.run_rng(2, 2, 3).random(5)))

    def test_markdown_table_and_saving(self):
        df = pd.DataFrame({"a": [1, 2], "b": [0.12345678, 2.5]})
        md = exp.df_to_markdown(df)
        self.assertIn("| a | b |", md)
        self.assertIn("0.1235", md)
        out = exp.save_table(df, "t", self.paths)
        self.assertTrue(out.exists() and (self.paths.tables / "t.md").exists())
        pd.testing.assert_frame_equal(pd.read_csv(out), df)

    def test_environment_info_reports_missing_qiskit_honestly(self):
        info = exp.environment_info()
        for key in ("python", "numpy", "pandas", "qiskit", "qiskit_aer"):
            self.assertIn(key, info)


class TestExperimentsSmall(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.paths = exp.ResultsPaths(Path(self.tmp.name)).ensure()

    def tearDown(self):
        self.tmp.cleanup()

    def test_experiment_a_saves_outputs_and_log(self):
        runs, summary = exp.experiment_a_ideal(sizes=(500, 2000), n_runs=3, paths=self.paths)
        self.assertEqual(float(runs.qber_sifted.max()), 0.0)
        self.assertEqual(len(runs), 6)
        log = json.loads((self.paths.logs / "experiment_A_ideal_bb84.json").read_text())
        self.assertEqual(log["configuration"]["n_runs"], 3)
        self.assertIn("environment", log)
        self.assertTrue((self.paths.tables / "table_A_ideal_bb84.csv").exists())

    def test_experiments_are_reproducible(self):
        a, _ = exp.experiment_a_ideal(sizes=(800,), n_runs=4, paths=self.paths, save=False)
        b, _ = exp.experiment_a_ideal(sizes=(800,), n_runs=4, paths=self.paths, save=False)
        c, _ = exp.experiment_a_ideal(sizes=(800,), n_runs=4, master_seed=1, paths=self.paths, save=False)
        pd.testing.assert_frame_equal(a.drop(columns="runtime_s"), b.drop(columns="runtime_s"))
        self.assertFalse(np.array_equal(a.n_sifted.values, c.n_sifted.values))

    def test_experiment_b_emerges_from_simulation(self):
        runs, summary, corr = exp.experiment_b_intercept_resend(probs=(0.0, 0.5, 1.0), n_qubits=20_000, n_runs=3, paths=self.paths)
        q = summary.set_index("attack_probability").qber_mean
        self.assertEqual(q[0.0], 0.0)
        self.assertAlmostEqual(q[1.0], 0.25, delta=0.02)
        self.assertAlmostEqual(q[0.5], 0.125, delta=0.02)
        self.assertGreater(corr.pearson_r[0], 0.99)

    def test_experiment_c_columns_and_fidelity(self):
        runs, summary = exp.experiment_c_noise(levels=(0.0, 0.2), n_qubits=10_000, n_runs=2, paths=self.paths, save=False)
        self.assertEqual(set(summary.noise_type), {"bit_flip", "phase_flip", "depolarizing", "readout"})
        d = summary[(summary.noise_type == "depolarizing") & (summary.noise_level == 0.2)].iloc[0]
        self.assertAlmostEqual(d.fidelity_mean, d.fidelity_exact, delta=0.01)
        self.assertAlmostEqual(d.qber_mean, 0.1, delta=0.02)

    def test_experiment_d_small(self):
        out = exp.experiment_d_attack_vs_noise(paths=self.paths, n_qubits=4000, grid_attack=(0, 1), grid_noise=(0, 0.1), grid_runs=2,
                                                scenario_runs=3, power_attack=(0, 0.3), power_sizes=(3000,), power_runs=6,
                                                miscal_noise=(0.1,), sym_runs=6, roc_runs=10, roc_attack=(0.3,))
        for key in ("grid", "scenarios", "power", "miscalibration", "symmetry", "roc", "auc"):
            self.assertIn(key, out)
        sc = out["scenarios"].set_index("scenario")
        self.assertEqual(sc.loc["No attack, ideal channel", "qber_mean"], 0.0)
        self.assertTrue((self.paths.logs / "experiment_D_attack_vs_noise.json").exists())

    def test_experiment_e_efficiency(self):
        runs, summary = exp.experiment_e_protocol_comparison(n_qubits=20_000, n_runs=2, paths=self.paths, save=False)
        ideal = summary[summary.scenario == "Ideal"].set_index("protocol")
        self.assertAlmostEqual(ideal.loc["BB84", "sifting_efficiency"], 0.5, delta=0.02)
        self.assertAlmostEqual(ideal.loc["B92", "sifting_efficiency"], 0.25, delta=0.02)

    def test_experiment_f_and_g(self):
        runs, summary = exp.experiment_f_finite_sample(sizes=(200, 2000), n_runs=8, paths=self.paths, save=False)
        self.assertTrue(((summary.coverage >= 0) & (summary.coverage <= 1)).all())
        runs, g = exp.experiment_g_e91(n_pairs=8000, n_runs=2, noise_levels=(0, 0.2), attack_levels=(0, 1), paths=self.paths, save=False)
        self.assertGreater(g[(g.sweep == "depolarizing") & (g.level == 0)].S_mean.iloc[0], 2.5)
        self.assertLess(g[(g.sweep == "intercept_resend") & (g.level == 1)].S_mean.iloc[0], 2.0)


class TestFigures(unittest.TestCase):
    """Every figure function must run on real (small) experiment output."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.paths = exp.ResultsPaths(Path(cls.tmp.name)).ensure()
        P = cls.paths
        cls.a = exp.experiment_a_ideal(sizes=(1000, 10_000), n_runs=3, paths=P, save=False)
        cls.b = exp.experiment_b_intercept_resend(probs=(0.0, 0.5, 1.0), n_qubits=4000, n_runs=3, paths=P, save=False)
        cls.c = exp.experiment_c_noise(levels=(0.0, 0.1, 0.2), n_qubits=3000, n_runs=2, paths=P, save=False)
        cls.d = exp.experiment_d_attack_vs_noise(paths=P, save=False, n_qubits=3000, grid_attack=(0, 0.5, 1), grid_noise=(0, 0.1), grid_runs=2,
                                                  scenario_runs=2, power_attack=(0, 0.3), power_sizes=(2000,), power_runs=5,
                                                  miscal_noise=(0.1,), sym_runs=5, roc_runs=8, roc_attack=(0.3,))
        cls.e = exp.experiment_e_protocol_comparison(n_qubits=2000, n_runs=2, paths=P, save=False)
        cls.f = exp.experiment_f_finite_sample(sizes=(200, 1000), n_runs=4, paths=P, save=False)
        cls.g = exp.experiment_g_e91(n_pairs=3000, n_runs=2, noise_levels=(0, 0.3), attack_levels=(0, 1), paths=P, save=False)

    @classmethod
    def tearDownClass(cls):
        import matplotlib.pyplot as plt
        plt.close("all")
        cls.tmp.cleanup()

    def _save(self, fig, name):
        out = viz.save_figure(fig, name, self.paths)
        self.assertTrue(out.exists() and out.stat().st_size > 5000)

    def test_structural_figures(self):
        self._save(viz.plot_protocol_workflow(), "f1")
        self._save(viz.plot_circuit_gallery(), "f2")
        self._save(viz.plot_basis_reconciliation(run_bb84(n_qubits=200, seed=1), 24), "f3")

    def test_data_figures(self):
        runs_a, sum_a = self.a
        self._save(viz.plot_sifting_lengths(run_bb84(n_qubits=10_000, seed=1), runs_a), "f4")
        self._save(viz.plot_qber_ideal(runs_a, sum_a), "f5")
        runs_b, sum_b, corr = self.b
        self._save(viz.plot_qber_attack_hist(runs_b), "f6")
        self._save(viz.plot_qber_vs_attack(runs_b, sum_b, corr), "f7")
        self._save(viz.plot_qber_vs_noise(self.c[1]), "f8")
        self._save(viz.plot_attack_vs_noise(self.d["grid"], self.d["scenarios"]), "f9")
        self._save(viz.plot_protocol_comparison(self.e[1]), "f10")
        self._save(viz.plot_finite_sample(self.f[1], self.f[0]), "f11")
        self._save(viz.plot_robustness(self.d), "f12")
        self._save(viz.plot_e91(self.g[1]), "f13")

    def test_circuit_drawer_handles_all_ops(self):
        c = Circuit(2, 2).h(0).x(1).y(0).z(1).s(0).id(1).ry(np.pi / 3, 0).cx(0, 1).barrier().measure(0, 0).measure(1, 1)
        ax = viz.draw_circuit(c, title="all gates")
        self.assertIsNotNone(ax)
        self.assertEqual(viz._fmt_angle(-np.pi / 4), "-π/4")
        self.assertEqual(viz._fmt_angle(np.pi / 2), "π/2")


if __name__ == "__main__":
    unittest.main()
