# Licenses and provenance

Pygments and original Ferrigments changes are licensed under
[BSD-2-Clause](../LICENSE). The upstream authors are listed in
[AUTHORS](../AUTHORS). The upstream base is Pygments 2.21.1 with changes through
[ce171c10](https://github.com/pygments/pygments/commit/ce171c100526ad30a32c9f9862fd9016957fb1cf).

The vendored [RustPython SRE engine](../rust/vendor/rustpython-sre/SOURCE.md)
keeps the [MIT license](../rust/vendor/rustpython-sre/LICENSE) and
[CPython notices](../rust/vendor/rustpython-sre/LICENSE-CPython). The
[Secret Labs notice](../rust/vendor/rustpython-sre/LICENSE-SRE) explains
the terms for redistributing SRE. It refers to the
[CNRI license for Python 1.6](../rust/vendor/rustpython-sre/LICENSE-CNRI-Python-1.6).
The wheel includes all four files.

The wheel links the MIT-licensed options of the dual-licensed runtime crates.
This directory carries the original license files for the crates in
[Cargo.lock](../Cargo.lock), including build-only and target-specific crates.
Their source packages come from crates.io at the recorded versions.

| Cargo package | License declared by the crate |
|---|---|
| [heck-0.5.0](heck-0.5.0/) | MIT OR Apache-2.0 |
| [libc-0.2.191](libc-0.2.191/) | MIT OR Apache-2.0 |
| [once_cell-1.21.4](once_cell-1.21.4/) | MIT OR Apache-2.0 |
| [portable-atomic-1.15.0](portable-atomic-1.15.0/) | Apache-2.0 OR MIT |
| [proc-macro2-1.0.107](proc-macro2-1.0.107/) | MIT OR Apache-2.0 |
| [pyo3-0.30.1](pyo3-0.30.1/) | MIT OR Apache-2.0 |
| [pyo3-build-config-0.30.1](pyo3-build-config-0.30.1/) | MIT OR Apache-2.0 |
| [pyo3-ffi-0.30.1](pyo3-ffi-0.30.1/) | MIT OR Apache-2.0 |
| [pyo3-macros-0.30.1](pyo3-macros-0.30.1/) | MIT OR Apache-2.0 |
| [pyo3-macros-backend-0.30.1](pyo3-macros-backend-0.30.1/) | MIT OR Apache-2.0 |
| [quote-1.0.47](quote-1.0.47/) | MIT OR Apache-2.0 |
| [syn-3.0.10](syn-3.0.10/) | MIT OR Apache-2.0 |
| [target-lexicon-0.13.6](target-lexicon-0.13.6/) | Apache-2.0 WITH LLVM-exception |
| [unicode-ident-1.0.27](unicode-ident-1.0.27/) | (MIT OR Apache-2.0) AND Unicode-3.0 |

The string-only HTML helpers in `ferrigments/_vendor/django_html.py` are
adapted from Django 5.2.15 under its [BSD-3-Clause license](django/LICENSE).
