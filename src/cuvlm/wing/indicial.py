"""Public interface for the Miranda-Soviero subsonic wing indicial response."""

from dataclasses import dataclass
from math import isclose, isfinite
from operator import index

import numpy as np
from scipy.linalg import solve

from ._geometry import Field, WingLattice, build_lattice
from ._influence import steady_influence
from ._loads import chord_difference, integrate_loads, pressure_components
from ._march import march

_DENSE_BUDGET = 512 * 1024**2
_ASSEMBLY_RESERVE = 12  # Allow for simultaneous matrix-sized working arrays.


@dataclass(frozen=True)
class WingIndicialResult:
    """Dimensionless response to a unit incidence step.

    Time is in Ut/c; x is downstream from the root leading edge and z
    is positive downward. Local panel fields have shape
    (time, chordwise panels, panels per semispan); the opposite semispan
    is their mirror. Pressure is lower minus upper, per radian.
    Pitching moment is nose-up positive about the root leading edge,
    normalized by full-wing area, chord, and freestream dynamic pressure,
    per radian. Center of pressure is in root chords, NaN at zero lift.
    The steady fields are calculated separately, not extrapolated.
    """

    time: Field
    time_step: float
    lattice: WingLattice
    pressure_jump_per_radian: Field
    lift_per_radian: Field
    pitching_moment_per_radian: Field
    center_of_pressure_over_chord: Field
    steady_pressure_jump_per_radian: Field
    steady_lift_per_radian: float


def _panels(value: int, name: str) -> int:
    if isinstance(value, (bool, np.bool_)):
        raise ValueError(f"{name} must be a positive integer")
    try:
        count = index(value)
    except TypeError as exc:
        raise ValueError(f"{name} must be a positive integer") from exc
    if count < 1:
        raise ValueError(f"{name} must be a positive integer")
    return count


def indicial_response(
    mach: float,
    aspect_ratio: float,
    sweep_deg: float,
    chordwise_panels: int,
    semispan_panels: int,
    duration: float,
    *,
    time_step: float | None = None,
) -> WingIndicialResult:
    """Solve the small-incidence step of a symmetric planar untapered wing.

    Args:
        mach: Finite subsonic freestream Mach number (0 < Mach < 1).
        aspect_ratio: Full-span squared divided by full-wing area (> 0).
        sweep_deg: Leading-edge sweep in degrees, positive aft (0 <= sweep < 90).
        chordwise_panels: Positive integer number of chordwise panels.
        semispan_panels: Positive integer number of panels per semispan.
        duration: Nonnegative final time Ut/c on the supported time grid.
        time_step: Optional confirmation of the original step, 1/chordwise_panels.
            Other steps are not supported.

    The oldest and newest impulses are evaluated at midpoint ages. The
    estimated dense coefficient storage, including an assembly allowance,
    is limited to 512 MiB; this is not a process memory cap. Local pressures
    and post-startup pitching moments have not been independently validated.
    """
    if not isfinite(mach) or not 0 < mach < 1:
        raise ValueError("mach must satisfy 0 < mach < 1")
    if not isfinite(aspect_ratio) or aspect_ratio <= 0:
        raise ValueError("aspect_ratio must be finite and positive")
    if not isfinite(sweep_deg) or not 0 <= sweep_deg < 90:
        raise ValueError("sweep_deg must satisfy 0 <= sweep_deg < 90")
    nx = _panels(chordwise_panels, "chordwise_panels")
    ny = _panels(semispan_panels, "semispan_panels")
    matrix_bytes = np.dtype(float).itemsize * (nx * ny) ** 2
    if matrix_bytes * (_ASSEMBLY_RESERVE + 1) > _DENSE_BUDGET:
        raise ValueError("dense wing coefficient storage exceeds 512 MiB; reduce the grid")
    dt = 1 / nx
    if time_step is not None and not isclose(time_step, dt, rel_tol=1e-12):
        raise ValueError("time_step must equal 1/chordwise_panels")
    if not isfinite(duration) or duration < 0:
        raise ValueError("duration must be finite and nonnegative")
    intervals = duration / dt
    if not isfinite(intervals):
        raise ValueError("dense wing coefficient storage exceeds 512 MiB; reduce the grid or duration")
    steps = round(intervals)
    if not isclose(intervals, steps, rel_tol=0, abs_tol=1e-9):
        raise ValueError("duration must be an integer multiple of time_step")
    if (steps + 1 + _ASSEMBLY_RESERVE) * matrix_bytes > _DENSE_BUDGET:
        raise ValueError("dense wing coefficient storage exceeds 512 MiB; reduce the grid or duration")
    lattice = build_lattice(aspect_ratio, sweep_deg, nx, ny)
    loading = march(lattice, mach, dt, steps + 1)
    circulatory, impulsive = pressure_components(loading, lattice.dx, dt)
    lift, moment, center = integrate_loads(circulatory, impulsive, lattice)
    steady_jump = solve(steady_influence(lattice, mach), np.ones(lattice.x.size)).reshape(lattice.x.shape)
    steady_pressure = 2 * chord_difference(steady_jump) / lattice.dx
    return WingIndicialResult(
        np.arange(steps + 1) * dt, dt, lattice, circulatory + impulsive, lift,
        moment, center, steady_pressure, float(np.mean(steady_pressure)),
    )
