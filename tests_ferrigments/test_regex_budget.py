import ast
import re
from io import BytesIO
from pathlib import Path

import pytest

import ferrigments
from ferrigments import RegexBudget, RegexBudgetExceeded, _re, highlight, lex, regex_budget
from ferrigments.formatters import HtmlFormatter
from ferrigments.lexers import _iter_lexerclasses, get_lexer_by_name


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
        assert highlight(frame, lexer, formatter, budget=50_000) == expected
        assert highlight(frame, lexer, formatter, budget=page_budget) == expected


def test_lazy_iterators_do_not_spend_from_each_others_budget():
    lexer = get_lexer_by_name('js')
    first = lex('const day = 3;', lexer, budget=10_000)
    second = lex('return day;', lexer, budget=1)

    prefix = next(first)
    with pytest.raises(RegexBudgetExceeded):
        list(second)
    assert [prefix, *first] == list(lex('const day = 3;', lexer))


@pytest.mark.parametrize(('language', 'source'), [
    ('python', 'def update(item):\n    return item.name.casefold()'),
    ('typescript', 'const price: number = 2;'),
    ('html+django', '<p>{{ value|escape }}</p><script>window.ready = true;</script>'),
    ('yaml', 'host: localhost\nport: 8000\n'),
    ('php', '<?php echo "hello"; ?>'),
    ('json', '{"note": "hello", "valid": true}'),
    ('zeek', 'print 1234.0;'),
])
def test_budget_works_with_different_lexer_implementations(language, source):
    lexer = get_lexer_by_name(language)
    expected = list(lex(source, lexer))
    assert list(lex(source, lexer, budget=200_000)) == expected
    with pytest.raises(RegexBudgetExceeded):
        list(lex(source, lexer, budget=1))


def test_every_builtin_lexer_can_run_in_budget_context():
    for lexer_class in _iter_lexerclasses():
        lexer = lexer_class()
        source = "message = 'hello'\n"
        assert list(lex(source, lexer, budget=150_000)) == list(lex(source, lexer)), lexer.name


def test_pygments_imports_the_metered_regex_adapter():
    allowed = {'_re.py', 'regexopt.py'}
    root = Path(ferrigments.__file__).parent
    for path in root.rglob('*.py'):
        for node in ast.walk(ast.parse(path.read_bytes(), str(path))):
            if isinstance(node, ast.Import):
                assert path.name == '_re.py' or all(name.name != 're' for name in node.names), path
            if isinstance(node, ast.ImportFrom) and node.module == 're':
                assert path.name in allowed and all(name.name == 'escape' for name in node.names), path


@pytest.mark.parametrize(('pattern', 'text'), [
    (r'(a+.){3}a', 'aaaaaaa'),
    (r'(a+.){3}a', 'aaaaaa'),
    (r'(?P<name>[A-Za-z]+)(?:-(?P<version>\d+))?', 'core-2 helper'),
    (r'(?i)\b[Α-Ω]+', ' αρχή ΑΡΧΉ'),
    (r'(?<=α)β', 'αβ'),
    (r'|x', 'xxx'),
])
def test_regex_operations_preserve_matches(pattern, text):
    expected = list(re.finditer(pattern, text))
    with regex_budget(30_000):
        actual = list(_re.finditer(pattern, text))
    assert [(m.regs, m.lastindex, m.groupdict()) for m in actual] == [
        (m.regs, m.lastindex, m.groupdict()) for m in expected
    ]


def test_direct_regex_calls_spend_from_the_same_balance():
    code = 'const day = 3;'
    budget = RegexBudget(20_000)
    with regex_budget(budget):
        assert highlight(code, get_lexer_by_name('javascript'), HtmlFormatter(nowrap=True))
        before = budget.remaining
        assert _re.search(r'\bday\b', code).group() == 'day'
        assert _re.sub(r'(day)', r'<\1>', code) == 'const <day> = 3;'
    assert budget.remaining < before
    assert _re.search(r'\bday\b', code).group() == 'day'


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
