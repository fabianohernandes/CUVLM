"""Analytical and API verification of the incidence-step solver."""

import numpy as np
import pytest

from cuvlm.airfoil import indicial_response
from cuvlm.airfoil._history import march, singular_velocity
from cuvlm.airfoil._influence import influence_at_lag


@pytest.mark.parametrize("mach", [0.5, 0.8, 2.0])
def test_initial_response_matches_piston_theory(mach):
    result = indicial_response(mach, 8, 0.5)
    np.testing.assert_allclose(result.pressure_jump_per_radian[0], -4 / mach)
    assert result.lift_per_radian[0] == pytest.approx(4 / mach)


def test_mach_two_step_matches_checkpoint_and_ackeret_limit():
    mach = 2.0
    result = indicial_response(mach, 40, 5)
    assert result.lift_per_radian[result.time == 1].item() == pytest.approx(
        2.083937, abs=5e-7, rel=0
    )
    np.testing.assert_allclose(
        result.lift_per_radian[result.time >= 4], 4 / np.sqrt(mach**2 - 1), rtol=0, atol=1e-8
    )


def test_structured_fields_follow_time_and_panel_order():
    result = indicial_response(0.5, 4, 0.30)
    np.testing.assert_array_equal(result.time, [0, 0.125, 0.25])
    np.testing.assert_array_equal(result.panel_centers, [0.125, 0.375, 0.625, 0.875])
    assert result.potential_jump.shape == result.pressure_jump_per_radian.shape == (3, 4)
    assert result.lift_per_radian.shape == (3,)
    np.testing.assert_allclose(
        result.lift_per_radian, -result.pressure_jump_per_radian.mean(axis=1)
    )


def test_zero_duration_returns_initial_state_only():
    result = indicial_response(2.0, 1, 0)
    np.testing.assert_array_equal(result.time, [0])
    np.testing.assert_array_equal(result.lift_per_radian, [2])


@pytest.mark.parametrize(
    ("mach", "panels", "duration"),
    [(0, 8, 1), (float("nan"), 8, 1), (2, 0, 1), (2, True, 1), (2, 8, -1), (2, 8, float("inf"))],
)
def test_invalid_inputs_are_rejected(mach, panels, duration):
    with pytest.raises(ValueError):
        indicial_response(mach, panels, duration)


@pytest.mark.parametrize("mach", [0.5, 2.0])
def test_history_matches_sequential_lag_sum_with_nonuniform_forcing(mach):
    spacing = 0.25
    dt = spacing / (2 if mach < 1 else 1)
    centers = (np.arange(4) + 0.5) * spacing
    forcing = np.sin(np.arange(32).reshape(8, 4))
    offsets = centers[:, None] - centers[None, :]
    matrix = influence_at_lag(offsets, mach, spacing, dt, 0)
    matrix += mach / (2 * dt) * np.eye(4)
    expected = np.empty_like(forcing)
    expected[0] = 2 * dt / mach * forcing[0]
    for step in range(1, forcing.shape[0]):
        rhs = forcing[step] - sum(
            influence_at_lag(offsets, mach, spacing, dt, (step - source) * dt) @ expected[source]
            for source in range(step)
        )
        if mach > 1:
            rhs -= singular_velocity(expected[:step], float(np.sqrt(mach**2 - 1)), spacing)
        expected[step] = np.linalg.solve(matrix, rhs)
    np.testing.assert_allclose(march(centers, mach, spacing, dt, forcing), expected, atol=1e-14)
