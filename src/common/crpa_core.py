"""Shared building blocks for the CRPA (GPS anti-jamming antenna array) project.

Used by the data generator, the algorithms and the evaluator, so every part of the
pipeline agrees on the same physics, the same C/A code and the same file interface.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

INTERFACE_VERSION = "1.0.0"

C = 299_792_458.0          # speed of light (m/s)
F_L1 = 1575.42e6           # GPS L1 carrier = 154 x 10.23 MHz (IS-GPS-200)
F_CHIP = 1.023e6           # C/A code chipping rate = 10.23 MHz / 10
CODE_LEN = 1023            # chips per C/A code period (1 ms)

# G2 output taps for each PRN (IS-GPS-200, Table 3-Ia)
_G2_TAPS = {
    1: (2, 6), 2: (3, 7), 3: (4, 8), 4: (5, 9), 5: (1, 9), 6: (2, 10), 7: (1, 8), 8: (2, 9),
    9: (3, 10), 10: (2, 3), 11: (3, 4), 12: (5, 6), 13: (6, 7), 14: (7, 8), 15: (8, 9),
    16: (9, 10), 17: (1, 4), 18: (2, 5), 19: (3, 6), 20: (4, 7), 21: (5, 8), 22: (6, 9),
    23: (1, 3), 24: (4, 6), 25: (5, 7), 26: (6, 8), 27: (7, 9), 28: (8, 10), 29: (1, 6),
    30: (2, 7), 31: (3, 8), 32: (4, 9),
}


# ----------------------------------------------------------------------------
# Signal model
# ----------------------------------------------------------------------------
def ca_code(prn: int = 1) -> np.ndarray:
    """GPS L1 C/A Gold code, 1023 chips, values +1/-1 (logic 0 -> +1, logic 1 -> -1)."""
    s1, s2 = _G2_TAPS[prn]
    g1 = np.ones(10, dtype=int)
    g2 = np.ones(10, dtype=int)
    code = np.zeros(CODE_LEN, dtype=int)
    for i in range(CODE_LEN):
        code[i] = (g1[9] + g2[s1 - 1] + g2[s2 - 1]) % 2
        f1 = (g1[2] + g1[9]) % 2
        f2 = (g2[1] + g2[2] + g2[5] + g2[7] + g2[8] + g2[9]) % 2
        g1 = np.roll(g1, 1)
        g1[0] = f1
        g2 = np.roll(g2, 1)
        g2[0] = f2
    return 1 - 2 * code


def sampled_code(prn: int, fs_hz: float, n_samples: int, delay_chips: float = 0.0) -> np.ndarray:
    """C/A code sampled at fs_hz for n_samples, delayed by delay_chips (code phase)."""
    code = ca_code(prn)
    n = np.arange(n_samples)
    idx = np.floor(n * F_CHIP / fs_hz - delay_chips).astype(int) % CODE_LEN
    return code[idx].astype(float)


def steering(theta_deg, num_elements: int, d_over_lambda: float = 0.5) -> np.ndarray:
    """Uniform linear array steering vector(s).

    theta_deg: scalar -> shape (M,);  array of shape (N,) -> shape (M, N) (time-varying angle).
    Angle is measured from the array broadside. Element 0 is the phase reference.
    """
    k = np.arange(num_elements)[:, None]
    th = np.deg2rad(np.atleast_1d(theta_deg))[None, :]
    a = np.exp(-1j * 2 * np.pi * d_over_lambda * k * np.sin(th))
    return a[:, 0] if np.ndim(theta_deg) == 0 else a


def cgauss(rng: np.random.Generator, shape, power: float = 1.0) -> np.ndarray:
    """Circular complex Gaussian noise with the given average power."""
    return np.sqrt(power / 2) * (rng.standard_normal(shape) + 1j * rng.standard_normal(shape))


def db2pow(x_db: float) -> float:
    return 10.0 ** (x_db / 10.0)


# ----------------------------------------------------------------------------
# Receiver: C/A code acquisition (code phase x Doppler search)
# ----------------------------------------------------------------------------
def acquire(y: np.ndarray, prn: int, fs_hz: float, coherent_ms: int = 1,
            doppler_max_hz: float = 5000.0, doppler_step_hz: float = 500.0,
            n_noncoherent: int | None = None) -> dict:
    """Parallel code-phase acquisition with FFT, non-coherent accumulation over 1 ms blocks.

    Returns the best code delay (chips), Doppler (Hz) and peak-to-mean ratio (dB).
    """
    spm = int(round(fs_hz * 1e-3)) * coherent_ms          # samples per coherent block
    n_blocks = len(y) // spm if n_noncoherent is None else min(n_noncoherent, len(y) // spm)
    if n_blocks < 1:
        raise ValueError("signal shorter than one coherent block")
    local = sampled_code(prn, fs_hz, spm)
    L = np.conj(np.fft.fft(local))
    t = np.arange(spm) / fs_hz
    dopplers = np.arange(-doppler_max_hz, doppler_max_hz + 1e-9, doppler_step_hz)
    surface = np.zeros((len(dopplers), spm))
    for i, fd in enumerate(dopplers):
        wipe = np.exp(-1j * 2 * np.pi * fd * t)
        for b in range(n_blocks):
            seg = y[b * spm:(b + 1) * spm] * wipe
            # phase of the carrier rotates between blocks; non-coherent sum removes it
            surface[i] += np.abs(np.fft.ifft(np.fft.fft(seg) * L)) ** 2
    i_d, i_c = np.unravel_index(np.argmax(surface), surface.shape)
    mask = np.ones_like(surface, dtype=bool)
    mask[:, max(0, i_c - 3):i_c + 4] = False
    ratio_db = 10 * np.log10(surface[i_d, i_c] / surface[mask].mean())
    delay_chips = (i_c * F_CHIP / fs_hz) % CODE_LEN
    return {"code_delay_chips": float(delay_chips), "doppler_hz": float(dopplers[i_d]),
            "peak_to_mean_db": float(ratio_db)}


# ----------------------------------------------------------------------------
# File interface (see docs/interface.md)
# ----------------------------------------------------------------------------
REQUIRED_METADATA = ["interface_version", "dataset_id", "fs_hz", "carrier_hz", "num_elements",
                     "d_over_lambda", "prn", "sat_angle_deg", "duration_ms"]


def save_dataset(path, measured: np.ndarray, metadata: dict, truth: dict | None = None) -> None:
    """Write <path> (measured + metadata) and, if given, <path stem>_truth.npz (ground truth)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    metadata = {"interface_version": INTERFACE_VERSION, **metadata}
    np.savez_compressed(path, measured=measured.astype(np.complex64),
                        metadata=np.array(json.dumps(metadata)))
    if truth is not None:
        arrays = {k: v for k, v in truth.items() if isinstance(v, np.ndarray)}
        info = {k: v for k, v in truth.items() if not isinstance(v, np.ndarray)}
        arrays = {k: (v.astype(np.complex64) if np.iscomplexobj(v) else v) for k, v in arrays.items()}
        np.savez_compressed(truth_path(path), info=np.array(json.dumps(info)), **arrays)


def truth_path(path) -> Path:
    path = Path(path)
    return path.with_name(path.stem + "_truth.npz")


def load_dataset(path):
    with np.load(path, allow_pickle=False) as f:
        measured = f["measured"].astype(np.complex128)
        metadata = json.loads(str(f["metadata"]))
    return measured, metadata


def load_truth(path):
    with np.load(path, allow_pickle=False) as f:
        info = json.loads(str(f["info"]))
        arrays = {k: f[k].astype(np.complex128) if np.iscomplexobj(f[k]) else f[k]
                  for k in f.files if k != "info"}
    return {**info, **arrays}


def save_result(path, result: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    arrays = {k: v for k, v in result.items() if isinstance(v, np.ndarray)}
    arrays = {k: (v.astype(np.complex64) if np.iscomplexobj(v) else v) for k, v in arrays.items()}
    info = {k: v for k, v in result.items() if not isinstance(v, np.ndarray)}
    info = {"interface_version": INTERFACE_VERSION, **info}
    np.savez_compressed(path, info=np.array(json.dumps(info)), **arrays)


def load_result(path) -> dict:
    with np.load(path, allow_pickle=False) as f:
        info = json.loads(str(f["info"]))
        arrays = {k: f[k].astype(np.complex128) if np.iscomplexobj(f[k]) else f[k]
                  for k in f.files if k != "info"}
    return {**info, **arrays}
