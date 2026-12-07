"""Run unmodified upstream lexer golden tests with the matcher enabled."""

from pathlib import Path

import pytest

from ferrigments import regex_budget


class BudgetedGoldens:
    @pytest.hookimpl(wrapper=True)
    def pytest_runtest_call(self, item):
        with regex_budget(300_000_000):
            return (yield)


if __name__ == '__main__':
    tests = Path(__file__).resolve().parents[1] / 'tests'
    raise SystemExit(pytest.main([
        '-q', '--import-mode=importlib', str(tests / 'examplefiles'), str(tests / 'snippets'),
    ], plugins=[BudgetedGoldens()]))
