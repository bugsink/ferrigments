"""Iteration limits for explicit Python while loops."""

from ferrigments._regex_budget import RegexBudgetExceeded


_MAX_LOOP_STEPS = 1 << 24


def _loop_steps(limit=_MAX_LOOP_STEPS):
    """Allow one loop iteration per step, then raise the highlighting error."""
    yield from range(min(limit, _MAX_LOOP_STEPS))
    raise RegexBudgetExceeded('Python loop iteration limit exhausted')
