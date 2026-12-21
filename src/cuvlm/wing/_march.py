"""Midpoint tangency and causal wake history for a unit incidence step."""

import numpy as np
from scipy.linalg import lu_factor, lu_solve

from ._geometry import Field, WingLattice
from ._influence import influence


def march(lattice: WingLattice, mach: float, dt: float, samples: int) -> Field:
    count = lattice.x.size
    piston = mach / (2 * dt)
    loading = np.empty((samples, count))
    loading[0] = 1 / piston
    if samples == 1:
        return loading.reshape((-1, *lattice.x.shape))
    kernels = np.empty((samples, count, count))
    for lag in range(samples):
        kernels[lag] = influence(lattice, (lag + 0.5) * dt, mach)
    current = kernels[0].copy()
    current.flat[::count + 1] += piston
    factor = lu_factor(current)
    for step in range(1, samples):
        rhs = np.ones(count)
        for lag in range(1, step + 1):
            rhs -= kernels[lag] @ loading[step - lag]
        loading[step] = lu_solve(factor, rhs)
    return loading.reshape((-1, *lattice.x.shape))
