#!/usr/bin/env python3
"""Self-reporting validation of the Qiskit / Aer backend.

Verified against Qiskit 2.6.3 and Qiskit Aer 0.18.4 (366/366 checks passed).

Run on a machine with ``pip install qiskit qiskit-aer``::

    python tools/validate_qiskit.py            # full run (several minutes)
    python tools/validate_qiskit.py --quick    # smaller shot / session sizes

What it checks (every probabilistic comparison is made against the INDEPENDENT exact reference ``tests/reference_models.py``
and, where meaningful, against the native simulator; expectations are never adapted to the observed values):

1. circuit conversion   - qubit/clbit counts and operation counts of ``Circuit.to_qiskit()``;
2. statevectors         - 200 random 2-qubit circuits, Qiskit ``Statevector`` vs native (qubit-order converted), fidelity >= 1 - 1e-10;
3. ideal outcomes       - BB84 (8), B92 (4) and E91 (9 angle pairs) outcome frequencies on Aer;
4. explicit Pauli gates - all 32 (BB84 combination x error code) circuits on a noiseless Aer;
5. noise-model export   - ``ChannelNoise.to_aer_noise_model()`` for 6 noise cases: Aer vs exact reference vs native simulator;
6. Qiskit convention    - ``depolarizing_error(lam, 1)`` really is rho -> (1-lam) rho + lam I/2 (the convention Q-SHIELD documents);
7. complete sessions    - BB84 sessions (ideal, noise, Eve, Eve + noise) executed circuit-by-circuit on Aer in both noise modes;
8. reproducibility      - identical Aer seed => identical counts.

Criteria: deterministic expectations (p = 0 or 1) need exact equality; probabilistic ones |z| <= 4.5 (about 150 such tests, so a
false failure of a correct backend has probability of order 0.1 %).  FAIL / ERROR rows are reported, never suppressed.

Outputs: results/qiskit_validation/qiskit_validation_report.{json,md}.  Exit code 0 = all passed, 1 = at least one FAIL/ERROR,
2 = Qiskit or Aer not installed (nothing is written in that case: there is nothing to report).
"""
import argparse
import json
import platform
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from src.qiskit_backend import qiskit_available, qiskit_versions, run_on_aer, run_bb84_session_on_aer  # noqa: E402

ZMAX = 4.5


class Report:
    def __init__(self):
        self.rows = []

    def add(self, group, name, status, **detail):
        self.rows.append({"group": group, "check": name, "status": status, **detail})

    def prob(self, group, name, k, n, p, zmax=ZMAX):
        """Observed k successes in n trials versus the exact probability p."""
        if p < 1e-9 or p > 1 - 1e-9:
            ok = (k == 0) if p < 0.5 else (k == n)
            self.add(group, name, "PASS" if ok else "FAIL", observed=k / n, expected=p, z=None, n=n, note="deterministic: exact equality required")
        else:
            z = (k / n - p) / np.sqrt(p * (1 - p) / n)
            self.add(group, name, "PASS" if abs(z) <= zmax else "FAIL", observed=k / n, expected=p, z=float(z), n=n)

    def two(self, group, name, k1, n1, k2, n2, zmax=ZMAX):
        """Two independent samples (e.g. Aer vs native) should estimate the same probability."""
        pooled = (k1 + k2) / (n1 + n2)
        if pooled < 1e-9 or pooled > 1 - 1e-9:
            ok = abs(k1 / n1 - k2 / n2) < 1e-12
            self.add(group, name, "PASS" if ok else "FAIL", observed=k1 / n1, expected=k2 / n2, z=None, n=n1, note="deterministic: exact equality required")
            return
        z = (k1 / n1 - k2 / n2) / np.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
        self.add(group, name, "PASS" if abs(z) <= zmax else "FAIL", observed=k1 / n1, expected=k2 / n2, z=float(z), n=n1)

    def flag(self, group, name, ok, **detail):
        self.add(group, name, "PASS" if ok else "FAIL", **detail)

    def guard(self, group, name, fn):
        try:
            fn()
        except Exception:
            self.add(group, name, "ERROR", traceback=traceback.format_exc())


NOISE_CASES = {"ideal": {}, "bit flip 0.2": dict(bf=0.2), "phase flip 0.2": dict(pf=0.2), "depolarizing 0.3": dict(dep=0.3),
               "read-out 0.02/0.08": dict(r01=0.02, r10=0.08), "composite": dict(bf=0.1, pf=0.1, dep=0.2, r01=0.03, r10=0.05)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true", help="smaller shot and session sizes")
    ap.add_argument("--seed", type=int, default=12345)
    args = ap.parse_args()
    if not qiskit_available():
        print("UNAVAILABLE: Qiskit and/or Qiskit Aer are not installed - nothing was validated, nothing was written.", file=sys.stderr)
        return 2

    from qiskit.quantum_info import Statevector
    from src.bb84 import run_bb84
    from src.circuit_builder import (b92_alice_circuit, b92_transmission_circuit, bb84_alice_circuit, bb84_transmission_circuit, bell_pair_circuit,
                                     e91_circuit, eve_intercept_circuit, eve_resend_circuit, run_circuit, statevector, Circuit)
    from src.e91 import ALICE_ANGLES, BOB_ANGLES
    from src.eavesdropping import InterceptResendEve
    from src.quantum_channel import ChannelNoise, QuantumLink
    from tests import reference_models as ref

    cn = lambda kw: ChannelNoise(bit_flip=kw.get("bf", 0.0), phase_flip=kw.get("pf", 0.0), depolarizing=kw.get("dep", 0.0),
                                 readout_01=kw.get("r01", 0.0), readout_10=kw.get("r10", 0.0))
    shots = 40_000 if args.quick else 200_000
    shots_noise = 20_000 if args.quick else 100_000
    n_session = 1500 if args.quick else 3000
    rep = Report()
    rng = np.random.default_rng(args.seed)
    t0 = time.time()

    # ---------------------------------------------------------------- 1. conversion
    def conversion():
        circs = []
        for bit in (0, 1):
            for a in (0, 1):
                circs.append(bb84_alice_circuit(bit, a))
                circs += [bb84_transmission_circuit(bit, a, b, error_code=c) for b in (0, 1) for c in (0, 3)]
        circs += [eve_intercept_circuit(1, 1, 0), eve_resend_circuit(1, 0, 1, 2), b92_transmission_circuit(0, 1), b92_alice_circuit(1),
                  bell_pair_circuit(), e91_circuit(np.pi / 4, 3 * np.pi / 4), Circuit(1, 1).ry(0.7, 0).s(0).y(0).measure(0, 0)]
        bad = []
        for c in circs:
            qc = c.to_qiskit()
            if (qc.num_qubits, qc.num_clbits, dict(qc.count_ops())) != (c.n_qubits, c.n_clbits, c.count_ops()):
                bad.append((c.name, dict(qc.count_ops()), c.count_ops()))
        rep.flag("conversion", f"{len(circs)} circuits: qubits, clbits and operation counts preserved", not bad, mismatches=bad[:5])
    rep.guard("conversion", "Circuit.to_qiskit structure", conversion)

    # ---------------------------------------------------------------- 2. statevectors
    def statevectors():
        def to_qiskit_order(v, n):
            return v.reshape((2,) * n).transpose(tuple(range(n))[::-1]).reshape(-1)
        worst = 1.0
        for _ in range(200):
            c = Circuit(2, 0)
            for _ in range(14):
                g = rng.choice(["h", "x", "y", "z", "s", "ry", "cx", "id"])
                q = int(rng.integers(0, 2))
                if g == "cx":
                    c.cx(q, 1 - q)
                elif g == "ry":
                    c.ry(float(rng.uniform(0, 2 * np.pi)), q)
                else:
                    getattr(c, g)(q)
            a = Statevector.from_instruction(c.to_qiskit()).data
            b = to_qiskit_order(statevector(c), 2)
            worst = min(worst, float(abs(np.vdot(a, b)) ** 2))
        rep.flag("statevector", "200 random 2-qubit circuits: |<Qiskit|native>|^2 >= 1 - 1e-10", worst >= 1 - 1e-10, min_fidelity=worst)
    rep.guard("statevector", "Qiskit statevector vs native", statevectors)

    # ---------------------------------------------------------------- 3. ideal outcome frequencies
    def native_k(kind, bit, a, b, noise, n, eve=None):
        link = QuantumLink(noise, eve)
        if kind == "bb84":
            rec = link.transmit(np.full(n, bit == 1), np.full(n, a == 1), np.full(n, b, dtype=np.int8), rng)
        else:
            rec = link.transmit(np.zeros(n, dtype=bool), np.full(n, bit == 1), np.full(n, b, dtype=np.int8), rng)
        return int(rec.bob_bits.sum())

    def outcomes(group, noise_kw, n):
        noise = cn(noise_kw)
        for bit in (0, 1):
            for a in (0, 1):
                for b in (0, 1):
                    p = ref.bb84_outcome_prob(bit, a, b, **noise_kw)
                    kq = run_on_aer(bb84_transmission_circuit(bit, a, b), n, args.seed, noise).get("1", 0)
                    kn = native_k("bb84", bit, a, b, noise, n)
                    lab = f"BB84 bit={bit} Alice={'ZX'[a]} Bob={'ZX'[b]}"
                    rep.prob(group, lab + " | Aer vs exact", kq, n, p)
                    rep.prob(group, lab + " | native vs exact", kn, n, p)
                    rep.two(group, lab + " | Aer vs native", kq, n, kn, n)
        for bit in (0, 1):
            for b in (0, 1):
                p = ref.b92_outcome_prob(bit, b, **noise_kw)
                kq = run_on_aer(b92_transmission_circuit(bit, b), n, args.seed, noise).get("1", 0)
                kn = native_k("b92", bit, 0, b, noise, n)
                lab = f"B92 bit={bit} Bob={'ZX'[b]}"
                rep.prob(group, lab + " | Aer vs exact", kq, n, p)
                rep.two(group, lab + " | Aer vs native", kq, n, kn, n)
    rep.guard("ideal_outcomes", "BB84 / B92 ideal frequencies", lambda: outcomes("ideal_outcomes", {}, shots))

    def e91_outcomes():
        for i, a in enumerate(ALICE_ANGLES):
            for j, b in enumerate(BOB_ANGLES):
                circ = e91_circuit(float(a), float(b))
                counts = run_on_aer(circ, shots, args.seed)
                k_eq = counts.get("00", 0) + counts.get("11", 0)
                p = (1 + np.cos(a - b)) / 2                      # P(equal outcomes) = (1 + E)/2 with E = cos(a-b)
                rep.prob("e91", f"E91 a={i} b={j}: P(equal outcomes) Aer vs (1+cos(a-b))/2", k_eq, shots, float(p))
                res = run_circuit(circ, shots, rng)
                k_nat = int(np.sum(res.memory[:, 0] == res.memory[:, 1]))
                rep.two("e91", f"E91 a={i} b={j}: Aer vs native", k_eq, shots, k_nat, shots)
    rep.guard("e91", "E91 correlations", e91_outcomes)

    # ---------------------------------------------------------------- 4. explicit Pauli gates (noiseless Aer)
    def explicit_pauli():
        for bit in (0, 1):
            for a in (0, 1):
                for b in (0, 1):
                    for code in range(4):
                        v = ref.ket(bit, a)
                        if code & 1:
                            v = ref.X @ v
                        if code & 2:
                            v = ref.Z @ v
                        p = float(abs(np.vdot(ref.ket(1, b), v)) ** 2)
                        k = run_on_aer(bb84_transmission_circuit(bit, a, b, error_code=code), shots_noise, args.seed).get("1", 0)
                        rep.prob("explicit_pauli", f"bit={bit} A={'ZX'[a]} B={'ZX'[b]} Pauli code {code}", k, shots_noise, p)
    rep.guard("explicit_pauli", "explicit Pauli-gate circuits", explicit_pauli)

    # ---------------------------------------------------------------- 5. noise-model export
    cases = {k: v for k, v in NOISE_CASES.items() if not args.quick or k in ("bit flip 0.2", "depolarizing 0.3", "composite")}
    for name, kw in cases.items():
        rep.guard("noise_model", f"noise case '{name}'", lambda name=name, kw=kw: outcomes(f"noise_model[{name}]", kw, shots_noise))

    def model_objects():
        m = cn(dict(bf=0.1, dep=0.2)).to_aer_noise_model()
        rep.flag("noise_model", "Pauli noise attached to the 'id' channel marker", "id" in set(m.noise_instructions), noise_instructions=sorted(map(str, m.noise_instructions)))
        rep.flag("noise_model", "noiseless config exports an ideal model", bool(cn({}).to_aer_noise_model().is_ideal()))
        rep.flag("noise_model", "noisy config exports a non-ideal model", not bool(m.is_ideal()))
    rep.guard("noise_model", "NoiseModel structure", model_objects)

    # ---------------------------------------------------------------- 6. Qiskit depolarizing convention
    def convention():
        from qiskit import transpile
        from qiskit_aer import AerSimulator
        from qiskit_aer.noise import NoiseModel, depolarizing_error
        lam = 0.2
        model = NoiseModel()
        model.add_all_qubit_quantum_error(depolarizing_error(lam, 1), ["id"])
        backend = AerSimulator(noise_model=model, seed_simulator=args.seed)
        for bit in (0, 1):
            qc = bb84_transmission_circuit(bit, 0, 0).to_qiskit()
            k = backend.run(transpile(qc, backend, optimization_level=0), shots=shots_noise).result().get_counts().get("1", 0)
            rep.prob("qiskit_convention", f"depolarizing_error({lam}) matched Z basis, bit {bit}: Q-SHIELD convention rho->(1-lam)rho+lam I/2",
                     k, shots_noise, ref.bb84_outcome_prob(bit, 0, 0, dep=lam))
    rep.guard("qiskit_convention", "Qiskit depolarizing_error convention", convention)

    # ---------------------------------------------------------------- 7. complete sessions
    scenarios = {"ideal": ({}, 0.0), "depolarizing 0.2": (dict(dep=0.2), 0.0), "bit flip 0.2": (dict(bf=0.2), 0.0),
                 "read-out 0.02/0.08": (dict(r01=0.02, r10=0.08), 0.0), "full Eve": ({}, 1.0), "Eve 0.5 + depolarizing 0.1": (dict(dep=0.1), 0.5),
                 "Eve 0.3 + composite noise": (dict(bf=0.1, pf=0.1, dep=0.2, r01=0.03, r10=0.05), 0.3)}
    if args.quick:
        scenarios = {k: v for k, v in scenarios.items() if k in ("depolarizing 0.2", "full Eve", "Eve 0.3 + composite noise")}

    def session(label, kw, f, mode):
        noise = cn(kw)
        s = run_bb84_session_on_aer(n_session, noise, f, seed=args.seed, noise_mode=mode)
        nat = run_bb84(n_qubits=n_session, noise=noise, eve=InterceptResendEve(f) if f > 0 else None, seed=args.seed + 1)
        ex = ref.bb84_exact(f=f, **kw)
        g = f"session[{mode}]"
        for key, k_a, n_a, k_n, n_n in (("QBER", s["errors"], s["n_sifted"], int(round(nat.qber_sifted * nat.n_sifted)), nat.n_sifted),
                                        ("QBER Z", s["errors_z"], s["n_z"], nat.errors_z, nat.n_z), ("QBER X", s["errors_x"], s["n_x"], nat.errors_x, nat.n_x)):
            p = ex[{"QBER": "qber", "QBER Z": "qber_z", "QBER X": "qber_x"}[key]]
            rep.prob(g, f"{label}: {key} Aer vs exact", k_a, n_a, p)
            rep.two(g, f"{label}: {key} Aer vs native", k_a, n_a, k_n, n_n)
    for mode in ("explicit", "aer"):
        for label, (kw, f) in scenarios.items():
            rep.guard(f"session[{mode}]", label, lambda label=label, kw=kw, f=f, mode=mode: session(label, kw, f, mode))

    # ---------------------------------------------------------------- 8. reproducibility
    def repro():
        c = bb84_transmission_circuit(0, 0, 1)
        a, b = run_on_aer(c, 5000, seed=7), run_on_aer(c, 5000, seed=7)
        rep.flag("reproducibility", "same Aer seed -> identical counts", a == b, counts_first=a, counts_second=b)
    rep.guard("reproducibility", "seeded reproducibility", repro)

    # ---------------------------------------------------------------- report
    rows = rep.rows
    n_pass = sum(r["status"] == "PASS" for r in rows)
    n_fail = sum(r["status"] == "FAIL" for r in rows)
    n_err = sum(r["status"] == "ERROR" for r in rows)
    meta = {"timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "versions": qiskit_versions(), "python": sys.version.split()[0],
            "platform": platform.platform(), "numpy": np.__version__, "quick": args.quick, "seed": args.seed, "z_criterion": ZMAX,
            "shots": shots, "shots_noise": shots_noise, "session_qubits": n_session, "seconds": round(time.time() - t0, 1)}
    out = ROOT / "results" / "qiskit_validation"
    out.mkdir(parents=True, exist_ok=True)
    (out / "qiskit_validation_report.json").write_text(json.dumps({"meta": meta, "summary": {"pass": n_pass, "fail": n_fail, "error": n_err, "total": len(rows)}, "checks": rows},
                                                                 indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    lines = ["# Qiskit / Aer backend validation report", "", f"Generated {meta['timestamp_utc']} with qiskit {meta['versions']['qiskit']}, qiskit-aer {meta['versions']['qiskit_aer']}, "
             f"Python {meta['python']} ({'quick' if args.quick else 'full'} mode, seed {args.seed}).", "",
             f"**{n_pass} passed, {n_fail} failed, {n_err} errors, {len(rows)} checks.**", ""]
    bad = [r for r in rows if r["status"] != "PASS"]
    if bad:
        lines += ["## Failures and errors", "", "| group | check | status | observed | expected | z |", "|---|---|---|---|---|---|"]
        for r in bad:
            lines.append(f"| {r['group']} | {r['check']} | {r['status']} | {r.get('observed', '')} | {r.get('expected', '')} | {r.get('z', '')} |")
        lines.append("")
        for r in bad:
            if "traceback" in r:
                lines += [f"### {r['group']} / {r['check']}", "```", r["traceback"], "```"]
    lines += ["## All checks", "", "| group | check | status | observed | expected | z |", "|---|---|---|---|---|---|"]
    for r in rows:
        f = lambda v: f"{v:.5g}" if isinstance(v, (int, float, np.floating)) and v is not None else ("" if v is None else str(v))
        lines.append(f"| {r['group']} | {r['check']} | {r['status']} | {f(r.get('observed'))} | {f(r.get('expected'))} | {f(r.get('z'))} |")
    (out / "qiskit_validation_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"qiskit validation: {n_pass} passed, {n_fail} failed, {n_err} errors of {len(rows)} checks -> {out}")
    return 0 if (n_fail == 0 and n_err == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
