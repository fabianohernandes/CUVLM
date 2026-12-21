# Interactive Laboratory

Choose **2D Airfoil Aerodynamics** or **3D Wing Aerodynamics** in the
sidebar. The 2D lab runs six cases: incidence step,
sharp-edged gust, one-minus-cosine gust, minus-sine gust, harmonic heave,
and airfoil–vortex interaction (AVI). The 3D lab runs the subsonic
incidence-step response of a symmetric planar constant-chord wing.
Both call the installed CUVLM library without adding an aerodynamic model.

CUVLM was created and is maintained by Fabiano Hernandes. The original
2D formulations and CUALP development are by Hernandes and Paulo Afonso
de Oliveira Soviero; the original 3D subsonic formulation is by Isaac
Figueira Miranda and Soviero. The research was conducted at the Instituto
Tecnológico de Aeronáutica (ITA), Brazil, under Professor Soviero's academic
supervision. CUVLM is not an official project of ITA or ANAC.
See [scientific and software credits](references.md).

## Run locally

From the project root, using the existing virtual environment:

```powershell
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m streamlit run app\laboratory.py --server.address 127.0.0.1
```

Use Python 3.13 for the pinned requirements. On Unix-like systems use
`.venv/bin/python` and `app/laboratory.py`.
Open the loopback URL printed by Streamlit. Stop with Ctrl+C.
The numerical library can still be installed and used without the app extra.

## Run and inspect a 2D case

1. Select an aerodynamic case and choose **Custom** or one of its
   reference presets. The form only shows the inputs for that case.
2. Select **Run simulation**. Editing parameters, changing presets, or
   moving the time slider does not integrate the solver. If a submission
   fails, the last completed run remains visible with its own inputs.
3. Use **Load histories** for lift and, for AVI, leading-edge moment.
   The positive moment sign follows CUALP: upward load aft of the leading
   edge contributes positively.
4. In **Pressure & geometry**, select a sample index to see its actual
   nondimensional time and chordwise pressure. Plots use distance aft of
   the leading edge and display \(-\Delta C_p\); incidence-step
   coefficients are per radian. The geometry shows the sampled heave
   displacement or AVI vortex position and trajectory, or a schematic
   of the gust-front position and chord coverage.
5. In **Export**, select CSV or JSON, select **Prepare download**, and
   download the file. CSV has one row per time and panel, with submitted
   inputs and scalar histories repeated. JSON stores the time and panel
   axes separately, with panel fields shaped `[time][panel]`. Both export
   the solver's upper-minus-lower `pressure_jump` (per radian for the
   incidence step) and its left-positive panel coordinates from the
   trailing edge, not the signs and axes used for the plots.

## 2D limits and scientific interpretation

- The lab admits Mach 0.1–0.95 and 1.05–5. It rejects the intervening
  near-sonic range; the admissible range is an interface guardrail, not a
  claim of validation at every Mach number.
- Use 4–96 panels. Before allocating solver history, the lab rejects runs
  above 1,600 conservatively estimated time steps or 3 million values in
  the dense lag kernels (about 23 MiB for one `float64` history copy,
  before other arrays). Runtime also grows with history
  length; reduce the duration or panel count for quicker runs.
- The time step is set by the selected panel count and Mach regime, so
  changing the panel count also changes the time resolution. The final
  sample is rounded to the nearest grid time, and the result displays the
  actual sampled interval. AVI always starts at archived \(Ut/c=-30\);
  the budget includes that entire launch-to-encounter history.
- Finite gusts use velocity ratio 1 and positive length. For sharp-edged
  gusts, ratio 0 is the instantaneous-front limit. AVI requires positive
  convection ratio and positive offset below the chord. The solver is a
  linearized thin-airfoil model; normalized unit forcing and source
  amplitudes should not be read as evidence of large-disturbance accuracy.
- Presets reproduce documented inputs or an analytical check, not a
  reference dataset. Their captions report prior evidence from
  [verification](validation.md), including the mismatch for the printed
  finite-gust length. No digitized curves are served. Pressure sections
  are solver predictions, not quantitatively validated distributions.

## Run and inspect a 3D wing

1. In the sidebar, select **3D Wing Aerodynamics — Miranda and Soviero**.
   Choose a preset or edit Mach, full-wing aspect ratio, aft sweep,
   chordwise panels, panels per semispan and duration \(T=Ut/c\).
   The formulation fixes \(\Delta T=1/m\) for \(m\) chordwise panels.
   Duration must be a whole number of steps. A zero-duration run gives
   the piston startup sample and a separate steady result.
2. Read the preflight estimate, then select **Run wing simulation**.
   Invalid or oversized settings disable Run. A previous successful
   result remains visible with its own inputs. Changing presets, time
   or section controls and preparing downloads does not rerun the solver.
3. Use **Load histories** for lift slope, pitching-moment slope and center
   of pressure. The dashed lift reference is the **separate steady
   calculation**, not the final transient sample. Coefficient slopes
   are per radian of incidence. The 3D moment is nose-up positive
   about the root leading edge, unlike the 2D AVI moment convention.
   Center of pressure is measured from that root origin and is
   undefined at zero net lift.
4. **Wing lattice** shows the actual staggered rectangles and panel
   centers across both semispans. In **Pressure**, select the time index
   and read its \(Ut/c\) value. The map and both slice charts show
   piecewise constant panel values, with no interpolation. The
   chordwise slice selects a signed span station; the spanwise slice
   selects a local chord fraction, not a fixed global \(x/c\) on a
   swept wing. These views use \(x/c\) positive downstream from the
   root leading edge, \(y/c\) signed across the span, and \(z/c\) positive
   downward. The pressure jump is **lower minus upper, per radian**.
5. In **Export**, choose CSV or JSON and select **Prepare wing download**.
   Both include inputs (including the fixed timestep), geometry, full
   transient fields, loads and the separate steady result. CSV uses one
   row per time and full-wing panel, with repeated histories and steady
   data. JSON geometry and steady pressure have dimensions
   `[chord][span]`, transient pressure is `[time][chord][span]`, and span
   runs from negative tip to positive tip. Undefined center of pressure
   is blank in CSV and `null` in JSON.

| Wing preset | Interactive setup | Publication comparison |
|---|---|---|
| Rectangular | Mach 0.5, AR 6, 0°, 10×10 per semispan, \(T=3\) | Reduced preview of Fig. 4.9: original 25×25, \(\Delta T=0.04\) |
| Swept | Mach 0.8, AR 6, 30°, 8×8 per semispan, \(T=10\) | Published Fig. 4.30 discretization, \(\Delta T=0.125\) |

Use the [offline wing example](tutorials.md#calculate-a-subsonic-wing-incidence-step)
to run the original 25×25 case. No reference curves or source materials
are served. Local pressure, post-startup moment and center of pressure
are predictions and have not been independently validated.

### Wing preflight limits and local measurements

The wing UI admits Mach 0.10–0.95, AR 2–10, aft sweep 0–45°,
4–10 panels in each direction and \(0\le T\le10\).
It also caps the step count at 96 and the history work estimate
\(N^2 S(S+1)/2\) at 25 million pair contributions, where \(N\) is the
number of semispan panels and \(S\) is the number of marched steps.
The estimated memory cap is 144 MiB. The estimate includes a 112 MiB
process allowance and additional allowances for the dense lag array,
working buffers and one full-wing export. It is not a measured or
enforced OS limit and does not model concurrent sessions.
The [verification record](validation.md#integrated-3d-verification) and
[solver benchmarks](performance.md) distinguish numerical evidence
from performance constraints.

| Local run | Solver | Run click through chart generation | Peak after CSV preparation | Estimated memory |
|---|---:|---:|---:|---:|
| Rectangular preview | 0.115 s | 0.233 s | 107.1 MiB | 121.3 MiB |
| Swept | 0.201 s | 0.298 s | 109.8 MiB | 125.0 MiB |

These were Milestone 13 measurements before process isolation: single
Windows AppTest process per case, one BLAS thread, no browser or network
time. CSV sizes were 1.26 and 2.18 MB. The
[release checklist](release.md#server-resource-limits) describes the
independent server limits added for Milestone 14. See the
[local browser measurements](release.md#local-browser-and-concurrency-measurements)
for end-to-end rendering, concurrency and download timings after isolation.

## Run the application tests

To run the local Streamlit interaction tests after installing the `app`
and `dev` extras:

```powershell
.\.venv\Scripts\python -m pytest -q tests\test_laboratory.py tests\test_lab_resources.py
```
