"use strict";
const fs = require("fs");
const path = require("path");
const { execFile } = require("child_process");
const { promisify } = require("util");
const run = promisify(execFile);

async function findExecutable(name, env = process.env) {
  if (name.includes("/") || name.includes("\\")) {
    try { await fs.promises.access(name, fs.constants.X_OK); return name; } catch { return undefined; }
  }
  const extensions = process.platform === "win32" ? (env.PATHEXT || ".EXE;.CMD;.BAT").split(";") : [""];
  for (const dir of (env.PATH || "").split(path.delimiter)) {
    if (!dir) continue;
    for (const extension of extensions) {
      const candidate = path.join(dir, name + extension.toLowerCase());
      try { await fs.promises.access(candidate, fs.constants.X_OK); return candidate; } catch {}
    }
  }
}

async function findLldb(configured) {
  if (configured) {
    const result = await findExecutable(configured);
    if (!result) throw new Error("Configured lldb-dap was not found: " + configured);
    return result;
  }
  const fromPath = await findExecutable("lldb-dap");
  if (fromPath) return fromPath;
  if (process.platform === "darwin") {
    try {
      const { stdout } = await run("xcrun", ["--find", "lldb-dap"]);
      const resolved = await findExecutable(stdout.trim());
      if (resolved) return resolved;
    } catch {}
  }
  throw new Error("Install lldb-dap or set orust.lldbDapPath.");
}

async function projectRoot(file, fallback) {
  let dir = path.dirname(file);
  while (true) {
    for (const manifest of ["Cargo.toml", "orust.toml"]) {
      try {
        const text = await fs.promises.readFile(path.join(dir, manifest), "utf8");
        if (manifest === "orust.toml" || /^\s*\[package\]\s*(?:#.*)?$/m.test(text)) return dir;
      } catch {}
    }
    const parent = path.dirname(dir);
    if (parent === dir) return fallback || path.dirname(file);
    dir = parent;
  }
}

async function buildDebugTarget(file, cli, fallback, output) {
  const root = await projectRoot(file, fallback);
  const result = await run(cli, ["build", file], { cwd: root, maxBuffer: 16 * 1024 * 1024 });
  if (result.stdout) output.append(result.stdout);
  if (result.stderr) output.append(result.stderr);
  const manifest = path.join(root, "target", "rust", "Cargo.toml");
  const metadata = await run("cargo", ["metadata", "--format-version", "1", "--no-deps", "--manifest-path", manifest],
    { cwd: root, maxBuffer: 16 * 1024 * 1024 });
  const info = JSON.parse(metadata.stdout);
  const target = info.packages.flatMap(pkg => pkg.targets).find(t => t.kind.includes("bin"));
  if (!target) throw new Error("The generated project has no executable target.");
  const program = path.join(info.target_directory, "debug", target.name + (process.platform === "win32" ? ".exe" : ""));
  await fs.promises.access(program, fs.constants.F_OK);
  return { program, root };
}

module.exports = { findExecutable, findLldb, projectRoot, buildDebugTarget };
