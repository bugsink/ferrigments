# RustPython SRE engine

Ferrigments ships a modified copy of
[RustPython SRE engine 0.6.0](https://crates.io/crates/rustpython-sre_engine/0.6.0)
from RustPython commit
[b2626c56](https://github.com/RustPython/RustPython/tree/b2626c56dedfbd7d6f516e53f2fc392a514a0b31/crates/sre_engine).
Ferrigments commit `6f447101` is the original import. Its four Rust
source files and MIT license match the published crate byte for byte.

Ferrigments adapted the interpreter to run regex instructions compiled by
CPython, rewrote parts of it to use safe Rust, and added limits on work and
temporary memory. The original Secret Labs copyright stays in
`src/constants.rs`. See [the license list](../../../licenses/README.md)
for the notices shipped with this copy.

## Updating the RustPython copy

Updating Pygments leaves this code at the recorded RustPython revision.
To update the engine, compare three copies of the Rust files: the old
unmodified crate, the new crate, and the copy in this directory. The
local changes are visible with:

```sh
git diff 6f447101 HEAD -- rust/vendor/rustpython-sre/src
```

Keep the new source import separate from our changes. When carrying our
changes forward, check any new code that scans input, retries matches, or
allocates matcher buffers. Check the Rust version we support, keep the
upstream notices, and update the version and import commit above. Run the
Rust tests and the budgeted Pygments fixtures on the supported CPython
versions before releasing the updated engine.
