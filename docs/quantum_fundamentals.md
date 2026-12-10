# Quantum fundamentals used in Q-SHIELD

This document summarises the quantum-mechanical background and how each concept is implemented in code
(`src/quantum_states.py`, `src/simulator.py`, `src/circuit_builder.py`). It is written for an engineering student;
Notebook 01 executes every statement below.

## 1. Bits and qubits
A classical bit is $0$ or $1$. A **qubit** is a unit vector in $\mathbb C^2$:
$$|\psi\rangle=\alpha|0\rangle+\beta|1\rangle,\qquad |\alpha|^2+|\beta|^2=1,\qquad |0\rangle=\begin{pmatrix}1\\0\end{pmatrix},\ |1\rangle=\begin{pmatrix}0\\1\end{pmatrix}.$$
Up to a global phase, $|\psi\rangle=\cos\tfrac\theta2|0\rangle+e^{i\varphi}\sin\tfrac\theta2|1\rangle$ (a point on the Bloch sphere with vector $\vec r=(\langle X\rangle,\langle Y\rangle,\langle Z\rangle)$; `bloch_vector`).

**Superposition** means $\alpha,\beta$ are both non-zero. The states $|\pm\rangle=(|0\rangle\pm|1\rangle)/\sqrt2$ are equal superpositions of the computational basis states.

## 2. Bases and measurement
* **Computational (Z) basis**: $\{|0\rangle,|1\rangle\}$, eigenstates of $Z$.
* **Hadamard (X) basis**: $\{|+\rangle,|-\rangle\}$, eigenstates of $X$.

**Born rule.** Measuring $|\psi\rangle$ in an orthonormal basis $\{|e_k\rangle\}$ gives outcome $k$ with probability $P(k)=|\langle e_k|\psi\rangle|^2$ and collapses the state to $|e_k\rangle$.
`measurement_probabilities(state, basis)` evaluates this; `BatchStateVector.measure` samples it with caller-supplied uniform random numbers (outcome 1 iff $u<P(1)$).

The two bases are **mutually unbiased**: $|\langle 0|{+}\rangle|^2=|\langle 0|{-}\rangle|^2=|\langle 1|{+}\rangle|^2=|\langle 1|{-}\rangle|^2=\tfrac12$.
A state prepared in one basis gives a deterministic result when measured in that basis and a fair coin flip in the other. This is the physical basis of BB84.

## 3. Gates (all unitary: $U^\dagger U=I$)
$$X=\begin{pmatrix}0&1\\1&0\end{pmatrix},\ Y=\begin{pmatrix}0&-i\\i&0\end{pmatrix},\ Z=\begin{pmatrix}1&0\\0&-1\end{pmatrix},\ H=\tfrac1{\sqrt2}\begin{pmatrix}1&1\\1&-1\end{pmatrix},\ R_y(\theta)=\begin{pmatrix}\cos\frac\theta2&-\sin\frac\theta2\\\sin\frac\theta2&\cos\frac\theta2\end{pmatrix}.$$

| gate | action | identities (verified numerically in tests) |
|---|---|---|
| $X$ | $|0\rangle\leftrightarrow|1\rangle$ | $XZ=-ZX$, $Y=iXZ$ |
| $Z$ | phase flip, $Z|1\rangle=-|1\rangle$ | $HZH=X$ |
| $H$ | $|0\rangle\to|+\rangle$, $|1\rangle\to|-\rangle$ | $H^2=I$, $HXH=Z$ |
| CNOT | flips target if control is $|1\rangle$ | $\mathrm{CNOT}(H\otimes I)|00\rangle=|\Phi^+\rangle$ |

## 4. State preparation and basis selection in BB84
Alice's bit $x$ and basis $a\in\{0\,(Z),1\,(X)\}$ give $|\psi_{x,a}\rangle=H^{a}X^{x}|0\rangle$, i.e. $|0\rangle,|1\rangle,|+\rangle,|-\rangle$ for $(x,a)=(0,0),(1,0),(0,1),(1,1)$.
Bob measures in basis $b$ by applying $H^{b}$ and then a $Z$ measurement (`bb84_transmission_circuit`). The probability that Bob reads $y$ is
$$P(y\mid x,a,b)=\begin{cases}\delta_{xy}&a=b\\ \tfrac12&a\ne b.\end{cases}$$

## 5. No-cloning theorem
Suppose a unitary $U$ satisfied $U|\psi\rangle|0\rangle=|\psi\rangle|\psi\rangle$ and $U|\phi\rangle|0\rangle=|\phi\rangle|\phi\rangle$. Taking the inner product of the two equations and using $U^\dagger U=I$ gives
$\langle\psi|\phi\rangle=\langle\psi|\phi\rangle^2$, hence $\langle\psi|\phi\rangle\in\{0,1\}$: only orthogonal (or identical) states can be copied by one device (Wootters & Zurek 1982; Dieks 1982).
BB84 uses states from two bases with $|\langle\psi|\phi\rangle|=1/\sqrt2$, so an eavesdropper cannot clone them. In code: `cnot_copier_fidelity` (CNOT copies $|0\rangle,|1\rangle$ with fidelity 1, $|+\rangle$ with $1/2$, $|-\rangle$ with $0$) and `cloning_overlap_constraint`.

## 6. Entanglement
$|\Phi^+\rangle=(|00\rangle+|11\rangle)/\sqrt2$ is not a product state. Its reduced state is maximally mixed ($\rho_A=I/2$, purity $1/2$) while the outcomes of $Z$ (and of $X$) measurements are perfectly correlated.
For measurements along directions $a,b$ in the X-Z plane, $E(a,b)=\cos(a-b)$. Used by `src/e91.py` (see `security_analysis.md` for the CHSH inequality).

## 7. Noise channels
Single-qubit Pauli channels $\rho\mapsto p_I\rho+p_XX\rho X+p_ZZ\rho Z+p_YY\rho Y$ with Kraus operators $\sqrt{p_k}P_k$: bit flip, phase flip, depolarizing $\rho\mapsto(1-\lambda)\rho+\lambda I/2$ (Qiskit convention).
Measurement (detector) errors are classical flips of the reported bit. See `bb84_methodology.md` for their effect on the QBER.

## 8. Implementation map and validation
| concept | math | code | Qiskit equivalent |
|---|---|---|---|
| qubit register | $|0\ldots0\rangle$ | `BatchStateVector(batch, n)` | `QuantumCircuit(n)` |
| gates | unitary matrices | `Circuit.x/h/ry/cx`, `src.quantum_states` | `qc.x/h/ry/cx` |
| measurement | Born rule + collapse | `Circuit.measure`, `BatchStateVector.measure` | `qc.measure` |
| shots | frequencies | `run_circuit(circ, shots)` | `AerSimulator().run(qc, shots=...)` |
| noise | Kraus channel | `ChannelNoise` | `qiskit_aer.noise.NoiseModel` (via `to_aer_noise_model`) |

Qubit order: Q-SHIELD amplitudes are big-endian (qubit 0 = left tensor factor); Qiskit is little-endian. Count dictionaries use Qiskit's convention (classical bit 0 right-most).

**Validation of the simulator** (Notebook 01, `tests/test_quantum_states.py`): 300 random 2-qubit circuits agree with explicit Kronecker-product matrices to 1.57e-16;
simulated Born-rule frequencies agree with $\sin^2(\theta/2)$ within sampling error; norms are preserved through gates and collapse; the per-circuit executor and the batched engine give bit-identical BB84 trajectories (`tests/test_bb84.py::TestEngineEquivalence`).

*The Qiskit/Aer back-end has been cross-validated against Qiskit 2.6.3 and Qiskit Aer 0.18.4 (`tools/validate_qiskit.py`: 366/366 checks passed; `tests/test_qiskit_backend.py` passes).*
