# ORust for VS Code

The extension recognizes `.or` files, supplies a file icon and TextMate highlighting, and connects to `orust-lsp` over stdio. It provides diagnostics, completion, hover, definitions, references, formatting, symbols and signature help. Run, check and build commands use the `orust` CLI.

Use **Format Document** to apply the shared ORust formatter. It normalizes
two-space block indentation and removes trailing whitespace while preserving
multiline text and embedded Rust. It does not split one-line blocks or reflow
expressions. To format on save, enable `editor.formatOnSave` for `[orust]` in
VS Code settings.

## Local development

Build the tools from the repository root.

```sh
cargo build -p orust-cli -p orust-lsp --locked
code --extensionDevelopmentPath="$PWD/vscode-extension" "$PWD"
```

The development host needs `orust` and `orust-lsp` on its PATH. You can also set `orust.cliPath` and `orust.lspPath` to absolute executable paths in VS Code settings. The repository's existing `.vscode/settings.json` points to the debug language server. Set `orust.lldbDapPath` if `lldb-dap` is not on PATH. On macOS the extension also checks `xcrun --find lldb-dap`.

No JavaScript build or npm dependencies are required. To package when the VS Code packaging tool is available, run `npx @vscode/vsce package` in this directory, then use **Extensions: Install from VSIX**.

The workspace also associates `*.or` with `orust`. Install the extension or
launch the development host for the language definition and grammar to be
available. After installing, open an `.or` file and check that the status bar
shows **ORust**. The workspace association alone cannot install the grammar.

The extension supplies a default PNG icon for `.or` files. File icon themes
can override or hide language icons. If the icon is missing, select a theme
that supports language icons in **Preferences: File Icon Theme**, then reload
VS Code. The Marketplace listing uses the separate icon declared in the
extension manifest.

For a file icon theme with an explicit `.or` mapping, select **Preferences:
File Icon Theme → ORust (Seti)**. This theme includes the Seti file icons and
the ORust icon for `.or` files. Other themes may choose their own icons.

## Debugging

Choose **ORust (LLDB)** in Run and Debug. The default configuration builds the active file with `orust build` and locates the executable through Cargo metadata. A launch configuration can set `buildFile`, `program`, `cwd`, `args`, `env` and `stopOnEntry`. Supplying only `program` launches an existing executable. Attach uses `pid`.

LLDB currently sees the generated Rust source in `target/rust/src/`. Set breakpoints in the generated `.rs` file. Breakpoints and stepping in `.or` files require compiler source maps and a DAP mapping layer, which are still pending. Generated files are overwritten on the next build.

## Tests

`npm test` runs the dependency-free transport tests. Set `ORUST_TEST_LSP` and `ORUST_TEST_CLI` to absolute executable paths to include the real LSP and build tests. Set `ORUST_TEST_LLDB` to an absolute adapter path to test discovery.
