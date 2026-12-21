# ADR 0001: Project Foundation

- **Status:** Accepted for the initial structure; scientific and licensing
  decisions remain open.

## Context

The project intends to reproduce distinct published 2D and 3D research methods.
Their references, historical implementations, validation data, and
redistribution rights have not yet been fully reviewed.

## Decision

Use a Python `src` layout with separate `airfoil`, `wing`, and `common`
namespaces. Keep any future graphical application outside the numerical
package and its dependencies in an optional extra. Start with import smoke
tests, documentation, and automated checks, not a solver.

## Consequences

The foundation provides no aerodynamic functionality or evidence of
correctness. Scientific equations and validation cases require source review
and explicit attribution before implementation. Third-party code and data
require separate permission and provenance checks. License selection remains
pending confirmation of ownership and redistribution rights.
