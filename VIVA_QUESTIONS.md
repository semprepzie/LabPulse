# Viva questions and answers

1. **Why use LabPulse alongside monitoring tools?** CPU and memory readings cannot establish that an exercise can import its packages, run and verify output. LabPulse checks those stages.
2. **Why is AI unnecessary?** Deterministic checks and matching algorithms provide evidence that judges can reproduce.
3. **What is real?** Enrolled agents collect actual metrics, execute reference checks and deliver explicitly saved work.
4. **What is simulated?** Virtual machine capabilities, faults, reference observations, metrics, synthetic recoveries and repairs.
5. **How is a student error distinguished?** Compare the exercise error with a separate reference check for that practical. A passing reference supports a probable programming explanation.
6. **What if a device disconnects?** After 15 seconds it becomes unknown. The next connection needs revalidation.
7. **Why use server receipt time?** It limits the effect of incorrect client clocks on freshness.
8. **How do agents authenticate?** A one-use code creates a pending enrollment. Faculty approval activates the bearer token.
9. **How is faculty access controlled?** A bcrypt password and an HTTP-only session cookie protect the faculty APIs. The live socket also checks session and origin.
10. **How are duplicate tasks handled?** The server checks equivalent active jobs. The agent persists job IDs and results before acknowledging them.
11. **How are stale results handled?** Increasing sequences protect telemetry. Results must match the current practical, device, active job and expiry.
12. **Why a virtual environment?** It isolates practical dependencies from global Python and the agent's own libraries.
13. **Can faculty run arbitrary commands?** The protocol offers predefined actions. Only local fixed reference programs and approved package commands run.
14. **How does student code run?** The student clicks Run and a limited local interpreter evaluates an allowlisted arithmetic syntax tree.
15. **Why compare output?** A program can terminate normally and print 49 when the required total is 50.
16. **Why use SQLite?** Small single-server deployments need local persistence with minimal configuration.
17. **How do shared incidents work?** Group current failed reference stages by practical and stage name. Revalidation changes membership.
18. **Why track distinct seats?** A computer can have several blockers. Counting every incident as an unavailable seat exaggerates the shortage.
19. **How is readiness calculated?** Compare demand with confirmed passes and the upper bound that includes unknowns.
20. **How does assignment work?** Build edges for compatible confirmed seats, then use augmenting paths to maximise distinct assignments.
21. **Why can greedy assignment fail?** Giving the only Java-capable device to a Python student may block another student unnecessarily.
22. **How does repair optimisation work?** Count seats whose complete blocker set is covered by a candidate action combination and search smaller combinations first.
23. **Why recheck after repair?** A missing package can conceal a second failure in a skipped downstream stage.
24. **How is work rescued?** Save an explicit checkpoint, match the owner alias, select a verified spare, confirm, write a new copy and compare SHA-256 digests.
25. **What cannot be recovered?** Unsaved edits and unrelated personal files.
26. **Does a checksum prove authorship?** No. It detects a content mismatch against a trusted digest. It does not authenticate the sender.
27. **Can faculty see the desktop?** No. The student can share a temporary editor snapshot. There is no desktop capture or keylogging.
28. **How is simulation isolated?** The database stores separate lab aggregates. Hybrid uses real-only calculations.
29. **What happens offline?** Local simulation continues. A disconnected real agent retries. Package installation can use a matching pre-copied wheel folder.
30. **What is needed before broader deployment?** TLS, hardened identity and permissions, privacy and retention policies, a security assessment and testing across physical endpoints.
