"""Shared in-process budget for matching Pygments regular expressions."""

from collections import OrderedDict
from contextlib import contextmanager
from contextvars import ContextVar


class RegexBudgetExceeded(TimeoutError):
    """Highlighting exhausted the available regex steps."""


class RegexBudgetUnsupported(ValueError):
    """The runtime cannot execute the budgeted regex engine."""


active_budget = ContextVar('pygments_regex_budget', default=None)


class RegexBudget:
    """A mutable balance of regex steps, reusable across highlighting calls."""

    __slots__ = ('_native', '_text', '_subject', '_subjects')

    def __init__(self, steps):
        if isinstance(steps, bool) or not isinstance(steps, int):
            raise TypeError('regex steps must be an integer')
        if not 0 <= steps < 2**64:
            raise ValueError('regex steps must be between 0 and 2**64 - 1')
        from pygments._ferrigments import Budget

        self._native = Budget(steps)
        self._text = None
        self._subject = None
        self._subjects = OrderedDict()

    def _clear_subjects(self):
        self._text = self._subject = None
        self._subjects.clear()

    def _spend(self, steps):
        from pygments._ferrigments import BudgetExceeded

        try:
            self._native.spend(steps)
        except BudgetExceeded:
            raise RegexBudgetExceeded('regex step budget exhausted') from None

    @property
    def remaining(self):
        """The number of unspent regex steps."""
        return self._native.remaining


@contextmanager
def regex_budget(budget):
    """Share one balance across lexer selection, highlighting, and nested lexers."""
    current = active_budget.get()
    if current is not None:
        yield current
        return
    if not isinstance(budget, RegexBudget):
        budget = RegexBudget(budget)
    token = active_budget.set(budget)
    try:
        if not budget.remaining:
            raise RegexBudgetExceeded('regex step budget exhausted')
        yield budget
    finally:
        active_budget.reset(token)
