r"""BB84 quantum key distribution (Bennett & Brassard, 1984).

Protocol stages and where they live in Q-SHIELD
-----------------------------------------------
1. **Quantum transmission** - Alice prepares :math:`H^{a}X^{x}|0\rangle` (``x`` random bit,
   ``a`` random basis), the qubit passes through the link (optional Eve, noise), Bob applies
   :math:`H^{b}` and measures in Z.  Implemented by :class:`~src.quantum_channel.QuantumLink`.
2. **Basis reconciliation / sifting** - the bases are compared over a public authenticated
   channel; positions with :math:`a\neq b` are discarded (:func:`sift_keys`).
3. **Parameter estimation** - a random subset of the sifted key is publicly compared to
   estimate the QBER; those bits are discarded (:func:`src.security_analysis.parameter_estimation_split`).
4. **Information reconciliation (error correction)** - *not implemented*.
5. **Privacy amplification** - *not implemented*.

The result therefore contains a *sifted key* and a *remaining sifted key* (after
parameter-estimation sampling).  **Neither is a final secret key.**  No final-key object
is produced.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from .eavesdropping import InterceptResendEve, eve_error_rate
from .quantum_channel import ChannelNoise, QuantumLink
from .security_analysis import (DEFAULT_QBER_THRESHOLD, analyze, parameter_estimation_split, qber,
                                SecurityReport)


@dataclass
class BB84Config:
    n_qubits: int = 10_000
    noise: ChannelNoise = field(default_factory=ChannelNoise)
    eve: Optional[InterceptResendEve] = None
    sample_fraction: float = 0.2
    qber_threshold: float = DEFAULT_QBER_THRESHOLD
    engine: str = "batched"            # "batched" or "circuit"
    seed: Optional[int] = 0
    track_fidelity: bool = False
    confidence: float = 0.95

    def __post_init__(self):
        if self.n_qubits < 1:
            raise ValueError("n_qubits must be >= 1")
        if self.engine not in ("batched", "circuit"):
            raise ValueError("engine must be 'batched' or 'circuit'")


@dataclass
class BB84Result:
    config: BB84Config
    # transmission-level data (length N)
    alice_bits: np.ndarray
    alice_bases: np.ndarray
    bob_bases: np.ndarray
    bob_bits: np.ndarray
    sift_mask: np.ndarray
    # sifted keys (length n_sifted)
    alice_sifted_key: np.ndarray
    bob_sifted_key: np.ndarray
    sifted_bases: np.ndarray
    # parameter estimation
    sample_idx: np.ndarray
    alice_remaining_key: np.ndarray   # sifted key left after sampling; NOT error-corrected or privacy-amplified
    bob_remaining_key: np.ndarray
    security: SecurityReport
    # scalars
    n_sent: int
    n_sifted: int
    sifting_efficiency: float
    raw_agreement_rate: float          # agreement over ALL transmissions (mismatched bases included)
    key_agreement_rate: float          # agreement over the sifted key
    qber_sifted: float                 # "oracle" QBER over the whole sifted key (simulation knows both keys)
    qber_z: float                      # oracle QBER restricted to Z-basis sifted positions
    qber_x: float
    errors_z: int
    n_z: int
    errors_x: int
    n_x: int
    mean_fidelity: float
    eve_error_rate: float
    runtime_s: float
    eve_record: object = None

    @property
    def aborted(self) -> bool:
        return self.security.abort

    def summary(self) -> dict:
        sec = self.security
        return {
            "n_sent": self.n_sent, "n_sifted": self.n_sifted,
            "sifting_efficiency": self.sifting_efficiency,
            "raw_agreement_rate": self.raw_agreement_rate,
            "key_agreement_rate": self.key_agreement_rate,
            "qber_sifted": self.qber_sifted, "qber_z": self.qber_z, "qber_x": self.qber_x,
            "errors_z": self.errors_z, "n_z": self.n_z, "errors_x": self.errors_x, "n_x": self.n_x,
            "n_sample": sec.n_sample, "sample_errors": sec.sample_errors,
            "qber_estimate": sec.qber_estimate, "ci_low": sec.ci_low, "ci_high": sec.ci_high,
            "remaining_key_length": int(len(self.alice_remaining_key)),
            "abort": sec.abort, "mean_fidelity": self.mean_fidelity,
            "eve_error_rate": self.eve_error_rate, "runtime_s": self.runtime_s,
            "asymptotic_key_fraction": sec.asymptotic_key_fraction,
            "asymptotic_key_fraction_conservative": sec.asymptotic_key_fraction_conservative,
        }


def sift_keys(alice_bits, alice_bases, bob_bases, bob_bits):
    """Basis reconciliation: keep positions where Alice's and Bob's bases coincide.

    Returns ``(mask, alice_sifted, bob_sifted, sifted_bases)``.
    """
    alice_bits, alice_bases = np.asarray(alice_bits), np.asarray(alice_bases)
    bob_bases, bob_bits = np.asarray(bob_bases), np.asarray(bob_bits)
    mask = alice_bases == bob_bases
    return mask, alice_bits[mask], bob_bits[mask], alice_bases[mask]


def _rng(seed) -> np.random.Generator:
    return seed if isinstance(seed, np.random.Generator) else np.random.default_rng(seed)


def run_bb84(config: Optional[BB84Config] = None, rng: Optional[np.random.Generator] = None, **overrides) -> BB84Result:
    """Run one complete BB84 session (quantum transmission, sifting, parameter estimation).

    Keyword ``overrides`` replace fields of ``config`` (e.g. ``run_bb84(n_qubits=1000, seed=3)``).
    ``rng`` may be passed to share one random stream across several sessions.
    """
    cfg = config or BB84Config()
    if overrides:
        cfg = BB84Config(**{**cfg.__dict__, **overrides})
    rng = rng or _rng(cfg.seed)
    t0 = time.perf_counter()
    n = cfg.n_qubits

    # --- Alice: random bits and bases
    alice_bits = rng.integers(0, 2, n, dtype=np.int8)
    alice_bases = rng.integers(0, 2, n, dtype=np.int8)
    # --- Bob: random bases
    bob_bases = rng.integers(0, 2, n, dtype=np.int8)

    # --- quantum transmission (Alice prepares, [Eve], channel, Bob measures)
    link = QuantumLink(cfg.noise, cfg.eve)
    rec = link.transmit(alice_bits == 1, alice_bases == 1, bob_bases, rng,
                        engine=cfg.engine, track_fidelity=cfg.track_fidelity)
    bob_bits = rec.bob_bits

    # --- sifting
    mask, a_sift, b_sift, sift_bases = sift_keys(alice_bits, alice_bases, bob_bases, bob_bits)
    n_sifted = int(mask.sum())

    # --- parameter estimation
    sample_idx, sample_errors, a_rem, b_rem = parameter_estimation_split(a_sift, b_sift, cfg.sample_fraction, rng)
    sec = analyze(n, n_sifted, len(sample_idx), sample_errors, cfg.qber_threshold, cfg.confidence)

    zmask = sift_bases == 0
    errs = a_sift != b_sift
    return BB84Result(
        config=cfg, alice_bits=alice_bits, alice_bases=alice_bases, bob_bases=bob_bases, bob_bits=bob_bits,
        sift_mask=mask, alice_sifted_key=a_sift, bob_sifted_key=b_sift, sifted_bases=sift_bases,
        sample_idx=sample_idx, alice_remaining_key=a_rem, bob_remaining_key=b_rem, security=sec,
        n_sent=n, n_sifted=n_sifted, sifting_efficiency=n_sifted / n,
        raw_agreement_rate=float(np.mean(alice_bits == bob_bits)),
        key_agreement_rate=float(1.0 - qber(a_sift, b_sift)) if n_sifted else float("nan"),
        qber_sifted=qber(a_sift, b_sift),
        qber_z=float(errs[zmask].mean()) if zmask.any() else float("nan"),
        qber_x=float(errs[~zmask].mean()) if (~zmask).any() else float("nan"),
        errors_z=int(errs[zmask].sum()), n_z=int(zmask.sum()),
        errors_x=int(errs[~zmask].sum()), n_x=int((~zmask).sum()),
        mean_fidelity=rec.mean_fidelity,
        eve_error_rate=eve_error_rate(rec.eve, alice_bits, mask),
        runtime_s=time.perf_counter() - t0, eve_record=rec.eve,
    )
