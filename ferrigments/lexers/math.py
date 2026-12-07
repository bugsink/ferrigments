"""
    ferrigments.lexers.math
    ~~~~~~~~~~~~~~~~~~~~

    Just export lexers that were contained in this module.

    :copyright: Copyright 2006-present by the Pygments team, see AUTHORS.
    :license: BSD, see LICENSE for details.
"""

# ruff: noqa: F401
from ferrigments.lexers.python import NumPyLexer
from ferrigments.lexers.matlab import MatlabLexer, MatlabSessionLexer, \
    OctaveLexer, ScilabLexer
from ferrigments.lexers.julia import JuliaLexer, JuliaConsoleLexer
from ferrigments.lexers.r import RConsoleLexer, SLexer, RdLexer
from ferrigments.lexers.modeling import BugsLexer, JagsLexer, StanLexer
from ferrigments.lexers.idl import IDLLexer
from ferrigments.lexers.algebra import MuPADLexer

__all__ = []
