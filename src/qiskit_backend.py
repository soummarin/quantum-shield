r"""Optional Qiskit / Qiskit Aer execution backend.

>>> VERIFICATION STATUS: UNVERIFIED <<<
This module was written against the public Qiskit >= 1.0 / Qiskit Aer >= 0.14 API but has **never been executed**:
both development sessions took place in an offline sandbox where Qiskit could not be installed.  Nothing in this
repository claims that it works.  ``tools/validate_qiskit.py`` is the self-reporting validation harness that must be run
(on a machine with ``pip install qiskit qiskit-aer``) before the status can change; it writes a PASS/FAIL report and
never edits expectations.  Every result in this repository was produced by the native simulator (``src/simulator.py``).

Design
------
The same :class:`~src.circuit_builder.Circuit` objects used by the native engine are exported with ``Circuit.to_qiskit()``
and executed on ``AerSimulator``.  Two ways of applying channel noise are supported so that each export path can be tested
separately:

* ``noise_mode="explicit"`` - sampled Pauli errors are inserted as gates (exactly like the native engine) and read-out
  flips are applied in NumPy.  This exercises circuit export and Aer *measurement* only.
* ``noise_mode="aer"`` - the circuit contains the ``id`` channel marker, and ``ChannelNoise.to_aer_noise_model()`` attaches
  the Pauli channel to ``id`` and a ``ReadoutError`` to every measurement.  This exercises the noise-model export.
  (Eve's own measurement is always executed on a noiseless backend, matching the native model of a perfect Eve detector.)

Because Aer draws its own random numbers, Aer and the native simulator can only be compared *statistically*, never
trajectory by trajectory.
"""
from __future__ import annotations

from typing import Dict, Optional, Sequence

import numpy as np

from .circuit_builder import (Circuit, bb84_transmission_circuit, eve_intercept_circuit, eve_resend_circuit)
from .quantum_channel import ChannelNoise

BACKEND_STATUS = "UNVERIFIED (never executed against Qiskit/Aer; run tools/validate_qiskit.py)"


def qiskit_available() -> bool:
    try:
        import qiskit  # noqa: F401
        import qiskit_aer  # noqa: F401
        return True
    except Exception:
        return False


def qiskit_versions() -> Dict[str, str]:
    out = {}
    for mod in ("qiskit", "qiskit_aer"):
        try:
            out[mod] = __import__(mod).__version__
        except Exception:
            out[mod] = "not installed"
    return out


def make_backend(noise: Optional[ChannelNoise] = None, seed: Optional[int] = None):
    """``AerSimulator`` with the noise model of ``noise`` (if any) and a fixed simulator seed (if given)."""
    from qiskit_aer import AerSimulator

    kwargs = {}
    if noise is not None and not noise.is_noiseless:
        kwargs["noise_model"] = noise.to_aer_noise_model()
    if seed is not None:
        kwargs["seed_simulator"] = int(seed)
    return AerSimulator(**kwargs)


def run_circuits(circuits: Sequence[Circuit], shots: int = 1, seed: Optional[int] = None,
                 noise: Optional[ChannelNoise] = None, memory: bool = False):
    """Export IR circuits, transpile (optimisation level 0 keeps the ``id`` channel markers) and run on Aer.

    Returns the Qiskit ``Result`` object (experiment ``i`` corresponds to ``circuits[i]``).
    """
    from qiskit import transpile

    backend = make_backend(noise, seed)
    qcs = [c.to_qiskit() for c in circuits]
    tqcs = transpile(qcs, backend, optimization_level=0)
    return backend.run(tqcs, shots=shots, memory=memory).result()


def run_on_aer(circuit: Circuit, shots: int = 1024, seed: Optional[int] = None,
               noise: Optional[ChannelNoise] = None) -> Dict[str, int]:
    """Counts of one circuit; keys follow Qiskit's convention (classical bit 0 = right-most character)."""
    return dict(run_circuits([circuit], shots, seed, noise).get_counts(0))


def bb84_outcome_probabilities_on_aer(shots: int = 20000, seed: int = 0,
                                      noise: Optional[ChannelNoise] = None) -> Dict[tuple, float]:
    """P(Bob reads 1) for all 8 (bit, Alice basis, Bob basis) combinations, estimated on Aer."""
    out = {}
    for bit in (0, 1):
        for a in (0, 1):
            for b in (0, 1):
                counts = run_on_aer(bb84_transmission_circuit(bit, a, b), shots, seed, noise)
                out[(bit, a, b)] = counts.get("1", 0) / shots
    return out


def run_bb84_session_on_aer(n_qubits: int, noise: Optional[ChannelNoise] = None, eve_probability: float = 0.0,
                            seed: int = 0, noise_mode: str = "explicit") -> dict:
    """One complete BB84 transmission + sifting with every qubit executed as its own circuit on Aer.

    Returns a dict with ``n_sifted``, ``qber``, ``qber_z``, ``qber_x``, ``n_z``, ``n_x`` and the raw arrays.
    Randomness for bits/bases/attack/Pauli samples comes from a NumPy generator seeded with ``seed``; Aer's measurement
    randomness is seeded with the same value.
    """
    if noise_mode not in ("explicit", "aer"):
        raise ValueError("noise_mode must be 'explicit' or 'aer'")
    noise = noise or ChannelNoise()
    rng = np.random.default_rng(seed)
    n = int(n_qubits)
    bits = rng.integers(0, 2, n)
    a_bases = rng.integers(0, 2, n)
    b_bases = rng.integers(0, 2, n)
    attacked = rng.random(n) < eve_probability
    e_bases = rng.integers(0, 2, n)
    codes = noise.sample_pauli_codes(rng.random(n)) if noise_mode == "explicit" else np.zeros(n, dtype=int)
    u_readout = rng.random(n)

    # stage 1: Eve measures the qubits she attacks (perfect detector -> noiseless backend)
    e_out = np.zeros(n, dtype=int)
    idx = np.flatnonzero(attacked)
    if idx.size:
        res1 = run_circuits([eve_intercept_circuit(int(bits[i]), int(a_bases[i]), int(e_bases[i])) for i in idx],
                            shots=1, seed=seed, noise=None, memory=True)
        e_out[idx] = [int(res1.get_memory(j)[0]) for j in range(idx.size)]

    # stage 2: (Eve's replacement state or Alice's state) -> channel -> Bob
    circs = []
    for i in range(n):
        if attacked[i]:
            circs.append(eve_resend_circuit(int(e_out[i]), int(e_bases[i]), int(b_bases[i]), int(codes[i])))
        else:
            circs.append(bb84_transmission_circuit(int(bits[i]), int(a_bases[i]), int(b_bases[i]), int(codes[i])))
    res2 = run_circuits(circs, shots=1, seed=seed, noise=noise if noise_mode == "aer" else None, memory=True)
    bob = np.array([int(res2.get_memory(i)[0]) for i in range(n)], dtype=np.int8)
    if noise_mode == "explicit":
        bob = noise.apply_readout(bob, u_readout)

    sift = a_bases == b_bases
    err = bits[sift] != bob[sift]
    zmask = a_bases[sift] == 0
    return {"n_sifted": int(sift.sum()), "qber": float(err.mean()),
            "qber_z": float(err[zmask].mean()) if zmask.any() else float("nan"),
            "qber_x": float(err[~zmask].mean()) if (~zmask).any() else float("nan"),
            "n_z": int(zmask.sum()), "n_x": int((~zmask).sum()), "errors": int(err.sum()),
            "errors_z": int(err[zmask].sum()), "errors_x": int(err[~zmask].sum()),
            "bits": bits, "a_bases": a_bases, "b_bases": b_bases, "bob": bob}
