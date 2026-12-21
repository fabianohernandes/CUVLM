"""Prescribed two-dimensional airfoil--vortex interaction."""

from dataclasses import dataclass
from math import isfinite, pi

import numpy as np
from numpy.typing import NDArray

from .normal_velocity import NormalVelocityResult, normal_velocity_response


_LAUNCH_DISTANCE = 30.0


@dataclass(frozen=True)
class AVIResult:
    """Airfoil response and vortex positions on the archived AVI clock.

    ``time`` is the launch-relative time in ``response.time`` minus 30.
    ``vortex_position`` is x/c measured leftward from the trailing edge.
    ``pitching_moment_le`` is the CUALP leading-edge load moment:
    an upward load aft of the leading edge gives a positive contribution.
    """

    response: NormalVelocityResult
    time: NDArray[np.float64]
    vortex_position: NDArray[np.float64]
    pitching_moment_le: NDArray[np.float64]


def avi_response(
    mach: float,
    panels: int,
    end_time: float,
    *,
    circulation: float = 0.2,
    vertical_offset: float = 0.25,
    velocity_ratio: float = 1.0,
    core_radius: float = 0.0,
) -> AVIResult:
    """Solve the interaction with a vortex launched 30 chords upstream.

    ``end_time`` uses the CUALP output clock, which starts at -30.
    ``circulation`` is signed Gamma/(Uc), with positive values inducing
    negative normal forcing when the vortex is upstream of a panel.
    ``vertical_offset`` is h/c below the chord. ``velocity_ratio`` is
    U divided by the positive vortex convection speed in the airfoil
    frame. ``core_radius`` is Rc/c; zero selects the point vortex.
    The solver uses incompressible Biot--Savart forcing and a compressible
    airfoil response; vortex position, strength and offset are prescribed.
    """
    if not isfinite(end_time) or end_time < -_LAUNCH_DISTANCE:
        raise ValueError("end_time must be finite and at least -30")
    if not isfinite(circulation):
        raise ValueError("circulation must be finite")
    if not isfinite(vertical_offset) or vertical_offset <= 0:
        raise ValueError("vertical_offset must be finite and positive")
    if not isfinite(velocity_ratio) or velocity_ratio <= 0:
        raise ValueError("velocity_ratio must be finite and positive")
    if not isfinite(core_radius) or core_radius < 0:
        raise ValueError("core_radius must be finite and nonnegative")

    def position(time: NDArray[np.float64]) -> NDArray[np.float64]:
        return 1 + _LAUNCH_DISTANCE - time / velocity_ratio

    def forcing(time: NDArray[np.float64], centers: NDArray[np.float64]) -> NDArray[np.float64]:
        separation = position(time)[:, None] - centers
        return -(circulation / (2 * pi)) * separation / (
            separation**2 + vertical_offset**2 + core_radius**2
        )

    response = normal_velocity_response(mach, panels, end_time + _LAUNCH_DISTANCE, forcing)
    spacing = 1 / response.panel_centers.size
    arm = 1 - response.panel_centers
    impulsive = 2 * response.potential_jump / response.time_step
    circulatory = -response.pressure_jump - impulsive
    # CUALP places each pressure contribution a quarter panel from center,
    # on opposite sides.
    moment = spacing * (
        impulsive * (arm + spacing / 4) + circulatory * (arm - spacing / 4)
    ).sum(axis=1)
    return AVIResult(response, response.time - _LAUNCH_DISTANCE, position(response.time), moment)
