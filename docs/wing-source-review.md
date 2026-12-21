# 3D source review: subsonic thin-wing indicial response

The original 3D formulation is credited to **Isaac Figueira Miranda and Paulo
Afonso de Oliveira Soviero**. This review uses Miranda's complete 2006 ITA
dissertation, with Soviero as adviser. Chapter, page, figure, and equation
numbers below refer to that dissertation unless identified as COBEM 2005.
The [references](references.md#3d-subsonic-wing-formulation) distinguish the
dissertation, the joint conference paper, and the modern CUVLM software.
Milestone 11 implemented the equations independently in CUVLM; see the
[wing tutorial](tutorials.md#calculate-a-subsonic-wing-incidence-step).
The dissertation and the recovered standalone code remain private and
unchanged. No historical code was copied into the package.

## Physical model and coordinates

| Topic | Dissertation source | Formulation |
| --- | --- | --- |
| Flow and motion | §§2.1–2.3 and 2.6, pp. 25–35, 38; Figs. 2.1–2.2 | Inviscid, irrotational, isentropic flow; small perturbations about a uniform subsonic stream. A rigid, flat, zero-thickness, untapered wing starts at zero incidence and is subjected at \(t=0\) to a small, spatially uniform incidence step without rotating the lattice. This is not a gust front propagating along the chord. |
| Axes and planform | §2.1 and Fig. 2.1, p. 25 | Origin at the root leading edge, \(+x\) downstream with \(U\), \(y\) spanwise, \(+z\) down. The wing lies in \(z=0\), its symmetry plane is \(y=0\), and its tips lie at \(y=\pm s\), where \(s\) is the source's **semispan**. Sweep is the planform angle from the spanwise line; Fig. 3.13 represents sweep by streamwise-staggered rectangular strips. |
| Boundary condition | §2.5, p. 37, Eq. (2.40) and Fig. 2.3 | Tangency (no penetration). The induced normal velocity in this boundary-condition sketch balances the incident normal component, \(W_P=U\alpha\) in the figure's directions. Use the signed midpoint balance below to interpret the history terms; the sketch alone does not determine the kernel signs. The singularity solution supplies the undisturbed far-field behavior. |

Let \(a=a_\infty\), \(M=U/a\), and \(\phi'\) be disturbance potential. The
linearized compressible potential equation (2.29)–(2.30) is equivalently

\[
(\partial_t+U\partial_x)^2\phi'=a^2\nabla^2\phi'.
\]

The pressure jump convention in §§2.4 and 3.1 is **lower minus upper**.
With \(\delta\phi'=\phi'_{\mathrm{lower}}-\phi'_{\mathrm{upper}}\),
Eq. (2.39) gives
\(\Delta C_p=-2(\partial_t+U\partial_x)\delta\phi'/U^2\).
In particular, positive lift initially requires a **negative** potential
jump. Do not copy the 2D CUVLM coordinate, pressure sign, time grid, or
supersonic history correction into this subsonic formulation.

## Lattice, wake, and time marching

**Grid (pp. 62–65, Fig. 3.13, Eqs. 3.30–3.32).** The notation \(m\times n\)
means \(m\) chordwise panels by \(n\) **on each semispan**:
\(\Delta x=c/m\), \(\Delta y=s/n\). There are \(N=mn\) unknowns after
symmetry reduction and \(2N\) physical panels. Collocation is at each
rectangle's center. On the solved semispan the indices run root-to-tip
within a chordwise row, then advance downstream to the next row.
Each matrix column includes **both** the direct and reflected source
panels, with equal jump strengths but different distances and consistently
oriented edges. Do not double one semispan's influence in place of
evaluating its mirror. The reference area for the constant-chord full wing
is \(S=2sc\) and \(AR=(2s)^2/S\).

**Clock and startup (pp. 43–45, 64–69, Eqs. 3.6–3.9, 3.32).** Use
\(\Delta t=\Delta x/U=c/(Um)\); denote convected time by \(T=Ut/c\)
to distinguish it from semispan. The grid interval is \(\Delta T=1/m\).
An impulse is generated at \(t_k=k\Delta t\); for \(k\ge1\) enforce
tangency at \((k+\tfrac12)\Delta t\). The age of impulse \(\ell\) in
that solve is \((k-\ell+\tfrac12)\Delta t\). The history is empty before
the step. Initialize each panel directly by linear piston theory:
\(q_i^0=-2aU\alpha\Delta t\), where \(q_i^k\) is the new jump increment,
not the entire accumulated jump. The initial circulatory pressure
contribution is zero; the uniform pressure jump is \(4\alpha/M\), hence
\(C_{L_\alpha}(0)=4/M\) per radian.

**Wake (pp. 45–46, 61–66, 69–70, Figs. 3.4 and 3.14–3.16).**
Replace each constant doublet increment by its oriented perimeter with
signed strength \(\Gamma=q_j^\ell\). Adjacent opposing edges can cancel.
For interior panels both transverse edges stay fixed. For the last
row, \(j=(m-1)n+1,\ldots,N\), the rear transverse filament of each new
increment is free and travels downstream from its birth position at
\(U\); the side filaments in Fig. 3.16 lengthen to connect it. The upstream
transverse edge stays fixed. The free edge has already traveled
\(\Delta x/2\) at its first midpoint evaluation and one \(\Delta x\)
per subsequent step. Released strength is conserved, and each impulse's
loop accounts for the opposite-sense starting vorticity (Kelvin
bookkeeping). Do not translate every panel ring bodily into the wake.
No induced wake convection, roll-up, or truncation rule is specified.

**March (pp. 68–69, Eqs. 3.39–3.41).** The printed Eq. (3.40)
separates the current unit-jump influence matrix \(A_0\) from all
previous increments as follows:

\[
\left(A_0-\frac{I}{2a\,\Delta t}\right)\boldsymbol q^k
= U\alpha\,\mathbf 1
+\sum_{\ell=0}^{k-1} A_{k-\ell}\boldsymbol q^\ell .
\]

Here \(A_r\) denotes the paired-semispan velocity per unit jump from a
source aged \((r+\tfrac12)\Delta t\) in the unchanged geometry. The
first term is the same at every marching step; the sum is recomputed
from the age and strength of each prior source. The prose after Eq.
(3.39) switches the time labels for source and observation; the stated
midpoint schedule and the history sum in Eq. (3.40) distinguish them.
In dimensional units \(A_r\) and \(1/(2a\Delta t)\) have units of inverse
length. Scaling velocity by \(U\) and jumps by \(Uc\) gives the
nondimensional piston diagonal \(-M/(2\Delta T)\). A change of sign
convention in recovered code is acceptable only if the RHS, history,
circulation, and pressure are transformed consistently.

Milestone 10 found a printed sign ambiguity: moving the current
influence term from Eq. (3.39) to the left gives a subtraction if the
same signed coefficient in Eq. (3.41) is used. Eq. (3.40) prints an
addition. The recovered code uses loading potential \(\mu=-q\);
transforming it back gives \((-D-K_0)q^k=U\alpha+\sum_{\ell<k}K_{k-\ell}q^\ell\),
where \(D=1/(2a\Delta t)\) and \(K_r\) is its age-dependent loading kernel.
This is consistent with the rearrangement of Eq. (3.39) and reproduces
the matched historical lift curve. No sign change to the recovered
code was needed.

## Acoustic causality and filament influences

**Arrival (pp. 51–53, Eqs. 3.14–3.17).** For displacement from a birth
point to the target \(\mathbf r=(h,d_y,0)\), the causal arrival time
\(\tau\) solves \(\|\mathbf r-U\tau\,\mathbf e_x\|=a\tau\). For \(0<M<1\)
the nonnegative root of the geometric Eq. (3.15) is

\[
\tau=\frac{\sqrt{a^2 h^2+(a^2-U^2)d_y^2}-Uh}{a^2-U^2}.
\]

Use Eq. (3.15) as the reference: the printed Eq. (3.16) appears to
square a term that already contains \(d_y^2\), which is dimensionally
inconsistent. The derived root recovers \(h/(a+U)\) for a downstream
on-axis target and \(|h|/(a-U)\) upstream. The arrival time is distinct
from the observation age \(b=t_{\mathrm{obs}}-t_{\mathrm{birth}}\).

**Effective endpoints (pp. 56–60, Eqs. 3.20–3.29 and Fig. 3.12).**
At age \(b\), clip the **finite** source segment in its birth geometry
against the acoustic disk of radius \(ab\) centered at
\((X_P-Ub,Y_P)\) in the wing plane. No overlap contributes zero. A
partial overlap gives effective endpoints \(A',B'\); their arrival times
are \(b\) for acoustic-boundary intersections and the actual arrival
times for reached physical endpoints. This intersection interpretation
of Eqs. (3.24)–(3.28) handles zero, one, or two reached physical endpoints,
including an interior-only intersection where neither endpoint is reached.

| Filament | Source | Signed influence for the representative orientation |
| --- | --- | --- |
| Fixed transverse, \(A\to B\) along \(+y\) | Eq. (3.23), p. 58 | Factor \(-\Gamma/[4\pi(X_P-X_A)]\) times two signed endpoint cosines. Their spanwise numerators are \(Y_P-Y_{A'}\) and \(Y_{B'}-Y_P\); the two distances use \(X_P-X_A-U\tau_{A'P}\) and \(X_P-X_A-U\tau_{B'P}\), respectively. Once both endpoints arrive the value is constant. |
| Fixed streamwise, \(A\to B\) along \(+x\) | Eqs. (3.26)–(3.28), p. 59 | Factor \(-\Gamma/[4\pi(Y_A-Y_P)]\); signed streamwise numerators are \(X_P-X_{A'}-U\tau_{A'P}\) and \(X_{B'}-X_P+U\tau_{B'P}\). The norm for each combines that numerator and the fixed spanwise offset. |
| Free transverse, \(A\to B\) along \(+y\) | Eq. (3.29), p. 60 | Use the same acoustic spanwise clipping as for the fixed edge, but the finite-filament cosine denominators **and** the prefactor use the current streamwise separation \(X_P-X_A-Ub\). The velocity can continue to change after complete acoustic coverage because the filament convects. |

Reverse circulation on the opposing edges as in Figs. 3.4 and 3.16.
Check the signs in the incompressible **kernel** limit of Eq. (3.13)
and under reflection and endpoint reversal. This limit is not a request
to march the compressible piston startup at \(M=0\).
Behavior for a zero-length clipped intersection, a coincident control
point or a vanishing filament denominator needs an explicit check.
Fig. 3.16 resolves the trailing-loop geometry but does not spell out
how the acoustic birth ages of the newly extended lateral portions
were represented in the original implementation. The recovered Python
code clips each extended side using the age of its parent impulse.
Agreement in integrated lift does not verify that local wake convention.
CUVLM uses the same convention: Fig. 3.16 treats the extended perimeter
as one loop carrying each impulse's circulation. The fixed front is the
birth position, the trailing free edge advances by \(Ub\), and the side
integral is clipped over the resulting endpoints at age \(b\). This
preserves the published loop geometry without assigning undocumented
secondary birth times or adding a vortex core. No claim is made that the
dissertation uniquely determines a separate local wake-side age law.

## Pressure and integrated lift

In Eq. (3.33), the chordwise circulation difference for increment
\(\ell\) is \(G_j^\ell=q_j^\ell\) for the leading row and
\(G_j^\ell=q_j^\ell-q_{j-n}^\ell\) elsewhere. Eq. (3.34) uses only
the current increment for impulsive pressure; Eq. (3.35) uses the sum
of the **earlier** circulation differences for circulatory pressure:

\[
\Delta C_{p,j}^{\,k}
=-\frac{2q_j^k}{U^2\Delta t}
-\frac{2}{U\Delta x}\sum_{\ell<k}G_j^\ell .
\]

Eqs. (3.36)–(3.38) display area-weighted semispan sums without an explicit
reference-area factor. For dimensional geometry, the full-wing
coefficient per radian is
\(C_{L_\alpha}=2\sum_{j=1}^N\Delta C_{p,j}\Delta x\Delta y/(S\alpha)\),
or the corresponding half-wing sum normalized by the half-wing area.
This follows the pressure integral and gives the published \(4/M\)
startup independently of geometry. In the loading convention
\(\mu=-q/(Uc\alpha)\) the two contributions to \(\Delta C_p/\alpha\)
are \(2\mu^k/\Delta T\) and
\(2\sum_{\ell<k}(\mu_j^\ell-\mu_{j-n}^\ell)/(\Delta x/c)\), with
zero preceding jump for the leading row. This is a lower-minus-upper
coefficient **per radian** referenced to \(\rho_\infty U^2/2\), not
normalized by the instantaneous lift or an acoustic pressure. Summing
both half-wings and dividing by full-wing area gives the arithmetic panel
mean on this equal-area grid. The position and time conventions differ
from the 2D implementation.
Eq. (3.42), p. 70, reports \(X_{CP}\) measured from the root origin:
circulatory load acts at a quarter of the panel chord and impulsive
load at three quarters. The equal-area pressure sums in the ratio need
no area factors; the ratio is undefined at zero net load.
For \(T>0\), CUVLM uses these arms and reports nose-up-positive
\(C_{m,\alpha}=-C_{L,\alpha}X_{CP}/c\) about the root leading edge.
At \(T=0\) the exact uniform piston load acts at the planform centroid,
\(X_{CP}/c=1/2+(AR/4)\tan\Lambda\); applying the discrete three-quarter
arm at startup instead would add \(1/(4m)\), with no effect on pressure
or lift. The package uses the physical startup centroid and preserves
the verified standalone convention. When the net lift is zero, the API
returns NaN for the center of pressure.

The separate steady calculation solves the same constant-chord lattice
with steady horseshoes and \(x'=x/\sqrt{1-M^2}\), which transforms the
steady compressible potential equation into Laplace's equation. The
trailing legs reach infinity. This is a discrete Prandtl–Glauert
solution, not an extrapolation of the final transient sample.

## Published reference cases

The grids below are \(m\times n\), with \(n\) per semispan and
\(\Delta T=1/m\). Windows are the plotted nondimensional intervals.
The dissertation cases supersede the coarser COBEM cases for first
reproduction; the paper's \(5\times20\) and \(2\times20\) are not the
dissertation's \(25\times25\) and \(8\times8\). The dissertation settles
its own grid notation; no historical input deck was found to verify
individual COBEM run counts.

| Dissertation source | Planform and Mach | Grid, step, and reference |
| --- | --- | --- |
| Figs. 4.1–4.2 (pp. 73–74), 4.7 (p. 81) | 2D limit, \(M=0.5,0.8\) | Refinement \(m=1,2,5,10,20,50\), \(n=1\); comparison \(50\times1\), \(\Delta T=0.02\), \(T=0\)–10, Lomax (1960). The exact numerical surrogate for infinite span is not specified. |
| Figs. 4.3–4.6 (pp. 75–78) | AR 6, unswept at \(M=0.3,0.5,0.7\); 45° at \(M=0.7\) | Coupled refinement \(1\times1,2\times2,5\times5,10\times10,20\times20,25\times25\), \(\Delta T=1/m\), \(T=0\)–3. Fig. 4.4 is the initial case's mesh series. |
| Figs. 4.8–4.10 (pp. 82–84) | AR 6, unswept at \(M=0.3,0.5,0.7\); 45° at \(M=0.7\) | \(25\times25\), \(\Delta T=0.04\), \(T=0\)–3. Distinct dissertation transient, steady line, and Vepa (1977) comparison. **Fig. 4.9: first verification target.** |
| Figs. 4.11–4.13 (pp. 86–88) | AR 6, unswept, \(M=0.3,0.5,0.7,0.8\) | \(8\times8\), \(\Delta T=0.125\), \(T=0\)–10; lift, normalized lift and center of pressure. |
| Figs. 4.14–4.26 (pp. 90–102) | Unswept AR 2, 4, 6, 8, 10 and 2D comparison; \(M=0.3,0.5,0.7,0.8\) | \(8\times8\), \(\Delta T=0.125\), \(T=0\)–10 for time histories. Fig. 4.26 summarizes recovery to 95%; its Mach 0.8 series shows only AR 6, 8 and 10. |
| Figs. 4.27–4.33 (pp. 105–111) | AR 6, unit taper, sweep 0°, 15°, 30°, 45°; \(M=0.3,0.8\) | \(8\times8\), \(\Delta T=0.125\), \(T=0\)–10 for histories; lift, normalized lift, center of pressure and 95% times. This is a different sweep series from COBEM Fig. 8d. |
| Figs. 4.34–4.45 (pp. 113–124) | AR 6, unswept, \(M=0.3,0.7\) | \(25\times25\), \(\Delta T=0.04\); pressure, lift and center of pressure at \(T=0,0.04,0.08,0.12,0.16,0.20,0.24,0.28,0.4,1,2,3\). Pressure surfaces are visual comparisons unless numerical data can be obtained. |

For **Fig. 4.9**, the rectangular geometry gives \(s=3c\),
\(\Delta x/c=0.04\), \(\Delta y/c=0.12\), and 625 unknowns. The
\(T=0\)–3 grid is 75 steps plus the initial sample; the analytical
startup is \(8\ \mathrm{rad}^{-1}\). The dissertation reports less
than 11% disagreement with Vepa during the early decay at Mach 0.5;
after one chord it reports less than 5% for all unswept verification
cases (§4.2). These are the author's comparisons, not CUVLM results
or acceptance tolerances. The Fig. 4.9 dashed steady value is not the
endpoint of its \(T=3\) transient.

The convergence plots' axes refer to a steady denominator, but
§§4.3–4.5 describe normalization by the value after ten convected
chords; several plotted traces are visibly below one at ten chords.
Keep the raw lift histories primary and do not infer the definition of
the steady line, 95% interpolation, or initial versus post-minimum
crossing from the captions alone.

## 3D verification sequence

The [Milestone 10 comparison](validation.md#standalone-3d-verification)
covers the unchanged standalone run, Fig. 4.9, the Fig. 4.4 grid study,
and selected aspect-ratio and sweep cases. The sequence below records
the verification plan, including checks not yet completed.

1. **Preserve the recovered Python source.** Record provenance, hash,
   execution commands and dependency versions privately. Execute it
   unmodified where feasible; repeat an identical run to check
   reproducibility, and map each code path to the dissertation before
   changing any signs, clipping, load normalization, or wake treatment.
2. **Check invariants before comparing curves.** Verify paired-half
   versus explicit symmetric full-wing influences, panel area, edge
   orientation and cancellation, and zero incidence and linear scaling.
   Exercise pre-arrival, interior-only, partial and full arrival;
   upstream versus downstream arrival; and the zero-distance and
   incompressible kernel limits. Inspect an age-zero birth, the first
   midpoint, and a later trailing-loop update. Verify piston pressure
   and area normalization separately from history and center of pressure.
3. **Reproduce Fig. 4.9 first.** Save the raw sample grid, initial load,
   early minimum and its time, and end-of-window lift. Compare the
   recovered \(25\times25\) result to the dissertation numerical series
   separately from Vepa's finite-state result (NASA CR-2779); digitize or
   obtain the references privately and record resolution and label
   uncertainty. Report RMS and maximum absolute differences over
   \(T=0\)–1 and \(T=1\)–3, without phase or amplitude fitting. Agree
   on tolerances after establishing extraction uncertainty and before
   treating the digitization as a regression fixture.
4. **Only then broaden comparisons.** Use Fig. 4.4 to study coupled
   chord/time and span refinement as published; vary span independently
   in an additional controlled check without altering \(\Delta T\).
   Follow with the other finite-wing comparisons, the 8×8 aspect-ratio
   and sweep studies (track the same steady reference and recovery-time
   definition), and pressure snapshots at Mach 0.3 and 0.7. Treat the
   Lomax curves as a separate span-limit check.
5. **Keep scope narrow.** The independent package implementation does not
   incorporate the historical source. Keep the existing 2D solver and
   Streamlit interface independent. Exclude
   taper, planform breaks, induced drag, and sonic or supersonic 3D
   flow; those extensions are not established by this formulation.
