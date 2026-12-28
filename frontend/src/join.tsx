import { createRoot } from "react-dom/client";
import { Brand } from "./shared";
function StudentDownload() {
  return (
    <div className="login">
      <section className="join-card">
        <Brand />
        <h1>Connect your laptop</h1>
        <p>Student connection · <strong>{location.origin}</strong></p>
        <a className="student-download" href="/LabPulse-Student.pyz" download>
          Download LabPulse Student ↓
        </a>
        <p>Student only · No faculty password required</p>
        <ol>
          <li>Install <a href="https://www.python.org/downloads/windows/">Python 3.12</a> with the Python launcher and Tcl/Tk if needed.</li>
          <li>In Downloads, open a terminal and run <code>py -3.12 LabPulse-Student.pyz</code>. Check the address and type <strong>y</strong> to connect as a student.</li>
          <li>If switching from an old server, type <strong>PAIR</strong> instead of y. Enter the one-use code from faculty and wait for approval. Minimize the panel to work normally.</li>
        </ol>
        <p>Connected laptops share computer health and tool versions. Running app details and software installs are optional. Close the panel to disconnect.</p>
        <details><summary>Other ways to start</summary>
          <p>In the download folder, run <code>py -3.12 LabPulse-Student.pyz</code> on Windows or <code>python3 LabPulse-Student.pyz</code> on Linux or macOS. The console client stops with Ctrl+C.</p>
          <a href="/student.zip" download>Download the manual ZIP kit</a>
        </details>

      </section>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<StudentDownload />);
