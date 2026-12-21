"""Uniform harmonic translation of a thin airfoil at zero incidence."""

from dataclasses import dataclass
from math import ceil, hypot, isfinite, pi

import numpy as np
from numpy.typing import NDArray

from .normal_velocity import NormalVelocityResult, normal_velocity_response


@dataclass(frozen=True)
class PeriodicLift:
    """Fundamental lift amplitude, mean and signed lag in radians."""

    amplitude: float
    phase_lag: float | None
    mean: float
    cycle_max_difference: float
    cycle_tolerance: float
    window: tuple[float, float]


@dataclass(frozen=True)
class HarmonicResult:
    """Computed motion and aerodynamic response on the convected-time grid."""

    response: NormalVelocityResult
    displacement: NDArray[np.float64]
    reduced_frequency: float
    phase: float

    def periodic_lift(self, *, rtol: float = 0.01, atol: float = 1e-8) -> PeriodicLift:
        """Fit the last lift cycle only if it matches the preceding cycle.

        Compare both complete cycles at equal phases, using linear
        interpolation. The maximum difference must not exceed ``atol``
        plus ``rtol`` times the maximum absolute lift on either cycle.
        The lag is relative to prescribed normal velocity, not displacement;
        positive lag means lift peaks later, modulo one cycle.
        """
        if not (isfinite(rtol) and isfinite(atol)) or min(rtol, atol) < 0:
            raise ValueError("periodic tolerances must be finite and nonnegative")
        time = self.response.time
        lift = self.response.lift
        period = pi / self.reduced_frequency
        end = float(time[-1])
        if end < 2 * period:
            raise ValueError("periodic lift requires at least two complete cycles")
        if period < 8 * self.response.time_step:
            raise ValueError("periodic lift requires at least eight solver steps per cycle")

        start = end - period
        offsets = np.linspace(0, period, ceil(period / self.response.time_step) + 1)
        current = np.interp(start + offsets, time, lift)
        previous = np.interp(end - 2 * period + offsets, time, lift)
        difference = float(np.max(np.abs(current - previous)))
        tolerance = atol + rtol * max(float(np.max(np.abs(current))), float(np.max(np.abs(previous))))
        if difference > tolerance:
            raise ValueError(
                f"lift is not periodic to tolerance: cycle difference {difference:.6g} > {tolerance:.6g}"
            )

        # Exclude the repeated endpoint to weight each phase equally.
        angle = 2 * self.reduced_frequency * (start + offsets[:-1]) + self.phase
        basis = np.column_stack((np.ones_like(angle), np.cos(angle), np.sin(angle)))
        mean, cosine, sine = np.linalg.lstsq(basis, current[:-1], rcond=None)[0]
        amplitude = hypot(cosine, sine)
        lag = float(np.arctan2(sine, cosine)) if amplitude > 0 else None
        return PeriodicLift(amplitude, lag, float(mean), difference, tolerance, (start, end))


def harmonic_response(
    mach: float,
    panels: int,
    duration: float,
    *,
    reduced_frequency: float,
    heave_amplitude: float,
    phase: float = 0.0,
) -> HarmonicResult:
    """Solve an abruptly started harmonic translation with no pitching.

    ``reduced_frequency`` is ωc/(2U), ``heave_amplitude`` is nonnegative
    h0/c, and ``phase`` is the initial displacement phase in radians.
    In the positive-motion convention of the thesis piston response,
    h/c = (h0/c) sin(2kr Ut/c + phase). The derivative with respect to
    Ut/c supplies uniform prescribed normal velocity divided by U.
    """
    if not isfinite(reduced_frequency) or reduced_frequency <= 0:
        raise ValueError("reduced_frequency must be finite and positive")
    if not isfinite(heave_amplitude) or heave_amplitude < 0:
        raise ValueError("heave_amplitude must be finite and nonnegative")
    if not isfinite(phase):
        raise ValueError("phase must be finite")
    frequency = 2 * reduced_frequency

    def velocity(time: NDArray[np.float64], centers: NDArray[np.float64]) -> NDArray[np.float64]:
        forcing = (frequency * heave_amplitude) * np.cos(frequency * time + phase)
        return np.broadcast_to(forcing[:, None], (time.size, centers.size))

    response = normal_velocity_response(mach, panels, duration, velocity)
    displacement = heave_amplitude * np.sin(frequency * response.time + phase)
    return HarmonicResult(response, displacement, reduced_frequency, phase)
