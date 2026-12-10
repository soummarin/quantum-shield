"""Figures for Q-SHIELD.  Every data figure is drawn from experiment output DataFrames."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import matplotlib

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle

from .circuit_builder import (Circuit, b92_transmission_circuit, bb84_alice_circuit, bb84_transmission_circuit,
                              e91_circuit, eve_intercept_circuit, eve_resend_circuit)
from .experiments import ResultsPaths, default_paths

PALETTE = {"bit_flip": "#d95f02", "phase_flip": "#7570b3", "depolarizing": "#1b9e77", "readout": "#e7298a",
           "BB84": "#1f77b4", "B92": "#ff7f0e"}
NICE = {"bit_flip": "Bit flip", "phase_flip": "Phase flip", "depolarizing": "Depolarizing", "readout": "Read-out error"}
THRESHOLD = 0.11


def setup_style() -> None:
    sns.set_theme(style="whitegrid", context="notebook", font_scale=0.95)
    plt.rcParams.update({"font.sans-serif": ["DejaVu Sans", "Arial", "Liberation Sans", "Bitstream Vera Sans", "sans-serif"],
                         "figure.dpi": 100, "savefig.dpi": 150, "axes.titleweight": "bold", "axes.titlesize": 11,
                         "legend.frameon": True, "legend.framealpha": 0.9})


setup_style()


def save_figure(fig, name: str, paths: Optional[ResultsPaths] = None) -> Path:
    paths = paths or default_paths()
    out = paths.figures / f"{name}.png"
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    return out


# =============================================================================
# 1. protocol workflow
# =============================================================================
def plot_protocol_workflow():
    fig, ax = plt.subplots(figsize=(13, 6.2))
    ax.set_xlim(0, 13); ax.set_ylim(0, 6.2); ax.axis("off")

    def box(x, y, w, h, text, fc, ec="#333", dashed=False, fs=9.5):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.12", fc=fc, ec=ec,
                                    lw=1.4, ls="--" if dashed else "-"))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs)

    def arrow(p, q, text=None, color="#333", ls="-"):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=14, color=color, lw=1.6, ls=ls))
        if text:
            ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 0.17, text, ha="center", fontsize=8.5, color=color)

    box(0.2, 3.5, 2.7, 2.3, "ALICE\n\n1. random bits $x_i$\n2. random bases $a_i\\in\\{Z,X\\}$\n3. prepare $H^{a_i}X^{x_i}|0\\rangle$", "#dbe9f6")
    box(3.5, 4.2, 2.5, 1.4, "EVE (optional)\nintercept - measure -\nre-prepare (resend)", "#fbd5d5", ec="#a33")
    box(6.6, 4.2, 2.5, 1.4, "NOISY QUANTUM\nCHANNEL\nbit/phase flip, depolarizing", "#fdecc8")
    box(10.1, 3.5, 2.7, 2.3, "BOB\n\n1. random bases $b_i$\n2. apply $H^{b_i}$\n3. measure in Z\n(+ detector error)", "#dcf0dc")
    arrow((2.9, 5.0), (3.5, 5.0)); arrow((6.0, 4.9), (6.6, 4.9), color="#a33"); arrow((9.1, 4.9), (10.1, 4.9))
    ax.text(4.75, 5.8, "qubits travel left to right", ha="center", fontsize=8.5, color="#555")
    # bypass used when there is no eavesdropper
    ax.plot([2.9, 7.85], [3.8, 3.8], color="#888", ls="--", lw=1.4)
    arrow((7.85, 3.8), (7.85, 4.2), color="#888")
    ax.text(5.3, 3.55, "path when there is no eavesdropper", ha="center", fontsize=8.5, color="#666")

    ax.add_patch(Rectangle((0.2, 2.35), 12.6, 0.5, fc="#eeeeee", ec="#999", lw=1))
    ax.text(6.5, 2.6, "authenticated classical (public) channel", ha="center", va="center", fontsize=9.5, style="italic")
    box(0.2, 0.9, 3.2, 1.1, "BASIS RECONCILIATION\nkeep $i$ with $a_i=b_i$\n(sifted key, ~50 %)", "#e6e0f5")
    box(3.9, 0.9, 3.2, 1.1, "PARAMETER ESTIMATION\ncompare random sample\n$\\to$ QBER, CI, abort test", "#e6e0f5")
    box(7.6, 0.9, 2.5, 1.1, "ERROR CORRECTION\n(not implemented)", "#f2f2f2", dashed=True, ec="#888")
    box(10.4, 0.9, 2.4, 1.1, "PRIVACY AMPLIF.\n(not implemented)", "#f2f2f2", dashed=True, ec="#888")
    arrow((3.4, 1.45), (3.9, 1.45)); arrow((7.1, 1.45), (7.6, 1.45), ls="--", color="#888"); arrow((10.1, 1.45), (10.4, 1.45), ls="--", color="#888")
    ax.text(6.5, 0.35, "Q-SHIELD stops after parameter estimation: its output is a sifted key plus security parameters, not a final secret key.",
            ha="center", fontsize=9.5, color="#8a1c1c")
    ax.set_title("BB84 workflow as simulated in Q-SHIELD", fontsize=13, pad=8)
    return fig


# =============================================================================
# 2. circuit drawer
# =============================================================================
def _fmt_angle(theta: float) -> str:
    frac = theta / np.pi
    for num, den in ((1, 1), (1, 2), (1, 4), (3, 4)):
        for sign in (1, -1):
            if np.isclose(frac, sign * num / den):
                s = "-" if sign < 0 else ""
                return f"{s}π" if (num, den) == (1, 1) else f"{s}{'' if num == 1 else num}π/{den}"
    return f"{theta:.2f}"


def draw_circuit(circuit: Circuit, ax=None, title: Optional[str] = None, xmax: Optional[float] = None):
    """Draw an IR circuit with matplotlib (Qiskit-style, left to right).  ``xmax`` fixes the horizontal extent
    so that several circuits can share one scale."""
    if ax is None:
        _, ax = plt.subplots(figsize=(1.0 + 0.85 * max(len(circuit.ops), 3), 0.9 * circuit.n_qubits + 0.9))
    n = circuit.n_qubits
    ys = {q: -q * 1.0 for q in range(n)}
    cols = len([op for op in circuit.ops])
    for q in range(n):
        ax.plot([-0.4, cols + 0.2], [ys[q]] * 2, color="#444", lw=1, zorder=1)
        ax.text(-0.55, ys[q], f"$q_{q}$", ha="right", va="center", fontsize=10)
    for x, op in enumerate(circuit.ops):
        if op.name == "barrier":
            ax.plot([x, x], [0.55, ys[n - 1] - 0.55], color="#bbb", ls="--", lw=1, zorder=0)
            continue
        if op.name == "cx":
            c, t = op.qubits
            ax.plot([x, x], [ys[c], ys[t]], color="#222", lw=1.4, zorder=2)
            ax.add_patch(Circle((x, ys[c]), 0.09, fc="#222", zorder=3))
            ax.add_patch(Circle((x, ys[t]), 0.22, fc="white", ec="#222", lw=1.4, zorder=3))
            ax.plot([x, x], [ys[t] - 0.22, ys[t] + 0.22], color="#222", lw=1.4, zorder=4)
            ax.plot([x - 0.22, x + 0.22], [ys[t]] * 2, color="#222", lw=1.4, zorder=4)
            continue
        q = op.qubits[0]
        if op.name == "measure":
            ax.add_patch(Rectangle((x - 0.32, ys[q] - 0.3), 0.64, 0.6, fc="#e8e8e8", ec="#333", zorder=3))
            th = np.linspace(0, np.pi, 30)
            ax.plot(x + 0.22 * np.cos(th), ys[q] - 0.12 + 0.22 * np.sin(th), color="#333", lw=1, zorder=4)
            ax.plot([x, x + 0.16], [ys[q] - 0.12, ys[q] + 0.1], color="#333", lw=1, zorder=4)
            ax.text(x, ys[q] - 0.5, f"→ c{op.clbit}", ha="center", va="top", fontsize=7.5, color="#555")
            continue
        label = {"id": "id", "ry": f"Ry({_fmt_angle(op.param)})" if op.param is not None else "Ry"}.get(op.name, op.name.upper())
        fc = {"h": "#cfe3f7", "x": "#f7d7cf", "z": "#e1d7f2", "y": "#f7d7cf", "id": "#fdf0c8", "ry": "#d6efd6", "s": "#e1d7f2"}[op.name]
        w = 0.64 if len(label) <= 2 else 1.05
        ax.add_patch(Rectangle((x - w / 2, ys[q] - 0.3), w, 0.6, fc=fc, ec="#333", lw=1.2, zorder=3))
        ax.text(x, ys[q], label, ha="center", va="center", fontsize=9 if len(label) <= 2 else 7.5, zorder=4)
        if op.name == "id":
            ax.text(x, ys[q] + 0.42, "channel", ha="center", va="bottom", fontsize=6.5, color="#996")
    if not circuit.ops:
        ax.text(0.8, ys[0] + 0.45, "no gates (state stays |0>)", fontsize=8, color="#666", ha="left")
    ax.set_xlim(-1.0, xmax if xmax is not None else cols + 0.5)
    ax.set_ylim(ys[n - 1] - 0.9, 0.9)
    ax.set_aspect("equal"); ax.axis("off")
    if title:
        ax.set_title(title, fontsize=9.5, loc="left")
    return ax


def plot_circuit_gallery():
    panels = [
        (bb84_alice_circuit(0, 0), r"Alice: bit 0, Z basis $\to |0\rangle$"),
        (bb84_alice_circuit(1, 0), r"Alice: bit 1, Z basis $\to |1\rangle$"),
        (bb84_alice_circuit(0, 1), r"Alice: bit 0, X basis $\to |+\rangle$"),
        (bb84_alice_circuit(1, 1), r"Alice: bit 1, X basis $\to |-\rangle$"),
        (bb84_transmission_circuit(1, 1, 1), "Complete BB84 qubit: bit 1, Alice X, Bob X (matched)"),
        (eve_intercept_circuit(1, 1, 0), "Eve, segment 1: Alice (bit 1, X) then Eve measures in Z"),
        (eve_resend_circuit(0, 0, 1), r"Eve, segment 2: re-prepare $|0\rangle$, channel, Bob measures in X"),
        (b92_transmission_circuit(1, 1), r"B92: bit 1 $\to|+\rangle$, Bob X basis"),
        (b92_transmission_circuit(0, 0), r"B92: bit 0 $\to|0\rangle$, Bob Z basis"),
        (e91_circuit(np.pi / 4, np.pi / 4), "E91: Bell pair, both measure along $\\pi/4$"),
    ]
    fig, axes = plt.subplots(5, 2, figsize=(12, 11))
    for ax, (circ, title) in zip(axes.ravel(), panels):
        draw_circuit(circ, ax, title, xmax=8.6)
    fig.suptitle("Q-SHIELD quantum circuits (executed on the native state-vector simulator)", fontsize=13, y=1.0)
    fig.tight_layout()
    return fig


# =============================================================================
# 3. basis reconciliation
# =============================================================================
def plot_basis_reconciliation(result, n: int = 24):
    n = min(n, result.n_sent)
    rows = ["Alice bit", "Alice basis", "Bob basis", "Bob result", "Bases match?", "Sifted key (A | B)"]
    fig, ax = plt.subplots(figsize=(0.52 * n + 2.6, 3.9))
    colors = {"Z": "#cfe3f7", "X": "#f7e0b8"}
    for r, label in enumerate(rows):
        y = len(rows) - 1 - r
        ax.text(-0.7, y + 0.5, label, ha="right", va="center", fontsize=9.5)
        for i in range(n):
            a_b, a_bas, b_bas, b_bit = int(result.alice_bits[i]), int(result.alice_bases[i]), int(result.bob_bases[i]), int(result.bob_bits[i])
            m = a_bas == b_bas
            txt, fc = "", "white"
            if r == 0: txt, fc = str(a_b), "#f2f2f2"
            elif r == 1: txt = "X" if a_bas else "Z"; fc = colors["X" if a_bas else "Z"]
            elif r == 2: txt = "X" if b_bas else "Z"; fc = colors["X" if b_bas else "Z"]
            elif r == 3: txt, fc = str(b_bit), "#f2f2f2"
            elif r == 4: txt, fc = ("✓" if m else "✗"), ("#c8e6c9" if m else "#f5c6c6")
            else:
                if m:
                    txt = f"{a_b}|{b_bit}"; fc = "#c8e6c9" if a_b == b_bit else "#ff9e9e"
                else:
                    txt, fc = "–", "#ececec"
            ax.add_patch(Rectangle((i, y), 0.92, 0.92, fc=fc, ec="#888", lw=0.6))
            ax.text(i + 0.46, y + 0.46, txt, ha="center", va="center", fontsize=8.5)
    ax.set_xlim(-0.2, n); ax.set_ylim(0, len(rows)); ax.axis("off")
    kept = int(result.sift_mask[:n].sum())
    ax.set_title(f"Basis reconciliation (first {n} of {result.n_sent} qubits): {kept}/{n} positions kept "
                 f"({kept / n:.0%}; full run {result.sifting_efficiency:.1%})", fontsize=11)
    return fig


# =============================================================================
# 4./5. sifted key length, ideal QBER
# =============================================================================
def plot_sifting_lengths(result, runs_a: pd.DataFrame, n_for_hist: int = 10_000):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.3))
    sec = result.security
    labels = ["Transmitted\nqubits (raw)", "Bases differ\n(discarded)", "Sifted key", "Sacrificed for\nparameter est.", "Remaining\nsifted key"]
    vals = [result.n_sent, result.n_sent - result.n_sifted, result.n_sifted, sec.n_sample, len(result.alice_remaining_key)]
    cols = ["#9ecae1", "#d9d9d9", "#74c476", "#fdae6b", "#31a354"]
    bars = a1.bar(labels, vals, color=cols, edgecolor="#333")
    for b, v in zip(bars, vals):
        a1.text(b.get_x() + b.get_width() / 2, v, f"{v:,}", ha="center", va="bottom", fontsize=9)
    a1.set_ylabel("number of bits"); a1.set_title(f"(a) Key-length budget of one run (N = {result.n_sent:,})")
    sub = runs_a[runs_a.n_qubits == n_for_hist]
    a2.hist(sub.n_sifted, bins=12, color="#74c476", edgecolor="#333")
    sd = np.sqrt(n_for_hist * 0.25)
    a2.axvline(n_for_hist / 2, color="k", ls="--", label="expected N/2")
    a2.axvspan(n_for_hist / 2 - 2 * sd, n_for_hist / 2 + 2 * sd, color="k", alpha=0.08, label="±2σ (binomial)")
    a2.set_xlabel("sifted key length"); a2.set_ylabel("number of runs")
    a2.set_title(f"(b) Sifted length over {len(sub)} runs (N = {n_for_hist:,})"); a2.legend()
    fig.tight_layout()
    return fig


def plot_qber_ideal(runs_a: pd.DataFrame, summary_a: pd.DataFrame):
    fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(14, 4.2))
    sns.stripplot(data=runs_a, x="n_qubits", y="qber_sifted", ax=a1, color="#1f77b4", size=5, jitter=0.15)
    a1.set_ylim(-0.02, 0.3); a1.axhline(0, color="k", lw=0.8)
    a1.set_xlabel("transmitted qubits N"); a1.set_ylabel("QBER of sifted key")
    a1.set_title(f"(a) Ideal BB84: QBER of every run\n(max over {len(runs_a)} runs = {runs_a.qber_sifted.max():.3f})")
    x = np.arange(len(summary_a))
    a2.bar(x - 0.2, summary_a.mean_raw_agreement, 0.4, label="all transmissions (raw)", color="#9ecae1", edgecolor="#333")
    a2.bar(x + 0.2, 1 - summary_a.mean_qber_sifted, 0.4, label="sifted key", color="#74c476", edgecolor="#333")
    a2.set_xticks(x, [f"{int(n):,}" for n in summary_a.n_qubits]); a2.set_ylim(0, 1.3)
    a2.axhline(0.75, color="#555", ls=":", lw=1)
    a2.set_xlabel("transmitted qubits N"); a2.set_ylabel("bit agreement rate"); a2.legend(loc="upper center", ncol=2, fontsize=8.5)
    a2.set_title("(b) Bit agreement: raw vs sifted")
    a3.errorbar(summary_a.n_qubits, summary_a.std_sifting_efficiency, fmt="o-", label="measured std over runs", color="#1f77b4")
    a3.plot(summary_a.n_qubits, summary_a.std_theory_binomial, "k--", label=r"binomial $\sqrt{0.25/N}$")
    a3.set_xscale("log"); a3.set_yscale("log"); a3.set_xlabel("transmitted qubits N"); a3.set_ylabel("std of sifting efficiency")
    a3.set_title("(c) Finite-size fluctuation of the sifting rate"); a3.legend()
    fig.tight_layout()
    return fig


# =============================================================================
# 6./7. intercept-resend
# =============================================================================
def plot_qber_attack_hist(runs_b: pd.DataFrame, probs=(0.0, 0.5, 1.0)):
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    for f, c in zip(probs, ("#2ca02c", "#ff7f0e", "#d62728")):
        d = runs_b[np.isclose(runs_b.attack_probability, f)]
        ax.hist(d.qber_sifted, bins=np.linspace(0, 0.3, 61), alpha=0.65, color=c, edgecolor="white",
                label=f"attack probability {f:.1f}  (mean {d.qber_sifted.mean():.3f})")
        ax.axvline(f / 4, color=c, ls="--", lw=1.3)
    ax.axvline(THRESHOLD, color="k", ls=":", lw=1.5, label=f"abort threshold {THRESHOLD:.2f} (illustrative)")
    ax.set_xlabel("QBER of the sifted key"); ax.set_ylabel("number of runs")
    ax.set_title("QBER distribution per run; dashed lines = theory f/4")
    ax.legend()
    return fig


def plot_qber_vs_attack(runs_b: pd.DataFrame, summary_b: pd.DataFrame, corr: pd.DataFrame):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.6))
    rng = np.random.default_rng(0)
    a1.scatter(runs_b.attack_probability + rng.normal(0, 0.006, len(runs_b)), runs_b.qber_sifted, s=8, alpha=0.3, color="#888", label="individual runs")
    a1.errorbar(summary_b.attack_probability, summary_b.qber_mean, yerr=2 * summary_b.qber_std, fmt="o", color="#d62728",
                capsize=3, label="mean over runs ± 2 std (run-to-run spread)")
    xs = np.linspace(0, 1, 50)
    a1.plot(xs, xs / 4, "k--", label="theory  QBER = f/4")
    a1.plot(xs, corr.intercept[0] + corr.slope[0] * xs, color="#1f77b4", lw=1.2, label=f"fit: slope {corr.slope[0]:.4f} ± {corr.slope_stderr[0]:.4f}")
    a1.axhline(THRESHOLD, color="k", ls=":", lw=1.2)
    a1.text(0.02, THRESHOLD + 0.004, "illustrative abort threshold", fontsize=8)
    a1.set_xlabel("interception probability f"); a1.set_ylabel("QBER of sifted key")
    a1.set_title(f"(a) QBER vs interception probability (Pearson r = {corr.pearson_r[0]:.4f})"); a1.legend(loc="upper left", fontsize=8.5)
    a2.plot(summary_b.attack_probability, summary_b.fidelity_mean, "o-", color="#1f77b4", label="state fidelity at Bob (measured)")
    a2.plot(summary_b.attack_probability, summary_b.fidelity_theory, "k--", label="theory 1 - f/4")
    a2.plot(summary_b.attack_probability, summary_b.detected_vs_baseline_rate, "s-", color="#d62728", label="runs flagged (excess over 1 % baseline)")
    a2.plot(summary_b.attack_probability, summary_b.abort_rate_at_threshold, "^-", color="#ff7f0e", label="runs aborted (QBER > 11 %)")
    a2.set_xlabel("interception probability f"); a2.set_ylabel("fidelity / fraction of runs")
    a2.set_title("(b) Disturbance and detection"); a2.legend(fontsize=8.5, loc="center right")
    fig.tight_layout()
    return fig


# =============================================================================
# 8. noise
# =============================================================================
def plot_qber_vs_noise(summary_c: pd.DataFrame):
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 9))
    a1, a2, a3, a4 = axes.ravel()
    for kind, d in summary_c.groupby("noise_type", sort=False):
        c = PALETTE[kind]
        a1.errorbar(d.noise_level, d.qber_mean, yerr=d.qber_std, fmt="o", ms=4, color=c, capsize=2, label=f"{NICE[kind]} (simulated)")
        a1.plot(d.noise_level, d.qber_theory, "-", color=c, lw=1, alpha=0.7)
    a1.axhline(THRESHOLD, color="k", ls=":"); a1.text(0.005, THRESHOLD + 0.004, "illustrative abort threshold", fontsize=8)
    a1.text(0.395, 0.015, "bit flip, phase flip and\ndepolarizing coincide\n(QBER = p/2)", fontsize=8.5, ha="right", va="bottom", color="#333",
            bbox=dict(boxstyle="round", fc="white", ec="#aaa"))
    a1.set_xlabel("noise parameter p (flip prob. / depolarizing λ / read-out prob.)"); a1.set_ylabel("QBER of sifted key")
    a1.set_title("(a) QBER vs channel noise (lines = analytic model)"); a1.legend(fontsize=8.5)
    for i, kind in enumerate(("bit_flip", "phase_flip", "depolarizing")):
        d = summary_c[summary_c.noise_type == kind]
        lw = 4.5 - 1.5 * i          # thicker lines underneath so overlapping curves stay visible
        a2.plot(d.noise_level, d.qber_z_mean, "o-", color=PALETTE[kind], ms=4, lw=lw, label=f"{NICE[kind]}: Z-basis")
        a2.plot(d.noise_level, d.qber_x_mean, "s--", color=PALETTE[kind], ms=4, mfc="white", lw=lw, label=f"{NICE[kind]}: X-basis")
    a2.set_xlabel("noise parameter p"); a2.set_ylabel("basis-resolved QBER")
    a2.set_title("(b) Different noise types leave different basis signatures"); a2.legend(fontsize=7.5, ncol=2)
    for kind, d in summary_c.groupby("noise_type", sort=False):
        a3.plot(d.noise_level, d.fidelity_mean, "o", ms=4, color=PALETTE[kind], label=f"{NICE[kind]} (measured)")
        a3.plot(d.noise_level, d.fidelity_exact, "-", color=PALETTE[kind], lw=1, alpha=0.7)
    a3.text(0.01, 0.815, "bit flip, phase flip and depolarizing coincide\n(average over the four BB84 states: F = 1 - p/2);\nread-out error does not change the state", fontsize=8.5,
            bbox=dict(boxstyle="round", fc="white", ec="#aaa"))
    a3.set_xlabel("noise parameter p"); a3.set_ylabel("mean fidelity with Alice's state")
    a3.set_title("(c) State fidelity at Bob (lines = exact Kraus result)"); a3.legend(fontsize=8, loc="center left")
    for kind, d in summary_c.groupby("noise_type", sort=False):
        a4.plot(d.noise_level, d.asym_key_fraction, "o-", ms=4, color=PALETTE[kind], label=NICE[kind])
    a4.set_xlabel("noise parameter p"); a4.set_ylabel("asymptotic key fraction (illustrative)")
    a4.set_title(r"(d) Asymptotic fraction $\max(0,1-2h(Q))$: where key could still exist"); a4.legend(fontsize=8.5)
    fig.tight_layout()
    return fig


# =============================================================================
# 9. attack vs noise
# =============================================================================
def plot_attack_vs_noise(grid: pd.DataFrame, scenarios: pd.DataFrame):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 5.2), gridspec_kw={"width_ratios": [1.25, 1]})
    piv = grid.pivot(index="depolarizing", columns="attack_probability", values="qber_mean")
    sns.heatmap(piv, ax=a1, cmap="viridis", annot=True, fmt=".2f", annot_kws={"fontsize": 7}, cbar_kws={"label": "mean QBER"})
    a1.invert_yaxis()
    xs = np.arange(piv.shape[1]) + 0.5
    cs = a1.contour(xs, np.arange(piv.shape[0]) + 0.5, piv.values, levels=[THRESHOLD], colors="white", linewidths=2.5)
    a1.clabel(cs, fmt={THRESHOLD: "abort threshold"}, fontsize=8)
    a1.set_xlabel("interception probability f"); a1.set_ylabel("depolarizing parameter λ")
    a1.set_title("(a) QBER landscape: attack and noise produce the same observable")
    a1.set_xticklabels([f"{v:.1f}" for v in piv.columns]); a1.set_yticklabels([f"{v:.2f}" for v in piv.index], rotation=0)
    x = np.arange(len(scenarios))
    a2.bar(x, scenarios.qber_mean, yerr=scenarios.qber_std * 2, color=["#2ca02c", "#d62728", "#ff7f0e", "#9467bd"], edgecolor="#333", capsize=4)
    a2.scatter(x, scenarios.qber_theory, marker="D", color="k", zorder=5, label="analytic expectation")
    for i, (q, a) in enumerate(zip(scenarios.qber_mean, scenarios.abort_rate)):
        a2.text(i, q + 0.022, f"abort {a:.0%}", ha="center", fontsize=8.5)
    a2.axhline(THRESHOLD, color="k", ls=":")
    ticks = {"No attack, ideal channel": "No attack\n(ideal channel)", "Full intercept-resend": "Full\nintercept-resend",
             "Noisy channel (depol. 0.10)": "Noisy channel\n(depol. 0.10)", "Attack + noise": "Attack\n+ noise"}
    a2.set_xticks(x, [ticks.get(s, s) for s in scenarios.scenario], fontsize=8.5)
    a2.set_ylim(0, 0.34)
    a2.set_ylabel("QBER of sifted key (mean ± 2 std over runs)"); a2.set_title("(b) Four scenarios"); a2.legend(loc="center left", fontsize=9)
    fig.tight_layout()
    return fig


# =============================================================================
# 10. BB84 vs B92
# =============================================================================
_SHORT = {"Ideal": "Ideal", "Depolarizing 0.10": "Depol.\n0.10", "Read-out error 0.05": "Read-out\n0.05",
          "Full intercept-resend": "Full\nattack", "Partial attack 0.3 + depol. 0.05": "Partial 0.3\n+ depol."}


def plot_protocol_comparison(summary_e: pd.DataFrame):
    df = summary_e.copy()
    df["scenario_short"] = df.scenario.map(_SHORT)
    panels = [("sifting_efficiency", "Sifting efficiency (sifted / sent)"), ("n_sifted", "Sifted key length (bits)"),
              ("qber_mean", "QBER of sifted key"), ("qubits_per_sifted_bit", "Qubits sent per sifted bit"),
              ("classical_bits_per_sifted_bit", "Classical sifting bits per sifted bit"), ("runtime_ms", "Simulation run time (ms)")]
    fig, axes = plt.subplots(2, 3, figsize=(15, 8))
    for ax, (col, title) in zip(axes.ravel(), panels):
        sns.barplot(data=df, x="scenario_short", y=col, hue="protocol", ax=ax, palette=PALETTE, edgecolor="#333")
        ax.set_title(title); ax.set_xlabel(""); ax.set_ylabel("")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    for ax in axes.ravel():
        leg = ax.get_legend()
        if leg:
            leg.remove()
    fig.suptitle("BB84 vs B92 (metrics defined for both protocols; run time = simulator time, not hardware)", y=1.0, fontsize=12)
    fig.tight_layout()
    fig.legend(handles, labels, loc="upper right", bbox_to_anchor=(0.995, 1.0), ncol=2, title="protocol")
    return fig


# =============================================================================
# 11. finite-sample
# =============================================================================
def plot_finite_sample(summary_f: pd.DataFrame, runs_f: pd.DataFrame):
    fig, axes = plt.subplots(2, 2, figsize=(13, 9.2))
    a1, a2, a3, a4 = axes.ravel()
    cols = dict(zip(summary_f.scenario.unique(), ["#2ca02c", "#ff7f0e", "#d62728"]))
    short = {s: s.split(" (")[0] for s in cols}
    for s, d in summary_f.groupby("scenario", sort=False):
        a1.plot(d.mean_n_sample, d.ci_width_mean, "o-", color=cols[s], label=short[s])
    ref = summary_f[summary_f.scenario.str.startswith("Full")]
    x = ref.mean_n_sample.values
    a1.plot(x, ref.ci_width_mean.values[-1] * np.sqrt(x[-1] / x), "k:", label=r"$\propto 1/\sqrt{n}$ guide")
    a1.set_xscale("log"); a1.set_yscale("log"); a1.set_xlabel("bits in parameter-estimation sample n"); a1.set_ylabel("mean 95 % CI width")
    a1.set_title("(a) CI width: $\\propto 1/\\sqrt{n}$ with errors, $\\propto 1/n$ with none"); a1.legend(fontsize=8.5)
    for s, d in summary_f.groupby("scenario", sort=False):
        if d.true_qber.iloc[0] > 0:
            a2.plot(d.mean_n_sample, d.qber_estimate_std, "o-", color=cols[s], label=f"{short[s]}: simulated")
            a2.plot(d.mean_n_sample, d.std_theory_binomial, "--", color=cols[s], alpha=0.8)
    a2.set_xscale("log"); a2.set_yscale("log"); a2.set_xlabel("bits in sample n"); a2.set_ylabel("std of QBER estimate")
    a2.set_title("(b) Estimator spread (dashed: binomial $\\sqrt{q(1-q)/n}$)"); a2.legend(fontsize=8.5)
    d = runs_f[runs_f.scenario.str.startswith("Full")]
    a3.scatter(d.n_qubits * (1 + np.random.default_rng(1).normal(0, 0.03, len(d))), d.qber_estimate, s=6, alpha=0.25, color="#d62728")
    m = d.groupby("n_qubits").qber_estimate.agg(["mean", "std"])
    a3.errorbar(m.index, m["mean"], yerr=2 * m["std"], fmt="ko-", capsize=3, label="mean ± 2 std")
    a3.axhline(0.25, color="k", ls="--", lw=1, label="true QBER of this scenario (0.25)")
    a3.axhline(THRESHOLD, color="k", ls=":", label="abort threshold")
    a3.set_xscale("log"); a3.set_xlabel("transmitted qubits N"); a3.set_ylabel("QBER estimate from sample")
    a3.set_title("(c) Finite-sample scatter of the estimate under full attack"); a3.legend(fontsize=8.5)
    for s, dd in summary_f.groupby("scenario", sort=False):
        a4.plot(dd.n_qubits, dd.abort_rate, "o-", color=cols[s], label=f"{short[s]}: abort if estimate > 11 %")
        a4.plot(dd.n_qubits, dd.abort_rate_conservative, "s--", color=cols[s], mfc="white", alpha=0.8,
                label=f"{short[s]}: abort if CI upper > 11 %")
    a4.set_xscale("log"); a4.set_xlabel("transmitted qubits N"); a4.set_ylabel("fraction of runs aborted")
    a4.set_title("(d) Decision errors vs transmission size"); a4.legend(fontsize=7, ncol=1)
    fig.tight_layout()
    return fig


# =============================================================================
# 12. robustness
# =============================================================================
def plot_robustness(out_d: dict):
    fig, axes = plt.subplots(2, 2, figsize=(13, 9.2))
    a1, a2, a3, a4 = axes.ravel()
    p = out_d["power"]
    for N, d in p.groupby("n_qubits"):
        a1.errorbar(d.attack_probability, d.detection_rate, yerr=[d.detection_rate - d.ci_low, d.ci_high - d.detection_rate],
                    fmt="o-", capsize=3, label=f"N = {int(N):,}")
    a1.axhline(0.05, color="k", ls=":", lw=1)
    a1.set_xlabel("interception probability f"); a1.set_ylabel("detection rate (excess over calibrated baseline)")
    a1.set_title("(a) Detection power with a KNOWN noise baseline (α = 0.05)"); a1.legend()
    m = out_d["miscalibration"]
    a2.bar([f"λ = {l:.2f}" for l in m.true_depolarizing], m.false_alarm_rate_no_eve, color="#ff7f0e", edgecolor="#333",
           yerr=[m.false_alarm_rate_no_eve - m.ci_low, m.ci_high - m.false_alarm_rate_no_eve], capsize=4)
    a2.set_ylim(0, 1.1); a2.set_ylabel("false alarm rate (NO eavesdropper)")
    a2.set_title(f"(b) Same test if the noise is {m.assumed_baseline_qber.iloc[0]:.0%}-calibrated but actually larger")
    for i, (v, q) in enumerate(zip(m.false_alarm_rate_no_eve, m.true_qber_theory)):
        a2.text(i, v + 0.03, f"true QBER {q:.1%}", ha="center", fontsize=8.5)
    s = out_d["symmetry"]
    colors = ["#d62728", "#1b9e77", "#d95f02", "#7570b3"]
    a3.bar(range(len(s)), s.asymmetry_detection_rate, color=colors, edgecolor="#333")
    a3.set_xticks(range(len(s)), [x.replace(" (", "\n(") for x in s.scenario], fontsize=8.5)
    for i, (r, q) in enumerate(zip(s.asymmetry_detection_rate, s.mean_qber)):
        a3.text(i, r + 0.02, f"QBER {q:.1%}\n{r:.0%} flagged", ha="center", fontsize=8.5)
    a3.set_ylim(0, 1.25); a3.set_ylabel("fraction of runs with QBER_Z ≠ QBER_X (α = 0.05)")
    a3.set_title("(c) Basis-resolved test, scenarios matched to ~10 % QBER")
    for f, d in out_d["roc"].groupby("attack_probability"):
        auc = out_d["auc"].set_index("attack_probability").loc[f, "auc"]
        a4.plot(d.fpr, d.tpr, label=f"Eve f = {f:.1f}  (AUC {auc:.3f})")
    a4.plot([0, 1], [0, 1], "k:", lw=1)
    a4.set_xlabel("false-positive rate"); a4.set_ylabel("true-positive rate"); a4.legend(loc="lower right")
    a4.set_title("(d) ROC: detecting Eve on top of calibrated noise")
    fig.tight_layout()
    return fig


# =============================================================================
# E91
# =============================================================================
def plot_e91(summary_g: pd.DataFrame):
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.5), sharey=True)
    for ax, (sweep, xlabel) in zip(axes, (("depolarizing", "depolarizing noise λ on Bob's qubit"), ("intercept_resend", "interception probability f"))):
        d = summary_g[summary_g.sweep == sweep]
        ax.errorbar(d.level, d.S_mean, yerr=2 * d.S_std, fmt="o", color="#1f77b4", capsize=3, label="simulated CHSH S (mean ± 2 std)")
        ax.plot(d.level, d.S_theory, "k--", label="analytic expectation")
        ax.axhline(2.0, color="#d62728", lw=1.5, label="classical bound |S| = 2")
        ax.axhline(2 * np.sqrt(2), color="#2ca02c", lw=1.2, ls="-.", label=r"quantum bound $2\sqrt{2}$")
        ax.set_xlabel(xlabel); ax.set_title(f"CHSH value vs {sweep.replace('_', '-')}")
    axes[0].set_ylabel("CHSH parameter S"); axes[0].legend(fontsize=8.5)
    fig.tight_layout()
    return fig


# =============================================================================
# supplementary validation figure: confidence-interval coverage
# =============================================================================
def plot_coverage_validation(cells_f2: pd.DataFrame, f_table: pd.DataFrame):
    """Exact coverage of the implemented Clopper-Pearson interval vs what Experiment F (200 runs) and the larger
    supplementary run (F2) observed.  Error bars: +/- 2 binomial standard errors of the *observed* coverage."""
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), sharey=True)
    f_inf = f_table[f_table.true_qber > 0]
    for ax, (name, g) in zip(axes, cells_f2.groupby("scenario", sort=False)):
        ax.plot(g.n_qubits, g.exact_coverage, "k-", lw=2, label="exact coverage (binomial summation)")
        fe = f_inf[f_inf.scenario == name]
        se = np.sqrt(np.maximum(g.exact_coverage.values * (1 - g.exact_coverage.values), 1e-12) / 200)
        ax.errorbar(fe.n_qubits * 0.93, fe.coverage, yerr=2 * se, fmt="s", color="#d62728", capsize=3, label="Experiment F (200 runs / cell)")
        ax.errorbar(g.n_qubits * 1.07, g.observed_coverage, yerr=2 * np.sqrt(np.maximum(g.exact_coverage * (1 - g.exact_coverage), 1e-12) / g.runs),
                    fmt="o", color="#1f77b4", capsize=3, label="supplementary run F2 (600-2000 runs / cell)")
        ax.axhline(0.95, color="k", ls="--", lw=1, label="nominal 0.95")
        ax.set_xscale("log"); ax.set_xlabel("transmitted qubits N"); ax.set_title(name.split(" (")[0] + f"  (true QBER {g.true_qber.iloc[0]:.2f})")
    axes[0].set_ylabel("coverage of the 95 % Clopper-Pearson interval"); axes[0].legend(fontsize=8.5, loc="lower left")
    fig.suptitle("Exact coverage of the implemented interval is >= 0.95 in every cell; Experiment F deviations are consistent with sampling noise", y=1.02, fontsize=11)
    fig.tight_layout()
    return fig
