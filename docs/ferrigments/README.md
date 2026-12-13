# Ferrigments

Ferrigments is a Pygments fork with opt-in in-process work budgets for
syntax highlighting. Install it with `pip install ferrigments` or download
a wheel from [GitHub Releases](https://github.com/bugsink/ferrigments/releases).
Ferrigments provides the `ferrigments` import and command. It can be installed
in the same environment as Pygments.

```python
from ferrigments import RegexBudget, RegexBudgetExceeded, highlight, regex_budget
from ferrigments.formatters import HtmlFormatter
from ferrigments.lexers import get_lexer_by_name

source = "message = 'hello'"
balance = RegexBudget(3_000_000)
try:
    with regex_budget(balance):
        html = highlight(source, get_lexer_by_name('python'), HtmlFormatter(nowrap=True))
except RegexBudgetExceeded:
    # Render the original source through your template's normal escaping.
    html = None
```

Share the same balance across frames if you want to limit the cost of a page.
You can also pass `budget=balance` directly to `highlight()` or `lex()`.
The budget counts work in the matcher and charges for preparing source text.
On an Intel Core i7-10510U, a 25-frame Bugsink workload spanning 14
languages spent about 695,000 ticks per page. Repeating the workload
through Bugsink's frame renderer took 157 ms to exhaust three million
ticks and 210 ms to exhaust four million ticks, both medians. Bugsink's
local integration uses three million ticks to leave room for load.
Tune the starting balance for your own workload.

Use `ferrigments -f raw` to inspect the token stream a lexer produces.
Ferrigments omits Pygments' raw-token reader, which creates process-wide
token types from names in its input.

See [design and maintenance](design.md) for budget semantics, tests, and
upstream merges. Pygments' original documentation lives in [doc/](../../doc).
See [licenses](../../licenses/README.md) for inherited and bundled code.
