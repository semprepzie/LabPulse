import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { Brand } from "./shared";
function StudentDownload() {
  const [available, setAvailable] = useState<boolean | null>(null);
  useEffect(() => {
    fetch("/LabPulse-Student.exe", { method: "HEAD" })
      .then((r) => setAvailable(r.ok))
      .catch(() => setAvailable(false));
  }, []);
  return (
    <div className="login">
      <section className="join-card">
        <Brand />
        <h1>Connect your laptop</h1>
        <p>
          Student connection · <strong>{location.origin}</strong>
        </p>
        {available ? (
          <>
            <a
              className="student-download"
              href="/LabPulse-Student.exe"
              download
            >
              Download for Windows ↓
            </a>
            <p>64-bit Windows · No Python or faculty password required</p>
            <ol>
              <li>
                Stop the previous client. Save LabPulse-Student.exe in a stable
                folder and open it.
              </li>
              <li>
                For first setup, confirm the address shown above and enter the
                one-use code from faculty. Click Connect and wait for approval.
                An existing registration reconnects automatically. To pair
                again, disconnect and enter a fresh code.
              </li>
              <li>
                Minimize to stay connected, or close to disconnect. Choose
                optional sharing and Windows sign-in under Permissions. Software
                changes require your approval. In Lab setup, you may preapprove
                catalog installs and updates for up to two hours. Use Messages
                to ask for help.
              </li>
            </ol>
            <p>
              LabPulse shares device health and development tool versions. It
              can receive classroom files and run fixed practical checks.
            </p>
            <details>
              <summary>Optional VS Code run reports</summary>
              <a href="/LabPulse.vsix" download>
                Download LabPulse for VS Code
              </a>
              <p>
                In VS Code 1.85 or later, choose Extensions → Install from VSIX.
                Enable VS Code under Permissions in LabPulse Student. File names
                and diagnostic categories for open source tabs in trusted
                folders update automatically. Open a saved Python or JavaScript
                file in a trusted local folder and use the command palette →
                LabPulse: Run active file. Requires Python or Node on PATH. Runs
                stop after 30 seconds and do not accept keyboard input.
              </p>
              <p>
                The run command shares filename, status and error category.
                After a failure you can preview and edit the code and error in
                Share a run before sending.
              </p>
            </details>
            <details>
              <summary>Optional lab browser window</summary>
              <a href="/LabPulse-Browser.zip" download>
                Download for Chrome or Edge
              </a>
              <p>
                On a lab browser that allows unpacked extensions, extract the
                ZIP and use Extensions → Load unpacked. Enable browser sharing
                under Lab setup. Click the extension on a classroom window,
                paste the local key and review the labels before sharing. Close
                the panel to stop. Other sites are labeled Other tab. Keep your
                key private.
              </p>
            </details>
          </>
        ) : (
          <p>
            {available === null
              ? "Checking the Windows download…"
              : "Windows build unavailable on this server. Use the Python client below or contact faculty."}
          </p>
        )}
        <details>
          <summary>Python client and manual setup</summary>
          <a href="/LabPulse-Student.pyz" download>
            Download Python client
          </a>
          <p>
            With Python 3.12, run <code>py -3.12 LabPulse-Student.pyz</code> on
            Windows or <code>python3 LabPulse-Student.pyz</code> on Linux or
            macOS.
          </p>
          <a href="/student.zip" download>
            Download the manual ZIP kit
          </a>
        </details>
      </section>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<StudentDownload />);
