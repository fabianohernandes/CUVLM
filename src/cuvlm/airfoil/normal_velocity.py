"""Response to prescribed panel-normal velocity on the solver grid."""

from collections.abc import Callable
from dataclasses import dataclass
from math import isfinite
from operator import index

import numpy as np
from numpy.typing import ArrayLike, NDArray

from ._aerodynamics import pressure_and_lift
from ._history import march


@dataclass(frozen=True)
class NormalVelocityResult:
    """Dimensionless fields ordered by time and then trailing-to-leading panel.

    Time is Ut/c, panel centers are in chord units, and normal velocity is
    divided by freestream speed. Potential and pressure jumps are upper
    minus lower. Lift and pressure are coefficients for the supplied forcing;
    they are not divided by its amplitude.
    """

    time: NDArray[np.float64]
    panel_centers: NDArray[np.float64]
    normal_velocity: NDArray[np.float64]
    potential_jump: NDArray[np.float64]
    pressure_jump: NDArray[np.float64]
    lift: NDArray[np.float64]
    time_step: float


def normal_velocity_response(
    mach: float,
    panels: int,
    duration: float,
    normal_velocity: Callable[[NDArray[np.float64], NDArray[np.float64]], ArrayLike],
) -> NormalVelocityResult:
    """Solve for a prescribed normal velocity divided by freestream speed.

    The callable receives 1D time (Ut/c) and left-positive panel center
    coordinates (x/c, from the trailing edge). It must return a real,
    finite array shaped (time.size, panels). The initial state is
    the local piston response to the first row, with no prior history.
    Mach and panel count must be positive. The nonnegative duration
    rounds to the nearest fixed time step as in the incidence-step solver.
    """
    if not isfinite(mach) or mach <= 0:
        raise ValueError("mach must be finite and positive")
    if isinstance(panels, (bool, np.bool_)):
        raise ValueError("panels must be a positive integer")
    count = index(panels)
    if count <= 0:
        raise ValueError("panels must be a positive integer")
    if not isfinite(duration) or duration < 0:
        raise ValueError("duration must be finite and nonnegative")

    spacing = 1 / count
    dt = 1 / (2 * count) if mach < 1 else spacing
    time = dt * np.arange(round(duration / dt) + 1)
    centers = spacing / 2 + np.arange(count) * spacing
    samples = np.asarray(normal_velocity(time, centers))
    if not np.isrealobj(samples):
        raise ValueError("normal_velocity must be real")
    velocity = np.asarray(samples, dtype=np.float64)
    if velocity.shape != (time.size, count) or not np.isfinite(velocity).all():
        raise ValueError("normal_velocity must return finite samples of shape (time.size, panels)")

    jumps = march(centers, float(mach), spacing, dt, velocity)
    pressure, lift = pressure_and_lift(jumps, spacing, dt)
    if not np.isfinite(pressure).all() or not np.isfinite(lift).all():
        raise FloatingPointError("normal-velocity response contains nonfinite coefficients")
    return NormalVelocityResult(time, centers, velocity, jumps, pressure, lift, dt)
