"""HTML fragment helpers used by HtmlFormatter and custom wrappers."""

try:
    from django.utils.html import conditional_escape, format_html
    from django.utils.safestring import mark_safe
except ModuleNotFoundError as exc:
    if exc.name != 'django':
        raise
    from ferrigments._vendor.django_html import conditional_escape, format_html, mark_safe


def safe_join(separator, parts):
    return mark_safe(conditional_escape(separator).join(map(conditional_escape, parts)))
