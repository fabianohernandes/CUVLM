import os
from pathlib import Path

import numpy as np
import pytest
from scipy.integrate import quad

from cuvlm.wing import indicial_response
from cuvlm.wing._acoustics import arrival
from cuvlm.wing._geometry import build_lattice
from cuvlm.wing import _influence
from cuvlm.wing._influence import _lateral, _transverse, influence
from cuvlm.wing._march import march


@pytest.mark.parametrize("mach,sweep", [(0.5, 0), (0.8, 30)])
def test_piston_startup_and_pressure_integral(mach, sweep):
    wing = indicial_response(mach, 6, sweep, 4, 3, 0.75)
    np.testing.assert_allclose(wing.pressure_jump_per_radian[0], 4 / mach)
    assert wing.lift_per_radian[0] == pytest.approx(4 / mach)
    centroid = 0.5 + 6 / 4 * np.tan(np.deg2rad(sweep))
    assert wing.pitching_moment_per_radian[0] == pytest.approx(-4 / mach * centroid)
    assert wing.center_of_pressure_over_chord[0] == pytest.approx(centroid)
    darea = wing.lattice.dx * wing.lattice.dy
    weighted_pressure = 2 * np.sum(wing.pressure_jump_per_radian * darea, axis=(1, 2)) / 6
    np.testing.assert_allclose(weighted_pressure, wing.lift_per_radian)
    np.testing.assert_allclose(
        -wing.lift_per_radian * wing.center_of_pressure_over_chord, wing.pitching_moment_per_radian
    )


def test_acoustic_root_and_interior_only_arrival():
    mach = 0.6
    h, dy = np.array([-2.0, 0.0, 2.0]), np.array([0.0, 0.7, 0.0])
    age = arrival(h, dy, mach)
    np.testing.assert_allclose(np.hypot(h - age, dy), age / mach)
    assert age[0] == pytest.approx(2 / (1 / mach - 1))
    assert age[2] == pytest.approx(2 / (1 / mach + 1))
    transverse = [np.array([v]) for v in (1.0, 0.0, -2.0, 2.0)]
    assert _transverse(*transverse, 0.1, mach, free=False)[0] == 0
    assert arrival(1, 2, mach) > 0.5
    assert _transverse(*transverse, 0.5, mach, free=False)[0] < 0
    np.testing.assert_allclose(
        _transverse(*transverse, 2, mach, free=False),
        _transverse(*transverse, 3, mach, free=False),
    )


def test_extended_wake_side_matches_quadrature_at_parent_age():
    mach, age, target, offset = 0.6, 0.8, 2.0, 0.5
    front, original_rear = 0.2, 1.0
    reach = np.sqrt((age / mach)**2 - offset**2)
    lower = max(front, target - age - reach)
    upper = min(original_rear + age, target - age + reach)
    assert lower < original_rear < upper
    beta_sq = 1 - mach**2

    def integrand(source):
        h = target - source
        radial = np.hypot(h, np.sqrt(beta_sq) * offset)
        shifted = (h - mach * radial) / beta_sq
        slope = (1 - mach * h / radial) / beta_sq
        return offset * slope / (4 * np.pi * np.hypot(shifted, offset)**3)

    bound = quad(integrand, lower, original_rear)[0]
    extension = quad(integrand, original_rear, upper)[0]
    assert extension > 0
    args = [np.array([value]) for value in (target, offset, front, original_rear + age)]
    assert _lateral(*args, age, mach).item() == pytest.approx(bound + extension, abs=1e-14)
    assert _lateral(args[0], -args[1], *args[2:], age, mach).item() == pytest.approx(-bound - extension)


@pytest.mark.parametrize("sweep", [0, 30])
def test_row_blocks_preserve_all_pair_coefficients(monkeypatch, sweep):
    lattice = build_lattice(6, sweep, 4, 3)
    # Force multiple blocks, including the short final block.
    with monkeypatch.context() as patch:
        patch.setattr(_influence, "_INTERACTIONS_PER_BLOCK", 5 * lattice.x.size)
        blocked = influence(lattice, 0.375, 0.8)
    np.testing.assert_array_equal(blocked, influence(lattice, 0.375, 0.8))


def test_shared_root_edge_cancels_under_symmetry():
    # One panel per semispan is equivalent to one full-span panel:
    # the centerline is an artificial internal edge.
    half = build_lattice(6, 0, 1, 1)
    target_x, target_y = half.x.ravel(), half.y.ravel()
    low, high = np.array([-3.0]), np.array([3.0])
    front, rear = np.array([0.0]), np.array([1.0])
    for age in (0.5, 1.5, 2.5):
        explicit = (
            -_transverse(target_x, target_y, low, high, age, 0.5, free=False)
            + _transverse(target_x - rear, target_y, low, high, age, 0.5, free=True)
            + _lateral(target_x, target_y - low, front, rear + age, age, 0.5)
            - _lateral(target_x, target_y - high, front, rear + age, age, 0.5)
        )
        assert influence(half, age, 0.5)[0, 0] == pytest.approx(explicit[0])
    # Use the steady Biot-Savart expression for a single full-span
    # horseshoe at the actual semispan control point, after PG stretching.
    x = half.x.item() / np.sqrt(1 - 0.5**2)
    distances = 3 + half.y.item(), 3 - half.y.item()
    velocity = sum(
        d / (x * np.hypot(x, d)) + (1 + x / np.hypot(x, d)) / d for d in distances
    ) / (4 * np.pi)
    wing = indicial_response(0.5, 6, 0, 1, 1, 0)
    assert wing.steady_lift_per_radian == pytest.approx(2 / velocity)


def test_dimensional_sign_of_midpoint_balance():
    mach = 0.5
    lattice = build_lattice(6, 20, 3, 3)
    q = -march(lattice, mach, lattice.dx, 4).reshape(4, -1)
    for step in range(1, 4):
        sum_of_velocities = sum(
            influence(lattice, (step - previous + 0.5) * lattice.dx, mach) @ q[previous]
            for previous in range(step + 1)
        )
        np.testing.assert_allclose(-mach * q[step] / (2 * lattice.dx), 1 + sum_of_velocities)


def test_independent_span_refinement_and_transient_endpoint():
    coarse = indicial_response(0.5, 6, 0, 8, 4, 3)
    fine = indicial_response(0.5, 6, 0, 8, 8, 3, time_step=0.125)
    np.testing.assert_array_equal(coarse.time, fine.time)
    assert fine.lift_per_radian[-1] < coarse.lift_per_radian[-1]
    assert fine.lift_per_radian[-1] < fine.steady_lift_per_radian
    longer = indicial_response(0.5, 6, 0, 8, 8, 10)
    assert longer.lift_per_radian[-1] == pytest.approx(4.76053977, abs=1e-7)
    assert longer.steady_lift_per_radian == pytest.approx(fine.steady_lift_per_radian)
    assert abs(longer.lift_per_radian[-1] - fine.steady_lift_per_radian) < abs(
        fine.lift_per_radian[-1] - fine.steady_lift_per_radian
    )


@pytest.mark.parametrize(
    "args, options, message",
    [
        ((1, 6, 0, 4, 3, 1), {}, "mach"),
        ((0.5, 0, 0, 4, 3, 1), {}, "aspect_ratio"),
        ((0.5, 6, 90, 4, 3, 1), {}, "sweep_deg"),
        ((0.5, 6, 0, 4.5, 3, 1), {}, "chordwise_panels"),
        ((0.5, 6, 0, 4, True, 1), {}, "semispan_panels"),
        ((0.5, 6, 0, 4, 3, 0.1), {}, "integer multiple"),
        ((0.5, 6, 0, 4, 3, 1), {"time_step": 0.5}, "time_step"),
        ((0.5, 6, 0, 25, 25, 10), {}, "512 MiB"),
    ],
)
def test_reject_unsupported_configuration(args, options, message):
    with pytest.raises(ValueError, match=message):
        indicial_response(*args, **options)


@pytest.mark.parametrize("name,args", [
    ("original-a", (0.5, 6, 0, 25, 25, 3)),
    ("grid-10x10", (0.5, 6, 0, 10, 10, 3)),
    ("sweep-30", (0.8, 6, 30, 8, 8, 10)),
])
def test_private_standalone_regression(name, args):
    directory = os.environ.get("CUVLM_WING_REGRESSION_DIR")
    if not directory:
        pytest.skip("Set CUVLM_WING_REGRESSION_DIR to the private Milestone 10 results directory")
    wing = indicial_response(*args)
    with np.load(Path(directory) / name / "response.npz") as reference:
        np.testing.assert_array_equal(wing.time, reference["s"])
        np.testing.assert_allclose(wing.lift_per_radian, reference["cl_alpha"], atol=5e-7, rtol=0)
        np.testing.assert_allclose(wing.pressure_jump_per_radian, reference["cp_alpha"], atol=5e-6, rtol=0)
        np.testing.assert_allclose(wing.center_of_pressure_over_chord, reference["xcp_over_c"], atol=5e-8, rtol=0)
        np.testing.assert_allclose(wing.steady_pressure_jump_per_radian, reference["steady_cp_alpha"], atol=5e-10, rtol=0)
