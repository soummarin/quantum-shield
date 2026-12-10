# Security analysis methodology

> **Scope.** Q-SHIELD computes security *parameters* of simulated QKD sessions. It is **not** a composable-security proof, **not** a finite-key security analysis and its keys are **not** to be used cryptographically.

## 1. The six distinct stages
Quantum transmission $\to$ basis reconciliation $\to$ parameter estimation $\to$ error correction $\to$ privacy amplification $\to$ final secret key. Q-SHIELD implements the first three.
A matching sifted key is *not* a secret key: Eve may hold partial information about it, the key may contain residual errors, and the classical channel must be authenticated.

## 2. Quantities computed (`src/security_analysis.py`)
* **QBER** $=k/n$ with $k$ errors in $n$ compared bits.
* **Confidence interval**: exact Clopper-Pearson (default) or Wilson score. Tests check textbook values and nominal coverage by simulation.
* **Excess-error hypothesis test**: $H_0:q\le q_0$ (known noise baseline) vs $H_1:q>q_0$, exact one-sided binomial test, $\alpha=0.05$.
* **Basis symmetry test**: two-proportion $z$-test of $\mathrm{QBER}_Z$ vs $\mathrm{QBER}_X$.
* **Illustrative abort rule**: abort if the QBER estimate (or, conservatively, its upper confidence limit) exceeds a threshold, default 11 %.
* **Asymptotic key fraction** (Shor-Preskill form): $r=\max\{0,\,1-h(Q)-f_{\rm EC}\,h(Q)\}$, $h$ the binary entropy; $f_{\rm EC}=1$ is the Shannon limit.

### What the 11 % threshold is and is not
The root of $1-2h(Q)=0$ is $Q^\ast=0.1100$ (computed numerically by `tolerable_qber()`), and for an error-correction inefficiency $f_{\rm EC}=1.2$ it falls to $0.0955$. These are **infinite-key, ideal-device** statements for BB84 with one-way post-processing (Shor & Preskill 2000).
In Q-SHIELD the threshold is an **experimental parameter** driving a toy abort decision. A real system needs a finite-key analysis with an explicit security parameter $\varepsilon$ (Tomamichel et al. 2012), accounts for error-correction leakage, and must withstand general attacks (not only intercept-resend). The 11 % threshold is not claimed to apply to B92 or E91.

## 3. Finite-sample effects (Experiment F)
QBER is estimated from a random subset of the sifted key. With $n$ sample bits the estimator's standard deviation is $\sqrt{q(1-q)/n}$ and the interval width scales as $1/\sqrt n$ (and as $1/n$ when no errors are seen: after 0 errors in $n$ trials the 95 % upper bound is about $3.7/n$).
**Coverage.** Of the 24 (scenario, $N$) cells of Experiment F, 8 have true QBER 0, where the interval always contains 0 (coverage 1 by construction); they say nothing about calibration and are excluded from the averages below.
Over the 16 informative cells the 200-run experiment observed coverages with mean 0.9619 and minimum 0.930 (an earlier all-cell mean of 0.9746 was inflated by the trivial cells).
The **exact** coverage of the implemented interval, obtained by summing the binomial distribution over all outcomes (including the random sample size), is at least 0.9513 in every informative cell (mean 0.9631), so the nominal 0.95 is met everywhere.
The lowest observed cell (Full intercept-resend, N = 10,000) has exact coverage 0.9540; its observed value is -1.62 standard errors from it (p = 0.12). With 200 runs per cell coverage is resolved only to about $\pm0.014$ and the minimum of 16 noisy estimates is biased downward:
if every cell had exactly its exact coverage, the probability of a minimum at or below 0.930 would be 51.6 %. A larger, independently seeded repetition (26,400 runs over the 16 cells) gave pooled coverage 0.9663 against an exact expectation of 0.9654
(largest cell deviation 2.07 standard errors; 2 of 16 cells with $p<0.05$, both above their exact value) and binomially dispersed sample errors (pooled residual variance 0.9916). Details: `docs/validation_report.md`.

**Decision errors.** At $N=200$ the plain threshold rule aborts 11.5 % of merely-noisy sessions (true QBER 5 %) and misses 5.0 % of full attacks; at $N\ge1000$ it aborts all full attacks and no noisy session.
The conservative rule (abort if the upper limit exceeds 11 %) aborts 100 % of *error-free* sessions at $N=200$ and still 52 % of noisy sessions at $N=1000$: a short sample cannot certify a low error rate.

## 4. Can eavesdropping be distinguished from noise? (Experiments C and D)
Independent error sources compose as $a\oplus b=a+b-2ab$, so the sifted-key QBER is $f/4+\lambda/2-f\lambda/4$ for an intercept-resend fraction $f$ plus depolarizing noise $\lambda$. A single QBER value therefore **cannot** attribute errors to the attacker.

| method | outcome in the simulation |
|---|---|
| calibrated noise baseline, one-sided binomial test ($\alpha=0.05$) | detection grows with sample size: smallest $f$ detected in $\ge90\%$ of runs is 0.15 at $N=5000$, 0.1 at $N=20000$, 0.05 at $N=80000$ (baseline $q_0=5\%$) |
| same test with a wrong baseline (assumed 5 %, true 7 % or 10 %) | false-alarm rate 99 % and 100 % **without any attacker** |
| basis asymmetry $\mathrm{QBER}_Z\ne\mathrm{QBER}_X$, scenarios matched at 10 % QBER | bit flip flagged in 100 %, phase flip 100 %, but Eve ($f=0.4$) only 3.5 % and depolarizing 3.0 % (nominal false-positive level 5 %) |
| ROC of the QBER estimate, Eve on top of calibrated noise | AUC 0.998 ($f=0.1$), 1.000 ($f=0.2$) |

**Interpretation.** (i) With a known baseline an excess over it is statistically detectable, with power growing with the number of compared bits. (ii) If the baseline is wrong, noise is mistaken for an attack. (iii) Asymmetric noise (bit/phase flip) is distinguishable from Eve by basis-resolved statistics, but depolarizing noise and a partial intercept-resend attack are not: they produce the same distribution of errors in both bases.
(iv) Consequently QKD security proofs attribute *all* errors to the adversary and bound her information from the observed QBER; statistics can bound what Eve might know, not prove that noise was natural.

## 5. E91 / CHSH
For $|\Phi^+\rangle$ and measurement directions $a,b$ in the X-Z plane, $E(a,b)=\langle A(a)\otimes A(b)\rangle=\cos a\cos b+\sin a\sin b=\cos(a-b)$ because $\langle ZZ\rangle=\langle XX\rangle=1$ and $\langle ZX\rangle=0$.
With $a_1=0,a_3=\pi/2,b_1=\pi/4,b_3=3\pi/4$: $S=E(a_1,b_1)-E(a_1,b_3)+E(a_3,b_1)+E(a_3,b_3)=4\cdot\tfrac1{\sqrt2}=2\sqrt2$; every local hidden-variable model satisfies $|S|\le2$ (CHSH 1969).

* **Depolarizing noise $\lambda$ on Bob's qubit** multiplies every correlator $\langle\sigma_i\otimes\sigma_j\rangle$ by $(1-\lambda)$: $S=2\sqrt2(1-\lambda)$, below 2 for $\lambda>1-1/\sqrt2\approx0.293$.
* **Intercept-resend on Bob's qubit** (random Z/X basis, fraction $f$): the attacked pair is a mixture of $\tfrac12(|00\rangle\langle00|+|11\rangle\langle11|)$ (giving $E=\cos a\cos b$) and $\tfrac12(|{+}{+}\rangle\langle{+}{+}|+|{-}{-}\rangle\langle{-}{-}|)$ (giving $E=\sin a\sin b$), whose average is $\tfrac12\cos(a-b)$. Hence $E\to(1-f/2)\cos(a-b)$ and $S=2\sqrt2(1-f/2)$: $\sqrt2\approx1.41$ for $f=1$, below 2 for $f>0.586$.
* Combined: $S=2\sqrt2(1-\lambda)(1-f/2)$ (`theory.e91_expected_chsh`). Simulation: ideal $S=2.808$, key-pair QBER $0$; the violation disappears at $\lambda\approx0.3$ and at $f\approx0.6$ (grid resolution 0.05 / 0.1).

## 6. Assumptions and limitations of the threat model
Only intercept-resend attacks (random or fixed basis), perfect single-qubit sources and detectors for Eve, noise applied after Eve, equal basis probabilities, no photon loss, authenticated public channel assumed, binomial intervals (sampling without replacement ignored).
Collective and coherent attacks, photon-number-splitting, detector blinding, trojan-horse and timing attacks are **not** modelled.
