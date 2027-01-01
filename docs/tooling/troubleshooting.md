# Troubleshooting

Start with the installed versions and the toolchain report

```sh
orust --version
orust doctor
rustc --version
cargo --version
```

## Commands are missing

Open a new terminal after installing. Check that the ORust bin directory
(`~/.orust/bin` by default) and Cargo bin directory (`~/.cargo/bin` by
default) are on PATH. If you use a custom `ORUST_HOME` or `CARGO_HOME`, use
those locations instead. Restart VS Code or Zed after changing PATH.

## Rust is present but will not build

For rustup installations, inspect `rustup show`. A project can select its
own toolchain with a Rust toolchain override. Confirm that the selected
toolchain is installed. Linker and SDK errors may require platform tools
such as the [MSVC C++ Build Tools](https://rust-lang.github.io/rustup/installation/windows-msvc.html),
Xcode command-line tools, or your Linux distribution's development packages.

## Cargo cannot resolve dependencies

Check the project's `Cargo.toml`, selected features, and network access.
Run `orust fetch` to populate Cargo's cache. Offline builds cannot retrieve
missing crates. When using a lockfile in CI, use the Cargo locking options
appropriate to the operation.

## A source file fails to compile

Run `orust check src/main.or` and address the first diagnostic. Use
`orust explain OR0005` for a registered error code. Inspect
`orust emit src/main.or` to see the translation. Generated project files are
written under `target/rust` and may be overwritten on the next build.

## Editor language is unknown

Confirm the file ends in `.or`, the extension is enabled, and
`orust-lsp` is visible to the editor process. In Zed, reinstall the prepared
development extension after moving the checkout or changing the grammar.
See the [VS Code guide](../../vscode-extension/README.md) and
[Zed guide](../../zed-extension/README.md) for configuration and icon themes.

## Report an issue

Include the operating system and architecture, versions from the commands
above, the command that failed, and a minimal `.or` file. Remove secrets,
private paths, and sensitive data from logs before sharing them on
[GitHub](https://github.com/Whales-Group/Orust/issues).
