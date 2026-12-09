"""Evaluate one algorithm result against the ground truth of its dataset.

    python -m src.evaluator.evaluate --data data/baseline/B0_baseline_2jam.npz \
        --result artifacts/results/B0_baseline_2jam__power_inversion.npz
Prints the metrics and (optionally) writes them to a JSON file with --output.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.common.crpa_core import load_dataset, load_result, load_truth, truth_path
from src.evaluator.metrics import evaluate


def main() -> None:
    ap = argparse.ArgumentParser(description="CRPA evaluator")
    ap.add_argument("--data", required=True)
    ap.add_argument("--result", required=True)
    ap.add_argument("--truth", default=None, help="default: <data stem>_truth.npz")
    ap.add_argument("--output", default=None, help="write metrics JSON here")
    args = ap.parse_args()
    _, meta = load_dataset(args.data)
    truth = load_truth(args.truth or truth_path(args.data))
    m = evaluate(load_result(args.result), truth, meta)
    txt = json.dumps(m, indent=2)
    print(txt)
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
