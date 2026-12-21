# Validation

## Verification

The public test suite checks the initial piston response at Mach 0.5, 0.8,
and 2 and the following Mach 2 case on 40 panels with \(\Delta s=0.025\).
The Ackeret check applies to all sampled values from \(Ut/c=4\) through 5.

| Check | Expected lift per radian | Computed lift per radian |
|---|---:|---:|
| Initial piston response, Mach 2 | 2 | 2 |
| Independent transient checkpoint at \(Ut/c=1\) | 2.083937 | 2.083937168 |
| Ackeret steady limit | 2.309401077 | 2.309401077 |

In the integration run, complete time and lift arrays matched exactly for
three retained subsonic cases (Mach 0.5 on 50 and 100 panels, Mach 0.8 on
50 panels), three Mach 2 cases (40, 50 and 100 panels), and one sonic
compatibility check. The original arrays and source files remain private.
The sonic check establishes implementation compatibility only.

## Published comparisons and limitations

Private figure digitization provided additional comparisons, not tabulated
or experimentally validated reference data. At \(Ut/c=1\), the Mach 2
40-panel result is about 0.00049 below thesis Fig. 17b, which uses a
finite-speed gust to approximate a step. At the same time the Mach 2
50-panel result is about 0.00220 below the plotted 2007 Fig. 8 step curve.
Digitization uncertainty and unconfirmed reference discretizations limit
these comparisons. See [References](references.md).

Before claiming validation, establish matched tabulated cases, exact inputs
and tolerances, verify pressure distributions and additional Mach numbers,
and audit cone-boundary and endpoint handling. Because the fixed time step
depends on the panel count, grid changes are coupled space/time refinement,
not independent convergence evidence. No sonic/transonic accuracy is claimed.
Airfoil-vortex interaction is discussed separately below.

## Gust figures and discrepancies

The cases below match the identifiable thesis motion, Mach number, speed
ratio, gust amplitude (reference speed equal to \(U\)), and, for finite gusts,
the **labeled** length. The plotted setup does not establish panel count or
time step. The comparisons use 50 panels and the package's usual time step:
0.01 subsonic and 0.02 supersonic. Errors are in lift coefficient versus
digitized thesis numerical curves, not external-reference markers. The RMS
uses 201 uniformly spaced samples from 0.1 to 0.1 convected chords before
the end of each figure; the starts and ends of the plots are excluded.

| Figure | Profile | Mach | Ratio | \(2H/c\) | End \(Ut/c\) | Lift RMS error |
|---|---|---:|---:|---:|---:|---:|
| 17a | Sharp edge | 0.5 | 0.50 | — | 4 | 0.0602 |
| 17b | Sharp edge | 2 | 0.01 | — | 2.5 | 0.0065 |
| 17b | Sharp edge | 2 | 1 | — | 2.5 | 0.0082 |
| 18a | Sharp edge | 0.5 | 1 | — | 4 | 0.0683 |
| 18b | Sharp edge | 2 | 1 | — | 2.5 | 0.0086 |
| 22b | One minus cosine | 0.8 | 1 | 5 | 10 | 0.7232 |
| 23b | One minus cosine | 2 | 1 | 5 | 10 | 0.3475 |
| 24b | Minus sine | 0.8 | 1 | 5 | 10 | 0.5168 |
| 25b | Minus sine | 2 | 1 | 5 | 10 | 0.2910 |

Figure 18 comparisons cover lift (a and b), not center of pressure (c and d).
Figure 19 is a perspective pressure surface rather than a tabulated field.
Its front reaching the trailing edge near one convected chord is consistent
with the classic ratio-one case; the caption does not explicitly state the
ratio. At the two plotted Mach numbers, our last control point is first forced
at \(Ut/c=0.99\) and \(1.00\), respectively. At \(Ut/c=2.4\), the Mach 2
**computed** chordwise \(-\Delta C_p\) ranges from 2.30917 to 2.30940; the
subsonic section is strongly nonuniform. The [pressure plots](tutorials.md#calculate-gust-response)
are a qualitative comparison, not a pointwise Figure 19 reproduction.

The labeled-length discrete curves **are not reproduced**. The archived
Fortran assigns `Hraj=5/2`: both operands are integers, so standard Fortran
evaluates this as 2 before assignment, yielding \(2H/c=4\), not 5.
Running that source-implied length as a separate diagnostic yielded RMS
errors **0.0291, 0.0064, 0.0160, and 0.0051** for Figs. 22b, 23b, 24b,
and 25b, respectively. For example, the Fig. 23b peak is near \(Ut/c=2.65\);
the length-5 result peaks at 3.16, and the length-4 result peaks at 2.64.
This supports, but does not prove, that the plotted runs used the archived
effective length. The API still uses the caller's specified length. No
thickness correction or empirical adjustment is used. Confirm the original
input decks, panel counts, reference case definitions, and tabulated pressure.
The tests cover gust-front timing, input and support, zero forcing, piston
initialization, the exact ratio-zero step, the distinct finite-ratio initial
row, and supersonic finite-gust decay. Private figure extracts and comparison
overlays are not distributed with the package.

## Harmonic translation: Figures 27–29

The comparisons use \(k_r=0.3\), \(h_0/c=0.5\), zero starting displacement
phase, and the published Mach numbers. The figure-specific panel counts and
time steps were not established. We used 16 panels with the existing time
steps 0.03125 (subsonic) and 0.0625 (supersonic). Lift errors compare with
the digitized thesis *numerical total* at 301 times from \(Ut/c=0.6\)
through 14.9, avoiding the clipped startup in the low-Mach figures. No
time shift, gain correction, or parameter fit was applied.

| Figure | Mach | Lift RMS error | Maximum absolute error | Computed periodic amplitude | Lag vs velocity |
|---|---:|---:|---:|---:|---:|
| 27a | 0.2 | 0.01687 | 0.03512 | 1.33985 | +0.15° |
| 28a | 0.3 | 0.01696 | 0.02587 | 1.35649 | +1.15° |
| 28b | 0.8 | 0.01391 | 0.02130 | 1.51232 | +17.15° |
| 29a | 1.2 | 0.01065 | 0.01701 | 1.15805 | +28.38° |
| 29b | 2.0 | 0.00433 | 0.00814 | 0.66580 | +5.99° |

The reported amplitudes and lags are from separate late-time portions of
the computed runs, **not** from fits to the short thesis curves. The runs
end at \(Ut/c=42\), or about four periods. Comparing the final two
complete cycles at equal phases gave maximum lift differences of 0.000484,
0.000537, 0.002015, 0.000183 and 0.000116 in table order. Each is below
its acceptance bound, \(10^{-8}+0.005\) times the maximum absolute lift
of either cycle. Only after passing this test was the last cycle fitted.
At Mach 0.2, 0.3, 0.8, 1.2 and 2.0 the computed initial piston lift
is 6, 4, 1.5, 1 and 0.6, respectively.

The unshifted Theodorsen curve plotted in Fig. 27a gives RMS and maximum
differences of 0.20462 and 0.30935 on the same window. Fig. 27b shifts
that curve and was not used as a target. Fig. 30 is a cross-Mach summary;
it was not separately digitized.

On doubling the panel count to 32 (halving the time step), the Mach 0.8
amplitude and lag became 1.49179 and \(17.24^\circ\); at Mach 2 they
became 0.66774 and \(5.65^\circ\). This is a grid-sensitivity check,
not independent space/time convergence.

The plotted harmonic pressure sections are predictions since Figures
27–29 do not supply matched chordwise pressure data. In the 16-panel
runs at Mach 0.8 and 2, the largest panel-pressure differences between the
last two equal-phase cycles were 0.00994 and 0.00012, respectively, on
301 phase samples. The acceptance gate above applies to lift only.
Remaining requirements include the original panel/time-step settings,
tabulated lift and pressure, and independent grid/time convergence.
The digitized reference curves and comparison figures stay private.

## Airfoil–vortex interaction: Figures 34–38

The classical point-vortex case uses \(M=0.5\), \(\Gamma/(Uc)=0.2\),
\(h/c=0.25\), and \(\lambda=1\). Figures 35–37 use that geometry,
varying radius, Mach, and velocity ratio as indicated below. Figure 34b
uses \(M=0.714\), \(\Gamma/(Uc)=0.1767\), \(h/c=0.433\), and
\(\lambda=1\). Figures 36–37 are run as point-vortex cases; their
legends do not independently specify a core radius.

The table compares computed coefficients with numerical curves digitized
from the thesis vector plots. Use 16 panels with the existing time steps
(\(1/32\) subsonic, \(1/16\) at Mach 2). For each figure, interpolate both
curves onto 801 equally spaced times, excluding 0.2 from each end of
the plot. No gain, time shift, or parameter fit is applied. Long plot
windows can dilute the near-passage error, so the table also reports
maximum absolute coefficient error. All digitized material stays private.

| Figure | Comparison | RMS error | Maximum absolute error |
| --- | --- | ---: | ---: |
| 34a | Classical geometry, point vortex diagnostic | 0.00225 | 0.01201 |
| 34a | Classical geometry, \(R_c/c=0.15\) diagnostic | 0.00483 | 0.03083 |
| 34b | Jones geometry, point vortex | 0.00121 | 0.00336 |
| 34b | Jones geometry, \(R_c/c=0.15\) | 0.00117 | 0.00319 |
| 35 | \(R_c/c=0,0.15,0.30,0.60\), respectively | 0.00512, 0.00468, 0.00385, 0.00251 | 0.01099, 0.01004, 0.00822, 0.00511 |
| 36a | \(M=0.5\), \(\lambda=0.8,0.9,1,1.1,1.2,1.3\) | 0.00181–0.00191 | 0.01245–0.01571 |
| 36b | \(M=2\), same six ratios | 0.00074–0.00089 | 0.00807–0.00852 |
| 37a | \(M=0.5\), lift / leading-edge moment | 0.00325 / 0.00171 | 0.03347 / 0.01203 |
| 37b | \(M=2\), lift / leading-edge moment | 0.00209 / 0.00276 | 0.02199 / 0.02410 |

In the explicit point-vortex curve in Figure 35, computed lift extrema
are \(-0.22978,+0.11703\) on the comparison grid versus
\(-0.23400,+0.12756\) digitized. The positive peak is about 8.3% low.
Increasing the number of panels from 16 to 32 at the solver's coupled
time steps changes the classical native-grid minimum/maximum from
\(-0.22983,+0.11704\) to \(-0.22694,+0.10691\). At Mach 2 they change
from \(-0.09565,+0.06251\) to \(-0.09601,+0.06400\). This is a grid
sensitivity check, not a convergence claim; the finer subsonic run
does not improve the positive-peak match.

For \(\lambda=1\), the chord crossing is \(T=0\) to \(1\).
The computed 16-panel lift/moment reverse sign at about \(T=0.446/0.430\)
for Mach 0.5 and \(T=0.526/0.718\) for Mach 2. The corresponding
Figure 37 crossings are approximately \(0.544/0.502\) and
\(0.573/0.557\); notably, the Mach 2 moment reverses about \(0.16\)
later in CUVLM. At \(T=0.5\) both
solutions show mixed signs of \(-\Delta C_p\) along the chord; at
\(T=-1\) every panel is negative and at \(T=1.5\) every panel is positive.
Figure 38 qualitatively corroborates the subsonic pressure inversion,
but its perspective surface is not a quantitative pressure benchmark.
Mach 2 pressure sections are predictions. The center-of-pressure curve
is not used as a benchmark or returned by the API.

Figure 34a's prose mentions core regularization but does not state its
radius; neither diagnostic in the table resolves that ambiguity.
The independent CFD, indicial, and Jones symbols in Figure 34 were
not digitized; this is a comparison against the thesis numerical
curves, not independent validation. The residual load differences,
including the near-passage Mach 2 moment error, remain unresolved.

## Standalone 3D verification

The [dissertation source review](wing-source-review.md#published-reference-cases)
lists the published reference grids and the verification sequence.
The recovered standalone code was run for Fig. 4.9: unswept AR 6 at Mach 0.5, 25 chordwise
panels and 25 on each semispan, with \(\Delta(Ut/c)=0.04\).
The lift slope per radian was 8 initially, reached 3.773302 at \(Ut/c=1.08\),
and was 4.350229 at \(Ut/c=3\). Repeated runs produced identical saved
numerical arrays. Unshifted comparisons over \(0\le Ut/c\le3\) gave
RMS/max errors of 0.001916/0.014527 against Miranda and 0.241052/0.575825
against Vepa as plotted in the dissertation. Selected 8×8 runs from
Figs. 4.17 and 4.30 gave lift RMS errors of 0.00118–0.00181 against
Miranda. These are historical numerical comparisons, not pressure or
experimental validation.

The original script, comparison overlays, and detailed report remain
private. A separate experiment applied the dissertation's panel moment
rule at startup, changing only the first center-of-pressure value, not
lift or pressure. The original implementation was not altered.

## Integrated 3D verification

The independent package reproduces Fig. 4.9 at \(M=0.5\), AR 6,
no sweep, 25×25 panels per semispan, and \(\Delta T=0.04\).
Its lift slope is 8 at startup, 3.773302 at the minimum (\(T=1.08\)),
and 4.350229 at \(T=3\); the separate steady result is 4.692872.
All 76 sample times exactly match the saved standalone results.

| Package vs. standalone, Fig. 4.9 | Maximum absolute difference | Private regression tolerance |
|---|---:|---:|
| Transient lift slope | \(1.041\times10^{-7}\) | \(5\times10^{-7}\) |
| Panel pressure slope | \(6.146\times10^{-7}\) | \(5\times10^{-6}\) |
| \(X_{CP}/c\) | \(3.213\times10^{-9}\) | \(5\times10^{-8}\) |
| Steady panel pressure slope | \(5.996\times10^{-13}\) | \(5\times10^{-10}\) |

The transient results need not be bit-identical across implementations.
The maximum lift difference in the 10×10, 20×20, and 25×20 grid checks
was \(1.269\times10^{-7}\); the selected 30-degree 8×8 comparison agreed
to \(7.11\times10^{-15}\). The span-only comparison at 25 chordwise
panels gives 4.363704 at \(T=3\) for 20 semispan panels versus 4.350229
for 25. This is a sensitivity result, not evidence of grid independence.
The public tests exercise piston startup, pressure integration, acoustic
arrival, reflected wake influence, midpoint balance and the distinction
between steady and transient results. For full-history checks, set
`CUVLM_WING_REGRESSION_DIR` to the private Milestone 10 output directory
and run `python -m pytest tests/test_wing.py`; the tests read saved
arrays and do not execute or import the historical solver.

### Academic comparison tolerance

On the unshifted common time grid (spacing 0.005), accept the solver
value only if it lies within the minimum and maximum of the digitized
reference polyline over \(T\pm\delta T\), expanded vertically by
\(\delta C_{L,\alpha}\). The range includes all polyline vertices within
that time interval, and clips to the plotted domain. The allowance
converts 0.5 PDF point in each direction using the printed axes; it is
an extraction-resolution allowance, not a statistical confidence interval.
The steep startup naturally gets a wider lift tolerance than the near-steady
part. All eight Miranda traces passed pointwise with these allowances:

| Miranda figure | \(\delta T\) | \(\delta C_{L,\alpha}\) | Package RMS / max error |
|---|---:|---:|---:|
| 4.9 (primary) | 0.004041 | 0.005621 | 0.001916 / 0.014527 |
| 4.17 (AR 4, 6, 10) | 0.013299 | 0.006410 | 0.001477–0.001806 / 0.010659–0.012995 |
| 4.30 (sweep 0°, 15°, 30°, 45°) | 0.013383 | 0.003373 | 0.001176–0.001327 / 0.008689–0.010611 |

The larger Vepa discrepancy is reported separately, not used to set
tolerances. No curve was shifted or rescaled. The next validation targets
are independent Vepa data, digitized or tabulated pressure snapshots
and center-of-pressure traces, and wider studies of grid sensitivity
and the local wake convention. Agreement with the standalone pressure
output is a regression result, not academic or experimental pressure validation.

### 3D performance

Local Windows measurements with one BLAS thread, NumPy 2.5.5 and SciPy
1.18.1 include the steady and transient solves but not visualization.
The primary call took 35.01 s and the cumulative process peak working
set after the call was 324.0 MiB. The 20×20 and 25×20 calls through
\(T=3\) took 11.13 s and 21.07 s, respectively, with peak working sets
of 143.8 MiB and 226.4 MiB at those points in the same process.
The lag table alone costs \(8N_T(mn)^2\) bytes (226.5 MiB for Fig. 4.9),
plus coefficient assembly, solves, and outputs. These were Milestone 11
measurements, before the controlled [Milestone 12 benchmarks](performance.md).

## Performance profile

From the project root:

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python benchmarks\reproduce\profile_indicial.py
```

In a Windows run with Python 3.13.9 and NumPy 2.5.5, the median of five
unprofiled solves was about 5.0 s for Mach 0.5 (100 panels, \(Ut/c=2\))
and 0.19 s for Mach 2 (40 panels, \(Ut/c=5\)). In separate `cProfile` runs
the regular history contraction accounted for about 92% and 72% of
cumulative runtime, respectively. Timing depends on the NumPy version,
BLAS backend, and machine.

For \(K\) time steps and \(n\) panels the dense lag array takes \(8Kn^2\)
bytes in float64 (30.52 and 2.44 MiB in those cases). This is array storage,
not peak process memory. The regular history contraction does
\(O(K^2n^2)\) work; peak memory can also include temporary arrays during
stacking and contraction. No numerical changes were made for profiling.
