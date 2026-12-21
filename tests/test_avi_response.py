"""Verify AVI kinematics, signs, pressure and legacy moment integration."""

import numpy as np
import pytest

from cuvlm.airfoil import avi_response


def test_archived_clock_is_not_recentered_for_other_vortex_speeds():
    result = avi_response(2, 8, 0, velocity_ratio=0.8)
    assert result.time[0] == -30
    assert result.response.time[0] == 0
    assert result.vortex_position[0] == 31
    assert result.vortex_position[result.time == -6].item() == 1
    np.testing.assert_array_equal(result.time, result.response.time - 30)


def test_vortex_forcing_is_zero_directly_below_panel_and_reverses_sign():
    result = avi_response(0.5, 4, 1)
    panel = 3  # Leading-edge panel, x/c=0.875; vortex directly below at s_plot=0.125.
    i = np.flatnonzero(result.time == 0.125).item()
    forcing = result.response.normal_velocity
    expected = (0.2 / (2 * np.pi)) * 0.125 / (0.125**2 + 0.25**2)
    np.testing.assert_allclose(forcing[i-1:i+2, panel], [-expected, 0, expected])


def test_launch_forcing_pressure_and_moment_follow_the_legacy_formulas():
    result = avi_response(0.5, 4, -30, core_radius=0.15)
    x = result.response.panel_centers
    distance = 31 - x
    forcing = -0.2 * distance / (2 * np.pi * (distance**2 + 0.25**2 + 0.15**2))
    np.testing.assert_allclose(result.response.normal_velocity[0], forcing)
    np.testing.assert_allclose(result.response.pressure_jump[0], -8 * forcing)
    expected_moment = np.mean(8 * forcing * (1 - x + 1 / 16))
    assert result.pitching_moment_le[0] == pytest.approx(expected_moment)


@pytest.mark.parametrize(("mach", "lift_after", "moment_after"), [
    (0.5, 0.103617998236, 0.038431648543),
    (2.0, 0.062351526629, 0.028240063081),
])
def test_classical_passage_reverses_lift_pressure_and_moment(mach, lift_after, moment_after):
    result = avi_response(mach, 16, 2)
    before = np.flatnonzero(result.time == -1).item()
    after = np.flatnonzero(result.time == 1.5).item()
    assert result.response.lift[before] < 0
    assert result.pitching_moment_le[before] < 0
    assert result.response.lift[after] == pytest.approx(lift_after, abs=1e-10)
    assert result.pitching_moment_le[after] == pytest.approx(moment_after, abs=1e-10)
    assert np.all(result.response.pressure_jump[after] < 0)
    assert np.all(result.response.pressure_jump[before] > 0)


def test_zero_and_reversed_circulation_keep_the_prescribed_trajectory():
    positive = avi_response(2, 4, 1)
    zero = avi_response(2, 4, 1, circulation=0)
    negative = avi_response(2, 4, 1, circulation=-0.2)
    np.testing.assert_array_equal(zero.vortex_position, positive.vortex_position)
    np.testing.assert_array_equal(zero.response.pressure_jump, 0)
    np.testing.assert_array_equal(zero.pitching_moment_le, 0)
    np.testing.assert_allclose(negative.response.lift, -positive.response.lift, atol=1e-14)
    np.testing.assert_allclose(negative.pitching_moment_le, -positive.pitching_moment_le, atol=1e-14)


@pytest.mark.parametrize("parameters", [
    {"velocity_ratio": 0}, {"vertical_offset": 0}, {"core_radius": -0.1},
    {"circulation": float("nan")},
])
def test_rejects_invalid_vortex_parameters(parameters):
    with pytest.raises(ValueError):
        avi_response(0.5, 4, 0, **parameters)
