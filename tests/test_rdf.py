"""Tests for RDF-family lexers."""

import pytest

from ferrigments import RegexBudget, regex_budget
from ferrigments.lexers.rdf import SparqlLexer, TurtleLexer, ShExCLexer
from ferrigments.token import Error, Keyword, Literal, Name, Operator, Punctuation, Text


RDF_LEXERS = [SparqlLexer, TurtleLexer, ShExCLexer]


@pytest.mark.parametrize('lexer_cls', RDF_LEXERS)
def test_budgeted_colonless_prefix_work_is_linear(lexer_cls):
    lexer = lexer_cls()
    work = []
    for size in (128, 256):
        text = 'a' * size
        budget = RegexBudget(1_000_000)
        with regex_budget(budget):
            tokens = list(lexer.get_tokens_unprocessed(text))
        assert tokens == list(lexer.get_tokens_unprocessed(text))
        work.append(1_000_000 - budget.remaining)

    assert 0 < work[0] < work[1] <= 3 * work[0]


@pytest.mark.parametrize(('lexer_cls', 'text', 'expected'), [
    (SparqlLexer, 'select', [(0, Keyword, 'select')]),
    (SparqlLexer, 'str', [(0, Name.Function, 'str')]),
    (SparqlLexer, 'true', [(0, Keyword.Constant, 'true')]),
    (SparqlLexer, 'xgroup by', [
        (0, Error, 'xgroup'),
        (6, Text, ' '),
        (7, Error, 'by'),
    ]),
    (SparqlLexer, 'ex:local', [
        (0, Name.Namespace, 'ex'),
        (2, Punctuation, ':'),
        (3, Name.Tag, 'local'),
    ]),
    (TurtleLexer, 'true', [(0, Literal, 'true')]),
    (TurtleLexer, ' a ', [(0, Text, ' '), (1, Keyword.Type, 'a'),
                          (2, Text, ' ')]),
    (TurtleLexer, 'ex:local', [
        (0, Name.Namespace, 'ex'),
        (2, Punctuation, ':'),
        (3, Name.Tag, 'local'),
    ]),
    (ShExCLexer, 'base', [(0, Keyword, 'base')]),
    (ShExCLexer, 'and', [(0, Operator.Word, 'and')]),
    (ShExCLexer, 'ex:local', [
        (0, Name.Namespace, 'ex'),
        (2, Punctuation, ':'),
        (3, Name.Tag, 'local'),
    ]),
])
def test_valid_tokens_are_not_stolen(lexer_cls, text, expected):
    lexer = lexer_cls(ensurenl=False)
    assert list(lexer.get_tokens_unprocessed(text)) == expected
