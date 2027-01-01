# Annotations and documentation tags

ORust has two forms of `@` syntax.

- A code annotation appears on a declaration. For example,
  `export @rustName("ExternalUser") class User {}` controls the Rust-facing
  name while ORust callers continue to use `User`.
- A documentation tag appears inside a documentation comment. For example,
  `/// @param id The database identifier.` describes a parameter for readers
  and documentation tools.

Place tags in `///`, `/** ... */`, or inner documentation comments as
appropriate. Ordinary comments remain source notes. Unknown tags are retained
as metadata and can produce a documentation lint.

Documentation tags generally describe an API. The `@deprecated` tag also
emits Rust's `#[deprecated]` attribute, so callers can receive a compiler
warning. Include a replacement and a version where appropriate.

See [comments](comments.md) for attachment rules and
[testing](../tooling/testing.md) for executable examples.
