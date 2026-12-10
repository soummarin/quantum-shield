| experiment | quantity | simulated | expectation (theory, comparison only) | difference |
|---|---|---|---|---|
| A ideal BB84 | largest QBER over all runs (all sizes) | 0 | 0 | 0 |
| A ideal BB84 | sifting efficiency (N=100,000) | 0.5003 | 0.5 | 0.0003463 |
| A ideal BB84 | bit agreement over all transmissions | 0.7502 | 0.75 | 0.0001523 |
| B intercept-resend | QBER, full attack | 0.2496 | 0.25 | -0.0004243 |
| B intercept-resend | slope of QBER vs interception probability | 0.2494 | 0.25 | -0.0006384 |
| B intercept-resend | Pearson r of QBER vs interception probability | 0.9993 | 1 | -0.0006787 |
| B intercept-resend | state fidelity at Bob, full attack | 0.7504 | 0.75 | 0.0003756 |
| C channel noise | QBER, depolarizing lambda=0.2 | 0.09939 | 0.1 | -0.0006053 |
| C channel noise | fidelity, depolarizing lambda=0.2 | 0.9004 | 0.9 | 0.0003783 |
| D attack vs noise | QBER, full attack + depolarizing 0.1 | 0.2761 | 0.275 | 0.001095 |
| D attack vs noise | basis asymmetry flagged: Eve f=0.4 (should be ~alpha) | 0.035 | 0.05 | -0.015 |
| D attack vs noise | basis asymmetry flagged: depolarizing 0.2 (should be ~alpha) | 0.03 | 0.05 | -0.02 |
| D attack vs noise | basis asymmetry flagged: bit flip 0.2 | 1 | 1 | 0 |
| E BB84 vs B92 | B92 sifting efficiency, ideal | 0.2502 | 0.25 | 0.0002033 |
| E BB84 vs B92 | BB84 sifting efficiency, ideal | 0.5002 | 0.5 | 0.00021 |
| E BB84 vs B92 | B92 QBER, full attack | 0.3335 | 0.3333 | 0.0001191 |
| F finite sample | lowest observed CP coverage, informative cells (200 runs; nominal 0.95) | 0.93 | 0.95 | -0.02 |
| F finite sample | that same cell: observed vs exact coverage of the implemented interval | 0.93 | 0.954 | -0.02402 |
| F finite sample | mean CP coverage over the 16 informative cells (observed vs exact) | 0.9619 | 0.9631 | -0.001246 |
| G E91 | CHSH S, ideal | 2.808 | 2.828 | -0.02004 |
