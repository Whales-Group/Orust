# ORust for Zed

This extension provides the ORust language, a Tree-sitter parser, highlighting, outlines, indentation, Rust block injection, run tasks, the `orust-lsp` server and an LLDB debug adapter.

Use **editor: format** to run the shared ORust formatter through the language
server. It normalizes two-space block indentation and removes trailing
whitespace while preserving multiline text and embedded Rust. It does not
split one-line blocks or reflow expressions. If another formatter is selected,
set the following in Zed settings.

```json
{
  "languages": {
    "ORust": {
      "formatter": "language_server"
    }
  }
}
```

Add `"format_on_save": "on"` inside the ORust settings to format on save.

## Local development

Build or install `orust` and `orust-lsp` and put them on the PATH visible to Zed. Install the Rust `wasm32-wasip2` target. From the repository root run

```sh
cargo build -p orust-cli -p orust-lsp --locked
rustup target add wasm32-wasip2
python3 scripts/prepare-zed-extension.py
```

The preparation script creates a local Git repository for the grammar and
pins its revision in `target/zed-dev/extension.toml`. Use **zed: install dev extension**
and select `target/zed-dev`. Ensure `target/debug` is on the PATH visible to Zed. If the language
already shows **Unknown**, reinstall the dev extension after running the
script. Zed may download its WASI SDK on the first grammar build.

Rerun the script after moving the checkout or changing the grammar, then
reload the dev extension. The generated dev manifest contains an absolute local path. The staging directory is ignored by Git.

## Publishing

The manifest pins the generated parser to a public commit of the ORust
repository. Submit the `zed-extension` subdirectory to the Zed registry.
After pushing the commit, test that exact revision in Zed as a development
extension.

To stage a standalone copy if a separate repository is preferred, run

```sh
python3 scripts/prepare-zed-extension.py --publish
```

The output is in `target/zed-publish`. See the
[publishing instructions](../docs/maintainers/publishing.md) for the registry
entry. When changing the grammar, commit and push it first, then update the
pinned revision in `extension.toml`. Generate the parser with Tree-sitter CLI
0.27 using `tree-sitter generate --abi 14`, and run `tree-sitter test` in
`tree-sitter-orust`. Zed owns its generated `grammars/` directory.

## Running and debugging

Open an ORust file and use Zed's task picker for Run, Build or Check. A main function also exposes a runnable indicator. The `orust-build` locator converts ORust run/build tasks to a build and locates the executable using Cargo metadata. The task working directory must be the directory in which `orust build` writes `target/rust`. The adapter locates `lldb-dap` on PATH or through `xcrun` on macOS. Zed's `dap.orust-lldb.binary` setting can override the path.

For an explicit launch, see `examples/debug.json`. Copy it to your project's `.zed/debug.json` and adjust the executable name to match the generated Cargo package. The sample targets a standalone ORust file.

LLDB sees the generated Rust in `target/rust/src/`. Set breakpoints in those `.rs` files. Source-level `.or` breakpoints and stepping need compiler source maps and DAP translation, which remain pending. Generated files are overwritten on build.

The optional [ORust Icons](../zed-icon-theme/README.md) theme is a separate
extension. Select it with **icon theme selector: toggle** after installing it.
