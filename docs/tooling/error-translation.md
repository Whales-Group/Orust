# Error translation

ORust uses Cargo's JSON diagnostics to present Rust compilation failures in
language terms. The diagnostic crate maps recognized Rust error codes to
stable ORust codes and renders suggested actions. Unrecognized messages retain
their Rust wording.

## Follow a diagnostic

1. Run `orust check src/main.or` or `orust lint src/main.or`.
2. Read the first error and its source location. Some generated locations cannot
   be mapped back to an ORust span.
3. Run `orust explain OR0005` (or the reported code) for background and fixes.
4. If needed, inspect `orust emit src/main.or` and the generated project in
   `target/rust/`. Linting uses a separate `target/orust-lint/` directory.

## Mapping and limitations

`orust-diag` parses Cargo JSON and uses generated span mappings when
available. Standalone emission can provide mappings. Project-tree generation
currently returns no span mappings, so a project diagnostic may lack a precise
source location. Rust's original diagnostics and the emitted source can help
identify the corresponding declaration.

The translator changes presentation only. Rust remains responsible for type,
borrow, lifetime, and trait checking. See the [code registry](error-codes.md)
and [diagnostic examples](diagnostics.md) for common fixes.

## Add a diagnostic

When adding a mapping, update the code registry, explanation, and tests
together. Include a minimal failing ORust example and verify both the message
and the location when a mapping is available. Preserve existing code meanings
so editor integrations can rely on them.
