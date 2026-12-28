# LabPulse implementation status

The supplied brief replaces the original README-only baseline. This is an expo prototype. “Exercised” below means representative cases were run. See TEST_RESULTS.md for exact coverage.

| Feature | Real mode | Simulation | Evidence and limits |
| --- | --- | --- | --- |
| Faculty dashboard, map and All Tools | Working | Working | Chromium navigation and hybrid totals exercised. Detailed fields live in the drawer. |
| Enrollment, permissions, revocation, heartbeat | Working | Seeded identities | Three processes plus API tests. No physical LAN trial. |
| Reference validation | Five local templates | Synthetic stage evidence | All five local checks exercised. One marks-total exercise family. |
| Approved packages and comparison | Partial | Partial | Installed pandas including NumPy and revalidated. Reference comparison is one pinned package at a time. Other installation combinations untested. |
| Offline wheels | Partial | Not applicable | Tested trusted local folder and tamper detection. Manual transfer, no LAN repository service or signed manifest. |
| Student workspace | Restricted Python | Seeded results | Editor, actual syntax, wrong output and correct run exercised. No unrestricted execution or full IDE. |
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

The faculty service now includes a Render Blueprint, health checks, a persistent SQLite disk, environment-based hosted login and a downloadable student kit. Student laptops pair through outbound HTTPS. They still run a visible local agent. The hosted service is designed for a supervised demonstration with aliases. A live Render rollout and physical Windows clients remain unverified.
