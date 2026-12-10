#!/usr/bin/env python3
"""Supplementary validation of the Experiment-F confidence intervals (see src/validation.py).

Writes results/tables/table_F2_*.csv, results/experiment_logs/experiment_F2_coverage_validation.json and
results/figures/fig14_coverage_validation.png.  Does not modify any Experiment A-G output.  Takes about 3 minutes.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import matplotlib
matplotlib.use("Agg")
import numpy as np
import pandas as pd

from src import validation as V
from src import visualization as viz
from src.experiments import default_paths, save_table

if __name__ == "__main__":
    paths = default_paths()
    cells, disp, runs = V.experiment_f2_coverage_validation(paths=paths)
    f = pd.read_csv(paths.tables / "table_F_finite_sample.csv")
    inf = f[f.true_qber > 0].copy()
    inf["exact_coverage"] = [V.expected_coverage_for_cell(int(n), q) for n, q in zip(inf.n_qubits, inf.true_qber)]
    inf["observed_coverage_F"] = inf.coverage
    inf["runs_F"] = 200
    inf["z_F_vs_exact"] = (inf.coverage - inf.exact_coverage) / np.sqrt(inf.exact_coverage * (1 - inf.exact_coverage) / 200)
    save_table(inf[["scenario", "n_qubits", "true_qber", "mean_n_sample", "exact_coverage", "observed_coverage_F", "runs_F", "z_F_vs_exact"]],
               "table_F_exact_coverage_vs_observed", paths)
    p_min = V.prob_min_coverage_at_most(inf.exact_coverage.values, 200, float(inf.coverage.min()), n_sims=400_000, seed=1)
    summary = pd.DataFrame([{
        "informative_cells": len(inf), "min_exact_coverage": inf.exact_coverage.min(), "mean_exact_coverage": inf.exact_coverage.mean(),
        "F_min_observed": inf.coverage.min(), "F_mean_observed_informative": inf.coverage.mean(),
        "F_mean_observed_all24_including_trivial": f.coverage.mean(), "P_min_at_most_F_min": p_min,
        "F2_min_observed": cells.observed_coverage.min(), "F2_mean_observed": cells.observed_coverage.mean(),
        "F2_mean_exact": cells.exact_coverage.mean(), "F2_max_abs_z_vs_exact": cells.z_vs_exact.abs().max(),
        "F2_n_cells_p_below_0.05": int((cells.p_value < 0.05).sum()), "F2_cells": len(cells)}])
    save_table(summary, "table_F2_summary", paths)
    viz.save_figure(viz.plot_coverage_validation(cells, f), "fig14_coverage_validation", paths)
    pd.set_option("display.width", 220); pd.set_option("display.max_columns", 30)
    print(cells.assign(scenario=cells.scenario.str.split(" \\(").str[0]).round(4).to_string(index=False))
    print(); print(disp.assign(scenario=disp.scenario.str.split(" \\(").str[0]).round(4).to_string(index=False))
    print(); print(summary.T.to_string(header=False))
