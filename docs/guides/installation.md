# Install ORust

ORust translates `.or` source into Rust and uses Cargo to compile the
result. The release archive contains the CLI, language server, diagnostic
tools, and matching runtime source. The binary installers also configure PATH
and install a minimal stable Rust toolchain through rustup when a working
`rustc` and `cargo` cannot be found.

## Install a published release

On macOS or Linux, run

```sh
curl --proto '=https' --tlsv1.2 -sSf \
  https://raw.githubusercontent.com/Whales-Group/Orust/main/scripts/install-binary.sh | bash
```

On Windows, use PowerShell

```powershell
irm https://raw.githubusercontent.com/Whales-Group/Orust/main/scripts/install.ps1 | iex
```

Review the [release assets](https://github.com/Whales-Group/Orust/releases)
and installer source before running a remote script. A release for your
operating system and architecture must exist. The installer verifies the
archive against the release's `SHA256SUMS` file. This detects a mismatched
download, but the checksum and archive come from the same release.

The installer uses `~/.orust` by default. Set `ORUST_HOME` to choose another
location or `ORUST_VERSION` to select a release such as `0.1.13`. Set
`ORUST_REPOSITORY` to use a different GitHub repository. Set these variables
in the environment of the installer.

## Manage Rust yourself

A working Rust installation is preserved. If rustup exists but has no working
default toolchain, the installer installs stable with the minimal profile and
sets it as the default. To skip automatic Rust setup, set
`ORUST_INSTALL_RUST=0` before installation.

```sh
curl --proto '=https' --tlsv1.2 -sSf \
  https://raw.githubusercontent.com/Whales-Group/Orust/main/scripts/install-binary.sh | ORUST_INSTALL_RUST=0 bash
```

```powershell
$env:ORUST_INSTALL_RUST = '0'
irm https://raw.githubusercontent.com/Whales-Group/Orust/main/scripts/install.ps1 | iex
```

Install Rust and Cargo yourself before building if you skip setup. Windows
MSVC targets may require the [C++ Build Tools and Windows SDK](https://rust-lang.github.io/rustup/installation/windows-msvc.html).
On macOS, a linker is supplied by the Xcode command-line tools. Linux
distributions may require their development-tool packages.

## Verify the installation

Open a new terminal so it reads the updated PATH, then run

```sh
orust --version
orust doctor
rustc --version
cargo --version
```

If commands are missing, check `~/.orust/bin` and the Cargo bin directory
(`~/.cargo/bin` by default). A temporary Unix PATH update is

```sh
export PATH="$HOME/.orust/bin:$HOME/.cargo/bin:$PATH"
```

On Windows, inspect `$env:Path` in a new PowerShell session. Restart editors
after updating PATH so their language server can find the installed tools.

## Build from source

For a checkout, install Rust, Git, and Python 3.9 or later, then run
`python3 scripts/build-release.py` from the repository root. Use
`--no-install` to create an archive without replacing local tools. See the
[publishing guide](../maintainers/publishing.md) for release packaging and
editor distribution.
