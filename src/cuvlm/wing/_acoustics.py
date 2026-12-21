"""Subsonic intersections with the translating acoustic disk."""

import numpy as np
from numpy.typing import ArrayLike, NDArray

from ._geometry import Field


def arrival(x: ArrayLike, y: ArrayLike, mach: float) -> Field:
    """Positive root of Eq. (3.15) in units c=U=1."""
    h, dy = np.broadcast_arrays(np.asarray(x, dtype=float), np.asarray(y, dtype=float))
    beta_sq = (1 - mach) * (1 + mach)
    radial = np.hypot(h, np.sqrt(beta_sq) * dy)
    denominator = radial + mach * h
    downstream = np.zeros_like(radial)
    np.divide(mach * (h * h + dy * dy), denominator, out=downstream, where=(h >= 0) & (denominator > 0))
    return np.where(h >= 0, downstream, mach * (radial - mach * h) / beta_sq)


def clip_segment(
    cross_offset: Field, projection: Field, lower: Field, upper: Field, age: float, mach: float
) -> tuple[Field, Field, NDArray[np.bool_]]:
    radius = age / mach
    reach = np.sqrt(np.maximum(0, (radius - np.abs(cross_offset)) * (radius + np.abs(cross_offset))))
    lo = np.maximum(lower, projection - reach)
    hi = np.minimum(upper, projection + reach)
    return lo, hi, hi > lo
