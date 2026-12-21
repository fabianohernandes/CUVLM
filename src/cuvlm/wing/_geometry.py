"""Symmetry-reduced constant-chord geometry (Miranda, Fig. 3.13)."""

from dataclasses import dataclass
from math import radians, tan

import numpy as np
from numpy.typing import NDArray

Field = NDArray[np.float64]


@dataclass(frozen=True)
class WingLattice:
    """Positive-semispan geometry, with coordinates in root chords.

    Panel arrays have shape (chordwise panels, panels per semispan).
    The other semispan is obtained by reflecting y. The full-wing area
    in chord squared is the aspect ratio.
    """

    x: Field
    y: Field
    dx: float
    dy: float
    area: float


def build_lattice(aspect_ratio: float, sweep_deg: float, nx: int, ny: int) -> WingLattice:
    dx, dy = 1 / nx, aspect_ratio / (2 * ny)
    span_centers = (np.arange(ny) + 0.5) * dy
    x = (np.arange(nx)[:, None] + 0.5) * dx + span_centers * tan(radians(sweep_deg))
    y = np.broadcast_to(span_centers, x.shape)
    return WingLattice(x, y, dx, dy, aspect_ratio)
