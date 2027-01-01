const vscode = require("vscode");
const path = require("node:path");
const http = require("node:http");
const { execFile } = require("node:child_process");
const os = require("node:os");
const fs = require("node:fs/promises");

function send({ port, token }, body, route = "/run") {
  return new Promise((resolve, reject) => {
    const request = http.request(
      {
        hostname: "127.0.0.1",
        port,
        path: route,
        method: "POST",
        headers: {
          Authorization: "Bearer " + token,
          "Content-Type": "application/json",
        },
      },
      (res) => {
        res.resume();
        if (res.statusCode === 204) resolve();
        else reject(new Error("LabPulse did not accept the report."));
      },
    );
    request.setTimeout(20000, () =>
      request.destroy(new Error("LabPulse timed out.")),
    );
    request.on("error", reject);
    request.end(JSON.stringify(body));
  });
}

// Send compact categories only. Diagnostic text may contain paths, secrets or source.
function classify(message) {
  if (
    /cannot find module|import .*could not be resolved|no module named|module not found|missing import/i.test(
      message,
    )
  )
    return "Missing dependency";
  if (
    /not defined|cannot find name|undefined name|unresolved identifier/i.test(
      message,
    )
  )
    return "Unknown name";
  if (/type .*assignable|type mismatch|incompatible type/i.test(message))
    return "Type mismatch";
  if (/undefined reference/i.test(message)) return "Undefined reference";
  if (/syntax|expected|unexpected|unterminated|indentation/i.test(message))
    return "Syntax error";
  return "Editor error";
}
function snapshot() {
  if (!vscode.workspace.isTrusted) return [];
  const active = vscode.window.activeTextEditor?.document.uri.toString();
  const seen = new Set(),
    rows = [];
  for (const group of vscode.window.tabGroups.all) {
    for (const tab of group.tabs) {
      const uri = tab.input?.uri;
      if (
        !uri ||
        uri.scheme !== "file" ||
        !vscode.workspace.getWorkspaceFolder(uri) ||
        seen.has(uri.toString())
      )
        continue;
      seen.add(uri.toString());
      const name = path.basename(uri.fsPath);
      if (
        name.length > 100 ||
        !/[.](py|js|ts|tsx|jsx|java|c|h|cpp|cc|cs|go|rs|php|rb|html|css|sql|kt|swift|dart|r|lua|vue|scala)$/i.test(
          name,
        )
      )
        continue;
      const problems = vscode.languages
        .getDiagnostics(uri)
        .filter((d) => d.severity === vscode.DiagnosticSeverity.Error);
      const first = problems[0];
      rows.push({
        name,
        active: uri.toString() === active,
        errors: Math.min(problems.length, 10000),
        line: first ? Math.min(first.range.start.line + 1, 10000000) : 0,
        issue: first ? classify(first.message) : "",
      });
    }
  }
  return rows.sort((a, b) => Number(b.active) - Number(a.active)).slice(0, 64);
}
async function bridgeInfo() {
  return JSON.parse(
    await fs.readFile(
      path.join(os.homedir(), ".labpulse", "editor.json"),
      "utf8",
    ),
  );
}
function observe(context) {
  const indicator = vscode.window.createStatusBarItem(
    vscode.StatusBarAlignment.Left,
  );
  indicator.text = "$(broadcast) LabPulse · sharing lab tabs and errors";
  indicator.tooltip = "Stop sharing under Permissions in LabPulse Student.";
  let timer,
    disposed = false,
    busy = false,
    pending = false;
  async function publish() {
    if (disposed) return;
    if (busy) {
      pending = true;
      return;
    }
    busy = true;
    try {
      const bridge = await bridgeInfo();
      if (disposed) return;
      await send(bridge, snapshot(), "/tabs");
      if (!disposed) indicator.show();
    } catch {
      if (!disposed) indicator.hide();
    } finally {
      busy = false;
      if (pending) {
        pending = false;
        schedule();
      }
    }
  }
  function schedule() {
    clearTimeout(timer);
    timer = setTimeout(publish, 120);
  }
  const lease = setInterval(publish, 3500);
  context.subscriptions.push(
    indicator,
    vscode.window.tabGroups.onDidChangeTabs(schedule),
    vscode.window.onDidChangeActiveTextEditor(schedule),
    vscode.languages.onDidChangeDiagnostics(schedule),
    vscode.workspace.onDidChangeWorkspaceFolders(schedule),
    {
      dispose() {
        disposed = true;
        clearTimeout(timer);
        clearInterval(lease);
      },
    },
  );
  publish();
}
exports.activate = (context) => {
  if (vscode.window.tabGroups) observe(context);
  const ui = vscode.window;
  const output = ui.createOutputChannel("LabPulse");
  let busy = false;
  context.subscriptions.push(
    output,
    vscode.commands.registerCommand("labpulse.run", async () => {
      if (busy)
        return ui.showInformationMessage("A LabPulse run is in progress.");
      const doc = ui.activeTextEditor?.document;
      if (
        !vscode.workspace.isTrusted ||
        !doc ||
        doc.uri.scheme !== "file" ||
        doc.isDirty ||
        !/\.(py|js)$/i.test(doc.fileName)
      )
        return ui.showWarningMessage(
          "Open a saved .py or .js file in a trusted local folder.",
        );
      const file = doc.fileName;
      const name = path.basename(file);
      const runtime = /\.py$/i.test(file) ? "python" : "node";
      busy = true;
      try {
        const bridge = JSON.parse(
          await fs.readFile(
            path.join(os.homedir(), ".labpulse", "editor.json"),
            "utf8",
          ),
        );
        if (
          (await ui.showWarningMessage(
            "Run " +
              file +
              " locally with " +
              runtime +
              " and share the filename and result with faculty? This replaces the previous report.",
            { modal: true },
            "Run and share status",
          )) !== "Run and share status"
        )
          return;
        const source = doc.getText();
        await send(bridge, { name, status: "Running" });
        const result = await new Promise((resolve) => {
          const child = execFile(
            runtime,
            [file],
            {
              cwd: path.dirname(file),
              timeout: 30000,
              maxBuffer: 512000,
              windowsHide: true,
            },
            (error, stdout, stderr) => resolve({ error, stdout, stderr }),
          );
          child.stdin?.end();
        });
        const status = result.error ? "Failed" : "Passed";
        const diagnostic = result.stderr || result.error?.message || "";
        output.clear();
        output.appendLine(name + " · " + status);
        output.appendLine(result.stdout + diagnostic);
        output.show(true);
        const report = { name, status };
        if (result.error) {
          const errorType = diagnostic.match(
            /\b(NameError|ReferenceError|TypeError|SyntaxError|ModuleNotFoundError|ImportError|ValueError|IndexError|ZeroDivisionError|IndentationError):/,
          );
          report.category =
            result.error.code === "ENOENT"
              ? "Runtime unavailable"
              : result.error.killed
                ? "Timeout"
                : errorType?.[1] || "Runtime error";
        }
        await send(bridge, report);
        if (
          result.error &&
          (await ui.showInformationMessage(
            "Preview source and error in LabPulse Student? Review and redact before sharing.",
            "Prepare preview",
          )) === "Prepare preview"
        ) {
          await send(bridge, {
            name,
            status: "Preview",
            code: source.slice(0, 32000),
            error: diagnostic.slice(0, 16000),
          });
          ui.showInformationMessage(
            "Open LabPulse Student → Share a run to edit and send. Preview limits are 32k source and 16k error characters.",
          );
        }
      } catch {
        ui.showErrorMessage(
          "Could not report to LabPulse. Check your student connection and enable VS Code in Permissions.",
        );
      } finally {
        busy = false;
      }
    }),
  );
};
