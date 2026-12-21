"""Verify gust kinematics, normalization, and the shared marcher."""

import numpy as np
import pytest

from cuvlm.airfoil import gust_response, indicial_response, normal_velocity_response


@pytest.mark.parametrize("mach", [0.5, 2.0])
@pytest.mark.parametrize("profile", ["sharp_edge", "one_minus_cosine", "minus_sine"])
def test_zero_gust_has_no_response(mach, profile):
    length = None if profile == "sharp_edge" else 1.0
    result = gust_response(mach, 8, 2, profile=profile, length=length, amplitude=0)
    for field in (result.normal_velocity, result.potential_jump, result.pressure_jump, result.lift):
        np.testing.assert_array_equal(field, 0)


@pytest.mark.parametrize("mach", [0.5, 2.0])
def test_sharp_edge_reaches_leading_panels_first(mach):
    result = gust_response(mach, 4, 2, profile="sharp_edge", velocity_ratio=2, amplitude=0.25)
    time_indices, panels = np.nonzero(result.normal_velocity)
    first = [result.time[time_indices[panels == j][0]] for j in range(4)]
    np.testing.assert_array_equal(first, [1.75, 1.25, 0.75, 0.25])
    assert result.lift[0] == 0
    np.testing.assert_array_equal(result.normal_velocity[-1], 0.25)


@pytest.mark.parametrize("profile, expected", [
    ("one_minus_cosine", [0, 0.2, 0.4, 0.2, 0]),
    ("minus_sine", [0, -0.2, 0, 0.2, 0]),
])
def test_discrete_gust_support_phase_and_amplitude(profile, expected):
    result = gust_response(0.5, 2, 1.5, profile=profile, length=1, amplitude=0.4)
    # Leading panel arrival is s=1/4; trailing panel arrival is s=3/4.
    np.testing.assert_allclose(result.normal_velocity[1:6, 1], expected, atol=1e-15)
    np.testing.assert_allclose(result.normal_velocity[3:, 0], expected[:4], atol=1e-15)
    np.testing.assert_array_equal(result.normal_velocity[0], 0)


@pytest.mark.parametrize("mach", [0.5, 2.0])
def test_instantaneous_gust_is_step_but_fast_finite_gust_starts_undisturbed(mach):
    step = indicial_response(mach, 20, 1)
    instant = gust_response(mach, 20, 1, profile="sharp_edge", velocity_ratio=0)
    for actual, expected in (
        (instant.time, step.time), (instant.potential_jump, step.potential_jump),
        (instant.pressure_jump, step.pressure_jump_per_radian), (instant.lift, step.lift_per_radian),
    ):
        np.testing.assert_array_equal(actual, expected)

    fast = gust_response(mach, 20, 1 + step.time_step, profile="sharp_edge", velocity_ratio=0.001)
    assert fast.lift[0] == 0
    np.testing.assert_array_equal(fast.normal_velocity[1:], 1)
    # At finite ratio the first fully forced row is an implicit solve, not
    # the exact-step piston initialization.
    assert fast.lift[1] != step.lift_per_radian[0]
    np.testing.assert_allclose(fast.lift[-1], step.lift_per_radian[-1], atol=0.08, rtol=0)


def test_prescribed_nonuniform_initial_state_obeys_local_piston_relation():
    result = normal_velocity_response(
        2.0, 4, 0, lambda time, centers: (time[:, None] + centers[None, :])
    )
    np.testing.assert_array_equal(result.pressure_jump, -2 * result.normal_velocity)
    np.testing.assert_array_equal(result.lift, [1])


@pytest.mark.parametrize("profile", ["one_minus_cosine", "minus_sine"])
def test_finite_supersonic_gust_returns_to_zero(profile):
    result = gust_response(2, 20, 10, profile=profile, length=5)
    np.testing.assert_array_equal(result.normal_velocity[result.time >= 6], 0)
    np.testing.assert_allclose(result.lift[result.time >= 9], 0, atol=1e-8, rtol=0)


@pytest.mark.parametrize("forcing", [lambda t, x: x, lambda t, x: np.full((t.size, x.size), np.nan)])
def test_prescribed_forcing_rejects_bad_samples(forcing):
    with pytest.raises(ValueError, match="finite samples"):
        normal_velocity_response(0.5, 4, 0.5, forcing)


def test_discrete_gust_does_not_extrapolate_legacy_speed_convention():
    with pytest.raises(ValueError, match="velocity_ratio=1"):
        gust_response(0.5, 4, 1, profile="one_minus_cosine", length=1, velocity_ratio=0.5)
