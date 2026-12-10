# BB84 methodology (and the B92 / E91 variants)

## 1. Protocol stages and what Q-SHIELD implements
| stage | description | status |
|---|---|---|
| 1. Quantum transmission | Alice prepares $H^aX^x|0\rangle$; link (Eve, noise); Bob measures | **implemented** (circuits executed) |
| 2. Basis reconciliation (sifting) | keep positions with $a_i=b_i$ | **implemented** |
| 3. Parameter estimation | publicly compare a random sample, estimate QBER, decide | **implemented** (statistics + illustrative abort rule) |
| 4. Information reconciliation (error correction) | e.g. Cascade | **not implemented** |
| 5. Privacy amplification | universal hashing | **not implemented** |
| 6. Authentication of the classical channel | information-theoretically secure MACs | **assumed**, not modelled |

The simulator therefore outputs a **sifted key** and a **remaining sifted key** (after the sample is discarded). Neither is a final secret key. `BB84Result` has no "final key" attribute (enforced by a unit test).

## 2. Random choices and the quantum link
Per run (`src/bb84.py`, `src/quantum_channel.py`): Alice bits $x_i$, Alice bases $a_i$, Bob bases $b_i$ are independent fair coins; then `QuantumLink.transmit` draws all remaining randomness up-front
(Eve's attack decision/basis/measurement draw, channel Pauli sample, Bob's measurement draw, read-out flip draw) *independently of the configuration*. Consequences:

* **Common random numbers:** runs with the same seed but different noise/attack settings are directly comparable, and the attacked set grows monotonically with the attack probability.
* **Engine equivalence:** the `"batched"` engine (one array of $N$ independent states) and the `"circuit"` engine (one explicit `Circuit` per qubit) consume the same numbers and return identical bits.

Link order: Alice $\to$ [Eve intercept-resend] $\to$ Pauli channel $\to$ Bob's basis change, Z measurement and detector error.

## 3. Metrics
| metric | definition (code) |
|---|---|
| raw key length | number of transmitted qubits $N$ (`n_sent`) |
| matching bases / sifted key length | $n_{\rm sifted}=\#\{i:a_i=b_i\}$ |
| sifting efficiency | $n_{\rm sifted}/N$ (theory $\tfrac12$, binomial scatter $\sqrt{0.25/N}$) |
| raw agreement rate | $\Pr[x_i=y_i]$ over *all* transmissions (theory $\tfrac34$ for an ideal channel) |
| key agreement rate | $1-\mathrm{QBER}$ over the sifted key |
| QBER (oracle) | error fraction over the *whole* sifted key; available to a simulation that sees both keys (`qber_sifted`, `qber_z`, `qber_x`) |
| QBER (estimate) | error fraction in the publicly compared sample (20 % of the sifted key by default) with Clopper-Pearson interval; this is what a real protocol could know |
| remaining sifted key length | sifted key minus the sample |
| key generation efficiency | remaining sifted key length / $N$ (about 0.4 by default) |
| state fidelity | $\langle\psi_{\rm Alice}|\rho_{\rm Bob}|\psi_{\rm Alice}\rangle$ at Bob's input (batched engine) |

## 4. Why the sifted key is shorter
Bob's basis is independent of Alice's, so $\Pr[a_i=b_i]=\tfrac12$. When the bases differ Bob's outcome is a fair coin independent of $x_i$; such positions carry no information and are discarded.
Hence $\mathbb E[n_{\rm sifted}]=N/2$, $\mathrm{Var}[n_{\rm sifted}]=N/4$. Announcing the bases does not reveal the bits because bases and bits are independent.

## 5. Intercept-resend attack and the 25 % error rate
Each qubit is attacked independently with probability $f$. Eve measures in a random basis, then **prepares a fresh qubit** from her outcome and basis (`InterceptResendEve.attack`: measure, reset, $X^{\rm outcome}$, $H^{\rm basis}$).
Conditioned on a sifted position:

* Eve's basis $=$ Alice's (prob. $\tfrac12$): she learns $x$ exactly and resends the same state: Bob errs with probability 0.
* Eve's basis $\ne$ Alice's (prob. $\tfrac12$): her outcome is a coin flip and her state lies in the wrong basis; Bob's matched-basis result errs with probability $\tfrac12$.

$$\mathrm{QBER}=f\cdot\tfrac12\cdot\tfrac12=\frac f4,\qquad \text{average fidelity at Bob}=1-\frac f4 ,\qquad \text{Eve's guess error on attacked sifted bits}=\tfrac14 .$$
These values are **not coded** in the simulator. Notebook 03 enumerates the cases from Born-rule probabilities (exact value 0.25) and then measures them from executed circuits: slope of QBER vs $f$ is 0.2494 ± 0.0004 (theory 0.25), Pearson $r=0.9993$.
Fixed-basis Eves (always Z or always X) also give 25 % on average but concentrate it in one basis ($\mathrm{QBER}_X=\tfrac12,\ \mathrm{QBER}_Z=0$ for an always-Z Eve).

## 6. Noise models and their effect
Pauli probabilities $(p_I,p_X,p_Z,p_Y)$ of the composite channel are obtained by convolution on the Pauli group (X then Z gives a Y component). For equal basis probabilities
$$e_Z=p_X+p_Y,\quad e_X=p_Z+p_Y,\quad \mathrm{QBER}_{\rm noise}=\tfrac12(e_Z+e_X),$$
detector errors add $\bar r=\tfrac12(r_{01}+r_{10})$, and independent sources combine as $a\oplus b=a+b-2ab$. Therefore the full model is
$$\mathrm{QBER}(f,\text{noise})=\tfrac12\big[(f/4)\oplus e_Z'\big]+\tfrac12\big[(f/4)\oplus e_X'\big],\qquad e'=e\oplus\bar r .$$
Bit flip: $(e_Z,e_X)=(p,0)$; phase flip: $(0,p)$; depolarizing $\lambda$: $(\lambda/2,\lambda/2)$; read-out: $(\bar r,\bar r)$. Pauli channels are simulated by sampling one Pauli per qubit (statistically exact trajectories; tests compare trajectory averages with Kraus evolution).

## 7. B92
Alice sends $|0\rangle$ (bit 0) or $|+\rangle$ (bit 1); $|\langle0|+\rangle|^2=\tfrac12$. Bob measures in a random basis. Z-basis outcome 1 is impossible for $|0\rangle$, so it reveals bit 1; X-basis outcome 1 is impossible for $|+\rangle$, so it reveals bit 0; outcome 0 is inconclusive.
Ideal conclusive fraction $=\tfrac14$. With a full random-basis intercept-resend Eve an exact enumeration of the quantum model (`theory.b92_expected`) gives conclusive fraction $\tfrac38$ and QBER $\tfrac13$, which the simulation reproduces.

## 8. E91-style protocol
Bell pairs, Alice $a\in\{0,\tfrac\pi4,\tfrac\pi2\}$, Bob $b\in\{\tfrac\pi4,\tfrac\pi2,\tfrac{3\pi}4\}$, $E(a,b)=\cos(a-b)$. The coinciding settings give the raw key ($\tfrac29$ of the pairs); the CHSH combination
$S=E(0,\tfrac\pi4)-E(0,\tfrac{3\pi}4)+E(\tfrac\pi2,\tfrac\pi4)+E(\tfrac\pi2,\tfrac{3\pi}4)=2\sqrt2$ for ideal $|\Phi^+\rangle$ versus the local bound 2.

## 9. Reproducibility conventions
Every run is seeded from `SeedSequence([master_seed, experiment_id, sub_id, run_index])` (`experiments.run_rng`); master seed 2026 was used throughout. Each experiment writes `results/tables/*.csv` and a JSON log (configuration, seeds, Python/package versions, runtime, headline numbers).
Unit tests verify determinism (`tests/test_experiments.py`).
