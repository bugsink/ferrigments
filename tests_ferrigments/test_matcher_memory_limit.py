import pytest

from ferrigments import RegexBudget, RegexBudgetExceeded, _re, lex, regex_budget
from ferrigments.lexers import get_lexer_by_name


def test_memory_limit_preserves_the_step_balance_and_reports_exhaustion():
    budget = RegexBudget(10_000, max_match_bytes=1)
    with regex_budget(budget):
        with pytest.raises(RegexBudgetExceeded, match='regex matcher memory limit exhausted'):
            _re.match('(hello)', 'hello')
        assert 0 < budget.remaining < 10_000
        assert _re.match('hello', 'hello').group() == 'hello'


def test_lexer_rule_memory_limit_raises_instead_of_skipping_the_rule():
    source = 'print("hello")'
    lexer = get_lexer_by_name('python')

    with pytest.raises(RegexBudgetExceeded, match='regex matcher memory limit exhausted'):
        list(lex(source, lexer, budget=RegexBudget(10_000, max_match_bytes=1)))
    assert list(lex(source, lexer, budget=10_000)) == list(lex(source, lexer))
