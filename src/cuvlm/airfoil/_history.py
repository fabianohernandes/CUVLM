"""Potential-jump time marching and the supersonic singular contribution."""

import numpy as np
from numpy.typing import NDArray

from ._aerodynamics import circulation
from ._influence import influence_at_lag


def singular_velocity(
    past_jumps: NDArray[np.float64], beta: float, spacing: float
) -> NDArray[np.float64]:
    return (beta / (2 * spacing)) * circulation(past_jumps.sum(axis=0))


def march(
    centers: NDArray[np.float64], mach: float, spacing: float, dt: float,
    normal_velocity: NDArray[np.float64],
) -> NDArray[np.float64]:
    panels = centers.size
    steps = normal_velocity.shape[0] - 1
    jumps = np.empty_like(normal_velocity)
    jumps[0] = (2 * dt / mach) * normal_velocity[0]
    if steps == 0:
        return jumps

    offsets = centers[:, None] - centers[None, :]
    matrix = influence_at_lag(offsets, mach, spacing, dt, 0.0)
    matrix[np.diag_indices(panels)] += 1 / (2 * (1 / mach) * dt)
    inverse = np.linalg.inv(matrix)
    kernels = np.empty((steps, panels, panels))
    for lag in range(1, steps + 1):
        kernels[lag - 1] = influence_at_lag(offsets, mach, spacing, dt, lag * dt)
    beta = float(np.sqrt(mach * mach - 1)) if mach > 1 else None
    for step in range(1, steps + 1):
        regular = np.einsum(
            # The direct contraction avoids packing the lag and source axes
            # into a matrix at every step.
            "tij,tj->i", kernels[:step], jumps[step - 1 :: -1], optimize=False
        )
        rhs = normal_velocity[step] - regular
        if beta is not None:
            rhs -= singular_velocity(jumps[:step], beta, spacing)
        jumps[step] = inverse @ rhs
    return jumps
