"""Automatic test cases (data/tests). Generates the test datasets if missing, runs the
methods listed in data/tests/expected.yaml and checks the pass criteria.

    python -m src.evaluator.run_tests
Exit code 0 = all tests passed.
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

from src.algorithm.run import run_method
from src.common.crpa_core import ca_code, load_dataset, load_truth, truth_path
from src.data_generator.cli import generate_from_config
from src.evaluator.metrics import evaluate

TEST_DIR = Path("data/tests")
CFG_DIR = Path("configs/data/tests")


def unit_checks() -> list[str]:
    fails = []
    # C/A code first 10 chips (octal) from IS-GPS-200: PRN1 1440, PRN2 1620, PRN3 1710, PRN4 1744
    for prn, octal in [(1, "1440"), (2, "1620"), (3, "1710"), (4, "1744")]:
        bits = "".join("0" if c > 0 else "1" for c in ca_code(prn)[:10])
        if format(int(bits, 2), "04o") != octal:
            fails.append(f"C/A code PRN {prn}: first 10 chips {format(int(bits, 2), '04o')} != {octal}")
    return fails


def main() -> None:
    spec = yaml.safe_load((TEST_DIR / "expected.yaml").read_text(encoding="utf-8"))
    fails = unit_checks()
    n = 1
    for case in spec["cases"]:
        data = TEST_DIR / f"{case['dataset']}.npz"
        if not data.exists():
            generate_from_config(CFG_DIR / f"{case['dataset']}.yaml", TEST_DIR, None)
        X, meta = load_dataset(data)
        truth = load_truth(truth_path(data))
        for method, crit in case["methods"].items():
            n += 1
            ev = evaluate(run_method(method, X, meta), truth, meta)
            ok = True
            if "acq_success" in crit and ev["acq_success"] != crit["acq_success"]:
                ok = False
            if "min_sinr_out_db" in crit and ev["sinr_out_db"] < crit["min_sinr_out_db"]:
                ok = False
            if "max_null_depth_db" in crit and max(ev["null_depths_db"]) > crit["max_null_depth_db"]:
                ok = False
            status = "PASS" if ok else "FAIL"
            print(f"[{status}] {case['dataset']:18s} {method:24s} SINR {ev['sinr_out_db']:6.1f} dB, "
                  f"acq {ev['acq_success']}, nulls {[round(x) for x in ev['null_depths_db']]}")
            if not ok:
                fails.append(f"{case['dataset']} / {method}: {ev} vs {crit}")
    print(f"\n{n - len(fails)}/{n} checks passed")
    if fails:
        print("FAILED:\n  - " + "\n  - ".join(map(str, fails)))
        sys.exit(1)


if __name__ == "__main__":
    main()
