r"""Quantum circuit intermediate representation, executor and protocol circuit builders.

:class:`Circuit` is a minimal gate-list circuit.  It can be

* executed by the native simulator (:func:`run_circuit`) - used everywhere in Q-SHIELD,
* drawn (see :func:`src.visualization.draw_circuit`),
* exported to a Qiskit ``QuantumCircuit`` (:meth:`Circuit.to_qiskit`).  The export is
  provided for users who have Qiskit installed; it was **not executed** in the
  environment where this project was developed (Qiskit was unavailable offline).

Gate names: ``id`` (the identity, used as a *channel marker* so that a noise model can
be attached to it), ``x``, ``y``, ``z``, ``h``, ``s``, ``ry`` (parameterised), ``cx``,
``barrier`` and ``measure``.

Bit ordering: qubit 0 is the left-most tensor factor in :mod:`src.quantum_states`
(big-endian).  Measurement counts use Qiskit's convention (classical bit 0 is the
right-most character of a bitstring) so that counts are directly comparable.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

from .quantum_states import GATES, ry
from .simulator import BatchStateVector

SINGLE_QUBIT_GATES = ("id", "x", "y", "z", "h", "s")


@dataclass(frozen=True)
class Op:
    name: str
    qubits: Tuple[int, ...] = ()
    clbit: Optional[int] = None
    param: Optional[float] = None


class Circuit:
    """Minimal quantum circuit (list of :class:`Op`)."""

    def __init__(self, n_qubits: int = 1, n_clbits: int = 0, name: str = ""):
        self.n_qubits = int(n_qubits)
        self.n_clbits = int(n_clbits)
        self.name = name
        self.ops: List[Op] = []

    # ---- gate API -------------------------------------------------------------
    def _check(self, *qubits: int) -> None:
        for q in qubits:
            if not 0 <= q < self.n_qubits:
                raise IndexError(f"qubit {q} out of range for {self.n_qubits}-qubit circuit")

    def _gate(self, name: str, q: int) -> "Circuit":
        self._check(q)
        self.ops.append(Op(name, (q,)))
        return self

    def id(self, q: int = 0): return self._gate("id", q)
    def x(self, q: int = 0): return self._gate("x", q)
    def y(self, q: int = 0): return self._gate("y", q)
    def z(self, q: int = 0): return self._gate("z", q)
    def h(self, q: int = 0): return self._gate("h", q)
    def s(self, q: int = 0): return self._gate("s", q)

    def ry(self, theta: float, q: int = 0) -> "Circuit":
        self._check(q)
        self.ops.append(Op("ry", (q,), param=float(theta)))
        return self

    def cx(self, control: int, target: int) -> "Circuit":
        self._check(control, target)
        self.ops.append(Op("cx", (control, target)))
        return self

    def barrier(self) -> "Circuit":
        self.ops.append(Op("barrier", tuple(range(self.n_qubits))))
        return self

    def measure(self, q: int, c: int) -> "Circuit":
        self._check(q)
        if not 0 <= c < self.n_clbits:
            raise IndexError(f"classical bit {c} out of range")
        self.ops.append(Op("measure", (q,), clbit=c))
        return self

    def compose(self, other: "Circuit") -> "Circuit":
        """Append ``other`` (same register sizes) to this circuit; returns ``self``."""
        if other.n_qubits != self.n_qubits or other.n_clbits > self.n_clbits:
            raise ValueError("incompatible circuits")
        self.ops.extend(other.ops)
        return self

    # ---- introspection --------------------------------------------------------
    @property
    def n_measurements(self) -> int:
        return sum(op.name == "measure" for op in self.ops)

    def count_ops(self) -> Dict[str, int]:
        return dict(Counter(op.name for op in self.ops))

    def size(self) -> int:
        """Number of gate/measure operations (barriers excluded)."""
        return sum(op.name != "barrier" for op in self.ops)

    def __repr__(self) -> str:
        body = ", ".join(f"{op.name}{list(op.qubits)}" for op in self.ops)
        return f"Circuit({self.name or 'unnamed'}: {self.n_qubits}q/{self.n_clbits}c | {body})"

    # ---- export ---------------------------------------------------------------
    def to_qiskit(self):
        """Export to ``qiskit.QuantumCircuit`` (requires Qiskit; untested offline)."""
        from qiskit import QuantumCircuit  # imported lazily: Qiskit is optional

        qc = QuantumCircuit(self.n_qubits, self.n_clbits, name=self.name or "qshield")
        for op in self.ops:
            if op.name in SINGLE_QUBIT_GATES:
                getattr(qc, op.name)(op.qubits[0])
            elif op.name == "ry":
                qc.ry(op.param, op.qubits[0])
            elif op.name == "cx":
                qc.cx(*op.qubits)
            elif op.name == "barrier":
                qc.barrier()
            elif op.name == "measure":
                qc.measure(op.qubits[0], op.clbit)
            else:  # pragma: no cover
                raise ValueError(f"unsupported op {op.name}")
        return qc


# =============================================================================
# Execution
# =============================================================================
@dataclass
class ExecutionResult:
    memory: np.ndarray            # (shots, n_clbits) int8, column c = classical bit c
    statevector: Optional[np.ndarray] = None   # (2**n,) final state if no measurement
    counts: Dict[str, int] = field(default_factory=dict)


def _apply_op(reg: BatchStateVector, op: Op) -> None:
    if op.name in SINGLE_QUBIT_GATES:
        reg.apply_gate(GATES[op.name], op.qubits[0])
    elif op.name == "ry":
        reg.apply_gate(ry(op.param), op.qubits[0])
    elif op.name == "cx":
        reg.apply_cnot(*op.qubits)
    elif op.name in ("barrier",):
        return
    else:  # pragma: no cover
        raise ValueError(f"unsupported op {op.name}")


def run_circuit(circuit: Circuit, shots: int = 1, rng: Optional[np.random.Generator] = None,
                uniforms: Optional[np.ndarray] = None) -> ExecutionResult:
    """Execute ``circuit`` for ``shots`` independent shots on the native simulator.

    ``uniforms`` (shape ``(shots, n_measurements)``) supplies the Born-rule random numbers
    explicitly (used for trajectory-level reproducibility); otherwise ``rng`` is used.
    """
    reg = BatchStateVector(shots, circuit.n_qubits)
    n_meas = circuit.n_measurements
    if n_meas:
        if uniforms is None:
            rng = rng or np.random.default_rng()
            uniforms = rng.random((shots, n_meas))
        uniforms = np.asarray(uniforms, dtype=float).reshape(shots, n_meas)
    memory = np.zeros((shots, max(circuit.n_clbits, 1)), dtype=np.int8)
    k = 0
    for op in circuit.ops:
        if op.name == "measure":
            memory[:, op.clbit] = reg.measure(op.qubits[0], uniforms[:, k])
            k += 1
        else:
            _apply_op(reg, op)
    sv = reg.amplitudes()[0].copy() if (n_meas == 0 and shots >= 1) else None
    counts: Dict[str, int] = {}
    if circuit.n_clbits:
        strings = ["".join(str(int(b)) for b in row[:circuit.n_clbits][::-1]) for row in memory]
        counts = dict(Counter(strings))
    return ExecutionResult(memory=memory[:, :circuit.n_clbits] if circuit.n_clbits else memory[:, :0],
                           statevector=sv, counts=counts)


def statevector(circuit: Circuit) -> np.ndarray:
    """Final state of a measurement-free circuit (big-endian amplitude vector)."""
    if circuit.n_measurements:
        raise ValueError("statevector() requires a circuit without measurements")
    return run_circuit(circuit, shots=1).statevector


# =============================================================================
# Protocol circuit builders
# =============================================================================
def pauli_error_gates(circuit: Circuit, code: int, q: int = 0) -> Circuit:
    """Append the Pauli error ``code`` (bit0 = X part, bit1 = Z part) to ``circuit``."""
    if code & 1:
        circuit.x(q)
    if code & 2:
        circuit.z(q)
    return circuit


def bb84_alice_circuit(bit: int, basis: int) -> Circuit:
    r"""Alice's preparation: :math:`H^{\text{basis}}X^{\text{bit}}|0\rangle`."""
    c = Circuit(1, 0, name=f"alice(bit={bit},basis={'X' if basis else 'Z'})")
    if bit:
        c.x(0)
    if basis:
        c.h(0)
    return c


def bob_measure_circuit(basis: int) -> Circuit:
    """Bob's measurement: H before a Z-measurement realises an X-basis measurement."""
    c = Circuit(1, 1, name=f"bob(basis={'X' if basis else 'Z'})")
    if basis:
        c.h(0)
    c.measure(0, 0)
    return c


def bb84_transmission_circuit(bit: int, alice_basis: int, bob_basis: int,
                              error_code: int = 0, channel_marker: bool = True) -> Circuit:
    """Complete one-qubit BB84 circuit: Alice -> channel -> Bob.

    ``channel_marker`` inserts an identity gate representing the quantum channel (so an
    Aer noise model can be attached to it); sampled Pauli errors (``error_code``) are
    inserted right after it.
    """
    c = Circuit(1, 1, name="BB84")
    if bit:
        c.x(0)
    if alice_basis:
        c.h(0)
    c.barrier()
    if channel_marker:
        c.id(0)
    pauli_error_gates(c, error_code)
    c.barrier()
    if bob_basis:
        c.h(0)
    c.measure(0, 0)
    return c


def eve_intercept_circuit(bit: int, alice_basis: int, eve_basis: int) -> Circuit:
    """Alice's preparation followed by Eve's measurement in ``eve_basis`` (first segment)."""
    c = Circuit(1, 1, name="Eve-intercept")
    if bit:
        c.x(0)
    if alice_basis:
        c.h(0)
    c.barrier()
    if eve_basis:
        c.h(0)
    c.measure(0, 0)
    return c


def eve_resend_circuit(eve_outcome: int, eve_basis: int, bob_basis: int, error_code: int = 0,
                       channel_marker: bool = True) -> Circuit:
    """Eve's replacement state followed by the channel and Bob's measurement (second segment)."""
    c = Circuit(1, 1, name="Eve-resend")
    if eve_outcome:
        c.x(0)
    if eve_basis:
        c.h(0)
    c.barrier()
    if channel_marker:
        c.id(0)
    pauli_error_gates(c, error_code)
    c.barrier()
    if bob_basis:
        c.h(0)
    c.measure(0, 0)
    return c


def b92_alice_circuit(bit: int) -> Circuit:
    r"""B92 preparation: bit 0 -> :math:`|0\rangle`, bit 1 -> :math:`|+\rangle=H|0\rangle`."""
    c = Circuit(1, 0, name=f"B92-alice(bit={bit})")
    if bit:
        c.h(0)
    return c


def b92_transmission_circuit(bit: int, bob_basis: int, error_code: int = 0,
                             channel_marker: bool = True) -> Circuit:
    c = Circuit(1, 1, name="B92")
    if bit:
        c.h(0)
    c.barrier()
    if channel_marker:
        c.id(0)
    pauli_error_gates(c, error_code)
    c.barrier()
    if bob_basis:
        c.h(0)
    c.measure(0, 0)
    return c


def bell_pair_circuit() -> Circuit:
    r""":math:`|\Phi^+\rangle = (|00\rangle+|11\rangle)/\sqrt2` via H and CNOT."""
    c = Circuit(2, 0, name="Bell pair")
    c.h(0).cx(0, 1)
    return c


def e91_circuit(angle_a: float, angle_b: float) -> Circuit:
    """Bell pair + measurement of Alice's qubit along ``angle_a`` and Bob's along ``angle_b``
    (directions in the X-Z plane, implemented by ``Ry(-angle)`` followed by a Z measurement)."""
    c = Circuit(2, 2, name="E91")
    c.h(0).cx(0, 1)
    c.barrier()
    c.ry(-angle_a, 0).ry(-angle_b, 1)
    c.measure(0, 0).measure(1, 1)
    return c
