"""Circulation, pressure jump, and lift for the uniform chord grid."""

import numpy as np
from numpy.typing import NDArray


def circulation(jumps: NDArray[np.float64]) -> NDArray[np.float64]:
    gamma = jumps.copy()
    gamma[..., :-1] -= jumps[..., 1:]
    return gamma


def pressure_and_lift(
    jumps: NDArray[np.float64], spacing: float, dt: float
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    past_gamma = np.zeros_like(jumps)
    past_gamma[1:] = np.cumsum(circulation(jumps), axis=0)[:-1]
    pressure = (-2 / spacing) * past_gamma + (-2 * jumps / dt)
    return pressure, -pressure.sum(axis=1) * spacing
