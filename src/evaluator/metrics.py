"""Evaluation metrics for CRPA beamformers.

All metrics use the ground-truth file written by the data generator:
    S  = true_signal              (M, N)  satellite component at each element
    IN = true_interference_noise  (M, N)  jammers + thermal noise + quantisation error
For a beamformer with weights w (or time-varying W), the output parts are
    y_s(n) = w(n)^H S[:, n],   y_in(n) = w(n)^H IN[:, n].
"""
from __future__ import annotations

import numpy as np

from src.common.crpa_core import CODE_LEN, steering


def _apply(w_or_W: np.ndarray, Z: np.ndarray) -> np.ndarray:
    if w_or_W.ndim == 2:
        return np.sum(w_or_W.conj() * Z, axis=0)
    return w_or_W.conj() @ Z


def sinr_db(w_or_W, S, IN, start: int = 0) -> float:
    """SINR_out = mean|y_s|^2 / mean|y_in|^2 (dB), optionally from sample `start` on."""
    ys = _apply(w_or_W, S)[start:]
    yi = _apply(w_or_W, IN)[start:]
    return float(10 * np.log10(np.mean(np.abs(ys) ** 2) / np.mean(np.abs(yi) ** 2)))


def code_delay_error_chips(est: float, true: float) -> float:
    """Circular code-phase error in chips (the C/A code repeats every 1023 chips)."""
    d = (est - true) % CODE_LEN
    return float(min(d, CODE_LEN - d))


def null_depths_db(w, truth: dict, meta: dict, grid_step_deg: float = 0.1) -> list[float]:
    """Array gain toward each jammer (at its final angle) relative to the pattern peak (dB).

    Uses the true element responses (nominal steering x channel gains) so that RF mismatch
    is reflected in the result. Negative = attenuated; more negative = deeper null.
    """
    M, dl = meta["num_elements"], meta["d_over_lambda"]
    g = np.array(truth.get("channel_gains_real", [1] * M)) + 1j * np.array(
        truth.get("channel_gains_imag", [0] * M))
    grid = np.arange(-90, 90 + 1e-9, grid_step_deg)
    A = g[:, None] * steering(grid, M, dl)
    peak = np.max(np.abs(w.conj() @ A) ** 2)
    out = []
    for jm in truth.get("jammers", []):
        a = g * steering(jm.get("angle_end_deg", jm["angle_deg"]), M, dl)
        out.append(float(10 * np.log10(np.abs(w.conj() @ a) ** 2 / peak + 1e-30)))
    return out


def evaluate(result: dict, truth: dict, meta: dict) -> dict:
    S, IN = truth["true_signal"], truth["true_interference_noise"]
    W = result.get("weights_t", result["weights"])
    ref = np.zeros(S.shape[0], complex)
    ref[0] = 1
    # Primary metric skips the first millisecond (convergence time of adaptive trackers),
    # identically for every method so that the comparison stays fair.
    start = int(round(meta["fs_hz"] * 1e-3)) if meta["duration_ms"] > 2 else 0
    sinr = sinr_db(W, S, IN, start=start)
    sinr_ref = sinr_db(ref, S, IN, start=start)
    derr = code_delay_error_chips(result["code_delay_chips_est"], truth["code_delay_chips"])
    ferr = abs(result["doppler_hz_est"] - truth["doppler_hz"])
    return {
        "dataset_id": meta["dataset_id"], "method": result["method"],
        "sinr_out_db": sinr,
        "sinr_out_full_db": sinr_db(W, S, IN),
        "sinr_out_second_half_db": sinr_db(W, S, IN, start=S.shape[1] // 2),
        "sinr_single_element_db": sinr_ref,
        "sinr_gain_db": sinr - sinr_ref,
        "code_delay_error_chips": derr,
        "doppler_error_hz": float(ferr),
        "acq_peak_to_mean_db": float(result["acq_peak_to_mean_db"]),
        "acq_success": bool(derr <= 1.0 and ferr <= 500.0),
        "null_depths_db": null_depths_db(result["weights"], truth, meta),
        "runtime_beamforming_s": float(result.get("runtime_beamforming_s", float("nan"))),
    }
