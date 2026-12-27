"""Build docs/demo/demo.gif from three real BB84 sessions (needs ffmpeg).

Run from the repository root:  python tools/make_demo_gif.py
"""

import subprocess
import sys
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.bb84 import run_bb84
from src.eavesdropping import InterceptResendEve

N_QUBITS, N_SHOWN, FPS, SEED = 5_000, 14, 10, 2026
REVEAL, CURVE, HOLD = 14, 28, 18  # frames of each part of a scene
SCENES = [("No eavesdropper", 0.0), ("Eve intercepts 50 % of the qubits", 0.5), ("Eve intercepts every qubit", 1.0)]
INK, MUTED, BLUE, RED, GREEN = "#111827", "#9ca3af", "#2563eb", "#dc2626", "#059669"
STATES = {(0, 0): "|0⟩", (1, 0): "|1⟩", (0, 1): "|+⟩", (1, 1): "|−⟩"}


def session(prob):
    eve = InterceptResendEve(probability=prob) if prob else None
    res = run_bb84(n_qubits=N_QUBITS, eve=eve, seed=SEED)
    sent = np.flatnonzero(res.sift_mask) + 1
    errors = np.cumsum(res.alice_sifted_key != res.bob_sifted_key)
    return res, sent, 100 * errors / np.arange(1, len(sent) + 1)


def draw(fig, title, data, frame):
    res, sent, running = data
    fig.clf()
    fig.text(0.04, 0.925, "BB84 quantum key distribution", fontsize=17, weight="bold", color=INK)
    fig.text(0.04, 0.872, title, fontsize=14, color=RED if res.eve_record is not None else GREEN)

    ax = fig.add_axes([0.04, 0.09, 0.45, 0.72])
    ax.set(xlim=(0, 5), ylim=(N_SHOWN + 0.3, -1.6))
    ax.axis("off")
    for x, head in zip((0.5, 1.5, 2.5, 3.5, 4.5), ("Alice sends", "Eve", "Bob basis", "Bob reads", "Result")):
        ax.text(x, -1.0, head, ha="center", fontsize=10, weight="bold", color=INK)
    for i in range(min(frame + 1, N_SHOWN)):
        kept = bool(res.sift_mask[i])
        wrong = kept and res.alice_bits[i] != res.bob_bits[i]
        tapped = res.eve_record is not None and bool(res.eve_record.attacked[i])
        color = INK if kept else MUTED
        ax.text(0.5, i, STATES[int(res.alice_bits[i]), int(res.alice_bases[i])], ha="center", fontsize=12, color=color)
        ax.text(1.5, i, "measures" if tapped else "·", ha="center", fontsize=10, color=RED if tapped else MUTED)
        ax.text(2.5, i, "ZX"[res.bob_bases[i]], ha="center", fontsize=12, color=color)
        ax.text(3.5, i, str(res.bob_bits[i]), ha="center", fontsize=12, color=color)
        label, shade = ("error", RED) if wrong else ("match", GREEN) if kept else ("discarded", MUTED)
        ax.text(4.5, i, label, ha="center", fontsize=11, weight="bold" if kept else "normal", color=shade)

    done = np.clip((frame - REVEAL + 1) / CURVE, 0, 1)
    ax = fig.add_axes([0.58, 0.2, 0.38, 0.56])
    ax.set(xlim=(0, N_QUBITS), ylim=(0, 40), xlabel="Qubits sent", ylabel="Error rate in the sifted key (%)")
    ax.spines[["top", "right"]].set_visible(False)
    limit = 100 * res.config.qber_threshold
    ax.axhline(limit, color=MUTED, ls="--", lw=1.4)
    ax.text(N_QUBITS, limit - 2.2, f"abort limit {limit:.0f} %", ha="right", fontsize=10, color="#6b7280")
    seen = np.searchsorted(sent, done * N_QUBITS, side="right")
    if seen:
        color = RED if res.eve_record is not None else GREEN
        ax.plot(sent[:seen], running[:seen], color=color, lw=2.2)
        ax.set_title(f"{running[seen - 1]:.1f} % errors after {int(done * N_QUBITS):,} qubits", fontsize=13, color=color)
    if done == 1:
        verdict = "Key rejected: eavesdropping suspected" if res.aborted else "Key accepted"
        fig.text(0.77, 0.055, verdict, ha="center", fontsize=12, weight="bold", color="white",
                 bbox={"boxstyle": "round,pad=0.5", "fc": RED if res.aborted else GREEN, "ec": "none"})


def main():
    out = ROOT / "docs" / "demo" / "demo.gif"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(9.6, 5.6), dpi=100, facecolor="white")
    with tempfile.TemporaryDirectory() as tmp:
        k = 0
        for title, prob in SCENES:
            data = session(prob)
            sec = data[0].security
            print(f"{title}: QBER {data[2][-1]:.2f} %, sample estimate {100 * sec.qber_estimate:.2f} %, abort={sec.abort}")
            for frame in range(REVEAL + CURVE + HOLD):
                draw(fig, title, data, frame)
                fig.savefig(f"{tmp}/{k:04d}.png")
                k += 1
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{tmp}/%04d.png", "-vf",
                        "split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse=dither=none:diff_mode=rectangle",
                        "-loop", "0", str(out)], check=True)
    print(f"{out.relative_to(ROOT)}: {out.stat().st_size // 1024} KB, {k / FPS:.0f} s")


if __name__ == "__main__":
    main()
