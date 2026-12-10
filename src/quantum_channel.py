r"""Quantum channel: noise models and the Alice -> (Eve) -> channel -> Bob link.

Noise models
------------
All *channel* noise models are single-qubit **Pauli channels**

.. math:: \rho \mapsto p_I\,\rho + p_X\,X\rho X + p_Z\,Z\rho Z + p_Y\,Y\rho Y .

* bit flip with probability :math:`p`:      :math:`(p_I,p_X,p_Z,p_Y)=(1-p,\,p,\,0,\,0)`
* phase flip with probability :math:`p`:    :math:`(1-p,\,0,\,p,\,0)`
* depolarizing with parameter :math:`\lambda` (Qiskit convention,
  :math:`\rho\mapsto(1-\lambda)\rho+\lambda I/2`): :math:`(1-\tfrac{3\lambda}{4},\tfrac{\lambda}{4},\tfrac{\lambda}{4},\tfrac{\lambda}{4})`

Composite channels are obtained by exact convolution on the Pauli group.  Simulating a
Pauli channel by *sampling one Pauli per qubit and applying it as a unitary gate* is
statistically exact (Monte-Carlo trajectories reproduce the channel), so noisy
experiments need no density matrices.  The test-suite checks the trajectories against the
exact Kraus/density-matrix evolution.

**Measurement (detector) errors** are classical read-out flips applied to Bob's outcome:
``readout_01`` = P(report 1 | true 0), ``readout_10`` = P(report 0 | true 1).

Link order (modelling assumption)
---------------------------------
Alice -> [Eve intercept-resend] -> noisy channel -> Bob's detector.  Eve is placed next to
Alice and has a perfect detector; the channel noise acts on the state Bob receives.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Optional

import numpy as np

from .circuit_builder import (bb84_transmission_circuit, eve_intercept_circuit,
                              eve_resend_circuit, run_circuit)
from .eavesdropping import EveRecord, InterceptResendEve
from .quantum_states import (H, PAULI_BY_CODE, X, Z, apply_kraus, fidelity_pure_mixed,
                             pauli_channel_kraus, density_matrix)
from .simulator import BatchStateVector


def _check_prob(name: str, p: float) -> None:
    if not 0.0 <= p <= 1.0:
        raise ValueError(f"{name} must lie in [0, 1], got {p}")


def _compose_pauli(p: np.ndarray, q: np.ndarray) -> np.ndarray:
    """Convolution on the Pauli group Z2 x Z2 (codes combine by XOR; phases are irrelevant)."""
    out = np.zeros(4)
    for a in range(4):
        for b in range(4):
            out[a ^ b] += p[a] * q[b]
    return out


@dataclass(frozen=True)
class ChannelNoise:
    """Configurable channel + detector noise.  Defaults give a perfect channel."""
    bit_flip: float = 0.0
    phase_flip: float = 0.0
    depolarizing: float = 0.0
    readout_01: float = 0.0
    readout_10: float = 0.0

    def __post_init__(self):
        for k, v in asdict(self).items():
            _check_prob(k, v)

    @classmethod
    def with_symmetric_readout(cls, p: float, **kwargs) -> "ChannelNoise":
        return cls(readout_01=p, readout_10=p, **kwargs)

    @property
    def is_noiseless(self) -> bool:
        return all(v == 0.0 for v in asdict(self).values())

    # ---- Pauli channel ----------------------------------------------------------
    def pauli_probabilities(self) -> np.ndarray:
        """Composite ``[pI, pX, pZ, pY]`` (code order 0, 1, 2, 3)."""
        bf = np.array([1 - self.bit_flip, self.bit_flip, 0.0, 0.0])
        pf = np.array([1 - self.phase_flip, 0.0, self.phase_flip, 0.0])
        lam = self.depolarizing
        dp = np.array([1 - 0.75 * lam, lam / 4, lam / 4, lam / 4])
        return _compose_pauli(_compose_pauli(bf, pf), dp)

    def sample_pauli_codes(self, u: np.ndarray) -> np.ndarray:
        """Map uniform draws to Pauli codes (0=I, 1=X, 2=Z, 3=Y) with the composite distribution."""
        cum = np.cumsum(self.pauli_probabilities())
        cum[-1] = 1.0 + 1e-12
        return np.searchsorted(cum, np.asarray(u), side="right").astype(np.int8)

    def kraus_operators(self):
        return pauli_channel_kraus(self.pauli_probabilities())

    def apply_to_density_matrix(self, rho: np.ndarray) -> np.ndarray:
        return apply_kraus(rho, self.kraus_operators())

    def exact_fidelity(self, state: np.ndarray) -> float:
        r"""Exact :math:`\langle\psi|\mathcal N(|\psi\rangle\langle\psi|)|\psi\rangle` (Kraus)."""
        return fidelity_pure_mixed(state, self.apply_to_density_matrix(density_matrix(state)))

    # ---- detector ---------------------------------------------------------------
    def apply_readout(self, bits: np.ndarray, u: np.ndarray) -> np.ndarray:
        """Flip reported bits: 0->1 w.p. ``readout_01``, 1->0 w.p. ``readout_10``."""
        bits = np.asarray(bits, dtype=np.int8)
        flip = np.where(bits == 0, np.asarray(u) < self.readout_01, np.asarray(u) < self.readout_10)
        return (bits ^ flip.astype(np.int8)).astype(np.int8)

    def to_dict(self) -> dict:
        return asdict(self)

    # ---- optional Qiskit Aer export ------------------------------------------------
    def to_aer_noise_model(self):
        """``qiskit_aer.noise.NoiseModel`` attaching the Pauli channel to the ``id`` channel
        marker and the read-out error to measurements.  Requires Qiskit Aer."""
        from qiskit_aer.noise import NoiseModel, ReadoutError, pauli_error

        model = NoiseModel()
        pI, pX, pZ, pY = self.pauli_probabilities()
        if not np.isclose(pI, 1.0):
            err = pauli_error([("I", pI), ("X", pX), ("Z", pZ), ("Y", pY)])
            model.add_all_qubit_quantum_error(err, ["id"])
        if self.readout_01 or self.readout_10:
            ro = ReadoutError([[1 - self.readout_01, self.readout_01],
                               [self.readout_10, 1 - self.readout_10]])
            model.add_all_qubit_readout_error(ro)
        return model


# =============================================================================
@dataclass
class TransmissionRecord:
    bob_bits: np.ndarray
    eve: Optional[EveRecord]
    noise_codes: np.ndarray
    mean_fidelity: float        # mean fidelity of Bob's received state with Alice's state (batched engine)


class QuantumLink:
    """Alice -> [Eve] -> noisy channel -> Bob.

    ``transmit`` consumes *the same random numbers in the same order regardless of
    configuration* (common random numbers), so runs with the same seed but different
    noise/attack settings are directly comparable, and the ``"batched"`` and
    ``"circuit"`` engines return identical Bob bits.
    """

    def __init__(self, noise: Optional[ChannelNoise] = None, eve: Optional[InterceptResendEve] = None):
        self.noise = noise or ChannelNoise()
        self.eve = eve

    # ---- all randomness drawn up-front ---------------------------------------------
    @staticmethod
    def draw_randomness(n: int, rng: np.random.Generator) -> dict:
        return {
            "u_eve_mask": rng.random(n),
            "eve_basis": rng.integers(0, 2, n, dtype=np.int8),
            "u_eve_meas": rng.random(n),
            "u_noise": rng.random(n),
            "u_bob": rng.random(n),
            "u_readout": rng.random(n),
        }

    def transmit(self, prep_x: np.ndarray, prep_h: np.ndarray, bob_bases: np.ndarray,
                 rng: np.random.Generator, engine: str = "batched",
                 track_fidelity: bool = False) -> TransmissionRecord:
        """Send qubits prepared as :math:`H^{prep\\_h}X^{prep\\_x}|0\\rangle`; Bob measures in ``bob_bases``."""
        prep_x = np.asarray(prep_x, dtype=bool)
        prep_h = np.asarray(prep_h, dtype=bool)
        bob_bases = np.asarray(bob_bases, dtype=np.int8)
        n = prep_x.size
        draws = self.draw_randomness(n, rng)
        codes = self.noise.sample_pauli_codes(draws["u_noise"])
        if engine == "batched":
            return self._batched(prep_x, prep_h, bob_bases, draws, codes, track_fidelity)
        if engine == "circuit":
            return self._circuit(prep_x, prep_h, bob_bases, draws, codes)
        raise ValueError("engine must be 'batched' or 'circuit'")

    # ---- engine 1: whole-batch state vectors ---------------------------------------
    def _batched(self, prep_x, prep_h, bob_bases, d, codes, track_fidelity) -> TransmissionRecord:
        n = prep_x.size
        reg = BatchStateVector(n, 1)
        reg.apply_gate(X, 0, prep_x)                 # Alice: X^bit
        reg.apply_gate(H, 0, prep_h)                 # Alice: H^basis
        intended = reg.amplitudes().copy() if track_fidelity else None
        record = None
        if self.eve is not None:
            record = self.eve.attack(reg, d["u_eve_mask"], d["eve_basis"], d["u_eve_meas"])
        reg.apply_gate(X, 0, (codes & 1) == 1)       # channel: sampled Pauli error
        reg.apply_gate(Z, 0, (codes & 2) == 2)
        fid = float(np.mean(reg.fidelity_with(intended))) if track_fidelity else float("nan")
        reg.apply_gate(H, 0, bob_bases == 1)         # Bob: basis change + Z measurement
        bits = reg.measure(0, d["u_bob"])
        bits = self.noise.apply_readout(bits, d["u_readout"])
        return TransmissionRecord(bob_bits=bits, eve=record, noise_codes=codes, mean_fidelity=fid)

    # ---- engine 2: one explicit Circuit per qubit ----------------------------------
    def _circuit(self, prep_x, prep_h, bob_bases, d, codes) -> TransmissionRecord:
        n = prep_x.size
        bits = np.zeros(n, dtype=np.int8)
        attacked = np.zeros(n, dtype=bool)
        e_bases = np.zeros(n, dtype=np.int8)
        e_out = np.zeros(n, dtype=np.int8)
        eve = self.eve
        if eve is not None:
            attacked = eve.attacked_mask(d["u_eve_mask"])
            e_bases = eve.choose_bases(d["eve_basis"]).astype(np.int8)
        for i in range(n):
            if attacked[i]:
                seg1 = eve_intercept_circuit(int(prep_x[i]), int(prep_h[i]), int(e_bases[i]))
                e_out[i] = run_circuit(seg1, 1, uniforms=np.array([[d["u_eve_meas"][i]]])).memory[0, 0]
                circ = eve_resend_circuit(int(e_out[i]), int(e_bases[i]), int(bob_bases[i]), int(codes[i]))
            else:
                circ = bb84_transmission_circuit(int(prep_x[i]), int(prep_h[i]), int(bob_bases[i]), int(codes[i]))
            bits[i] = run_circuit(circ, 1, uniforms=np.array([[d["u_bob"][i]]])).memory[0, 0]
        bits = self.noise.apply_readout(bits, d["u_readout"])
        rec = EveRecord(attacked, e_bases, e_out) if eve is not None else None
        return TransmissionRecord(bob_bits=bits, eve=rec, noise_codes=codes, mean_fidelity=float("nan"))
