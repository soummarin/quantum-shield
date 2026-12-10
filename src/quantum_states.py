r"""Quantum state, gate and channel primitives (NumPy reference implementation).

Conventions
-----------
* Computational basis: :math:`|0\rangle = (1,0)^T`, :math:`|1\rangle = (0,1)^T`.
* Basis index 0 = Z / computational / rectilinear basis,
  index 1 = X / Hadamard / diagonal basis.
* Multi-qubit states are stored *big-endian* (qubit 0 is the left-most tensor
  factor).  Qiskit is *little-endian*; :mod:`src.circuit_builder` documents the
  difference where it matters.
* Pauli error "codes" are 2-bit integers: bit 0 = X component, bit 1 = Z component,
  so 0 = I, 1 = X, 2 = Z, 3 = XZ (equal to Y up to a global phase).
"""
from __future__ import annotations

from functools import reduce
from typing import Dict, Sequence, Tuple

import numpy as np

SQRT2 = float(np.sqrt(2.0))

# --------------------------------------------------------------------------- states
KET_0 = np.array([1, 0], dtype=complex)
KET_1 = np.array([0, 1], dtype=complex)
KET_PLUS = (KET_0 + KET_1) / SQRT2
KET_MINUS = (KET_0 - KET_1) / SQRT2

# --------------------------------------------------------------------------- gates
I2 = np.eye(2, dtype=complex)
X = np.array([[0, 1], [1, 0]], dtype=complex)
Y = np.array([[0, -1j], [1j, 0]], dtype=complex)
Z = np.array([[1, 0], [0, -1]], dtype=complex)
H = (X + Z) / SQRT2
S_GATE = np.array([[1, 0], [0, 1j]], dtype=complex)
CNOT = np.array([[1, 0, 0, 0],
                 [0, 1, 0, 0],
                 [0, 0, 0, 1],
                 [0, 0, 1, 0]], dtype=complex)  # control = left qubit (big-endian)

GATES: Dict[str, np.ndarray] = {"id": I2, "x": X, "y": Y, "z": Z, "h": H, "s": S_GATE}

Z_BASIS = 0
X_BASIS = 1
BASIS_NAMES = {Z_BASIS: "Z (computational)", X_BASIS: "X (Hadamard)"}

# Pauli code -> matrix (bit0 = X part, bit1 = Z part; code 3 is Y up to phase)
PAULI_BY_CODE = {0: I2, 1: X, 2: Z, 3: Y}


def ry(theta: float) -> np.ndarray:
    r"""Rotation about Y: :math:`R_y(\theta)=e^{-i\theta Y/2}`.

    ``ry(theta) @ |0>`` has Bloch vector ``(sin theta, 0, cos theta)``.
    """
    c, s = np.cos(theta / 2.0), np.sin(theta / 2.0)
    return np.array([[c, -s], [s, c]], dtype=complex)


# --------------------------------------------------------------------------- helpers
def tensor(*operators: np.ndarray) -> np.ndarray:
    """Kronecker product of any number of vectors/matrices."""
    return reduce(np.kron, operators)


def is_unitary(U: np.ndarray, tol: float = 1e-12) -> bool:
    U = np.asarray(U, dtype=complex)
    return bool(np.allclose(U.conj().T @ U, np.eye(U.shape[0]), atol=tol))


def is_normalized(state: np.ndarray, tol: float = 1e-12) -> bool:
    return bool(abs(np.vdot(state, state).real - 1.0) < tol)


def density_matrix(state: np.ndarray) -> np.ndarray:
    state = np.asarray(state, dtype=complex).reshape(-1)
    return np.outer(state, state.conj())


def fidelity(psi: np.ndarray, phi: np.ndarray) -> float:
    r"""Fidelity of two pure states, :math:`|\langle\psi|\phi\rangle|^2`."""
    return float(abs(np.vdot(psi, phi)) ** 2)


def fidelity_pure_mixed(psi: np.ndarray, rho: np.ndarray) -> float:
    r"""Fidelity of a pure state with a mixed state, :math:`\langle\psi|\rho|\psi\rangle`."""
    psi = np.asarray(psi, dtype=complex).reshape(-1)
    return float(np.real(psi.conj() @ rho @ psi))


def basis_state(bit: int, basis: int) -> np.ndarray:
    r"""BB84 state for ``bit`` encoded in ``basis``.

    ``(0, Z)->|0>``, ``(1, Z)->|1>``, ``(0, X)->|+>``, ``(1, X)->|->``
    (i.e. :math:`H^{basis} X^{bit} |0\rangle`).
    """
    ket = KET_1 if int(bit) else KET_0
    return H @ ket if int(basis) == X_BASIS else ket.copy()


def bb84_states() -> Dict[Tuple[int, int], np.ndarray]:
    """The four BB84 states keyed by ``(bit, basis)``."""
    return {(b, k): basis_state(b, k) for k in (Z_BASIS, X_BASIS) for b in (0, 1)}


def state_label(bit: int, basis: int) -> str:
    return {(0, 0): "|0>", (1, 0): "|1>", (0, 1): "|+>", (1, 1): "|->"}[(int(bit), int(basis))]


def measurement_probabilities(state: np.ndarray, basis: int = Z_BASIS) -> np.ndarray:
    """Born-rule probabilities ``[P(0), P(1)]`` for measuring ``state`` in ``basis``."""
    amp = H @ state if int(basis) == X_BASIS else state
    p = np.abs(amp) ** 2
    return p / p.sum()


def bloch_vector(state: np.ndarray) -> np.ndarray:
    r"""Bloch vector :math:`(\langle X\rangle,\langle Y\rangle,\langle Z\rangle)` of a pure state."""
    rho = density_matrix(state)
    return np.array([np.real(np.trace(rho @ P)) for P in (X, Y, Z)])


def bell_state() -> np.ndarray:
    r""":math:`|\Phi^+\rangle=(|00\rangle+|11\rangle)/\sqrt2` (big-endian)."""
    return np.array([1, 0, 0, 1], dtype=complex) / SQRT2


# --------------------------------------------------------------------------- no-cloning
def cnot_copier_output(psi: np.ndarray) -> np.ndarray:
    r"""Apply CNOT to :math:`|\psi\rangle\otimes|0\rangle`.

    CNOT is the standard "copier" for computational-basis states.  Whether it
    copies *arbitrary* states is exactly what the no-cloning theorem forbids.
    """
    return CNOT @ np.kron(psi, KET_0)


def cnot_copier_fidelity(psi: np.ndarray) -> float:
    r"""Fidelity between the CNOT output and the ideal clone :math:`|\psi\rangle|\psi\rangle`."""
    return fidelity(cnot_copier_output(psi), np.kron(psi, psi))


def cloning_overlap_constraint(psi: np.ndarray, phi: np.ndarray) -> Tuple[float, float]:
    r"""Return ``(c, c**2)`` with :math:`c=|\langle\psi|\phi\rangle|`.

    A unitary cloner :math:`U|\psi,0\rangle=|\psi,\psi\rangle` preserves inner products, so
    :math:`c = c^2` is required, which only holds for :math:`c\in\{0,1\}`
    (orthogonal or identical states).  Non-orthogonal states cannot be cloned.
    """
    c = float(abs(np.vdot(psi, phi)))
    return c, c ** 2


# --------------------------------------------------------------------------- Pauli channels
def pauli_channel_kraus(probs: Sequence[float]):
    """Kraus operators ``sqrt(p_k) * P_k`` for a Pauli channel with ``probs=[pI,pX,pZ,pY]``."""
    probs = np.asarray(probs, dtype=float)
    return [np.sqrt(p) * PAULI_BY_CODE[c] for c, p in enumerate(probs) if p > 0]


def apply_kraus(rho: np.ndarray, kraus) -> np.ndarray:
    return sum(K @ rho @ K.conj().T for K in kraus)
