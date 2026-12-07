"""
    Pygments
    ~~~~~~~~

    Pygments is a syntax highlighting package written in Python.

    It is a generic syntax highlighter for general use in all kinds of software
    such as forum systems, wikis or other applications that need to prettify
    source code. Highlights are:

    * a wide range of common languages and markup formats is supported
    * special attention is paid to details, increasing quality by a fair amount
    * support for new languages and formats are added easily
    * a number of output formats, presently HTML, LaTeX, RTF, SVG, all image
      formats that PIL supports, and ANSI sequences
    * it is usable as a command-line tool and as a library
    * ... and it highlights even Brainfuck!

    The `Pygments master branch`_ is installable with ``easy_install Pygments==dev``.

    .. _Pygments master branch:
       https://github.com/pygments/pygments/archive/master.zip#egg=Pygments-dev

    :copyright: Copyright 2006-present by the Pygments team, see AUTHORS.
    :license: BSD, see LICENSE for details.
"""
from io import StringIO, BytesIO

from ferrigments._regex_budget import RegexBudget, RegexBudgetExceeded, RegexBudgetUnsupported, regex_budget
from ferrigments._loop_limits import _loop_steps

__version__ = '2.21.0'
__docformat__ = 'restructuredtext'

__all__ = [
    'lex', 'format', 'highlight', 'RegexBudget', 'RegexBudgetExceeded',
    'RegexBudgetUnsupported', 'regex_budget',
]


def lex(code, lexer, *, budget=None):
    """
    Lex `code` with the `lexer` (must be a `Lexer` instance)
    and return an iterable of tokens. An optional `budget` is a
    `RegexBudget` or an integer number of regex steps.
    """
    if budget is not None:
        return _budgeted_tokens(code, lexer, budget)
    try:
        return lexer.get_tokens(code)
    except TypeError:
        # Heuristic to catch a common mistake.
        from ferrigments.lexer import RegexLexer
        if isinstance(lexer, type) and issubclass(lexer, RegexLexer):
            raise TypeError('lex() argument must be a lexer instance, '
                            'not a class')
        raise


def _budgeted_tokens(code, lexer, budget):
    if not isinstance(budget, RegexBudget):
        budget = RegexBudget(budget)
    try:
        with regex_budget(budget):
            tokens = iter(lex(code, lexer))
        loop_steps = _loop_steps()
        while True:
            next(loop_steps)
            with regex_budget(budget):
                try:
                    token = next(tokens)
                except StopIteration:
                    return
            yield token
    finally:
        budget._clear_subjects()


def format(tokens, formatter, outfile=None):  # pylint: disable=redefined-builtin
    """
    Format ``tokens`` (an iterable of tokens) with the formatter ``formatter``
    (a `Formatter` instance).

    If ``outfile`` is given and a valid file object (an object with a
    ``write`` method), the result will be written to it, otherwise it
    is returned as a string.
    """
    try:
        if not outfile:
            realoutfile = getattr(formatter, 'encoding', None) and BytesIO() or StringIO()
            formatter.format(tokens, realoutfile)
            return realoutfile.getvalue()
        else:
            formatter.format(tokens, outfile)
    except TypeError:
        # Heuristic to catch a common mistake.
        from ferrigments.formatter import Formatter
        if isinstance(formatter, type) and issubclass(formatter, Formatter):
            raise TypeError('format() argument must be a formatter instance, '
                            'not a class')
        raise


def highlight(code, lexer, formatter, outfile=None, *, budget=None):
    """
    This is the most high-level highlighting function. It combines `lex` and
    `format` in one function. A `budget` limits the matching done by `lex`.
    """
    if budget is None:
        return format(lex(code, lexer), formatter, outfile)
    with regex_budget(budget):
        return format(lex(code, lexer), formatter, outfile)
