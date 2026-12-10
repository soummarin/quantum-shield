r"""Independent exact reference models for BB84, B92 and E91 (density matrices).

PURPOSE
-------
``src/theory.py`` provides closed-form expectations that the experiments are compared against.  To make sure
those expectations (and the simulator) do not share a hidden bug, this module recomputes the same quantities
*exactly* from first principles using only NumPy.  **It imports nothing from ``src``**: Pauli matrices, the
Hadamard, the channels and the measurement model are re-defined here directly from their textbook definitions
(e.g. depolarizing is written as ``(1-lam) rho + lam I/2``, not through Pauli probabilities).

Modelling conventions (identical to the documented Q-SHIELD model, restated independently)
* link order: Alice -> [Eve intercept-resend on a fraction f] -> bit-flip -> phase-flip -> depolarizing -> Bob;
* Eve measures in a uniformly random basis (Z or X) and re-prepares the eigenstate she found (a
  measure-and-prepare channel); Bob's detector flips the reported bit with P(0->1)=r01, P(1->0)=r10.
"""
from __future__ import annotations

import numpy as np

I2 = np.eye(2, dtype=complex)
X = np.array([[0, 1], [1, 0]], dtype=complex)
Y = np.array([[0, -1j], [1j, 0]], dtype=complex)
Z = np.array([[1, 0], [0, -1]], dtype=complex)
H = np.array([[1, 1], [1, -1]], dtype=complex) / np.sqrt(2)


def ket(bit: int, basis: int) -> np.ndarray:
    """Eigenstate: basis 0 -> |0>,|1>; basis 1 -> |+>,|-> (written out explicitly, not via a gate)."""
    if basis == 0:
        return np.array([1, 0], dtype=complex) if bit == 0 else np.array([0, 1], dtype=complex)
    s = 1 / np.sqrt(2)
    return np.array([s, s], dtype=complex) if bit == 0 else np.array([s, -s], dtype=complex)


def dm(v: np.ndarray) -> np.ndarray:
    return np.outer(v, v.conj())


# ----------------------------------------------------------------------------- single-qubit channels
def bit_flip(rho, p):
    return (1 - p) * rho + p * X @ rho @ X


def phase_flip(rho, p):
    return (1 - p) * rho + p * Z @ rho @ Z


def depolarizing(rho, lam):
    """rho -> (1-lam) rho + lam Tr(rho) I/2  (definition, no Pauli probabilities)."""
    return (1 - lam) * rho + lam * np.trace(rho) * I2 / 2


def noise_chain(rho, bf=0.0, pf=0.0, dep=0.0):
    return depolarizing(phase_flip(bit_flip(rho, bf), pf), dep)


def eve_single(rho, f, strategy="random"):
    """Intercept-resend on one qubit with attack probability f; returns the state arriving at Bob."""
    bases = {"random": (0, 1), "z": (0,), "x": (1,)}[strategy]
    attacked = 0
    for b in bases:
        # measure in basis b, re-prepare the eigenstate found: rho -> sum_o |e_o><e_o| rho |e_o><e_o|
        attacked = attacked + sum(dm(ket(o, b)) @ rho @ dm(ket(o, b)) for o in (0, 1)) / len(bases)
    return (1 - f) * rho + f * attacked


# ----------------------------------------------------------------------------- BB84
def bb84_exact(f=0.0, bf=0.0, pf=0.0, dep=0.0, r01=0.0, r10=0.0, strategy="random"):
    """Exact sifted-key statistics of BB84 (uniform bits and bases).

    Returns dict(qber, qber_z, qber_x, fidelity, eve_error), where
    * fidelity = <psi_Alice| rho_at_Bob |psi_Alice> averaged over the four states,
    * eve_error = P(Eve's outcome != Alice's bit) over attacked qubits (random Eve basis).
    """
    err = {0: [], 1: []}
    fid = []
    eve_err = []
    for basis in (0, 1):
        for bit in (0, 1):
            psi = ket(bit, basis)
            rho = noise_chain(eve_single(dm(psi), f, strategy), bf, pf, dep)
            fid.append(float(np.real(psi.conj() @ rho @ psi)))
            # Bob measures in Alice's basis (sifted positions); outcome k with probability <e_k|rho|e_k>
            p_true = [float(np.real(ket(k, basis).conj() @ rho @ ket(k, basis))) for k in (0, 1)]
            p_report = {0: p_true[0] * (1 - r01) + p_true[1] * r10, 1: p_true[0] * r01 + p_true[1] * (1 - r10)}
            err[basis].append(p_report[1 - bit])
            # Eve's guess error for this (bit, basis), measuring in a random basis (full attack statistics)
            bases = {"random": (0, 1), "z": (0,), "x": (1,)}[strategy]
            eve_err.append(np.mean([float(abs(np.vdot(ket(1 - bit, b), psi)) ** 2) for b in bases]))
    q_z, q_x = float(np.mean(err[0])), float(np.mean(err[1]))
    return {"qber": 0.5 * (q_z + q_x), "qber_z": q_z, "qber_x": q_x, "fidelity": float(np.mean(fid)),
            "eve_error": float(np.mean(eve_err))}


# ----------------------------------------------------------------------------- B92
def b92_exact(f=0.0, bf=0.0, pf=0.0, dep=0.0, r01=0.0, r10=0.0):
    """Exact B92 conclusive fraction and QBER (Alice: bit0->|0>, bit1->|+>; Bob: random Z/X basis;
    conclusive iff Bob *reports* outcome 1; inferred bit = 1 - basis)."""
    conclusive = error = 0.0
    for a_bit, (bit, basis) in enumerate(((0, 0), (0, 1))):      # bit 0 -> |0> = ket(0,0);  bit 1 -> |+> = ket(0,1)
        psi = ket(0, 0) if a_bit == 0 else ket(0, 1)
        rho = noise_chain(eve_single(dm(psi), f), bf, pf, dep)
        for b_basis in (0, 1):
            p_true1 = float(np.real(ket(1, b_basis).conj() @ rho @ ket(1, b_basis)))
            p_rep1 = (1 - p_true1) * r01 + p_true1 * (1 - r10)
            w = 0.25 * p_rep1                                     # P(Alice bit)=1/2, P(Bob basis)=1/2
            conclusive += w
            error += w * ((1 - b_basis) != a_bit)
    return {"sifting_efficiency": conclusive, "qber": error / conclusive if conclusive > 0 else float("nan")}


# ----------------------------------------------------------------------------- E91 / CHSH
def _on_second(op):
    return np.kron(I2, op)


def _obs(theta):
    return np.cos(theta) * Z + np.sin(theta) * X


def e91_exact(dep=0.0, f=0.0, bf=0.0, pf=0.0, r=0.0):
    """Exact E91 quantities for |Phi+> with Eve (fraction f) and noise on Bob's qubit, symmetric read-out r on Bob.

    Returns dict(S, E (3x3 correlators), key_qber).  Angles: Alice {0, pi/4, pi/2}, Bob {pi/4, pi/2, 3pi/4}
    (Bloch-sphere directions in the X-Z plane); CHSH uses a1=0, a3=pi/2, b1=pi/4, b3=3pi/4.
    """
    bell = np.array([1, 0, 0, 1], dtype=complex) / np.sqrt(2)
    rho = np.outer(bell, bell.conj())
    # Eve on qubit 2: sum_o (I x P_o) rho (I x P_o), random basis
    attacked = 0
    for b in (0, 1):
        attacked = attacked + sum(_on_second(dm(ket(o, b))) @ rho @ _on_second(dm(ket(o, b))) for o in (0, 1)) / 2
    rho = (1 - f) * rho + f * attacked
    # noise on qubit 2 (same definitions as for BB84)
    rho = (1 - bf) * rho + bf * _on_second(X) @ rho @ _on_second(X)
    rho = (1 - pf) * rho + pf * _on_second(Z) @ rho @ _on_second(Z)
    ptr = rho.reshape(2, 2, 2, 2)
    rho_a = np.einsum("ijkj->ik", ptr)                           # reduced state of Alice (unchanged by channel on Bob's qubit)
    rho = (1 - dep) * rho + dep * np.kron(rho_a, I2 / 2)       # depolarizing on qubit 2: rho_AB -> (1-l) rho_AB + l rho_A (x) I/2
    a_ang = np.array([0, np.pi / 4, np.pi / 2]); b_ang = np.array([np.pi / 4, np.pi / 2, 3 * np.pi / 4])
    E = np.array([[float(np.real(np.trace(rho @ np.kron(_obs(a), _obs(b))))) * (1 - 2 * r) for b in b_ang] for a in a_ang])
    S = E[0, 0] - E[0, 2] + E[2, 0] + E[2, 2]
    key_corr = 0.5 * (E[1, 0] + E[2, 1])                          # coinciding settings (pi/4,pi/4) and (pi/2,pi/2)
    return {"S": float(S), "E": E, "key_qber": float((1 - key_corr) / 2)}


# ----------------------------------------------------------------------------- single-qubit outcome probabilities
def bb84_outcome_prob(bit, alice_basis, bob_basis, f=0.0, bf=0.0, pf=0.0, dep=0.0, r01=0.0, r10=0.0):
    """Exact P(Bob *reports* 1) for one BB84 qubit (any combination of bases)."""
    rho = noise_chain(eve_single(dm(ket(bit, alice_basis)), f), bf, pf, dep)
    p1 = float(np.real(ket(1, bob_basis).conj() @ rho @ ket(1, bob_basis)))
    return p1 * (1 - r10) + (1 - p1) * r01


def b92_outcome_prob(bit, bob_basis, f=0.0, bf=0.0, pf=0.0, dep=0.0, r01=0.0, r10=0.0):
    """Exact P(Bob reports 1) for one B92 qubit (bit 0 -> |0>, bit 1 -> |+>)."""
    psi = ket(0, 0) if bit == 0 else ket(0, 1)
    rho = noise_chain(eve_single(dm(psi), f), bf, pf, dep)
    p1 = float(np.real(ket(1, bob_basis).conj() @ rho @ ket(1, bob_basis)))
    return p1 * (1 - r10) + (1 - p1) * r01
