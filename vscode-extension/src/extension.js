"use strict";
const vscode = require("vscode");
const { spawn } = require("child_process");
const path = require("path");
const { RpcConnection } = require("./rpc");
const { findLldb, buildDebugTarget, projectRoot } = require("./debug");

const selector = { language: "orust" };
const config = key => {
  const value = vscode.workspace.getConfiguration("orust").get(key);
  const folder = (vscode.workspace.workspaceFolders || [])[0];
  return typeof value === "string" && folder
    ? value.split("${workspaceFolder}").join(folder.uri.fsPath) : value;
};
const position = p => new vscode.Position(p.line, p.character);
const range = r => new vscode.Range(position(r.start), position(r.end));
const point = (document, p) => ({ textDocument: { uri: document.uri.toString() }, position: { line: p.line, character: p.character } });
const location = l => l.targetUri
  ? new vscode.Location(vscode.Uri.parse(l.targetUri), range(l.targetSelectionRange || l.targetRange))
  : new vscode.Location(vscode.Uri.parse(l.uri), range(l.range));
const markdown = value => {
  if (typeof value === "string") return new vscode.MarkdownString(value);
  if (!value) return new vscode.MarkdownString();
  if (value.kind === "plaintext") return new vscode.MarkdownString().appendText(value.value);
  if (value.language) return new vscode.MarkdownString().appendCodeblock(value.value, value.language);
  return new vscode.MarkdownString(value.value || "");
};
const edit = e => new vscode.TextEdit(range(e.range), e.newText);

function activate(context) {
  const output = vscode.window.createOutputChannel("ORust");
  const diagnostics = vscode.languages.createDiagnosticCollection("orust");
  context.subscriptions.push(output, diagnostics);
  let rpc, ready = false, generation = 0;

  function notification(method, params) {
    if (method === "textDocument/publishDiagnostics") {
      const items = params.diagnostics.map(d => {
        const diagnostic = new vscode.Diagnostic(range(d.range), d.message,
          d.severity ? d.severity - 1 : vscode.DiagnosticSeverity.Error);
        diagnostic.source = d.source;
        if (d.code !== undefined) diagnostic.code = d.code;
        return diagnostic;
      });
      diagnostics.set(vscode.Uri.parse(params.uri), items);
    } else if (method === "window/logMessage" || method === "window/showMessage") {
      output.appendLine(params.message);
    }
  }

  function notify(method, params) {
    if (ready && rpc && !rpc.closed) {
      try { rpc.notify(method, params); } catch (error) { output.appendLine(error.message); }
    }
  }

  function open(document) {
    if (document.languageId !== "orust") return;
    notify("textDocument/didOpen", { textDocument: {
      uri: document.uri.toString(), languageId: "orust", version: document.version, text: document.getText()
    }});
  }

  function stop() {
    generation++;
    ready = false;
    const previous = rpc;
    rpc = undefined;
    diagnostics.clear();
    if (!previous || previous.closed) return;
    previous.request("shutdown").then(() => {
      if (!previous.closed) previous.notify("exit");
    }).catch(() => previous.child.kill());
    const timer = setTimeout(() => { if (!previous.closed) previous.child.kill(); }, 1500);
    timer.unref();
  }

  async function start() {
    stop();
    const current = generation;
    const child = spawn(config("lspPath") || "orust-lsp", [], { stdio: ["pipe", "pipe", "pipe"] });
    child.stderr.on("data", data => output.append(data.toString()));
    const connection = new RpcConnection(child, (method, params) => {
      if (current === generation) notification(method, params);
    }, error => {
      if (current !== generation) return;
      ready = false;
      output.appendLine(error.message);
    });
    rpc = connection;
    try {
      const folders = vscode.workspace.workspaceFolders || [];
      const root = folders[0] && folders[0].uri.toString();
      await connection.request("initialize", {
        processId: process.pid, rootUri: root || null,
        workspaceFolders: folders.map(f => ({ uri: f.uri.toString(), name: f.name })),
        capabilities: {
          textDocument: {
            synchronization: { dynamicRegistration: false },
            completion: { completionItem: { snippetSupport: false } },
            hover: { contentFormat: ["markdown", "plaintext"] },
            documentSymbol: { hierarchicalDocumentSymbolSupport: true }
          }
        }
      });
      if (current !== generation || connection.closed) return;
      connection.notify("initialized", {});
      ready = true;
      vscode.workspace.textDocuments.forEach(open);
      output.appendLine("ORust language server ready");
    } catch (error) {
      if (current === generation) {
        output.appendLine("Could not start ORust language server: " + error.message);
        vscode.window.showWarningMessage("ORust language server could not start. Check orust.lspPath.");
      }
      child.kill();
    }
  }

  async function request(method, params) {
    if (!ready || !rpc || rpc.closed) return null;
    try { return await rpc.request(method, params); }
    catch (error) { output.appendLine(method + ": " + error.message); return null; }
  }

  context.subscriptions.push(
    vscode.workspace.onDidOpenTextDocument(open),
    vscode.workspace.onDidChangeTextDocument(event => {
      const d = event.document;
      if (d.languageId === "orust" && event.contentChanges.length) {
        notify("textDocument/didChange", { textDocument: { uri: d.uri.toString(), version: d.version },
          contentChanges: [{ text: d.getText() }] });
      }
    }),
    vscode.workspace.onDidSaveTextDocument(d => {
      if (d.languageId === "orust") notify("textDocument/didSave", { textDocument: { uri: d.uri.toString() } });
    }),
    vscode.workspace.onDidCloseTextDocument(d => {
      if (d.languageId === "orust") {
        notify("textDocument/didClose", { textDocument: { uri: d.uri.toString() } });
        diagnostics.delete(d.uri);
      }
    }),
    vscode.languages.registerHoverProvider(selector, {
      async provideHover(d, p) {
        const h = await request("textDocument/hover", point(d, p));
        if (!h) return null;
        const contents = Array.isArray(h.contents) ? h.contents : [h.contents];
        return new vscode.Hover(contents.map(markdown), h.range ? range(h.range) : undefined);
      }
    }),
    vscode.languages.registerCompletionItemProvider(selector, {
      async provideCompletionItems(d, p) {
        const result = await request("textDocument/completion", { ...point(d, p), context: { triggerKind: 1 } });
        if (!result) return null;
        const items = (Array.isArray(result) ? result : result.items).map(i => {
          const item = new vscode.CompletionItem(i.label, i.kind ? i.kind - 1 : undefined);
          item.detail = i.detail;
          if (i.documentation) item.documentation = markdown(i.documentation);
          item.sortText = i.sortText;
          item.filterText = i.filterText;
          item.insertText = i.insertText || i.label;
          if (i.textEdit && i.textEdit.range) {
            item.range = range(i.textEdit.range);
            item.insertText = i.textEdit.newText;
          }
          return item;
        });
        return Array.isArray(result) ? items : new vscode.CompletionList(items, result.isIncomplete);
      }
    }, ".", ":"),
    vscode.languages.registerDefinitionProvider(selector, {
      async provideDefinition(d, p) {
        const result = await request("textDocument/definition", point(d, p));
        return result ? (Array.isArray(result) ? result : [result]).map(location) : null;
      }
    }),
    vscode.languages.registerReferenceProvider(selector, {
      async provideReferences(d, p, ctx) {
        const result = await request("textDocument/references", { ...point(d, p), context: ctx });
        return result ? result.map(location) : null;
      }
    }),
    vscode.languages.registerDocumentFormattingEditProvider(selector, {
      async provideDocumentFormattingEdits(d, options) {
        const result = await request("textDocument/formatting", { textDocument: { uri: d.uri.toString() }, options });
        return result ? result.map(edit) : null;
      }
    }),
    vscode.languages.registerDocumentSymbolProvider(selector, {
      async provideDocumentSymbols(d) {
        const result = await request("textDocument/documentSymbol", { textDocument: { uri: d.uri.toString() } });
        if (!result) return null;
        const convert = s => {
          if (s.location) return new vscode.SymbolInformation(s.name, s.kind - 1, s.containerName || "", location(s.location));
          const symbol = new vscode.DocumentSymbol(s.name, s.detail || "", s.kind - 1, range(s.range), range(s.selectionRange));
          symbol.children = (s.children || []).map(convert);
          return symbol;
        };
        return result.map(convert);
      }
    }),
    vscode.languages.registerSignatureHelpProvider(selector, {
      async provideSignatureHelp(d, p) {
        const result = await request("textDocument/signatureHelp", point(d, p));
        if (!result) return null;
        const help = new vscode.SignatureHelp();
        help.activeSignature = result.activeSignature || 0;
        help.activeParameter = result.activeParameter || 0;
        help.signatures = result.signatures.map(s => {
          const signature = new vscode.SignatureInformation(s.label, s.documentation ? markdown(s.documentation) : undefined);
          signature.parameters = (s.parameters || []).map(p => new vscode.ParameterInformation(p.label, p.documentation ? markdown(p.documentation) : undefined));
          return signature;
        });
        return help;
      }
    }, "(", ","),
    vscode.commands.registerCommand("orust.restartServer", start),
    vscode.debug.registerDebugAdapterDescriptorFactory("orust-lldb", {
      async createDebugAdapterDescriptor() {
        return new vscode.DebugAdapterExecutable(await findLldb(config("lldbDapPath")), []);
      }
    }),
    vscode.debug.registerDebugConfigurationProvider("orust-lldb", {
      resolveDebugConfiguration(folder, cfg) {
        if (cfg.request === "attach" || cfg.program || cfg.buildFile) return cfg;
        const doc = vscode.window.activeTextEditor && vscode.window.activeTextEditor.document;
        if (!doc || doc.languageId !== "orust" || doc.uri.scheme !== "file") {
          vscode.window.showErrorMessage("Open an ORust file or provide a buildFile or program.");
          return undefined;
        }
        return { ...cfg, type: "orust-lldb", request: "launch", name: cfg.name || "Debug ORust", buildFile: doc.uri.fsPath };
      },
      async resolveDebugConfigurationWithSubstitutedVariables(folder, cfg) {
        if (cfg.request === "attach" || !cfg.buildFile) return cfg;
        try {
          const fallback = folder && folder.uri.fsPath;
          const file = path.resolve(fallback || process.cwd(), cfg.buildFile);
          const document = await vscode.workspace.openTextDocument(vscode.Uri.file(file));
          if (document.isDirty && !(await document.save())) return undefined;
          const target = await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification, title: "Building ORust debug target"
          }, () => buildDebugTarget(file, config("cliPath") || "orust", fallback, output));
          const resolved = { ...cfg, program: cfg.program || target.program, cwd: cfg.cwd || target.root };
          delete resolved.buildFile;
          return resolved;
        } catch (error) {
          if (error.stderr) output.append(error.stderr);
          output.appendLine(error.message);
          vscode.window.showErrorMessage("ORust debug build failed. See the ORust output channel.");
          return undefined;
        }
      }
    }),
    { dispose: stop }
  );

  for (const command of ["run", "check", "build"]) {
    context.subscriptions.push(vscode.commands.registerCommand("orust." + command, async () => {
      const doc = vscode.window.activeTextEditor && vscode.window.activeTextEditor.document;
      if (!doc || doc.languageId !== "orust" || doc.uri.scheme !== "file") {
        vscode.window.showErrorMessage("Open a saved ORust file first.");
        return;
      }
      if (!(await doc.save())) return;
      const fallback = vscode.workspace.getWorkspaceFolder(doc.uri);
      const cwd = await projectRoot(doc.uri.fsPath, fallback && fallback.uri.fsPath);
      const task = new vscode.Task({ type: "orust", command }, fallback || vscode.TaskScope.Workspace,
        "ORust " + command, "ORust", new vscode.ProcessExecution(config("cliPath") || "orust",
          [command, doc.uri.fsPath], { cwd }));
      await vscode.tasks.executeTask(task);
    }));
  }

  start();
}

module.exports = { activate };
