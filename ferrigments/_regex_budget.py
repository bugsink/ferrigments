"""Shared in-process budget for matching Pygments regular expressions."""

import sys
from collections import OrderedDict
from contextlib import contextmanager
from contextvars import ContextVar


class RegexBudgetExceeded(TimeoutError):
    """Highlighting exhausted a work or matcher memory limit."""


class RegexBudgetUnsupported(ValueError):
    """The runtime cannot execute the budgeted regex engine."""


active_budget = ContextVar('pygments_regex_budget', default=None)


class RegexBudget:
    """Reusable regex step balance with a byte ceiling for each native match."""

    __slots__ = ('_native', '_text', '_subject', '_subjects')

    def __init__(self, steps, *, max_match_bytes=4 * 1024 * 1024):
        if isinstance(steps, bool) or not isinstance(steps, int):
            raise TypeError('regex steps must be an integer')
        if not 0 <= steps < 2**64:
            raise ValueError('regex steps must be between 0 and 2**64 - 1')
        if isinstance(max_match_bytes, bool) or not isinstance(max_match_bytes, int):
            raise TypeError('regex matcher memory limit must be an integer')
        if not 0 <= max_match_bytes <= sys.maxsize:
            raise ValueError('regex matcher memory limit must be between 0 and sys.maxsize')
        from ferrigments._ferrigments import Budget

        self._native = Budget(steps, max_match_bytes)
        self._text = None
        self._subject = None
        self._subjects = OrderedDict()

    def _clear_subjects(self):
        self._text = self._subject = None
        self._subjects.clear()

    def _spend(self, steps):
        from ferrigments._ferrigments import BudgetExceeded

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
