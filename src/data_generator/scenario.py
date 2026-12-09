"""Scenario simulator shared by the baseline and advanced data generators.

One YAML config = one dataset. Baseline configs use only the common model (Phase 1);
advanced configs switch on extra, realistic phenomena (see docs/data-model.md).
"""
from __future__ import annotations

import numpy as np

from src.common.crpa_core import (F_L1, cgauss, db2pow, sampled_code, steering)

DEFAULTS = {
    "array": {"num_elements": 4, "d_over_lambda": 0.5},
    "sampling": {"fs_hz": 2.046e6, "duration_ms": 10},
    "satellite": {"prn": 1, "cn0_dbhz": 45.0, "angle_deg": 20.0, "code_delay_chips": 300.0,
                  "doppler_hz": 0.0},
    "jammers": [],
    "impairments": {"channel_gain_db_std": 0.0, "channel_phase_deg_std": 0.0, "adc_bits": None,
                    "adc_rms_fraction": 0.25},
}


def _merge(cfg: dict) -> dict:
    out = {k: (dict(v) if isinstance(v, dict) else list(v)) for k, v in DEFAULTS.items()}
    for k, v in cfg.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k].update(v)
        else:
            out[k] = v
    return out


def _quantize(x: np.ndarray, bits: int, rms_fraction: float):
    """Uniform ADC on I and Q with AGC: per-channel RMS is set to rms_fraction of full scale."""
    levels = 2 ** (bits - 1)
    out = np.empty_like(x)
    for m in range(x.shape[0]):
        rms = np.sqrt(np.mean(np.abs(x[m]) ** 2) / 2)            # per I or Q rail
        full_scale = rms / rms_fraction
        step = full_scale / levels
        def q(v):
            return np.clip(np.floor(v / step) + 0.5, -levels + 0.5, levels - 0.5) * step
        out[m] = q(x[m].real) + 1j * q(x[m].imag)
    return out


def simulate(cfg: dict, seed: int) -> tuple[np.ndarray, dict, dict]:
    """Return (measured, metadata, truth). Noise power per element is normalised to 1."""
    cfg = _merge(cfg)
    rng = np.random.default_rng(seed)
    M = int(cfg["array"]["num_elements"])
    dl = float(cfg["array"]["d_over_lambda"])
    fs = float(cfg["sampling"]["fs_hz"])
    N = int(round(fs * cfg["sampling"]["duration_ms"] * 1e-3))
    t = np.arange(N) / fs
    sat = cfg["satellite"]

    # --- GPS satellite signal: C/A code, carrier Doppler, power from C/N0 ---
    snr_db = sat["cn0_dbhz"] - 10 * np.log10(fs)
    s = sampled_code(sat["prn"], fs, N, sat["code_delay_chips"])
    s = s * np.sqrt(db2pow(snr_db)) * np.exp(1j * (2 * np.pi * sat["doppler_hz"] * t
                                                    + rng.uniform(0, 2 * np.pi)))
    X_s = np.outer(steering(sat["angle_deg"], M, dl), s)

    # --- jammers: wideband noise or CW tone, fixed or moving direction ---
    X_j = np.zeros((M, N), complex)
    jam_info = []
    for jm in cfg["jammers"]:
        p = db2pow(jm["jnr_db"])
        if jm.get("type", "wideband") == "cw":
            j = np.sqrt(p) * np.exp(1j * (2 * np.pi * jm.get("offset_hz", 0.0) * t
                                          + rng.uniform(0, 2 * np.pi)))
        else:
            j = cgauss(rng, N, p)
        rate = jm.get("angle_rate_deg_per_s", 0.0)
        if rate:
            ang = jm["angle_deg"] + rate * t
            X_j += steering(ang, M, dl) * j[None, :]
        else:
            X_j += np.outer(steering(jm["angle_deg"], M, dl), j)
        jam_info.append({**jm, "angle_end_deg": jm["angle_deg"] + rate * t[-1]})

    # --- RF channel mismatch between the M receiver chains ---
    imp = cfg["impairments"]
    g = 10 ** (rng.normal(0, imp["channel_gain_db_std"], M) / 20) * \
        np.exp(1j * np.deg2rad(rng.normal(0, imp["channel_phase_deg_std"], M)))
    g[0] = 1.0                                            # element 0 is the reference
    X_s = g[:, None] * X_s
    X_j = g[:, None] * X_j

    # --- thermal noise (independent per element, power 1) ---
    X_n = cgauss(rng, (M, N), 1.0)
    X = X_s + X_j + X_n

    # --- ADC quantisation (finite dynamic range) ---
    if imp["adc_bits"]:
        X = _quantize(X, int(imp["adc_bits"]), float(imp["adc_rms_fraction"]))

    metadata = {
        "dataset_id": cfg.get("name", "unnamed"),
        "description": cfg.get("description", ""),
        "fs_hz": fs, "carrier_hz": F_L1, "num_elements": M, "d_over_lambda": dl,
        "array_geometry": "ULA, element k at k*d along the array axis, angles from broadside",
        "prn": int(sat["prn"]), "sat_angle_deg": float(sat["angle_deg"]),
        "duration_ms": float(cfg["sampling"]["duration_ms"]),
        "units": "complex baseband, thermal-noise power per element normalised to 1",
        "seed": int(seed),
    }
    truth = {
        "true_signal": X_s,                               # satellite part seen at each element
        "true_interference_noise": X - X_s,               # jammers + noise + quantisation error
        "code_delay_chips": float(sat["code_delay_chips"]),
        "doppler_hz": float(sat["doppler_hz"]),
        "cn0_dbhz": float(sat["cn0_dbhz"]),
        "snr_db_per_element": float(snr_db),
        "jammers": jam_info,
        "channel_gains_real": g.real.tolist(), "channel_gains_imag": g.imag.tolist(),
        "adc_bits": imp["adc_bits"],
    }
    return X, metadata, truth
