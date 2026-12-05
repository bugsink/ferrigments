# Design and maintenance

## Regex budgets

`lex()` and `highlight()` accept a keyword-only `budget` argument. An integer
allocates a fresh budget for that call. A `RegexBudget` can be reused across
calls, and its `remaining` property exposes the live balance. A request can use
one balance for several source frames. Token iteration spends the budget as it
runs. Keep the mutable balance with the request that owns it.

The budget measures regex VM steps, including failed rule attempts, VM
instructions, backtracking and backreference comparisons. Exhaustion raises
`RegexBudgetExceeded`, a subclass of `TimeoutError`. These units measure
matcher work rather than elapsed or CPU time. Lexer selection, rule compilation,
input normalization, callbacks, and formatting are outside the budget. A
formatter given a caller-owned output stream can have written partial output
when a later match runs out of steps. For a plain-text fallback, build the
highlighted result in memory before returning it.

The first supported lexer is exactly Pygments' `JavascriptLexer`. A subclass
or a different lexer raises `RegexBudgetUnsupported` before yielding tokens.
The budgeted lexer accepts Unicode scalar text after Pygments decodes and
normalizes the input. Python strings containing unpaired surrogates raise a
Unicode encoding error when passed to the native extension. Calls without a
budget retain the upstream matcher.

## Matcher and startup

Pygments expands the JavaScript rule table and handles state transitions,
callbacks, filters, and formatting. Ferrigements compiles the ordered rules for
each state into a Rust matcher and asks it for the first matching rule and its
capture spans. Batching rule attempts keeps one Python-to-Rust call per
position and state. The same balance reaches every attempted match.

The native extension is loaded when a budget is used. JavaScript rules are
compiled lazily for the chosen matcher and cached. The prototype measured
about 15 ms for Pygments' JavaScript rule setup and 0.8 ms for direct Rust
compilation in fresh processes. A build-time RustPython archive took 0.45 ms
and added about 54 KiB for JavaScript. Lazy compilation avoids maintaining
generated archives. These measurements cover rule setup on one machine.
An installed-wheel check on CPython 3.12 measured about 16 ms from
constructing the lexer and formatter through the first highlight with
Pygments, versus 2.2 ms with a Ferrigements budget. On the same short
JavaScript frame, warm calls took 0.14 ms with Pygments, 0.15 ms with
Ferrigements' ordinary path, and 0.20 ms with a budget. These medians came
from fresh processes with warm filesystem caches. Real worker startup and
other grammars would be the basis for reconsidering precompilation.

The metered [cw-regex](../../rust/vendor/cw-regex/SOURCE.md) VM is written in
safe Rust. The extension gets the Unicode character classifications used by
the JavaScript regexes from Python so word boundaries, whitespace and decimal
classes follow the interpreter's Unicode version. The engine is scoped to the
audited lexer. Its support for Python regex syntax is incomplete, and changes
to the JavaScript rules need token parity checks. RustPython matched more
Python semantics in the comparison, but uses raw-pointer cursors and accepts
CPython-private bytecode. Ferroni's cooperative clock checks are tied to
backtracking, and fancy-regex only caps backtracking per match.

## Build and tests

Use CPython 3.11 or later with Rust 1.85 or later. Run inside a fresh
development virtual environment. The upstream suite uses pytest and
wcag-contrast-ratio.

```sh
python -m pip install 'maturin>=1.9,<2' 'pytest~=8.2' wcag-contrast-ratio
maturin develop --release --locked
python -m pytest -q tests
python -m pytest -q tests_ferrigements
cargo test --workspace --locked
```

Build distributions with `maturin build --release --locked` and
`maturin sdist`. Install the wheel in a clean environment to verify the
distribution metadata and native module. The original Pygments suite remains
in `tests/`. Ferrigements-specific tests live in `tests_ferrigements/`. Keep
upstream fixtures and expectations intact and investigate any parity failure.

## Upstream merges and releases

`upstream/master` follows Pygments, and Ferrigements changes live on `main`.
Merge Pygments releases using their Git ancestry. A shallow checkout can be
deepened to find the merge base. Keep changes to existing Python files
concentrated at the adapter and API points, and keep our architecture
documentation in this directory. Review the native rule scope, packaging
version, notices, and both test suites on each update.

Ferrigements owns `.github/workflows/`. Preserve that directory on upstream
merges and review the rest of the upstream changes normally. CI runs both
Python test suites, the Rust workspace tests, and lint checks.

To release, update the distribution version in `pyproject.toml`, wait for CI
on the release commit to pass, and push a matching annotated tag such as
`v2.21.0.post1` with the release notes. The tag builds a source distribution and CPython stable-ABI
wheels for Linux (glibc and musl), macOS, and Windows, on x86-64 and ARM64.
The workflow publishes them on GitHub Releases after all builds pass.
To start the workflow manually, run Release from `main` with the existing tag.
