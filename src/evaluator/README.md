# Evaluator and validator

Place metrics, evaluator, validator, and interface-checking scripts here.

Document:

- metric formulas;
- units;
- validity conditions;
- error handling;
- how to run the evaluator;
- an example result.

## Implementation (CRPA)

| File | Role |
|---|---|
| `metrics.py` | metric formulas |
| `evaluate.py` | evaluate one result against the dataset's ground truth |
| `validate.py` | interface checker for dataset and result files (exit code 1 if invalid) |
| `run_tests.py` | C/A code unit check + test cases of `data/tests/expected.yaml` |
| `benchmark.py` | all methods x all datasets -> `summary.csv / .md / .json` |
| `plot.py` | beam patterns, acquisition before/after, NLMS convergence |

### Metric formulas and units

With `S` = true satellite part and `IN` = true jammers + noise + quantisation (from `<dataset>_truth.npz`), and the weights `w` (or time-varying `w(n)`):

| Metric | Formula | Unit |
|---|---|---|
| `sinr_out_db` (primary, higher is better) | `10 log10( mean |w^H S|^2 / mean |w^H IN|^2 )` over samples after the first 1 ms | dB |
| `sinr_out_full_db`, `sinr_out_second_half_db` | same over all samples / second half (shows convergence) | dB |
| `sinr_single_element_db` | same with `w = e1` (no array processing) | dB |
| `sinr_gain_db` | `sinr_out_db - sinr_single_element_db` | dB |
| `code_delay_error_chips` | circular error `min(|d|, 1023 - |d|)`, `d = est - true` | chip |
| `doppler_error_hz` | `|f_est - f_true|` | Hz |
| `acq_success` | `code_delay_error <= 1 chip` and `doppler_error <= 500 Hz` | bool |
| `null_depths_db` | `10 log10( |w^H g.a(theta_k)|^2 / max_theta |w^H g.a(theta)|^2 )` at each jammer's final angle, with true channel gains `g` | dB |

### Validity conditions and error handling

- Requires the truth file `<dataset>_truth.npz` (shapes equal to `measured`); without it only `validate.py` can be used.
- `validate.py` reports: missing arrays or metadata keys, wrong dtype/shape, NaN/Inf, sample count not equal to `fs * duration`, different major interface version, result made for another dataset. Exit code 1 when anything is wrong.
- Datasets shorter than 1 ms cannot be acquired (`acquire` raises `ValueError`).
- For records of 2 ms or less, no convergence time is skipped.

### How to run

```text
python -m src.evaluator.validate --data data/baseline/B0_baseline_2jam.npz --result <result.npz>
python -m src.evaluator.evaluate --data data/baseline/B0_baseline_2jam.npz --result <result.npz> --output metrics.json
python -m src.evaluator.run_tests
python -m src.evaluator.benchmark --data data/baseline data/advanced --out artifacts/results
```

### Example result (B0_baseline_2jam, power_inversion)

```json
{
  "dataset_id": "B0_baseline_2jam",
  "method": "power_inversion",
  "sinr_out_db": -15.33,
  "sinr_single_element_db": -71.13,
  "sinr_gain_db": 55.80,
  "code_delay_error_chips": 0.0,
  "doppler_error_hz": 0.0,
  "acq_peak_to_mean_db": 17.40,
  "acq_success": true,
  "null_depths_db": [-99.1, -91.3]
}
```
