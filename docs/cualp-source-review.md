# CUALP Source Review: Reproduction Blocked

The CUALP source header credits Paulo Afonso de Oliveira Soviero and
Fabiano Hernandes as the Fortran program's developers. The modern CUVLM
Python package is separate software. No historical 3D wing code was
reviewed with this archive.

The original source and academic references supplied privately were reviewed on
2026-12-20. The original source compiled, but execution required an I/O-only
working-copy adaptation. Repeated diagnostic runs produced inconsistent,
nonphysical values; a published reference case has **not** been reproduced.

The private technical report, equation traceability, build procedure, logs,
and diagnostic outputs are in the ignored `private_work/` directory. They
require a rights review before any publication. Do not treat the diagnostic
outputs as validation data.

The Fortran investigation is paused pending resolution of the documented
source and scientific ambiguities. Separately, the verified numerical
formulation from the Python investigation is implemented for the
[2D incidence step](theory.md). That implementation does not validate the
legacy Fortran outputs.

## Recovered Python baseline

The privately supplied `uvlm_fast.py` was used to recover and verify the
2D incidence-step calculation. It has no verified author in its header
or documented redistribution grant for the original file. It is not tracked,
and the original Fortran and experimental working copies remain private. A local
source comparison found no multi-line contiguous match after removing
whitespace and line comments between the supplied script and the current
airfoil modules. This limited check cannot rule out adapted code or
establish that the packaged recovery was independent.

The Hernandes–Soviero publications describe the mathematical model,
discretization and time marching. CUALP and the recovered Python
baseline are particular implementations of those ideas. Attribution to
the authors and agreement with their numerical results do not grant
permission to copy or redistribute source code. The modern 2D package uses
the recovered baseline as numerical evidence, but is not claimed to be a
clean-room implementation. In Milestone 14B, Fabiano Hernandes confirmed
that he holds the necessary rights to redistribute the current modern
2D package, including its recovered-baseline implementation, and authorized
BSD-3-Clause for that package. This confirmation does not license or
authorize distribution of the archived script itself.

The conditional independent replacement was therefore not needed. A
future publications-only replacement would need to derive and verify the
supersonic singular-history sign and grid normalization independently:
the printed equation does not specify the verified discrete convention
as implemented. It would also need to account for the AVI launch clock
and split leading-edge moment convention that the package documents as
CUALP compatibility behavior. These details are not justified by a
match to the lift curves alone. No solver changes were made for licensing.
See the [license scope and history review](release.md#license-scope).
