"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { spawn } = require("node:child_process");
const { RpcConnection } = require("../src/rpc");
const { buildDebugTarget, findLldb } = require("../src/debug");

const lsp = process.env.ORUST_TEST_LSP;
const cli = process.env.ORUST_TEST_CLI;
const root = path.resolve(__dirname, "../..");

test("real language server reports diagnostics, hover and formatting", { skip: !lsp, timeout: 15000 }, async () => {
  const child = spawn(lsp, [], { stdio: ["pipe", "pipe", "pipe"] });
  let resolveDiagnostics;
  const diagnostics = new Promise(resolve => { resolveDiagnostics = resolve; });
  const rpc = new RpcConnection(child, (method, params) => {
    if (method === "textDocument/publishDiagnostics") resolveDiagnostics(params);
  }, () => {});
  try {
    await rpc.request("initialize", { processId: process.pid, rootUri: null, capabilities: {} });
    rpc.notify("initialized", {});
    const uri = pathToFileURL(path.join(root, "target", "editor-test.or")).href;
    rpc.notify("textDocument/didOpen", { textDocument: {
      uri, languageId: "orust", version: 1, text: "void main() {\nprint(42);  \n}\n"
    }});
    const published = await diagnostics;
    assert.equal(published.uri, uri);
    assert.deepEqual(published.diagnostics, []);
    const hover = await rpc.request("textDocument/hover", {
      textDocument: { uri }, position: { line: 1, character: 1 }
    });
    assert.ok(hover);
    const edits = await rpc.request("textDocument/formatting", {
      textDocument: { uri }, options: { tabSize: 2, insertSpaces: true }
    });
    assert.ok(edits && edits.length > 0);
    assert.equal(edits[0].newText, "void main() {\n  print(42);\n}\n");
    await rpc.request("shutdown");
    rpc.notify("exit");
  } finally { child.kill(); }
});

test("builds an executable for LLDB", { skip: !cli, timeout: 120000 }, async () => {
  const dir = await fs.mkdtemp(path.join(root, "target", "editor-debug-test-"));
  try {
    const file = path.join(dir, "main.or");
    await fs.writeFile(file, 'void main() { print("hello"); }\n');
    const result = await buildDebugTarget(file, cli, dir, { append() {} });
    assert.ok((await fs.stat(result.program)).isFile());
    if (process.platform !== "win32") {
      const child = spawn(result.program);
      let stdout = "";
      child.stdout.on("data", data => { stdout += data; });
      const code = await new Promise((resolve, reject) => {
        child.on("error", reject);
        child.on("close", resolve);
      });
      assert.equal(code, 0);
      assert.match(stdout, /hello/);
    }
  } finally { await fs.rm(dir, { recursive: true, force: true }); }
});

test("finds an explicitly configured LLDB adapter", { skip: !process.env.ORUST_TEST_LLDB }, async () => {
  assert.equal(await findLldb(process.env.ORUST_TEST_LLDB), process.env.ORUST_TEST_LLDB);
});

test("builds a project executable using Cargo metadata", { skip: !cli, timeout: 120000 }, async () => {
  const dir = await fs.mkdtemp(path.join(root, "target", "editor-project-test-"));
  try {
    await fs.mkdir(path.join(dir, "src"));
    await fs.writeFile(path.join(dir, "Cargo.toml"),
      '[package]\nname = "editor-demo"\nversion = "0.1.0"\nedition = "2021"\n');
    const file = path.join(dir, "src", "main.or");
    await fs.writeFile(file, 'void main() { print("project"); }\n');
    const result = await buildDebugTarget(file, cli, dir, { append() {} });
    assert.equal(result.root, dir);
    assert.equal(path.basename(result.program), "editor-demo" + (process.platform === "win32" ? ".exe" : ""));
    assert.ok((await fs.stat(result.program)).isFile());
  } finally { await fs.rm(dir, { recursive: true, force: true }); }
});
