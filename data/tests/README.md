# Test data

Place test cases, together with the expected output or corresponding evaluation criteria, here.

| Test case | Content | Pass criteria |
|---|---|---|
| T1_no_jammer | no jammer, 4 ms | all methods acquire; DAS/MVDR SINR >= -8 dB |
| T2_one_jammer | 1 jammer 40 dB | single element must fail; PI, NLMS, MVDR acquire; PI/MVDR null <= -40 dB |
| T3_three_jammers | 3 jammers 45 dB (= M-1) | PI, MVDR acquire; all nulls <= -40 dB |
| (unit) C/A code | PRN 1-4 first 10 chips | octal 1440, 1620, 1710, 1744 (IS-GPS-200) |

Criteria: `expected.yaml`. Run: `python -m src.evaluator.run_tests` (generates the test files from `configs/data/tests/` if missing).
