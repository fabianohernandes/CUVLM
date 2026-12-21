# Development Status

## Milestone 01: foundation

- Package namespaces, optional dependency groups, smoke tests, documentation,
  and CI configuration are in place.
- The airfoil, wing, and common namespaces are placeholders. There is no
  numerical method, graphical application, benchmark result, or validation.

## Pending decisions and evidence

- Recover and privately verify the previous 3D Python implementation
  against the dissertation before integrating it.
- Inventory historical code and datasets privately; confirm ownership,
  provenance, and redistribution permissions before including anything.
- Select independently reproducible validation cases, inputs, units,
  reference data, and acceptance criteria after reviewing the sources.
- Confirm ownership and redistribution rights before choosing a project
  license. No final license or reuse permission is asserted.
- Establish and verify the intended Git repository and remote before
  publishing; review all files and ignored artifacts first.

## Milestone 02: historical Fortran reproduction blocked

Private CUALP materials were reviewed and the original source compiled.
Diagnostic runs of an I/O-only working copy were inconsistent and nonphysical;
no published case has been reproduced. See the
[review status](cualp-source-review.md) and the detailed private report in the
ignored `private_work/` directory.

## 2D incidence-step package integration

The verified numerical formulation is available through
`cuvlm.airfoil.indicial_response`. Package outputs match the retained private
regressions for the tested cases. The public tests exercise the piston
response, Mach 2 transient checkpoint, and steady Ackeret limit. See
[verification and limitations](validation.md) for the comparison and profile.

Original sources remain unchanged and private. The remaining work is to
confirm rights before redistribution, establish formal reference cases, and
resolve additional scientific ambiguities before extending the method.
The 3D method and future interface remain independent.

## Milestone 04: prescribed gusts

Sharp-edged, one-minus-cosine and minus-sine forcing use the same time
marcher and influence kernel as the incidence step. The sharp-edge curves
are close to selected thesis figures; finite-length curves differ at
the labeled gust length and are much closer at the length implied by archived
Fortran integer division. See [gust verification](validation.md#gust-figures-and-discrepancies)
for matched parameters, quantitative errors and outstanding questions.

## Harmonic translation

The solver supports uniform vertical translation at zero incidence through
the prescribed normal-velocity interface. Periodic lift fits are gated
by consecutive-cycle agreement. The package matches the principal trends
of the digitized subsonic and supersonic thesis lift curves without phase
or gain adjustments. See [harmonic verification](validation.md#harmonic-translation-figures-2729).
The historical Fortran oscillation branches are not equivalent to the
thesis's prescribed motion.

## Milestone 06: airfoil–vortex interaction

The prescribed-vortex model reuses the same aerodynamic solver and preserves
the CUALP launch and output clocks. Lift and leading-edge moment have been
compared with digitized thesis curves. Pressure distributions are available
but have only qualitative thesis support, not a numerical benchmark.
See [AVI verification](validation.md#airfoilvortex-interaction-figures-3438).

## Milestone 07: interactive laboratory

The optional [Streamlit laboratory](laboratory.md) runs all six 2D
cases through the public airfoil interface. It includes local resource
limits, reference presets, interactive load and pressure plots, and
CSV/JSON exports. The application is not deployed; neither 3D flow
nor quantitative pressure validation is provided.

## Milestone 08: attribution and 3D sources

Software citation and maintenance, 2D and 3D scientific authorship, and
historical CUALP development are credited separately. The [wing source
review](wing-source-review.md) initially used the 2005 COBEM paper and
the 2006 dissertation catalog and abstract.

## Milestone 09: 3D dissertation formulation

The [wing source review](wing-source-review.md) now uses the complete
Miranda dissertation. It identifies the semispan grid, signed midpoint
system, acoustic clipping and trailing-loop conventions, and the
dissertation's reference cases. It selected Fig. 4.9 as the first target
for recovery: unswept AR 6, Mach 0.5, 25×25 per semispan and
\(\Delta(Ut/c)=0.04\).

## Milestone 10: standalone 3D recovery

The privately supplied standalone solver was run unchanged and reproduced
Miranda's matched lift curves for the primary rectangular-wing case and
selected aspect-ratio and sweep studies. No solver was added to the package.
See [standalone verification](validation.md#standalone-3d-verification) for
the comparison scope and remaining sign, wake, and post-processing questions.

## Milestone 11: 3D package integration

The independent wing implementation separates the semispan geometry,
acoustic arrival, filament influences, wake history, and loads. It is
restricted to subsonic incidence steps on planar constant-chord wings.
The historical code was not copied; its provenance and redistribution
rights remain unresolved. The 2D library and Streamlit interface did not
change. See the [package verification results](validation.md#integrated-3d-verification)
for numerical agreement, resource measurements, and remaining validation.

## Milestone 12: numerical verification and performance

The 2D marcher now contracts the lag history without packing each active
history prefix and fills its dense lag array directly. The 3D solver
assembles the same pair coefficients in target-row blocks to bound
scratch storage. The aerodynamic equations, public APIs and the local
Streamlit interface are unchanged. See the [performance and verification
study](performance.md) for reproduction commands, measured tradeoffs and
recommended starting grids for a future public lab.

## Milestone 13: interactive 3D wing laboratory

The [local Streamlit laboratory](laboratory.md) now offers a separate
subsonic wing mode with rectangular and swept presets, full-wing panel
visualization, pressure slices and maps, load histories and CSV/JSON
exports. Both modes use the existing numerical APIs unchanged. The
original 25×25 wing reference remains offline. Public deployment and
independent local-pressure and moment validation remain open.

## Milestone 14: research-preview release preparation

The [0.2.0 readiness report](release.md) records the release audit,
clean-checkout verification, server limits, browser benchmarks and
publication procedures. Milestone 14B recorded the owner's rights
confirmation for the modern implementation and applied BSD-3-Clause to
the authorized scope. Existing Git author metadata is intentionally
preserved. Public release and hosting still require final approval,
history-scope review and private staging checks.
