// Exercise the real command and interpreters with only the VS Code UI substituted.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const Module = require("node:module");

let command;
let approve = false;
const document = {
  uri: { scheme: "file" },
  isDirty: false,
  getText() {
    return fs.readFileSync(this.fileName, "utf8");
  },
};
const vscode = {
  workspace: { isTrusted: true },
  commands: {
    registerCommand(name, handler) {
      assert.equal(name, "labpulse.run");
      command = handler;
    },
  },
  window: {
    activeTextEditor: { document },
    createOutputChannel() {
      return { clear() {}, appendLine() {}, show() {} };
    },
    showWarningMessage() {
      return approve ? "Run and share status" : undefined;
    },
    showInformationMessage() {
      return "Prepare preview";
    },
    showErrorMessage(text) {
      assert.fail(text);
    },
  },
};
const original = Module._load;
Module._load = function (id, ...args) {
  return id === "vscode" ? vscode : original.call(this, id, ...args);
};
require("./extension").activate({ subscriptions: [] });
Module._load = original;
(async () => {
  document.fileName = path.join(process.env.HOME, "test.js");
  fs.writeFileSync(document.fileName, "console.log(50)");
  await command();
  approve = true;
  await command();
  document.fileName = path.join(process.env.HOME, "test.py");
  fs.writeFileSync(document.fileName, "print(missing)");
  await command();
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
