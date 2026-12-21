# References

Fabiano Hernandes created and maintains the modern CUVLM Python package.
Cite the software separately from the aerodynamic publications below.
The original research was conducted at the Instituto Tecnológico de
Aeronáutica (ITA), Brazil, under the academic supervision of Professor
Paulo Afonso de Oliveira Soviero. CUVLM is independent scientific
software, not an official project of ITA or ANAC.

## 2D thin-airfoil formulations

The original 2D formulations and CUALP development are by Fabiano
Hernandes and Paulo Afonso de Oliveira Soviero.

- Paulo Afonso de Oliveira Soviero and Fabiano Hernandes,
  *Compressible Unsteady Vortex Lattice Method for Arbitrary
  Two-Dimensional Motion of Thin Profiles*, *Journal of Aircraft* 44(5), 2007,
  [DOI 10.2514/1.27441](https://doi.org/10.2514/1.27441), especially Fig. 8
  for the Mach 2 incidence step.
- Fabiano Hernandes and Paulo Afonso de Oliveira Soviero,
  *Unsteady Aerodynamic Coefficients Obtained by a Compressible Vortex
  Lattice Method*, *Journal of Aircraft* 46(4), 2009,
  [DOI 10.2514/1.40610](https://doi.org/10.2514/1.40610), especially the
  numerical method and supersonic comparison.
- Fabiano Hernandes, *Unsteady Aerodynamic Coefficients Obtained by a
  Compressible Vortex Lattice Method*. Doctoral thesis, Instituto
  Tecnológico de Aeronáutica (ITA), 2009. Adviser: Paulo Afonso de Oliveira
  Soviero. See pp. 27–31, Eqs. 24–26 for gust kinematics;
  p. 32, Eq. 27 and Fig. 13 for harmonic translation; p. 39, Eqs. 31
  and 34 for time marching; Figs. 17–19 and 21–26 for gusts, and
  Figs. 27–30 for harmonic translation. See §3.5, pp. 33–34, Eq. 28
  and Figs. 14–15 for vortex forcing, and Figs. 34–38 (pp. 88–95)
  for airfoil–vortex interaction.
  The bibliographic details come from the supplied examination copy;
  final-deposit pagination has not been cross-checked.

## 3D subsonic wing formulation

The original 3D subsonic wing formulation is by Isaac Figueira Miranda
and Paulo Afonso de Oliveira Soviero.

- Isaac Figueira Miranda and Paulo Afonso de Oliveira Soviero,
  [*Indicial Response of Thin Wings in a Compressible Subsonic Flow*](https://abcm.org.br/anais/cobem/2005/PDF/COBEM2005-0901.pdf).
  Proceedings of the 18th International Congress of Mechanical
  Engineering (COBEM), Ouro Preto, Brazil, 6–11 November 2005,
  paper COBEM2005-0901. Full paper reviewed.
- Isaac Figueira Miranda,
  [*Resposta indicial de asas finas em escoamento compressível subsônico*](https://bdtd.ibict.br/vufind/Record/ITA_928c99a2021d13cf6dc90f818a287bcd).
  Master's dissertation, ITA, 2006. Adviser: Paulo Afonso de Oliveira
  Soviero. The privately supplied full text was reviewed: Chapter 2
  covers the mathematical model, Chapter 3 the numerical model, and
  Chapter 4 the reference comparisons and parameter studies.

The dissertation's external verification references are Holt Lomax,
*Indicial Aerodynamics*, AGARD Manual of Aeroelasticity (1960), for
the 2D limit, and Ranjan Vepa, *Finite State Modeling of Aeroelastic
Systems*, NASA CR-2779 (1977), for finite wings.

See the [wing source review](wing-source-review.md) for the equation
mapping, published case matrix, and open verification questions.

## Historical software

The 2D CUALP Fortran header names Hernandes and Soviero as its developers.
The privately supplied 2D Python baseline has no verified author or
redistribution grant for the archived file. The owner confirmed rights for
the current modern 2D package; see the
[2D provenance review](cualp-source-review.md#recovered-python-baseline).
The recovered standalone 3D Python implementation was
verified privately; its authorship and redistribution rights have not
been established. These historical artifacts are not distributed as
CUVLM. The packaged wing solver was written independently from the
published equations and tested against numerical outputs, not copied from
the standalone script. Scientific attribution does not settle code or
dataset ownership or redistribution permissions.

Do not add academic PDFs or third-party code without authorization.
