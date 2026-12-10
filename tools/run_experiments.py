#!/usr/bin/env python3
"""Run Q-SHIELD experiments A-G from the command line (tables + JSON logs, no figures).

    python tools/run_experiments.py            # all experiments, default settings (~2 minutes on one CPU)
    python tools/run_experiments.py --only A B # selected experiments
    python tools/run_experiments.py --seed 7   # different master seed

Figures are produced by the notebooks (or by calling the functions in src/visualization.py).
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import experiments as exp  # noqa: E402

RUNNERS = {"A": exp.experiment_a_ideal, "B": exp.experiment_b_intercept_resend, "C": exp.experiment_c_noise,
           "D": exp.experiment_d_attack_vs_noise, "E": exp.experiment_e_protocol_comparison,
           "F": exp.experiment_f_finite_sample, "G": exp.experiment_g_e91}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="+", choices=sorted(RUNNERS), help="experiments to run (default: all)")
    ap.add_argument("--seed", type=int, default=2026, help="master random seed (default 2026)")
    args = ap.parse_args()
    for key in args.only or sorted(RUNNERS):
        t0 = time.time()
        RUNNERS[key](master_seed=args.seed)
        print(f"experiment {key}: done in {time.time() - t0:.1f}s")
    print("tables ->", exp.default_paths().tables)
    print("logs   ->", exp.default_paths().logs)
