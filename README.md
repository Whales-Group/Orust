<div align="center">
  <img src="vscode-extension/icons/orust.png" width="88" height="88" alt="ORust logo">
  <h1>ORust</h1>
  <p><strong>Object-oriented development for Rust.</strong></p>
  <p>Developed by Digitwhale Innovations Limited.</p>
  <p>ORust brings the classes, interfaces, and patterns developers know from their favorite languages to the Rust ecosystem. Write <code>.or</code> files, generate Rust, and build with Cargo.</p>
  <p>
    <a href="https://github.com/Whales-Group/Orust/actions/workflows/release.yml"><img src="https://github.com/Whales-Group/Orust/actions/workflows/release.yml/badge.svg" alt="CI status"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-copper" alt="MIT license"></a>
    <a href="https://github.com/Whales-Group/Orust/releases"><img src="https://img.shields.io/github/v/release/Whales-Group/Orust?label=release" alt="Latest release"></a>
  </p>
  <p>
    <a href="#get-started">Getting started</a> ·
    <a href="docs/">Documentation</a> ·
    <a href="vscode-extension/README.md">VS Code</a> ·
    <a href="zed-extension/README.md">Zed</a> ·
    <a href="https://github.com/Whales-Group/Orust/releases">Releases</a>
  </p>
</div>

## Hello, ORust

```orust
class Counter {
  int value = 0;

  void increment() {
    value = value + 1;
  }
}

void main() {
  var counter = new Counter();
  counter.increment();
  print(counter.value);
}
```

Run the program with `orust run` to print `1`. ORust generates Rust under
`target/rust/` and invokes Cargo to compile it.

## Get started

ORust builds require Rust and Cargo. The binary installers detect a working
toolchain and preserve it. If none is available, they install stable Rust with
the minimal profile using [rustup](https://rustup.rs/). This requires an
internet connection. Windows may also require the
[MSVC C++ Build Tools](https://rust-lang.github.io/rustup/installation/windows-msvc.html).

For a published ORust release, install the prebuilt tools on macOS or Linux

```sh
curl --proto '=https' --tlsv1.2 -sSf \
  https://raw.githubusercontent.com/Whales-Group/Orust/main/scripts/install-binary.sh | bash
```

On Windows, use PowerShell

```powershell
irm https://raw.githubusercontent.com/Whales-Group/Orust/main/scripts/install.ps1 | iex
```

The installers verify the release archive against `SHA256SUMS` and add
`~/.orust/bin` to the user PATH where possible. To skip automatic Rust setup,
set `ORUST_INSTALL_RUST=0` before running the installer. Install Rust yourself
before building if you skip it. Open a new terminal and run

```sh
orust --version
orust doctor
orust new hello-orust
cd hello-orust
orust run
```

If no release is available for your platform, build from source instead

```sh
git clone https://github.com/Whales-Group/Orust.git
cd Orust
python3 scripts/build-release.py
```

The build installs the CLI, language server, diagnostic tools, and runtime
under `~/.orust/bin` and prints PATH commands for your shell. Use
`--no-install` to create an archive without changing your installation.
Use `--with-vscode` to also package and install the VS Code extension when
`npx` and `code` are available.
On Windows, run the script with `py -3` if `python3` is unavailable.

## Why ORust

- **Application syntax** with classes, constructors, interfaces, named parameters, records, and generics.
- **Rust ownership** with `lend`, `lend mut`, and `copy`, backed by Rust's ownership and borrowing rules.
- **Async programming** with tasks, streams, channels, and Tokio integration.
- **Rust interoperability** through Rust blocks, imports, handwritten `.rs` modules, and Cargo dependencies.
- **Developer tooling** with diagnostics, formatting, linting, generated Rust output, and editor language servers.

## Work in your editor

| Editor | Setup |
| --- | --- |
| [Visual Studio Code](vscode-extension/README.md) | Install a packaged VSIX or launch the extension development host. |
| [Zed](zed-extension/README.md) | Prepare the Tree-sitter grammar and install the development extension. Select the ORust icon theme for file icons. |

Both integrations use `orust-lsp` for language features and formatting. LLDB
currently debugs generated Rust in `target/rust/src/`. Breakpoints and stepping
in `.or` files require source-map support.

## Explore the language

Start with the [documentation website](https://whales-group.github.io/Orust/docs/)
for the guided first project, language guides, testing, and troubleshooting.
The [repository documentation index](docs/README.md) also links to detailed
language and implementation references.

| Topic | Read more |
| --- | --- |
| Classes and records | [Records](docs/language/records.md) · [Traits](docs/language/traits.md) |
| Ownership | [Ownership and cleanup](docs/language/drop.md) |
| Concurrency | [Async and Tokio](docs/language/async.md) |
| Rust and Cargo | [Modules](docs/language/modules.md) · [Interoperability](docs/language/rust-orust-interop-tags.md) |
| Diagnostics | [Diagnostic codes](docs/tooling/diagnostics.md) |
| Examples | [Example programs](examples/) |

## Toolchain commands

| Command | Purpose |
| --- | --- |
| `orust new my-app` | Create an application |
| `orust new my-lib --lib` | Create a library |
| `orust run` | Generate, compile, and run |
| `orust build` | Compile the project |
| `orust check` | Validate the project |
| `orust test` | Run project tests |
| `orust format src/main.or` | Format a source file |
| `orust emit src/main.or` | Print generated Rust |
| `orust add serde_json@1` | Add a Cargo dependency |
| `orust explain OR0005` | Explain a diagnostic |

## Documentation and publishing

- [Documentation index](docs/), [runtime architecture](docs/architecture/runtime.md), and [Rust code generation](docs/architecture/code-generation.md)
- [Release and marketplace publishing guide](docs/maintainers/publishing.md)
- [Release maintenance](docs/maintainers/releasing.md)
- [Website development and GitHub Pages setup](website/README.md)

The documentation website is designed for
[GitHub Pages](https://whales-group.github.io/Orust/) once Pages is enabled and
the deployment workflow has run.

## Contributing

Install Rust, clone the repository, and run the workspace checks

```sh
cargo fmt --all -- --check
cargo test --workspace
cargo build --locked -p orust-cli -p orust-lsp
```

The compiler lives in `crates/`, the Tree-sitter grammar in
`tree-sitter-orust/`, and the editor integrations in `vscode-extension/` and
`zed-extension/`. Open an [issue](https://github.com/Whales-Group/Orust/issues)
with a minimal `.or` example and the output of `orust doctor` when reporting a
problem.

## License

ORust is distributed under the [MIT License](LICENSE).
