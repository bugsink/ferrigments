"""String-only subset of django.utils.html and django.utils.safestring.

Adapted from Django 5.2.15. See licenses/django/LICENSE (BSD-3-Clause).
Django's lazy strings and mark_safe's decorator form require Django itself.
"""

import html


class SafeString(str):
    __slots__ = ()

    def __html__(self):
        return self

    def __str__(self):
        return self

    def __add__(self, rhs):
        if not isinstance(rhs, str):
            return NotImplemented
        value = super().__add__(rhs)
        if isinstance(rhs, SafeString):
            return SafeString(value)
        return value


def mark_safe(value):
    if hasattr(value, '__html__'):
        return value
    return SafeString(value)


def conditional_escape(value):
    if hasattr(value, '__html__'):
        return value.__html__()
    return SafeString(html.escape(str(value)))


def format_html(format_string, *args, **kwargs):
    args_safe = map(conditional_escape, args)
    kwargs_safe = {key: conditional_escape(value) for key, value in kwargs.items()}
    return mark_safe(format_string.format(*args_safe, **kwargs_safe))
