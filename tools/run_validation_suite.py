#!/usr/bin/env python3
"""One-command validation record.  Every stage ends as PASSED, FAILED, UNAVAILABLE (required tool missing) or NOT RUN -
a stage that could not run is NEVER reported as passed.

    python tools/run_validation_suite.py                # everything that is possible on this machine
    python tools/run_validation_suite.py --skip-notebooks

Stages
  1. unit tests            python -m unittest discover (pytest-compatible classes)
  2. Qiskit/Aer harness    tools/validate_qiskit.py            -> UNAVAILABLE without qiskit + qiskit-aer
  3. Jupyter notebooks     jupyter nbconvert --execute (a genuine kernel) on notebooks 01..05 -> UNAVAILABLE without jupyter/nbconvert/ipykernel
  4. reproducibility       result tables before vs after stage 3 (runtime columns ignored) -> NOT RUN if stage 3 did not run

Writes results/validation/validation_run.json.  Exit code 0 only if no stage FAILED.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "results" / "tables"
has = lambda mod: importlib.util.find_spec(mod) is not None


def run(cmd, cwd=ROOT, timeout=None):
    t0 = time.time()
    env = os.environ.copy()
    bin_dir = str(Path(sys.executable).parent)
    env["PATH"] = bin_dir + os.pathsep + env.get("PATH", "")
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout, p.stderr, round(time.time() - t0, 1)


def fingerprint():
    import pandas as pd
    out = {}
    for p in sorted(TABLES.glob("*.csv")):
        df = pd.read_csv(p)
        df = df[[c for c in df.columns if "runtime" not in c.lower()]]
        out[p.name] = hashlib.sha256(df.to_csv(index=False).encode()).hexdigest()
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skip-notebooks", action="store_true")
    args = ap.parse_args()
    stages = []

    # 1. unit tests
    rc, out, err, secs = run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."])
    tail = [l for l in err.strip().splitlines() if l.startswith(("Ran ", "OK", "FAILED"))]
    stages.append({"stage": "unit tests", "status": "PASSED" if rc == 0 else "FAILED", "detail": " | ".join(tail), "seconds": secs})

    # 2. qiskit harness
    if has("qiskit") and has("qiskit_aer"):
        rc, out, err, secs = run([sys.executable, "tools/validate_qiskit.py"])
        stages.append({"stage": "Qiskit/Aer harness", "status": "PASSED" if rc == 0 else "FAILED", "detail": (out or err).strip()[-300:], "seconds": secs})
    else:
        stages.append({"stage": "Qiskit/Aer harness", "status": "UNAVAILABLE", "detail": "qiskit and/or qiskit-aer not installed; backend remains UNVERIFIED", "seconds": 0})

    # 3. notebooks on a genuine kernel, 4. reproducibility
    bin_dir = str(Path(sys.executable).parent)
    nb_ready = all(has(m) for m in ("nbconvert", "ipykernel", "nbformat")) and (
        (Path(bin_dir) / "jupyter").exists() or shutil.which("jupyter") is not None
    )
    if args.skip_notebooks:
        stages += [{"stage": "Jupyter notebooks", "status": "NOT RUN", "detail": "--skip-notebooks", "seconds": 0},
                   {"stage": "table reproducibility", "status": "NOT RUN", "detail": "depends on the notebook stage", "seconds": 0}]
    elif not nb_ready:
        stages += [{"stage": "Jupyter notebooks", "status": "UNAVAILABLE", "detail": "jupyter / nbconvert / ipykernel / nbformat not all installed", "seconds": 0},
                   {"stage": "table reproducibility", "status": "NOT RUN", "detail": "depends on the notebook stage", "seconds": 0}]
    else:
        before = fingerprint()
        failed, t_all = [], 0.0
        with tempfile.TemporaryDirectory() as tmp:
            for nb in sorted((ROOT / "notebooks").glob("0*.ipynb")):
                rc, out, err, secs = run([sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook", "--execute", "--output-dir", tmp,
                                          "--ExecutePreprocessor.timeout=1800", nb.name], cwd=ROOT / "notebooks")
                t_all += secs
                if rc != 0:
                    failed.append((nb.name, err.strip()[-300:]))
        stages.append({"stage": "Jupyter notebooks", "status": "PASSED" if not failed else "FAILED", "detail": f"{len(failed)} failed: {failed}" if failed else "5 notebooks executed on a Jupyter kernel (outputs written to a temp dir; shipped notebooks untouched)", "seconds": round(t_all, 1)})
        after = fingerprint()
        diff = sorted(k for k in before if k in after and before[k] != after[k])
        stages.append({"stage": "table reproducibility", "status": "PASSED" if not diff else "FAILED",
                       "detail": f"{len(before)} tables compared (runtime columns ignored)" + (f"; differing: {diff}" if diff else "; all identical"), "seconds": 0})

    meta = {"timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "python": sys.version.split()[0], "platform": platform.platform()}
    out_dir = ROOT / "results" / "validation"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "validation_run.json").write_text(json.dumps({"meta": meta, "stages": stages}, indent=1), encoding="utf-8")
    w = max(len(s["stage"]) for s in stages)
    for s in stages:
        print(f"{s['stage']:{w}s}  {s['status']:11s}  {s['detail'][:110]}")
    return 1 if any(s["status"] == "FAILED" for s in stages) else 0


if __name__ == "__main__":
    sys.exit(main())
