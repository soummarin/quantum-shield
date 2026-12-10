# Qiskit / Aer backend validation report

Generated 2026-12-10T03:32:23+00:00 with qiskit 2.6.3, qiskit-aer 0.18.4, Python 3.13.2 (full mode, seed 12345).

**366 passed, 0 failed, 0 errors, 366 checks.**

## All checks

| group | check | status | observed | expected | z |
|---|---|---|---|---|---|
| conversion | 27 circuits: qubits, clbits and operation counts preserved | PASS |  |  |  |
| statevector | 200 random 2-qubit circuits: |<Qiskit|native>|^2 >= 1 - 1e-10 | PASS |  |  |  |
| ideal_outcomes | BB84 bit=0 Alice=Z Bob=Z | Aer vs exact | PASS | 0 | 0 |  |
| ideal_outcomes | BB84 bit=0 Alice=Z Bob=Z | native vs exact | PASS | 0 | 0 |  |
| ideal_outcomes | BB84 bit=0 Alice=Z Bob=Z | Aer vs native | PASS | 0 | 0 |  |
| ideal_outcomes | BB84 bit=0 Alice=Z Bob=X | Aer vs exact | PASS | 0.50038 | 0.5 | 0.34435 |
| ideal_outcomes | BB84 bit=0 Alice=Z Bob=X | native vs exact | PASS | 0.50065 | 0.5 | 0.57691 |
| ideal_outcomes | BB84 bit=0 Alice=Z Bob=X | Aer vs native | PASS | 0.50038 | 0.50065 | -0.16444 |
| ideal_outcomes | BB84 bit=0 Alice=X Bob=Z | Aer vs exact | PASS | 0.50038 | 0.5 | 0.34435 |
| ideal_outcomes | BB84 bit=0 Alice=X Bob=Z | native vs exact | PASS | 0.49753 | 0.5 | -2.2092 |
| ideal_outcomes | BB84 bit=0 Alice=X Bob=Z | Aer vs native | PASS | 0.50038 | 0.49753 | 1.8057 |
| ideal_outcomes | BB84 bit=0 Alice=X Bob=X | Aer vs exact | PASS | 0 | 0 |  |
| ideal_outcomes | BB84 bit=0 Alice=X Bob=X | native vs exact | PASS | 0 | 0 |  |
| ideal_outcomes | BB84 bit=0 Alice=X Bob=X | Aer vs native | PASS | 0 | 0 |  |
| ideal_outcomes | BB84 bit=1 Alice=Z Bob=Z | Aer vs exact | PASS | 1 | 1 |  |
| ideal_outcomes | BB84 bit=1 Alice=Z Bob=Z | native vs exact | PASS | 1 | 1 |  |
| ideal_outcomes | BB84 bit=1 Alice=Z Bob=Z | Aer vs native | PASS | 1 | 1 |  |
| ideal_outcomes | BB84 bit=1 Alice=Z Bob=X | Aer vs exact | PASS | 0.50038 | 0.5 | 0.34435 |
| ideal_outcomes | BB84 bit=1 Alice=Z Bob=X | native vs exact | PASS | 0.50054 | 0.5 | 0.48299 |
| ideal_outcomes | BB84 bit=1 Alice=Z Bob=X | Aer vs native | PASS | 0.50038 | 0.50054 | -0.098031 |
| ideal_outcomes | BB84 bit=1 Alice=X Bob=Z | Aer vs exact | PASS | 0.50038 | 0.5 | 0.34435 |
| ideal_outcomes | BB84 bit=1 Alice=X Bob=Z | native vs exact | PASS | 0.49943 | 0.5 | -0.5143 |
| ideal_outcomes | BB84 bit=1 Alice=X Bob=Z | Aer vs native | PASS | 0.50038 | 0.49943 | 0.60716 |
| ideal_outcomes | BB84 bit=1 Alice=X Bob=X | Aer vs exact | PASS | 1 | 1 |  |
| ideal_outcomes | BB84 bit=1 Alice=X Bob=X | native vs exact | PASS | 1 | 1 |  |
| ideal_outcomes | BB84 bit=1 Alice=X Bob=X | Aer vs native | PASS | 1 | 1 |  |
| ideal_outcomes | B92 bit=0 Bob=Z | Aer vs exact | PASS | 0 | 0 |  |
| ideal_outcomes | B92 bit=0 Bob=Z | Aer vs native | PASS | 0 | 0 |  |
| ideal_outcomes | B92 bit=0 Bob=X | Aer vs exact | PASS | 0.50038 | 0.5 | 0.34435 |
| ideal_outcomes | B92 bit=0 Bob=X | Aer vs native | PASS | 0.50038 | 0.50009 | 0.18341 |
| ideal_outcomes | B92 bit=1 Bob=Z | Aer vs exact | PASS | 0.50038 | 0.5 | 0.34435 |
| ideal_outcomes | B92 bit=1 Bob=Z | Aer vs native | PASS | 0.50038 | 0.49941 | 0.61348 |
| ideal_outcomes | B92 bit=1 Bob=X | Aer vs exact | PASS | 0 | 0 |  |
| ideal_outcomes | B92 bit=1 Bob=X | Aer vs native | PASS | 0 | 0 |  |
| e91 | E91 a=0 b=0: P(equal outcomes) Aer vs (1+cos(a-b))/2 | PASS | 0.85337 | 0.85355 | -0.23197 |
| e91 | E91 a=0 b=0: Aer vs native | PASS | 0.85337 | 0.85337 | 0.0044698 |
| e91 | E91 a=0 b=1: P(equal outcomes) Aer vs (1+cos(a-b))/2 | PASS | 0.49871 | 0.5 | -1.1583 |
| e91 | E91 a=0 b=1: Aer vs native | PASS | 0.49871 | 0.50083 | -1.344 |
| e91 | E91 a=0 b=2: P(equal outcomes) Aer vs (1+cos(a-b))/2 | PASS | 0.14616 | 0.14645 | -0.36886 |
| e91 | E91 a=0 b=2: Aer vs native | PASS | 0.14616 | 0.14653 | -0.33551 |
| e91 | E91 a=1 b=0: P(equal outcomes) Aer vs (1+cos(a-b))/2 | PASS | 1 | 1 |  |
| e91 | E91 a=1 b=0: Aer vs native | PASS | 1 | 1 |  |
| e91 | E91 a=1 b=1: P(equal outcomes) Aer vs (1+cos(a-b))/2 | PASS | 0.85337 | 0.85355 | -0.23197 |
| e91 | E91 a=1 b=1: Aer vs native | PASS | 0.85337 | 0.85471 | -1.2002 |
| e91 | E91 a=1 b=2: P(equal outcomes) Aer vs (1+cos(a-b))/2 | PASS | 0.49871 | 0.5 | -1.1583 |
| e91 | E91 a=1 b=2: Aer vs native | PASS | 0.49871 | 0.50032 | -1.0214 |
| e91 | E91 a=2 b=0: P(equal outcomes) Aer vs (1+cos(a-b))/2 | PASS | 0.85337 | 0.85355 | -0.23197 |
| e91 | E91 a=2 b=0: Aer vs native | PASS | 0.85337 | 0.85384 | -0.42044 |
| e91 | E91 a=2 b=1: P(equal outcomes) Aer vs (1+cos(a-b))/2 | PASS | 1 | 1 |  |
| e91 | E91 a=2 b=1: Aer vs native | PASS | 1 | 1 |  |
| e91 | E91 a=2 b=2: P(equal outcomes) Aer vs (1+cos(a-b))/2 | PASS | 0.85337 | 0.85355 | -0.23197 |
| e91 | E91 a=2 b=2: Aer vs native | PASS | 0.85337 | 0.85438 | -0.90419 |
| explicit_pauli | bit=0 A=Z B=Z Pauli code 0 | PASS | 0 | 0 |  |
| explicit_pauli | bit=0 A=Z B=Z Pauli code 1 | PASS | 1 | 1 |  |
| explicit_pauli | bit=0 A=Z B=Z Pauli code 2 | PASS | 0 | 0 |  |
| explicit_pauli | bit=0 A=Z B=Z Pauli code 3 | PASS | 1 | 1 |  |
| explicit_pauli | bit=0 A=Z B=X Pauli code 0 | PASS | 0.49743 | 0.5 | -1.6254 |
| explicit_pauli | bit=0 A=Z B=X Pauli code 1 | PASS | 0.49743 | 0.5 | -1.6254 |
| explicit_pauli | bit=0 A=Z B=X Pauli code 2 | PASS | 0.49743 | 0.5 | -1.6254 |
| explicit_pauli | bit=0 A=Z B=X Pauli code 3 | PASS | 0.49743 | 0.5 | -1.6254 |
| explicit_pauli | bit=0 A=X B=Z Pauli code 0 | PASS | 0.49743 | 0.5 | -1.6254 |
| explicit_pauli | bit=0 A=X B=Z Pauli code 1 | PASS | 0.49743 | 0.5 | -1.6254 |
| explicit_pauli | bit=0 A=X B=Z Pauli code 2 | PASS | 0.49743 | 0.5 | -1.6254 |
| explicit_pauli | bit=0 A=X B=Z Pauli code 3 | PASS | 0.49743 | 0.5 | -1.6254 |
| explicit_pauli | bit=0 A=X B=X Pauli code 0 | PASS | 0 | 5.0047e-34 |  |
| explicit_pauli | bit=0 A=X B=X Pauli code 1 | PASS | 0 | 5.0047e-34 |  |
| explicit_pauli | bit=0 A=X B=X Pauli code 2 | PASS | 1 | 1 |  |
| explicit_pauli | bit=0 A=X B=X Pauli code 3 | PASS | 1 | 1 |  |
| explicit_pauli | bit=1 A=Z B=Z Pauli code 0 | PASS | 1 | 1 |  |
| explicit_pauli | bit=1 A=Z B=Z Pauli code 1 | PASS | 0 | 0 |  |
| explicit_pauli | bit=1 A=Z B=Z Pauli code 2 | PASS | 1 | 1 |  |
| explicit_pauli | bit=1 A=Z B=Z Pauli code 3 | PASS | 0 | 0 |  |
| explicit_pauli | bit=1 A=Z B=X Pauli code 0 | PASS | 0.49743 | 0.5 | -1.6254 |
| explicit_pauli | bit=1 A=Z B=X Pauli code 1 | PASS | 0.49743 | 0.5 | -1.6254 |
| explicit_pauli | bit=1 A=Z B=X Pauli code 2 | PASS | 0.49743 | 0.5 | -1.6254 |
| explicit_pauli | bit=1 A=Z B=X Pauli code 3 | PASS | 0.49743 | 0.5 | -1.6254 |
| explicit_pauli | bit=1 A=X B=Z Pauli code 0 | PASS | 0.49743 | 0.5 | -1.6254 |
| explicit_pauli | bit=1 A=X B=Z Pauli code 1 | PASS | 0.49743 | 0.5 | -1.6254 |
| explicit_pauli | bit=1 A=X B=Z Pauli code 2 | PASS | 0.49743 | 0.5 | -1.6254 |
| explicit_pauli | bit=1 A=X B=Z Pauli code 3 | PASS | 0.49743 | 0.5 | -1.6254 |
| explicit_pauli | bit=1 A=X B=X Pauli code 0 | PASS | 1 | 1 |  |
| explicit_pauli | bit=1 A=X B=X Pauli code 1 | PASS | 1 | 1 |  |
| explicit_pauli | bit=1 A=X B=X Pauli code 2 | PASS | 0 | 5.0047e-34 |  |
| explicit_pauli | bit=1 A=X B=X Pauli code 3 | PASS | 0 | 5.0047e-34 |  |
| noise_model[ideal] | BB84 bit=0 Alice=Z Bob=Z | Aer vs exact | PASS | 0 | 0 |  |
| noise_model[ideal] | BB84 bit=0 Alice=Z Bob=Z | native vs exact | PASS | 0 | 0 |  |
| noise_model[ideal] | BB84 bit=0 Alice=Z Bob=Z | Aer vs native | PASS | 0 | 0 |  |
| noise_model[ideal] | BB84 bit=0 Alice=Z Bob=X | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[ideal] | BB84 bit=0 Alice=Z Bob=X | native vs exact | PASS | 0.49765 | 0.5 | -1.4863 |
| noise_model[ideal] | BB84 bit=0 Alice=Z Bob=X | Aer vs native | PASS | 0.49743 | 0.49765 | -0.098388 |
| noise_model[ideal] | BB84 bit=0 Alice=X Bob=Z | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[ideal] | BB84 bit=0 Alice=X Bob=Z | native vs exact | PASS | 0.50167 | 0.5 | 1.0562 |
| noise_model[ideal] | BB84 bit=0 Alice=X Bob=Z | Aer vs native | PASS | 0.49743 | 0.50167 | -1.8962 |
| noise_model[ideal] | BB84 bit=0 Alice=X Bob=X | Aer vs exact | PASS | 0 | 0 |  |
| noise_model[ideal] | BB84 bit=0 Alice=X Bob=X | native vs exact | PASS | 0 | 0 |  |
| noise_model[ideal] | BB84 bit=0 Alice=X Bob=X | Aer vs native | PASS | 0 | 0 |  |
| noise_model[ideal] | BB84 bit=1 Alice=Z Bob=Z | Aer vs exact | PASS | 1 | 1 |  |
| noise_model[ideal] | BB84 bit=1 Alice=Z Bob=Z | native vs exact | PASS | 1 | 1 |  |
| noise_model[ideal] | BB84 bit=1 Alice=Z Bob=Z | Aer vs native | PASS | 1 | 1 |  |
| noise_model[ideal] | BB84 bit=1 Alice=Z Bob=X | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[ideal] | BB84 bit=1 Alice=Z Bob=X | native vs exact | PASS | 0.49791 | 0.5 | -1.3218 |
| noise_model[ideal] | BB84 bit=1 Alice=Z Bob=X | Aer vs native | PASS | 0.49743 | 0.49791 | -0.21466 |
| noise_model[ideal] | BB84 bit=1 Alice=X Bob=Z | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[ideal] | BB84 bit=1 Alice=X Bob=Z | native vs exact | PASS | 0.50122 | 0.5 | 0.7716 |
| noise_model[ideal] | BB84 bit=1 Alice=X Bob=Z | Aer vs native | PASS | 0.49743 | 0.50122 | -1.6949 |
| noise_model[ideal] | BB84 bit=1 Alice=X Bob=X | Aer vs exact | PASS | 1 | 1 |  |
| noise_model[ideal] | BB84 bit=1 Alice=X Bob=X | native vs exact | PASS | 1 | 1 |  |
| noise_model[ideal] | BB84 bit=1 Alice=X Bob=X | Aer vs native | PASS | 1 | 1 |  |
| noise_model[ideal] | B92 bit=0 Bob=Z | Aer vs exact | PASS | 0 | 0 |  |
| noise_model[ideal] | B92 bit=0 Bob=Z | Aer vs native | PASS | 0 | 0 |  |
| noise_model[ideal] | B92 bit=0 Bob=X | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[ideal] | B92 bit=0 Bob=X | Aer vs native | PASS | 0.49743 | 0.49914 | -0.76474 |
| noise_model[ideal] | B92 bit=1 Bob=Z | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[ideal] | B92 bit=1 Bob=Z | Aer vs native | PASS | 0.49743 | 0.49901 | -0.7066 |
| noise_model[ideal] | B92 bit=1 Bob=X | Aer vs exact | PASS | 0 | 0 |  |
| noise_model[ideal] | B92 bit=1 Bob=X | Aer vs native | PASS | 0 | 0 |  |
| noise_model[bit flip 0.2] | BB84 bit=0 Alice=Z Bob=Z | Aer vs exact | PASS | 0.19802 | 0.2 | -1.5653 |
| noise_model[bit flip 0.2] | BB84 bit=0 Alice=Z Bob=Z | native vs exact | PASS | 0.20018 | 0.2 | 0.1423 |
| noise_model[bit flip 0.2] | BB84 bit=0 Alice=Z Bob=Z | Aer vs native | PASS | 0.19802 | 0.20018 | -1.2095 |
| noise_model[bit flip 0.2] | BB84 bit=0 Alice=Z Bob=X | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[bit flip 0.2] | BB84 bit=0 Alice=Z Bob=X | native vs exact | PASS | 0.50092 | 0.5 | 0.58186 |
| noise_model[bit flip 0.2] | BB84 bit=0 Alice=Z Bob=X | Aer vs native | PASS | 0.49743 | 0.50092 | -1.5608 |
| noise_model[bit flip 0.2] | BB84 bit=0 Alice=X Bob=Z | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[bit flip 0.2] | BB84 bit=0 Alice=X Bob=Z | native vs exact | PASS | 0.49856 | 0.5 | -0.91074 |
| noise_model[bit flip 0.2] | BB84 bit=0 Alice=X Bob=Z | Aer vs native | PASS | 0.49743 | 0.49856 | -0.50536 |
| noise_model[bit flip 0.2] | BB84 bit=0 Alice=X Bob=X | Aer vs exact | PASS | 0 | 0 |  |
| noise_model[bit flip 0.2] | BB84 bit=0 Alice=X Bob=X | native vs exact | PASS | 0 | 0 |  |
| noise_model[bit flip 0.2] | BB84 bit=0 Alice=X Bob=X | Aer vs native | PASS | 0 | 0 |  |
| noise_model[bit flip 0.2] | BB84 bit=1 Alice=Z Bob=Z | Aer vs exact | PASS | 0.80078 | 0.8 | 0.61664 |
| noise_model[bit flip 0.2] | BB84 bit=1 Alice=Z Bob=Z | native vs exact | PASS | 0.79719 | 0.8 | -2.2215 |
| noise_model[bit flip 0.2] | BB84 bit=1 Alice=Z Bob=Z | Aer vs native | PASS | 0.80078 | 0.79719 | 2.0031 |
| noise_model[bit flip 0.2] | BB84 bit=1 Alice=Z Bob=X | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[bit flip 0.2] | BB84 bit=1 Alice=Z Bob=X | native vs exact | PASS | 0.50015 | 0.5 | 0.094868 |
| noise_model[bit flip 0.2] | BB84 bit=1 Alice=Z Bob=X | Aer vs native | PASS | 0.49743 | 0.50015 | -1.2164 |
| noise_model[bit flip 0.2] | BB84 bit=1 Alice=X Bob=Z | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[bit flip 0.2] | BB84 bit=1 Alice=X Bob=Z | native vs exact | PASS | 0.49905 | 0.5 | -0.60083 |
| noise_model[bit flip 0.2] | BB84 bit=1 Alice=X Bob=Z | Aer vs native | PASS | 0.49743 | 0.49905 | -0.72449 |
| noise_model[bit flip 0.2] | BB84 bit=1 Alice=X Bob=X | Aer vs exact | PASS | 1 | 1 |  |
| noise_model[bit flip 0.2] | BB84 bit=1 Alice=X Bob=X | native vs exact | PASS | 1 | 1 |  |
| noise_model[bit flip 0.2] | BB84 bit=1 Alice=X Bob=X | Aer vs native | PASS | 1 | 1 |  |
| noise_model[bit flip 0.2] | B92 bit=0 Bob=Z | Aer vs exact | PASS | 0.19802 | 0.2 | -1.5653 |
| noise_model[bit flip 0.2] | B92 bit=0 Bob=Z | Aer vs native | PASS | 0.19802 | 0.20298 | -2.7701 |
| noise_model[bit flip 0.2] | B92 bit=0 Bob=X | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[bit flip 0.2] | B92 bit=0 Bob=X | Aer vs native | PASS | 0.49743 | 0.49746 | -0.013417 |
| noise_model[bit flip 0.2] | B92 bit=1 Bob=Z | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[bit flip 0.2] | B92 bit=1 Bob=Z | Aer vs native | PASS | 0.49743 | 0.50331 | -2.6296 |
| noise_model[bit flip 0.2] | B92 bit=1 Bob=X | Aer vs exact | PASS | 0 | 0 |  |
| noise_model[bit flip 0.2] | B92 bit=1 Bob=X | Aer vs native | PASS | 0 | 0 |  |
| noise_model[phase flip 0.2] | BB84 bit=0 Alice=Z Bob=Z | Aer vs exact | PASS | 0 | 0 |  |
| noise_model[phase flip 0.2] | BB84 bit=0 Alice=Z Bob=Z | native vs exact | PASS | 0 | 0 |  |
| noise_model[phase flip 0.2] | BB84 bit=0 Alice=Z Bob=Z | Aer vs native | PASS | 0 | 0 |  |
| noise_model[phase flip 0.2] | BB84 bit=0 Alice=Z Bob=X | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[phase flip 0.2] | BB84 bit=0 Alice=Z Bob=X | native vs exact | PASS | 0.50089 | 0.5 | 0.56289 |
| noise_model[phase flip 0.2] | BB84 bit=0 Alice=Z Bob=X | Aer vs native | PASS | 0.49743 | 0.50089 | -1.5474 |
| noise_model[phase flip 0.2] | BB84 bit=0 Alice=X Bob=Z | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[phase flip 0.2] | BB84 bit=0 Alice=X Bob=Z | native vs exact | PASS | 0.50184 | 0.5 | 1.1637 |
| noise_model[phase flip 0.2] | BB84 bit=0 Alice=X Bob=Z | Aer vs native | PASS | 0.49743 | 0.50184 | -1.9722 |
| noise_model[phase flip 0.2] | BB84 bit=0 Alice=X Bob=X | Aer vs exact | PASS | 0.19802 | 0.2 | -1.5653 |
| noise_model[phase flip 0.2] | BB84 bit=0 Alice=X Bob=X | native vs exact | PASS | 0.20258 | 0.2 | 2.0397 |
| noise_model[phase flip 0.2] | BB84 bit=0 Alice=X Bob=X | Aer vs native | PASS | 0.19802 | 0.20258 | -2.5477 |
| noise_model[phase flip 0.2] | BB84 bit=1 Alice=Z Bob=Z | Aer vs exact | PASS | 1 | 1 |  |
| noise_model[phase flip 0.2] | BB84 bit=1 Alice=Z Bob=Z | native vs exact | PASS | 1 | 1 |  |
| noise_model[phase flip 0.2] | BB84 bit=1 Alice=Z Bob=Z | Aer vs native | PASS | 1 | 1 |  |
| noise_model[phase flip 0.2] | BB84 bit=1 Alice=Z Bob=X | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[phase flip 0.2] | BB84 bit=1 Alice=Z Bob=X | native vs exact | PASS | 0.49839 | 0.5 | -1.0183 |
| noise_model[phase flip 0.2] | BB84 bit=1 Alice=Z Bob=X | Aer vs native | PASS | 0.49743 | 0.49839 | -0.42933 |
| noise_model[phase flip 0.2] | BB84 bit=1 Alice=X Bob=Z | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[phase flip 0.2] | BB84 bit=1 Alice=X Bob=Z | native vs exact | PASS | 0.50011 | 0.5 | 0.06957 |
| noise_model[phase flip 0.2] | BB84 bit=1 Alice=X Bob=Z | Aer vs native | PASS | 0.49743 | 0.50011 | -1.1985 |
| noise_model[phase flip 0.2] | BB84 bit=1 Alice=X Bob=X | Aer vs exact | PASS | 0.80078 | 0.8 | 0.61664 |
| noise_model[phase flip 0.2] | BB84 bit=1 Alice=X Bob=X | native vs exact | PASS | 0.80017 | 0.8 | 0.1344 |
| noise_model[phase flip 0.2] | BB84 bit=1 Alice=X Bob=X | Aer vs native | PASS | 0.80078 | 0.80017 | 0.3413 |
| noise_model[phase flip 0.2] | B92 bit=0 Bob=Z | Aer vs exact | PASS | 0 | 0 |  |
| noise_model[phase flip 0.2] | B92 bit=0 Bob=Z | Aer vs native | PASS | 0 | 0 |  |
| noise_model[phase flip 0.2] | B92 bit=0 Bob=X | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[phase flip 0.2] | B92 bit=0 Bob=X | Aer vs native | PASS | 0.49743 | 0.49823 | -0.35777 |
| noise_model[phase flip 0.2] | B92 bit=1 Bob=Z | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[phase flip 0.2] | B92 bit=1 Bob=Z | Aer vs native | PASS | 0.49743 | 0.50234 | -2.1958 |
| noise_model[phase flip 0.2] | B92 bit=1 Bob=X | Aer vs exact | PASS | 0.19802 | 0.2 | -1.5653 |
| noise_model[phase flip 0.2] | B92 bit=1 Bob=X | Aer vs native | PASS | 0.19802 | 0.20187 | -2.1524 |
| noise_model[depolarizing 0.3] | BB84 bit=0 Alice=Z Bob=Z | Aer vs exact | PASS | 0.14885 | 0.15 | -1.0185 |
| noise_model[depolarizing 0.3] | BB84 bit=0 Alice=Z Bob=Z | native vs exact | PASS | 0.14984 | 0.15 | -0.1417 |
| noise_model[depolarizing 0.3] | BB84 bit=0 Alice=Z Bob=Z | Aer vs native | PASS | 0.14885 | 0.14984 | -0.62108 |
| noise_model[depolarizing 0.3] | BB84 bit=0 Alice=Z Bob=X | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[depolarizing 0.3] | BB84 bit=0 Alice=Z Bob=X | native vs exact | PASS | 0.50062 | 0.5 | 0.39212 |
| noise_model[depolarizing 0.3] | BB84 bit=0 Alice=Z Bob=X | Aer vs native | PASS | 0.49743 | 0.50062 | -1.4266 |
| noise_model[depolarizing 0.3] | BB84 bit=0 Alice=X Bob=Z | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[depolarizing 0.3] | BB84 bit=0 Alice=X Bob=Z | native vs exact | PASS | 0.50184 | 0.5 | 1.1637 |
| noise_model[depolarizing 0.3] | BB84 bit=0 Alice=X Bob=Z | Aer vs native | PASS | 0.49743 | 0.50184 | -1.9722 |
| noise_model[depolarizing 0.3] | BB84 bit=0 Alice=X Bob=X | Aer vs exact | PASS | 0.14885 | 0.15 | -1.0185 |
| noise_model[depolarizing 0.3] | BB84 bit=0 Alice=X Bob=X | native vs exact | PASS | 0.15149 | 0.15 | 1.3196 |
| noise_model[depolarizing 0.3] | BB84 bit=0 Alice=X Bob=X | Aer vs native | PASS | 0.14885 | 0.15149 | -1.6525 |
| noise_model[depolarizing 0.3] | BB84 bit=1 Alice=Z Bob=Z | Aer vs exact | PASS | 0.8496 | 0.85 | -0.35425 |
| noise_model[depolarizing 0.3] | BB84 bit=1 Alice=Z Bob=Z | native vs exact | PASS | 0.84911 | 0.85 | -0.7882 |
| noise_model[depolarizing 0.3] | BB84 bit=1 Alice=Z Bob=Z | Aer vs native | PASS | 0.8496 | 0.84911 | 0.30631 |
| noise_model[depolarizing 0.3] | BB84 bit=1 Alice=Z Bob=X | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[depolarizing 0.3] | BB84 bit=1 Alice=Z Bob=X | native vs exact | PASS | 0.49992 | 0.5 | -0.050596 |
| noise_model[depolarizing 0.3] | BB84 bit=1 Alice=Z Bob=X | Aer vs native | PASS | 0.49743 | 0.49992 | -1.1136 |
| noise_model[depolarizing 0.3] | BB84 bit=1 Alice=X Bob=Z | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[depolarizing 0.3] | BB84 bit=1 Alice=X Bob=Z | native vs exact | PASS | 0.49948 | 0.5 | -0.32888 |
| noise_model[depolarizing 0.3] | BB84 bit=1 Alice=X Bob=Z | Aer vs native | PASS | 0.49743 | 0.49948 | -0.91679 |
| noise_model[depolarizing 0.3] | BB84 bit=1 Alice=X Bob=X | Aer vs exact | PASS | 0.8496 | 0.85 | -0.35425 |
| noise_model[depolarizing 0.3] | BB84 bit=1 Alice=X Bob=X | native vs exact | PASS | 0.8491 | 0.85 | -0.79705 |
| noise_model[depolarizing 0.3] | BB84 bit=1 Alice=X Bob=X | Aer vs native | PASS | 0.8496 | 0.8491 | 0.31256 |
| noise_model[depolarizing 0.3] | B92 bit=0 Bob=Z | Aer vs exact | PASS | 0.14885 | 0.15 | -1.0185 |
| noise_model[depolarizing 0.3] | B92 bit=0 Bob=Z | Aer vs native | PASS | 0.14885 | 0.14891 | -0.03769 |
| noise_model[depolarizing 0.3] | B92 bit=0 Bob=X | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[depolarizing 0.3] | B92 bit=0 Bob=X | Aer vs native | PASS | 0.49743 | 0.50123 | -1.6994 |
| noise_model[depolarizing 0.3] | B92 bit=1 Bob=Z | Aer vs exact | PASS | 0.49743 | 0.5 | -1.6254 |
| noise_model[depolarizing 0.3] | B92 bit=1 Bob=Z | Aer vs native | PASS | 0.49743 | 0.49926 | -0.81841 |
| noise_model[depolarizing 0.3] | B92 bit=1 Bob=X | Aer vs exact | PASS | 0.14885 | 0.15 | -1.0185 |
| noise_model[depolarizing 0.3] | B92 bit=1 Bob=X | Aer vs native | PASS | 0.14885 | 0.14964 | -0.49575 |
| noise_model[read-out 0.02/0.08] | BB84 bit=0 Alice=Z Bob=Z | Aer vs exact | PASS | 0.02043 | 0.02 | 0.97127 |
| noise_model[read-out 0.02/0.08] | BB84 bit=0 Alice=Z Bob=Z | native vs exact | PASS | 0.01989 | 0.02 | -0.24846 |
| noise_model[read-out 0.02/0.08] | BB84 bit=0 Alice=Z Bob=Z | Aer vs native | PASS | 0.02043 | 0.01989 | 0.85912 |
| noise_model[read-out 0.02/0.08] | BB84 bit=0 Alice=Z Bob=X | Aer vs exact | PASS | 0.4678 | 0.47 | -1.3939 |
| noise_model[read-out 0.02/0.08] | BB84 bit=0 Alice=Z Bob=X | native vs exact | PASS | 0.47088 | 0.47 | 0.55757 |
| noise_model[read-out 0.02/0.08] | BB84 bit=0 Alice=Z Bob=X | Aer vs native | PASS | 0.4678 | 0.47088 | -1.38 |
| noise_model[read-out 0.02/0.08] | BB84 bit=0 Alice=X Bob=Z | Aer vs exact | PASS | 0.4678 | 0.47 | -1.3939 |
| noise_model[read-out 0.02/0.08] | BB84 bit=0 Alice=X Bob=Z | native vs exact | PASS | 0.46896 | 0.47 | -0.65894 |
| noise_model[read-out 0.02/0.08] | BB84 bit=0 Alice=X Bob=Z | Aer vs native | PASS | 0.4678 | 0.46896 | -0.51981 |
| noise_model[read-out 0.02/0.08] | BB84 bit=0 Alice=X Bob=X | Aer vs exact | PASS | 0.02043 | 0.02 | 0.97127 |
| noise_model[read-out 0.02/0.08] | BB84 bit=0 Alice=X Bob=X | native vs exact | PASS | 0.01983 | 0.02 | -0.38399 |
| noise_model[read-out 0.02/0.08] | BB84 bit=0 Alice=X Bob=X | Aer vs native | PASS | 0.02043 | 0.01983 | 0.95528 |
| noise_model[read-out 0.02/0.08] | BB84 bit=1 Alice=Z Bob=Z | Aer vs exact | PASS | 0.92087 | 0.92 | 1.0141 |
| noise_model[read-out 0.02/0.08] | BB84 bit=1 Alice=Z Bob=Z | native vs exact | PASS | 0.9198 | 0.92 | -0.23313 |
| noise_model[read-out 0.02/0.08] | BB84 bit=1 Alice=Z Bob=Z | Aer vs native | PASS | 0.92087 | 0.9198 | 0.88361 |
| noise_model[read-out 0.02/0.08] | BB84 bit=1 Alice=Z Bob=X | Aer vs exact | PASS | 0.4678 | 0.47 | -1.3939 |
| noise_model[read-out 0.02/0.08] | BB84 bit=1 Alice=Z Bob=X | native vs exact | PASS | 0.46795 | 0.47 | -1.2989 |
| noise_model[read-out 0.02/0.08] | BB84 bit=1 Alice=Z Bob=X | Aer vs native | PASS | 0.4678 | 0.46795 | -0.067221 |
| noise_model[read-out 0.02/0.08] | BB84 bit=1 Alice=X Bob=Z | Aer vs exact | PASS | 0.4678 | 0.47 | -1.3939 |
| noise_model[read-out 0.02/0.08] | BB84 bit=1 Alice=X Bob=Z | native vs exact | PASS | 0.46916 | 0.47 | -0.53222 |
| noise_model[read-out 0.02/0.08] | BB84 bit=1 Alice=X Bob=Z | Aer vs native | PASS | 0.4678 | 0.46916 | -0.60942 |
| noise_model[read-out 0.02/0.08] | BB84 bit=1 Alice=X Bob=X | Aer vs exact | PASS | 0.92087 | 0.92 | 1.0141 |
| noise_model[read-out 0.02/0.08] | BB84 bit=1 Alice=X Bob=X | native vs exact | PASS | 0.91973 | 0.92 | -0.31472 |
| noise_model[read-out 0.02/0.08] | BB84 bit=1 Alice=X Bob=X | Aer vs native | PASS | 0.92087 | 0.91973 | 0.94123 |
| noise_model[read-out 0.02/0.08] | B92 bit=0 Bob=Z | Aer vs exact | PASS | 0.02043 | 0.02 | 0.97127 |
| noise_model[read-out 0.02/0.08] | B92 bit=0 Bob=Z | Aer vs native | PASS | 0.02043 | 0.02011 | 0.50776 |
| noise_model[read-out 0.02/0.08] | B92 bit=0 Bob=X | Aer vs exact | PASS | 0.4678 | 0.47 | -1.3939 |
| noise_model[read-out 0.02/0.08] | B92 bit=0 Bob=X | Aer vs native | PASS | 0.4678 | 0.47119 | -1.5189 |
| noise_model[read-out 0.02/0.08] | B92 bit=1 Bob=Z | Aer vs exact | PASS | 0.4678 | 0.47 | -1.3939 |
| noise_model[read-out 0.02/0.08] | B92 bit=1 Bob=Z | Aer vs native | PASS | 0.4678 | 0.46895 | -0.51533 |
| noise_model[read-out 0.02/0.08] | B92 bit=1 Bob=X | Aer vs exact | PASS | 0.02043 | 0.02 | 0.97127 |
| noise_model[read-out 0.02/0.08] | B92 bit=1 Bob=X | Aer vs native | PASS | 0.02043 | 0.01892 | 2.4312 |
| noise_model[composite] | BB84 bit=0 Alice=Z Bob=Z | Aer vs exact | PASS | 0.19477 | 0.1956 | -0.66169 |
| noise_model[composite] | BB84 bit=0 Alice=Z Bob=Z | native vs exact | PASS | 0.19615 | 0.1956 | 0.43847 |
| noise_model[composite] | BB84 bit=0 Alice=Z Bob=Z | Aer vs native | PASS | 0.19477 | 0.19615 | -0.77815 |
| noise_model[composite] | BB84 bit=0 Alice=Z Bob=X | Aer vs exact | PASS | 0.48797 | 0.49 | -1.2841 |
| noise_model[composite] | BB84 bit=0 Alice=Z Bob=X | native vs exact | PASS | 0.48916 | 0.49 | -0.53137 |
| noise_model[composite] | BB84 bit=0 Alice=Z Bob=X | Aer vs native | PASS | 0.48797 | 0.48916 | -0.53232 |
| noise_model[composite] | BB84 bit=0 Alice=X Bob=Z | Aer vs exact | PASS | 0.48797 | 0.49 | -1.2841 |
| noise_model[composite] | BB84 bit=0 Alice=X Bob=Z | native vs exact | PASS | 0.49175 | 0.49 | 1.107 |
| noise_model[composite] | BB84 bit=0 Alice=X Bob=Z | Aer vs native | PASS | 0.48797 | 0.49175 | -1.6908 |
| noise_model[composite] | BB84 bit=0 Alice=X Bob=X | Aer vs exact | PASS | 0.19477 | 0.1956 | -0.66169 |
| noise_model[composite] | BB84 bit=0 Alice=X Bob=X | native vs exact | PASS | 0.19615 | 0.1956 | 0.43847 |
| noise_model[composite] | BB84 bit=0 Alice=X Bob=X | Aer vs native | PASS | 0.19477 | 0.19615 | -0.77815 |
| noise_model[composite] | BB84 bit=1 Alice=Z Bob=Z | Aer vs exact | PASS | 0.78484 | 0.7844 | 0.33834 |
| noise_model[composite] | BB84 bit=1 Alice=Z Bob=Z | native vs exact | PASS | 0.78353 | 0.7844 | -0.669 |
| noise_model[composite] | BB84 bit=1 Alice=Z Bob=Z | Aer vs native | PASS | 0.78484 | 0.78353 | 0.71204 |
| noise_model[composite] | BB84 bit=1 Alice=Z Bob=X | Aer vs exact | PASS | 0.48797 | 0.49 | -1.2841 |
| noise_model[composite] | BB84 bit=1 Alice=Z Bob=X | native vs exact | PASS | 0.49002 | 0.49 | 0.012652 |
| noise_model[composite] | BB84 bit=1 Alice=Z Bob=X | Aer vs native | PASS | 0.48797 | 0.49002 | -0.91701 |
| noise_model[composite] | BB84 bit=1 Alice=X Bob=Z | Aer vs exact | PASS | 0.48797 | 0.49 | -1.2841 |
| noise_model[composite] | BB84 bit=1 Alice=X Bob=Z | native vs exact | PASS | 0.49222 | 0.49 | 1.4043 |
| noise_model[composite] | BB84 bit=1 Alice=X Bob=Z | Aer vs native | PASS | 0.48797 | 0.49222 | -1.901 |
| noise_model[composite] | BB84 bit=1 Alice=X Bob=X | Aer vs exact | PASS | 0.78484 | 0.7844 | 0.33834 |
| noise_model[composite] | BB84 bit=1 Alice=X Bob=X | native vs exact | PASS | 0.78589 | 0.7844 | 1.1458 |
| noise_model[composite] | BB84 bit=1 Alice=X Bob=X | Aer vs native | PASS | 0.78484 | 0.78589 | -0.57186 |
| noise_model[composite] | B92 bit=0 Bob=Z | Aer vs exact | PASS | 0.19477 | 0.1956 | -0.66169 |
| noise_model[composite] | B92 bit=0 Bob=Z | Aer vs native | PASS | 0.19477 | 0.19534 | -0.32166 |
| noise_model[composite] | B92 bit=0 Bob=X | Aer vs exact | PASS | 0.48797 | 0.49 | -1.2841 |
| noise_model[composite] | B92 bit=0 Bob=X | Aer vs native | PASS | 0.48797 | 0.48877 | -0.35787 |
| noise_model[composite] | B92 bit=1 Bob=Z | Aer vs exact | PASS | 0.48797 | 0.49 | -1.2841 |
| noise_model[composite] | B92 bit=1 Bob=Z | Aer vs native | PASS | 0.48797 | 0.49049 | -1.1272 |
| noise_model[composite] | B92 bit=1 Bob=X | Aer vs exact | PASS | 0.19477 | 0.1956 | -0.66169 |
| noise_model[composite] | B92 bit=1 Bob=X | Aer vs native | PASS | 0.19477 | 0.196 | -0.69367 |
| noise_model | Pauli noise attached to the 'id' channel marker | PASS |  |  |  |
| noise_model | noiseless config exports an ideal model | PASS |  |  |  |
| noise_model | noisy config exports a non-ideal model | PASS |  |  |  |
| qiskit_convention | depolarizing_error(0.2) matched Z basis, bit 0: Q-SHIELD convention rho->(1-lam)rho+lam I/2 | PASS | 0.09863 | 0.1 | -1.4441 |
| qiskit_convention | depolarizing_error(0.2) matched Z basis, bit 1: Q-SHIELD convention rho->(1-lam)rho+lam I/2 | PASS | 0.89986 | 0.9 | -0.14757 |
| session[explicit] | ideal: QBER Aer vs exact | PASS | 0 | 0 |  |
| session[explicit] | ideal: QBER Aer vs native | PASS | 0 | 0 |  |
| session[explicit] | ideal: QBER Z Aer vs exact | PASS | 0 | 0 |  |
| session[explicit] | ideal: QBER Z Aer vs native | PASS | 0 | 0 |  |
| session[explicit] | ideal: QBER X Aer vs exact | PASS | 0 | 0 |  |
| session[explicit] | ideal: QBER X Aer vs native | PASS | 0 | 0 |  |
| session[explicit] | depolarizing 0.2: QBER Aer vs exact | PASS | 0.11088 | 0.1 | 1.391 |
| session[explicit] | depolarizing 0.2: QBER Aer vs native | PASS | 0.11088 | 0.1114 | -0.04518 |
| session[explicit] | depolarizing 0.2: QBER Z Aer vs exact | PASS | 0.10419 | 0.1 | 0.38012 |
| session[explicit] | depolarizing 0.2: QBER Z Aer vs native | PASS | 0.10419 | 0.12179 | -1.082 |
| session[explicit] | depolarizing 0.2: QBER X Aer vs exact | PASS | 0.11765 | 0.1 | 1.5904 |
| session[explicit] | depolarizing 0.2: QBER X Aer vs native | PASS | 0.11765 | 0.10041 | 1.0598 |
| session[explicit] | bit flip 0.2: QBER Aer vs exact | PASS | 0.10272 | 0.1 | 0.34776 |
| session[explicit] | bit flip 0.2: QBER Aer vs native | PASS | 0.10272 | 0.11997 | -1.4978 |
| session[explicit] | bit flip 0.2: QBER Z Aer vs exact | PASS | 0.20433 | 0.2 | 0.29428 |
| session[explicit] | bit flip 0.2: QBER Z Aer vs native | PASS | 0.20433 | 0.23333 | -1.3656 |
| session[explicit] | bit flip 0.2: QBER X Aer vs exact | PASS | 0 | 0 |  |
| session[explicit] | bit flip 0.2: QBER X Aer vs native | PASS | 0 | 0 |  |
| session[explicit] | read-out 0.02/0.08: QBER Aer vs exact | PASS | 0.05102 | 0.05 | 0.17951 |
| session[explicit] | read-out 0.02/0.08: QBER Aer vs native | PASS | 0.05102 | 0.04878 | 0.28113 |
| session[explicit] | read-out 0.02/0.08: QBER Z Aer vs exact | PASS | 0.050068 | 0.05 | 0.0084392 |
| session[explicit] | read-out 0.02/0.08: QBER Z Aer vs native | PASS | 0.050068 | 0.046154 | 0.35645 |
| session[explicit] | read-out 0.02/0.08: QBER X Aer vs exact | PASS | 0.051984 | 0.05 | 0.24607 |
| session[explicit] | read-out 0.02/0.08: QBER X Aer vs native | PASS | 0.051984 | 0.05156 | 0.036591 |
| session[explicit] | full Eve: QBER Aer vs exact | PASS | 0.25442 | 0.25 | 0.39152 |
| session[explicit] | full Eve: QBER Aer vs native | PASS | 0.25442 | 0.25181 | 0.16396 |
| session[explicit] | full Eve: QBER Z Aer vs exact | PASS | 0.23816 | 0.25 | -0.74334 |
| session[explicit] | full Eve: QBER Z Aer vs native | PASS | 0.23816 | 0.26282 | -1.1082 |
| session[explicit] | full Eve: QBER X Aer vs exact | PASS | 0.27086 | 0.25 | 1.3026 |
| session[explicit] | full Eve: QBER X Aer vs native | PASS | 0.27086 | 0.24016 | 1.3485 |
| session[explicit] | Eve 0.5 + depolarizing 0.1: QBER Aer vs exact | PASS | 0.16735 | 0.1625 | 0.50374 |
| session[explicit] | Eve 0.5 + depolarizing 0.1: QBER Aer vs native | PASS | 0.16735 | 0.15557 | 0.87471 |
| session[explicit] | Eve 0.5 + depolarizing 0.1: QBER Z Aer vs exact | PASS | 0.15832 | 0.1625 | -0.30787 |
| session[explicit] | Eve 0.5 + depolarizing 0.1: QBER Z Aer vs native | PASS | 0.15832 | 0.17179 | -0.70666 |
| session[explicit] | Eve 0.5 + depolarizing 0.1: QBER X Aer vs exact | PASS | 0.17647 | 0.1625 | 1.0239 |
| session[explicit] | Eve 0.5 + depolarizing 0.1: QBER X Aer vs native | PASS | 0.17647 | 0.1384 | 2.0029 |
| session[explicit] | Eve 0.3 + composite noise: QBER Aer vs exact | PASS | 0.2381 | 0.24976 | -1.0332 |
| session[explicit] | Eve 0.3 + composite noise: QBER Aer vs native | PASS | 0.2381 | 0.24522 | -0.45477 |
| session[explicit] | Eve 0.3 + composite noise: QBER Z Aer vs exact | PASS | 0.22733 | 0.24976 | -1.4083 |
| session[explicit] | Eve 0.3 + composite noise: QBER Z Aer vs native | PASS | 0.22733 | 0.26154 | -1.5494 |
| session[explicit] | Eve 0.3 + composite noise: QBER X Aer vs exact | PASS | 0.24897 | 0.24976 | -0.049092 |
| session[explicit] | Eve 0.3 + composite noise: QBER X Aer vs native | PASS | 0.24897 | 0.22795 | 0.94513 |
| session[aer] | ideal: QBER Aer vs exact | PASS | 0 | 0 |  |
| session[aer] | ideal: QBER Aer vs native | PASS | 0 | 0 |  |
| session[aer] | ideal: QBER Z Aer vs exact | PASS | 0 | 0 |  |
| session[aer] | ideal: QBER Z Aer vs native | PASS | 0 | 0 |  |
| session[aer] | ideal: QBER X Aer vs exact | PASS | 0 | 0 |  |
| session[aer] | ideal: QBER X Aer vs native | PASS | 0 | 0 |  |
| session[aer] | depolarizing 0.2: QBER Aer vs exact | PASS | 0.10408 | 0.1 | 0.52164 |
| session[aer] | depolarizing 0.2: QBER Aer vs native | PASS | 0.10408 | 0.1114 | -0.64513 |
| session[aer] | depolarizing 0.2: QBER Z Aer vs exact | PASS | 0.10014 | 0.1 | 0.012262 |
| session[aer] | depolarizing 0.2: QBER Z Aer vs native | PASS | 0.10014 | 0.12179 | -1.3418 |
| session[aer] | depolarizing 0.2: QBER X Aer vs exact | PASS | 0.10807 | 0.1 | 0.7274 |
| session[aer] | depolarizing 0.2: QBER X Aer vs native | PASS | 0.10807 | 0.10041 | 0.48051 |
| session[aer] | bit flip 0.2: QBER Aer vs exact | PASS | 0.097959 | 0.1 | -0.26082 |
| session[aer] | bit flip 0.2: QBER Aer vs native | PASS | 0.097959 | 0.11997 | -1.9291 |
| session[aer] | bit flip 0.2: QBER Z Aer vs exact | PASS | 0.19486 | 0.2 | -0.34946 |
| session[aer] | bit flip 0.2: QBER Z Aer vs native | PASS | 0.19486 | 0.23333 | -1.8256 |
| session[aer] | bit flip 0.2: QBER X Aer vs exact | PASS | 0 | 0 |  |
| session[aer] | bit flip 0.2: QBER X Aer vs native | PASS | 0 | 0 |  |
| session[aer] | read-out 0.02/0.08: QBER Aer vs exact | PASS | 0.041497 | 0.05 | -1.4959 |
| session[aer] | read-out 0.02/0.08: QBER Aer vs native | PASS | 0.041497 | 0.04878 | -0.95806 |
| session[aer] | read-out 0.02/0.08: QBER Z Aer vs exact | PASS | 0.040595 | 0.05 | -1.173 |
| session[aer] | read-out 0.02/0.08: QBER Z Aer vs native | PASS | 0.040595 | 0.046154 | -0.53113 |
| session[aer] | read-out 0.02/0.08: QBER X Aer vs exact | PASS | 0.042408 | 0.05 | -0.94186 |
| session[aer] | read-out 0.02/0.08: QBER X Aer vs native | PASS | 0.042408 | 0.05156 | -0.82846 |
| session[aer] | full Eve: QBER Aer vs exact | PASS | 0.25442 | 0.25 | 0.39152 |
| session[aer] | full Eve: QBER Aer vs native | PASS | 0.25442 | 0.25181 | 0.16396 |
| session[aer] | full Eve: QBER Z Aer vs exact | PASS | 0.23816 | 0.25 | -0.74334 |
| session[aer] | full Eve: QBER Z Aer vs native | PASS | 0.23816 | 0.26282 | -1.1082 |
| session[aer] | full Eve: QBER X Aer vs exact | PASS | 0.27086 | 0.25 | 1.3026 |
| session[aer] | full Eve: QBER X Aer vs native | PASS | 0.27086 | 0.24016 | 1.3485 |
| session[aer] | Eve 0.5 + depolarizing 0.1: QBER Aer vs exact | PASS | 0.16327 | 0.1625 | 0.079538 |
| session[aer] | Eve 0.5 + depolarizing 0.1: QBER Aer vs native | PASS | 0.16327 | 0.15557 | 0.57446 |
| session[aer] | Eve 0.5 + depolarizing 0.1: QBER Z Aer vs exact | PASS | 0.17185 | 0.1625 | 0.68928 |
| session[aer] | Eve 0.5 + depolarizing 0.1: QBER Z Aer vs native | PASS | 0.17185 | 0.17179 | 0.003046 |
| session[aer] | Eve 0.5 + depolarizing 0.1: QBER X Aer vs exact | PASS | 0.15458 | 0.1625 | -0.58025 |
| session[aer] | Eve 0.5 + depolarizing 0.1: QBER X Aer vs native | PASS | 0.15458 | 0.1384 | 0.87688 |
| session[aer] | Eve 0.3 + composite noise: QBER Aer vs exact | PASS | 0.24218 | 0.24976 | -0.67165 |
| session[aer] | Eve 0.3 + composite noise: QBER Aer vs native | PASS | 0.24218 | 0.24522 | -0.19372 |
| session[aer] | Eve 0.3 + composite noise: QBER Z Aer vs exact | PASS | 0.23816 | 0.24976 | -0.7285 |
| session[aer] | Eve 0.3 + composite noise: QBER Z Aer vs native | PASS | 0.23816 | 0.26154 | -1.0515 |
| session[aer] | Eve 0.3 + composite noise: QBER X Aer vs exact | PASS | 0.24624 | 0.24976 | -0.21998 |
| session[aer] | Eve 0.3 + composite noise: QBER X Aer vs native | PASS | 0.24624 | 0.22795 | 0.82375 |
| reproducibility | same Aer seed -> identical counts | PASS |  |  |  |
