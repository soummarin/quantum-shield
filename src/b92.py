r"""B92 quantum key distribution (Bennett, 1992) - two non-orthogonal states.

Encoding
--------
Alice encodes bit 0 as :math:`|0\rangle` and bit 1 as :math:`|+\rangle=H|0\rangle`.  The
states are non-orthogonal, :math:`|\langle 0|+\rangle|^2 = 1/2`, so no measurement can
distinguish them perfectly and unknown copies cannot be made.

Bob's measurement and sifting
-----------------------------
Bob measures each qubit in a random basis (Z or X).

* Z-basis outcome **1** is impossible for :math:`|0\rangle`, so it *conclusively* identifies
  :math:`|+\rangle` -> Bob infers bit **1**.
* X-basis outcome **1** (state :math:`|-\rangle`) is impossible for :math:`|+\rangle`, so it
  conclusively identifies :math:`|0\rangle` -> Bob infers bit **0**.
* Outcome 0 in either basis is inconclusive and discarded.

Bob announces *which positions* were conclusive (not the bit values); Alice keeps those
bits.  With ideal devices the conclusive fraction is 1/4, versus 1/2 for BB84's sifting.

As for BB84, the output is a *sifted key* only (see :mod:`src.bb84` for the stage list).
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from .eavesdropping import InterceptResendEve
from .quantum_channel import ChannelNoise, QuantumLink
from .security_analysis import (DEFAULT_QBER_THRESHOLD, SecurityReport, analyze,
                                parameter_estimation_split, qber)


@dataclass
class B92Config:
    n_qubits: int = 10_000
    noise: ChannelNoise = field(default_factory=ChannelNoise)
    eve: Optional[InterceptResendEve] = None
    sample_fraction: float = 0.2
    qber_threshold: float = DEFAULT_QBER_THRESHOLD
    engine: str = "batched"
    seed: Optional[int] = 0
    track_fidelity: bool = False
    confidence: float = 0.95

    def __post_init__(self):
        if self.n_qubits < 1:
            raise ValueError("n_qubits must be >= 1")


@dataclass
class B92Result:
    config: B92Config
    alice_bits: np.ndarray
    bob_bases: np.ndarray
    bob_outcomes: np.ndarray
    conclusive_mask: np.ndarray
    alice_sifted_key: np.ndarray
    bob_sifted_key: np.ndarray
    sample_idx: np.ndarray
    alice_remaining_key: np.ndarray
    bob_remaining_key: np.ndarray
    security: SecurityReport
    n_sent: int
    n_sifted: int
    sifting_efficiency: float
    qber_sifted: float
    key_agreement_rate: float
    mean_fidelity: float
    runtime_s: float

    def summary(self) -> dict:
        sec = self.security
        return {
            "n_sent": self.n_sent, "n_sifted": self.n_sifted, "sifting_efficiency": self.sifting_efficiency,
            "key_agreement_rate": self.key_agreement_rate, "qber_sifted": self.qber_sifted,
            "n_sample": sec.n_sample, "sample_errors": sec.sample_errors,
            "qber_estimate": sec.qber_estimate, "ci_low": sec.ci_low, "ci_high": sec.ci_high,
            "remaining_key_length": int(len(self.alice_remaining_key)), "abort": sec.abort,
            "mean_fidelity": self.mean_fidelity, "runtime_s": self.runtime_s,
        }


def b92_sift(alice_bits, bob_bases, bob_outcomes):
    """Conclusive-result sifting.  Returns ``(mask, alice_key, bob_key)``.

    Bob's inferred bit is ``1 - basis``: a conclusive Z-basis (basis 0) detection means
    Alice sent :math:`|+\\rangle` (bit 1); a conclusive X-basis detection means :math:`|0\\rangle` (bit 0).
    """
    alice_bits, bob_bases = np.asarray(alice_bits), np.asarray(bob_bases)
    mask = np.asarray(bob_outcomes) == 1
    return mask, alice_bits[mask], (1 - bob_bases[mask]).astype(np.int8)


def run_b92(config: Optional[B92Config] = None, rng: Optional[np.random.Generator] = None, **overrides) -> B92Result:
    cfg = config or B92Config()
    if overrides:
        cfg = B92Config(**{**cfg.__dict__, **overrides})
    rng = rng or (np.random.default_rng(cfg.seed))
    t0 = time.perf_counter()
    n = cfg.n_qubits

    alice_bits = rng.integers(0, 2, n, dtype=np.int8)
    bob_bases = rng.integers(0, 2, n, dtype=np.int8)

    link = QuantumLink(cfg.noise, cfg.eve)
    # B92 preparation: |0> for bit 0, H|0> = |+> for bit 1  ->  prep_x = 0, prep_h = bit
    rec = link.transmit(np.zeros(n, dtype=bool), alice_bits == 1, bob_bases, rng,
                        engine=cfg.engine, track_fidelity=cfg.track_fidelity)

    mask, a_key, b_key = b92_sift(alice_bits, bob_bases, rec.bob_bits)
    n_sifted = int(mask.sum())
    sample_idx, sample_errors, a_rem, b_rem = parameter_estimation_split(a_key, b_key, cfg.sample_fraction, rng)
    sec = analyze(n, n_sifted, len(sample_idx), sample_errors, cfg.qber_threshold, cfg.confidence)
    return B92Result(
        config=cfg, alice_bits=alice_bits, bob_bases=bob_bases, bob_outcomes=rec.bob_bits, conclusive_mask=mask,
        alice_sifted_key=a_key, bob_sifted_key=b_key, sample_idx=sample_idx,
        alice_remaining_key=a_rem, bob_remaining_key=b_rem, security=sec,
        n_sent=n, n_sifted=n_sifted, sifting_efficiency=n_sifted / n,
        qber_sifted=qber(a_key, b_key),
        key_agreement_rate=float(1 - qber(a_key, b_key)) if n_sifted else float("nan"),
        mean_fidelity=rec.mean_fidelity, runtime_s=time.perf_counter() - t0,
    )
