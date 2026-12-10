r"""Batched state-vector simulator.

A :class:`BatchStateVector` holds ``batch`` *independent* copies of an ``n``-qubit
register, each stored as a complex amplitude tensor of shape ``(2,)*n``.  Gates are
genuine unitary matrices applied to the amplitudes, and measurements are projective
Born-rule measurements with state collapse.

Why batching is faithful
------------------------
In BB84 every transmitted qubit is an independent single-qubit circuit.  Simulating
``N`` of them one at a time or as one array of ``N`` independent states produces
*identical* amplitudes: the batch axis is never mixed by any operation.  The test
suite verifies this bit-for-bit against the per-circuit executor in
:mod:`src.circuit_builder`.

Randomness
----------
Measurements consume caller-supplied uniform random numbers ``u`` (outcome ``1`` iff
``u < P(1)``).  This makes every experiment reproducible and lets different
execution engines be compared trajectory-by-trajectory.
"""
from __future__ import annotations

from typing import Optional

import numpy as np

from .quantum_states import X as X_GATE


class BatchStateVector:
    """``batch`` independent ``n_qubits`` registers, all initialised to :math:`|0\\ldots0\\rangle`."""

    def __init__(self, batch: int, n_qubits: int = 1):
        if batch < 1 or n_qubits < 1:
            raise ValueError("batch and n_qubits must be >= 1")
        self.batch = int(batch)
        self.n = int(n_qubits)
        self.psi = np.zeros((self.batch,) + (2,) * self.n, dtype=np.complex128)
        self.psi[(slice(None),) + (0,) * self.n] = 1.0

    # ------------------------------------------------------------------ utilities
    def copy(self) -> "BatchStateVector":
        other = BatchStateVector.__new__(BatchStateVector)
        other.batch, other.n, other.psi = self.batch, self.n, self.psi.copy()
        return other

    def amplitudes(self) -> np.ndarray:
        """Amplitudes as an array of shape ``(batch, 2**n)`` (big-endian)."""
        return self.psi.reshape(self.batch, -1)

    def norms(self) -> np.ndarray:
        return np.sqrt((np.abs(self.psi) ** 2).sum(axis=tuple(range(1, self.n + 1))))

    def _indices(self, mask: Optional[np.ndarray]) -> Optional[np.ndarray]:
        if mask is None:
            return None
        return np.flatnonzero(np.asarray(mask, dtype=bool))

    # ------------------------------------------------------------------ gates
    def apply_gate(self, U: np.ndarray, qubit: int = 0, mask: Optional[np.ndarray] = None) -> None:
        r"""Apply a single-qubit unitary to ``qubit``.

        ``U`` is either one ``(2, 2)`` matrix applied to every selected register, or an
        array ``(batch, 2, 2)`` with one unitary per register.  ``mask`` (bool,
        shape ``(batch,)``) restricts the gate to a subset of registers.
        """
        idx = self._indices(mask)
        if idx is not None and idx.size == 0:
            return
        U = np.asarray(U, dtype=complex)
        sub = self.psi if idx is None else self.psi[idx]
        moved = np.moveaxis(sub, qubit + 1, 1)
        shape = moved.shape
        flat = moved.reshape(shape[0], 2, -1)
        if U.ndim == 2:
            out = np.einsum("ij,mjr->mir", U, flat)
        else:
            Uu = U if idx is None else U[idx]
            out = np.einsum("mij,mjr->mir", Uu, flat)
        out = np.moveaxis(out.reshape(shape), 1, qubit + 1)
        if idx is None:
            self.psi = np.ascontiguousarray(out)
        else:
            self.psi[idx] = out

    def apply_cnot(self, control: int, target: int, mask: Optional[np.ndarray] = None) -> None:
        """CNOT: flip ``target`` where ``control`` is :math:`|1\\rangle`."""
        if control == target:
            raise ValueError("control and target must differ")
        idx = self._indices(mask)
        if idx is not None and idx.size == 0:
            return
        sub = self.psi.copy() if idx is None else self.psi[idx]
        out = sub.copy()

        def ix(c, t):
            sl = [slice(None)] * (self.n + 1)
            sl[control + 1], sl[target + 1] = c, t
            return tuple(sl)

        out[ix(1, 0)] = sub[ix(1, 1)]
        out[ix(1, 1)] = sub[ix(1, 0)]
        if idx is None:
            self.psi = out
        else:
            self.psi[idx] = out

    # ------------------------------------------------------------------ measurement
    def probabilities(self, qubit: int = 0) -> np.ndarray:
        """Marginal Born-rule probabilities ``(batch, 2)`` for ``qubit`` in the Z basis."""
        p = np.abs(self.psi) ** 2
        axes = tuple(i for i in range(1, self.n + 1) if i != qubit + 1)
        marg = p.sum(axis=axes) if axes else p
        return marg / marg.sum(axis=1, keepdims=True)

    def measure(self, qubit: int, u: np.ndarray, mask: Optional[np.ndarray] = None) -> np.ndarray:
        """Projective Z-basis measurement with collapse.

        Parameters
        ----------
        u : array ``(batch,)`` of uniform(0, 1) draws; outcome is 1 iff ``u < P(1)``.
        mask : only registers where ``mask`` is True are measured (others untouched; their
            entry in the returned array is 0 and must be ignored by the caller).
        """
        out = np.zeros(self.batch, dtype=np.int8)
        idx = self._indices(mask) if mask is not None else np.arange(self.batch)
        if idx.size == 0:
            return out
        sub = self.psi[idx]
        p = np.abs(sub) ** 2
        axes = tuple(i for i in range(1, self.n + 1) if i != qubit + 1)
        marg = p.sum(axis=axes) if axes else p
        p1 = marg[:, 1] / marg.sum(axis=1)
        outcome = (np.asarray(u)[idx] < p1).astype(np.int8)
        keep = np.zeros((idx.size, 2))
        keep[np.arange(idx.size), outcome] = 1.0
        bshape = [idx.size] + [1] * self.n
        bshape[qubit + 1] = 2
        sub = sub * keep.reshape(bshape)
        norm = np.sqrt((np.abs(sub) ** 2).sum(axis=tuple(range(1, self.n + 1))))
        sub = sub / norm.reshape([idx.size] + [1] * self.n)
        self.psi[idx] = sub
        out[idx] = outcome
        return out

    def reset(self, qubit: int, known_outcomes: np.ndarray, mask: Optional[np.ndarray] = None) -> None:
        """Reset freshly-measured qubits to :math:`|0\\rangle`.

        After a Z measurement the qubit is in the basis state ``|outcome>``; applying X where
        the (classically known) outcome was 1 returns it to :math:`|0\\rangle`.
        """
        m = np.asarray(known_outcomes) == 1
        if mask is not None:
            m = m & np.asarray(mask, dtype=bool)
        self.apply_gate(X_GATE, qubit, m)

    # ------------------------------------------------------------------ comparison
    def fidelity_with(self, kets: np.ndarray) -> np.ndarray:
        r"""Per-register fidelity :math:`|\langle k|\psi\rangle|^2` with target kets.

        ``kets`` has shape ``(batch, 2**n)`` or ``(batch,) + (2,)*n``.
        """
        k = np.asarray(kets, dtype=complex).reshape(self.batch, -1)
        return np.abs(np.einsum("mi,mi->m", k.conj(), self.amplitudes())) ** 2
