"""Subsonic 3D indicial response for planar constant-chord wings.

Isaac Figueira Miranda and Paulo Afonso de Oliveira Soviero authored
the original formulation. Fabiano Hernandes created and maintains CUVLM.
"""

from ._geometry import WingLattice
from .indicial import WingIndicialResult, indicial_response

__all__ = ["WingIndicialResult", "WingLattice", "indicial_response"]
