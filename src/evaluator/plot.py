"""Figures for one dataset: beam patterns, acquisition before/after, LMS convergence.

    python -m src.evaluator.plot --data data/baseline/B0_baseline_2jam.npz --out artifacts/figures
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from src.algorithm.run import run_method  # noqa: E402
from src.common.crpa_core import (acquire, load_dataset, load_truth, sampled_code,  # noqa: E402
                                  steering, truth_path)


def beam_pattern_db(w, M, dl, grid):
    g = np.abs(w.conj() @ steering(grid, M, dl)) ** 2
    return 10 * np.log10(g / g.max() + 1e-12)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", default="artifacts/figures")
    args = ap.parse_args()
    X, meta = load_dataset(args.data)
    truth = load_truth(truth_path(args.data))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    name, M, dl = meta["dataset_id"], meta["num_elements"], meta["d_over_lambda"]
    res = {m: run_method(m, X, meta) for m in
           ["single_element", "delay_and_sum", "power_inversion", "nlms_power_inversion", "mvdr"]}

    grid = np.linspace(-90, 90, 1801)
    fig, ax = plt.subplots(figsize=(9, 4))
    styles = {"delay_and_sum": ":", "power_inversion": "-", "nlms_power_inversion": "--", "mvdr": "-."}
    for m, st in styles.items():
        ax.plot(grid, beam_pattern_db(res[m]["weights"], M, dl, grid), st, label=m)
    for jm in truth["jammers"]:
        ax.axvline(jm.get("angle_end_deg", jm["angle_deg"]), color="r", lw=1)
    ax.axvline(meta["sat_angle_deg"], color="g", lw=1)
    ax.set(ylim=(-80, 3), xlabel="Angle from broadside (deg)", ylabel="Normalised gain (dB)",
           title=f"{name}: beam patterns (red = jammers, green = satellite)")
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=8)
    ax.grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(out / f"{name}_beam_pattern.png", dpi=150)
    plt.close(fig)

    fs, spm = meta["fs_hz"], int(round(meta["fs_hz"] * 1e-3))
    loc = np.conj(np.fft.fft(sampled_code(meta["prn"], fs, spm)))
    t = np.arange(spm) / fs
    fig, axs = plt.subplots(1, 3, figsize=(13, 3.4))
    for a, m in zip(axs, ["single_element", "delay_and_sum", "power_inversion"]):
        y = res[m]["output"]
        acq = acquire(y, meta["prn"], fs)
        wipe = np.exp(-1j * 2 * np.pi * acq["doppler_hz"] * t)
        corr = sum(np.abs(np.fft.ifft(np.fft.fft(y[b * spm:(b + 1) * spm] * wipe) * loc)) ** 2
                   for b in range(len(y) // spm))
        a.plot(np.arange(spm) * 1.023e6 / fs, corr / corr.mean(), lw=.7)
        a.set(title=f"{m}: {acq['code_delay_chips']:.0f} chip ({acq['peak_to_mean_db']:.1f} dB)",
              xlabel="Code delay (chip)")
    fig.suptitle(f"{name}: C/A acquisition, true delay = {truth['code_delay_chips']:.0f} chip")
    fig.tight_layout()
    fig.savefig(out / f"{name}_acquisition.png", dpi=150)
    plt.close(fig)

    y = res["nlms_power_inversion"]["output"]
    p = np.convolve(np.abs(y) ** 2, np.ones(200) / 200, "valid")
    fig, ax = plt.subplots(figsize=(8, 3))
    ax.semilogy(np.arange(len(p)) / spm, p)
    ax.set(xlabel="Time (ms)", ylabel="Output power", title=f"{name}: NLMS convergence")
    ax.grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(out / f"{name}_nlms_convergence.png", dpi=150)
    plt.close(fig)
    print(f"[plot] figures for {name} -> {out}")


if __name__ == "__main__":
    main()
