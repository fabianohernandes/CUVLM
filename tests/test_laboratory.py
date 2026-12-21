"""Exercise the local Streamlit app when the optional app extra is installed."""

import base64
import csv
import io
import json
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("plotly")
testing = pytest.importorskip("streamlit.testing.v1")
plotly = pytest.importorskip("plotly.io")

APP = Path(__file__).resolve().parents[1] / "app" / "laboratory.py"


def laboratory_app():
    # AppTest must allow the worker watchdog and the subsequent chart render.
    return testing.AppTest.from_file(str(APP), default_timeout=20).run()


@pytest.mark.parametrize(("case", "extra_label"), [
    ("Incidence step", None),
    ("Sharp-edged gust", "Velocity ratio U/(U+Ug)"),
    ("One-minus-cosine gust", "Positive gust length 2H/c"),
    ("Minus-sine gust", "Positive gust length 2H/c"),
    ("Harmonic heave", "Positive reduced frequency"),
    ("Airfoil-vortex interaction", "Positive distance below chord h/c"),
])
def test_reference_runs_only_on_submit(case, extra_label):
    app = laboratory_app()
    app.selectbox[0].select(case).run()
    app.selectbox[1].select(app.selectbox[1].options[1]).run()
    assert "run" not in app.session_state
    labels = [widget.label for widget in app.number_input]
    if extra_label:
        assert extra_label in labels
    else:
        assert len(labels) == 3

    app.button[0].click().run()
    assert not app.exception
    assert not app.error
    run = app.session_state["run"]
    assert run["case"] == case
    assert run["fields"][next(iter(run["fields"]))].shape == (len(run["time"]), run["parameters"]["panels"])
    assert ("pitching_moment_le" in run["history"]) == (case == "Airfoil-vortex interaction")
    assert len(app.get("plotly_chart")) == (4 if case == "Airfoil-vortex interaction" else 3)
    if case == "Airfoil-vortex interaction":
        assert run["time"][0] == -30
        assert run["time"][app.slider[0].value] == 0

    app.slider[0].set_value(1).run()
    assert not app.exception
    assert app.session_state["run"]["runtime_seconds"] == run["runtime_seconds"]
    assert any("Selected" in caption.value for caption in app.caption)


@pytest.mark.parametrize(("case", "mach", "panels", "message"), [
    ("Incidence step", 1., 16, "excludes near-sonic flow"),
    ("Airfoil-vortex interaction", .5, 96, "exceeds the local budget"),
])
def test_blocked_runs_do_not_populate_results(case, mach, panels, message):
    app = laboratory_app()
    app.selectbox[0].select(case).run()
    app.number_input[0].set_value(mach)
    app.number_input[1].set_value(panels)
    app.button[0].click().run()
    assert not app.exception
    assert message in app.error[0].value
    assert "run" not in app.session_state


def test_exports_include_submitted_parameters_and_panel_data():
    app = laboratory_app()
    app.number_input[1].set_value(4)
    app.number_input[2].set_value(.25)
    app.button[0].click().run()
    app.button[1].click().run()
    fmt, text = app.session_state["download"]
    assert fmt == "CSV"
    rows = list(csv.DictReader(io.StringIO(text)))
    assert len(rows) == 12
    assert rows[-1]["time"] == "0.25"
    assert rows[0]["input_mach"] == "0.5"
    assert rows[-1]["panel"] == "4"
    assert len(app.get("download_button")) == 1

    next(widget for widget in app.radio if widget.label == "Export format").set_value("JSON").run()
    app.button[1].click().run()
    assert not app.exception
    fmt, text = app.session_state["download"]
    assert fmt == "JSON"
    data = json.loads(text)
    assert data["parameters"]["panels"] == 4
    assert data["time_step"] == .125
    assert data["fields"]["pressure_jump_per_radian"][0] == [-8.] * 4
    assert data["history"]["lift_per_radian"][0] == 8.


def wing_app():
    app = laboratory_app()
    mode = app.sidebar.radio(key="lab_mode")
    mode.set_value(mode.options[1]).run()
    assert not app.exception
    return app


def plot_array(value):
    if isinstance(value, dict):  # Plotly 6+ serializes NumPy arrays as typed binary.
        array = np.frombuffer(base64.b64decode(value["bdata"]), dtype=value["dtype"])
        if "shape" in value:
            array = array.reshape(tuple(int(n) for n in value["shape"].split(",")))
        return array
    return np.asarray(value)


@pytest.mark.parametrize(("preset", "nx", "samples", "time_step"), [(1, 10, 31, .1), (2, 8, 81, .125)])
def test_wing_presets_solve_on_request_and_mirror_actual_panel_values(preset, nx, samples, time_step):
    app = wing_app()
    app.selectbox[0].select(app.selectbox[0].options[preset]).run()
    assert "wing_run" not in app.session_state
    assert any("estimated memory" in caption.value for caption in app.caption)
    app.button[0].click().run()
    assert not app.exception
    assert not app.error
    run = app.session_state["wing_run"]
    result = run.result
    assert result.pressure_jump_per_radian.shape == (samples, nx, nx)
    assert result.time_step == time_step
    assert result.lift_per_radian[0] == pytest.approx(4 / run.inputs.mach)
    assert result.lift_per_radian[-1] != pytest.approx(result.steady_lift_per_radian)
    app.slider(key="wing_sample").set_value(3).run()
    app.selectbox(key="wing_span_slice").select(0).run()
    app.selectbox(key="wing_chord_slice").select(2).run()
    assert app.session_state["wing_run"] is run
    assert any(f"Selected wing pressure time: Ut/c = {result.time[3]:.6g}" == c.value for c in app.caption)
    specs = [plotly.from_json(chart.proto.spec) for chart in app.get("plotly_chart")]
    lattice, pressure, chord, span = specs[3:7]
    centers_y = plot_array(lattice.data[1].y)
    assert len(plot_array(lattice.data[1].x)) == 2 * nx**2
    assert min(centers_y) == -max(centers_y)
    field = result.pressure_jump_per_radian[3]
    for j in range(nx):
        np.testing.assert_array_equal(plot_array(pressure.data[nx + j].z)[0], field[:, j])
        np.testing.assert_array_equal(plot_array(pressure.data[nx - j - 1].z)[0], field[:, j])
        assert pressure.data[nx + j].zsmooth is False
        assert len(plot_array(pressure.data[nx + j].x)) == nx + 1
        assert len(pressure.data[nx + j].y) == 2
    np.testing.assert_array_equal(plot_array(chord.data[0].y)[:-1], field[:, -1])
    np.testing.assert_array_equal(plot_array(span.data[0].y)[:-1], np.r_[field[2, ::-1], field[2]])
    mode = app.sidebar.radio(key="lab_mode")
    mode.set_value(mode.options[0]).run()
    assert "run" not in app.session_state
    mode = app.sidebar.radio(key="lab_mode")
    mode.set_value(mode.options[1]).run()
    assert app.session_state["wing_run"] is run


@pytest.mark.parametrize(("label", "value", "message"), [
    ("Wing Mach number", 1.05, "subsonic"),
    ("Wing chordwise panels", 25, "offline only"),
    ("Wing duration (Ut/c)", .123, "whole number"),
    ("Wing duration (Ut/c)", 9., "exceeds the wing budget"),
])
def test_invalid_wings_cannot_start(label, value, message):
    app = wing_app()
    next(widget for widget in app.number_input if widget.label == label).set_value(value).run()
    assert not app.exception
    assert message in app.error[0].value
    assert app.button[0].disabled
    assert "wing_run" not in app.session_state


def test_wing_downloads_embed_signed_full_span_geometry_and_steady_reference():
    app = wing_app()
    for widget in app.number_input:
        if widget.label in ("Wing chordwise panels", "Wing panels per semispan"):
            widget.set_value(4)
        if widget.label == "Wing duration (Ut/c)":
            widget.set_value(0.)
    app.button[0].click().run()
    assert not app.exception
    assert not app.slider  # A startup-only run has no time index to select.
    app.button[1].click().run()
    fmt, text = app.session_state["wing_download"]
    assert fmt == "CSV"
    rows = list(csv.DictReader(io.StringIO(text)))
    assert len(rows) == 32
    assert rows[0]["input_time_step"] == "0.25"
    assert float(rows[0]["y_over_c"]) == -float(rows[7]["y_over_c"])
    assert float(rows[0]["pressure_lower_minus_upper_per_radian"]) == 8
    assert float(rows[0]["pitching_moment_root_le_per_radian"]) == -4
    assert len(app.get("download_button")) == 1

    next(widget for widget in app.radio if widget.label == "Wing export format").set_value("JSON").run()
    app.button[1].click().run()
    assert not app.exception
    fmt, text = app.session_state["wing_download"]
    assert fmt == "JSON"
    data = json.loads(text)
    assert data["time_ut_over_c"] == [0.]
    assert data["geometry"]["area_over_c2"] == 6
    assert data["pressure_lower_minus_upper_per_radian"][0] == [[8.] * 8] * 4
    assert data["steady_lift_per_radian"] != data["history"]["lift_per_radian"][-1]
