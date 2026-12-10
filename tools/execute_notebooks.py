#!/usr/bin/env python3
"""Minimal in-process notebook executor.

Why this exists
---------------
The Q-SHIELD notebooks in this repository were executed with this script because the
build environment had no Jupyter / ipykernel / nbclient.  It runs every code cell, in
order, in ONE shared Python namespace, and stores the results as standard nbformat-4
outputs (stdout streams, ``execute_result`` text/HTML for the last expression,
``display_data`` for ``IPython.display.display`` calls and for matplotlib figures as PNG).

It is **not** a Jupyter kernel: no magics (``%matplotlib`` etc.), no widgets, no
``input()``.  The notebooks avoid those features.  On a normal machine you can (and
should) re-execute with Jupyter instead::

    jupyter nbconvert --to notebook --execute --inplace notebooks/*.ipynb

Usage::

    python tools/execute_notebooks.py notebooks/01_quantum_fundamentals.ipynb [...]
"""
from __future__ import annotations

import ast
import base64
import contextlib
import io
import json
import os
import sys
import time
import traceback
import types
from pathlib import Path


def _lines(text: str):
    return text.splitlines(keepends=True)


_ACTIVE: dict = {"outputs": None, "out": None}   # target of the cell currently being executed


def _flush_stdout() -> None:
    """Move text printed so far into a stream output, so prints and displays keep their order."""
    out, outputs = _ACTIVE["out"], _ACTIVE["outputs"]
    if out is not None and outputs is not None and out.getvalue():
        outputs.append({"output_type": "stream", "name": "stdout", "text": _lines(out.getvalue())})
        out.seek(0); out.truncate(0)



def _bundle(obj):
    data = {}
    if hasattr(obj, "_repr_markdown_"):
        md = obj._repr_markdown_()
        data["text/markdown"] = _lines(md)
        data["text/plain"] = _lines(md)
        return data
    if hasattr(obj, "_repr_html_"):
        try:
            html = obj._repr_html_()
            if html:
                data["text/html"] = _lines(html)
        except Exception:
            pass
    data["text/plain"] = _lines(repr(obj))
    return data


def _install_display_shim() -> None:
    """Provide ``IPython.display.display`` / ``Markdown`` when IPython is not installed.

    The shim appends rich display bundles to the outputs of the cell being executed (after flushing any
    text printed so far).  With a real IPython installation nothing is patched.
    """
    existing = sys.modules.get("IPython")
    if existing is not None and not getattr(existing, "_qshield_shim", False):
        return
    if existing is None:
        try:
            import IPython.display  # noqa: F401
            return
        except Exception:
            pass

    class Markdown:
        def __init__(self, data): self.data = data
        def _repr_markdown_(self): return self.data

    def display(*objs):
        for obj in objs:
            _flush_stdout()
            _ACTIVE["outputs"].append({"output_type": "display_data", "data": _bundle(obj), "metadata": {}})

    ipy = types.ModuleType("IPython")
    disp = types.ModuleType("IPython.display")
    disp.display, disp.Markdown = display, Markdown
    ipy.display, ipy._qshield_shim = disp, True
    # matplotlib inspects any module named IPython that is present in sys.modules; give the shim just
    # enough attributes for those probes to be no-ops.  (Local to this executor process only.)
    ipy.get_ipython = lambda: None
    ipy.version_info = (9, 0, 0, "")
    ipy.__version__ = "0.0-qshield-display-shim"
    sys.modules["IPython"], sys.modules["IPython.display"] = ipy, disp


def _figures_to_outputs():
    import matplotlib.pyplot as plt
    outs = []
    for num in plt.get_fignums():
        fig = plt.figure(num)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=100, bbox_inches="tight", facecolor="white")
        outs.append({"output_type": "display_data", "metadata": {},
                     "data": {"image/png": base64.b64encode(buf.getvalue()).decode("ascii"),
                              "text/plain": ["<Figure size %dx%d>" % tuple(int(v * fig.dpi) for v in fig.get_size_inches())]}})
    plt.close("all")
    return outs


def _result_bundle(value):
    data = {}
    if hasattr(value, "_repr_markdown_"):
        data["text/markdown"] = _lines(value._repr_markdown_())
    if hasattr(value, "_repr_html_"):
        try:
            html = value._repr_html_()
            if html:
                data["text/html"] = _lines(html)
        except Exception:
            pass
    data["text/plain"] = _lines(repr(value))
    return data


def execute_notebook(path: Path, verbose: bool = True) -> bool:
    import matplotlib
    matplotlib.use("Agg")
    nb = json.loads(path.read_text(encoding="utf-8"))
    os.chdir(path.parent)
    sys.path.insert(0, str(Path.cwd()))
    ns = {"__name__": "__main__"}
    _install_display_shim()
    t0 = time.time()
    count = 0
    ok = True
    for idx, cell in enumerate(nb["cells"]):
        if cell["cell_type"] != "code":
            continue
        src = "".join(cell["source"]) if isinstance(cell["source"], list) else cell["source"]
        count += 1
        cell["execution_count"] = count
        outputs = []
        out, err = io.StringIO(), io.StringIO()
        _ACTIVE["outputs"], _ACTIVE["out"] = outputs, out
        try:
            tree = ast.parse(src, filename=f"<cell {idx}>")
            last_expr = None
            if tree.body and isinstance(tree.body[-1], ast.Expr):
                last_expr = ast.Expression(tree.body.pop().value)
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                exec(compile(tree, f"<cell {idx}>", "exec"), ns)
                value = eval(compile(last_expr, f"<cell {idx}>", "eval"), ns) if last_expr is not None else None
        except Exception as exc:
            ok = False
            _flush_stdout()
            tb = traceback.format_exc().splitlines()
            outputs.append({"output_type": "error", "ename": type(exc).__name__, "evalue": str(exc), "traceback": tb})
            value = None
            print(f"[FAIL] cell {idx} of {path.name}\n" + "\n".join(tb), file=sys.stderr)
        _flush_stdout()
        if err.getvalue():
            outputs.append({"output_type": "stream", "name": "stderr", "text": _lines(err.getvalue())})
        outputs.extend(_figures_to_outputs())
        if value is not None:
            outputs.append({"output_type": "execute_result", "execution_count": count, "metadata": {},
                            "data": _result_bundle(value)})
        cell["outputs"] = outputs
        if not ok:
            break
    nb.setdefault("metadata", {})["qshield_execution"] = {
        "executor": "tools/execute_notebooks.py (in-process, not a Jupyter kernel)",
        "python": sys.version.split()[0], "all_cells_succeeded": ok,
        "seconds": round(time.time() - t0, 1), "code_cells_executed": count}
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if verbose:
        print(f"{'OK  ' if ok else 'FAIL'} {path.name}: {count} code cells in {time.time() - t0:.1f}s")
    return ok


if __name__ == "__main__":
    targets = [Path(p).resolve() for p in sys.argv[1:]]
    if not targets:
        sys.exit(__doc__)
    results = []
    for t in targets:
        cwd = os.getcwd()
        results.append(execute_notebook(t))
        os.chdir(cwd)
    sys.exit(0 if all(results) else 1)
