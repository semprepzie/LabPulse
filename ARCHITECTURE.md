# LabPulse architecture

## Deployment and trust boundaries

One Uvicorn process serves FastAPI, the built faculty interface and the API. The default listener is loopback. A faculty operator can explicitly bind to a private LAN. The visible desktop agent uses outbound requests. Only the optional exercise mode binds to 127.0.0.1 to serve the student page and its same-origin API. Each installation keeps its own bearer token and Python environment. Managed tool downloads require PyPI and the Java compiler also uses Maven Central.

The faculty cookie identifies a 12-hour in-memory session. Passwords use bcrypt. Codes are random, usable once within five minutes, and require subsequent faculty approval. Device tokens are random, stored as digests on the server, and replaceable by revocation and re-pairing. Real-mode observations come from trusted agent reports. An altered client can misreport results. There is no remote attestation. Student identity is a workstation assignment, not an authenticated personal account.

## Message flow

1. `POST /api/login` opens a session. Faculty writes require the cookie plus `X-LabPulse: faculty`. `POST /api/pairing` creates a code. `POST /api/register` consumes it and issues a pending device identity. Approval is an action.
2. The agent samples psutil and posts an authenticated `/api/heartbeat` every five seconds. A persisted increasing sequence rejects replays. The server records receipt time and returns the assigned exercise, announcements and oldest active job. After 15 seconds without telemetry the decision engine marks the seat unknown. Reconnection invalidates old checks.
3. Faculty commands use `POST /api/action` with an explicit source, allowlisted action and typed parameters. Real tasks have device and practical IDs, random job ID, status, payload, timestamps and ten-minute expiry. The server deduplicates equivalent pending jobs. The agent records intent on disk before execution and reuses recorded results if delivery is repeated. Interrupted operations require a new job. A worker performs long operations while heartbeats continue.
4. `POST /api/result` validates job owner, state, expiry, practical, ordered stage list and status consistency. Installation and delivery trigger reference revalidation. Checks run only fixed source and argument arrays, inside temporary workspace directories, with timeouts. Python packages are isolated in a venv. Received files are data only.
5. In the optional exercise, a student click invokes the agent's loopback `/local` route. The AST interpreter accepts a bounded arithmetic grammar without eval or exec. Numeric ranges, code length, node count and output are limited. The faculty server receives reported output, errors and a code digest. Text is sent on deliberate sharing, checkpoint or submission. Sharing is an expiring snapshot. Stop sharing hides the preview, but cannot revoke copies already seen.
6. The same-origin authenticated `/live` socket triggers a state refresh every two seconds. A reconnect timer and REST fallback tolerate disconnections. `GET /api/state?mode=real` and the corresponding sim call return isolated states. Hybrid fetches both and derives its totals from real only. `GET /api/report` returns a live report or saved archive. `GET /api/submissions` lists real submission versions. See `/docs` for request schemas.

## Student laptop

The Windows launcher starts a local Tk status panel. No browser or inbound listener starts in this mode. Application sharing and installs are independent local choices, off by default. Resource samples include aggregate network rates. Shared application samples include only approved development program names, counts and total resident memory. The latest app sample is overwritten on heartbeat and omitted from offline views. The service cannot see app contents or send keyboard or mouse events.

A worker scans fixed version commands, the dataset and managed Python packages every five minutes and on request. The server can request a pinned package or tool bundle by catalog key. The agent checks local permission and selects the download source, version and fixed arguments locally. Node.js, Java and Zig are staged and version-checked before replacing a managed bundle. The Java compiler jar is checked against a pinned SHA-256 digest. The student can open a local terminal with these tools on PATH. No global PATH change or remote command interpreter is involved.

## Storage

SQLAlchemy creates SQLite tables automatically. Each source has one JSON aggregate containing its practical, seat states, recent metrics, active questions and bounded event history. The last 20 samples per computer and 1,000 events per source are retained. Devices, indexed jobs, saved file versions and report archives have separate tables. Job device IDs reference the enrollment table. A process-local lock serialises read-modify-write transactions. A single server process is essential. This deliberately simple aggregate design targets small demonstrations. Move high-volume telemetry and event data into dedicated indexed tables before scaling.

## Evidence and algorithms

- A fresh, all-pass reference confirms a seat. Any failed reference stage blocks it. Missing evidence stays unknown. A syntax error alongside a passing reference supports a probable programming error. A failed import is independent environment evidence. CPU and RAM warnings require 13 elevated readings. Neither is evidence of broken hardware.
- Common incidents use the current practical and failed stage name. Each affected seat appears once per stage. Counts shrink on successful recheck. This grouping does not establish a shared root cause. Teaching insights include mapped exercise errors only when a reference passed.
- For a class of S, verified seats P and unknowns U, readiness requires P ≥ S. If P + U < S, capacity is insufficient. Otherwise recheck. For mixed practicals the allocation page builds a bipartite graph and repeatedly searches augmenting paths. Displacing a flexible student can free the only suitable seat for another student. A second matching includes unknown edges to compute the possible bound. Time is O(students × edges).
- Each failed seat has a set of observed blockers. A proposed repair set counts a seat only when it contains that seat's entire blocker set. Search combinations in increasing cardinality, retaining the largest gain at each size. Stop at the first sufficient size. The small fixed stage vocabulary bounds this exponential search. It can miss faults hidden behind skipped stages, so only a subsequent test can confirm a gain.
- Seeded simulation creates synthetic capabilities, test inputs and telemetry. Faults change those inputs. The same diagnosis, matching and readiness functions consume both sources. Simulation time advances on state reads. Pause freezes metrics while manual changes still work. Source badges and report labels identify synthetic evidence.

## Hosted variant

The Render Blueprint builds the browser apps and starts one Uvicorn worker behind Render TLS termination. LAB_HOSTED requires a deployment password, sets Secure cookies and disables OpenAPI docs. The server checks the database and production entry page at /healthz. Persistent storage retains pairings and reports through service restarts. Pending codes and authenticated browser sessions expire on restart. /student.zip is a public allowlist of agent code and compiled student assets. No device token or faculty secret is bundled. Student machines need no inbound network access.

The public /join page links to /LabPulse-Student.pyz. The Python zipapp contains the public student files, a local setup entry point and the serving origin as data. On confirmation it extracts into a versioned per-user folder and installs client requirements into a dedicated virtual environment. Enrollment codes are entered locally and never embedded in the download. A saved registration for a different origin blocks startup.
