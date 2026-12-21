"""Regular bound- and free-vortex influence coefficients."""

import numpy as np
from numpy.typing import NDArray


def influence_at_lag(
    offsets: NDArray[np.float64], mach: float, spacing: float, dt: float, lag: float
) -> NDArray[np.float64]:
    midpoint = dt / 2
    age = midpoint + lag
    displacement = offsets + lag + midpoint
    half_panel = spacing / 2
    left = displacement - half_panel
    right = displacement + half_panel

    left_distance = left - age
    right_distance = right - age
    # The retained kernel treats the right edge of the first panel as free.
    right_distance[:, 0] = right[:, 0]
    left_distance = np.where(left_distance == 0, dt / 10, left_distance)
    right_distance = np.where(right_distance == 0, dt / 10, right_distance)

    left_root = np.sqrt((age**2 - mach**2 * left**2).astype(np.complex128))
    right_root = np.sqrt((age**2 - mach**2 * right**2).astype(np.complex128))
    return (-left_root / left_distance / age + right_root / right_distance / age).real / (
        2 * np.pi
    )
