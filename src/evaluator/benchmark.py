"""Run every method on every dataset of one or more folders and build a summary table.

    python -m src.evaluator.benchmark --data data/baseline data/advanced --out artifacts/results
Writes: <out>/<dataset>__<method>.npz, <out>/summary.csv, <out>/summary.md, <out>/summary.json
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from src.algorithm.run import ALL_METHODS, run_method
from src.common.crpa_core import load_dataset, load_truth, save_result, truth_path
from src.evaluator.metrics import evaluate

ORDER = ["single_element", "delay_and_sum", "power_inversion",
         "sliding_power_inversion", "nlms_power_inversion", "mvdr"]


def datasets_in(folders):
    for f in folders:
        for p in sorted(Path(f).glob("*.npz")):
            if not p.stem.endswith("_truth"):
                yield p


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", nargs="+", default=["data/baseline", "data/advanced"])
    ap.add_argument("--out", default="artifacts/results")
    ap.add_argument("--methods", nargs="+", default=ORDER, choices=sorted(ALL_METHODS))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for p in datasets_in(args.data):
        X, meta = load_dataset(p)
        truth = load_truth(truth_path(p))
        for m in args.methods:
            res = run_method(m, X, meta)
            save_result(out / f"{meta['dataset_id']}__{m}.npz",
                        {k: v for k, v in res.items() if k not in ("output", "weights_t")})
            ev = evaluate(res, truth, meta)
            rows.append(ev)
            print(f"{meta['dataset_id']:22s} {m:24s} SINR {ev['sinr_out_db']:7.1f} dB  "
                  f"gain {ev['sinr_gain_db']:6.1f} dB  acq {'OK ' if ev['acq_success'] else 'FAIL'}")
    keys = ["dataset_id", "method", "sinr_out_db", "sinr_out_full_db", "sinr_out_second_half_db", "sinr_single_element_db",
            "sinr_gain_db", "acq_success", "code_delay_error_chips", "doppler_error_hz",
            "acq_peak_to_mean_db", "null_depths_db", "runtime_beamforming_s"]
    with open(out / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in keys})
    (out / "summary.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    md = ["| Dataset | Method | SINR out (dB) | Gain vs 1 element (dB) | Acquisition | Null depths (dB) |",
          "|---|---|---|---|---|---|"]
    for r in rows:
        nd = ", ".join(f"{x:.0f}" for x in r["null_depths_db"]) or "-"
        md.append(f"| {r['dataset_id']} | {r['method']} | {r['sinr_out_db']:.1f} | {r['sinr_gain_db']:.1f} | "
                  f"{'OK' if r['acq_success'] else 'FAIL'} | {nd} |")
    (out / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"[benchmark] {len(rows)} runs -> {out}/summary.md")


if __name__ == "__main__":
    main()
