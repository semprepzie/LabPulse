// Use a mock workspace, with the real loopback bridge started by Go.
const assert = require("node:assert/strict");
const Module = require("node:module");
const uri = (file) => ({ scheme: "file", fsPath: file, toString: () => file });
const lab = uri("/lab/main.py");
let change;
const noop = () => ({ dispose() {} });
const vscode = {
  workspace: {
    isTrusted: true,
    getWorkspaceFolder: (u) => (u.fsPath.startsWith("/lab/") ? {} : undefined),
    onDidChangeWorkspaceFolders: noop,
  },
  DiagnosticSeverity: { Error: 0 },
  StatusBarAlignment: { Left: 0 },
  languages: {
    onDidChangeDiagnostics(fn) {
      change = fn;
      return noop();
    },
    getDiagnostics: () => [
      {
        severity: 0,
        range: { start: { line: 6 } },
        message: "privateIdentifier is not defined in /lab/home/private",
      },
    ],
  },
  commands: { registerCommand: noop },
  window: {
    createOutputChannel: noop,
    tabGroups: {
      all: [
        {
          tabs: [
            lab,
            uri("/private/personal.js"),
            uri("/lab/password.txt"),
          ].map((uri) => ({ input: { uri } })),
        },
      ],
      onDidChangeTabs: noop,
    },
    activeTextEditor: { document: { uri: lab } },
    onDidChangeActiveTextEditor: noop,
    createStatusBarItem: () => ({
      show() {
        finish();
      },
      hide() {
        finish(Error("Bridge rejected diagnostics"));
      },
      dispose() {},
    }),
  },
};
let finish;
const first = new Promise((resolve, reject) => {
  finish = (e) => (e ? reject(e) : resolve());
});
const original = Module._load;
Module._load = function (id, ...args) {
  return id === "vscode" ? vscode : original.call(this, id, ...args);
};
const ext = require("./extension");
Module._load = original;
const context = { subscriptions: [] };
(async () => {
  ext.activate(context);
  await first;
  assert.ok(change);
  const updated = new Promise((resolve, reject) => {
    finish = (e) => (e ? reject(e) : resolve());
  });
  change();
  await updated;
  console.log("diagnostics published");
})()
  .catch((e) => {
    console.error(e);
    process.exitCode = 1;
  })
  .finally(() => context.subscriptions.forEach((x) => x.dispose()));
