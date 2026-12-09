"""Baseline beamformers (reference methods).

Every method takes (X, metadata, **params) with X of shape (M, N) and returns a dict with
    weights   : (M,) complex  - weights at the end of the data, output y(n) = w^H x(n)
    weights_t : (M, N) complex, optional - time-varying weights (adaptive trackers)
"""
from __future__ import annotations

import numpy as np

from src.common.crpa_core import steering


def single_element(X, meta, **_):
    """Reference 1: ordinary GPS receiver, element 0 only (no array processing)."""
    w = np.zeros(X.shape[0], complex)
    w[0] = 1.0
    return {"weights": w}


def delay_and_sum(X, meta, **_):
    """Reference 2: fixed (non-adaptive) beam steered at the known satellite direction."""
    a_s = steering(meta["sat_angle_deg"], meta["num_elements"], meta["d_over_lambda"])
    return {"weights": a_s / len(a_s)}


def power_inversion(X, meta, diagonal_loading: float = 0.0, **_):
    """Power Inversion (Compton 1979), sample-matrix inversion over the whole block.

    min w^H R w  subject to  w_1 = 1   ->   w = R^-1 e1 / (e1^H R^-1 e1).
    Needs no knowledge of the satellite direction.
    """
    M, N = X.shape
    R = X @ X.conj().T / N
    R = R + diagonal_loading * np.trace(R).real / M * np.eye(M)
    e1 = np.zeros(M)
    e1[0] = 1.0
    r = np.linalg.solve(R, e1)
    return {"weights": r / r[0]}


METHODS = {"single_element": single_element, "delay_and_sum": delay_and_sum,
           "power_inversion": power_inversion}
