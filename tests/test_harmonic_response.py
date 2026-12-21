"""Verify heave kinematics, startup and the guarded periodic lift fit."""

from dataclasses import replace
from math import pi

import numpy as np
import pytest

from cuvlm.airfoil import harmonic_response


@pytest.mark.parametrize("mach", [0.8, 2.0])
def test_thesis_motion_is_uniform_and_starts_with_piston_lift(mach):
    result = harmonic_response(mach, 8, 1, reduced_frequency=0.3, heave_amplitude=0.5)
    time = result.response.time
    expected = 0.3 * np.cos(0.6 * time)
    np.testing.assert_array_equal(result.response.normal_velocity, np.tile(expected[:, None], (1, 8)))
    np.testing.assert_array_equal(result.displacement, 0.5 * np.sin(0.6 * time))
    assert result.response.lift[0] == pytest.approx(1.2 / mach)
    with pytest.raises(ValueError, match="two complete cycles"):
        result.periodic_lift()


def test_periodic_fit_measures_lag_relative_to_velocity_and_rejects_drift():
    phase = 0.4
    frequency = pi / 2
    result = harmonic_response(
        2, 8, 12, reduced_frequency=frequency / 2, heave_amplitude=0.2, phase=phase
    )
    time = result.response.time
    expected = 0.2 + 1.7 * np.cos(frequency * time + phase - 0.45)
    synthetic = replace(result, response=replace(result.response, lift=expected))
    periodic = synthetic.periodic_lift(rtol=0, atol=1e-12)
    assert periodic.amplitude == pytest.approx(1.7)
    assert periodic.phase_lag == pytest.approx(0.45)
    assert periodic.mean == pytest.approx(0.2)
    assert result.response.lift[0] == pytest.approx(2 * 0.2 * frequency * np.cos(phase))
    with pytest.raises(ValueError, match="not periodic"):
        replace(synthetic, response=replace(result.response, lift=expected + 0.1 * time)).periodic_lift()


@pytest.mark.parametrize("mach", [0.8, 2.0])
def test_harmonic_lift_is_periodic_after_startup(mach):
    result = harmonic_response(mach, 16, 42, reduced_frequency=0.3, heave_amplitude=0.5)
    fit = result.periodic_lift(rtol=0.005)
    assert fit.cycle_max_difference < fit.cycle_tolerance
    assert fit.amplitude > 0
    assert abs(fit.mean) < 0.002


def test_zero_heave_has_zero_load_and_no_phase():
    result = harmonic_response(2, 4, 8, reduced_frequency=1, heave_amplitude=0)
    np.testing.assert_array_equal(result.response.pressure_jump, 0)
    assert result.periodic_lift().phase_lag is None
