r"""Educational E91-style (Ekert, 1991) entanglement-based key distribution with CHSH test.

A source emits Bell pairs :math:`|\Phi^+\rangle=(|00\rangle+|11\rangle)/\sqrt2`.  Alice keeps
qubit 0 and sends qubit 1 to Bob.  Each side measures its qubit along a randomly chosen
direction in the X-Z plane (implemented as :math:`R_y(-\theta)` followed by a Z measurement):

* Alice: :math:`a\in\{0,\ \pi/4,\ \pi/2\}`,  Bob: :math:`b\in\{\pi/4,\ \pi/2,\ 3\pi/4\}`.
* For :math:`|\Phi^+\rangle` the correlation is :math:`E(a,b)=\cos(a-b)`.
* **Key pairs**: the two coinciding settings :math:`(\pi/4,\pi/4)` and :math:`(\pi/2,\pi/2)`
  give perfectly correlated outcomes.
* **CHSH test**: :math:`S=E(a_1,b_1)-E(a_1,b_3)+E(a_3,b_1)+E(a_3,b_3)` with
  :math:`a_1=0,a_3=\pi/2,b_1=\pi/4,b_3=3\pi/4`.  Local-hidden-variable models obey
  :math:`|S|\le 2`; ideal quantum mechanics reaches :math:`2\sqrt2\approx2.83`.

An intercept-resend Eve on Bob's qubit destroys the entanglement and pulls :math:`S`
below 2.  This module is a *teaching simulation*: practical E91/device-independent
security requires finite-statistics Bell tests, loophole-free setups and a full key-rate
analysis that are outside its scope.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from .eavesdropping import InterceptResendEve
from .quantum_channel import ChannelNoise
from .quantum_states import H, X, Z, ry
from .simulator import BatchStateVector

ALICE_ANGLES = np.array([0.0, np.pi / 4, np.pi / 2])
BOB_ANGLES = np.array([np.pi / 4, np.pi / 2, 3 * np.pi / 4])
CHSH_TERMS = ((0, 0, +1), (0, 2, -1), (2, 0, +1), (2, 2, +1))   # (alice idx, bob idx, sign)
KEY_PAIRS = ((1, 0), (2, 1))                                     # coinciding settings


@dataclass
class E91Config:
    n_pairs: int = 20_000
    noise: ChannelNoise = field(default_factory=ChannelNoise)   # acts on Bob's qubit in transit
    eve: Optional[InterceptResendEve] = None                    # intercepts Bob's qubit
    seed: Optional[int] = 0


@dataclass
class E91Result:
    config: E91Config
    correlators: np.ndarray        # (3, 3) estimated E(a_i, b_j)
    counts: np.ndarray             # (3, 3) number of pairs per setting
    chsh_S: float
    chsh_stderr: float
    key_length: int
    key_qber: float
    key_fraction: float
    runtime_s: float

    @property
    def violates_bell_inequality(self) -> bool:
        return self.chsh_S > 2.0

    def summary(self) -> dict:
        return {"chsh_S": self.chsh_S, "chsh_stderr": self.chsh_stderr,
                "violates_bell_inequality": self.violates_bell_inequality,
                "key_length": self.key_length, "key_qber": self.key_qber,
                "key_fraction": self.key_fraction, "runtime_s": self.runtime_s}


def run_e91(config: Optional[E91Config] = None, rng: Optional[np.random.Generator] = None, **overrides) -> E91Result:
    cfg = config or E91Config()
    if overrides:
        cfg = E91Config(**{**cfg.__dict__, **overrides})
    rng = rng or np.random.default_rng(cfg.seed)
    t0 = time.perf_counter()
    n = cfg.n_pairs

    a_idx = rng.integers(0, 3, n)
    b_idx = rng.integers(0, 3, n)
    u_eve_mask, eve_basis = rng.random(n), rng.integers(0, 2, n, dtype=np.int8)
    u_eve_meas, u_noise = rng.random(n), rng.random(n)
    u_a, u_b = rng.random(n), rng.random(n)

    reg = BatchStateVector(n, 2)
    reg.apply_gate(H, 0)                       # Bell-pair source: H on qubit 0 ...
    reg.apply_cnot(0, 1)                       # ... then CNOT(0 -> 1)
    if cfg.eve is not None:                    # Eve intercepts the qubit travelling to Bob
        cfg.eve.attack(reg, u_eve_mask, eve_basis, u_eve_meas, qubit=1)
    codes = cfg.noise.sample_pauli_codes(u_noise)
    reg.apply_gate(X, 1, (codes & 1) == 1)
    reg.apply_gate(Z, 1, (codes & 2) == 2)

    # Alice and Bob rotate into their measurement directions (per-pair unitaries) and measure
    Ua = np.array([ry(-t) for t in ALICE_ANGLES])[a_idx]
    Ub = np.array([ry(-t) for t in BOB_ANGLES])[b_idx]
    reg.apply_gate(Ua, 0)
    reg.apply_gate(Ub, 1)
    a_out = reg.measure(0, u_a)
    b_out = reg.measure(1, u_b)
    b_out = cfg.noise.apply_readout(b_out, rng.random(n))

    prod = (1 - 2 * a_out.astype(int)) * (1 - 2 * b_out.astype(int))   # +/-1 correlation of outcomes
    E = np.zeros((3, 3))
    N = np.zeros((3, 3), dtype=int)
    for i in range(3):
        for j in range(3):
            sel = (a_idx == i) & (b_idx == j)
            N[i, j] = int(sel.sum())
            E[i, j] = prod[sel].mean() if sel.any() else np.nan
    S = float(sum(s * E[i, j] for i, j, s in CHSH_TERMS))
    var = sum((1 - E[i, j] ** 2) / N[i, j] for i, j, _ in CHSH_TERMS if N[i, j] > 0)
    key_sel = np.zeros(n, dtype=bool)
    for i, j in KEY_PAIRS:
        key_sel |= (a_idx == i) & (b_idx == j)
    key_len = int(key_sel.sum())
    key_qber = float(np.mean(a_out[key_sel] != b_out[key_sel])) if key_len else float("nan")
    return E91Result(config=cfg, correlators=E, counts=N, chsh_S=S, chsh_stderr=float(np.sqrt(var)),
                     key_length=key_len, key_qber=key_qber, key_fraction=key_len / n,
                     runtime_s=time.perf_counter() - t0)
