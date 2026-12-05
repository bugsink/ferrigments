"""Public budget and errors for Ferrigements' opt-in regex matching."""


class RegexBudgetExceeded(TimeoutError):
    """The native matcher exhausted the available regex steps."""


class RegexBudgetUnsupported(ValueError):
    """This lexer cannot run under a regex budget."""


class RegexBudget:
    """A mutable balance of regex steps, reusable across highlighting calls."""

    __slots__ = ('_native',)

    def __init__(self, steps):
        if isinstance(steps, bool) or not isinstance(steps, int):
            raise TypeError('regex steps must be an integer')
        if not 0 <= steps < 2**64:
            raise ValueError('regex steps must be between 0 and 2**64 - 1')
        from pygments._ferrigements import Budget

        self._native = Budget(steps)

    @property
    def remaining(self):
        """The number of unspent regex steps."""
        return self._native.remaining
