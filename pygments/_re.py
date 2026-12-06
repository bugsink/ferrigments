"""Pygments' internal regex API.

CPython compiles the patterns. When a highlighting budget is active, every
match runs the resulting instructions in the metered Rust engine.
"""

import re as _stdlib
import sys
from _sre import unicode_tolower
from functools import lru_cache
from operator import index

from pygments._regex_budget import RegexBudgetExceeded, RegexBudgetUnsupported, active_budget
from pygments._loop_limits import _loop_steps


def __getattr__(name):
    if name.isupper() or name in ('escape', 'error', 'PatternError', 'RegexFlag'):
        return getattr(_stdlib, name)
    raise AttributeError(name)


@lru_cache(maxsize=4096)
def compile(pattern, flags=0):
    if isinstance(pattern, _Pattern):
        if flags:
            raise ValueError('cannot process flags argument with a compiled pattern')
        return pattern
    return _Pattern(_stdlib.compile(pattern, flags))


@lru_cache(maxsize=4096)
def _program(pattern, flags):
    from pygments._ferrigments import SrePattern

    if sys.implementation.name != 'cpython' or _stdlib._constants.MAGIC not in (
        20220615, 20221023, 20230612,
    ):
        raise RegexBudgetUnsupported('CPython regex bytecode version is unsupported')
    parsed = _stdlib._parser.parse(pattern, flags)
    code = _stdlib._compiler._code(parsed, flags)
    return SrePattern(code, parsed.state.groups - 1, sys.version_info >= (3, 14))


def _subject(text, budget):
    if text is budget._text:
        return budget._subject
    subjects = budget._subjects
    key = id(text)
    if key in subjects:
        subjects.move_to_end(key)
        budget._text, budget._subject = subjects[key]
        return budget._subject

    from pygments._ferrigments import SreSubject

    budget._spend(len(text))
    if isinstance(text, str) and text.isascii():
        subject = SreSubject.ascii(text)
    elif isinstance(text, str):
        non_ascii = {char for char in text if not char.isascii()}
        non_ascii.update(chr(unicode_tolower(ord(char))) for char in tuple(non_ascii))
        properties = [
            (ord(char), unicode_tolower(ord(char)), ord(char.upper()[0]),
             char.isalnum() | (char.isspace() << 1) | (char.isdecimal() << 2))
            for char in non_ascii
        ]
        subject = SreSubject(list(map(ord, text)), properties)
    else:
        subject = SreSubject(list(text), [])
    if len(subjects) >= 4:
        subjects.popitem(last=False)
    subjects[key] = (text, subject)
    budget._text = text
    budget._subject = subject
    return subject


class _Match:
    __slots__ = ('re', 'string', 'pos', 'endpos', 'regs', 'lastindex')

    def __init__(self, pattern, text, pos, endpos, spans, lastindex):
        self.re = pattern
        self.string = text
        self.pos = pos
        self.endpos = endpos
        self.regs = tuple(span if span is not None else (-1, -1) for span in spans)
        self.lastindex = lastindex if lastindex >= 0 else None

    @property
    def lastgroup(self):
        return next((name for name, group in self.re.groupindex.items() if group == self.lastindex), None)

    def span(self, group=0):
        if isinstance(group, str):
            group = self.re.groupindex.get(group, -1)
        try:
            group = index(group)
        except TypeError:
            raise IndexError('no such group') from None
        if not 0 <= group < len(self.regs):
            raise IndexError('no such group')
        return self.regs[group]

    def start(self, group=0):
        return self.span(group)[0]

    def end(self, group=0):
        return self.span(group)[1]

    def __getitem__(self, group):
        start, end = self.span(group)
        return self.string[start:end] if start >= 0 else None

    def group(self, *groups):
        if len(groups) > 1:
            return tuple(self[group] for group in groups)
        return self[groups[0] if groups else 0]

    def groups(self, default=None):
        return tuple(self[group] if self.start(group) >= 0 else default
                     for group in range(1, len(self.regs)))

    def groupdict(self, default=None):
        return {name: self[group] if self.start(group) >= 0 else default
                for name, group in self.re.groupindex.items()}

    def expand(self, template):
        empty = self.string[:0]
        parts = _stdlib._parser.parse_template(template, self.re)
        if isinstance(parts, tuple):  # CPython 3.11
            groups, literals = parts
            for offset, group in groups:
                literals[offset] = self[group] or empty
            return empty.join(literals)
        return empty.join((self[part] or empty) if isinstance(part, int) else part for part in parts)


class _Pattern:
    __slots__ = ('_stdlib',)

    def __init__(self, original):
        self._stdlib = original

    @property
    def pattern(self):
        return self._stdlib.pattern

    @property
    def flags(self):
        return self._stdlib.flags

    @property
    def groups(self):
        return self._stdlib.groups

    @property
    def groupindex(self):
        return self._stdlib.groupindex

    def _execute(self, text, start, end, budget, *, search, fullmatch=False, must_advance=False):
        from pygments._ferrigments import BudgetExceeded

        if not budget.remaining:
            raise RegexBudgetExceeded('regex step budget exhausted')
        if isinstance(self.pattern, str) != isinstance(text, str):
            raise TypeError('pattern and string must both be text or both be bytes')
        if self.flags & _stdlib.LOCALE:
            raise RegexBudgetUnsupported('locale-specific byte patterns are unsupported')
        try:
            return _program(self.pattern, self.flags).execute(
                _subject(text, budget), start, end, search, fullmatch, must_advance, budget._native,
            )
        except BudgetExceeded:
            raise RegexBudgetExceeded('regex step budget exhausted') from None

    def _one(self, method, text, pos, endpos):
        budget = active_budget.get()
        if budget is None:
            return getattr(self._stdlib, method)(text, pos, endpos)
        pos = min(len(text), max(0, index(pos)))
        endpos = min(len(text), max(0, index(endpos)))
        result = self._execute(text, pos, endpos, budget, search=method == 'search',
                               fullmatch=method == 'fullmatch')
        if result is not None:
            return _Match(self, text, pos, endpos, *result)
        return None

    def match(self, string, pos=0, endpos=sys.maxsize):
        return self._one('match', string, pos, endpos)

    def search(self, string, pos=0, endpos=sys.maxsize):
        return self._one('search', string, pos, endpos)

    def fullmatch(self, string, pos=0, endpos=sys.maxsize):
        return self._one('fullmatch', string, pos, endpos)

    def finditer(self, string, pos=0, endpos=sys.maxsize):
        budget = active_budget.get()
        if budget is None:
            return self._stdlib.finditer(string, pos, endpos)
        pos = min(len(string), max(0, index(pos)))
        endpos = min(len(string), max(0, index(endpos)))
        return self._iterate(string, pos, endpos, budget)

    def _iterate(self, string, pos, endpos, budget):
        start = pos
        must_advance = False
        loop_steps = _loop_steps(2 * (endpos - pos + 1))
        while start <= endpos:
            next(loop_steps)
            result = self._execute(string, start, endpos, budget, search=True, must_advance=must_advance)
            if result is None:
                break
            match = _Match(self, string, pos, endpos, *result)
            yield match
            start = match.end()
            must_advance = start == match.start()

    def findall(self, string, pos=0, endpos=sys.maxsize):
        if active_budget.get() is None:
            return self._stdlib.findall(string, pos, endpos)
        if not self.groups:
            return [match[0] for match in self.finditer(string, pos, endpos)]
        if self.groups == 1:
            return [match[1] or string[:0] for match in self.finditer(string, pos, endpos)]
        return [match.groups(string[:0]) for match in self.finditer(string, pos, endpos)]

    def split(self, string, maxsplit=0):
        if active_budget.get() is None:
            return self._stdlib.split(string, maxsplit)
        parts = []
        end = 0
        if maxsplit >= 0:
            for n, match in enumerate(self.finditer(string), 1):
                parts.append(string[end:match.start()])
                parts.extend(match.groups())
                end = match.end()
                if n == maxsplit:
                    break
        parts.append(string[end:])
        return parts

    def sub(self, repl, string, count=0):
        return self.subn(repl, string, count)[0]

    def subn(self, repl, string, count=0):
        if active_budget.get() is None:
            return self._stdlib.subn(repl, string, count)
        parts = []
        end = 0
        n = 0
        if count >= 0:
            for n, match in enumerate(self.finditer(string), 1):
                parts.extend((string[end:match.start()], repl(match) if callable(repl) else match.expand(repl)))
                end = match.end()
                if n == count:
                    break
        parts.append(string[end:])
        return string[:0].join(parts), n


def match(pattern, string, flags=0):
    return compile(pattern, flags).match(string)


def search(pattern, string, flags=0):
    return compile(pattern, flags).search(string)


def fullmatch(pattern, string, flags=0):
    return compile(pattern, flags).fullmatch(string)


def finditer(pattern, string, flags=0):
    return compile(pattern, flags).finditer(string)


def findall(pattern, string, flags=0):
    return compile(pattern, flags).findall(string)


def split(pattern, string, maxsplit=0, flags=0):
    return compile(pattern, flags).split(string, maxsplit)


def sub(pattern, repl, string, count=0, flags=0):
    return compile(pattern, flags).sub(repl, string, count)


def subn(pattern, repl, string, count=0, flags=0):
    return compile(pattern, flags).subn(repl, string, count)


class Rules(list):
    """Compiled rules for one lexer state."""

    _native = None

    def native(self):
        if self._native is None:
            from pygments._ferrigments import SreRules

            patterns = []
            for match, _, _ in self:
                pattern = getattr(match, '__self__', None)
                if not isinstance(pattern, _Pattern):
                    raise RegexBudgetUnsupported('lexer supplied an unmetered regex')
                patterns.append(_program(pattern.pattern, pattern.flags))
            self._native = SreRules(patterns)
        return self._native


def match_rules(rules, text, pos, endpos=None):
    """Yield the first matching rule, preserving the rule loop's fallback."""
    budget = active_budget.get()
    if budget is None:
        for match, action, transition in rules:
            result = match(text, pos) if endpos is None else match(text, pos, endpos)
            if result is not None:
                yield result, action, transition
                return
        return

    from pygments._ferrigments import BudgetExceeded

    if not isinstance(rules, Rules):
        rules = Rules(rules)
    if not budget.remaining:
        raise RegexBudgetExceeded('regex step budget exhausted')
    endpos = len(text) if endpos is None else min(len(text), endpos)
    try:
        result = rules.native().first_match(_subject(text, budget), pos, endpos, budget._native)
    except BudgetExceeded:
        raise RegexBudgetExceeded('regex step budget exhausted') from None
    if result is not None:
        rule, captures = result
        match, action, transition = rules[rule]
        yield _Match(match.__self__, text, pos, endpos, *captures), action, transition
