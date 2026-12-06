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

A tick pays for VM instructions, backtracking and scans. Lexer preprocessing
and subject preparation also spend steps in proportion to input length. A
balance limits matcher work and has no fixed conversion to elapsed time.
Exhaustion raises `RegexBudgetExceeded`, a subclass of `TimeoutError`.
Build the rendered frame in memory before returning it so a failed match
can fall back to escaped source without emitting partial highlighting.

## Python loop limits

Each explicit Python `while` in `pygments/` advances a counter before running
its body. Use the input length, token depth or queue length when that gives a
bound. The two core lexer loops allow extra iterations for legitimate empty
matches and state changes. Every counter has a hard ceiling of 16,777,216
iterations, including where the length of a stream is unknown.

These counters run even without a regex budget. Exhaustion raises the same
`RegexBudgetExceeded` exception and does not spend regex ticks. A counter
limits iterations of its loop. It does not impose a deadline on a loop body
or on the whole highlighting call.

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

If a match needs more memory, highlighting raises `RegexBudgetExceeded`,
just as it does when it runs out of ticks. The limit covers memory used
by the matcher while it works. Source text and highlighted output have
their own memory costs.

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

Ferrigments owns `.github/workflows/`. Preserve that directory on upstream
merges. CI runs both Python test suites, Rust tests, and lint checks.

Update the distribution version, wait for CI on the release commit to pass,
and push a matching annotated tag with the release notes. The workflow
builds a source distribution and CPython stable-ABI wheels for Linux, macOS,
and Windows on x86-64 and ARM64, then publishes them on GitHub Releases.
To start the workflow manually, run Release from `main` with the existing tag.
