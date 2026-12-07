"""
    ferrigments.lexers.compiled
    ~~~~~~~~~~~~~~~~~~~~~~~~

    Just export lexer classes previously contained in this module.

    :copyright: Copyright 2006-present by the Pygments team, see AUTHORS.
    :license: BSD, see LICENSE for details.
"""

# ruff: noqa: F401
from ferrigments.lexers.jvm import JavaLexer, ScalaLexer
from ferrigments.lexers.c_cpp import CLexer, CppLexer
from ferrigments.lexers.d import DLexer
from ferrigments.lexers.objective import ObjectiveCLexer, \
    ObjectiveCppLexer, LogosLexer
from ferrigments.lexers.go import GoLexer
from ferrigments.lexers.rust import RustLexer
from ferrigments.lexers.c_like import ECLexer, ValaLexer, CudaLexer
from ferrigments.lexers.pascal import DelphiLexer, PortugolLexer, Modula2Lexer
from ferrigments.lexers.ada import AdaLexer
from ferrigments.lexers.business import CobolLexer, CobolFreeformatLexer
from ferrigments.lexers.fortran import FortranLexer
from ferrigments.lexers.prolog import PrologLexer
from ferrigments.lexers.python import CythonLexer
from ferrigments.lexers.graphics import GLShaderLexer
from ferrigments.lexers.ml import OcamlLexer
from ferrigments.lexers.basic import BlitzBasicLexer, BlitzMaxLexer, MonkeyLexer
from ferrigments.lexers.dylan import DylanLexer, DylanLidLexer, DylanConsoleLexer
from ferrigments.lexers.ooc import OocLexer
from ferrigments.lexers.felix import FelixLexer
from ferrigments.lexers.nimrod import NimrodLexer
from ferrigments.lexers.crystal import CrystalLexer

__all__ = []
