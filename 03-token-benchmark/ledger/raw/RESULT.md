# NO-RESULT

Insufficient reservation for both arms

0/12 valid pairs. Pass counts (baseline, treatment): [0, 0].

Descriptive totals including calibration: {'baseline': 98973, 'treatment': 119038}; total 218011/400000. Minimum remaining headroom 181989. Maximum observed overshoot 20336.

Estimated 12-pair consumption including calibration: 1167096 (descriptive).

Withheld under STATS_SPEC.

Gate: used + reservations <= 360000; reserve max(65000, largest observed arm + 25000), twice before a pair. Post-response interrupt at >40000 (calibration >30000); 40000 buffer. Conditional on no single response exceeding 65000; no provider-side hard limit.

No harness retries. Transport retries and incremental billing unknown. No rollout.

Production configuration and old pilot snapshot verified: True.

|Pair|Variant|Input incl. cached|Output|Complete|Graded pass|Exit|
|---|---|---:|---:|---|---|---|
| calibration | treatment | 14307 | 5 | True | – | – |
| calibration | baseline | 13877 | 5 | True | – | – |
| TE-01 | baseline | 41909 | 97 | False | False | 1 |
| TE-01 | treatment | 60241 | 95 | False | True | 1 |
| TE-02 | baseline | 42996 | 89 | False | False | 1 |
| TE-02 | treatment | 44299 | 91 | False | False | 1 |
