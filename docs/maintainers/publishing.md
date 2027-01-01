# Building and publishing ORust

ORust has three independently distributed parts

- **Toolchain archives** contain the CLI, language server, diagnostic tools, and runtime source.
- **VS Code** distributes the editor integration as a VSIX or through the Visual Studio Marketplace.
- **Zed** distributes the language extension through its extension registry. The icon theme can be submitted separately.

A GitHub release does not automatically publish either editor extension. Review and
publish each distribution when it is ready.

## Build locally

Install Rust and Cargo, Git, and Python 3.9 or later. From the repository root

```sh
python3 scripts/build-release.py
```

On Windows, use `py -3 scripts/build-release.py` if `python3` is unavailable.

The command builds the host target, writes an archive and its SHA-256 file to
`dist/`, installs the tools and runtime under `~/.orust/bin`, and prints PATH
instructions. Set `ORUST_HOME` to choose a different installation directory.
Existing tools in that directory are replaced. Close running ORust processes
before replacing their executables on Windows.

To package without installing

```sh
python3 scripts/build-release.py --no-install
```

To also package and install the VS Code extension locally, install Node.js
and make the `code` command available on PATH, then run

```sh
python3 scripts/build-release.py --with-vscode
```

This uses `npx` to obtain the VS Code packaging tool and installs the VSIX in
your local editor. It does not publish to the Marketplace. Zed development
extensions are installed through Zed's **Install Dev Extension** action.

To build a different Rust target, install its target and any required linker,
then use `--target` with `--no-install`. Cross-compilation support depends on
the host toolchain. The GitHub workflow builds on native runners.

| Platform | Rust targets |
| --- | --- |
| macOS | `aarch64-apple-darwin`, `x86_64-apple-darwin` |
| Linux, GNU | `x86_64-unknown-linux-gnu`, `aarch64-unknown-linux-gnu` |
| Windows, MSVC | `x86_64-pc-windows-msvc`, `aarch64-pc-windows-msvc` |

The archives include `orust`, `orust-lsp`, `rustplain`, `cargo-plain`, and
a standalone runtime crate. Windows archives use ZIP and Unix archives use
tar.gz. Building ORust projects still requires Rust and Cargo.
The binary installers preserve a working Rust toolchain. When none is found,
they install stable Rust with rustup's minimal profile. Set
`ORUST_INSTALL_RUST=0` in the installer environment to skip this step.
Windows users may also need the MSVC C++ Build Tools to link programs.

For a temporary Unix shell session

```sh
export PATH="$HOME/.orust/bin:$PATH"
```

For the current PowerShell session

```powershell
$env:Path = "$HOME\.orust\bin;$env:Path"
```

## Publish a GitHub release

1. Review the changes and run the workspace checks in [releasing.md](releasing.md).
2. Update the shared workspace version with `scripts/release.sh patch` or an explicit version.
3. Commit the intended changes. Publish the runtime crate to crates.io when required for users who build without a bundled runtime. Check with `cargo publish -p orust-runtime --dry-run` first.
4. Create and push an annotated `vX.Y.Z` tag matching the workspace version.
5. Watch the **Orust CI and Release** workflow. It verifies the workspace, builds and smoke-tests each platform archive, generates `SHA256SUMS`, and creates a GitHub release.

The workflow requires GitHub Actions runners for each target and permission to
write releases. Review the release assets before announcing a version. Do not
move an existing tag or overwrite a published crate version.

## Publish to the VS Code Marketplace

Install a supported Node.js LTS release and create a publisher in the
[Marketplace publisher management page](https://marketplace.visualstudio.com/manage/publishers/).
The publisher ID must match `publisher` in `vscode-extension/package.json`.
Confirm ownership of that ID, update the extension version, and review the
README, license, and included files.

From the repository root

```sh
cd vscode-extension
npm test
npx @vscode/vsce package
code --install-extension orust-0.0.2.vsix
```

Use the filename printed by the packager if the version differs. Test the
packaged extension with a fresh `.or` file and the installed ORust tools.
For a manual publish, authenticate with `npx @vscode/vsce login whales-group`
using an appropriately scoped Marketplace publishing token, then run

```sh
npx @vscode/vsce publish
```

For CI, prefer the Marketplace's trusted publishing setup with a short-lived
OIDC credential when available. Configure the publisher policy for the
repository and workflow, grant that job `id-token: write`, and use a compatible
version of `vsce publish --oidc`. Never commit tokens. See the official
[VS Code publishing guide](https://code.visualstudio.com/api/working-with-extensions/publishing-extension).

## Publish to the Zed registry

Zed reviews a pull request to
[zed-industries/extensions](https://github.com/zed-industries/extensions).
The submission must reference a public Git repository and a pinned public
Tree-sitter grammar revision. The development manifest currently uses a local
grammar URL, which cannot be used in a public submission.

1. Publish the contents of `tree-sitter-orust/` as a public grammar repository. Include `grammar.js`, `tree-sitter.json`, `src/`, and the license. Record its full commit SHA.
2. Create a public repository for the Zed extension. Stage the clean extension with the real URLs and SHA

```sh
python3 scripts/prepare-zed-extension.py --publish \
  --grammar-repository https://github.com/Whales-Group/tree-sitter-orust \
  --grammar-rev FULL_40_CHARACTER_COMMIT_SHA \
  --extension-repository https://github.com/Whales-Group/orust-zed
```

3. Copy the contents of `target/zed-publish/` into that repository. Commit them to a branch, push, and test the exact commit as a Zed development extension. The staged language extension excludes icon themes. Submit `zed-icon-theme/` separately if you want an icon theme in the registry.
4. Fork and clone `zed-industries/extensions`. Add the public extension repository as an HTTPS submodule at `extensions/orust`. Add an `orust` entry in `extensions.toml` with the matching version from `extension.toml`.
5. Run `pnpm sort-extensions` and open a pull request containing that one extension. Zed packages it after review and merge.

The language server and LLDB adapter are discovered in the user's environment.
Do not bundle them in the Zed extension. Review the official
[publishing prerequisites](https://zed.dev/docs/extensions/publishing/prerequisites)
and [submission guide](https://zed.dev/docs/extensions/publishing/publishing-guide).

## Verify after publishing

- Install the release on each supported platform and run `orust doctor`.
- Create and run a project from a directory outside the source checkout.
- Install the editor extension, open an `.or` file, and verify language detection and **Format Document**.
- Verify the language server starts and check the editor's logs for errors.
- LLDB currently debugs generated Rust. Source-level `.or` debugging needs source-map support.
