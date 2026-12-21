"""Causally clipped subsonic perimeter-filament influence (Eqs. 3.23-3.29)."""

import numpy as np

from ._acoustics import arrival, clip_segment
from ._geometry import Field, WingLattice

_FOUR_PI = 4 * np.pi
_INTERACTIONS_PER_BLOCK = 32_768


def _transverse(h: Field, y: Field, a: Field, b: Field, age: float, mach: float, *, free: bool) -> Field:
    lo, hi, active = clip_segment(h - age, y, a, b, age, mach)
    if not np.any(active):
        return np.zeros_like(lo)
    # Evaluate only reached, positive-length segments.
    h, dy1, dy2 = np.broadcast_to(h, lo.shape)[active], (y - lo)[active], (hi - y)[active]
    separation = h - age if free else h
    axis = separation == 0
    if np.any(axis & (dy1 >= 0) & (dy2 >= 0)):
        raise ValueError("collocation intersects an active transverse filament")
    x1 = separation if free else h - arrival(h, dy1, mach)
    x2 = separation if free else h - arrival(h, dy2, mach)
    velocity = np.empty_like(h)
    off_axis = ~axis
    velocity[off_axis] = -(
        dy1[off_axis] / np.hypot(x1[off_axis], dy1[off_axis])
        + dy2[off_axis] / np.hypot(x2[off_axis], dy2[off_axis])
    ) / (_FOUR_PI * separation[off_axis])
    # Along the extension, use the fixed-edge derivative of the cosine sum.
    velocity[axis] = 0 if free else -mach * (1 / dy1[axis] + 1 / dy2[axis]) / _FOUR_PI
    result = np.zeros_like(lo)
    result[active] = velocity
    return result


def _lateral(x: Field, dy: Field, a: Field, b: Field, age: float, mach: float) -> Field:
    lo, hi, active = clip_segment(dy, x - age, a, b, age, mach)
    result = np.zeros_like(lo)
    if not np.any(active):
        return result
    offset = np.broadcast_to(dy, lo.shape)[active]
    if np.any(offset == 0):
        raise ValueError("collocation is aligned with an active side filament")
    h1, h2 = (x - lo)[active], (x - hi)[active]
    u = h1 - arrival(h1, offset, mach)
    v = h2 - arrival(h2, offset, mach)
    result[active] = (u / np.hypot(u, offset) - v / np.hypot(v, offset)) / (_FOUR_PI * offset)
    return result


def influence(lattice: WingLattice, age: float, mach: float) -> Field:
    """Direct plus reflected ring velocities in the loading convention."""
    x, y = lattice.x.ravel(), lattice.y.ravel()
    front, rear = x - lattice.dx / 2, x + lattice.dx / 2
    fixed_count = front.size - lattice.x.shape[1]
    shed = slice(fixed_count, None)
    extended = rear.copy()
    extended[shed] += age
    induced = np.zeros((x.size, x.size))
    rows = max(1, _INTERACTIONS_PER_BLOCK // x.size)
    for source_y in (y, -y):
        low, high = source_y - lattice.dy / 2, source_y + lattice.dy / 2
        # Bound the vectorized scratch arrays without changing any pair's
        # edge summation order or the dense lag table used by the march.
        for start in range(0, x.size, rows):
            block = slice(start, start + rows)
            xp, yp = x[block, None], y[block, None]
            velocity = induced[block]
            velocity -= _transverse(xp - front, yp, low, high, age, mach, free=False)
            velocity[:, :fixed_count] += _transverse(
                xp - rear[:fixed_count], yp, low[:fixed_count], high[:fixed_count], age, mach, free=False
            )
            velocity[:, shed] += _transverse(xp - rear[shed], yp, low[shed], high[shed], age, mach, free=True)
            velocity += _lateral(xp, yp - low, front, extended, age, mach)
            velocity -= _lateral(xp, yp - high, front, extended, age, mach)
    return induced


def steady_influence(lattice: WingLattice, mach: float) -> Field:
    """Infinite-wake horseshoes in Prandtl-Glauert stretched coordinates."""
    beta = np.sqrt((1 - mach) * (1 + mach))
    xp, yp = lattice.x.reshape(-1, 1) / beta, lattice.y.reshape(-1, 1)
    # A ring of constant panel potential is a front horseshoe minus a
    # rear horseshoe (unless the rear edge sheds into the wake).
    def horseshoe(edge: Field, low: Field, high: Field) -> Field:
        h = xp - edge
        lo, hi = yp - low, high - yp
        rlo, rhi = np.hypot(h, lo), np.hypot(h, hi)
        transverse = np.zeros_like(h)
        np.divide(lo / rlo + hi / rhi, h, out=transverse, where=h != 0)
        if np.any((h == 0) & (lo >= 0) & (hi >= 0)):
            raise ValueError("collocation intersects a steady transverse filament")
        return (transverse + (1 + h / rlo) / lo + (1 + h / rhi) / hi) / _FOUR_PI

    front = (lattice.x.ravel() - lattice.dx / 2) / beta
    rear = (lattice.x.ravel() + lattice.dx / 2) / beta
    fixed_count = front.size - lattice.x.shape[1]
    steady = np.zeros((front.size, front.size))
    for y in (lattice.y.ravel(), -lattice.y.ravel()):
        low, high = y - lattice.dy / 2, y + lattice.dy / 2
        steady += horseshoe(front, low, high)
        steady[:, :fixed_count] -= horseshoe(rear[:fixed_count], low[:fixed_count], high[:fixed_count])
    return steady
