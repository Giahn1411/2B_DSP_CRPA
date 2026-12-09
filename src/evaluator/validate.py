"""Interface checker: verifies that a dataset file and/or a result file follow docs/interface.md.

    python -m src.evaluator.validate --data data/baseline/B0_baseline_2jam.npz
    python -m src.evaluator.validate --data <dataset.npz> --result <result.npz>
Exit code 0 = valid, 1 = problems found (listed on screen).
"""
from __future__ import annotations

import argparse
import json
import sys

import numpy as np

from src.common.crpa_core import INTERFACE_VERSION, REQUIRED_METADATA

RESULT_KEYS = ["method", "dataset_id", "weights", "code_delay_chips_est", "doppler_hz_est",
               "acq_peak_to_mean_db"]


def check_dataset(path) -> tuple[list[str], dict]:
    errs = []
    try:
        f = np.load(path, allow_pickle=False)
    except Exception as e:                                    # noqa: BLE001
        return [f"cannot open {path}: {e}"], {}
    if "measured" not in f.files or "metadata" not in f.files:
        return [f"{path}: needs arrays 'measured' and 'metadata'"], {}
    X = f["measured"]
    try:
        meta = json.loads(str(f["metadata"]))
    except json.JSONDecodeError:
        return [f"{path}: 'metadata' is not valid JSON"], {}
    for k in REQUIRED_METADATA:
        if k not in meta:
            errs.append(f"metadata missing '{k}'")
    if not np.iscomplexobj(X) or X.ndim != 2:
        errs.append(f"'measured' must be a 2-D complex array, got {X.dtype} {X.shape}")
    elif meta.get("num_elements") and X.shape[0] != meta["num_elements"]:
        errs.append(f"'measured' has {X.shape[0]} rows but num_elements = {meta['num_elements']}")
    elif meta.get("fs_hz") and meta.get("duration_ms"):
        n_exp = int(round(meta["fs_hz"] * meta["duration_ms"] * 1e-3))
        if X.shape[1] != n_exp:
            errs.append(f"'measured' has {X.shape[1]} samples, expected {n_exp}")
    if not np.all(np.isfinite(X)):
        errs.append("'measured' contains NaN/Inf")
    major = str(meta.get("interface_version", "0")).split(".")[0]
    if major != INTERFACE_VERSION.split(".")[0]:
        errs.append(f"interface version {meta.get('interface_version')} incompatible with {INTERFACE_VERSION}")
    return errs, meta


def check_result(path, meta: dict) -> list[str]:
    errs = []
    try:
        f = np.load(path, allow_pickle=False)
        info = json.loads(str(f["info"]))
    except Exception as e:                                    # noqa: BLE001
        return [f"cannot read result {path}: {e}"]
    for k in RESULT_KEYS:
        if k not in info and k not in f.files:
            errs.append(f"result missing '{k}'")
    if "weights" in f.files:
        w = f["weights"]
        if w.shape != (meta.get("num_elements", w.shape[0]),):
            errs.append(f"'weights' must have shape (M,), got {w.shape}")
        if not np.all(np.isfinite(w)):
            errs.append("'weights' contains NaN/Inf")
    if meta and info.get("dataset_id") != meta.get("dataset_id"):
        errs.append(f"result is for '{info.get('dataset_id')}', dataset is '{meta.get('dataset_id')}'")
    return errs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--result", default=None)
    args = ap.parse_args()
    errs, meta = check_dataset(args.data)
    if args.result:
        errs += check_result(args.result, meta)
    if errs:
        print("INVALID:\n  - " + "\n  - ".join(errs))
        sys.exit(1)
    print(f"VALID (interface {INTERFACE_VERSION}): {args.data}" + (f" + {args.result}" if args.result else ""))


if __name__ == "__main__":
    main()
