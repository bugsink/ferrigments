# Design and maintenance

## Work budget

Ferrigments uses one request-local `RegexBudget` for all built-in lexers.
Activate it around lexer selection and rendering with
`with regex_budget(balance):`, or pass it to `lex()` or `highlight()`. An
integer allocates a fresh balance. An existing `RegexBudget` exposes its
`remaining` steps and can be reused for several frames.

Under a budget, Pygments' regex calls use an internal adapter. That includes
rule tables, direct calls by lexers and formatters, and lexers invoked from
callbacks. The budget belongs to the caller's context and follows nested calls.
Ordinary calls retain CPython's matcher. The adapter is local to Pygments.
Keep the application's own source-dependent regex calls inside the same
adapter when adding highlighting code.

### Where ticks come from

RustPython supplies the regex interpreter. Ferrigments added the tick
counter and the calls that spend from it directly in the vendored engine.
`State::charge()` subtracts from the balance and stops the match if there
aren't enough ticks left.

The engine charges as it runs a regex instruction, resumes a saved state
while backtracking, or scans characters and character sets. A shortcut that
skips a range of characters charges for the whole range in one call. Python
also charges this balance by input length when it preprocesses lexer input
or prepares text for the Rust matcher for the first time.

Trying another match position or calling another lexer uses the same
balance. A tick measures work as defined by these checks. It has no fixed
conversion to elapsed time. Running out raises `RegexBudgetExceeded`, a
subclass of `TimeoutError`. Build the rendered frame in memory so a failed
match can fall back to escaped source without emitting partial output.

## Python loop limits

We used Python's abstract syntax tree (AST) to find every `while` in
`ferrigments/`, then read each loop to see what made it advance or stop. For
example, a loop that removes one item per pass can use the starting queue
length. The Wikitext scanner can use the length of the text it scans, plus
one last attempt to find the delimiter. The core lexer loops need extra
room because a rule can change states without consuming a character.

Each loop calls `next()` on a counter before running its body. The helper
caps all counters at 16,777,216 iterations and uses that limit for streams
whose length is unknown. The AST test checks that new `while` loops also
start with a counter check.

The counters work even when no regex budget is active. Running out raises
`RegexBudgetExceeded` and leaves the regex tick balance alone. The limit
counts loop iterations. A single iteration can still take time.

## Regex engine

CPython supplies compiled instructions. The matching engine uses the
RustPython SRE interpreter in `rust/vendor/rustpython-sre`, with indexed
buffers in place of pointers and metering on matching paths. Python supplies
the Unicode properties needed by the engine so that they follow the running
interpreter. The native extension and engine forbid unsafe Rust. The
extension and compiled rules load on first budgeted use. The private
CPython bytecode format is checked when compiling a rule for Rust.

### Memory used during a regex match

When a regex tries different ways to match, it saves data so it can go
back and try again. Ferrigments gives each match in the Rust engine
4 MiB for that work, including any nested matches. Change the limit
with `RegexBudget(steps, max_match_bytes=...)`.

Rust gives us the pieces to do this. The matcher keeps its temporary data
in `Vec`s. We wrap those vectors and use `Vec::capacity()` to count the space
they hold, even if some slots are empty. Before calling `try_reserve_exact()`
to grow a vector, we check that the old and new buffers can both fit. Moving
the data can briefly require both. When a vector goes away, Rust calls
its `Drop` implementation and we give those bytes back to the match.

All those vectors share the same counter, including the ones created by a
nested match. If a buffer cannot grow within the limit, PyO3 passes the
error back to Python, where Ferrigments raises `RegexBudgetExceeded`.
That is the same exception callers handle when they run out of ticks.
Source text and highlighted output have their own memory costs.

## Build and tests

Use CPython 3.11 or later with Rust 1.85 or later. Run inside a fresh
development virtual environment.

```sh
python -m pip install 'maturin>=1.9,<2' 'pytest~=8.2' wcag-contrast-ratio
maturin develop --release --locked
python -m pytest -q tests tests_ferrigments
cargo test --workspace --locked
```

Build distributions with `maturin build --release --locked` and
`maturin sdist`. Install the wheel in a clean environment to verify the
distribution metadata and native module. The original Pygments suite remains
in `tests/`. Ferrigments-specific tests live in `tests_ferrigments/`. Keep
upstream fixtures and expectations intact and investigate parity failures.

## Upstream merges and releases

`upstream/master` follows Pygments, and Ferrigments changes live on `main`.
Merge new releases using Git ancestry. Keep the regex import substitutions
mechanical and review new ways of invoking a regex in the upstream changes.
Review native bytecode compatibility, packaging version, notices, and both
test suites on each update.

The [vendored RustPython engine](../../rust/vendor/rustpython-sre/SOURCE.md)
has its own upstream and update steps.

Ferrigments owns `.github/workflows/`. Preserve that directory on upstream
merges. CI runs both Python test suites, Rust tests, and lint checks.

Update the distribution version and push a matching annotated tag with the
release notes. The release workflow runs CI on the tagged commit and builds
a source distribution and CPython stable-ABI wheels for Linux, macOS, and
Windows on x86-64 and ARM64. It publishes the distributions on GitHub
Releases after CI and the builds pass. Publishing to PyPI requires approval.
To start the workflow manually, run Release from `main` with the existing tag.
