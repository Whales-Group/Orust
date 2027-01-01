# Rustplain

Rustplain explains Rust compiler and Cargo diagnostics in plain language. It
can read a saved JSON stream or wrap a Cargo command directly.

## Read diagnostics

Pass a file containing one Cargo or rustc JSON diagnostic per line, or use
standard input.

```sh
cargo run -p rustplain-cli -- --from-json diagnostics.json
cargo check --message-format=json 2>&1 | cargo run -p rustplain-cli -- --from-json -
```

The parser retains codes, spans, labels, child messages, suggestions, and
macro expansion information. Use `--raw` to preserve the original input.

## Wrap Cargo

After installing the `rustplain` binary, run

```sh
rustplain check
rustplain build
rustplain test --package my_app -- --nocapture
rustplain clippy --workspace --all-targets
rustplain run --package my_app -- --help
```

Rustplain requests Cargo's JSON messages, renders diagnostics, passes through
other events, and returns Cargo's exit status. Cargo's stderr remains visible.
Use `rustplain --raw check --workspace` to retain the JSON stream.

## Cargo subcommand

Install the separate `cargo-plain` executable to invoke it as a Cargo
subcommand.

```sh
cargo install --path crates/rustplain-cli --bin cargo-plain
cargo plain check
```
