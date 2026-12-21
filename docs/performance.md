# Numerical verification and performance

CUVLM was created and is maintained by Fabiano Hernandes. The original
2D formulation is by Hernandes and Paulo Afonso de Oliveira Soviero; the
original 3D subsonic formulation is by Isaac Figueira Miranda and Soviero.
This study changes neither formulation nor any published comparison
tolerance. See the [scientific evidence](validation.md).

## Reproduce the measurements

Use the installed environment from the project root. Keep the unoptimized
package in a separate checkout or source directory. Use a fresh output
directory for each stage; the first command records the baseline when
`PYTHONPATH` points to that snapshot:

```powershell
$env:PYTHONPATH = 'C:\path\to\baseline\src'
python benchmarks\reproduce\solver_performance.py --output private_work\perf-before --profile
Remove-Item Env:\PYTHONPATH
python benchmarks\reproduce\solver_performance.py --output private_work\perf-after --baseline private_work\perf-before --profile
```

Use `--help` for the extra cases and for `--repeats` and `--threads`.
Each timing is the median of three fresh workers with one BLAS thread
unless stated otherwise. The stopwatch excludes package imports, saving,
and plotting; peak process working set includes imports and is read
before saving. Profiling is a separate `cProfile` pass and is not included
in the benchmark medians. JSON records all runs, inputs, and versions;
NPZ snapshots include every public result field. Measurements below are
from Windows on a Ryzen 5 5600GT, Python 3.13.9, NumPy 2.5.5 and SciPy
1.18.1. Runtimes vary with contention and are not latency guarantees.

## 2D optimizations

The previous `einsum(..., optimize=True)` packed the lag and source
axes at each step on the measured NumPy version. Incidence profiling
at 80 panels spent 6.19 s of 6.52 s in this contraction, versus
0.26 s building influences. A single inverse of the unchanged current
matrix is already reused; its cost was below profile resolution at
these grids. The new direct contraction evaluates the same history sum.
Separately, filling the dense lag array in place avoids holding a list
of individual lag arrays while stacking them. Neither the influence
coefficients nor the supersonic singular-history term was changed.

| Case | Baseline s / MiB | Direct contraction only s / MiB | Also preallocated s / MiB |
|---|---:|---:|---:|
| Incidence, \(M=.5\), 80 panels, \(T=5\) | 7.806 / 133.32 | 1.536 / 131.95 | 1.248 / 93.07 |
| Incidence, \(M=2\), 80 panels, \(T=5\) | 1.642 / 94.27 | 0.434 / 92.38 | 0.433 / 73.22 |
| AVI, \(M=.5\), 20 panels, end time 6 | 0.936 / 62.97 | 0.202 / 61.67 | 0.198 / 57.39 |
| AVI, \(M=.5\), 40 panels, end time 6 | 22.310 / 129.50 | 4.684 / 124.65 | 4.692 / 89.24 |

AVI includes the original launch at \(-30\), with
\(\Gamma/(Uc)=0.2\), \(h/c=0.25\), and \(\lambda=1\).
The preallocation did not change results relative to direct contraction
alone. Across all six measured 2D cases the largest absolute changes
were \(2.78\times10^{-16}\) in potential jump,
\(2.92\times10^{-13}\) in pressure, \(1.07\times10^{-14}\) in lift,
and \(9.29\times10^{-16}\) in AVI pitching moment. Time, geometry,
imposed forcing, and vortex trajectory were unchanged. A sequential
lag-sum test checks nonuniform forcing in both Mach branches.

## 3D optimization

The solver already assembles one matrix per age and reuses a single
LU factorization of the current matrix. The mesh remains symmetric and
the dense history and LU solve are unchanged. In the baseline Fig. 4.9
profile, matrix construction accounted for 27.85 s of the 28.28 s march,
including 10.99 s in arrival calculations and 5.75 s in acoustic clipping.
The history loop and other exclusive march work took 0.40 s; LU
factorization and the 75 solves took 0.005 s and 0.021 s respectively.
Row-blocked coefficient
assembly bounds the edge intermediates to roughly 32,768 target/source
pairs per block, rather than a full \(N^2\) grid of temporary values.
The signs, age, acoustic endpoints and edge accumulation order for each
pair are unchanged. Tests force multiple blocks and verify equality of
every pair coefficient on both rectangular and swept lattices.
For the primary case, profiled influence assembly fell to 11.40 s.

| Wing case | Baseline s / MiB | Blocked assembly s / MiB |
|---|---:|---:|
| Rectangular, \(M=.5\), AR 6, 25×25, \(T=3\) | 26.008 / 322.70 | 11.503 / 289.48 |
| Rectangular, 25×20, \(T=3\) | 19.110 / 225.62 | 7.493 / 204.44 |
| Rectangular, 25×25, \(T=1\) | 4.721 / 167.20 | 2.648 / 139.03 |
| Rectangular, 10×10, \(T=3\) | 0.152 / 55.72 | 0.134 / 55.68 |
| Swept, \(M=.8\), AR 6, 30°, 8×8, \(T=10\) | 0.197 / 55.93 | 0.177 / 55.72 |

Wing grids are per semispan. All saved result fields for these five
checks were exactly equal, including transient pressure, lift, moment,
center of pressure, and steady pressure and lift. All eight published
Miranda lift traces passed the unchanged pointwise comparison tolerance.
The 25×25 history still needs 226.5 MiB for coefficient storage alone.

Four-thread runs on the optimized checkout took 1.029 s for the
80-panel incidence, 0.178 s for 20-panel AVI, 0.182 s for the swept
wing, and 0.129 s for the 10×10 rectangular wing. Results remained
within the benchmark's numerical checks. These are small, mixed
differences from the one-thread runs, not evidence that increasing
threads consistently helps; the dominant operations here are NumPy
array kernels and the direct history contraction.

## Scaling and numerical checks

Let \(N\) be the number of 2D panels or the number of solved 3D
semispan panels, and \(S\) the number of marched steps. The influence
history uses approximately \(8SN^2\) bytes (3D stores the current
matrix as well). Assembly scales with \(SN^2\); the retained direct
history costs \(O(S^2N^2)\); factorization or inversion is \(O(N^3)\)
once, and each subsequent solve is \(O(N^2)\).

- **2D coupled refinement:** The \(M=.5\) incidence test from 40 to
  80 panels halves \(\Delta T=1/(2N)\) at the same end time. The
  \(T=5\) slope changes from 6.094810 to 6.077877 per radian; the
  RMS/max difference on the coarse time samples is 0.043459/0.085814.
  At 80 panels, shortening the window from 5 to 2.5 changes runtime
  from 1.248 to 0.401 s and peak memory from 93.07 to 72.96 MiB without
  changing the time step. A shorter window is not temporal refinement.
- **AVI coupled refinement:** Doubling 20 to 40 panels at the same
  end time changes the minimum lift from \(-0.228650\) to \(-0.226278\);
  the coarse-sample RMS/max differences are 0.001367/0.009359 in lift
  and 0.001163/0.009340 in moment. It more than doubles latency:
  panel count and AVI's long history interact.
- **3D coupled and independent refinement:** At Mach 0.5, AR 6,
  at \(T=3\) the 10×10 and 25×25 results are 4.454208 and 4.350229
  per radian; span-only refinement from 25×20 to 25×25 at
  \(\Delta T=.04\) changes the result from 4.363704 to 4.350229.
  The original formulation ties chord spacing to the time step.
  These finite differences do not establish grid independence.

The expanded checks include independent quadrature of the clipped
side-filament integral, split at the original trailing edge. Both parts
sum to the analytical endpoint difference using one parent impulse age.
This verifies the implementation of the adopted convention, not a
separate physical birth law for newly extended wake material. Existing
checks cover zero pre-arrival influence and partial/full arrival, mirror
symmetry, full-wing pressure integration, uniform piston startup,
the startup centroid, and the moment/center-of-pressure identity.
This does not independently validate local pressure, moments, or the
wake. The academic plots retain the established [pointwise extraction
tolerances](validation.md#academic-comparison-tolerance).

## Future public lab

Keep the current 2D limits (1,600 steps and three million lag values)
until service-level measurements are available. For example, AVI with
20 panels through \(T=6\) takes 1,440 steps, while 40 panels needs 2,880
and exceeds both current limits even after optimization. For a first
wing UI, offer a small 8×8 grid and a 10×10 rectangular preview through
three convected chords; reserve the 25×25 reproduction for offline use
or a separately budgeted queue. Preflight both dense storage and work:
cap steps and \(S(N^2)\) for memory and account for \(S^2N^2\) in
latency estimates. Keep workers single-threaded as a starting point,
enforce process-level memory and concurrency limits, and benchmark
rendering and downloads separately. These are starting constraints,
not capacity guarantees; the Streamlit interface was not changed.
