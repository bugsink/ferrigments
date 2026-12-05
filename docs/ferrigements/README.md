# Ferrigements

Ferrigements is a fork of Pygments 2.21.0 with opt-in, budgeted
regular-expression matching for the JavaScript lexer.

The distribution is named `Ferrigements`. It provides the `pygments` import
and the `pygmentize` command, so install it in an environment where it can
replace the Pygments distribution. A dependency on the distribution name
`Pygments` still has to be changed or managed by the consuming application.
The first release targets CPython 3.11 and later. The distribution version
includes a Ferrigements post-release suffix. The `pygments.__version__`
attribute reports the upstream version for compatibility.

```python
from pygments import RegexBudget, RegexBudgetExceeded, highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name

source = "const message = 'hello';"
budget = RegexBudget(20_000)
try:
    html = highlight(
        source, get_lexer_by_name('javascript'), HtmlFormatter(nowrap=True),
        budget=budget,
    )
except RegexBudgetExceeded:
    # Render the original source through your template's normal escaping.
    html = None
```

See [design and maintenance](design.md) for budget semantics, tests, and
upstream merges. Pygments' original documentation lives in [doc/](../../doc).
See [licenses](../../licenses/README.md) for the inherited and bundled code.
