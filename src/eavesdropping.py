r"""Eavesdropper (Eve) models.

Intercept-resend attack
-----------------------
For each transmitted qubit, independently with probability ``probability``, Eve

1. intercepts it,
2. chooses a measurement basis (uniformly at random for the standard attack),
3. measures it (projective Z measurement after an optional Hadamard),
4. **prepares a fresh replacement qubit** from her outcome and basis, and
5. forwards the replacement to Bob.

Because Eve cannot clone the unknown state (no-cloning theorem) and a measurement in
the wrong basis yields a random outcome *and* disturbs the state, her replacement
differs from Alice's state with finite probability.  For BB84 under a full random-basis
attack this induces an expected QBER of 25 % on the sifted key.  That number is **not**
used by the simulation; it emerges from the quantum mechanics of the circuits and is
only compared against afterwards (see :mod:`src.theory`).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np

from .quantum_states import H, X
from .simulator import BatchStateVector

STRATEGIES = ("random", "z", "x")


@dataclass
class EveRecord:
    """What Eve did and learned, per transmitted qubit (entries valid only where ``attacked``)."""
    attacked: np.ndarray   # bool (N,)
    bases: np.ndarray      # int8 (N,)  basis Eve measured in
    outcomes: np.ndarray   # int8 (N,)  her measurement outcome


@dataclass(frozen=True)
class InterceptResendEve:
    """Intercept-resend eavesdropper.

    Parameters
    ----------
    probability : fraction of qubits attacked (0 = no attack, 1 = full attack); each qubit
        is attacked independently.
    strategy : ``"random"`` (uniformly random basis, the standard attack), or the fixed
        bases ``"z"`` / ``"x"``.
    """
    probability: float = 1.0
    strategy: str = "random"

    def __post_init__(self):
        if not 0.0 <= self.probability <= 1.0:
            raise ValueError("probability must lie in [0, 1]")
        if self.strategy not in STRATEGIES:
            raise ValueError(f"strategy must be one of {STRATEGIES}")

    # -- decisions (pure functions of pre-drawn random numbers) ---------------------
    def attacked_mask(self, u_mask: np.ndarray) -> np.ndarray:
        """Qubit is attacked iff ``u < probability`` (so p=1 attacks all, p=0 none, and the
        attacked set grows monotonically with p for fixed ``u``)."""
        return np.asarray(u_mask) < self.probability

    def choose_bases(self, raw_bases: np.ndarray) -> np.ndarray:
        raw = np.asarray(raw_bases, dtype=np.int8)
        if self.strategy == "random":
            return raw
        return np.full_like(raw, 0 if self.strategy == "z" else 1)

    # -- the attack on a batched register -------------------------------------------
    def attack(self, reg: BatchStateVector, u_mask: np.ndarray, raw_bases: np.ndarray,
               u_measure: np.ndarray, qubit: int = 0) -> EveRecord:
        """Intercept-measure-resend on ``qubit`` of every attacked register (in place)."""
        mask = self.attacked_mask(u_mask)
        bases = self.choose_bases(raw_bases)
        in_x = mask & (bases == 1)
        # (2)-(3) measure in the chosen basis: H maps the X basis onto the Z basis
        reg.apply_gate(H, qubit, in_x)
        outcomes = reg.measure(qubit, u_measure, mask)
        # (4) prepare the replacement state |outcome> in the chosen basis from scratch:
        reg.reset(qubit, outcomes, mask)              # back to |0>
        reg.apply_gate(X, qubit, mask & (outcomes == 1))   # X^outcome |0>
        reg.apply_gate(H, qubit, in_x)                # H^basis
        return EveRecord(attacked=mask, bases=bases.astype(np.int8), outcomes=outcomes)


def eve_error_rate(record: Optional[EveRecord], alice_bits: np.ndarray, sift_mask: np.ndarray) -> float:
    """Eve's bit-guess error rate on *sifted* positions she attacked (her guess = her outcome).

    Returns ``nan`` when there are no such positions.  For the random-basis attack the
    value is about 0.25: she is right with certainty when her basis matches Alice's
    (prob. 1/2) and right half the time otherwise.
    """
    if record is None:
        return float("nan")
    sel = record.attacked & np.asarray(sift_mask, dtype=bool)
    if not sel.any():
        return float("nan")
    return float(np.mean(record.outcomes[sel] != np.asarray(alice_bits)[sel]))
