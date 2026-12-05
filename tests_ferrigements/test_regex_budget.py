import subprocess
import sys
from io import BytesIO
from pathlib import Path

import pytest

import pygments
from pygments import RegexBudget, RegexBudgetExceeded, RegexBudgetUnsupported, highlight, lex
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name


FRAMES = [
    "    const label = item.name ?? 'unknown';\n    return label.trim();",
    "const render = () => `café: ${price?.toFixed(2)}`;\n",
    "/* comment\ncontinued */\nif (ready) { super(item, arguments); }",
    "returnְ;return _item;\nconst π = obj?.πί;",
    "if (ready) {\n  const color = '<b>example</b>';\n",
]


@pytest.mark.parametrize('code', FRAMES)
def test_budgeted_javascript_matches_pygments_tokens_and_html(code):
    lexer = get_lexer_by_name('javascript')
    formatter = HtmlFormatter(nowrap=True)

    assert list(lex(code, lexer, budget=1_000_000)) == list(lex(code, lexer))
    assert highlight(code, lexer, formatter, budget=1_000_000) == highlight(code, lexer, formatter)


@pytest.mark.parametrize('name', ['general.js', 'regex.js', 'unicode.js', 'BOM.js'])
def test_budgeted_javascript_matches_upstream_examples(name):
    samples = Path(__file__).resolve().parents[1] / 'tests' / 'examplefiles' / 'js'
    code = (samples / name).read_bytes()
    lexer = get_lexer_by_name('javascript')

    assert list(lex(code, lexer, budget=5_000_000)) == list(lex(code, lexer))


def test_an_exact_budget_survives_and_one_step_less_raises():
    lexer = get_lexer_by_name('js')
    source = FRAMES[0]
    measurement = RegexBudget(1_000_000)
    expected = list(lex(source, lexer, budget=measurement))
    steps = 1_000_000 - measurement.remaining
    exact = RegexBudget(steps)

    assert list(lex(source, lexer, budget=exact)) == expected
    assert exact.remaining == 0
    with pytest.raises(RegexBudgetExceeded, match='regex step budget exhausted'):
        list(lex(source, lexer, budget=steps - 1))


def test_two_frames_spend_from_one_budget():
    lexer = get_lexer_by_name('js')
    frame = 'return name;'
    measurement = RegexBudget(10_000)
    expected = list(lex(frame, lexer, budget=measurement))
    steps = 10_000 - measurement.remaining
    budget = RegexBudget(2 * steps - 1)

    assert list(lex(frame, lexer, budget=budget)) == expected
    assert budget.remaining == steps - 1
    with pytest.raises(RegexBudgetExceeded):
        list(lex(frame, lexer, budget=budget))
    assert budget.remaining == 0


def test_stack_context_fits_documented_budgets():
    sample = Path(__file__).resolve().parents[1] / 'tests' / 'examplefiles' / 'js' / 'general.js'
    lines = sample.read_bytes().splitlines()
    lexer = get_lexer_by_name('js')
    formatter = HtmlFormatter(nowrap=True)
    page_budget = RegexBudget(200_000)

    for start in range(0, len(lines), 11):
        frame = b'\n'.join(lines[start:start + 11])
        expected = highlight(frame, lexer, formatter)
        assert highlight(frame, lexer, formatter, budget=20_000) == expected
        assert highlight(frame, lexer, formatter, budget=page_budget) == expected


def test_lazy_iterators_do_not_spend_from_each_others_budget():
    lexer = get_lexer_by_name('js')
    first = lex('const day = 3;', lexer, budget=10_000)
    second = lex('return day;', lexer, budget=1)

    prefix = next(first)
    with pytest.raises(RegexBudgetExceeded):
        list(second)
    assert [prefix, *first] == list(lex('const day = 3;', lexer))


@pytest.mark.parametrize('language', ['python', 'typescript', 'json'])
def test_unsupported_lexers_raise_before_producing_tokens(language):
    with pytest.raises(RegexBudgetUnsupported, match='JavaScript'):
        lex('value', get_lexer_by_name(language), budget=10_000)


def test_budgeted_highlight_preserves_normalization_filters_and_outfile():
    lexer = get_lexer_by_name('js', encoding='utf-8', tabsize=4)
    lexer.add_filter('keywordcase', case='upper')
    formatter = HtmlFormatter(nowrap=True, encoding='utf-8')
    text = '\ufeff\tconst label = "<script>";\r\n'.encode()
    outfile = BytesIO()

    assert highlight(text, lexer, formatter, outfile, budget=100_000) is None
    expected = highlight(text, lexer, formatter)
    assert outfile.getvalue() == expected
    assert b'CONST' in expected
    assert b'&lt;script&gt;' in expected


@pytest.mark.parametrize('budget', [-1, 2**64])
def test_out_of_range_budgets_are_rejected(budget):
    with pytest.raises(ValueError, match='regex steps must be between'):
        RegexBudget(budget)


def test_zero_budget_exhausts_before_first_token():
    with pytest.raises(RegexBudgetExceeded):
        next(lex('x', get_lexer_by_name('js'), budget=0))


def test_javascript_skips_the_python_regex_compiler_on_first_budgeted_use():
    source = """
import sys
from pygments import lex
from pygments.lexers.javascript import JavascriptLexer
from pygments.lexer import RegexLexerMeta

assert 'pygments._ferrigements' not in sys.modules
def fail(*args):
    raise AssertionError('Python regex rule was compiled')
RegexLexerMeta._process_regex = fail
lexer = JavascriptLexer()
assert 'pygments._ferrigements' not in sys.modules
assert ''.join(value for _, value in lex('const label = 1;', lexer, budget=10000)) == 'const label = 1;\\n'
"""
    result = subprocess.run(
        [sys.executable, '-c', source], cwd=Path(pygments.__file__).resolve().parents[1],
        capture_output=True, text=True, timeout=5,
    )
    assert result.returncode == 0, result.stderr
