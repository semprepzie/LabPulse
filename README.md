# LabPulse

LabPulse checks whether computers can run a specific practical, separates reference failures from student exercise errors, and helps a faculty member repair a lab before class. The faculty server serves the built React app, stores evidence locally and communicates with visible student agents. Simulation works without student machines.

## Run a classroom demo without Render

1. On the faculty PC extract the prebuilt **LabPulse-Faculty-Demo.zip**. Use Windows 10/11 x64 and Python 3.12 on PATH. Run **start_demo.bat**. The first setup downloads Python packages. Keep the console open and save the first login password printed there. Open **http://127.0.0.1:3000** on this PC. This local database and password are independent of Render. Keep the folder for future sessions.
2. Select **Real → Computers → Device Registration**. Download the LAN profile matching the faculty PC's Wi-Fi or Ethernet address. **This PC only** works for a demo on one computer. For multiple computers use a trusted private network that permits client-to-client traffic and allow inbound TCP 3001 only on that network.
3. Transfer **LabPulse-Student.exe** and **LabPulse-LAN.json** together over a trusted channel. Keep the faculty folder and its private key on the faculty computer. Students need no Python. Open the EXE, disconnect from any previous server, choose **LAN profile…** and check the address. Generate a separate five-minute code per new computer, click **Connect**, then approve the matching PC on the dashboard.
4. To reconnect to a paired server use its matching profile or HTTPS address and leave the code blank. A change in network addresses or certificate renewal may require a new profile. If the new pairing reports an existing installation, revoke the old registration for that device in the local dashboard and pair again. The app leaves Windows certificate settings unchanged.
5. Download optional extensions on the faculty computer at **http://127.0.0.1:3000/join** and transfer the files to each student. The student port serves only device operations over TLS. Running locally avoids Render usage. Throughput still depends on the faculty PC and network. WinGet typically needs internet.

From a checkout, build the frontend and Windows EXE first using the build steps below. Run `python server.py --demo` in the backend environment. To create the prebuilt kit in the parent directory run `python scripts/demo_bundle.py` and verify it with `python scripts/demo_smoke.py`.

## Share classroom activity and ask for help

- **Messages** in the Windows app sends a question to **Students → Student Assistance**. Faculty can reply, mark progress, resolve and reopen. The last 20 messages of up to 500 characters per PC are retained for the current practical. Changing practical or starting a new session clears that thread. Keep passwords and personal information out of messages.
- **VS Code** · Install the current LabPulse.vsix, use one trusted local workspace and enable VS Code sharing in **Permissions** each connection. Open source files in that folder. Language extensions supply diagnostics. The faculty computer view and **Coding Errors** update with filenames, error counts and the first error's line and category. Up to 64 files are shown. Use the explicit run workflow below for runtime faults. The app does not read arbitrary terminal output. A separate preview and confirmation are required to send code or full error text.
- **Chrome or Edge** · On a lab browser whose policy allows local extensions, extract **LabPulse-Browser.zip** and load that folder via Extensions → Load unpacked. In **Lab setup**, enable the browser extension and copy the key. Click the extension on one classroom window, review the preview, paste the key there and start sharing. Keep that panel open. Up to 100 tabs are represented by supported reference sites or “Other tab”. No URLs, page titles, incognito tabs or chat contents are shared. Click Stop or turn off the local switch to stop sharing.
- **Automatic software setup** · A supervisor reviews the list in **Lab setup** and enables it locally once per connection for up to two hours. In **Software & files → Software Distribution**, select computers and enable **Automatic setup**. Verify the target count before confirming Install or Update. The app uses WinGet defaults on approved computers only. Unchecking the option prevents new automatic operations. Windows may still require administrator approval or an agreement. If an installer cannot run unattended, review Job history and retry interactively with supervision. Removal always needs separate local approval.

## Deploy the faculty dashboard on Render

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/semprepzie/LabPulse)

1. Open the button above or use **New → Blueprint** and select this repository's main branch. Authorise repository access if prompted. Confirm one **Free** web service with no disk or database add-ons. Starter is a paid plan.
2. Set **LAB_PASSWORD** in Render to a unique random secret of 16–72 bytes. Never commit it. Render uses this password on each service start. Rotate it in Environment settings and restart the service to expire active sign-ins.
3. After the health check succeeds, open your assigned HTTPS URL. Sign in, select **Real → Computers → Device Registration**. Leave the service on one instance and one worker. The free demo stores SQLite in temporary storage at /tmp/labpulse. Export reports before ending a demo.
4. In **Real → Computers → Device Registration**, click **Copy student link**. Open the shared HTTPS address ending in `/join` on a Windows 10/11 x64 laptop. Click **Download for Windows**. No Python, Go, Node or .NET runtime is required for this client.
5. Stop the old agent and open `LabPulse-Student.exe` under the same user account. This is an unsigned development build. Follow institutional policies for approved software. Check the address in the Connection tab. Enter a code and click **Connect** for first use. The default address is `https://labpulse.varmalabs.tech`. For another deployment type its own HTTPS origin without /join. Generate a different five-minute code for each new registration. Enter it on the laptop, then approve the matching PC in the dashboard. Never enter the faculty password on a student PC.
6. In **Permissions**, choose whether to share running lab app counts, environment checks or VS Code reports. Minimize the window to keep working. Close it to disconnect. Opening at Windows sign-in is optional and local to the signed-in account. Keep the EXE for subsequent sessions. The client reuses a matching registration under `%USERPROFILE%\.labpulse`. Revoke retired registrations separately.

**Existing Render service** · Before deploying main, export reports and plan a new pairing session. The build command in Render must match render.yaml, including the Windows build. A manual service can use this command from the repository root.

```sh
sh scripts/windows-build.sh && pip install -r backend/requirements.txt && cd frontend && npm ci --include=dev && npm run build
```

The build downloads a checksum-pinned Go toolchain for Linux x64 and cross-compiles the Windows EXE. A local Windows developer with Go installed can run `cd native` then `go tool rsrc -arch amd64 -manifest student.manifest -o student_windows_amd64.syso` and `go build -trimpath -ldflags="-s -w -H=windowsgui" -o ..\LabPulse-Student.exe .`. If the binary is absent the join page offers the Python client. Linux and macOS clients use `python3 LabPulse-Student.pyz`. The separate --lan HTTP mode and optional student exercises use the Python client.

**Free plan limits.** Render can spin down idle services. Startup may take a minute. Local SQLite storage can disappear on restart, redeploy or spin-down. If the device list resets, click **Disconnect** in the Windows client, enter a fresh code and request approval again. The laptop keeps its workspace.

**Keep registrations across deployments.** Set the optional secret `LAB_POSTGRES_URL` in Render → Environment to a durable PostgreSQL connection URL. Use the provider’s TLS settings and a database dedicated to LabPulse. Redeploy once, check `/healthz`, then register the laptops. Switching databases starts with the records in that database. Existing SQLite data does not migrate automatically. The Blueprint provisions no database, and a database provider may charge separately. Web sessions, unclaimed codes and temporary code reviews still expire on restart.

For an existing paid service, back up its data before changing plans. Create a separate Free service with a unique name if a disk prevents switching. A Git push does not guarantee a billing change. Check the plan and any existing billable disks in Render. Verify **/healthz** returns **ok** and open **/join** in a private window before sharing.

This hosted demo puts an internet-facing service and student data on Render. Use consenting participants, test files and aliases only. Review institutional privacy requirements, restrict access, monitor disk use and remove the service when finished. Render terminates TLS. Keep HTTPS enabled. The public ZIP contains only allowlisted student files and built editor assets. Hosted mode disables interactive API documentation and uses secure faculty cookies. It is not a production security certification.

## Demonstrate a failed run

1. On the student PC, open **Permissions** and enable the VS Code extension. Download the VSIX from `/join` under **Optional VS Code run reports**. In VS Code 1.85 or later use **Extensions → Install from VSIX**.
2. In a trusted local folder save a Python file with `print(missing)`. Use the command palette and select **LabPulse: Run active file**. Confirm the local run. The extension uses Python or Node on PATH, supports saved .py and .js files, and stops after 30 seconds. It does not capture the regular Run button or terminal sessions.
3. The dashboard shows the latest filename and process result. Choose **Prepare preview** to copy a failure into **Share a run**. Edit private details out and confirm sending. For other editors, select an individual file from any drive and add a question or diagnostic. The client accepts files up to 32 KB and messages up to 16,000 characters.
4. In **Real → Practicals → Coding Errors**, open the shared report. Use **Check lab environment** for a separate reference check or **Review software** for the affected computer. Run results reflect exit status. They do not grade program output. A new report replaces the previous one. Students can remove the current report at any time, and the server expires it after ten minutes.
5. Have the student correct the file to `print(50)` and rerun it. Check the result in **Computers**.

## Windows computer management

- Use **Real → Computers → Computer Monitoring → Manage software → Show all**. Discovery checks executable metadata, PATH, JAVA_HOME, common vendor directories and Windows uninstall registrations. A registered tool may be inaccessible to a terminal. A Java runtime alone does not include javac. Missing means undetected. The active practical check tests the actual executable independently.
- **Software & files → Software Distribution** offers 24 catalog applications. These include Python, VS Code, Git, Temurin, Node.js, LLVM, PowerShell and Postman. Uninstall requires a local receipt for an earlier LabPulse installation. Select all or individual PCs, check updates and review the target count. Automatic setup is optional. Interactive requests need individual approval. Existing software is detected independently of catalog versions. Only exact package IDs reported by WinGet get an Update button. Other versions, vendors and tools may need manual updates. Missing WinGet, unavailable sources or truncated IDs can prevent detection. Review Job history and rescan after installation. Restart the client if PATH changed.
- **File Distribution** supports multi-file and folder selection. Use Select all to include all eligible connected laptops. Send up to 50 classroom documents totaling 500 KiB. Use simple directory names and lowercase .txt, .csv, .json or .pdf extensions. Verified files land in a new delivery folder under the student’s chosen **Delivery folder** for that session. The default is .labpulse. Empty directories are omitted. Never open documents from an untrusted source.
- The native client runs fixed practical checks against local tools. Python is needed only for the Python-based exercises. For the editor, rescue, Python package environments and isolated bundles use the Python client. Never run two clients with one identity.

## Start on Windows with the Python client

Use Python 3.12 with pip, Node.js 22 LTS and npm. Ensure the commands `python` and `npm` work in a fresh terminal. Run from the repository root. Use separate copies of the source on each laptop. Never distribute the faculty runtime folder or student configuration.

1. On the faculty machine run `setup_faculty.bat` once while online.
2. Start **one** of `start_simulation.bat` for loopback or `start_faculty.bat` for a trusted private LAN. Keep the console open. Both serve both modes. The first visit defaults to Simulation.
3. Open `http://127.0.0.1:3000/`. Save the first-start password printed in the faculty console. Only its bcrypt hash is retained. To set a password before first start or reset a forgotten password, stop the server and run `.venv\Scripts\python scripts\password.py` from the root.
4. On each student device run `setup_student.bat` once, then `start_student.bat`. Choose whether to allow package installs. Enter the faculty URL including scheme and port, for example `http://192.168.1.10:3000`. Under **Real → Computers → Device Registration** generate a different code for each student. Type it into the student console within five minutes. Check the displayed PC number and approve the pending device on the faculty dashboard.
5. The native student panel shows the connection and permissions. Minimize it and keep the console open while using the normal desktop. Close the panel to disconnect. The agent reuses its configuration on restart.
6. In **Practical Validation**, select an exercise, set class size, click **Apply**, then **RUN COMPLETE LAB CHECK**. Allow two heartbeat cycles plus the execution time. Select a computer to inspect stage evidence.

## Linux or macOS

Use Python 3.11 or 3.12 and Node 22+. These commands also set up one computer for both roles.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt -r agent/requirements.txt
(cd frontend && npm ci && npm run build)
.venv/bin/python server.py --open
```

For trusted LAN operation add `--lan`. The default bind address is loopback. To change ports use `--port 3010` and supply that port at pairing. For students use a separate terminal and run the following.

```sh
.venv/bin/python -m agent.main
```

Opt into approved installations with `--allow-install`. For a three-process rehearsal use separate roots and ports, for example `--root .runtime/seat1 --port 3101`, then seat2/3102 and seat3/3103. These processes share the host's physical resources. Avoid running multiple copies against one root.

## Python client management

Already registered? Stop the old client and download the latest launcher from **/join**. Keep the same Windows user and existing `%USERPROFILE%\.labpulse` folder. There is no need to pair again with the same service. Running the old ZIP still opens the old editor.

- **Windows** · Run `start_student.bat`. Python must include Tcl/Tk. The panel starts with app sharing and installs off. The student can enable each separately. Use **Open lab terminal** to launch a normal local command prompt with the managed Python environment and installed tools on PATH. Reopen the terminal after updates. Use `node`, `npm`, `zig cc`, `zig c++`, `java` or `java -jar "%LABPULSE_ECJ%" -21 -proc:none Main.java` as appropriate. IDEs can use the Python interpreter at `%USERPROFILE%\.labpulse\env\Scripts\python.exe`.
- **Linux/macOS** · The default console agent opens neither an editor nor a listener. Run with `--panel` on a graphical desktop with Tk, or choose `--allow-install` and/or `--share-apps` explicitly on the command line. A recovery request needs the panel or optional editor for consent.
- **Faculty** · Select Real → Computer Monitoring → Manage software. Review live CPU, memory, disk, uptime and machine-wide network rates. App sharing reports only currently running supported developer programs, instance counts and estimated resident memory. It cannot determine which app has focus or what the student is doing inside it. No desktop capture, URLs, titles, keystrokes, command lines or personal documents are collected. The last app sample is replaced each heartbeat and hidden on timeout.
- **Software inventory** · Open any real computer, expand all checks or request Rescan. Every five minutes the agent also checks approved command versions, dataset integrity, and managed packages. Missing means unavailable to the agent. Software outside PATH or isolated in another environment may be present. Findings outside the current practical are informational.
- **Software Distribution** · Select laptops and a bundle, then confirm Install / update or Reapply. Only eligible devices are targeted. Local permission must still be on when the task starts. Opting out stops future jobs, not one already running. Review job history and the automatic practical recheck. The approved Python list uses pinned versions. For Node.js/npm, Java with the Eclipse compiler and Zig C/C++, the agent downloads pinned binary wheels from PyPI into a staging directory, checks tool versions, then replaces only the managed bundle under `~/.labpulse/tools`. Java additionally needs Maven Central for the checksum-pinned ECJ jar. Keep 1.5 GB free. These tools require internet access and compatible wheels. Git, VS Code, database clients and other inventory-only tools require manual installation.
- **Optional exercise** · Stop the desktop agent before running `.venv\Scripts\python.exe -m agent.main --editor` on Windows or `.venv/bin/python -m agent.main --editor` elsewhere. Only this mode automatically opens a browser. The legacy `--no-browser` flag serves the editor on loopback without launching a tab.

## Practical requirements and data

- The server uses FastAPI, SQLAlchemy, SQLite, Pydantic and authenticated WebSockets. The browser uses React, TypeScript, Vite, Tailwind, Lucide, React Router, Recharts and CodeMirror. The agent uses psutil, HTTPX and an isolated Python environment. Build assets locally before running. Runtime needs no CDN or external AI.
- Basic Python and SQLite use the Python distribution. C/C++ use GCC and G++ or the managed Zig bundle. Java uses a system JDK or the managed Java/ECJ bundle. JavaScript uses Node.js and npm. Data analysis needs the approved NumPy and pandas wheels in each **agent** environment. Install pandas from Software Distribution to include the approved NumPy version. Ensure 500 MB free. Verify actual import results in the jobs list and rerun reference checks after manual fixes.
- The student editor supports a restricted arithmetic exercise alongside the seven reference templates. It interprets numeric expressions, variable assignments, lists, indexing, sum, len and print. A full programming language and general file execution are outside its scope. Submitted and checkpointed code is explicitly sent as text. A successful run is distinct from faculty review.
- `.runtime/` holds faculty data. Set `LAB_HOME` to change it. See `.env.example` for shell variables. Student state is in `~/.labpulse/` by default. Delivered files and recoveries use new folders. Use the original `sample_data/marks.csv` to replace a missing dataset. If a different file already exists, preserve it and move it manually before redelivery.
- For a local offline wheel cache run `.venv/bin/python -m agent.wheels wheels pandas requests` on a trusted computer matching the students' Python version, platform and architecture. Copy the whole generated folder to each student's `~/.labpulse/wheels`. Its presence forces offline installation for the Python package list only. The manifest detects changed bytes. Authenticate the copy separately because the manifest itself is unsigned. Rebuild a clean cache when versions change.

## Testing

Run `run_tests.bat` after faculty setup, or `.venv/bin/python -m pytest -q` and `cd frontend && npm run build`. For the optional live test, install Playwright in the faculty environment, run `python -m playwright install chromium` and then `python scripts/expo_smoke.py` with that environment active. This launches a temporary server, three new agents and a headless browser. It cleans up the test processes and isolated state.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Missing Python, pip, venv or Node | Install the recommended releases with PATH enabled. Linux may require python3-venv. Reopen the terminal and rerun setup. |
| Port busy or stale build | Stop the previous process or select another port. Build from frontend before starting either server. |
| Student cannot connect | For the Windows EXE, use the HTTPS dashboard origin without /join. For the Python LAN kit, start faculty with --lan. Use the faculty Wi-Fi IPv4 address, never another laptop's loopback. Check the private firewall rule for TCP 3000 and hotspot client isolation. |
| Pairing rejected or revoked | Generate a fresh one-use code. Check approval. Revoke the previous registration before moving the student's config.json aside and re-pairing. Preserve work and protect old tokens. |
| Failed package import | Inspect the job result. Check opt-in, disk and wheel availability. Use matching Python 3.12 on all machines. Requeue the approved package. |
| SQLite error | Stop duplicate servers, check folder permissions and free space, back up the runtime directory, then use a fresh LAB_HOME to isolate the problem. |
| Stale readings | Synchronise laptop clocks, restart the visible agent, then revalidate. Missing heartbeats are unknown after 15 seconds. |

## Security and scope

For local HTTP operation, use an isolated, trusted network with consenting users and synthetic student aliases. HTTP and ws are unencrypted. Never expose the plain HTTP LAN server directly to the internet. Protect local accounts, browser storage, backups, tokens, and database files. Before any broader deployment add TLS/WSS and Secure cookies, stronger user identity and recovery ownership checks, managed device trust, request rate and size limits at a reverse proxy, data retention rules and a security review. One server process is supported.

Read [architecture](ARCHITECTURE.md), [judge walkthrough](DEMO_GUIDE.md), [status](IMPLEMENTATION_STATUS.md), [test results](TEST_RESULTS.md), [mentor explanation](MENTOR_EXPLANATION.md) and [viva questions](VIVA_QUESTIONS.md).
