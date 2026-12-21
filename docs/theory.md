# Theory

The 2D formulations below reproduce work by Fabiano Hernandes and
Paulo Afonso de Oliveira Soviero, who also developed CUALP. The original
research was conducted at the Instituto Tecnológico de Aeronáutica (ITA),
Brazil, under Professor Soviero's academic supervision. For the distinct 3D
subsonic formulation by Isaac Figueira Miranda and Soviero, see the
[wing source review](wing-source-review.md).

## Two-dimensional incidence step

The model uses linearized compressible potential flow about a thin airfoil,
an initially undisturbed flow, and a sudden small change of incidence. The
solution is normalized per radian with unit freestream speed and chord.
Positive chordwise \(x\) points to the **left**: index \(j=1\) is the
trailing-edge panel, and panels progress toward the leading edge. Potential
and pressure jumps are upper minus lower. Positive lift is the negative
of the chord-integrated pressure jump.

For \(n\) uniform panels the spacing is \(h=1/n\) (called `dy` in the
historical working implementation). Time is \(s=Ut/c\), with
\(\Delta s=h/2\) for \(M<1\) and \(\Delta s=h\) for \(M>1\).
These coupled space/time choices and the midpoint evaluation are retained.
The solver has no independent time-step input.

## Regular influence and time marching

At lag \(\tau\), define \(a_t=\tau+\Delta s/2\),
\(d=x_j-x_l+\tau+\Delta s/2\), and \(q_\pm=d\pm h/2\). The two endpoint
terms give the following internal regular influence from source panel \(l\)
to target \(j\):

\[
K_{jl}(\tau) =
\frac{1}{2\pi}\operatorname{Re}\left(
 -\frac{\sqrt{a_t^2-M^2q_-^2}}{(q_--a_t)a_t}
 +\frac{\sqrt{a_t^2-M^2q_+^2}}{(q_+-\chi_l a_t)a_t}
\right),
\qquad
\chi_1=0,\quad\chi_l=1\ (l>1).
\]

Complex square roots followed by the real part suppress endpoint
influences outside their acoustic cone. The first-panel endpoint selection
and the substitution of \(\Delta s/10\) for an exactly zero endpoint
denominator are retained numerical conventions; their behavior on
Mach-cone boundaries has not been independently established.

Let \(\delta\phi^k\) be the vector of incremental potential jumps at step
\(k\), starting with \(k=0\). Piston theory initializes every panel with
\(\delta\phi^0=2\Delta s/M\). With nondimensional sound speed \(a=1/M\),
the implicit matrix and regular history are

\[
A=K(0)+\frac{I}{2a\Delta s},\qquad
w_c^k=\sum_{i=0}^{k-1}K((k-i)\Delta s)\,\delta\phi^i.
\]

For subsonic flow the trailing-edge wake treatment is represented by the free
endpoint and the system is \(A\delta\phi^k=\mathbf 1-w_c^k\).
For supersonic flow the formulation does not require the subsonic Kutta
condition. The same verified regular-kernel implementation is retained, and
the singular history below is included separately. At \(M=1\) the historical
\(\Delta s=h\) branch runs without that term; it is not a verified sonic or
transonic model.

## Supersonic singular history

Equation 34 of the thesis defines circulation for each earlier time step
using consecutive panels in the left-positive ordering:

\[
\Gamma_j^i=
\begin{cases}
\delta\phi_j^i-\delta\phi_{j+1}^i & j<n,\\
\delta\phi_n^i & j=n .
\end{cases}
\]

Thesis Eq. 31 prints a separate positive \((\beta/2)\sum_i\Gamma^i\)
on its mathematical right-hand side. The verified discrete Python
convention is not a literal transcription of that sign and scale:

1. The regular kernel is the negative of the normalized legacy induced
   velocity used in the comparison. The term \(-w_c^k\) already accounts for
   that convention.
2. In the legacy singular term the adjacent jumps occur in reverse
   order, giving \(-(\beta/2)\Gamma_j^i\). It was accumulated once per source
   panel despite being independent of source index. On the uniform
   unit-chord grid the aggregate factor is \(n=1/h\).
3. Use that factor directly, sum only over earlier time levels, and use
   Eq. 34 for the last panel rather than evaluating an undefined neighbor.
   The signed singular contribution is not routed through \(w_c^k\).

Thus, for \(M>1\), with \(\beta=\sqrt{M^2-1}\), the implemented system is

\[
A\delta\phi^k=\mathbf 1-w_c^k-\frac{\beta}{2h}\sum_{i=0}^{k-1}\Gamma^i .
\]

This explains the sign and spacing in the checked uniform-grid
discretization. It is not a derivation of a general nonuniform-grid rule or
a claim that the thesis prints a negative coefficient.

## Pressure and lift

The impulsive pressure depends on the current jump; the circulatory part
uses only previous time levels:

\[
\frac{\Delta C_{p,j}^k}{\alpha}=-\frac{2\delta\phi_j^k}{\Delta s}
  -\frac{2}{h}\sum_{i=0}^{k-1}\Gamma_j^i,\qquad
\frac{C_L^k}{\alpha}=-h\sum_{j=1}^{n}\frac{\Delta C_{p,j}^k}{\alpha}.
\]

This gives \(C_L^0/\alpha=4/M\). The linearized steady supersonic
comparison is Ackeret's \(C_L/\alpha=4/\sqrt{M^2-1}\). See
[verification](validation.md) for the tested regimes and limitations.

## Prescribed normal velocity and gust kinematics

For general forcing, replace \(\mathbf 1\) on the right-hand side with the
sampled \(f_j^k=U_{n,j}^k/U\). The same regular kernel, piston diagonal,
history terms, grid and pressure calculation are used. The initial local
piston jump is \(2\Delta s\, f_j^0/M\); no history is assumed before \(s=0\).
Pressure and lift are then coefficients for the specified forcing, not
coefficients per radian divided by gust amplitude.

### Sharp edge

In thesis Eq. (24), \(\lambda=U/(U+U_g)\) is the inverse of gust-front speed
relative to the airfoil, in units of \(U\). Increasing \(\lambda\) **slows**
the front. Set \(s=0\) when the front reaches the leading edge. For a panel
with left-positive coordinate \(x_j/c\) from the trailing edge, the front
arrives at

\[
s_j=\lambda(1-x_j/c),\qquad f_j(s)=(w_g/U)\,\mathbf 1_{s\ge s_j}.
\]

Thus it moves toward decreasing \(x_j\), from leading edge to trailing edge.
In CUALP the moving coordinate on the unit chord is \(x_j/c+s\), and the
front is at \(1-(1/\lambda-1)s\). Their crossing gives the same formula.
For every positive ratio, the first row is zero at all panel centers.
The continuous front reaches the trailing edge at \(s=\lambda\); the last
**panel center** arrives slightly earlier and is forced on the first sampled
time at or after its arrival. For exact \(\lambda=0\), bypass division:
every panel is forced from \(s=0\), giving the incidence step scaled by
\(w_g/U\). A small positive ratio does not reproduce that initial piston row
on a fixed grid, even if all panels are reached by step one.

### One-minus-cosine and minus-sine

Thesis Eqs. (25) and (26) give finite-support profiles; the corresponding
Fortran branches set \(\lambda=1\). With \(L=2H/c\),
\(\xi=s-(1-x_j/c)\), and gust reference amplitude \(B=w_g/U\), their
nonzero interior samples are

\[
f_{1-\cos}=\frac B2[1-\cos(2\pi\xi/L)],\qquad
f_{-\sin}=-\frac B2\sin(2\pi\xi/L),\qquad 0<\xi<L .
\]

Both vanish outside this interval and at its endpoints. The cosine reaches
\(B\); the sine reaches magnitudes \(|B|/2\) and starts with a negative lobe
for \(B>0\). The first sampled row is undisturbed for both. The input
`length` is the full support \(L\), not \(H/c\). No variable-speed
extension is assumed for these two profiles.

## Harmonic vertical translation

Thesis Eq. (27) and Fig. 13 prescribe a thin airfoil translating vertically
at **zero incidence**, with no pitching. Positive heave points downward in
the schematic; its positive velocity supplies positive normal forcing in
the solver's lift convention. For chord \(c\), speed \(U\), and physical
angular frequency \(\omega\), use \(s=Ut/c\) and
\(k_r=\omega c/(2U)\). Thus the nondimensional angular frequency is
\(2k_r\), and the period in \(s\) is \(\pi/k_r\).

Let \(A=h_0/c\) be the dimensionless **displacement** amplitude and
\(\varphi\) the initial phase in radians. The prescribed motion and
the forcing are

\[
\frac{h(s)}{c}=A\sin(2k_rs+\varphi),\qquad
f_j(s)=\frac{\dot h}{U}=2k_r A\cos(2k_rs+\varphi).
\]

All panels receive the same \(f_j(s)\). A traveling sinusoidal gust instead
has a panel-dependent phase or arrival time; it is not harmonic translation.
The lift and upper-minus-lower pressure jump are coefficients at the chosen
amplitude, not divided by displacement or velocity amplitude. With
\(\varphi=0\) the translation starts at zero displacement but nonzero velocity,
so piston theory gives \(C_L(0)=8k_r A/M\), as stated in the thesis. A
nonzero phase defines the initial displacement and velocity relative to the
same time origin, without an assumed prehistory.

The thesis's \(h_0=U/2\) is not dimensionally a displacement relation
outside its normalized setting. For its unit chord and speed comparison,
\(A=0.5\), \(k_r=0.3\) give a normal-velocity amplitude of 0.3 and the
printed piston jump. In contrast, the archived CUALP motion 6/7 branches
start at zero normal velocity and later evaluate sine or cosine at the
moving **panel** coordinate. With \(y_j=x_j+s\) and unit chord they give
phase \(\pi(x_j+s)/H_{\rm raj}\), not \(2k_rs+\varphi\); they are spatially
varying prescribed velocities, not the derivative of uniform heave. The
package follows Eq. (27) and the thesis piston initialization rather than
reproducing those branches. No kernel changes are involved.

For periodic lift, the last two complete cycles must first agree at equal
phases within an absolute plus relative tolerance. Only then is the last
cycle fitted to \(\bar C_L + a\cos\theta+b\sin\theta\), where
\(\theta=2k_rs+\varphi\). The amplitude is \(\sqrt{a^2+b^2}\), and
the signed lag relative to **velocity** is \(\operatorname{atan2}(b,a)\),
wrapped to \([-\pi,\pi]\). Positive values mean lift lags velocity. Relative
to the sinusoidal displacement, subtract \(\pi/2\) and wrap again. A
zero-amplitude lift has no phase.
## Airfoil–vortex interaction (AVI)

Thesis Eq. (28) prescribes the normal velocity induced by a moving vortex.
The vortex is not part of the unsteady influence kernel: CUVLM applies
incompressible Biot–Savart forcing to a compressible airfoil response.
The path, signed strength, and height are prescribed; there is no vortex
deformation or feedback from the airfoil or wake.

Let \(s=Ut/c\) be time since launch and \(x/c\) the left-positive chord
coordinate (trailing edge \(0\), leading edge \(1\)). The vortex starts
30 chords upstream of the leading edge, at \(x_v/c=31\), and convects
toward decreasing \(x\). The CUALP velocity ratio is
\(\lambda=U/(U+U_g)\), the freestream speed divided by the positive
vortex convection speed relative to the airfoil. Larger \(\lambda\)
therefore means a slower vortex. Subtracting the airfoil position
\(x/c+s\) from the archived vortex position \(31-(1/\lambda-1)s\)
gives the panel separation

\[
D = 31-s/\lambda-x/c.
\]

CUALP reports \(T=s-30\). The vortex reaches the leading and trailing
edges at \(T=30(\lambda-1)\) and \(T=31\lambda-30\), respectively.
They are \(0\) and \(1\) only for \(\lambda=1\); no curve is shifted to
its own encounter time.

Writing \(g=\Gamma/(Uc)\), \(h_*=h/c>0\) for the distance below the chord,
and \(r_*=R_c/c\), the archived AVI branch evaluates

\[
\frac{w}{U}=-\frac{g}{2\pi}\frac{D}{D^2+h_*^2+r_*^2}.
\]

The point-vortex limit \(r_*=0\) gives the thesis Biot–Savart forcing;
nonzero \(r_*\) reproduces the denominator regularization in CUALP.
Positive circulation gives negative \(w/U\) upstream of a panel, zero
when the vortex is directly below it, and positive \(w/U\) thereafter.
The marcher initializes the finite distant-launch forcing with its
normal piston step, not with a pre-existing aerodynamic history.

For the leading-edge load moment, let \(\Delta=1/N\),
\(a_i=1-x_i/c\), and \(P_i\) and \(Q_i\) be the impulsive and
circulatory parts of the local upward load coefficient \(-\Delta C_{p,i}\).
CUALP places these at \(a_i+\Delta/4\) and \(a_i-\Delta/4\):

\[
C_{m,\mathrm{LE}}=\Delta\sum_i
\left[P_i(a_i+\Delta/4)+Q_i(a_i-\Delta/4)\right].
\]

This is the CUALP sign: upward load aft of the leading edge contributes
positively, opposite the usual nose-up convention. Pressure output is
upper minus lower; the thesis pressure surface plots \(-\Delta C_p\).
Pressure, lift, and moment include aerodynamic history and need not
reverse at the instant the local vortex forcing reverses.
