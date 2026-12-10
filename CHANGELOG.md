# Changelog

## 1.0.2 - full verification pass
* **Qiskit / Qiskit Aer verified:** cross-validated `Circuit.to_qiskit()`, `ChannelNoise.to_aer_noise_model()`, and `src/qiskit_backend.py` against Qiskit 2.6.3 and Qiskit Aer 0.18.4 using `tools/validate_qiskit.py` (366/366 checks passed, 0 failed, 0 errors; report in `results/qiskit_validation/`).
* **Full test suite verified with pytest:** all 127 unit tests pass with 0 skipped and 0 failures under both `pytest` (9.2.0) and `unittest`, including all 11 tests in `tests/test_qiskit_backend.py`.
* **Notebooks executed on a genuine Jupyter kernel:** all 5 notebooks (`01`..`05`) re-executed with `jupyter nbconvert --execute` (nbconvert 7.17.2, ipykernel 7.4.0); `tools/run_validation_suite.py` reports **PASSED** across all 4 stages (including table reproducibility across all 28 CSV tables).
* **Fixes & polish:** prioritized `DejaVu Sans` in `src/visualization.py` so check/cross glyphs render cleanly without font warnings on macOS; updated `tools/mutation_check.py` to ignore `.venv`/`.git` when copying; updated `tools/run_validation_suite.py` to keep the interpreter's `bin` directory on `PATH` for Jupyter kernels; added `.gitignore`; verified all 21 bibliographic references and DOIs; pinned exact tested versions (Python 3.13.2) in `requirements-tested.txt`.

## 1.0.1 - validation pass
* **Corrected a reporting error:** mean confidence-interval coverage had been averaged over all 24 finite-sample cells, including 8 cells with true QBER 0 where coverage is 1 by construction. It is now reported over the 16 informative cells; the original minimum (0.930) is retained and explained (see `docs/validation_report.md`).
* **Independent verification added:** exact density-matrix reference model (`tests/reference_models.py`), tests comparing it with `src/theory.py` and with the simulator, CHSH standard-error calibration test, mutation check (`tools/mutation_check.py`).
* **Coverage investigation:** `src/validation.py`, `tools/validate_coverage.py`, Figure 14, tables `table_F2_*`.
* **Qiskit/Aer:** self-reporting harness `tools/validate_qiskit.py`, extended `src/qiskit_backend.py`, stronger skip-guarded tests. **Still UNVERIFIED: Qiskit could not be installed (no network).**
* `tools/run_validation_suite.py`: one-command record of what could and could not be validated.
* Requirements split into tested (`requirements-tested.txt`, exact versions) and untested ranges.
* No simulation code and no experiment result was changed; 22 of 23 original tables are byte-identical after regeneration (the 23rd changed only in the corrected Experiment-F rows).

## 1.0.0 - first delivery
BB84, B92, E91-style protocols on a native NumPy state-vector simulator; intercept-resend attack; Pauli/read-out noise; security-parameter analysis; five notebooks; 13 figures; unit tests; documentation.
