"""
    ferrigments.lexers.web
    ~~~~~~~~~~~~~~~~~~~

    Just export previously exported lexers.

    :copyright: Copyright 2006-present by the Pygments team, see AUTHORS.
    :license: BSD, see LICENSE for details.
"""

# ruff: noqa: F401
from ferrigments.lexers.html import HtmlLexer, DtdLexer, XmlLexer, XsltLexer, \
    HamlLexer, ScamlLexer, JadeLexer
from ferrigments.lexers.css import CssLexer, SassLexer, ScssLexer
from ferrigments.lexers.javascript import JavascriptLexer, LiveScriptLexer, \
    DartLexer, TypeScriptLexer, LassoLexer, ObjectiveJLexer, CoffeeScriptLexer
from ferrigments.lexers.actionscript import ActionScriptLexer, \
    ActionScript3Lexer, MxmlLexer
from ferrigments.lexers.php import PhpLexer
from ferrigments.lexers.webmisc import DuelLexer, XQueryLexer, SlimLexer, QmlLexer
from ferrigments.lexers.data import JsonLexer
JSONLexer = JsonLexer  # for backwards compatibility with Pygments 1.5

__all__ = []
