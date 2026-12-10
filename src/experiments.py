r"""Reproducible experiments A-F (+ E91 sweep) for Q-SHIELD.

Every function

* runs the *simulation* (no result is hard-coded or copied from theory),
* seeds each run deterministically from ``(master_seed, experiment id, run index)`` - runs
  with the same index share random numbers across conditions (common random numbers),
* writes CSV tables to ``results/tables`` and a JSON log (configuration, seeds,
  environment, runtime, headline numbers) to ``results/experiment_logs`` when ``save=True``,
* returns pandas DataFrames for plotting in the notebooks.

Theory columns (``*_theory``) come from :mod:`src.theory` and are only used for comparison.
"""
from __future__ import annotations

import json
import platform
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional, Sequence

import numpy as np
import pandas as pd
from scipy import stats

from . import theory
from .b92 import run_b92
from .bb84 import run_bb84
from .e91 import run_e91
from .eavesdropping import InterceptResendEve
from .quantum_channel import ChannelNoise
from .quantum_states import bb84_states
from .security_analysis import (DEFAULT_QBER_THRESHOLD, binomial_excess_test, clopper_pearson_interval,
                                two_proportion_z_test, wilson_interval)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXP_IDS = {"A": 1, "B": 2, "C": 3, "D": 4, "E": 5, "F": 6, "G": 7}
THRESHOLD = DEFAULT_QBER_THRESHOLD


# =============================================================================
# infrastructure
# =============================================================================
@dataclass
class ResultsPaths:
    root: Path = PROJECT_ROOT / "results"

    @property
    def figures(self) -> Path: return self.root / "figures"
    @property
    def tables(self) -> Path: return self.root / "tables"
    @property
    def logs(self) -> Path: return self.root / "experiment_logs"

    def ensure(self) -> "ResultsPaths":
        for p in (self.figures, self.tables, self.logs):
            p.mkdir(parents=True, exist_ok=True)
        return self


def default_paths() -> ResultsPaths:
    return ResultsPaths().ensure()


def run_rng(master_seed: int, exp_id: int, run: int, sub: int = 0) -> np.random.Generator:
    """Deterministic generator for (experiment, sub-experiment, run index)."""
    return np.random.default_rng(np.random.SeedSequence([int(master_seed), int(exp_id), int(sub), int(run)]))


def environment_info() -> dict:
    info = {"python": sys.version.split()[0], "platform": platform.platform(), "numpy": np.__version__,
            "pandas": pd.__version__}
    for mod in ("scipy", "matplotlib", "seaborn", "sklearn", "qiskit", "qiskit_aer"):
        try:
            info[mod] = __import__(mod).__version__
        except Exception:
            info[mod] = "not installed"
    return info


def df_to_markdown(df: pd.DataFrame, floatfmt: str = "{:.4g}") -> str:
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, row in df.iterrows():
        cells = [floatfmt.format(v) if isinstance(v, (float, np.floating)) else str(v) for v in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def save_table(df: pd.DataFrame, name: str, paths: ResultsPaths, markdown: bool = True) -> Path:
    paths.ensure()
    out = paths.tables / f"{name}.csv"
    df.to_csv(out, index=False)
    if markdown:
        (paths.tables / f"{name}.md").write_text(df_to_markdown(df) + "\n", encoding="utf-8")
    return out


def write_log(name: str, config: dict, headline: dict, runtime_s: float, paths: ResultsPaths, tables: Sequence[str]) -> Path:
    paths.ensure()
    payload = {"experiment": name, "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "runtime_s": round(runtime_s, 3), "configuration": config, "headline_results": headline,
               "tables": list(tables), "environment": environment_info(),
               "note": "All numbers were produced by executing the simulator; theory columns are comparison only."}
    out = paths.logs / f"{name}.json"
    out.write_text(json.dumps(payload, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    return out


def _row(res, **extra) -> dict:
    d = res.summary()
    d.update(extra)
    return d


def _noise_from(kind: str, level: float) -> ChannelNoise:
    return {"bit_flip": lambda p: ChannelNoise(bit_flip=p), "phase_flip": lambda p: ChannelNoise(phase_flip=p),
            "depolarizing": lambda p: ChannelNoise(depolarizing=p),
            "readout": lambda p: ChannelNoise.with_symmetric_readout(p)}[kind](level)


def _mean_ci(x: np.ndarray, conf: float = 0.95):
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) < 2:
        return float(np.mean(x)) if len(x) else float("nan"), float("nan")
    h = stats.sem(x) * stats.t.ppf(0.5 + conf / 2, len(x) - 1)
    return float(np.mean(x)), float(h)


# =============================================================================
# Experiment A - ideal BB84
# =============================================================================
def experiment_a_ideal(sizes: Sequence[int] = (1_000, 10_000, 100_000), n_runs: int = 30, master_seed: int = 2026,
                       paths: Optional[ResultsPaths] = None, save: bool = True):
    t0 = time.perf_counter()
    rows = []
    for N in sizes:
        for k in range(n_runs):
            r = run_bb84(n_qubits=N, rng=run_rng(master_seed, EXP_IDS["A"], k))
            rows.append(_row(r, n_qubits=N, run=k, sifted_z_score=(r.n_sifted - N / 2) / np.sqrt(N / 4)))
    runs = pd.DataFrame(rows)
    g = runs.groupby("n_qubits")
    summary = pd.DataFrame({
        "n_qubits": list(g.groups.keys()),
        "n_runs": g.size().values,
        "mean_n_sifted": g["n_sifted"].mean().values,
        "mean_sifting_efficiency": g["sifting_efficiency"].mean().values,
        "std_sifting_efficiency": g["sifting_efficiency"].std(ddof=1).values,
        "std_theory_binomial": [theory.binomial_std(0.5, int(n)) for n in g.groups.keys()],
        "mean_raw_agreement": g["raw_agreement_rate"].mean().values,
        "mean_qber_sifted": g["qber_sifted"].mean().values,
        "max_qber_sifted": g["qber_sifted"].max().values,
        "frac_runs_aborted": g["abort"].mean().values,
    })
    paths = paths or default_paths()
    if save:
        save_table(runs, "expA_ideal_runs", paths, markdown=False)
        save_table(summary, "table_A_ideal_bb84", paths)
        write_log("experiment_A_ideal_bb84", {"sizes": list(sizes), "n_runs": n_runs, "master_seed": master_seed,
                                              "noise": "none", "eve": "none"},
                  {"max_qber_over_all_runs": float(runs["qber_sifted"].max()),
                   "mean_sifting_efficiency": float(runs["sifting_efficiency"].mean()),
                   "mean_raw_agreement": float(runs["raw_agreement_rate"].mean())},
                  time.perf_counter() - t0, paths, ["expA_ideal_runs.csv", "table_A_ideal_bb84.csv"])
    return runs, summary


# =============================================================================
# Experiment B - intercept-resend attack, QBER vs attack probability
# =============================================================================
def experiment_b_intercept_resend(probs: Sequence[float] = tuple(np.round(np.linspace(0, 1, 11), 2)),
                                  n_qubits: int = 20_000, n_runs: int = 40, master_seed: int = 2026,
                                  baseline_q0: float = 0.01, paths: Optional[ResultsPaths] = None, save: bool = True):
    t0 = time.perf_counter()
    rows = []
    for f in probs:
        eve = InterceptResendEve(float(f)) if f > 0 else None
        for k in range(n_runs):
            r = run_bb84(n_qubits=n_qubits, eve=eve, track_fidelity=True, rng=run_rng(master_seed, EXP_IDS["B"], k))
            t = binomial_excess_test(r.security.sample_errors, r.security.n_sample, baseline_q0)
            rows.append(_row(r, attack_probability=float(f), run=k, detected_vs_baseline=t["reject"],
                             p_value=t["p_value"]))
    runs = pd.DataFrame(rows)
    g = runs.groupby("attack_probability")
    summary = pd.DataFrame({"attack_probability": list(g.groups.keys())})
    summary["qber_mean"] = g["qber_sifted"].mean().values
    summary["qber_std"] = g["qber_sifted"].std(ddof=1).values
    summary["qber_ci95_halfwidth"] = [_mean_ci(g.get_group(f)["qber_sifted"])[1] for f in g.groups.keys()]
    summary["qber_theory"] = [theory.intercept_resend_qber(f) for f in summary["attack_probability"]]
    summary["qber_z_mean"] = g["qber_z"].mean().values
    summary["qber_x_mean"] = g["qber_x"].mean().values
    summary["fidelity_mean"] = g["mean_fidelity"].mean().values
    summary["fidelity_theory"] = [theory.intercept_resend_fidelity(f) for f in summary["attack_probability"]]
    summary["eve_error_rate_mean"] = g["eve_error_rate"].mean().values
    summary["detected_vs_baseline_rate"] = g["detected_vs_baseline"].mean().values
    summary["abort_rate_at_threshold"] = g["abort"].mean().values
    summary["asym_key_fraction_mean"] = g["asymptotic_key_fraction"].mean().values
    # correlation of attack intensity with observed QBER (all individual runs)
    lr = stats.linregress(runs["attack_probability"], runs["qber_sifted"])
    pear = stats.pearsonr(runs["attack_probability"], runs["qber_sifted"])
    corr = pd.DataFrame([{"n_points": len(runs), "pearson_r": pear.statistic, "pearson_p": pear.pvalue,
                          "slope": lr.slope, "slope_stderr": lr.stderr, "intercept": lr.intercept,
                          "slope_theory": 0.25, "r_squared": lr.rvalue ** 2}])
    paths = paths or default_paths()
    if save:
        save_table(runs, "expB_intercept_resend_runs", paths, markdown=False)
        save_table(summary, "table_B_intercept_resend", paths)
        save_table(corr, "table_B_correlation", paths)
        write_log("experiment_B_intercept_resend", {"attack_probabilities": [float(x) for x in probs], "n_qubits": n_qubits,
                                                   "n_runs": n_runs, "master_seed": master_seed, "baseline_q0": baseline_q0,
                                                   "sample_fraction": 0.2, "qber_threshold": THRESHOLD},
                  {"qber_full_attack": float(summary.loc[summary.attack_probability == summary.attack_probability.max(), "qber_mean"].iloc[0]),
                   "pearson_r": float(pear.statistic), "slope": float(lr.slope)},
                  time.perf_counter() - t0, paths, ["expB_intercept_resend_runs.csv", "table_B_intercept_resend.csv", "table_B_correlation.csv"])
    return runs, summary, corr


# =============================================================================
# Experiment C - channel noise
# =============================================================================
def experiment_c_noise(levels: Sequence[float] = tuple(np.round(np.linspace(0, 0.4, 17), 3)),
                       kinds: Sequence[str] = ("bit_flip", "phase_flip", "depolarizing", "readout"),
                       n_qubits: int = 20_000, n_runs: int = 30, master_seed: int = 2026,
                       paths: Optional[ResultsPaths] = None, save: bool = True):
    t0 = time.perf_counter()
    rows = []
    for kind in kinds:
        for p in levels:
            nz = _noise_from(kind, float(p))
            for k in range(n_runs):
                r = run_bb84(n_qubits=n_qubits, noise=nz, track_fidelity=True, rng=run_rng(master_seed, EXP_IDS["C"], k))
                rows.append(_row(r, noise_type=kind, noise_level=float(p), run=k,
                                 key_generation_efficiency=len(r.alice_remaining_key) / n_qubits,
                                 qber_theory=theory.bb84_expected_qber(nz)))
    runs = pd.DataFrame(rows)
    g = runs.groupby(["noise_type", "noise_level"], sort=False)
    summary = g.agg(qber_mean=("qber_sifted", "mean"), qber_std=("qber_sifted", "std"),
                    qber_z_mean=("qber_z", "mean"), qber_x_mean=("qber_x", "mean"),
                    qber_theory=("qber_theory", "first"), fidelity_mean=("mean_fidelity", "mean"),
                    sifting_efficiency=("sifting_efficiency", "mean"),
                    key_agreement_rate=("key_agreement_rate", "mean"),
                    key_generation_efficiency=("key_generation_efficiency", "mean"),
                    abort_rate=("abort", "mean"),
                    asym_key_fraction=("asymptotic_key_fraction", "mean")).reset_index()
    # exact (Kraus) average fidelity of the four BB84 states, for comparison with the measured one
    summary["fidelity_exact"] = [np.mean([_noise_from(k, p).exact_fidelity(s) for s in bb84_states().values()])
                                 for k, p in zip(summary.noise_type, summary.noise_level)]
    paths = paths or default_paths()
    if save:
        save_table(runs, "expC_noise_runs", paths, markdown=False)
        save_table(summary, "table_C_noise", paths)
        thr = {k: float(summary[(summary.noise_type == k) & (summary.abort_rate >= 0.5)].noise_level.min())
               if ((summary.noise_type == k) & (summary.abort_rate >= 0.5)).any() else None for k in kinds}
        write_log("experiment_C_channel_noise", {"levels": [float(x) for x in levels], "kinds": list(kinds), "n_qubits": n_qubits,
                                                "n_runs": n_runs, "master_seed": master_seed},
                  {"noise_level_where_half_of_runs_abort": thr}, time.perf_counter() - t0, paths,
                  ["expC_noise_runs.csv", "table_C_noise.csv"])
    return runs, summary


# =============================================================================
# Experiment D - attack versus noise
# =============================================================================
def experiment_d_attack_vs_noise(master_seed: int = 2026, paths: Optional[ResultsPaths] = None, save: bool = True,
                                 n_qubits: int = 20_000, grid_attack=tuple(np.round(np.linspace(0, 1, 11), 2)),
                                 grid_noise=(0.0, 0.05, 0.1, 0.15, 0.2, 0.3), grid_runs: int = 10,
                                 scenario_runs: int = 30, power_attack=(0.0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4),
                                 power_sizes=(5_000, 20_000, 80_000), power_runs: int = 100,
                                 miscal_noise=(0.1, 0.14, 0.2), sym_runs: int = 200, roc_runs: int = 300,
                                 roc_attack=(0.1, 0.2, 0.4), baseline_lambda: float = 0.1, alpha: float = 0.05):
    t0 = time.perf_counter()
    D = EXP_IDS["D"]
    out: Dict[str, pd.DataFrame] = {}
    base_noise = ChannelNoise(depolarizing=baseline_lambda)
    base_q = theory.bb84_expected_qber(base_noise)      # calibrated (known) noise-only QBER

    # --- D1: QBER landscape over (attack probability, depolarizing noise)
    rows = []
    for lam in grid_noise:
        nz = ChannelNoise(depolarizing=float(lam))
        for f in grid_attack:
            eve = InterceptResendEve(float(f)) if f > 0 else None
            for k in range(grid_runs):
                r = run_bb84(n_qubits=n_qubits, noise=nz, eve=eve, rng=run_rng(master_seed, D, k, 1))
                rows.append({"attack_probability": float(f), "depolarizing": float(lam), "run": k,
                             "qber_sifted": r.qber_sifted, "abort": r.aborted})
    grid = pd.DataFrame(rows)
    grid_summary = grid.groupby(["depolarizing", "attack_probability"]).agg(
        qber_mean=("qber_sifted", "mean"), abort_rate=("abort", "mean")).reset_index()
    grid_summary["qber_theory"] = [theory.bb84_expected_qber(ChannelNoise(depolarizing=l), f)
                                   for l, f in zip(grid_summary.depolarizing, grid_summary.attack_probability)]
    out["grid"] = grid_summary

    # --- D2: the four headline scenarios
    scenarios = {
        "No attack, ideal channel": (ChannelNoise(), None),
        "Full intercept-resend": (ChannelNoise(), InterceptResendEve(1.0)),
        "Noisy channel (depol. 0.10)": (base_noise, None),
        "Attack + noise": (base_noise, InterceptResendEve(1.0)),
    }
    rows = []
    for name, (nz, eve) in scenarios.items():
        for k in range(scenario_runs):
            r = run_bb84(n_qubits=n_qubits, noise=nz, eve=eve, track_fidelity=True, rng=run_rng(master_seed, D, k, 2))
            rows.append(_row(r, scenario=name, run=k, qber_theory=theory.bb84_expected_qber(nz, eve.probability if eve else 0.0)))
    sc_runs = pd.DataFrame(rows)
    sc = sc_runs.groupby("scenario", sort=False).agg(
        qber_mean=("qber_sifted", "mean"), qber_std=("qber_sifted", "std"), qber_z=("qber_z", "mean"), qber_x=("qber_x", "mean"),
        qber_theory=("qber_theory", "first"), fidelity=("mean_fidelity", "mean"), abort_rate=("abort", "mean"),
        eve_error_rate=("eve_error_rate", "mean")).reset_index()
    out["scenarios_runs"], out["scenarios"] = sc_runs, sc

    # --- D3: detection power with a CALIBRATED baseline, and false alarms with a MIS-calibrated one
    rows = []
    for N in power_sizes:
        for f in power_attack:
            eve = InterceptResendEve(float(f)) if f > 0 else None
            rej = []
            for k in range(power_runs):
                r = run_bb84(n_qubits=N, noise=base_noise, eve=eve, rng=run_rng(master_seed, D, k, 3))
                rej.append(binomial_excess_test(r.security.sample_errors, r.security.n_sample, base_q, alpha)["reject"])
            lo, hi = wilson_interval(int(sum(rej)), power_runs)
            rows.append({"n_qubits": N, "attack_probability": float(f), "excess_qber_theory": f / 4 * (1 - 2 * base_q),
                         "detection_rate": float(np.mean(rej)), "ci_low": lo, "ci_high": hi})
    out["power"] = pd.DataFrame(rows)
    rows = []
    for lam in miscal_noise:
        nz = ChannelNoise(depolarizing=float(lam))
        rej = []
        for k in range(power_runs):
            r = run_bb84(n_qubits=20_000, noise=nz, rng=run_rng(master_seed, D, k, 4))
            rej.append(binomial_excess_test(r.security.sample_errors, r.security.n_sample, base_q, alpha)["reject"])
        lo, hi = wilson_interval(int(sum(rej)), power_runs)
        rows.append({"true_depolarizing": float(lam), "assumed_baseline_qber": base_q,
                     "true_qber_theory": theory.bb84_expected_qber(nz), "false_alarm_rate_no_eve": float(np.mean(rej)),
                     "ci_low": lo, "ci_high": hi})
    out["miscalibration"] = pd.DataFrame(rows)

    # --- D4: basis-resolved symmetry test, scenarios matched to the same average QBER (10 %)
    sym_scen = {"Eve (f=0.4)": (ChannelNoise(), InterceptResendEve(0.4)),
                "Depolarizing (0.20)": (ChannelNoise(depolarizing=0.2), None),
                "Bit flip (0.20)": (ChannelNoise(bit_flip=0.2), None),
                "Phase flip (0.20)": (ChannelNoise(phase_flip=0.2), None)}
    rows = []
    for name, (nz, eve) in sym_scen.items():
        for k in range(sym_runs):
            r = run_bb84(n_qubits=n_qubits, noise=nz, eve=eve, rng=run_rng(master_seed, D, k, 5))
            t = two_proportion_z_test(r.errors_z, r.n_z, r.errors_x, r.n_x, alpha)
            rows.append({"scenario": name, "run": k, "qber": r.qber_sifted, "qber_z": r.qber_z, "qber_x": r.qber_x,
                         "z_stat": t["z"], "asymmetry_detected": t["reject"]})
    sym_runs_df = pd.DataFrame(rows)
    sym = sym_runs_df.groupby("scenario", sort=False).agg(
        mean_qber=("qber", "mean"), mean_qber_z=("qber_z", "mean"), mean_qber_x=("qber_x", "mean"),
        asymmetry_detection_rate=("asymmetry_detected", "mean")).reset_index()
    out["symmetry_runs"], out["symmetry"] = sym_runs_df, sym

    # --- D5: ROC for detecting Eve on top of calibrated noise
    from sklearn.metrics import roc_auc_score, roc_curve
    neg = [run_bb84(n_qubits=n_qubits, noise=base_noise, rng=run_rng(master_seed, D, k, 6)).security.qber_estimate
           for k in range(roc_runs)]
    roc_rows, auc_rows = [], []
    for f in roc_attack:
        pos = [run_bb84(n_qubits=n_qubits, noise=base_noise, eve=InterceptResendEve(float(f)),
                        rng=run_rng(master_seed, D, k, 7)).security.qber_estimate for k in range(roc_runs)]
        y = np.r_[np.zeros(len(neg)), np.ones(len(pos))]
        s = np.r_[neg, pos]
        fpr, tpr, _ = roc_curve(y, s)
        auc_rows.append({"attack_probability": float(f), "auc": float(roc_auc_score(y, s)), "n_per_class": roc_runs})
        roc_rows += [{"attack_probability": float(f), "fpr": a, "tpr": b} for a, b in zip(fpr, tpr)]
    out["roc"], out["auc"] = pd.DataFrame(roc_rows), pd.DataFrame(auc_rows)

    paths = paths or default_paths()
    if save:
        names = {"grid": "table_D_qber_grid", "scenarios": "table_D_scenarios", "power": "table_D_detection_power",
                 "miscalibration": "table_D_miscalibration", "symmetry": "table_D_basis_symmetry", "auc": "table_D_roc_auc"}
        for key, fname in names.items():
            save_table(out[key], fname, paths)
        save_table(out["scenarios_runs"], "expD_scenarios_runs", paths, markdown=False)
        save_table(out["symmetry_runs"], "expD_symmetry_runs", paths, markdown=False)
        save_table(out["roc"], "expD_roc_curves", paths, markdown=False)
        write_log("experiment_D_attack_vs_noise",
                  {"n_qubits": n_qubits, "master_seed": master_seed, "baseline_depolarizing": baseline_lambda,
                   "calibrated_baseline_qber": base_q, "alpha": alpha, "power_sizes": list(power_sizes),
                   "power_runs": power_runs, "sym_runs": sym_runs, "roc_runs": roc_runs, "grid_runs": grid_runs},
                  {"asymmetry_detection_rates": dict(zip(sym.scenario, sym.asymmetry_detection_rate.round(3))),
                   "roc_auc": dict(zip(out["auc"].attack_probability, out["auc"].auc.round(3)))},
                  time.perf_counter() - t0, paths, [v + ".csv" for v in names.values()])
    return out


# =============================================================================
# Experiment E - BB84 vs B92
# =============================================================================
def experiment_e_protocol_comparison(n_qubits: int = 20_000, n_runs: int = 30, master_seed: int = 2026,
                                     paths: Optional[ResultsPaths] = None, save: bool = True):
    """Only metrics that are well defined for both protocols are compared.

    Classical sifting communication (naive accounting, in bits):
    BB84 - Alice announces her N bases and Bob answers with N match flags (2N);
    B92 - Bob announces one flag per qubit marking conclusive detections (N).
    Runtime is the wall-clock time of the *simulation* and says nothing about hardware speed.
    """
    t0 = time.perf_counter()
    scen = {"Ideal": (ChannelNoise(), None),
            "Depolarizing 0.10": (ChannelNoise(depolarizing=0.10), None),
            "Read-out error 0.05": (ChannelNoise.with_symmetric_readout(0.05), None),
            "Full intercept-resend": (ChannelNoise(), InterceptResendEve(1.0)),
            "Partial attack 0.3 + depol. 0.05": (ChannelNoise(depolarizing=0.05), InterceptResendEve(0.3))}
    rows = []
    for name, (nz, eve) in scen.items():
        for k in range(n_runs):
            for proto, fn, overhead in (("BB84", run_bb84, 2 * n_qubits), ("B92", run_b92, n_qubits)):
                r = fn(n_qubits=n_qubits, noise=nz, eve=eve, rng=run_rng(master_seed, EXP_IDS["E"], k))
                rows.append({"scenario": name, "protocol": proto, "run": k, "n_sent": n_qubits,
                             "n_sifted": r.n_sifted, "sifting_efficiency": r.sifting_efficiency,
                             "qber_sifted": r.qber_sifted, "classical_sifting_bits": overhead,
                             "classical_bits_per_sifted_bit": overhead / max(r.n_sifted, 1),
                             "qubits_per_sifted_bit": n_qubits / max(r.n_sifted, 1),
                             "runtime_ms": r.runtime_s * 1e3, "abort": r.summary()["abort"]})
    runs = pd.DataFrame(rows)
    summary = runs.groupby(["scenario", "protocol"], sort=False).agg(
        sifting_efficiency=("sifting_efficiency", "mean"), n_sifted=("n_sifted", "mean"),
        qber_mean=("qber_sifted", "mean"), qber_std=("qber_sifted", "std"),
        classical_bits_per_sifted_bit=("classical_bits_per_sifted_bit", "mean"),
        qubits_per_sifted_bit=("qubits_per_sifted_bit", "mean"),
        runtime_ms=("runtime_ms", "mean"), abort_rate=("abort", "mean")).reset_index()
    paths = paths or default_paths()
    if save:
        save_table(runs, "expE_protocol_runs", paths, markdown=False)
        save_table(summary, "table_E_bb84_vs_b92", paths)
        ideal = summary[summary.scenario == "Ideal"].set_index("protocol")
        write_log("experiment_E_protocol_comparison", {"n_qubits": n_qubits, "n_runs": n_runs, "master_seed": master_seed,
                                                      "scenarios": list(scen)},
                  {"ideal_sifting_efficiency": ideal["sifting_efficiency"].round(4).to_dict()},
                  time.perf_counter() - t0, paths, ["expE_protocol_runs.csv", "table_E_bb84_vs_b92.csv"])
    return runs, summary


# =============================================================================
# Experiment F - finite-sample analysis
# =============================================================================
def experiment_f_finite_sample(sizes: Sequence[int] = (200, 500, 1_000, 2_000, 5_000, 10_000, 50_000, 100_000),
                               n_runs: int = 200, master_seed: int = 2026, paths: Optional[ResultsPaths] = None,
                               save: bool = True):
    t0 = time.perf_counter()
    scen = {"Ideal (true QBER 0)": (ChannelNoise(), None, 0.0),
            "Noise only, depol. 0.10 (true QBER 0.05)": (ChannelNoise(depolarizing=0.1), None, 0.05),
            "Full intercept-resend (true QBER 0.25)": (ChannelNoise(), InterceptResendEve(1.0), 0.25)}
    rows = []
    for name, (nz, eve, q_true) in scen.items():
        for N in sizes:
            for k in range(n_runs):
                r = run_bb84(n_qubits=int(N), noise=nz, eve=eve, rng=run_rng(master_seed, EXP_IDS["F"], k, int(N)))
                s = r.security
                rows.append({"scenario": name, "true_qber": q_true, "n_qubits": int(N), "run": k, "n_sifted": r.n_sifted,
                             "n_sample": s.n_sample, "qber_estimate": s.qber_estimate, "ci_low": s.ci_low, "ci_high": s.ci_high,
                             "ci_width": s.ci_high - s.ci_low, "covers_true": bool(s.ci_low <= q_true <= s.ci_high),
                             "abort": s.abort, "abort_conservative": bool(s.ci_high > THRESHOLD),
                             "qber_oracle": r.qber_sifted})
    runs = pd.DataFrame(rows)
    g = runs.groupby(["scenario", "n_qubits"], sort=False)
    summary = g.agg(true_qber=("true_qber", "first"), mean_n_sample=("n_sample", "mean"),
                    qber_estimate_mean=("qber_estimate", "mean"), qber_estimate_std=("qber_estimate", "std"),
                    ci_width_mean=("ci_width", "mean"), coverage=("covers_true", "mean"),
                    abort_rate=("abort", "mean"), abort_rate_conservative=("abort_conservative", "mean")).reset_index()
    summary["std_theory_binomial"] = [theory.binomial_std(q, max(int(n), 1)) for q, n in zip(summary.true_qber, summary.mean_n_sample)]
    paths = paths or default_paths()
    if save:
        save_table(runs, "expF_finite_sample_runs", paths, markdown=False)
        save_table(summary, "table_F_finite_sample", paths)
        write_log("experiment_F_finite_sample", {"sizes": [int(s) for s in sizes], "n_runs": n_runs, "master_seed": master_seed,
                                                "sample_fraction": 0.2, "qber_threshold": THRESHOLD, "ci": "Clopper-Pearson 95 %"},
                  {"min_coverage": float(summary.coverage.min())}, time.perf_counter() - t0, paths,
                  ["expF_finite_sample_runs.csv", "table_F_finite_sample.csv"])
    return runs, summary


# =============================================================================
# Experiment G - E91 / CHSH sweeps
# =============================================================================
def experiment_g_e91(n_pairs: int = 20_000, n_runs: int = 10, master_seed: int = 2026,
                     noise_levels: Sequence[float] = tuple(np.round(np.linspace(0, 0.5, 11), 2)),
                     attack_levels: Sequence[float] = tuple(np.round(np.linspace(0, 1, 11), 2)),
                     paths: Optional[ResultsPaths] = None, save: bool = True):
    t0 = time.perf_counter()
    rows = []
    for sweep, levels in (("depolarizing", noise_levels), ("intercept_resend", attack_levels)):
        for lvl in levels:
            kw = {"noise": ChannelNoise(depolarizing=float(lvl))} if sweep == "depolarizing" else \
                 {"eve": InterceptResendEve(float(lvl)) if lvl > 0 else None}
            for k in range(n_runs):
                r = run_e91(n_pairs=n_pairs, rng=run_rng(master_seed, EXP_IDS["G"], k), **kw)
                rows.append({"sweep": sweep, "level": float(lvl), "run": k, "chsh_S": r.chsh_S, "chsh_stderr": r.chsh_stderr,
                             "key_qber": r.key_qber, "key_length": r.key_length})
    runs = pd.DataFrame(rows)
    summary = runs.groupby(["sweep", "level"], sort=False).agg(
        S_mean=("chsh_S", "mean"), S_std=("chsh_S", "std"), key_qber_mean=("key_qber", "mean"),
        key_length_mean=("key_length", "mean")).reset_index()
    summary["S_theory"] = [theory.e91_expected_chsh(l if s == "depolarizing" else 0.0, l if s == "intercept_resend" else 0.0)
                           for s, l in zip(summary.sweep, summary.level)]
    summary["violates_bell"] = summary.S_mean > 2.0
    paths = paths or default_paths()
    if save:
        save_table(runs, "expG_e91_runs", paths, markdown=False)
        save_table(summary, "table_G_e91_chsh", paths)
        write_log("experiment_G_e91_chsh", {"n_pairs": n_pairs, "n_runs": n_runs, "master_seed": master_seed},
                  {"S_ideal": float(summary[(summary.sweep == "depolarizing") & (summary.level == 0)].S_mean.iloc[0])},
                  time.perf_counter() - t0, paths, ["expG_e91_runs.csv", "table_G_e91_chsh.csv"])
    return runs, summary


# =============================================================================
# convenience
# =============================================================================
def ensure_core_tables(paths: Optional[ResultsPaths] = None, master_seed: int = 2026) -> ResultsPaths:
    """Run experiments A-D (default settings) if their summary tables are missing.

    Lets Notebook 05 be executed on its own; if the notebooks were run in order the saved
    tables are simply reused.
    """
    paths = paths or default_paths()
    needed = {"table_A_ideal_bb84": experiment_a_ideal, "table_B_intercept_resend": experiment_b_intercept_resend,
              "table_C_noise": experiment_c_noise, "table_D_scenarios": experiment_d_attack_vs_noise}
    for name, fn in needed.items():
        if not (paths.tables / f"{name}.csv").exists():
            fn(master_seed=master_seed, paths=paths)
    return paths
