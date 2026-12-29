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
                Stop any previous client. Open LabPulse-Student.exe and type Y.
                Type PAIR to replace a lost or old registration.
              </li>
              <li>
                For first setup, confirm the address shown above and enter the
                one-use code from faculty. Wait for approval.
              </li>
              <li>
                Minimize the console to stay connected. Close it to disconnect.
                You can decline any software installation.
              </li>
            </ol>
            <p>
              LabPulse shares device health and development tool versions. It
              can receive classroom files and run fixed practical checks.
            </p>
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
