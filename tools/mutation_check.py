#!/usr/bin/env python3
"""Mutation check of the independent-reference test suite ("do the tests fail when the physics is wrong?").

Copies the project to a temporary directory, injects one deliberate bug at a time into ``src/`` and runs
``tests.test_independent_reference`` on the copy.  A mutation that is NOT caught would indicate a gap in the tests.
The shipped project is never modified.  Writes results/validation/mutation_check.json.   Takes about a minute.
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MUTATIONS = {
    "depolarizing Pauli weights lam/4 -> lam/3": ("src/quantum_channel.py", "dp = np.array([1 - 0.75 * lam, lam / 4, lam / 4, lam / 4])", "dp = np.array([1 - lam, lam / 3, lam / 3, lam / 3])"),
    "Eve re-prepares without the Hadamard": ("src/eavesdropping.py", "        reg.apply_gate(H, qubit, in_x)                # H^basis\n", "        pass\n"),
    "E91 Bob angle b3 = 3pi/4 -> pi": ("src/e91.py", "BOB_ANGLES = np.array([np.pi / 4, np.pi / 2, 3 * np.pi / 4])", "BOB_ANGLES = np.array([np.pi / 4, np.pi / 2, np.pi])"),
    "E91 CHSH sign flipped on one term": ("src/e91.py", "CHSH_TERMS = ((0, 0, +1), (0, 2, -1), (2, 0, +1), (2, 2, +1))", "CHSH_TERMS = ((0, 0, +1), (0, 2, +1), (2, 0, +1), (2, 2, +1))"),
    "B92 inference rule reversed (bit = basis)": ("src/b92.py", "(1 - bob_bases[mask]).astype(np.int8)", "bob_bases[mask].astype(np.int8)"),
    "Bob never applies H (always measures in Z)": ("src/quantum_channel.py", "        reg.apply_gate(H, 0, bob_bases == 1)         # Bob: basis change + Z measurement", "        pass"),
    "read-out error direction swapped": ("src/quantum_channel.py", "flip = np.where(bits == 0, np.asarray(u) < self.readout_01, np.asarray(u) < self.readout_10)", "flip = np.where(bits == 0, np.asarray(u) < self.readout_10, np.asarray(u) < self.readout_01)"),
    "Pauli composition uses AND instead of XOR": ("src/quantum_channel.py", "out[a ^ b] += p[a] * q[b]", "out[a & b] += p[a] * q[b]"),
    "Alice prepares |+> instead of |-> for bit 1 in X basis (skips X gate)": ("src/quantum_channel.py", "        reg.apply_gate(X, 0, prep_x)                 # Alice: X^bit\n", "        pass\n"),
}

if __name__ == "__main__":
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, (rel, old, new) in MUTATIONS.items():
            d = Path(tmp) / "copy"
            shutil.rmtree(d, ignore_errors=True)
            shutil.copytree(ROOT, d, ignore=shutil.ignore_patterns("__pycache__", "results", "notebooks", "*.ipynb", ".venv", "venv", ".git", ".pytest_cache"))
            f = d / rel
            text = f.read_text()
            if old not in text:
                raise SystemExit(f"mutation pattern not found (source changed?): {name}")
            f.write_text(text.replace(old, new, 1))
            out = subprocess.run([sys.executable, "-m", "unittest", "tests.test_independent_reference"], cwd=d, capture_output=True, text=True)
            n_fail = len(re.findall(r"^(?:FAIL|ERROR):", out.stderr, re.M))
            results.append({"mutation": name, "file": rel, "caught": out.returncode != 0, "failing_tests": n_fail})
            print(f"{name:72s} {'CAUGHT' if out.returncode != 0 else 'NOT CAUGHT  <-- test gap'}  ({n_fail} failing tests)")
    out_dir = ROOT / "results" / "validation"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "mutation_check.json").write_text(json.dumps({"n_mutations": len(results), "n_caught": sum(r["caught"] for r in results), "mutations": results}, indent=1))
    print(f"{sum(r['caught'] for r in results)} of {len(results)} injected bugs caught")
    sys.exit(0 if all(r["caught"] for r in results) else 1)
