# ORust release maintenance

Use [the publishing guide](publishing.md) for build commands, platform targets,
installers, and marketplace submission instructions. This page describes the
release checks and recovery process.

## Automated release

In GitHub, open **Actions → Releases → Run workflow**.
Select `main` and choose a patch, minor, or major increment. The workflow
updates the workspace and local crate versions, refreshes `Cargo.lock`, runs
formatting and workspace tests, then commits and tags the release. It pushes
the commit and tag together, then builds and publishes the platform archives.

The workflow needs permission to push to `main` and create tags. Branch
protection may prevent the push. In that case, prepare the version change in
a pull request, merge it, and create the matching tag through your approved
release process. The automation does not bypass branch protection.

Watch the workflow in **Actions** and verify the archives and `SHA256SUMS` on
the release page. If publishing fails after the tag was pushed, rerun the
failed jobs. For a code fix, prepare a new version instead of moving the tag.

## Prepare a version

The workspace version lives in the root `Cargo.toml`. The CLI and runtime must
share that version. Release tags use the form `vX.Y.Z`.

For a manual release, use the following steps.

1. Review the working tree with `git status`. Keep unrelated changes out of the release.
2. Run the checks below and resolve failures before tagging.
3. Choose a new version and run `scripts/release.sh patch` or pass an explicit version such as `scripts/release.sh 0.2.0`.
4. Review the changes, including internal crate dependency versions, and commit the intended files.
5. Publish the matching runtime crate to crates.io if it is not already published. Check with `cargo publish -p orust-runtime --dry-run` first.
6. After the commit is on the intended branch, create and push the matching annotated tag.

```sh
cargo fmt --all -- --check
cargo clippy --workspace --all-targets -- -D warnings
cargo test --workspace
(cd vscode-extension && npm test)
python3 -m unittest discover -s scripts/tests
python3 website/build.py
python3 website/check.py
```

For example, after preparing version `0.2.0`

```sh
git tag -a v0.2.0 -m "ORust v0.2.0"
git push origin v0.2.0
```

The tag triggers the release workflow. The workflow builds on native macOS,
Linux, and Windows runners for ARM64 and x86-64, smoke-tests the archives, and
attaches them and `SHA256SUMS` to a GitHub release. Confirm that all jobs passed
and that the assets match the tag before announcing the release.

## Changes without a release

Ordinary commits to `main` leave existing release tags and archives unchanged.
The Documentation website workflow can deploy changes to GitHub Pages independently.
The Releases workflow also runs verification on pull requests and runs scheduled
benchmarks. A tag push builds and publishes a release without incrementing the version.
Editor extension versions are managed separately in their own manifests.

## Failed releases

Inspect the failing job and fix the cause on the development branch. If the tag
or crate version has already been published, use a new patch version for the
next release. Do not force-move an existing tag or attempt to replace a
published crates.io version. A transient CI failure may be rerun on the same
commit when no published artifact needs changing.

## Verify an installation

Install the release on each supported platform, open a new terminal, and run

```sh
orust --version
orust doctor
orust new release-smoke
cd release-smoke
orust run
```

For a specific release, set `ORUST_VERSION` in the installer process. For
example, on macOS or Linux

```sh
curl --proto '=https' --tlsv1.2 -sSf \
  https://raw.githubusercontent.com/Whales-Group/Orust/main/scripts/install-binary.sh \
  | ORUST_VERSION=0.2.0 bash
```

On Windows, set `$env:ORUST_VERSION` before running the PowerShell installer.
Older archives may use a different layout. Consult the installer from the
matching tag when installing a historical release.

`orust update` updates a project's Cargo dependencies. To change the installed
CLI version, install the desired ORust release.
