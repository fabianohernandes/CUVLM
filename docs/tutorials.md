# Tutorials

## Calculate an incidence step

```python
from cuvlm.airfoil import indicial_response

response = indicial_response(mach=2.0, panels=40, duration=5.0)
print(response.time[-1], response.lift_per_radian[-1])
```

`mach` is the positive freestream Mach number, `panels` is the number of
uniform chordwise panels, and `duration` is the requested end time in
\(Ut/c\). The solver rounds the requested duration to the nearest fixed
time step (ties to even), always including the initial piston response.

| Result field | Meaning |
|---|---|
| `time`, `time_step` | Sample times and step size in \(Ut/c\). |
| `panel_centers` | Positions measured from the trailing edge toward the leading edge, in chord units. |
| `potential_jump` | Incremental upper-minus-lower potential jump in unit-chord, unit-speed normalization for a unit incidence step. |
| `pressure_jump_per_radian` | Upper-minus-lower pressure coefficient jump per radian. |
| `lift_per_radian` | Integrated lift coefficient per radian at each time. |

Both jump arrays are indexed `[time, panel]`.

## Calculate a subsonic wing incidence step

```python
from cuvlm.wing import indicial_response

wing = indicial_response(
    mach=0.5,
    aspect_ratio=6,
    sweep_deg=0,
    chordwise_panels=25,
    semispan_panels=25,
    duration=3,
    time_step=0.04,  # optional; must equal 1/chordwise_panels
)
print(wing.lift_per_radian[-1], wing.steady_lift_per_radian)
```

The time unit is \(Ut/c\). `duration` must land on the time grid; zero
returns the piston startup sample. `aspect_ratio` uses full span and
area. `sweep_deg` measures aft leading-edge sweep from the spanwise line.
The mathematical input range is \(0<M<1\), but published comparisons
cover only selected conditions. The 3D coordinates differ from the
2D coordinates: \(x/c\) is downstream-positive from the root leading
edge, \(y/c\) is spanwise and \(z\) is positive down.

| Result field | Meaning |
|---|---|
| `time`, `time_step` | Sample times and step in \(Ut/c\). |
| `lattice` | Positive-semispan geometry: center arrays `x`, `y`, spacings `dx`, `dy`, and full-wing `area` in chord units. |
| `pressure_jump_per_radian` | Lower-minus-upper coefficient slope, indexed `[time, chord, span]`; mirror across the root for the whole wing. |
| `lift_per_radian`, `pitching_moment_per_radian` | Full-wing slopes; the moment is nose-up positive about the root leading edge. |
| `center_of_pressure_over_chord` | Chordwise center of pressure from the root leading edge, or NaN at zero net lift. |
| `steady_lift_per_radian`, `steady_pressure_jump_per_radian` | Separate steady lattice solution; the pressure array is indexed `[chord, span]`. |

These are slopes in the small-incidence approximation. To recover the
coefficient for a small step, multiply by its amplitude **in radians**.
The dense history has a 512 MiB estimated coefficient budget including an
assembly allowance. Use a smaller grid or shorter run if it is exceeded.
Local pressures and post-startup moments remain predictions.

```powershell
python examples\wing_indicial.py --case rectangular --output rectangular-wing.png
python examples\wing_indicial.py --case swept --output swept-wing.png
```

The example plots each transient against the separate steady calculation
and shows positive-semispan pressure at the final time. Neither example
changes the 2D lab.

## Run the examples

From the project root in the installed environment:

```powershell
python examples\mach_two.py
python examples\compare_indicial.py --output indicial-comparison.png
```

The plot compares Mach 0.5 and 0.8 subsonic runs with a separate Mach 2
supersonic panel. It uses solver output and analytical references only.

![Subsonic and supersonic lift curves with piston and Ackeret references](assets/indicial-comparison.png)

## Calculate gust response

```python
from cuvlm.airfoil import gust_response

sharp = gust_response(2.0, 50, 4.0, profile="sharp_edge", velocity_ratio=1.0)
cosine = gust_response(0.8, 50, 10.0, profile="one_minus_cosine", length=5.0)
sine = gust_response(2.0, 50, 10.0, profile="minus_sine", length=5.0)
```

`amplitude` defaults to 1 (reference gust speed divided by freestream
speed); `velocity_ratio` defaults to 1 (the gust convects with the flow).
Finite gusts require the full length \(2H/c\) and support only ratio 1.
The results expose the same time and panel coordinates as the incidence
step, plus `normal_velocity`, `potential_jump`, `pressure_jump`, and
`lift`. The last two are coefficients for the prescribed amplitude.
Use `normal_velocity_response` with a callable returning an array of
shape `(time.size, panels)` for custom forcing on the same grid.

```powershell
python examples\compare_gusts.py --output-dir docs\assets
```

The plots use unit reference amplitude and 50 panels. The pressure panels
plot \(-\Delta C_p\) with chord distance increasing from the **leading**
edge, so that their plot axis is reversed relative to the solver's panel order.

![Sharp-edged, one-minus-cosine and minus-sine lift histories](assets/gust-lift.png)

![Sharp-edge pressure histories and chordwise pressure at selected times](assets/gust-pressure.png)

## Calculate harmonic translation

```python
from math import degrees

from cuvlm.airfoil import harmonic_response

motion = harmonic_response(2.0, 16, 42, reduced_frequency=0.3, heave_amplitude=0.5)
periodic = motion.periodic_lift(rtol=0.005)
print(periodic.amplitude, degrees(periodic.phase_lag) if periodic.phase_lag is not None else None)
```

`heave_amplitude` is \(h_0/c\), `reduced_frequency` is \(\omega c/(2U)\),
and `phase` sets the initial displacement phase in radians (default zero).
`motion.displacement` holds \(h/c\); `motion.response` contains the time,
forcing, lift, and pressure histories. `periodic_lift()` reports the fit, fit
window, measured cycle difference and allowed tolerance. It raises
`ValueError` if the history is too short, the time grid is too coarse, or
the last two cycles disagree. Increase duration to study a long transient;
do not simply loosen the tolerance to make it pass.

```powershell
python examples\compare_harmonic.py --output-dir docs\assets
```

The example shows the startup and final accepted lift cycle, and
\(-\Delta C_p\) at four phases of that cycle. Chordwise plot positions
are measured from the leading edge.

![Harmonic startup and periodic lift at Mach 0.8 and 2](assets/harmonic-lift.png)

![Chordwise harmonic pressure at different velocity phases](assets/harmonic-pressure.png)

## Calculate airfoil–vortex interaction

```python
from cuvlm.airfoil import avi_response

case = avi_response(
    mach=0.5, panels=16, end_time=6,
    circulation=0.2, vertical_offset=0.25, velocity_ratio=1.0,
)
print(case.time[-1], case.response.lift[-1], case.pitching_moment_le[-1])
```

`end_time` and `time` use the archived clock, starting at \(-30\).
The shared response's `time` starts at launch (\(s=0\)).
`vortex_position` is left-positive from the trailing edge.
`response.pressure_jump` gives upper-minus-lower pressure at every
panel and time; `core_radius=0` selects point-vortex forcing.

```powershell
python examples\compare_avi.py --output-dir docs\assets
```

![AVI lift and leading-edge moment for subsonic and supersonic flow](assets/avi-loads.png)

![AVI chordwise pressure before, during, and after the vortex passage](assets/avi-pressure.png)

These are solver outputs, not digitized thesis overlays. See
[AVI verification](validation.md#airfoilvortex-interaction-figures-3438)
for quantitative load comparisons and the limits of the pressure evidence.
