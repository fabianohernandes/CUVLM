"""Public interface for a sudden small change of angle of attack."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from .normal_velocity import normal_velocity_response


@dataclass(frozen=True)
class IndicialResult:
    """Dimensionless response to a unit incidence step.

    Time is measured in convected chords (Ut/c). Panel centers are measured
    from the trailing edge toward the leading edge, along the left-positive
    chord. Potential and pressure jumps are upper minus lower. Panel fields
    have shape (number of time samples, number of panels); lift has one value
    per time sample. Pressure and lift coefficients are per radian.
    """

    time: NDArray[np.float64]
    panel_centers: NDArray[np.float64]
    potential_jump: NDArray[np.float64]
    pressure_jump_per_radian: NDArray[np.float64]
    lift_per_radian: NDArray[np.float64]
    time_step: float


def indicial_response(mach: float, panels: int, duration: float) -> IndicialResult:
    """Solve the 2D thin-airfoil incidence-step response on a uniform grid.

    Args:
        mach: Finite positive freestream Mach number. At exactly 1 the
            historical time step is retained, without sonic verification.
        panels: Positive integer number of chordwise panels.
        duration: Finite nonnegative end time in Ut/c, rounded to the nearest
            time step (ties to even). The initial piston response is included
            even if the request rounds to zero.

    Time spacing is 1/(2*panels) below Mach 1 and 1/panels otherwise.
    The implementation assumes unit chord and speed and linearized flow.
    """
    response = normal_velocity_response(
        mach, panels, duration, lambda time, centers: np.ones((time.size, centers.size))
    )
    return IndicialResult(
        response.time, response.panel_centers, response.potential_jump,
        response.pressure_jump, response.lift, response.time_step,
    )
