# CUVLM: A Practical Study

CUVLM (Compressible Unsteady Vortex Lattice Method) is a Python research
preview for reproducing published calculations of how lift builds up after
a change in incidence, motion, or inflow. It began with the recovery and
verification of a thin-airfoil solver and grew to include an independent
implementation of a published subsonic thin-wing method.
**Fabiano Hernandes created and maintains CUVLM.**

## What it can do

| Model | Capabilities |
|---|---|
| 2D thin airfoil | Incidence step; sharp-edged, one-minus-cosine and minus-sine gusts; harmonic heave; and airfoil–vortex interaction. Subsonic and supersonic calculations within the documented case limitations. |
| 3D thin wing | Subsonic incidence steps on symmetric, planar, constant-chord wings, including aft sweep. Reports transient lift, panel pressure, moment and center of pressure, plus a separate steady calculation. |
| Interactive laboratory | Runs the six 2D cases and small 3D wing cases locally, with browser plots and CSV/JSON exports. The full 25×25-per-semispan benchmark runs offline. |

## Install and run

Python 3.10 or later is required for the numerical package. For the
reproducible lab environment, use **Python 3.13** and the pinned lab
requirements. From the project root on Windows:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m streamlit run app\laboratory.py --server.address 127.0.0.1
```

On Unix-like systems use `python3.13 -m venv .venv`, `.venv/bin/python`,
and `app/laboratory.py`. For the library only, run `-m pip install .`
with your virtual environment's Python instead of installing the lab
requirements. See [Getting Started](docs/getting-started.md) for test
and documentation commands.

```python
from cuvlm.airfoil import indicial_response as airfoil
from cuvlm.wing import indicial_response as wing

foil = airfoil(mach=2.0, panels=40, duration=5.0)
rectangular = wing(mach=0.5, aspect_ratio=6, sweep_deg=0,
                   chordwise_panels=10, semispan_panels=10, duration=3)
print(foil.lift_per_radian[-1])
print(rectangular.lift_per_radian[-1], rectangular.steady_lift_per_radian)
```

See the [tutorials](docs/tutorials.md) and [laboratory guide](docs/laboratory.md)
for executable examples, export formats and sign conventions.

| 2D incidence-step laboratory | 3D swept-wing pressure laboratory |
|---|---|
| [![2D pressure and chord](docs/assets/lab-airfoil.png)](docs/assets/lab-airfoil.png) | [![Mirrored wing pressure and panel slices](docs/assets/lab-wing.png)](docs/assets/lab-wing.png) |

## Evidence and limits

The 2D Mach 2 incidence calculation matches the piston startup and
Ackeret steady limit. At Mach 2, 40 panels give a lift slope of 2.083937
per radian at $Ut/c=1$. The 3D Mach 0.5, AR 6 rectangular 25×25 run
gives 8 initially and 4.350229 at $Ut/c=3$; its independent steady
lattice calculation gives 4.692872. The lift-history RMS difference
from Miranda's digitized Fig. 4.9 curve was 0.001916 per radian.
Agreement with Vepa's curve as plotted by Miranda was poorer.

These are analytical and published numerical **verification** results,
not experimental validation. See [verification and discrepancies](docs/validation.md)
for finite-gust mismatches, harmonic periodicity checks, AVI comparisons,
and grid sensitivity. Both solvers use linearized thin-surface models.
The lab excludes sonic and transonic flow; the 3D solver is subsonic
only. Grid independence is not established. Local pressures, 3D
post-startup moments and center of pressure are predictions where
independent validation is absent. This software is not an engineering
certification tool.

## Credit, citation and permissions

The original research was conducted at the **Instituto Tecnológico de
Aeronáutica (ITA), Brazil**, under the academic supervision of Professor
Paulo Afonso de Oliveira Soviero. CUVLM is an independent personal research
software project, not an official project of ITA or ANAC.

- **Original 2D formulations and historical CUALP development:**
  Fabiano Hernandes and Paulo Afonso de Oliveira Soviero.
- **Original 3D subsonic formulation:** Isaac Figueira Miranda and
  Paulo Afonso de Oliveira Soviero. See the [3D source review](docs/wing-source-review.md).
- **Modern CUVLM software:** created and maintained by Fabiano Hernandes.
  The laboratory runs the modern Python package; archived source files
  are not distributed. See the [2D provenance review](docs/cualp-source-review.md#recovered-python-baseline)
  for the distinction between scientific attribution and code rights.

Cite the version used via [CITATION.cff](CITATION.cff) and cite the
applicable [original scientific publications](docs/references.md).
The modern Python implementation and authorized original supporting
materials are licensed under [BSD-3-Clause](LICENSE). Historical Fortran
and Python artifacts, academic publications and PDFs, private source
materials and datasets, and uncleared third-party material are not
covered by this grant. Dependencies retain their own licenses. See the
[license scope and v0.2.0 Research Preview checklist](docs/release.md#license-scope).
