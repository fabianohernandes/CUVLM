"""Streamlit presentation and resource limits for the Miranda–Soviero solver."""

import csv
import json
import math
from dataclasses import asdict, dataclass

import numpy as np
import plotly.graph_objects as go
import streamlit as st
from numpy.typing import NDArray

from cuvlm.wing import WingIndicialResult, WingLattice

from resources import ExportBuffer, ResourceLimitError, prepare_export, run_solver


PRESSURE = "Lower − upper ΔCp per radian"
X_AXIS = "x/c (downstream from root leading edge)"
Y_AXIS = "y/c (signed span)"
MAX_STEPS = 96
MAX_HISTORY_WORK = 25_000_000
MAX_ESTIMATED_MIB = 144
PROCESS_ALLOWANCE_MIB = 112
Field = NDArray[np.float64]


@dataclass(frozen=True)
class WingInputs:
    mach: float
    aspect_ratio: float
    sweep_deg: float
    chordwise_panels: int
    semispan_panels: int
    duration: float

    @property
    def time_step(self) -> float:
        return 1 / self.chordwise_panels


@dataclass(frozen=True)
class Budget:
    steps: int
    lag_mib: float
    estimated_mib: float


@dataclass(frozen=True)
class WingRun:
    inputs: WingInputs
    result: WingIndicialResult
    budget: Budget
    seconds: float


PRESETS = {
    "Rectangular · Fig. 4.9 preview (10 × 10)": (
        WingInputs(.5, 6., 0., 10, 10, 3.),
        "Miranda Fig. 4.9: same Mach, aspect ratio, sweep and duration, but a reduced grid "
        "and a different time step (0.10 instead of 0.04). The original 25 × 25 case is offline only.",
    ),
    "Swept · Fig. 4.30 setup (8 × 8)": (
        WingInputs(.8, 6., 30., 8, 8, 10.),
        "Miranda Fig. 4.30: published Mach 0.8, AR 6, 30° sweep, 8 × 8 per semispan "
        "and Δ(Ut/c) = 0.125. No digitized reference is shown.",
    ),
}


def estimate_budget(inputs: WingInputs) -> Budget:
    if not 0.1 <= inputs.mach <= 0.95:
        raise ValueError("The wing lab allows subsonic Mach 0.10–0.95 only.")
    if not 2 <= inputs.aspect_ratio <= 10 or not 0 <= inputs.sweep_deg <= 45:
        raise ValueError("Use aspect ratio 2–10 and aft sweep 0–45° in the wing lab.")
    nx, ny = inputs.chordwise_panels, inputs.semispan_panels
    if not (4 <= nx <= 10 and 4 <= ny <= 10):
        raise ValueError("Use 4–10 panels in each direction; the 25 × 25 reference is offline only.")
    if not math.isfinite(inputs.duration) or not 0 <= inputs.duration <= 10:
        raise ValueError("Duration must be between 0 and 10 Ut/c.")
    intervals = inputs.duration / inputs.time_step
    steps = round(intervals)
    if not math.isclose(intervals, steps, rel_tol=0, abs_tol=1e-9):
        raise ValueError("Duration must be a whole number of steps (Δ(Ut/c) = 1 / chordwise panels).")
    n = nx * ny
    mib = 1024**2
    lag_mib = ((steps + 1) * n**2 * 8 / mib) if steps else 0
    # Planning allowance: warmed process, twelve matrix buffers, and room
    # for mirrored output plus serializing one full-wing download.
    estimated_mib = PROCESS_ALLOWANCE_MIB + lag_mib + (12 * n**2 * 8 + 1024 * (steps + 1) * 2 * n) / mib
    if (steps > MAX_STEPS or n**2 * steps * (steps + 1) // 2 > MAX_HISTORY_WORK
            or estimated_mib > MAX_ESTIMATED_MIB):
        raise ValueError(
            f"Run exceeds the wing budget ({steps} steps, estimated {estimated_mib:.1f} MiB). "
            "Reduce the duration or panel counts."
        )
    return Budget(steps, lag_mib, estimated_mib)


def full_span(values: Field) -> Field:
    """Mirror an array ordered root-to-tip along its last axis."""
    return np.concatenate((values[..., ::-1], values), axis=-1)


def full_geometry(lattice: WingLattice) -> tuple[Field, Field]:
    return full_span(lattice.x), np.concatenate((-lattice.y[:, ::-1], lattice.y), axis=-1)


def panel_edges(centers: Field, spacing: float) -> Field:
    return np.r_[centers[0] - spacing / 2, centers + spacing / 2]


def wing_map(lattice: WingLattice, pressure: Field | None = None) -> go.Figure:
    """Draw the actual staggered rectangles, not a smoothed swept surface."""
    x, y = full_geometry(lattice)
    span_edges = panel_edges(y[0], lattice.dy)
    fig = go.Figure()
    grid_x, grid_y = [], []
    field = full_span(pressure) if pressure is not None else None
    for j in range(x.shape[1]):
        chord_edges = panel_edges(x[:, j], lattice.dx)
        a, b = span_edges[j:j + 2]
        if field is not None:
            fig.add_trace(go.Heatmap(
                x=chord_edges, y=[a, b], z=[field[:, j]], zsmooth=False,
                coloraxis="coloraxis", hovertemplate=(
                    "x/c=%{x:.4f}<br>y/c=%{y:.4f}<br>ΔCp/rad=%{z:.5f}<extra></extra>"
                ),
            ))
        for edge in chord_edges:
            grid_x.extend((edge, edge, None))
            grid_y.extend((a, b, None))
        for edge in (a, b):
            grid_x.extend((chord_edges[0], chord_edges[-1], None))
            grid_y.extend((edge, edge, None))
    fig.add_scatter(x=grid_x, y=grid_y, mode="lines", name="Panel edges",
                    line={"width": 1, "color": "#64748b"}, hoverinfo="skip")
    if field is None:
        fig.add_scatter(x=x.ravel(), y=y.ravel(), mode="markers", name="Collocation points",
                        marker={"size": 4, "color": "#0284c7"})
    else:
        fig.update_layout(coloraxis={"colorscale": "RdBu_r", "cmid": 0,
                                     "colorbar": {"title": "ΔCp / rad"}})
    fig.update_layout(xaxis_title=X_AXIS, yaxis_title=Y_AXIS, height=440,
                      margin={"l": 8, "r": 8, "t": 12, "b": 8})
    fig.update_yaxes(scaleanchor="x", scaleratio=1)
    return fig


def section_chart(edges: Field, pressure: Field, xlabel: str) -> go.Figure:
    fig = go.Figure(go.Scatter(x=edges, y=np.r_[pressure, pressure[-1]],
                               mode="lines", line_shape="hv",
                               hovertemplate="%{y:.5f} / rad<extra></extra>"))
    fig.update_layout(xaxis_title=xlabel, yaxis_title=PRESSURE, height=275,
                      margin={"l": 8, "r": 8, "t": 12, "b": 8})
    return fig


def history_chart(time: Field, values: Field, ylabel: str, steady: float | None = None) -> go.Figure:
    fig = go.Figure(go.Scatter(x=time, y=values, mode="lines+markers" if len(time) == 1 else "lines",
                               name="Transient"))
    if steady is not None:
        fig.add_hline(y=steady, line_dash="dash", annotation_text="Separate steady solution")
    fig.update_layout(xaxis_title="Time Ut/c", yaxis_title=ylabel, height=310,
                      margin={"l": 8, "r": 8, "t": 12, "b": 8})
    return fig


def wing_export(run: WingRun, format_name: str) -> str:
    r = run.result
    x, y = full_geometry(r.lattice)
    pressure = full_span(r.pressure_jump_per_radian)
    steady = full_span(r.steady_pressure_jump_per_radian)
    center = [float(v) if np.isfinite(v) else None for v in r.center_of_pressure_over_chord]
    parameters = {**asdict(run.inputs), "time_step": r.time_step}
    histories = {
        "lift_per_radian": r.lift_per_radian.tolist(),
        "pitching_moment_root_le_per_radian": r.pitching_moment_per_radian.tolist(),
        "center_of_pressure_x_over_c": center,
    }
    buffer = ExportBuffer()
    if format_name == "JSON":
        json.dump({
            "case": "3D wing incidence step", "parameters": parameters,
            "runtime_seconds": run.seconds, "time_ut_over_c": r.time.tolist(),
            "conventions": {"x": X_AXIS, "y": Y_AXIS, "z": "positive down", "pressure": PRESSURE,
                            "moment": "nose-up positive about the root leading edge"},
            "geometry": {"x_over_c": x.tolist(), "y_over_c": y.tolist(),
                         "dx_over_c": r.lattice.dx, "dy_over_c": r.lattice.dy,
                         "area_over_c2": r.lattice.area},
            "history": histories,
            "pressure_lower_minus_upper_per_radian": pressure.tolist(),
            "steady_pressure_lower_minus_upper_per_radian": steady.tolist(),
            "steady_lift_per_radian": r.steady_lift_per_radian,
        }, buffer, allow_nan=False)
        return buffer.getvalue()
    writer = csv.writer(buffer)
    writer.writerow([
        *(f"input_{key}" for key in parameters), "runtime_seconds", "time_ut_over_c", *histories,
        "chord_panel", "span_panel_tip_to_tip", "x_over_c", "y_over_c", "dx_over_c", "dy_over_c",
        "area_over_c2", "pressure_lower_minus_upper_per_radian",
        "steady_pressure_lower_minus_upper_per_radian", "steady_lift_per_radian",
    ])
    for i, t in enumerate(r.time):
        meta = (*parameters.values(), run.seconds, t, *(series[i] for series in histories.values()))
        for k, j in np.ndindex(x.shape):
            writer.writerow((*meta, k + 1, j + 1, x[k, j], y[k, j], r.lattice.dx, r.lattice.dy,
                             r.lattice.area, pressure[i, k, j], steady[k, j], r.steady_lift_per_radian))
    return buffer.getvalue()


def show_wing_result(run: WingRun) -> None:
    r = run.result
    nx, ny = r.lattice.x.shape
    st.header("Last completed run · 3D wing incidence step")
    st.caption("Charts and downloads use the last submitted settings.")
    with st.expander("Submitted wing parameters"):
        st.json({**asdict(run.inputs), "time_step": r.time_step})
    a, b, c, d = st.columns(4)
    a.metric("Wing solver time", f"{run.seconds:.3f} s")
    b.metric("Full-wing panels", str(2 * nx * ny))
    c.metric("Final transient lift slope", f"{r.lift_per_radian[-1]:.5f} / rad")
    d.metric("Separate steady lift slope", f"{r.steady_lift_per_radian:.5f} / rad")
    st.caption(f"{nx} × {ny} panels per semispan; {len(r.time)} samples, Δ(Ut/c) = {r.time_step:g}; "
               f"estimated memory budget {run.budget.estimated_mib:.1f} MiB.")
    loads, geometry, pressure, export = st.tabs(["Load histories", "Wing lattice", "Pressure", "Export"])
    with loads:
        st.plotly_chart(history_chart(r.time, r.lift_per_radian, "Lift slope CL / rad",
                                      r.steady_lift_per_radian))
        st.caption("The steady reference is a separate calculation, not the last transient sample.")
        st.plotly_chart(history_chart(r.time, r.pitching_moment_per_radian, "Pitching moment Cm / rad"))
        st.caption("Nose-up positive about the root leading edge; post-startup moment is not independently validated.")
        st.plotly_chart(history_chart(r.time, r.center_of_pressure_over_chord, "Center of pressure xCP/c"))
        st.caption("Measured downstream from the root leading edge; undefined at zero net lift. "
                   "Post-startup center of pressure is not independently validated.")
    with geometry:
        st.plotly_chart(wing_map(r.lattice))
        st.caption("Actual rectangular strips and center collocation points; negative span is reflected. "
                   "The wing lies at z/c = 0 and positive z is downward.")
    with pressure:
        i = (st.slider("Wing time sample index", 0, len(r.time) - 1, key="wing_sample")
             if len(r.time) > 1 else 0)
        st.caption(f"Selected wing pressure time: Ut/c = {r.time[i]:.6g}")
        st.warning("Local pressure is a computed prediction, not an independently validated distribution.")
        field = r.pressure_jump_per_radian[i]
        st.plotly_chart(wing_map(r.lattice, field))
        x, y = full_geometry(r.lattice)
        col1, col2 = st.columns(2)
        with col1:
            j = st.selectbox("Chordwise slice: signed span station", range(2 * ny), index=ny,
                             format_func=lambda j: f"y/c = {y[0, j]:.4g}", key="wing_span_slice")
            st.plotly_chart(section_chart(panel_edges(x[:, j], r.lattice.dx), full_span(field)[:, j], X_AXIS))
        with col2:
            k = st.selectbox("Spanwise slice: chordwise row", range(nx), key="wing_chord_slice",
                             format_func=lambda k: f"Row {k + 1} · local (x − xLE)/c = {(k + .5) / nx:.4g}")
            st.plotly_chart(section_chart(panel_edges(y[k], r.lattice.dy), full_span(field)[k], Y_AXIS))
        st.caption("Values are constant within each panel. For sweep, a spanwise row follows "
                   "the same local chord fraction, not a fixed global x/c.")
    with export:
        fmt = st.radio("Wing export format", ("CSV", "JSON"), horizontal=True)
        if st.button("Prepare wing download"):
            try:
                st.session_state["wing_download"] = fmt, prepare_export(wing_export, run, fmt)
            except ResourceLimitError as error:
                st.error(str(error))
        prepared = st.session_state.get("wing_download")
        if prepared and prepared[0] == fmt:
            mime = "text/csv" if fmt == "CSV" else "application/json"
            st.download_button(f"Download wing {fmt}", prepared[1], f"cuvlm-wing.{fmt.lower()}", mime)


def show_wing_lab() -> None:
    st.header("3D Wing Aerodynamics")
    st.markdown("**Miranda and Soviero · subsonic incidence step**")
    selected = st.selectbox("Wing configuration", ("Custom", *PRESETS), index=1)
    defaults, note = PRESETS.get(selected, (next(iter(PRESETS.values()))[0], "Custom wing settings."))
    st.info(note)
    st.caption("Offline full-grid reference: python examples/wing_indicial.py --case rectangular")
    a, b, c = st.columns(3)
    with a:
        mach = st.number_input("Wing Mach number", value=defaults.mach, step=.05, key=f"{selected}:mach")
        ar = st.number_input("Aspect ratio", value=defaults.aspect_ratio, step=.5, key=f"{selected}:ar")
    with b:
        sweep = st.number_input("Aft sweep (degrees)", value=defaults.sweep_deg, step=5., key=f"{selected}:sweep")
    with c:
        nx = st.number_input("Wing chordwise panels", min_value=1, value=defaults.chordwise_panels,
                             max_value=25, key=f"{selected}:nx")
        ny = st.number_input("Wing panels per semispan", min_value=1, value=defaults.semispan_panels,
                             max_value=25, key=f"{selected}:ny")
    with b:
        duration = st.number_input("Wing duration (Ut/c)", value=defaults.duration, step=1 / nx, format="%.10f",
                                   key=f"{selected}:duration", help="Must be a multiple of the fixed time step.")
    inputs = WingInputs(mach, ar, sweep, nx, ny, duration)
    st.caption(f"Fixed time step: Δ(Ut/c) = 1 / {nx} = {inputs.time_step:.8g}. "
               "Choose duration on this time grid.")
    try:
        budget = estimate_budget(inputs)
    except ValueError as error:
        budget = None
        st.error(str(error))
    if budget:
        st.caption(f"Preflight: {budget.steps} steps · dense lag storage {budget.lag_mib:.2f} MiB · "
                   f"estimated memory including working and export allowances {budget.estimated_mib:.1f} MiB "
                   f"(limit {MAX_ESTIMATED_MIB} MiB, not a measured peak).")
    if st.button("Run wing simulation", type="primary", disabled=budget is None) and budget is not None:
        try:
            with st.spinner("Computing subsonic wing response…"):
                run = run_solver("wing", asdict(inputs))
        except (ValueError, ResourceLimitError) as error:
            st.error(f"Wing simulation not completed: {error}")
        else:
            st.session_state["wing_run"] = run
            for key in ("wing_sample", "wing_span_slice", "wing_chord_slice", "wing_download"):
                st.session_state.pop(key, None)
    if "wing_run" in st.session_state:
        show_wing_result(st.session_state["wing_run"])
