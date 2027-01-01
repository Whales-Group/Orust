# Rust code generation

ORust translates its syntax into Rust, then Cargo and rustc build the result.
The generated project is written under `target/rust/`. Rust's type checker,
borrow checker, and lints remain part of the build.

## Inspect the output

```sh
orust emit src/main.or --no-comments
orust build
cargo clippy --manifest-path target/rust/Cargo.toml -- -W clippy::all
```

Use `rustfmt` on a copy of emitted source when reviewing its layout. Generated
files are overwritten on the next build, so make changes in the ORust source
or compiler. Clippy findings in generated code may indicate an emitter
improvement worth reporting with a small source example.

## Ownership and safety

- Prefer borrowing with `lend` when a function only needs temporary access.
  Use `copy` when a separate owned value is required and the type supports it.
- Keep mutable access narrow. Rust checks ownership, lifetimes, and aliasing
  when the generated project compiles.
- Rust blocks and imported Rust code can use capabilities outside ORust's
  surface syntax. Review those blocks and their dependencies before relying
  on their safety properties.
- Shared methods currently support straight-line statements. Unsupported
  control flow produces a Rust compilation error instead of being skipped.
- Avoid assuming that compilation proves application-level correctness. Test
  error paths and resource cleanup in the resulting program.

## Performance

Inspect generated code before optimizing. Printing a string literal emits a
Rust literal directly, avoiding an unnecessary owned allocation. Owned
strings, collections, and explicit copies can still allocate. Measure the
release build with representative inputs and inspect the generated Rust when
a profile identifies a bottleneck.

The compiler does not yet guarantee warning-free or optimal Rust for every
language construct. Changes to code generation should include output tests
and, where behavior matters, an executable regression test.
