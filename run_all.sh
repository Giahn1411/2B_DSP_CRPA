#!/usr/bin/env bash
# Reproduce every result of the repository from scratch (run from the repository root).
set -euo pipefail
python -m pip install -r requirements.txt
python -m src.data_generator.baseline.generate                 # data/baseline
python -m src.data_generator.advanced.generate                 # data/advanced
python -m src.evaluator.run_tests                              # data/tests + pass/fail checks
python -m src.evaluator.benchmark --data data/baseline data/advanced --out artifacts/results
for d in data/baseline/B0_baseline_2jam.npz data/advanced/A1_moving_jammer.npz data/advanced/A6_adc_14bit_strong.npz; do
  python -m src.evaluator.plot --data "$d" --out artifacts/figures
done
