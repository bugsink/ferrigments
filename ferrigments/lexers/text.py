"""
    ferrigments.lexers.text
    ~~~~~~~~~~~~~~~~~~~~

    Lexers for non-source code file types.

    :copyright: Copyright 2006-present by the Pygments team, see AUTHORS.
    :license: BSD, see LICENSE for details.
"""

# ruff: noqa: F401
from ferrigments.lexers.configs import ApacheConfLexer, NginxConfLexer, \
    SquidConfLexer, LighttpdConfLexer, IniLexer, RegeditLexer, PropertiesLexer, \
    UnixConfigLexer
from ferrigments.lexers.console import PyPyLogLexer
from ferrigments.lexers.textedit import VimLexer
from ferrigments.lexers.markup import BBCodeLexer, MoinWikiLexer, RstLexer, \
    TexLexer, GroffLexer
from ferrigments.lexers.installers import DebianControlLexer, DebianSourcesLexer, SourcesListLexer
from ferrigments.lexers.make import MakefileLexer, BaseMakefileLexer, CMakeLexer
from ferrigments.lexers.haxe import HxmlLexer
from ferrigments.lexers.sgf import SmartGameFormatLexer
from ferrigments.lexers.diff import DiffLexer, DarcsPatchLexer
from ferrigments.lexers.data import YamlLexer
from ferrigments.lexers.textfmts import IrcLogsLexer, GettextLexer, HttpLexer

__all__ = []
