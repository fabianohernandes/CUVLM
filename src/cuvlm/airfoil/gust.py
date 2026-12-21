"""Prescribed sharp-edged and finite-length gusts."""

from math import isfinite
from typing import Literal

import numpy as np
from numpy.typing import NDArray

from .normal_velocity import NormalVelocityResult, normal_velocity_response


def gust_response(
    mach: float,
    panels: int,
    duration: float,
    *,
    profile: Literal["sharp_edge", "one_minus_cosine", "minus_sine"],
    amplitude: float = 1.0,
    velocity_ratio: float = 1.0,
    length: float | None = None,
) -> NormalVelocityResult:
    """Solve a gust that reaches the leading edge at Ut/c = 0.

    ``amplitude`` is the signed reference gust speed divided by freestream
    speed. The peak magnitude for minus-sine is half that scale.
    ``velocity_ratio`` is U/(U+Ug), not (U+Ug)/U. Zero is the instantaneous
    sharp-edge limit. Finite-length profiles are supported only at ratio 1,
    with positive ``length`` equal to 2H/c. Sharp-edge gusts have no length.
    """
    if profile not in ("sharp_edge", "one_minus_cosine", "minus_sine"):
        raise ValueError(f"unknown gust profile: {profile!r}")
    if not isfinite(amplitude):
        raise ValueError("amplitude must be finite")
    if not isfinite(velocity_ratio) or velocity_ratio < 0:
        raise ValueError("velocity_ratio must be finite and nonnegative")

    if profile == "sharp_edge":
        if length is not None:
            raise ValueError("sharp_edge does not take a length")

        def sharp_edge(time: NDArray[np.float64], centers: NDArray[np.float64]) -> NDArray[np.float64]:
            arrival = velocity_ratio * (1 - centers)
            return np.where(time[:, None] >= arrival, amplitude, 0.0)

        return normal_velocity_response(mach, panels, duration, sharp_edge)

    if velocity_ratio != 1:
        raise ValueError("finite-length gusts require velocity_ratio=1")
    if length is None or not isfinite(length) or length <= 0:
        raise ValueError("finite-length gusts require finite positive length")
    gust_length = length

    def finite_gust(time: NDArray[np.float64], centers: NDArray[np.float64]) -> NDArray[np.float64]:
        penetration = time[:, None] - (1 - centers)
        active = (penetration > 0) & (penetration < gust_length)
        samples = np.zeros_like(penetration)
        phase = 2 * np.pi * (penetration[active] / gust_length)
        shape = 1 - np.cos(phase) if profile == "one_minus_cosine" else -np.sin(phase)
        samples[active] = (amplitude / 2) * shape
        return samples

    return normal_velocity_response(mach, panels, duration, finite_gust)
