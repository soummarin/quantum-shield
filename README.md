# Q-SHIELD - Quantum Secure Communication & Eavesdropping Detection Framework

**A modular research and teaching simulator for quantum key distribution (QKD):** BB84 (core), B92 (extension), an educational E91 / CHSH extension, an intercept-resend eavesdropper, configurable Pauli-channel and detector noise, and a statistical security-parameter analysis - with reproducible experiments, five executed notebooks, 14 figures and an automated test-suite.

> **Q-SHIELD does not provide real-world cryptographic security.** It simulates idealised quantum systems on a classical computer, stops after *parameter estimation* (no error correction, no privacy amplification, no authentication) and never produces a final secret key. Do not use its output as cryptographic key material.

## Demo

![BB84 simulation with no eavesdropper, a partial attack and a full attack](docs/demo/demo.gif)

Three real runs of the BB84 simulator, 5,000 qubits each. Without an eavesdropper the key has no errors. When Eve intercepts half, then all of the qubits, the error rate rises to about 13 % and 25 %, above the 11 % limit, and the key is rejected. Rebuild it with `python tools/make_demo_gif.py` (needs ffmpeg).

## Validation status 

Status after the full verification pass (v1.0.2). Details: `docs/validation_report.md` and `results/validation/validation_run.json`.

| Component | Status | Evidence / limitation |
|---|---|---|
| Native NumPy simulator; BB84, B92, E91, noise, Eve | **PASSED** | checked against Kronecker-product linear algebra (max deviation 1.57e-16) **and** against an independent exact density-matrix model that imports nothing from `src` (`tests/reference_models.py`); 9 of 9 deliberately injected bugs are caught by these tests (`tools/mutation_check.py`) |
| Unit tests | **PASSED**: 127 of 127, 0 failed, 0 skipped | executed with both `pytest` (9.2.0) and `unittest` (`Ran 127 tests in 14.756s \| OK`), including all Aer-backed tests |
| Confidence-interval coverage (Experiment F) | **PASSED** after investigation | exact coverage of the implemented Clopper-Pearson interval is at least 0.9513 in every cell; the reported minimum 0.930 is sampling noise (see Experiment F); one *reporting* error (an all-cell mean inflated by trivial cells) was corrected; 26,400-run independent validation (`tools/validate_coverage.py`) matches exact coverage |
| Qiskit / Qiskit Aer backend | **PASSED** | cross-validated against Qiskit 2.6.3 and Qiskit Aer 0.18.4 via `tools/validate_qiskit.py`: **366 of 366 checks passed**, 0 failed, 0 errors (`results/qiskit_validation/qiskit_validation_report.md`) |
| Notebooks on a Jupyter kernel | **PASSED** | all 5 notebooks (`01`..`05`) executed cleanly on a genuine Jupyter kernel (`jupyter nbconvert --execute`, nbconvert 7.17.2 / ipykernel 7.4.0); all 28 CSV tables reproduced identically (runtime columns ignored) |

## 1. Project overview
Q-SHIELD implements three participants - **Alice** (prepares and encodes), **Bob** (measures) and **Eve** (intercepts) - and the full classical bookkeeping of BB84: random bits and bases, state preparation $H^aX^x|0\rangle$, basis reconciliation, sifted key, parameter estimation with confidence intervals and an illustrative abort decision. B92 and an E91-style protocol are built on the same engine.

## 2. Motivation
QKD security rests on physics (measurement disturbance, no-cloning) rather than computational hardness. A simulator that *executes the quantum circuits* and *measures* error rates - instead of quoting textbook numbers - lets students and researchers see how disturbance emerges, how noise masks or mimics it, and why finite statistics matter.

## 3. Research question
> *How effectively can QKD protocols detect eavesdropping attempts and maintain secure key generation under different quantum channel conditions?*

## 4. Key objectives
1. Implement BB84 with real circuits and validate sifting efficiency, QBER and agreement against derived expectations.
2. Implement a configurable intercept-resend attack and verify that the ~25 % QBER *emerges* from simulation.
3. Model bit-flip, phase-flip, depolarizing and detector noise; separate noise-induced from attack-induced errors.
4. Build a security-analysis module: QBER, confidence intervals, hypothesis tests, abort rule, finite-sample behaviour.
5. Add B92 (and optional E91), compare protocols on commonly defined metrics.
6. Deliver reproducible experiments, figures, tests and documentation, stating limitations honestly.

## 5. Quantum cryptography background
A qubit $|\psi\rangle=\alpha|0\rangle+\beta|1\rangle$ measured in a basis gives outcomes with Born-rule probabilities and collapses. The Z basis $\{|0\rangle,|1\rangle\}$ and X basis $\{|\pm\rangle\}$ are mutually unbiased, so a state prepared in one basis is random in the other. The **no-cloning theorem** forbids copying unknown non-orthogonal states, so an eavesdropper who wants information must measure - and measuring disturbs. Alice and Bob detect the disturbance as an elevated **quantum bit error rate (QBER)** on a publicly compared sample. See `docs/quantum_fundamentals.md`.

## 6. BB84 protocol
1. Alice draws bits $x_i$ and bases $a_i\in\{Z,X\}$, prepares $H^{a_i}X^{x_i}|0\rangle$ ($|0\rangle,|1\rangle,|+\rangle,|-\rangle$).
2. Bob draws bases $b_i$, applies $H^{b_i}$, measures in Z.
3. **Sifting:** keep positions with $a_i=b_i$ (expected half). Matched positions agree perfectly on an ideal channel; mismatched positions agree by chance only (raw agreement 3/4).
4. **Parameter estimation:** compare a random sample, estimate QBER, decide.
5. *(Not implemented:)* error correction, privacy amplification, authentication.

![workflow](results/figures/fig01_protocol_workflow.png)

## 7. B92 protocol
Two non-orthogonal states: bit 0 $\to|0\rangle$, bit 1 $\to|+\rangle$ ($|\langle0|+\rangle|^2=\tfrac12$). Bob measures in a random basis; Z-outcome 1 can only come from $|+\rangle$ (bit 1), X-outcome 1 only from $|0\rangle$ (bit 0); other outcomes are inconclusive. Ideal sifting efficiency 1/4 (BB84: 1/2). The role of non-orthogonality: no measurement distinguishes the states perfectly and neither can be copied.

## 8. System architecture
```
 notebooks/ 01..05  -->  src/experiments.py  -->  results/{tables,figures,experiment_logs}
                              |        |
        src/bb84.py  src/b92.py  src/e91.py            (protocols)
              |            |          |
              +---- src/quantum_channel.py (QuantumLink: Alice -> [Eve] -> noise -> Bob)
                          |                  |
        src/eavesdropping.py          src/circuit_builder.py (Circuit IR, executor, builders, to_qiskit)
                                             |
                                    src/simulator.py (BatchStateVector)  <-  src/quantum_states.py
        src/security_analysis.py (QBER, intervals, tests, abort rule)     src/theory.py (comparison only)
        src/visualization.py (figures, circuit drawer)                    src/qiskit_backend.py (optional, verified)
```
* **Batching is faithful:** one array holds $N$ *independent* single-qubit states; no operation mixes registers. The `"circuit"` engine builds one explicit `Circuit` per qubit; with identical random numbers both engines return **bit-identical** Bob results (unit-tested).
* **Common random numbers:** all randomness is drawn up-front and independent of the configuration, so runs with the same seed but different attack/noise settings are directly comparable.

## 9. Eavesdropping model
Intercept-resend with configurable per-qubit probability $f$ and basis strategy (random / always-Z / always-X): measure, then **prepare a fresh qubit** from the outcome and basis and forward it. Eve is placed next to Alice, has a perfect detector, and the channel noise acts afterwards. The expected full-attack QBER of 25 % is *not* coded anywhere; Notebook 03 derives it by Born-rule enumeration and then measures it.

![qber vs attack](results/figures/fig07_qber_vs_interception_probability.png)

## 10. Quantum noise models
Single-qubit Pauli channels $(p_I,p_X,p_Z,p_Y)$: **bit flip**, **phase flip**, **depolarizing** ($\rho\to(1-\lambda)\rho+\lambda I/2$, Qiskit convention), composed exactly on the Pauli group, plus classical **detector (read-out) errors** $r_{01},r_{10}$. A Pauli channel is simulated by sampling one Pauli gate per qubit - an exact trajectory method, checked against Kraus/density-matrix evolution. State fidelity at Bob's input is measured and compared with the exact value. `ChannelNoise.to_aer_noise_model()` exports the model to Qiskit Aer (verified against exact Kraus/density-matrix values in `tools/validate_qiskit.py`).

## 11. Security analysis methodology
QBER with exact (Clopper-Pearson) or Wilson intervals; one-sided binomial test against a noise baseline; basis-resolved two-proportion test ($\mathrm{QBER}_Z$ vs $\mathrm{QBER}_X$); configurable illustrative abort threshold (default 11 %); asymptotic key fraction $\max\{0,1-2h(Q)\}$ (root $Q^\ast=0.1100$). The threshold is an **experimental parameter**, not a composable-security result, and the key fraction is an infinite-key indicator - details and caveats in `docs/security_analysis.md`. The six stages (transmission, reconciliation, parameter estimation, error correction, privacy amplification, final key) are kept strictly separate; Q-SHIELD implements the first three.

## 12. Experimental setup
Master seed 2026; each run seeded from `(seed, experiment, sub-experiment, run)`. Parameter-estimation sample 20 % of the sifted key; 95 % intervals; abort threshold 11 %.

| Exp. | Question | Design |
|---|---|---|
| A | ideal BB84 baseline | $N\in\{10^3,10^4,10^5\}$, 30 runs each |
| B | intercept-resend vs QBER | $f=0,0.1,\dots,1$, $N=20\,000$, 40 runs each |
| C | channel noise | bit flip / phase flip / depolarizing / read-out, parameter 0-0.4 (17 levels), 30 runs, $N=20\,000$ |
| D | attack vs noise | QBER grid, 4 scenarios, detection power (calibrated baseline), mis-calibration, basis-asymmetry test, ROC |
| E | BB84 vs B92 | 5 scenarios, 30 runs, $N=20\,000$, metrics defined for both |
| F | finite samples | $N=200\dots100\,000$, 3 scenarios, 200 runs per cell |
| G | E91 / CHSH | depolarizing and intercept-resend sweeps, 20 000 pairs, 10 runs |

## 13. Actual results
All values below were produced by the executed experiments (`results/tables/*.csv`; logs in `results/experiment_logs/`). "Expected" columns are analytic comparisons, never inputs.

### Headline summary
| experiment | quantity | simulated | expected (theory) |
|---|---|---|---|
| A ideal BB84 | largest QBER over all runs (all sizes) | 0.0000 | 0.0000 |
| A ideal BB84 | sifting efficiency (N=100,000) | 0.5003 | 0.5000 |
| A ideal BB84 | bit agreement over all transmissions | 0.7502 | 0.7500 |
| B intercept-resend | QBER, full attack | 0.2496 | 0.2500 |
| B intercept-resend | slope of QBER vs interception probability | 0.2494 | 0.2500 |
| B intercept-resend | Pearson r of QBER vs interception probability | 0.9993 | 1.0000 |
| B intercept-resend | state fidelity at Bob, full attack | 0.7504 | 0.7500 |
| C channel noise | QBER, depolarizing lambda=0.2 | 0.0994 | 0.1000 |
| C channel noise | fidelity, depolarizing lambda=0.2 | 0.9004 | 0.9000 |
| D attack vs noise | QBER, full attack + depolarizing 0.1 | 0.2761 | 0.2750 |
| D attack vs noise | basis asymmetry flagged: Eve f=0.4 (should be ~alpha) | 0.0350 | 0.0500 |
| D attack vs noise | basis asymmetry flagged: depolarizing 0.2 (should be ~alpha) | 0.0300 | 0.0500 |
| D attack vs noise | basis asymmetry flagged: bit flip 0.2 | 1.0000 | 1.0000 |
| E BB84 vs B92 | B92 sifting efficiency, ideal | 0.2502 | 0.2500 |
| E BB84 vs B92 | BB84 sifting efficiency, ideal | 0.5002 | 0.5000 |
| E BB84 vs B92 | B92 QBER, full attack | 0.3335 | 0.3333 |
| F finite sample | lowest observed CP coverage, informative cells (200 runs; nominal 0.95) | 0.9300 | 0.9500 |
| F finite sample | that same cell: observed vs exact coverage of the implemented interval | 0.9300 | 0.9540 |
| F finite sample | mean CP coverage over the 16 informative cells (observed vs exact) | 0.9619 | 0.9631 |
| G E91 | CHSH S, ideal | 2.8084 | 2.8284 |

Differences are compatible with sampling error given the number of runs behind each row (see Notebook 05). The two "basis asymmetry flagged" rows for Eve and depolarizing noise are false-positive rates (nominal 5 %); the bit-flip row is a detection rate.

### Experiment A - ideal BB84
| n_qubits | n_runs | mean_sifting_efficiency | std_sifting_efficiency | std_theory_binomial | mean_raw_agreement | max_qber_sifted |
|---|---|---|---|---|---|---|
| 1000.0000 | 30.0000 | 0.4982 | 0.0175 | 0.0158 | 0.7479 | 0.0000 |
| 10000.0000 | 30.0000 | 0.5006 | 0.0055 | 0.0050 | 0.7492 | 0.0000 |
| 100000.0000 | 30.0000 | 0.5003 | 0.0013 | 0.0016 | 0.7502 | 0.0000 |

### Experiment B - intercept-resend ($N=20\,000$, 40 runs per $f$)
| f | QBER (mean) | QBER (std) | f/4 | fidelity | flagged vs 1% floor | aborted (>11%) |
|---|---|---|---|---|---|---|
| 0.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 | 0.0000 |
| 0.1000 | 0.0253 | 0.0015 | 0.0250 | 0.9748 | 1.0000 | 0.0000 |
| 0.2000 | 0.0502 | 0.0019 | 0.0500 | 0.9498 | 1.0000 | 0.0000 |
| 0.3000 | 0.0749 | 0.0024 | 0.0750 | 0.9250 | 1.0000 | 0.0000 |
| 0.4000 | 0.0994 | 0.0026 | 0.1000 | 0.9002 | 1.0000 | 0.0750 |
| 0.5000 | 0.1246 | 0.0029 | 0.1250 | 0.8754 | 1.0000 | 0.9750 |
| 0.6000 | 0.1498 | 0.0033 | 0.1500 | 0.8502 | 1.0000 | 1.0000 |
| 0.7000 | 0.1747 | 0.0038 | 0.1750 | 0.8252 | 1.0000 | 1.0000 |
| 0.8000 | 0.1995 | 0.0036 | 0.2000 | 0.8003 | 1.0000 | 1.0000 |
| 0.9000 | 0.2246 | 0.0039 | 0.2250 | 0.7755 | 1.0000 | 1.0000 |
| 1.0000 | 0.2496 | 0.0039 | 0.2500 | 0.7504 | 1.0000 | 1.0000 |

Full attack: QBER 0.2496 ± 0.0039; slope of QBER vs $f$ = 0.2494 ± 0.0004 (theory 0.25); Pearson $r=0.9993$. The 11 % abort rule first triggers in at least half of the runs at $f=0.5$ (grid step 0.1; analytic crossing $4\times0.11=0.44$); weaker attacks are still flagged against a known 1 % noise floor.

### Experiment C - noise (simulated QBER, analytic value in brackets)
| level | bit flip | phase flip | depolarizing | read-out |
|---|---|---|---|---|
| 0.05 | 0.0246 (0.0250) | 0.0249 (0.0250) | 0.0250 (0.0250) | 0.0500 (0.0500) |
| 0.1 | 0.0498 (0.0500) | 0.0498 (0.0500) | 0.0497 (0.0500) | 0.1004 (0.1000) |
| 0.2 | 0.0998 (0.1000) | 0.1001 (0.1000) | 0.0994 (0.1000) | 0.2011 (0.2000) |
| 0.3 | 0.1500 (0.1500) | 0.1492 (0.1500) | 0.1492 (0.1500) | 0.3018 (0.3000) |

Half of the runs abort for bit flip / phase flip / depolarizing from parameter 0.225 and for read-out error from 0.125 (analytic QBER crossing: 0.22 and 0.11).

![noise](results/figures/fig08_qber_vs_channel_noise.png)

### Experiment D - attack versus noise
Scenario summary:

| scenario | qber_mean | qber_std | qber_theory | qber_z | qber_x | fidelity | abort_rate |
|---|---|---|---|---|---|---|---|
| No attack, ideal channel | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0.0000 |
| Full intercept-resend | 0.2508 | 0.0043 | 0.2500 | 0.2502 | 0.2515 | 0.7497 | 1.0000 |
| Noisy channel (depol. 0.10) | 0.0504 | 0.0023 | 0.0500 | 0.0510 | 0.0498 | 0.9497 | 0.0000 |
| Attack + noise | 0.2761 | 0.0044 | 0.2750 | 0.2759 | 0.2763 | 0.7243 | 1.0000 |

Detection rate with a **calibrated** baseline (depolarizing 0.10, $q_0=5\%$), by transmission size:

| f | 5000 | 20000 | 80000 |
|---|---|---|---|
| 0.00 | 0.07 | 0.02 | 0.06 |
| 0.05 | 0.31 | 0.76 | 0.99 |
| 0.10 | 0.69 | 1.00 | 1.00 |
| 0.15 | 0.91 | 1.00 | 1.00 |
| 0.20 | 0.99 | 1.00 | 1.00 |
| 0.30 | 1.00 | 1.00 | 1.00 |
| 0.40 | 1.00 | 1.00 | 1.00 |

False alarms with a **mis-calibrated** baseline (no attacker present):

| true_depolarizing | assumed_baseline_qber | true_qber_theory | false_alarm_rate_no_eve | ci_low | ci_high |
|---|---|---|---|---|---|
| 0.1000 | 0.0500 | 0.0500 | 0.0600 | 0.0278 | 0.1248 |
| 0.1400 | 0.0500 | 0.0700 | 0.9900 | 0.9455 | 0.9982 |
| 0.2000 | 0.0500 | 0.1000 | 1.0000 | 0.9630 | 1.0000 |

Basis-resolved asymmetry test (scenarios matched at ~10 % QBER; rates for Eve/depolarizing are false-positive rates):

| scenario | mean_qber | mean_qber_z | mean_qber_x | asymmetry_detection_rate |
|---|---|---|---|---|
| Eve (f=0.4) | 0.1004 | 0.1007 | 0.1002 | 0.0350 |
| Depolarizing (0.20) | 0.0999 | 0.1000 | 0.0997 | 0.0300 |
| Bit flip (0.20) | 0.1003 | 0.2007 | 0.0000 | 1.0000 |
| Phase flip (0.20) | 0.0999 | 0.0000 | 0.1998 | 1.0000 |

![attack vs noise](results/figures/fig09_attack_vs_noise.png)
![robustness](results/figures/fig12_robustness_analysis.png)

### Experiment E - BB84 vs B92
| scenario | protocol | sifting_efficiency | qber_mean | qubits_per_sifted_bit | classical_bits_per_sifted_bit | abort_rate |
|---|---|---|---|---|---|---|
| Ideal | BB84 | 0.5002 | 0.0000 | 1.9993 | 3.9985 | 0.0000 |
| Ideal | B92 | 0.2502 | 0.0000 | 3.9973 | 3.9973 | 0.0000 |
| Depolarizing 0.10 | BB84 | 0.5002 | 0.0501 | 1.9993 | 3.9985 | 0.0000 |
| Depolarizing 0.10 | B92 | 0.2753 | 0.0912 | 3.6328 | 3.6328 | 0.0333 |
| Read-out error 0.05 | BB84 | 0.5002 | 0.0502 | 1.9993 | 3.9985 | 0.0000 |
| Read-out error 0.05 | B92 | 0.2749 | 0.0904 | 3.6383 | 3.6383 | 0.0333 |
| Full intercept-resend | BB84 | 0.5002 | 0.2500 | 1.9993 | 3.9985 | 1.0000 |
| Full intercept-resend | B92 | 0.3752 | 0.3335 | 2.6652 | 2.6652 | 1.0000 |
| Partial attack 0.3 + depol. 0.05 | BB84 | 0.5002 | 0.0961 | 1.9993 | 3.9985 | 0.0333 |
| Partial attack 0.3 + depol. 0.05 | B92 | 0.2988 | 0.1628 | 3.3466 | 3.3466 | 1.0000 |

![bb84 vs b92](results/figures/fig10_bb84_vs_b92.png)

### Experiment F - finite-sample behaviour
Fraction of sessions aborted by the plain threshold rule (estimate $>11\%$):

| n_qubits | Full intercept-resend | Ideal | Noise only, depol. 0.10 |
|---|---|---|---|
| 200.000 | 0.950 | 0.000 | 0.115 |
| 500.000 | 0.985 | 0.000 | 0.040 |
| 1000.000 | 1.000 | 0.000 | 0.000 |
| 2000.000 | 1.000 | 0.000 | 0.000 |
| 5000.000 | 1.000 | 0.000 | 0.000 |
| 10000.000 | 1.000 | 0.000 | 0.000 |
| 50000.000 | 1.000 | 0.000 | 0.000 |
| 100000.000 | 1.000 | 0.000 | 0.000 |

By the conservative rule (upper 95 % limit $>11\%$):

| n_qubits | Full intercept-resend | Ideal | Noise only, depol. 0.10 |
|---|---|---|---|
| 200.000 | 1.000 | 1.000 | 1.000 |
| 500.000 | 1.000 | 0.000 | 0.765 |
| 1000.000 | 1.000 | 0.000 | 0.515 |
| 2000.000 | 1.000 | 0.000 | 0.160 |
| 5000.000 | 1.000 | 0.000 | 0.000 |
| 10000.000 | 1.000 | 0.000 | 0.000 |
| 50000.000 | 1.000 | 0.000 | 0.000 |
| 100000.000 | 1.000 | 0.000 | 0.000 |

**Coverage of the 95 % Clopper-Pearson interval.** 8 of the 24 cells have true QBER 0 (coverage 1 by construction) and are excluded from the averages. Over the 16 informative cells the observed mean coverage is 0.9619 and the minimum is **0.930** (200 runs per cell). That minimum is retained and *not* a defect: the exact coverage of the implemented interval is at least 0.9513 in every cell (mean 0.9631); the lowest cell (Full intercept-resend, N = 10,000) has exact coverage 0.9540, and a minimum this low has probability 51.6 % under exact calibration (200 runs resolve coverage only to about ±0.014, and a minimum of 16 noisy estimates is biased downward). A larger independent repetition (26,400 runs, `tools/validate_coverage.py`) gives pooled coverage 0.9663 vs exact 0.9654. See `docs/validation_report.md` and Figure 14.

![coverage validation](results/figures/fig14_coverage_validation.png)

![finite sample](results/figures/fig11_finite_sample_confidence.png)

### Experiment G - E91 / CHSH
| sweep | level | S_mean | S_std | S_theory | key_qber_mean |
|---|---|---|---|---|---|
| depolarizing | 0.0000 | 2.8084 | 0.0319 | 2.8284 | 0.0000 |
| depolarizing | 0.1000 | 2.5396 | 0.0318 | 2.5456 | 0.0491 |
| depolarizing | 0.2000 | 2.2550 | 0.0309 | 2.2627 | 0.0983 |
| depolarizing | 0.3000 | 1.9742 | 0.0237 | 1.9799 | 0.1492 |
| depolarizing | 0.5000 | 1.4101 | 0.0250 | 1.4142 | 0.2479 |
| intercept_resend | 0.0000 | 2.8084 | 0.0319 | 2.8284 | 0.0000 |
| intercept_resend | 0.1000 | 2.6685 | 0.0361 | 2.6870 | 0.0242 |
| intercept_resend | 0.2000 | 2.5365 | 0.0332 | 2.5456 | 0.0492 |
| intercept_resend | 0.3000 | 2.3977 | 0.0282 | 2.4042 | 0.0753 |
| intercept_resend | 0.5000 | 2.1257 | 0.0268 | 2.1213 | 0.1258 |
| intercept_resend | 0.6000 | 1.9834 | 0.0253 | 1.9799 | 0.1509 |
| intercept_resend | 1.0000 | 1.4236 | 0.0442 | 1.4142 | 0.2475 |

![e91](results/figures/fig13_e91_chsh.png)

## 14. Discussion
* **Detection works, and is quantitative.** On an otherwise ideal channel the QBER is a linear thermometer of the interception probability ($f/4$), emerging from executed circuits; the measured state fidelity falls as $1-f/4$.
* **A single QBER number is ambiguous.** Because independent error sources compose as $a+b-2ab$, depolarizing noise and a partial attack with the same expected QBER are indistinguishable in the sifted-key error rate. A calibrated baseline restores detection power that grows with sample size, but a wrong baseline turns noise into false alarms. Basis-resolved statistics separate bit/phase-flip noise from Eve, not depolarizing noise from a partial attack. QKD security therefore treats *all* errors as potentially adversarial and bounds Eve's information from the observed QBER.
* **Noise corrupts rather than shortens the key.** Sifting efficiency is unaffected by noise, but the asymptotic key fraction collapses as QBER approaches ~11 %.
* **Finite statistics matter.** Intervals and estimator spread shrink as $1/\sqrt n$; at small $N$ both the plain and the conservative abort rules make decision errors (Experiment F).
* **B92 vs BB84.** B92 keeps about a quarter of the qubits (BB84: half) and, in this model, shows a larger error rate under both the attack and ordinary noise; the classical sifting cost per sifted bit is about 4 bits for both on the ideal channel (B92 is lower in noisy or attacked scenarios only because the impairments create extra, partly erroneous, conclusive clicks). These numbers describe an idealised two-state scheme, not practical B92 security.
* **E91.** On ideal pairs the CHSH value is close to the Tsirelson bound $2\sqrt2\approx2.83$ (2.808 in Experiment G; $>2$), and it falls below the classical bound under full interception or depolarizing noise beyond ~0.29, in line with $S=2\sqrt2(1-\lambda)(1-f/2)$.

## 15. Limitations
* **Simulation, not hardware.** Ideal single-qubit sources; no loss, dark counts, timing or side channels; perfect detectors for Eve; noise applied after Eve; equal basis probabilities.
* **Only intercept-resend** (random/fixed basis). No collective/coherent attacks, photon-number splitting or blinding attacks.
* **Post-processing not implemented:** no error correction, no privacy amplification, no authentication; the output is a *sifted key*, never a secret key. The asymptotic key fraction is an infinite-key indicator; the 11 % threshold is an experimental parameter. No composable finite-key bound.
* **Statistics:** binomial intervals (sampling without replacement ignored); E91 is a teaching simulation without loophole-free Bell tests.
* **Toolchain:** dependency lower bounds in `requirements.txt` / `requirements-core.txt` are conservative expectations (only the exact versions in `requirements-tested.txt` were exercised).
* B92 runtime and other timings are simulator times, not physical quantities.

## 16. Installation
```bash
git clone <this repository> && cd Q-SHIELD
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-core.txt                      # core simulator, experiments, and unit tests
pip install -r requirements.txt                           # full stack: + Qiskit/Aer, Jupyter, pytest
```
Verified end-to-end with Python 3.13.2, NumPy 2.5.5, SciPy 1.18.1, pandas 3.1.2, Matplotlib 3.11.2, seaborn 0.13.2, scikit-learn 1.10.0, Qiskit 2.6.3, Qiskit Aer 0.18.4, pytest 9.2.0, Jupyter 1.1.1, nbconvert 7.17.2, ipykernel 7.4.0, and nbformat 5.11.1 (exact tested pins in `requirements-tested.txt`).

Run the tests:
```bash
pytest -v                                        # 127 passed, 0 skipped, 0 failed
python -m unittest discover -s tests -t . -v     # equivalent standard-library runner
```
Qiskit cross-validation (included in `pytest` and the full validation suite): `python -m unittest tests.test_qiskit_backend -v`, and the full self-reporting harness `python tools/validate_qiskit.py [--quick]` (writes `results/qiskit_validation/qiskit_validation_report.{json,md}`).

## 17. Notebook execution
```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/0*.ipynb      # genuine Jupyter kernel (used for shipped outputs)
python tools/execute_notebooks.py notebooks/0*.ipynb                        # lightweight fallback when Jupyter is absent
python tools/run_experiments.py [--only A B ...] [--seed N]                 # experiments only (tables + logs)
```
One command that records all validation stages (`unit tests`, `Qiskit/Aer harness`, `Jupyter notebooks`, `table reproducibility`) to `results/validation/validation_run.json`:
```bash
python tools/run_validation_suite.py
python tools/validate_coverage.py      # supplementary confidence-interval coverage validation (~1-2 min)
python tools/mutation_check.py         # do the independent-reference tests catch injected bugs? (~40s)
```
Execute in order 01 -> 05 (Notebook 05 re-uses the tables written by 02-04 and recomputes any that are missing). Saved-output Jupyter execution record:

| notebook | code cells executed | all cells succeeded | seconds |
|---|---|---|---|
| 01_quantum_fundamentals.ipynb | 14 | True | 4.9 |
| 02_bb84_implementation.ipynb | 12 | True | 8.8 |
| 03_eavesdropping_attacks.ipynb | 13 | True | 9.0 |
| 04_quantum_channel_noise.ipynb | 13 | True | 42.1 |
| 05_advanced_protocols_and_evaluation.ipynb | 18 | True | 36.4 |

## 18. Project structure
```
Q-SHIELD/
├── docs/
│   ├── bb84_methodology.md
│   ├── quantum_fundamentals.md
│   ├── security_analysis.md
│   ├── technical_report.md
│   └── validation_report.md
├── notebooks/
│   ├── 01_quantum_fundamentals.ipynb
│   ├── 02_bb84_implementation.ipynb
│   ├── 03_eavesdropping_attacks.ipynb
│   ├── 04_quantum_channel_noise.ipynb
│   └── 05_advanced_protocols_and_evaluation.ipynb
├── results/
│   ├── experiment_logs/
│   │   └── ... (8 files)
│   ├── figures/
│   │   └── ... (14 files)
│   ├── qiskit_validation/
│   │   ├── qiskit_validation_report.json
│   │   └── qiskit_validation_report.md
│   ├── tables/
│   │   └── ... (46 files)
│   └── validation/
│       ├── mutation_check.json
│       └── validation_run.json
├── src/
│   ├── __init__.py
│   ├── b92.py
│   ├── bb84.py
│   ├── circuit_builder.py
│   ├── e91.py
│   ├── eavesdropping.py
│   ├── experiments.py
│   ├── qiskit_backend.py
│   ├── quantum_channel.py
│   ├── quantum_states.py
│   ├── security_analysis.py
│   ├── simulator.py
│   ├── theory.py
│   ├── validation.py
│   └── visualization.py
├── tests/
│   ├── __init__.py
│   ├── reference_models.py
│   ├── test_b92.py
│   ├── test_bb84.py
│   ├── test_e91.py
│   ├── test_eavesdropping.py
│   ├── test_experiments.py
│   ├── test_independent_reference.py
│   ├── test_noise.py
│   ├── test_qiskit_backend.py
│   ├── test_quantum_states.py
│   ├── test_security_analysis.py
│   └── test_validation.py
├── tools/
│   ├── execute_notebooks.py
│   ├── mutation_check.py
│   ├── run_experiments.py
│   ├── run_validation_suite.py
│   ├── validate_coverage.py
│   └── validate_qiskit.py
├── .gitignore
├── CHANGELOG.md
├── LICENSE
├── README.md
├── pyproject.toml
├── requirements-core.txt
├── requirements-tested.txt
└── requirements.txt
```

## 19. Technologies used
Python 3, NumPy (state-vector engine), SciPy (binomial tests, Clopper-Pearson), pandas, Matplotlib and seaborn (figures; custom circuit drawer), scikit-learn (ROC/AUC only), pytest / `unittest`, Jupyter (`nbconvert` / `ipykernel` / `nbformat`), and optional Qiskit and Qiskit Aer (circuit export and cross-validation, verified against Qiskit 2.6.3 / Aer 0.18.4).

## 20. References
[1] C. H. Bennett and G. Brassard, "Quantum cryptography: Public key distribution and coin tossing," *Proc. IEEE Int. Conf. on Computers, Systems and Signal Processing*, Bangalore, India, Dec. 1984, pp. 175-179.
[2] C. H. Bennett, "Quantum cryptography using any two nonorthogonal states," *Phys. Rev. Lett.* **68**, 3121 (1992). doi:10.1103/PhysRevLett.68.3121
[3] A. K. Ekert, "Quantum cryptography based on Bell's theorem," *Phys. Rev. Lett.* **67**, 661 (1991). doi:10.1103/PhysRevLett.67.661
[4] W. K. Wootters and W. H. Zurek, "A single quantum cannot be cloned," *Nature* **299**, 802-803 (1982). doi:10.1038/299802a0
[5] D. Dieks, "Communication by EPR devices," *Phys. Lett. A* **92**(6), 271-272 (1982). doi:10.1016/0375-9601(82)90084-6
[6] P. W. Shor and J. Preskill, "Simple proof of security of the BB84 quantum key distribution protocol," *Phys. Rev. Lett.* **85**, 441 (2000). doi:10.1103/PhysRevLett.85.441
[7] D. Mayers, "Unconditional security in quantum cryptography," *J. ACM* **48**(3), 351-406 (2001). doi:10.1145/382780.382781
[8] H.-K. Lo and H. F. Chau, "Unconditional security of quantum key distribution over arbitrarily long distances," *Science* **283**, 2050-2056 (1999). doi:10.1126/science.283.5410.2050
[9] N. Gisin, G. Ribordy, W. Tittel and H. Zbinden, "Quantum cryptography," *Rev. Mod. Phys.* **74**, 145 (2002). doi:10.1103/RevModPhys.74.145
[10] V. Scarani, H. Bechmann-Pasquinucci, N. J. Cerf, M. Dusek, N. Lutkenhaus and M. Peev, "The security of practical quantum key distribution," *Rev. Mod. Phys.* **81**, 1301 (2009). doi:10.1103/RevModPhys.81.1301
[11] M. Tomamichel, C. C. W. Lim, N. Gisin and R. Renner, "Tight finite-key analysis for quantum cryptography," *Nat. Commun.* **3**, 634 (2012). doi:10.1038/ncomms1631
[12] R. Renner, "Security of quantum key distribution," PhD thesis, ETH Zurich (2005), arXiv:quant-ph/0512258.
[13] J. F. Clauser, M. A. Horne, A. Shimony and R. A. Holt, "Proposed experiment to test local hidden-variable theories," *Phys. Rev. Lett.* **23**, 880 (1969). doi:10.1103/PhysRevLett.23.880
[14] J. S. Bell, "On the Einstein Podolsky Rosen paradox," *Physics Physique Fizika* **1**(3), 195-200 (1964). doi:10.1103/PhysicsPhysiqueFizika.1.195
[15] G. Brassard and L. Salvail, "Secret-key reconciliation by public discussion," *Advances in Cryptology - EUROCRYPT '93*, LNCS 765, Springer (1994), pp. 410-423. doi:10.1007/3-540-48285-7_35
[16] C. H. Bennett, G. Brassard and J.-M. Robert, "Privacy amplification by public discussion," *SIAM J. Comput.* **17**(2), 210-229 (1988). doi:10.1137/0217014
[17] C. J. Clopper and E. S. Pearson, "The use of confidence or fiducial limits illustrated in the case of the binomial," *Biometrika* **26**(4), 404-413 (1934). doi:10.1093/biomet/26.4.404
[18] E. B. Wilson, "Probable inference, the law of succession, and statistical inference," *J. Am. Stat. Assoc.* **22**(158), 209-212 (1927). doi:10.1080/01621459.1927.10502953
[19] M. A. Nielsen and I. L. Chuang, *Quantum Computation and Quantum Information*, Cambridge University Press (2000; 10th anniversary ed. 2010), ISBN 978-1-107-00217-3.
[20] S. Pirandola et al., "Advances in quantum cryptography," *Adv. Opt. Photon.* **12**(4), 1012-1236 (2020). doi:10.1364/AOP.361502
[21] Qiskit (open-source SDK) and Qiskit Aer (simulator and noise models): https://github.com/Qiskit/qiskit , https://github.com/Qiskit/qiskit-aer ; Qiskit Aer documentation: https://qiskit.github.io/qiskit-aer/

*All bibliographic entries, DOIs, journal metadata, and URLs above have been verified against publisher records.*


## Documentation
`docs/quantum_fundamentals.md` - `docs/bb84_methodology.md` - `docs/security_analysis.md` - `docs/technical_report.md` - `docs/validation_report.md` - `CHANGELOG.md`

*License: MIT (see `LICENSE`). Q-SHIELD is a research/teaching simulator without any security guarantee.*
