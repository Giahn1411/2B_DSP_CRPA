# Interface specification

## 1. Problem definition

A GPS receiver uses an array of **M = 4 antennas** (CRPA, Controlled Reception Pattern Antenna) to keep working while one or more jammers transmit strong interference on the GPS L1 frequency (1575.42 MHz). The GPS signal arrives about 18 dB **below** the thermal noise, while each jammer is 40 to 70 dB **above** it.

The algorithm receives the complex baseband samples of all antennas and must:

1. compute beamforming weights **w** (output `y(n) = w^H x(n)`) that suppress the jammers while keeping the satellite;
2. run C/A code acquisition on `y(n)` and report the code delay and Doppler of the satellite.

Scope: one satellite (known PRN and nominal direction), uniform linear array, narrowband array model at L1, wideband-noise and CW jammers. Spoofing is out of scope (possible extension).

## 2. Input data

One dataset = one `.npz` file (NumPy, `np.load(path)`), plus an optional ground-truth file `<name>_truth.npz` used only by the evaluator.

| Field | Type/shape | Unit | Required | Description |
|---|---|---|---|---|
| `measured` | complex64, (M, N) | normalised amplitude | Yes | Baseband samples, row m = antenna m, column n = time `n/fs`. Thermal-noise power per element = 1. |
| `true` | separate file `<name>_truth.npz` | | If available | `true_signal` (M, N): satellite part; `true_interference_noise` (M, N): jammers + noise + quantisation; `info` (JSON): true code delay (chip), Doppler (Hz), C/N0, jammer list, channel gains, ADC bits |
| `metadata` | JSON string (0-d array) | | Yes | Fields below |

`metadata` fields:

| Key | Type | Unit | Description |
|---|---|---|---|
| `interface_version` | str | | `"1.0.0"` |
| `dataset_id` | str | | e.g. `B0_baseline_2jam` |
| `fs_hz` | float | Hz | sampling rate (2.046e6) |
| `carrier_hz` | float | Hz | 1575.42e6 |
| `num_elements` | int | | M |
| `d_over_lambda` | float | wavelengths | element spacing (0.5) |
| `array_geometry` | str | | ULA, element k at k*d, angles from broadside |
| `prn` | int | | satellite PRN (C/A code to search) |
| `sat_angle_deg` | float | deg | nominal satellite direction (from almanac/ephemeris); used by DAS and MVDR only |
| `duration_ms` | float | ms | N = fs * duration |
| `units`, `description`, `seed`, `config_file` | str/int | | documentation and reproducibility |

Reading a dataset in Python:

```python
import json, numpy as np
f = np.load("data/baseline/B0_baseline_2jam.npz")
X = f["measured"]                       # (4, 20460) complex64
meta = json.loads(str(f["metadata"]))
```

## 3. Algorithm output

One result = one `.npz` file with a JSON `info` field and arrays.

| Field | Type/shape | Unit | Description |
|---|---|---|---|
| `info.method` | str | | method name |
| `info.dataset_id` | str | | must equal the dataset's `dataset_id` |
| `info.code_delay_chips_est` | float | chip | estimated C/A code delay, 0 to 1023 |
| `info.doppler_hz_est` | float | Hz | estimated Doppler (search grid +-5 kHz, step 500 Hz) |
| `info.acq_peak_to_mean_db` | float | dB | acquisition peak-to-mean ratio |
| `info.runtime_beamforming_s` | float | s | beamforming time |
| `weights` | complex64, (M,) | | final weights, `y(n) = w^H x(n)` |
| `weights_t` | complex64, (M, N) | | optional, time-varying weights of adaptive trackers |
| `output` | complex64, (N,) | | optional, beamformer output `y(n)` |

## 4. Program entry point

```text
python -m src.algorithm.run --method <method> --input <dataset.npz> --output <result.npz> [--mu 0.02] [--block-ms 1]

methods (baseline):  single_element, delay_and_sum, power_inversion
methods (advanced):  sliding_power_inversion, nlms_power_inversion, mvdr
```

Minimal example:

```text
python -m src.algorithm.run --method power_inversion --input data/baseline/B0_baseline_2jam.npz --output artifacts/results/B0__pi.npz
python -m src.evaluator.validate --data data/baseline/B0_baseline_2jam.npz --result artifacts/results/B0__pi.npz
python -m src.evaluator.evaluate --data data/baseline/B0_baseline_2jam.npz --result artifacts/results/B0__pi.npz
```

Another team's algorithm is compatible if it reads `measured` + `metadata` and writes the fields of section 3 (at least `weights`, `code_delay_chips_est`, `doppler_hz_est`); `src.evaluator.validate` checks this.

## 5. Versioning and compatibility

- Interface version: 1.0.0
- Latest change: 1.0.0 (2026-12-09), first complete version: complex64 `measured`, JSON `metadata`, separate truth file, result file with `weights` and acquisition estimates.
- Backward-compatibility policy: semantic versioning. Same major version = compatible (new optional fields may be added in minor versions; the validator rejects a different major version). Any change of shape, unit or meaning of an existing field increases the major version and is recorded here and in the work log.
