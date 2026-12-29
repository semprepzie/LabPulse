const vscode = require("vscode");
const path = require("node:path");
const http = require("node:http");
const { execFile } = require("node:child_process");
const os = require("node:os");
const fs = require("node:fs/promises");

function send({ port, token }, body) {
  return new Promise((resolve, reject) => {
    const request = http.request(
      {
        hostname: "127.0.0.1",
        port,
        path: "/run",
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

exports.activate = (context) => {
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
        await send(bridge, { name, status });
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
