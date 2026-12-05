"""Adapt Pygments' JavaScript rules to the native matcher."""

from functools import cache

from pygments._regex_budget import RegexBudget, RegexBudgetExceeded, RegexBudgetUnsupported
from pygments.lexer import RegexLexerMeta
from pygments.lexers.javascript import JavascriptLexer
from pygments.token import _TokenType
from pygments.util import Future


class _NativeRegexLexerMeta(RegexLexerMeta):
    def _process_regex(cls, regex, rflags, state):
        from pygments._ferrigements import Pattern

        if isinstance(regex, Future):
            regex = regex.get()
        return Pattern(regex, rflags)

    def _process_default_match(cls):
        from pygments._ferrigements import Pattern

        return Pattern('', 0)


@cache
def _javascript_rules():
    from pygments._ferrigements import Rules

    class NativeJavascriptLexer(JavascriptLexer, metaclass=_NativeRegexLexerMeta):
        pass

    # Compile through the upstream metaclass so includes, words and state
    # transitions are expanded the same way for both matchers.
    try:
        definitions = NativeJavascriptLexer()._tokens
    except ValueError as exc:
        raise RegexBudgetUnsupported('the JavaScript lexer uses an unsupported regex') from exc

    states = {}
    for name, entries in definitions.items():
        patterns = []
        actions = []
        for pattern, action, transition in entries:
            if action is not None and type(action) is not _TokenType:
                if not getattr(action, '_regex_budget_safe', False):
                    raise RegexBudgetUnsupported('the JavaScript lexer uses an unsupported token callback')
            patterns.append(pattern)
            actions.append((action, transition))
        states[name] = Rules(patterns), actions
    return states


class _Match:
    __slots__ = ('_text', '_spans')

    def __init__(self, text, spans):
        self._text = text
        self._spans = spans

    def group(self, number=0):
        span = self._spans[number]
        return self._text[slice(*span)] if span is not None else None

    def start(self, number=0):
        span = self._spans[number]
        return span[0] if span is not None else -1

    def end(self, number=0):
        span = self._spans[number]
        return span[1] if span is not None else -1


def budgeted_tokens(code, lexer, budget):
    if type(lexer) is not JavascriptLexer:
        raise RegexBudgetUnsupported('regex budgets are supported only by the JavaScript lexer')

    from pygments._ferrigements import BudgetExceeded, Subject

    if not isinstance(budget, RegexBudget):
        budget = RegexBudget(budget)
    states = _javascript_rules()

    def tokenize(text):
        if not budget.remaining:
            raise RegexBudgetExceeded('regex step budget exhausted')
        # Use Python's Unicode classifications for \w, \s, \d and \b. The
        # ASCII fast path matches Python without a per-character table.
        properties = b'' if text.isascii() else bytes(
            char.isalnum() | (char.isspace() << 1) | (char.isdecimal() << 2)
            for char in text
        )
        subject = Subject(text, properties)

        def match_rules(state, text, position):
            rules, actions = state
            matched = rules.match_at(subject, position, budget._native)
            if matched is None:
                return None
            index, spans = matched
            action, transition = actions[index]
            return _Match(text, spans), action, transition

        try:
            yield from lexer._get_tokens_unprocessed(text, ('root',), states, match_rules)
        except BudgetExceeded:
            raise RegexBudgetExceeded('regex step budget exhausted') from None

    return lexer._get_tokens(code, tokenize=tokenize)
