# Usage instructions

All commands are run from the **repository root**.

## Installation

```text
python -m pip install -r requirements.txt      # numpy, matplotlib, pyyaml (Python 3.10+)
```

Google Colab: upload the repository (or `git clone` it), `%cd` into it, then run the same commands with `!` in front.

## Data generation

```text
python -m src.data_generator.baseline.generate                     # -> data/baseline/B0_baseline_2jam.npz (+ _truth.npz)
python -m src.data_generator.advanced.generate                     # -> data/advanced/A1..A6 (+ _truth.npz, MANIFEST.md)
python -m src.data_generator.advanced.generate --config configs/data/advanced/A1_moving_jammer.yaml --seed 7
```

To create a new scenario, copy a YAML file in `configs/data/advanced/`, change the fields (`satellite`, `jammers`, `impairments`, `sampling`, `seed`, `name`, `description`) and run the advanced generator on it.

## Running the algorithm

```text
python -m src.algorithm.run --method power_inversion --input data/baseline/B0_baseline_2jam.npz --output artifacts/results/B0__power_inversion.npz
python -m src.algorithm.run --method nlms_power_inversion --mu 0.02 --input data/advanced/A1_moving_jammer.npz --output artifacts/results/A1__nlms.npz
```

Methods: `single_element`, `delay_and_sum`, `power_inversion` (baseline); `sliding_power_inversion`, `nlms_power_inversion`, `mvdr` (advanced).

## Evaluation

```text
python -m src.evaluator.validate  --data <dataset.npz> [--result <result.npz>]   # interface check
python -m src.evaluator.evaluate  --data <dataset.npz> --result <result.npz> [--output metrics.json]
python -m src.evaluator.run_tests                                                # automatic test cases
python -m src.evaluator.benchmark --data data/baseline data/advanced --out artifacts/results
python -m src.evaluator.plot      --data data/baseline/B0_baseline_2jam.npz --out artifacts/figures
```

`bash run_all.sh` reproduces every dataset, result table and figure in the repository.
