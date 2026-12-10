r"""Security-parameter analysis for simulated QKD runs.

What this module does - and does not - do
-----------------------------------------
Implemented (QKD post-processing stage 3, *parameter estimation*):

* QBER, with exact (Clopper-Pearson) or Wilson confidence intervals,
* a one-sided binomial hypothesis test of the observed errors against a baseline,
* a basis-resolved symmetry test (QBER_Z vs QBER_X),
* an *illustrative* abort decision against a configurable QBER threshold, and
* the **asymptotic** Shor-Preskill key-fraction expression
  :math:`r = 1 - h(Q) - f\,h(Q)` with :math:`h` the binary entropy.

**Not** implemented: information reconciliation (error correction), privacy
amplification, authentication, composable finite-key security accounting.  The key-fraction
function is an infinite-key, ideal-device formula; it is reported only as an indicator of
how much secret key *could* be distilled from a channel with a given QBER.  A sifted key
produced by Q-SHIELD is never a final secret key.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, Optional, Tuple

import numpy as np
from scipy import stats

DEFAULT_QBER_THRESHOLD = 0.11   # ~ asymptotic BB84 tolerable QBER (Shor & Preskill 2000), see tolerable_qber()


# --------------------------------------------------------------------------- basic statistics
def qber(alice_key: np.ndarray, bob_key: np.ndarray) -> float:
    """Fraction of positions where the two keys disagree (``nan`` for empty keys)."""
    a, b = np.asarray(alice_key), np.asarray(bob_key)
    if a.shape != b.shape:
        raise ValueError("keys must have equal length")
    return float("nan") if a.size == 0 else float(np.mean(a != b))


def wilson_interval(k: int, n: int, confidence: float = 0.95) -> Tuple[float, float]:
    """Wilson score interval for a binomial proportion (Wilson 1927)."""
    if n <= 0:
        return (float("nan"), float("nan"))
    z = stats.norm.ppf(0.5 + confidence / 2.0)
    phat = k / n
    denom = 1 + z ** 2 / n
    centre = (phat + z ** 2 / (2 * n)) / denom
    half = z * np.sqrt(phat * (1 - phat) / n + z ** 2 / (4 * n ** 2)) / denom
    return (float(max(0.0, centre - half)), float(min(1.0, centre + half)))


def clopper_pearson_interval(k: int, n: int, confidence: float = 0.95) -> Tuple[float, float]:
    """Exact (Clopper-Pearson 1934) binomial confidence interval."""
    if n <= 0:
        return (float("nan"), float("nan"))
    alpha = 1.0 - confidence
    lo = 0.0 if k == 0 else stats.beta.ppf(alpha / 2, k, n - k + 1)
    hi = 1.0 if k == n else stats.beta.ppf(1 - alpha / 2, k + 1, n - k)
    return (float(lo), float(hi))


def confidence_interval(k: int, n: int, confidence: float = 0.95, method: str = "clopper-pearson"):
    if method == "clopper-pearson":
        return clopper_pearson_interval(k, n, confidence)
    if method == "wilson":
        return wilson_interval(k, n, confidence)
    raise ValueError("method must be 'clopper-pearson' or 'wilson'")


def upper_confidence_bound(k: int, n: int, confidence: float = 0.95) -> float:
    """One-sided exact upper bound on the error probability."""
    if n <= 0:
        return float("nan")
    return 1.0 if k == n else float(stats.beta.ppf(confidence, k + 1, n - k))


def binomial_excess_test(errors: int, n: int, baseline: float, alpha: float = 0.05) -> Dict[str, float]:
    r"""One-sided exact binomial test.

    :math:`H_0`: true error probability :math:`\le` ``baseline``;
    :math:`H_1`: error probability > ``baseline`` (excess errors).
    """
    if n <= 0:
        return {"p_value": float("nan"), "reject": False, "z": float("nan")}
    res = stats.binomtest(int(errors), int(n), float(baseline), alternative="greater")
    sd = np.sqrt(max(baseline * (1 - baseline), 1e-300) / n)
    return {"p_value": float(res.pvalue), "reject": bool(res.pvalue < alpha),
            "z": float((errors / n - baseline) / sd)}


def two_proportion_z_test(k1: int, n1: int, k2: int, n2: int, alpha: float = 0.05) -> Dict[str, float]:
    """Two-sided pooled two-proportion z-test (used for the QBER_Z vs QBER_X symmetry test)."""
    if n1 <= 0 or n2 <= 0:
        return {"z": float("nan"), "p_value": float("nan"), "reject": False}
    pooled = (k1 + k2) / (n1 + n2)
    se = np.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    if se == 0:
        return {"z": 0.0, "p_value": 1.0, "reject": False}
    z = (k1 / n1 - k2 / n2) / se
    p = 2 * stats.norm.sf(abs(z))
    return {"z": float(z), "p_value": float(p), "reject": bool(p < alpha)}


# --------------------------------------------------------------------------- information theory
def binary_entropy(x):
    """Shannon binary entropy :math:`h(x)` in bits (vectorised)."""
    x = np.clip(np.asarray(x, dtype=float), 0.0, 1.0)
    with np.errstate(divide="ignore", invalid="ignore"):
        h = -x * np.log2(x) - (1 - x) * np.log2(1 - x)
    return np.where((x == 0) | (x == 1), 0.0, h)


def asymptotic_key_fraction(q: float, ec_efficiency: float = 1.0) -> float:
    r"""Illustrative **asymptotic** BB84 secret-key fraction :math:`\max(0,\,1-h(Q)-f\,h(Q))`.

    Shor-Preskill form for ideal devices, infinite key length and one-way error correction
    with efficiency ``f`` (``f = 1`` is the Shannon limit).  It is *not* a finite-key bound.
    """
    if not np.isfinite(q):
        return float("nan")
    return float(max(0.0, 1.0 - binary_entropy(q) - ec_efficiency * binary_entropy(q)))


def tolerable_qber(ec_efficiency: float = 1.0) -> float:
    """QBER at which :func:`asymptotic_key_fraction` reaches zero (bisection)."""
    lo, hi = 0.0, 0.5
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if 1.0 - (1.0 + ec_efficiency) * float(binary_entropy(mid)) > 0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# --------------------------------------------------------------------------- parameter estimation
def parameter_estimation_split(alice_key: np.ndarray, bob_key: np.ndarray, sample_fraction: float,
                               rng: np.random.Generator):
    """Publicly compare a random subset of the sifted key (parameter estimation).

    Returns ``(sample_idx, errors_in_sample, alice_remaining, bob_remaining)``.  The
    compared bits are disclosed and must be discarded; the remainder is the
    *error-uncorrected, non-privacy-amplified* sifted key.
    """
    if not 0.0 <= sample_fraction < 1.0:
        raise ValueError("sample_fraction must lie in [0, 1)")
    n = len(alice_key)
    k = int(round(sample_fraction * n))
    sample_idx = np.sort(rng.choice(n, size=k, replace=False)) if k > 0 else np.array([], dtype=int)
    keep = np.ones(n, dtype=bool)
    keep[sample_idx] = False
    errors = int(np.sum(alice_key[sample_idx] != bob_key[sample_idx])) if k else 0
    return sample_idx, errors, alice_key[keep], bob_key[keep]


@dataclass
class Decision:
    abort: bool
    reason: str


def threshold_decision(qber_estimate: float, threshold: float = DEFAULT_QBER_THRESHOLD,
                       ci_upper: Optional[float] = None, conservative: bool = False) -> Decision:
    """Illustrative abort rule.

    Abort if the QBER *estimate* (or, if ``conservative``, its upper confidence bound)
    exceeds ``threshold``.  The threshold is an experimental parameter, **not** a
    composable-security guarantee.
    """
    if not np.isfinite(qber_estimate):
        return Decision(True, "no usable sample (empty sifted key)")
    value = ci_upper if (conservative and ci_upper is not None) else qber_estimate
    if value > threshold:
        return Decision(True, f"QBER {'upper bound' if conservative else 'estimate'} {value:.4f} > threshold {threshold:.4f}")
    return Decision(False, "QBER within threshold")


@dataclass
class SecurityReport:
    n_sent: int
    n_sifted: int
    n_sample: int
    sample_errors: int
    qber_estimate: float
    ci_low: float
    ci_high: float
    confidence: float
    threshold: float
    abort: bool
    reason: str
    baseline: Optional[float]
    p_value_vs_baseline: Optional[float]
    reject_baseline: Optional[bool]
    asymptotic_key_fraction: float
    asymptotic_key_fraction_conservative: float

    def as_dict(self) -> dict:
        return asdict(self)


def analyze(n_sent: int, n_sifted: int, n_sample: int, sample_errors: int,
            threshold: float = DEFAULT_QBER_THRESHOLD, confidence: float = 0.95,
            baseline: Optional[float] = None, alpha: float = 0.05, ec_efficiency: float = 1.0,
            ci_method: str = "clopper-pearson") -> SecurityReport:
    """Build a :class:`SecurityReport` from the parameter-estimation counts."""
    est = sample_errors / n_sample if n_sample > 0 else float("nan")
    lo, hi = confidence_interval(sample_errors, n_sample, confidence, ci_method)
    dec = threshold_decision(est, threshold)
    p_val = rej = None
    if baseline is not None and n_sample > 0:
        t = binomial_excess_test(sample_errors, n_sample, baseline, alpha)
        p_val, rej = t["p_value"], t["reject"]
    ub = upper_confidence_bound(sample_errors, n_sample, confidence) if n_sample > 0 else float("nan")
    return SecurityReport(
        n_sent=n_sent, n_sifted=n_sifted, n_sample=n_sample, sample_errors=sample_errors,
        qber_estimate=est, ci_low=lo, ci_high=hi, confidence=confidence, threshold=threshold,
        abort=dec.abort, reason=dec.reason, baseline=baseline, p_value_vs_baseline=p_val,
        reject_baseline=rej,
        asymptotic_key_fraction=asymptotic_key_fraction(est, ec_efficiency),
        asymptotic_key_fraction_conservative=asymptotic_key_fraction(ub, ec_efficiency),
    )
