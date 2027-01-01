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
5. Watch the **Releases** workflow. It verifies the workspace, builds and smoke-tests each platform archive, generates `SHA256SUMS`, and creates a GitHub release.

The workflow requires GitHub Actions runners for each target and permission to
write releases. Review the release assets before announcing a version. Do not
move an existing tag or overwrite a published crate version.

## Publish to the VS Code Marketplace

Install a supported Node.js LTS release and create a publisher in the
[Marketplace publisher management page](https://marketplace.visualstudio.com/manage/publishers/).
The existing listing uses `digitwhale.orust-vscode`. Keep both the publisher
and extension name in `vscode-extension/package.json` when updating it. Set
the extension version higher than the latest published version and review
the README, license, and included files.

From the repository root

```sh
cd vscode-extension
npm test
npx @vscode/vsce package
code --install-extension orust-vscode-0.3.4.vsix
```

Use the filename printed by the packager if the version differs. Test the
packaged extension with a fresh `.or` file and the installed ORust tools.
For a manual publish, authenticate with `npx @vscode/vsce login digitwhale`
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

Zed publishes extensions through a reviewed pull request to
[zed-industries/extensions](https://github.com/zed-industries/extensions).
The ORust language extension lives in `zed-extension/` and the optional
icon theme lives in `zed-icon-theme/`. Submit each in its own PR.

### Prepare and verify

1. Commit and push the extension changes to a public branch of
   [ORust](https://github.com/Whales-Group/Orust). The grammar in
   `zed-extension/extension.toml` is pinned to a public commit in the same
   repository. When changing the grammar, publish the grammar commit first
   and then update `rev` in a subsequent commit.
2. Check the Rust extension build from the repository root.

   ```sh
   rustup target add wasm32-wasip2
   cargo build --manifest-path zed-extension/Cargo.toml --locked --release --target wasm32-wasip2
   python3 scripts/prepare-zed-extension.py --publish
   ```

   The last command creates a standalone copy in `target/zed-publish`.
   It refuses to overwrite an existing output directory. The registry can
   use the monorepo directly, so this copy is optional.
3. Test the exact public commit in Zed using **zed: install dev extension**
   and its `zed-extension` directory. Install ORust first and make
   `orust` and `orust-lsp` available on the PATH visible to Zed. Open an
   `.or` file and check language detection, highlighting, formatting,
   Run and Build. For debugging, install `lldb-dap` and check the generated
   Rust in `target/rust/src/`. Test the optional icon theme separately.

### Submit the language extension

Fork and clone the registry, then add the public ORust repository as a
submodule. The commands below assume the GitHub CLI and pnpm are installed.

```sh
gh repo fork zed-industries/extensions --clone
cd extensions
git switch -c add-orust
git submodule update --init
git submodule add https://github.com/Whales-Group/Orust.git extensions/orust
```

Add the following entry to `extensions.toml`. The version must match
`zed-extension/extension.toml` at the submodule commit.

```toml
[orust]
submodule = "extensions/orust"
path = "zed-extension"
version = "0.0.2"
```

Run the registry sorter, review the changes, and submit the PR from a new
branch in your fork. Include only this extension in the PR.

```sh
pnpm install --frozen-lockfile
pnpm sort-extensions
git add .gitmodules extensions.toml extensions/orust
git commit -m "Add ORust language extension"
git push -u origin HEAD
gh pr create --repo zed-industries/extensions
```

Zed packages the extension after maintainers merge the PR.

### Submit the optional icon theme

Use a separate registry PR with submodule `extensions/orust-icons` pointing
to the same public ORust repository and `path = "zed-icon-theme"`. Register
`version = "0.0.1"` under `[orust-icons]`, matching its manifest. The theme
must be installed and selected in Zed to show the `.or` icon.

The language server and LLDB are discovered in the user's environment. Do not
bundle them in the Zed extension. See the official
[publishing prerequisites](https://zed.dev/docs/extensions/publishing/prerequisites)
and [submission guide](https://zed.dev/docs/extensions/publishing/publishing-guide).

For later updates, bump the extension version, push the new commit, update the
registry submodule and matching version, and open a new PR.

## Verify after publishing

- Install the release on each supported platform and run `orust doctor`.
- Create and run a project from a directory outside the source checkout.
- Install the editor extension, open an `.or` file, and verify language detection and **Format Document**.
- Verify the language server starts and check the editor's logs for errors.
- LLDB currently debugs generated Rust. Source-level `.or` debugging needs source-map support.
