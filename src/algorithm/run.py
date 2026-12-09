"""Run one beamforming method on one dataset and write the result file.

    python -m src.algorithm.run --method power_inversion --input data/baseline/B0_baseline_2jam.npz \
        --output artifacts/results/B0_baseline_2jam__power_inversion.npz

Methods: single_element, delay_and_sum, power_inversion (baseline);
         sliding_power_inversion, nlms_power_inversion, mvdr (advanced).
After beamforming, the standard GPS receiver step (C/A code acquisition) is run on y(n).
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np

from src.algorithm.advanced.methods import METHODS as ADV
from src.algorithm.baseline.methods import METHODS as BASE
from src.common.crpa_core import acquire, load_dataset, save_result

ALL_METHODS = {**BASE, **ADV}


def run_method(method: str, X: np.ndarray, meta: dict, **params) -> dict:
    t0 = time.perf_counter()
    res = ALL_METHODS[method](X, meta, **params)
    W = res.get("weights_t")
    y = (np.sum(W.conj() * X, axis=0) if W is not None else res["weights"].conj() @ X)
    t_bf = time.perf_counter() - t0
    # Adaptive trackers start from w = e1 and need a short convergence time; like a real
    # receiver, start acquisition after the first whole millisecond (keeps code phase aligned).
    skip = int(round(meta["fs_hz"] * 1e-3)) if (W is not None and meta["duration_ms"] > 2) else 0
    acq = acquire(y[skip:], meta["prn"], meta["fs_hz"])
    out = {"method": method, "dataset_id": meta["dataset_id"], "params": params,
           "runtime_beamforming_s": t_bf, "code_delay_chips_est": acq["code_delay_chips"],
           "doppler_hz_est": acq["doppler_hz"], "acq_peak_to_mean_db": acq["peak_to_mean_db"],
           "acq_skipped_samples": skip,
           "weights": res["weights"], "output": y}
    if W is not None:
        out["weights_t"] = W
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="CRPA beamforming + acquisition")
    ap.add_argument("--method", required=True, choices=sorted(ALL_METHODS))
    ap.add_argument("--input", required=True, help="dataset .npz (measured + metadata)")
    ap.add_argument("--output", required=True, help="result .npz")
    ap.add_argument("--mu", type=float, default=None, help="step size for nlms_power_inversion")
    ap.add_argument("--block-ms", type=float, default=None, help="block length for sliding PI")
    args = ap.parse_args()
    params = {}
    if args.mu is not None:
        params["mu"] = args.mu
    if args.block_ms is not None:
        params["block_ms"] = args.block_ms
    X, meta = load_dataset(args.input)
    out = run_method(args.method, X, meta, **params)
    save_result(args.output, out)
    print(f"[algorithm] {args.method} on {meta['dataset_id']}: code delay {out['code_delay_chips_est']:.1f} chip, "
          f"Doppler {out['doppler_hz_est']:.0f} Hz, peak/mean {out['acq_peak_to_mean_db']:.1f} dB -> {args.output}")


if __name__ == "__main__":
    main()
