# LabPulse test results

## Classroom demo, messaging and Windows setup

All tests below ran on a Linux host using disposable data and local connections. No actions were sent to a real student laptop.

| Check | Observed outcome |
| --- | --- |
| Automated suites | 42 pytest cases passed with one Starlette HTTPX deprecation warning. Ruff, 13 Go tests including Node bridge fixtures, Windows amd64 vet, Windows GUI cross-build, TypeScript and the Vite production build passed. |
| Extracted faculty kit | `scripts/demo_bundle.py` and `scripts/demo_smoke.py` built and extracted the ZIP and ran its server with a fresh database. Checked the dashboard, join page, EXE, both extensions and both Python downloads. Imported the public TLS certificate, enrolled a test device, rejected code reuse, approved it and verified that the device listener blocks faculty sign-in and state. The test used Python directly. The Windows batch launcher still needs a physical Windows trial. |
| Native UI and chat | In an isolated Wine desktop the Windows EXE imported a profile through the file dialog, paired, requested help and displayed a faculty reply sent in Chromium. Fixed a crash on close during layout. Three consecutive reconnect and close cycles exited with code zero. The final build also reconnected, toggled setup consent on and off with matching API state, and exited cleanly. |
| Browser and VS Code | Extension scripts used substitute browser tab and VS Code APIs with the real student bridge. Verified an unknown name on line 7 of main.py, omitted unrelated files and raw diagnostics, checked reference-site and anonymous tab labels, and cleared sharing on Stop. Chromium administrator policy blocked loading unpacked extensions. Neither complete extension host was verified. |
| Software controls | `scripts/windows_smoke.py` used a simulated Windows client in Chromium. Tested missing approval, automatic update selection, interactive requests, removal restrictions, declined jobs, conversation replies and diagnostic views. Go tests rejected expired authorization, automatic uninstall and unknown packages. No actual WinGet package was installed, updated or removed. |
| Timing | Final local faculty click to simulated device notification took 365, 196 and 180 ms. Run events to dashboard rendering took 310, 271, 272 and 226 ms. These samples exclude program execution and installer time. They are not a LAN or Render latency guarantee. |
| Three-agent expo | `scripts/expo_smoke.py` passed three independent Python agents, 31 pages, 30 tool links, folder receipts, desktop controls, student exercises, hybrid mode and simulated failure handling. A client logged a refused connection when the server stopped after the assertions. |
| Hosted configuration | `scripts/hosted_smoke.py` passed local HTTPS kit download, approval, validation and reconnection to the same identity after a server restart. Uvicorn logged a graceful shutdown timeout with zero running tasks and the agent retried the temporary connection failure. Live Render deployment was not verified. |

## Previous Windows GUI and faculty dashboard

| Check | Observed outcome |
| --- | --- |
| Automated tests | 40 pytest cases passed with one Starlette deprecation warning. Ruff, Go tests, Windows amd64 vet and TypeScript/Vite production build passed. |
| Native client | The clean Render build produced a byte-identical GUI EXE. It opened in an isolated Wine environment on Linux. The optional startup control created and then deleted the correct per-user sign-in entry in that disposable profile. Checked the code field, empty-code validation and all three tabs. The first layout stretched to 1075 pixels wide. After fixing text wrapping and spacing, the content fit in a 602 × 596 window. |
| Local HTTPS pairing | A test copy with a temporary local certificate trust pool registered with a separate Uvicorn instance. Confirmed pending approval, PC-01, Windows telemetry, environment opt-in, rescan result and disconnect. Relaunch reused PC-01 with optional sharing off. The certificate and test credentials are outside the repository and release. |
| VS Code | Exercised the extension command with a substitute VS Code UI, a real Node run and a real failing Python run. Verified Running, Passed, Failed, a local preview and faculty-visible details only after confirmation. Removed the report. Rejected unauthorized, cross-origin and malformed bridge requests. The full VS Code host was unavailable. |
| Chromium Windows workflow | Downloaded the EXE and VSIX. A simulated Windows client received approved catalog requests for install, update and uninstall, then declined them. An unmanaged uninstall was rejected. Viewed environment status and reviewed a temporary report, opened the affected PC in Software Distribution and removed the report. |
| Three-agent expo | All three agents passed the reference practical and received folders. Chromium checked all 31 pages, 30 tool links, simulated repairs, desktop controls, student exercises, hybrid isolation and fault injection. One agent logged a refused connection during server teardown after the last assertion. |
| Local latency sample | Three browser clicks reached the simulated device socket in 207, 102 and 105 ms. Running, Passed, Failed and Review appeared in the DOM in 198, 203, 206 and 200 ms. These local samples include browser test overhead and exclude installer time, WAN latency and Render cold starts. Periodic health polling is separate. |
| Storage | A temporary PostgreSQL instance retained the approved device token across two server processes. A new heartbeat with a 64-bit sequence succeeded. SQLite remained the default for the local three-agent demo. |
| Live environment | The workspace proxy refused the HTTPS tunnel to labpulse.varmalabs.tech with 403. No live faculty sign-in, device access, settings changes or installations were performed. Windows 10/11 hardware, WinGet installation, sign-in launch, Defender reputation and actual Render latency remain unverified. |

## Earlier baseline and regression coverage

Environment: Linux x86-64, Python 3.12.14, Node 24.22.3, SQLite, local Chromium and Playwright. All real client processes shared one physical host.

| Check | Observed outcome |
| --- | --- |
| `.venv/bin/python -m pytest -q` | 27 passed. One Starlette deprecation warning for HTTPX TestClient integration. |
| `cd frontend && npm run build` | TypeScript strict checks and Vite production build passed for both HTML entry points. |
| `scripts/expo_smoke.py` | Passed against a fresh temporary database with three separately paired agent processes. All three passed Basic Python. |
| Browser navigation | 31 routes and 30 tool cards opened the expected page. Checked horizontal overflow at 1366×768 and dashboard layout at 1920×1080. Final smoke run recorded no console or page errors. |
| Browser interaction | Forced socket closure and observed reconnection. Simulated grouped repair cleared the dependency while leaving the coding error. CSV download, student syntax error, incorrect and correct output, checkpoint, snapshot start and stop, submission and review passed. |
| Hybrid and simulation | Three real plus ten virtual seats displayed 13 cards and counted only three ready real seats. Pause/resume, reset to 60 and all-seat low-disk injection changed the decision to insufficient capacity. |
| Real package workflow | Three fresh agent environments independently failed NumPy and pandas checks. Faculty dispatched approved pandas installation including NumPy. All three imported both and revalidated to 50. |
| Real reference checks | Basic Python, pandas, SQLite, GCC C and OpenJDK 21 Java each produced and verified 50 locally. Java initially lacked a javac launcher. The installed JDK compiler module fallback was implemented and passed. |
| Local cache | Downloaded requests and dependencies, installed requests 2.32.5 from an offline wheel directory and verified import. Tampering with a copied wheel caused integrity rejection. |
| Additional live flows | Student accepted recovery on another process, recovered text matched the saved print expression. A help request received a faculty reply. Delivered sample.txt bytes matched the original. |

The pytest suite covers code and file restrictions, bad tokens, duplicate enrollment, approval, stale reports, reconnect, duplicate jobs, practical changes, session snapshots, revocation, output validation, matching, unknowns, diagnosis, grouping, overlap planning, checkpoint integrity, five simulation sizes and isolation.

## Corrections and limits

Early integration found lost job evidence after a database flush, a report field collision, a pre-login socket connection and Java launcher detection. Corrected those paths and reran affected checks. A browser test initially clicked the Simulation sidebar heading instead of the mode control. The scoped selector passed on rerun. Renamed the standalone Playwright script to keep it separate from pytest discovery.

No outstanding failures in the executed final suite. These results do not establish compatibility with four physical laptops, Windows batch execution, hotspot Wi-Fi, firewalls, PDF printing, every UI branch, every package version combination or sustained real-device load. See IMPLEMENTATION_STATUS.md for feature limits.

A clean npm ci followed by build, TypeScript unused-symbol checks, Ruff and git diff whitespace checks passed. npm warns that Recharts 2 is a legacy branch. Upgrade and retest chart rendering before long-term deployment.

## Hosted deployment checks

The production frontend build, Ruff, 27 pytest cases and local YAML parsing passed. Running python scripts/hosted_smoke.py with OpenSSL and the faculty and agent dependencies exercised the local HTTPS service, Secure cookie, public student ZIP, isolated registration, faculty approval, Basic Python reference, persistent token and heartbeat after restart. The first run timed out in teardown. The rerun exited successfully with a Uvicorn graceful-shutdown deadline message reporting zero tasks cancelled during the deliberate restart. No live Render service, external network or Windows laptop was tested.

## Desktop agent and managed software

- The expanded pytest suite passed 37 cases with the same Starlette warning. It includes default startup without a browser or listener, application filtering, local and server permission checks, catalog rejection and Windows command paths. Ruff and the production frontend build passed.
- With CHECK_DOWNLOADS=1, scripts/expo_smoke.py passed against three local processes and a fresh database. Two used desktop mode and one served the optional exercise. Chromium exercised the monitor, inventory, rescan, permission controls, Node.js install, reapply and subsequent practical checks. The original exercise, hybrid and simulation flows passed.
- On Linux, installed the three managed bundles in an isolated test folder. Ran JavaScript with npm detection, Java with the Eclipse compiler, C and C++ with Zig. Each executed and verified 50. The first compiler run exposed a read-only default cache. The corrected agent uses a workspace cache. Cold C++ compilation can take about a minute.
- The native Linux panel connected to a local test server, showed both permissions off and disconnected on exit. The Windows x64 wheel contents were inspected. This caught an incorrect npm location and a missing launcher. Windows execution, the terminal button, physical laptops and live Render deployment remain untested.
- The local HTTPS test used the downloaded ZIP, checked the inventory and default privacy setting, and verified pairing, approval, reference execution and reconnection after a restart.

## Direct student download

Production build, Ruff and 37 pytest cases passed. On Linux, python3 scripts/join_smoke.py used Chromium at 375×720 to navigate from sign-in to /join and download the application. It ran the downloaded file in a fresh home directory, installed requirements, paired with a temporary faculty server, obtained approval and passed Basic Python. The HTTPS smoke test also checked the public join page, download headers, launcher contents and embedded HTTPS origin. An initial test requested the page before Uvicorn started. Waiting for readiness fixed the test. Restart and reconnect passed with the existing zero-task shutdown warning. Live Render, Windows double-click launch and a second physical machine were not exercised.

## Free Render configuration

Parsed render.yaml locally and checked one Free service without a disk. All 37 pytest cases passed. The TEST_FREE_RESET=1 scenario in scripts/join_smoke.py exercised a stale laptop registration against an empty server, launcher download, PAIR, faculty approval and Basic Python validation on Linux. Live provisioning and billing remain unverified.

## Student routing and server switching

The production build, Ruff and 37 pytest cases passed. Chromium downloaded the client from the student-only page, which showed no password field. Both fresh setup and TEST_FREE_RESET=1 with OLD_SERVER set to a different local server passed enrollment, approval and Basic Python validation. A local hosted test with an internal host and the supplied Render external URL verified both join routes, the embedded URL, the student prompt and the presence of all optional editor assets. Network access to the live service was blocked. Windows file association remains untested.

## Previous Windows console build

- Clean Linux cross-build via sh scripts/windows-build.sh passed. A second independent build matched byte for byte. Windows amd64 go vet, Ruff, the TypeScript/Vite production build, 40 pytest cases and five Go tests passed.
- Go tests exercised HTTP authorization, receipt parsing, WinGet table matching, document paths and checksums, Python, SQLite, Node.js, C and C++ references on Linux, and continued heartbeat with a blocked test worker and replayed job. Native javac was unavailable on the build host. A Python unit test found a simulated JDK 17 outside PATH and a custom JAVA_HOME.
- scripts/expo_smoke.py navigated all 31 pages and the tool cards, verified compact navigation and delivered a nested folder to three local Python agents. The optional editor, hybrid and simulation workflows passed.
- scripts/windows_smoke.py downloaded the exact EXE in Chromium. A synthetic Windows heartbeat received correctly scoped VS Code install and Git update requests. The test double declined both. No real installer ran.
- The Render health request encountered an environment proxy denial. The cloud browser could not load the site. No live sign-in, connected device inspection, remote task or deployment occurred. No physical Windows session, WinGet installation, upgrade, registry visibility, Windows security dialog or end-to-end latency has been verified. This unsigned build should be evaluated on an isolated Windows test PC before classroom deployment.
