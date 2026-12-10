r"""Theoretical expectations for validation and plot overlays.

**Nothing in this module is used to produce simulation results.**  The simulator obtains
QBER, sifting rates, fidelities and CHSH values purely from circuit execution; the functions
here provide independent analytic predictions (or exact enumerations of the quantum
model) that results are *compared against*.

Derivations (BB84, equal basis probabilities)
---------------------------------------------
* Sifting efficiency: bases coincide with probability 1/2.
* Intercept-resend on a fraction :math:`f` of qubits: when Eve's basis differs from Alice's
  (prob. 1/2) Bob's matched-basis outcome is random (error 1/2), so
  :math:`e_E = f\cdot\tfrac12\cdot\tfrac12 = f/4`.
* Pauli noise :math:`(p_I,p_X,p_Z,p_Y)`: Z-basis states are flipped by X or Y, X-basis states
  by Z or Y:  :math:`e_Z=p_X+p_Y`, :math:`e_X=p_Z+p_Y`.
* Independent error sources compose as :math:`a\oplus b = a+b-2ab`.
* Average state fidelity under a full random-basis attack: :math:`1-f/4`.
"""
from __future__ import annotations

import numpy as np

from .quantum_states import KET_0, KET_PLUS, measurement_probabilities, Z_BASIS, X_BASIS, basis_state, bb84_states
from .quantum_channel import ChannelNoise


def combine_errors(a: float, b: float) -> float:
    """Probability that exactly one of two independent flip events occurs."""
    return a + b - 2 * a * b


def bb84_sifting_efficiency() -> float:
    return 0.5


def intercept_resend_qber(f: float) -> float:
    return f / 4.0


def intercept_resend_fidelity(f: float) -> float:
    return 1.0 - f / 4.0


def noise_qber_by_basis(noise: ChannelNoise):
    """Expected (QBER_Z, QBER_X) from channel + read-out noise alone (no Eve)."""
    pI, pX, pZ, pY = noise.pauli_probabilities()
    r = 0.5 * (noise.readout_01 + noise.readout_10)
    return combine_errors(pX + pY, r), combine_errors(pZ + pY, r)


def bb84_expected_qber(noise: ChannelNoise = ChannelNoise(), f: float = 0.0):
    """Expected sifted-key QBER for BB84 with intercept-resend fraction ``f`` and noise."""
    eZ, eX = noise_qber_by_basis(noise)
    e_eve = intercept_resend_qber(f)
    return 0.5 * (combine_errors(e_eve, eZ) + combine_errors(e_eve, eX))


def bb84_expected_qber_by_basis(noise: ChannelNoise = ChannelNoise(), f: float = 0.0):
    eZ, eX = noise_qber_by_basis(noise)
    e_eve = intercept_resend_qber(f)
    return combine_errors(e_eve, eZ), combine_errors(e_eve, eX)


def b92_expected(f: float = 0.0):
    """Exact B92 sifting efficiency and QBER by enumerating the quantum model (no noise).

    Sums Born-rule probabilities over Alice's bit, Eve's attack (prob. ``f``, random Z/X basis,
    perfect re-preparation of her outcome), Bob's basis and Bob's outcome.
    Returns ``dict(sifting_efficiency, qber)``.
    """
    states = {0: KET_0, 1: KET_PLUS}
    conclusive = error = 0.0
    for a_bit, psi in states.items():
        for attacked, w_att in ((False, 1 - f), (True, f)):
            if w_att == 0:
                continue
            # list of (probability, state arriving at Bob)
            if not attacked:
                arrivals = [(1.0, psi)]
            else:
                arrivals = []
                for e_basis in (Z_BASIS, X_BASIS):
                    p_e = measurement_probabilities(psi, e_basis)
                    for e_out in (0, 1):
                        arrivals.append((0.5 * p_e[e_out], basis_state(e_out, e_basis)))
            for p_arr, phi in arrivals:
                for b_basis in (Z_BASIS, X_BASIS):
                    p_out1 = measurement_probabilities(phi, b_basis)[1]
                    w = 0.25 * w_att * p_arr * p_out1           # P(Alice bit) = 1/2 and P(Bob basis) = 1/2
                    inferred = 1 - b_basis
                    conclusive += w
                    error += w * (inferred != a_bit)
    return {"sifting_efficiency": conclusive, "qber": error / conclusive if conclusive > 0 else float("nan")}


def e91_expected_chsh(depolarizing: float = 0.0, f: float = 0.0) -> float:
    r""":math:`S=2\sqrt2\,(1-\lambda)(1-f/2)` for depolarizing noise :math:`\lambda` on Bob's qubit and
    a fraction ``f`` of intercept-resend attacks on that qubit (derivation in docs/security_analysis.md)."""
    return 2 * np.sqrt(2) * (1 - depolarizing) * (1 - f / 2)


def binomial_std(p: float, n: int) -> float:
    return float(np.sqrt(p * (1 - p) / n))
