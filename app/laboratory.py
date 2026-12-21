"""Local CUVLM interface for the 2D airfoil and 3D subsonic wing solvers."""

import csv
import json
import math
from dataclasses import dataclass
from time import perf_counter
from typing import Literal

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from cuvlm.airfoil import avi_response, gust_response, harmonic_response, indicial_response

from resources import ExportBuffer, ResourceLimitError, prepare_export, run_solver


CASES = (
    "Incidence step", "Sharp-edged gust", "One-minus-cosine gust",
    "Minus-sine gust", "Harmonic heave", "Airfoil-vortex interaction",
)
GUSTS: dict[str, Literal["sharp_edge", "one_minus_cosine", "minus_sine"]] = {
    CASES[1]: "sharp_edge", CASES[2]: "one_minus_cosine", CASES[3]: "minus_sine",
}
AVI = CASES[-1]
HEAVE = CASES[-2]
MAX_STEPS = 1600
MAX_KERNEL_VALUES = 3_000_000


@dataclass(frozen=True)
class Preset:
    name: str
    settings: dict[str, float]
    evidence: str


PRESETS = {
    CASES[0]: (
        Preset("Mach 2 transient and Ackeret limit", {"mach": 2, "panels": 40, "duration": 5},
               "Computed lift per radian at Ut/c=1: 2.083937. Steady Ackeret limit: 2.309401."),
    ),
    CASES[1]: (
        Preset("Thesis Fig. 18a (Mach 0.5)", {"mach": .5, "panels": 50, "duration": 4,
               "amplitude": 1, "velocity_ratio": 1}, "Digitized lift RMS difference: 0.0683."),
        Preset("Thesis Fig. 17b (Mach 2)", {"mach": 2, "panels": 50, "duration": 2.5,
               "amplitude": 1, "velocity_ratio": .01}, "Digitized lift RMS difference: 0.0065."),
    ),
    CASES[2]: (
        Preset("Thesis Fig. 23b (printed length)", {"mach": 2, "panels": 50, "duration": 10,
               "amplitude": 1, "length": 5},
               "The printed length 2H/c=5 is not reproduced: digitized lift RMS difference 0.3475. "
               "The separate archived integer-length diagnostic is not applied."),
    ),
    CASES[3]: (
        Preset("Thesis Fig. 24b (printed length)", {"mach": .8, "panels": 50, "duration": 10,
               "amplitude": 1, "length": 5},
               "The printed length 2H/c=5 is not reproduced: digitized lift RMS difference 0.5168. "
               "The separate archived integer-length diagnostic is not applied."),
    ),
    HEAVE: (
        Preset("Thesis Fig. 29a (Mach 1.2)", {"mach": 1.2, "panels": 16, "duration": 15,
               "reduced_frequency": .3, "heave_amplitude": .5, "phase": 0},
               "Digitized lift RMS difference: 0.01065 over the documented comparison window."),
        Preset("Thesis Fig. 29b (Mach 2)", {"mach": 2, "panels": 16, "duration": 15,
               "reduced_frequency": .3, "heave_amplitude": .5, "phase": 0},
               "Digitized lift RMS difference: 0.00433 over the documented comparison window."),
    ),
    AVI: (
        Preset("Thesis Fig. 35 (classical point vortex)", {"mach": .5, "panels": 16, "end_time": 6,
               "circulation": .2, "vertical_offset": .25, "velocity_ratio": 1, "core_radius": 0},
               "Digitized point-vortex lift RMS difference: 0.00512 on the Fig. 35 window."),
        Preset("Thesis Fig. 37b (Mach 2)", {"mach": 2, "panels": 16, "end_time": 25,
               "circulation": .2, "vertical_offset": .25, "velocity_ratio": 1, "core_radius": 0},
               "Digitized lift / leading-edge moment RMS differences: 0.00209 / 0.00276."),
    ),
}


def grid_budget(case, inputs):
    """Conservative preflight bound for the fixed-grid solver's dense history."""
    mach, panels = inputs["mach"], inputs["panels"]
    if not (0.1 <= mach <= 5) or abs(mach - 1) < 0.05 - 1e-12:
        raise ValueError("Use 0.1 ≤ Mach ≤ 0.95 or 1.05 ≤ Mach ≤ 5. The lab excludes near-sonic flow.")
    if not 4 <= panels <= 96:
        raise ValueError("The lab allows 4 to 96 chordwise panels.")
    elapsed = inputs["end_time"] + 30 if case == AVI else inputs["duration"]
    if not math.isfinite(elapsed) or elapsed < 0:
        raise ValueError("The end time must be finite and at or after the launch time.")
    # Upper bound on the solver's rounded step count, including AVI prehistory.
    steps = math.ceil(elapsed * panels * (2 if mach < 1 else 1))
    values = steps * panels**2
    if steps > MAX_STEPS or values > MAX_KERNEL_VALUES:
        raise ValueError(
            f"Run exceeds the local budget ({steps:,} steps, {values:,} dense history values). "
            "Reduce the number of panels or the end time. AVI always includes the launch at -30."
        )


def simulate(case, inputs):
    grid_budget(case, inputs)
    start = perf_counter()
    if case == CASES[0]:
        r = indicial_response(**inputs)
        history = {"lift_per_radian": r.lift_per_radian}
        fields = {"pressure_jump_per_radian": r.pressure_jump_per_radian}
        time = r.time
    else:
        if case in GUSTS:
            r = gust_response(profile=GUSTS[case], **inputs)
            time = r.time
            extras = {}
        elif case == HEAVE:
            heave = harmonic_response(**inputs)
            r = heave.response
            time = r.time
            extras = {"heave_displacement_over_c": heave.displacement}
        elif case == AVI:
            avi = avi_response(**inputs)
            r = avi.response
            time = avi.time
            extras = {
                "pitching_moment_le": avi.pitching_moment_le,
                "vortex_x_from_te_over_c": avi.vortex_position,
                "time_since_launch": r.time,
            }
            if not np.isfinite(avi.vortex_position).all() or not np.isfinite(avi.pitching_moment_le).all():
                raise FloatingPointError("AVI trajectory or pitching moment contains nonfinite values")
        else:
            raise ValueError(f"Unknown laboratory case: {case}")
        history = {"lift": r.lift, **extras}
        fields = {"pressure_jump": r.pressure_jump, "normal_velocity_over_u": r.normal_velocity}
    fields["potential_jump"] = r.potential_jump
    return {
        "case": case, "parameters": inputs, "time": time,
        "x_from_te_over_c": r.panel_centers, "time_step": r.time_step,
        "runtime_seconds": perf_counter() - start, "history": history, "fields": fields,
    }


def serialize(run, format_name):
    meta = {key: run[key] for key in ("case", "time_step", "runtime_seconds")}
    buffer = ExportBuffer()
    if format_name == "JSON":
        json.dump({
            **meta, "parameters": run["parameters"], "time": run["time"].tolist(),
            "x_from_te_over_c": run["x_from_te_over_c"].tolist(),
            **{group: {k: v.tolist() for k, v in run[group].items()} for group in ("history", "fields")},
        }, buffer, allow_nan=False)
        return buffer.getvalue()

    writer = csv.writer(buffer)
    metadata = {**meta, **{f"input_{k}": v for k, v in run["parameters"].items()}}
    writer.writerow([*metadata, "time", "panel", "x_from_te_over_c", *run["history"], *run["fields"]])
    for i, time in enumerate(run["time"]):
        history = [values[i] for values in run["history"].values()]
        for j, x in enumerate(run["x_from_te_over_c"]):
            fields = [values[i, j] for values in run["fields"].values()]
            writer.writerow([*metadata.values(), time, j + 1, x, *history, *fields])
    return buffer.getvalue()


def number(label, defaults, key, initial, **limits):
    return st.number_input(label, value=float(defaults.get(key, initial)), **limits)


def inputs_form(case, preset):
    defaults = preset.settings if preset else {}
    with st.form(key=f"settings:{case}:{preset.name if preset else 'custom'}"):
        a, b, c = st.columns(3)
        with a:
            mach = number("Freestream Mach number", defaults, "mach", .5, step=.05)
        with b:
            panels = st.number_input("Chordwise panels", min_value=4, max_value=96,
                                     value=int(defaults.get("panels", 16)))
        with c:
            key = "end_time" if case == AVI else "duration"
            title = "End time (archived Ut/c, launch at -30)" if case == AVI else "Duration (Ut/c)"
            duration = number(title, defaults, key, 6, min_value=-30. if case == AVI else 0.)
        inputs = {"mach": mach, "panels": panels, key: duration}
        if case in GUSTS:
            inputs["amplitude"] = number("Signed reference gust speed / U", defaults, "amplitude", 1.)
            if case == CASES[1]:
                inputs["velocity_ratio"] = number("Velocity ratio U/(U+Ug)", defaults, "velocity_ratio",
                                                  1., min_value=0., format="%.4f")
            else:
                st.caption("Finite gusts support velocity ratio U/(U+Ug) = 1 only.")
                inputs["velocity_ratio"] = 1.
                inputs["length"] = number("Positive gust length 2H/c", defaults, "length", 5.)
        elif case == HEAVE:
            inputs["reduced_frequency"] = number("Positive reduced frequency", defaults,
                                                 "reduced_frequency", .3)
            inputs["heave_amplitude"] = number("Nonnegative heave amplitude h₀/c", defaults,
                                               "heave_amplitude", .5, min_value=0.)
            inputs["phase"] = number("Initial displacement phase (rad)", defaults, "phase", 0.)
        elif case == AVI:
            inputs["circulation"] = number("Signed vortex circulation Γ/(Uc)", defaults, "circulation", .2)
            inputs["vertical_offset"] = number("Positive distance below chord h/c", defaults,
                                               "vertical_offset", .25)
            inputs["velocity_ratio"] = number("Positive velocity ratio U/(U+Ug)", defaults,
                                               "velocity_ratio", 1.)
            inputs["core_radius"] = number("Vortex core radius Rc/c (zero for point vortex)",
                                            defaults, "core_radius", 0., min_value=0.)
        return inputs, st.form_submit_button("Run simulation", type="primary")


def line_chart(x, y, xlabel, ylabel):
    fig = go.Figure(go.Scatter(x=x, y=y, mode="lines"))
    fig.update_layout(xaxis_title=xlabel, yaxis_title=ylabel, height=330,
                      margin={"l": 8, "r": 8, "t": 12, "b": 8})
    return fig


def geometry(run, i):
    case = run["case"]
    history = run["history"]
    y = float(history["heave_displacement_over_c"][i]) if case == HEAVE else 0
    fig = go.Figure(go.Scatter(x=[0, 1], y=[y, y], mode="lines",
                               name="Chord (LE to TE)", line={"width": 5}))
    fig.add_scatter(x=1 - run["x_from_te_over_c"], y=[y] * len(run["x_from_te_over_c"]),
                    mode="markers", name="Panel centers")
    if case == AVI:
        path = 1 - history["vortex_x_from_te_over_c"]
        z = -run["parameters"]["vertical_offset"]
        fig.add_scatter(x=[path[0], path[-1]], y=[z, z], mode="lines", name="Computed trajectory",
                        line={"dash": "dot"})
        fig.add_scatter(x=[path[i]], y=[z], mode="markers", name="Vortex", marker={"size": 11})
    elif case in GUSTS:
        ratio = run["parameters"]["velocity_ratio"]
        if ratio > 0:
            # Schematic: the front crosses one chord in lambda convected times.
            front = run["time"][i] / ratio
            minimum = max(0., front - run["parameters"].get("length", front))
            if minimum <= 1:
                fig.add_vrect(x0=minimum, x1=min(front, 1.), fillcolor="royalblue",
                              opacity=.18, line_width=0)
            if front <= 1:
                fig.add_vline(x=front, line_dash="dash", annotation_text="Gust front")
            else:
                fig.add_annotation(x=1, y=y, text="Front downstream of TE", showarrow=True, ay=-45)
        else:
            fig.add_vrect(x0=0, x1=1, fillcolor="royalblue", opacity=.18, line_width=0)
            fig.add_annotation(x=.5, y=y, text="Instantaneous front", showarrow=True, ay=-45)
    fig.update_layout(xaxis_title="Distance aft of leading edge / c", yaxis_title="Vertical position / c",
                      height=340, margin={"l": 8, "r": 8, "t": 12, "b": 8})
    if case in GUSTS:
        fig.update_xaxes(range=[-.08, 1.08])
        fig.update_yaxes(range=[-.25, .25])
    return fig


def show_result(run):
    time, params = run["time"], run["parameters"]
    st.header(f"Last completed run · {run['case']}")
    st.caption("Charts and downloads use the submitted settings, not pending form edits.")
    with st.expander("Submitted parameters"):
        st.json(params)
    a, b, c, d = st.columns(4)
    a.metric("Computation time", f"{run['runtime_seconds']:.3f} s")
    b.metric("Panels", f"{params['panels']} (Δx/c = {1 / params['panels']:.5g})")
    c.metric("Time step Δ(Ut/c)", f"{run['time_step']:.5g}")
    d.metric("Time samples", f"{len(time):,}")
    xlabel = "Archived time Ut/c (launch at −30)" if run["case"] == AVI else "Time Ut/c"
    st.caption(f"Computed interval: {time[0]:g} to {time[-1]:g} on the fixed time grid.")

    loads, sections, export = st.tabs(["Load histories", "Pressure & geometry", "Export"])
    with loads:
        incidence = run["case"] == CASES[0]
        lift_key = "lift_per_radian" if incidence else "lift"
        lift_label = "Lift coefficient per radian" if incidence else "Lift coefficient"
        st.plotly_chart(line_chart(time, run["history"][lift_key], xlabel, lift_label))
        if "pitching_moment_le" in run["history"]:
            st.plotly_chart(line_chart(time, run["history"]["pitching_moment_le"],
                                       xlabel, "Leading-edge moment coefficient"))
            st.caption("CUALP sign: an upward load aft of the leading edge gives a positive moment.")
        else:
            st.caption("Pitching moment is not provided by this solver interface.")
    with sections:
        initial = int(np.abs(time).argmin()) if run["case"] == AVI else 0
        i = (st.slider("Time sample index", 0, len(time) - 1, value=initial, key="snapshot")
             if len(time) > 1 else 0)
        st.caption(f"Selected {xlabel}: {time[i]:.6g}")
        key = "pressure_jump_per_radian" if incidence else "pressure_jump"
        ylabel = "−ΔCp per radian" if incidence else "−ΔCp"
        st.warning("Computed pressure prediction, not a quantitatively validated reference distribution.")
        pressure = run["fields"][key][i, ::-1]
        chord = 1 - run["x_from_te_over_c"][::-1]
        st.plotly_chart(line_chart(chord, -pressure, "Distance aft of leading edge / c", ylabel))
        st.plotly_chart(geometry(run, i))
        if run["case"] == AVI:
            st.caption("Full vortex path to the computed end time; use Plotly zoom to inspect the chord.")
    with export:
        format_name = st.radio("Export format", ("CSV", "JSON"), horizontal=True)
        if st.button("Prepare download"):
            try:
                st.session_state["download"] = (format_name, prepare_export(serialize, run, format_name))
            except ResourceLimitError as error:
                st.error(str(error))
        prepared = st.session_state.get("download")
        if prepared and prepared[0] == format_name:
            suffix, mime = ("csv", "text/csv") if format_name == "CSV" else ("json", "application/json")
            st.download_button(f"Download {format_name}", prepared[1], f"cuvlm-results.{suffix}", mime)


def show_airfoil_lab():
    st.markdown("**Compressible unsteady aerodynamics · 2D thin airfoil**")
    st.caption("Dimensionless, linearized potential-flow model. No sonic or transonic prediction.")
    case = st.selectbox("Aerodynamic case", CASES)
    presets = {item.name: item for item in PRESETS[case]}
    selected = st.selectbox("Reference settings", ("Custom", *presets), key=f"preset:{case}")
    preset = presets.get(selected)
    if preset:
        st.info("Published setup / documented comparison: " + preset.evidence +
                " No reference data are plotted; edited settings are not a matched comparison.")
    with st.expander("Numerical limits and interpretation"):
        st.write(
            "Local limits: Mach 0.1–0.95 or 1.05–5, 4–96 panels, up to 1,600 fixed steps "
            "and 3 million dense history values. AVI includes the full launch history from −30. "
            "Changing panel count also changes the time step. A permitted case is not necessarily "
            "converged or validated. Unit incidence and unit gust examples are normalized linear responses."
        )
    inputs, submitted = inputs_form(case, preset)
    if submitted:
        try:
            grid_budget(case, inputs)
            with st.spinner("Computing unsteady response…"):
                run = run_solver("airfoil", inputs, case)
        except (ValueError, ResourceLimitError) as error:
            st.error(f"Simulation not completed: {error}")
        else:
            st.session_state["run"] = run
            st.session_state.pop("snapshot", None)
            st.session_state.pop("download", None)
    if "run" in st.session_state:
        show_result(st.session_state["run"])
    else:
        st.info("Choose settings and select Run simulation to compute a response.")


def main():
    st.set_page_config(page_title="CUVLM Laboratory", layout="wide")
    st.title("CUVLM Laboratory")
    st.sidebar.header("Aerodynamics laboratory")
    mode = st.sidebar.radio("Mode", (
        "2D Airfoil Aerodynamics — Hernandes and Soviero",
        "3D Wing Aerodynamics — Miranda and Soviero",
    ), key="lab_mode")
    with st.sidebar:
        st.divider()
        st.markdown(
            "**CUVLM creator and maintainer**  \nFabiano Hernandes  \n"
            "**Original 2D formulation and CUALP development**  \n"
            "Fabiano Hernandes and Paulo Afonso de Oliveira Soviero  \n"
            "**Original 3D subsonic formulation**  \n"
            "Isaac Figueira Miranda and Paulo Afonso de Oliveira Soviero  \n"
            "**Original research institution**  \n"
            "Instituto Tecnológico de Aeronáutica (ITA), Brazil  \n"
            "**Academic supervision**  \n"
            "Professor Paulo Afonso de Oliveira Soviero"
        )
        st.caption("CUVLM is independent scientific software, not an official project of ITA or ANAC.")
    if mode.startswith("3D"):
        from wing_laboratory import show_wing_lab

        show_wing_lab()
    else:
        show_airfoil_lab()


if __name__ == "__main__":
    main()
