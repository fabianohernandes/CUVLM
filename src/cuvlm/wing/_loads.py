"""Aerodynamic pressure and load post-processing (Eqs. 3.33-3.42)."""

import numpy as np

from ._geometry import Field, WingLattice


def chord_difference(load: Field) -> Field:
    return np.diff(load, axis=-2, prepend=0)


def pressure_components(loading: Field, dx: float, dt: float) -> tuple[Field, Field]:
    previous_jump = np.cumsum(loading[:-1], axis=0)
    circulatory = np.zeros_like(loading)
    circulatory[1:] = 2 * chord_difference(previous_jump) / dx
    return circulatory, 2 * loading / dt


def integrate_loads(
    circulatory: Field, impulsive: Field, lattice: WingLattice
) -> tuple[Field, Field, Field]:
    weight = 2 * lattice.dx * lattice.dy / lattice.area
    lift = weight * np.sum(circulatory + impulsive, axis=(-2, -1))
    quarter = lattice.dx / 4
    moment = -weight * np.sum(
        circulatory * (lattice.x - quarter) + impulsive * (lattice.x + quarter),
        axis=(-2, -1),
    )
    # Piston startup is uniform across the physical planform.
    moment[0] = -lift[0] * np.mean(lattice.x)
    center = np.full_like(lift, np.nan)
    np.divide(-moment, lift, out=center, where=lift != 0)
    return lift, moment, center
