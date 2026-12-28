# Demonstrating LabPulse

## Two minutes

1. Choose **Simulation → Expo Demo → Coding vs system fault**. Confirm reset. Open SIM-01 to compare its passing reference against the reported syntax error.
2. Open **Common Incidents**. Two seats failed the pandas reference. Review the affected list and choose **Repair & revalidate**. This changes simulated dependency state only. Confirm that the group disappears and **Coding Errors** still contains the syntax error.
3. Open **Session Reports**, save a snapshot and download the CSV. Explain why an exercise error does not reduce verified machine capacity.

## Five minutes

Continue with **Expo Demo**. Each launch replaces the simulation, so save snapshots between examples.

- **Missing reports** starts with ten passes and two confirmed failures for eleven students. In **Fault Injection**, select SIM-11 and SIM-12 and apply Lost heartbeat. Readiness changes to recheck. Clear selection and apply Recover system to SIM-11 alone. Eleven verified seats now suffice.
- **Intelligent allocation** opens a two-seat example. Visit **Seat Allocation**. Student B requires Java. Moving A to SIM-02 preserves SIM-01 for B. Click Match & assign to persist.
- **Repair optimisation** opens overlapping missing datasets and imports. Visit **Repair Planner**. Two actions cover the lab. Neither alone covers all affected students. Apply and recheck one group at a time.
- **Workspace rescue** seeds a saved exercise on an unavailable seat. Choose SIM-02 as the destination in Workspace Rescue and restore the SIM-01 checkpoint. Compare the hashes. This is a synthetic recovery.
- The other scenarios show Basic Python versus pandas, a 20-seat shared incident and output 49 versus expected 50. For practical switching, apply the new choice before running the complete check.

## Four laptops

1. Prepare all laptops in advance using the README. Use a trusted hotspot with peer communication enabled. Start faculty with LAN enabled and pair three students independently. Keep one student seat free if demonstrating rescue.
2. Select Real. Check Basic Python. Wait until the job history contains three passed checks. Click a seat to see execution evidence. Keep a backup of the judge CSV.
3. For the optional coding exercise, stop the panel and start `.venv\Scripts\python.exe -m agent.main --editor` on student one. Enter `print(12 + )`, run, then try `print(49)`. Show the different errors. Save a checkpoint, request assistance, reply as faculty, run `print(50)` and submit. Confirm receipt as faculty. Only this restricted arithmetic exercise is supported.
4. To demonstrate real rescue, save work on another student machine, stop its agent, wait 15 seconds and select a verified unassigned spare without saved work. Confirm the transfer on both sides. Inspect the new restore folder, then load the recovered copy in the spare's editor. Uncheckpointed changes are unavailable.
5. For package repair, switch to Python Data Analysis, apply and check. Only demonstrate an install on a consenting client started with installation enabled. Use the pretested local wheel cache if offline. Inspect both import evidence and the new reference result.

If Wi-Fi fails, switch to Simulation and restart the desired scenario. Tell the audience that all inputs in this mode are synthetic. Return to Real after reconnecting and rerun the reference checks. Hybrid is for visual comparison only.
