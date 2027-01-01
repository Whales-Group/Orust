# ORust documentation

ORust provides an object-oriented source language that compiles to Rust and
uses Cargo to build the result. Start with installation and a small project,
then explore the language and tooling references.

## Start here

- [Install ORust](guides/installation.md) explains binary releases, Rust setup, PATH, and source builds.
- [First project](https://whales-group.github.io/Orust/first-project/) walks through a counter, a test, and the generated Rust.
- [Documentation website](https://whales-group.github.io/Orust/docs/) contains the full guided reference. The site becomes available after GitHub Pages is enabled and deployed.

## Language reference

- [Classes and interfaces](language/classes.md), [traits and associated types](language/traits.md), and [polymorphism](language/polymorphism.md)
- [Modules and Cargo](language/modules.md), [naming](language/naming.md), and [Rust interoperability](language/rust-orust-interop-tags.md)
- [Ownership and cleanup](language/drop.md), [recursive types](language/recursive-types.md), and [async and Tokio](language/async.md)
- [Errors and recovery](language/errors.md), [records](language/records.md), and [patterns](language/patterns.md)
- [Strings](language/strings.md), [numbers](language/numbers.md), [slices](language/slices.md), and [iterators](language/iterators.md)
- [Comments](language/comments.md) and [annotations versus documentation tags](language/annotations-vs-doc-tags.md)

## Tooling

- [Testing](tooling/testing.md) and [troubleshooting](tooling/troubleshooting.md)
- [Diagnostics](tooling/diagnostics.md), [error codes](tooling/error-codes.md), and [error translation](tooling/error-translation.md)
- [Rustplain](tooling/rustplain.md)
- [VS Code](../vscode-extension/README.md) and [Zed](../zed-extension/README.md) setup

## Architecture and maintenance

- [Runtime architecture](architecture/runtime.md), [code generation](architecture/code-generation.md), and [design decisions](architecture/decisions.md)
- [Publishing](maintainers/publishing.md) and [release maintenance](maintainers/releasing.md)
- [Website development and deployment](../website/README.md)

See [examples](../examples/) for source files and the
[bank ledger project](../projects/todo-server/README.md) for a multi-module
application.
