# LabPulse implementation status

The supplied brief replaces the original README-only baseline. This is an expo prototype. “Exercised” below means representative cases were run. See TEST_RESULTS.md for exact coverage.

| Feature | Real mode | Simulation | Evidence and limits |
| --- | --- | --- | --- |
| Faculty dashboard, map and All Tools | Working | Working | Chromium navigation and hybrid totals exercised. Detailed fields live in the drawer. |
| Enrollment, permissions, revocation, heartbeat | Working | Seeded identities | Three processes plus API tests. No physical LAN trial. |
| Reference validation | Seven local templates | Synthetic stage evidence | Python, data analysis, SQLite, JavaScript, Java, C and C++ exercised. One marks-total exercise family. |
| Approved packages and comparison | Partial | Partial | Installed pandas including NumPy and revalidated. Reference comparison is one pinned package at a time. Other installation combinations untested. |
| Offline wheels | Partial | Not applicable | Tested trusted local folder and tamper detection. Manual transfer, no LAN repository service or signed manifest. |
| Desktop agent | Working on Linux | Not applicable | Panel, disconnect, app privacy, machine totals, inventory and rescan exercised. Windows launcher and terminal still need a physical trial. |
| Managed developer tools | Working on Linux | Not applicable | Node.js/npm, Java/ECJ and Zig C/C++ installed and verified. Node reapply exercised through the dashboard. Other system tools are inventory only. |
| Optional student workspace | Restricted Python | Seeded results | Editor, actual syntax, wrong output and correct run exercised. No unrestricted execution or full IDE. |
| Error detection and diagnosis | Partial | Partial | Exercise errors with reference evidence. Knowledge base covers additional classes that the restricted interpreter cannot produce. |
| Common incidents | Working group counts | Working group counts | Active practical and stage grouping. No fingerprint clustering, time windows or durable incident lifecycle. |
| Assistance and concept insights | Partial | Partial | Real help and reply exercised. Explicit requests and repeated attempts, fixed assistant status. No multi-user routing or long-running escalation. |
| Computer health | Working metrics | Synthetic metrics | Sample histories, warning rules and stale handling. Health thresholds fixed. |
| File distribution | Working for supported files | Simulated receipts | TXT transfer and integrity exercised. No executable upload, PDF content inspection or version browser. |
| Output verification | Partial | Partial | One numeric case, fixed tolerance, output and error state. No configurable suite. |
| Allocation | Shared engine | Shared engine | Maximum matching and capacity tested. Real mixed-practical class and long-term assignment preservation untested. |
| Readiness and repairs | Shared engine | Shared engine | All three decisions and overlapping blockers tested. Estimates depend on observed failures. Only approved software and file fixes can run remotely. |
| Checkpoints and rescue | Single saved exercise | Synthetic copy | Real two-process transfer, integrity and non-overwrite tested. Ownership uses current alias and paired device. No separate student login or automatic backup. |
| Dependency and what-if analysis | Estimates | Estimates | Partial, registered dependency list and simple capacity comparison. No version solver or mixed-scenario modelling. |
| Environment rollback | Pending | Simulated baseline | No real destructive resets. Simulation control not independently tested. |
| Submissions | Partial | No student client | Latest run digest, validation, versions and review. No deadline policy, multi-file manifests or configurable grading. History UI not independently tested. |
| Workspace preview | Opt-in snapshot | No synthetic preview | Shared and stopped in Chromium. No continuous capture. Expired and disabled share one label. |
| Reports and timeline | Working snapshots | Working snapshots | Real archive API and simulated CSV tested. Printing uses browser print. Limited charts and bounded 1,000-event history. |
| Virtual lab and Expo Demo | Separate from real | Working | Five sizes and eight scenario initialisations tested. Speed advances synthetic metric samples. Random subset selection uses browser randomness. |
| Administration | Partial | Partial | One faculty identity, attendance aliases, fixed templates, package list and assistance threshold. No general role administration or template editor. |
| Installation | Linux exercised | Linux exercised | Six Windows batch launchers provided, untested on Windows. |

## Remaining priorities

Rehearse on the actual four laptops with matching Python environments. Test the institution's network and OS restrictions. Extend exercise cases, incident history and restore ownership before using real student data. Never treat this trusted-network prototype as a public service.

## Render deployment

The faculty service now includes a Free Render Blueprint, health checks, temporary SQLite storage, environment-based hosted login and a downloadable student kit. Student laptops pair through outbound HTTPS. They still run a visible local agent. The hosted service is designed for a supervised demonstration with aliases. A live Render rollout and physical Windows clients remain unverified.

## Desktop upgrade

After deploying the new faculty service, replace the old student kit on each laptop. Keep the existing user profile and pairing folder. The Windows launcher opens a small status panel and the normal desktop remains available. Faculty can use Computer Monitoring and Software Distribution to review and repair lab environments on consenting laptops. The agent performs approved actions inside the LabPulse directory. It has no remote desktop, arbitrary command execution, personal activity logging or machine-wide installer. See README.md for version checks, app sharing, the lab terminal and the optional editor.

## Python download history

The public sign-in page and /join offer a single Python application download. Device Registration provides a shareable student link. The launcher fills in the server address, asks for confirmation, prepares the client environment and reuses a matching registration. No separate ZIP transfer, extraction or Node setup is needed. Python and first-run internet access are required. Windows uses the panel and Linux/macOS use the console. Live Render and Windows file association remain unverified.

The student setup page has its own build entry at /join and /join/. The faculty login links there before download. The launcher prefers the Render external URL, displays its student role and supports switching a previous installation via PAIR.

## Local demo and classroom assistance

- The prebuilt kit includes React assets and the standalone Windows EXE. `start_demo.bat` starts a faculty-only localhost interface and a TLS device service. Device Registration exports public LAN profiles. The client keeps distinct pairings for each server and certificate.
- Student questions and faculty replies use the existing assistance queue. Students see status and an unread reply notice. Current practical history is bounded to 20 messages per seat.
- With sharing enabled, the VS Code extension automatically reports open source filenames, counts, first error category and line number for a trusted workspace. The optional Chromium extension previews one selected normal window. Supported site labels and anonymous other tabs appear in the device view. Expiring snapshots are held in memory.
- The Windows client checks more development tools, editors and communications apps, including Cursor, VSCodium, Teams, Slack and Discord. Versions and updates depend on available metadata and WinGet matches. The fixed catalog and local two-hour approval keep installation requests bounded. Installers can still need supervision.

## Windows desktop and faculty dashboard

The Windows x64 download is a standalone Go GUI. It reuses the saved identity and has tabs for Connection, Share a run, Messages, Lab setup and Permissions. Students can select a delivery directory, share a redacted file from any drive and opt into opening the visible window at sign-in. Optional sharing resets each session. No administrator permission is requested on launch.

Faculty navigation has seven sections and 31 routes. A device WebSocket signals queued work and the existing authenticated API retrieves it. Periodic heartbeats continue during scans. Real PCs report optional development app usage and status for 11 environment variables. The client checks tools on PATH, through vendor paths and through Windows registrations. Twenty-four WinGet package IDs support locally approved requests. A time-limited approval allows faculty to install or update eligible apps using installer defaults. Uninstall requires a local installation record.

The downloadable VS Code extension reports explicit Python and JavaScript runs. Students can preview a failure and decide whether to send details. Faculty review temporary reports under Coding Errors or on the device. A reference check evaluates the selected practical separately from the student's program. The Python client remains available for its exercise editor, checkpoint rescue and isolated tool bundles.

Optional PostgreSQL storage preserves approved identities across server restarts. Free Render SQLite storage can reset. The project does not include remote shell access, private tab monitoring, student disk browsing, arbitrary environment collection or Defender exclusions. Physical Windows testing and live deployment verification remain open. See TEST_RESULTS.md.
