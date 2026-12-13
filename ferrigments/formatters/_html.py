"""HTML fragment helpers used by HtmlFormatter and custom wrappers."""

try:
    from django.utils.html import conditional_escape, format_html
    from django.utils.safestring import SafeString, mark_safe
except ModuleNotFoundError as exc:
    if exc.name != 'django':
        raise
    from ferrigments._vendor.django_html import SafeString, conditional_escape, format_html, mark_safe


__all__ = ['conditional_escape', 'format_html', 'mark_safe', 'safe_join']


def safe_join(separator, parts):
    sep = conditional_escape(separator)
    return SafeString(sep.join(part if type(part) is SafeString else conditional_escape(part)
                               for part in parts))
