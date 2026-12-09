"""Advanced beamformers developed by the team.

Same calling convention as src/algorithm/baseline/methods.py.
"""
from __future__ import annotations

import numpy as np

from src.common.crpa_core import steering


def sliding_power_inversion(X, meta, block_ms: float = 1.0, **_):
    """Power Inversion recomputed on consecutive short blocks (tracks moving jammers).

    Weights of block b are estimated from block b-1 (causal); block 0 uses itself.
    """
    M, N = X.shape
    L = max(M * 10, int(round(meta["fs_hz"] * block_ms * 1e-3)))
    e1 = np.zeros(M)
    e1[0] = 1.0
    W = np.zeros((M, N), complex)
    w_prev = None
    for start in range(0, N, L):
        blk = X[:, start:start + L]
        R = blk @ blk.conj().T / blk.shape[1]
        r = np.linalg.solve(R, e1)
        w_cur = r / r[0]
        W[:, start:start + L] = (w_cur if w_prev is None else w_prev)[:, None]
        w_prev = w_cur
    return {"weights": w_prev, "weights_t": W}


def nlms_power_inversion(X, meta, mu: float = 0.02, **_):
    """Sample-by-sample adaptive Power Inversion (normalised LMS), w_1 fixed to 1."""
    M, N = X.shape
    wa = np.zeros(M - 1, complex)
    W = np.zeros((M, N), complex)
    for n in range(N):
        W[0, n] = 1.0
        W[1:, n] = wa                       # weights used at sample n: y = x1 + wa^H xa = w^H x
        xa = X[1:, n]
        y = X[0, n] + wa.conj() @ xa
        wa = wa - mu * xa * np.conj(y) / (np.real(xa.conj() @ xa) + 1e-12)
    return {"weights": W[:, -1].copy(), "weights_t": W}


def mvdr(X, meta, diagonal_loading: float = 0.0, **_):
    """MVDR / Capon: min w^H R w  subject to  w^H a(theta_s) = 1 (needs satellite direction)."""
    M, N = X.shape
    R = X @ X.conj().T / N
    R = R + diagonal_loading * np.trace(R).real / M * np.eye(M)
    a_s = steering(meta["sat_angle_deg"], M, meta["d_over_lambda"])
    r = np.linalg.solve(R, a_s)
    return {"weights": r / (a_s.conj() @ r)}


METHODS = {"sliding_power_inversion": sliding_power_inversion,
           "nlms_power_inversion": nlms_power_inversion, "mvdr": mvdr}
