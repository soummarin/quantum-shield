r"""Validation of the confidence-interval machinery used in Experiment F (finite-sample analysis).

Questions answered
------------------
1. Does the *implemented* Clopper-Pearson interval really cover the true error probability at least 95 % of the time?
   -> :func:`exact_cp_coverage` sums the binomial pmf over all outcomes whose interval contains ``q`` (no simulation).
2. What coverage should an Experiment-F cell show, given that the number of compared bits is itself random
   (n_sifted ~ Binomial(N, 1/2), n_sample = round(0.2 n_sifted))?  -> :func:`expected_coverage_for_cell`.
3. How likely is a minimum observed coverage as low as the one reported (0.930 from 200 runs per cell) if every cell's
   true coverage equals that exact value?  -> :func:`prob_min_coverage_at_most`.
4. Does the *full pipeline* (random bits/bases, Eve/noise, sifting, random sample) deliver binomial sample errors?
   -> :func:`experiment_f2_coverage_validation`, a larger, independently seeded repetition of Experiment F.

This module adds a *supplementary* experiment (experiment id 8); it does not alter any Experiment A-G result.
"""
from __future__ import annotations

import time
from typing import Optional, Sequence

import numpy as np
import pandas as pd
from scipy import stats

from .bb84 import run_bb84
from .eavesdropping import InterceptResendEve
from .experiments import EXP_IDS, ResultsPaths, THRESHOLD, default_paths, run_rng, save_table, write_log
from .quantum_channel import ChannelNoise

EXP_IDS.setdefault("F2", 8)


def exact_cp_coverage(n: int, q: float, confidence: float = 0.95) -> float:
    """Exact coverage probability P_q[ q in CP-interval(K, n) ], K ~ Binomial(n, q) (vectorised, no sampling).

    The Clopper-Pearson interval is constructed so that this is >= ``confidence`` for every ``n`` and ``q``; the function
    verifies that property for the implementation formulas used in :mod:`src.security_analysis`.
    """
    if n <= 0:
        return float("nan")
    sd = np.sqrt(n * q * (1 - q))
    k = np.arange(max(0, int(np.floor(n * q - 12 * sd - 6))), min(n, int(np.ceil(n * q + 12 * sd + 6))) + 1)
    a = 1.0 - confidence
    lo = np.where(k == 0, 0.0, stats.beta.ppf(a / 2, np.maximum(k, 1), n - k + 1))
    hi = np.where(k == n, 1.0, stats.beta.ppf(1 - a / 2, k + 1, np.maximum(n - k, 1)))
    inside = (lo <= q) & (q <= hi)
    return float(stats.binom.pmf(k, n, q)[inside].sum())


def expected_coverage_for_cell(n_qubits: int, q: float, sample_fraction: float = 0.2, confidence: float = 0.95) -> float:
    """Exact expected coverage of an Experiment-F cell (mixture over the random sample size)."""
    sd = np.sqrt(n_qubits / 4.0)
    lo, hi = max(0, int(n_qubits / 2 - 10 * sd - 3)), min(n_qubits, int(n_qubits / 2 + 10 * sd + 3))
    n_sifted = np.arange(lo, hi + 1)
    w = stats.binom.pmf(n_sifted, n_qubits, 0.5)
    n_sample = np.array([int(round(sample_fraction * int(x))) for x in n_sifted])    # same rounding as the protocol code
    cache = {int(m): exact_cp_coverage(int(m), q, confidence) for m in np.unique(n_sample)}
    cov = np.array([cache[int(m)] for m in n_sample])
    mask = ~np.isnan(cov)
    return float((w[mask] * cov[mask]).sum() / w[mask].sum())


def prob_min_coverage_at_most(exact_coverages: Sequence[float], runs_per_cell: int, threshold: float,
                              n_sims: int = 200_000, seed: int = 0) -> float:
    """P( min over cells of the empirical coverage <= threshold ) when each cell has the given exact coverage."""
    rng = np.random.default_rng(seed)
    c = np.asarray(exact_coverages, dtype=float)
    sims = rng.binomial(runs_per_cell, c[None, :], size=(n_sims, len(c))) / runs_per_cell
    return float((sims.min(axis=1) <= threshold + 1e-12).mean())


def experiment_f2_coverage_validation(sizes: Sequence[int] = (200, 500, 1_000, 2_000, 5_000, 10_000, 50_000, 100_000),
                                      runs_small: int = 2_000, runs_large: int = 600, large_from: int = 50_000,
                                      master_seed: int = 2026, paths: Optional[ResultsPaths] = None, save: bool = True):
    """Independent, larger repetition of Experiment F restricted to the informative scenarios (true QBER 0.05 and 0.25).

    Seeds come from experiment id 8, so no random number is shared with Experiment F (id 6).  Returns
    ``(cells, dispersion, runs)``.  Cells with true QBER 0 are excluded: the interval always contains 0 there
    (coverage is 1.0 by construction) and carries no information about calibration.
    """
    t0 = time.perf_counter()
    scenarios = {"Noise only, depol. 0.10 (true QBER 0.05)": (ChannelNoise(depolarizing=0.1), None, 0.05),
                 "Full intercept-resend (true QBER 0.25)": (ChannelNoise(), InterceptResendEve(1.0), 0.25)}
    rows = []
    for si, (name, (nz, eve, q)) in enumerate(scenarios.items()):
        for N in sizes:
            m = runs_large if N >= large_from else runs_small
            for k in range(m):
                r = run_bb84(n_qubits=int(N), noise=nz, eve=eve, rng=run_rng(master_seed, EXP_IDS["F2"], k, int(N) + 10_000_000 * si))
                s = r.security
                rows.append({"scenario": name, "true_qber": q, "n_qubits": int(N), "run": k, "n_sample": s.n_sample,
                             "sample_errors": s.sample_errors, "ci_low": s.ci_low, "ci_high": s.ci_high,
                             "covers_true": bool(s.ci_low <= q <= s.ci_high)})
    runs = pd.DataFrame(rows)
    runs["z_resid"] = (runs.sample_errors - runs.n_sample * runs.true_qber) / np.sqrt(runs.n_sample * runs.true_qber * (1 - runs.true_qber))
    cells = []
    for (name, N), g in runs.groupby(["scenario", "n_qubits"], sort=False):
        q = float(g.true_qber.iloc[0])
        exact = expected_coverage_for_cell(int(N), q)
        m, hits = len(g), int(g.covers_true.sum())
        cells.append({"scenario": name, "n_qubits": int(N), "true_qber": q, "runs": m, "mean_n_sample": g.n_sample.mean(),
                      "exact_coverage": exact, "observed_coverage": hits / m,
                      "z_vs_exact": (hits / m - exact) / np.sqrt(max(exact * (1 - exact), 1e-12) / m),
                      "p_value": float(stats.binomtest(hits, m, min(exact, 1 - 1e-12)).pvalue)})
    cells = pd.DataFrame(cells)
    disp = runs.groupby(["scenario", "n_qubits"], sort=False).agg(mean_z=("z_resid", "mean"), var_z=("z_resid", "var"), runs=("z_resid", "size")).reset_index()
    disp["se_mean_z"] = 1 / np.sqrt(disp.runs)
    paths = paths or default_paths()
    if save:
        save_table(runs, "expF2_coverage_validation_runs", paths, markdown=False)
        save_table(cells, "table_F2_coverage_validation", paths)
        save_table(disp, "table_F2_dispersion", paths)
        write_log("experiment_F2_coverage_validation",
                  {"sizes": [int(s) for s in sizes], "runs_small": runs_small, "runs_large": runs_large, "large_from": large_from,
                   "master_seed": master_seed, "experiment_id": EXP_IDS["F2"], "scenarios": list(scenarios), "confidence": 0.95,
                   "sample_fraction": 0.2},
                  {"min_exact_coverage": float(cells.exact_coverage.min()), "min_observed_coverage": float(cells.observed_coverage.min()),
                   "max_abs_z_vs_exact": float(cells.z_vs_exact.abs().max())},
                  time.perf_counter() - t0, paths, ["expF2_coverage_validation_runs.csv", "table_F2_coverage_validation.csv", "table_F2_dispersion.csv"])
    return cells, disp, runs
