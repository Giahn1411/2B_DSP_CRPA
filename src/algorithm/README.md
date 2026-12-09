# Algorithms

Place the baseline and advanced algorithms here.

The algorithm must read data according to the common interface, produce output in the required format, and be reproducible with a clearly documented command.

## Implementation (CRPA)

All methods minimise or shape the output `y(n) = w^H x(n)` of the 4-element array, then the standard GPS acquisition (`src/common/crpa_core.acquire`, FFT code search x Doppler grid +-5 kHz / 500 Hz, non-coherent sum of 1 ms blocks) is run on `y(n)`.

| Level | Method | File | Idea | Needs satellite direction |
|---|---|---|---|---|
| baseline | `single_element` | `baseline/methods.py` | ordinary receiver, element 0 only | no |
| baseline | `delay_and_sum` | `baseline/methods.py` | fixed beam `w = a(theta_s)/M` | yes |
| baseline | `power_inversion` | `baseline/methods.py` | `min w^H R w, w_1 = 1` -> `w = R^-1 e1 / (e1^H R^-1 e1)` (Compton 1979), one block | no |
| advanced | `sliding_power_inversion` | `advanced/methods.py` | PI recomputed every 1 ms block (causal), tracks moving jammers | no |
| advanced | `nlms_power_inversion` | `advanced/methods.py` | sample-by-sample normalised LMS, `w_1 = 1`, step `mu = 0.02` | no |
| advanced | `mvdr` | `advanced/methods.py` | `min w^H R w, w^H a(theta_s) = 1` (Capon) | yes |

Adaptive trackers (`sliding_power_inversion`, `nlms_power_inversion`) start from `w = e1`; acquisition starts after the first millisecond (convergence time), which keeps the code phase aligned.

```text
python -m src.algorithm.run --method <method> --input <dataset.npz> --output <result.npz> [--mu 0.02] [--block-ms 1]
```

Interface of input and output files: [docs/interface.md](../../docs/interface.md).
