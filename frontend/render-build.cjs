// Older Render services still run npm run build without the Blueprint's Go step.
const { existsSync } = require("node:fs");
const { execFileSync } = require("node:child_process");
if (process.env.RENDER === "true" && !existsSync("../LabPulse-Student.exe")) {
  execFileSync("sh", ["scripts/windows-build.sh"], { cwd: "..", stdio: "inherit" });
}
