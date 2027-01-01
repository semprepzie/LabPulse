import { WindowsApps, SendFolder } from "./windows";
import { useLocation } from "react-router-dom";
import {
  hasErrors,
  EditorActivity,
  RunReview,
  Distribution,
  fixFor,
  promptInstall,
} from "./device";
import { useState, useEffect } from "react";
import { ArrowRight, Check, Play, Download, Printer } from "lucide-react";
import {
  BarChart,
  Bar,
  ResponsiveContainer,
  XAxis,
  Tooltip,
  Cell,
} from "recharts";
import type { Context } from "./index";
import { api, Badge, Lab, Row, Seat, time } from "./shared";

function Decision({ lab: l }: { lab: Row }) {
  return (
    <section>
      <div className="row">
        <h2>Classroom readiness</h2>
        <Badge value={l.decision} />
      </div>
      <p>
        {l.passed} verified + {l.unknown} unknown = {l.maximum} possible seats.{" "}
        {l.required} students required.
      </p>
      <strong>
        {l.passed >= l.required
          ? "Verified capacity covers this class."
          : l.maximum < l.required
            ? "Even with every unknown available, the shortage is " +
              (l.required - l.maximum) +
              "."
            : "Recheck unavailable or unverified computers before allocating seats."}
      </strong>
    </section>
  );
}

function Timeline({ lab }: { lab: Lab }) {
  const [q, set] = useState(""),
    [from, start] = useState(""),
    [to, end] = useState("");
  const events = lab.events.filter(
    (e) =>
      JSON.stringify({
        ...e,
        alias: lab.seats.find((s) => s.id === e.pc)?.alias,
      })
        .toLowerCase()
        .includes(q.toLowerCase()) &&
      (!from || e.time * 1000 >= Date.parse(from)) &&
      (!to || e.time * 1000 < Date.parse(to) + 60000),
  );
  return (
    <section>
      <h2>Session timeline</h2>
      <div className="row">
        <input
          placeholder="Computer, alias, action…"
          value={q}
          onChange={(e) => set(e.target.value)}
        />
        <input type="datetime-local" onChange={(e) => start(e.target.value)} />{" "}
        to <input type="datetime-local" onChange={(e) => end(e.target.value)} />
      </div>
      {events.map((e, i) => (
        <div key={i} className="item">
          <small>
            {time(e.time)} · {e.practical} · {e.pc || "Lab"}
          </small>
          <b>{e.action}</b> {e.detail}
        </div>
      ))}
      {!events.length && <p>No matching events.</p>}
    </section>
  );
}
function Reports({ lab, act }: Context) {
  const [report, set] = useState<Row>(),
    [id, pick] = useState("");
  useEffect(() => {
    let active = true;
    api("/api/report?mode=" + lab.mode + (id ? "&id=" + id : ""))
      .then((x) => {
        if (active) set(x);
      })
      .catch(() => set(undefined));
    return () => {
      active = false;
    };
  }, [id, lab.now]);
  if (!report) return <section>Loading report…</section>;
  const seats: Seat[] = report.seats;
  const counts = [
    { name: "Ready", n: report.passed },
    { name: "Failed", n: seats.length - report.maximum },
    { name: "Unknown", n: report.unknown },
    { name: "Submitted", n: seats.filter((s) => s.submission).length },
    { name: "Restored", n: seats.filter((s) => s.restored).length },
  ];
  function csv() {
    const rows = [
      [
        "Source",
        "Practical",
        "PC",
        "Alias",
        "Reference",
        "Blockers",
        "Exercise error",
        "Help",
        "Submission",
        "Recovery",
      ],
      ...seats.map((s) => [
        lab.mode,
        report!.practical,
        s.id,
        s.alias,
        s.status,
        s.blockers.join(", "),
        s.run.error,
        s.help,
        s.submission?.state,
        s.restored,
      ]),
    ];
    const text = rows
      .map((r) =>
        r
          .map(
            (c) =>
              '"' +
              String(c ?? "")
                .replace(/^([=+@-])/, "'$1")
                .replaceAll('"', '""') +
              '"',
          )
          .join(","),
      )
      .join("\r\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: "text/csv" }));
    a.download = "labpulse-" + lab.mode + ".csv";
    a.click();
    URL.revokeObjectURL(a.href);
  }
  return (
    <>
      <section>
        <div className="row noprint">
          <select value={id} onChange={(e) => pick(e.target.value)}>
            <option value="">Current session</option>
            {lab.archives.map((a: Row) => (
              <option key={a.id} value={a.id}>
                Snapshot {new Date(a.created * 1000).toLocaleString()}
              </option>
            ))}
          </select>
          <button onClick={() => act("archive")}>Save snapshot</button>
          {lab.mode === "real" && (
            <button
              onClick={async () => {
                const name = prompt(
                  "New session name (current report will be archived)",
                );
                if (
                  name?.trim() &&
                  confirm(
                    "Start a fresh class? Active work and checkpoints will leave the dashboard. Registered devices stay paired.",
                  )
                ) {
                  if (
                    await act("new_session", { value: name, confirmed: true })
                  )
                    pick("");
                }
              }}
            >
              New session
            </button>
          )}
          <button onClick={csv}>
            <Download />
            CSV
          </button>
          <button onClick={() => window.print()}>
            <Printer />
            Print / PDF
          </button>
        </div>
        <h2>
          {report.name} · {lab.mode === "sim" ? "SIMULATED" : "REAL"} ·{" "}
          {lab.titles[report.practical]}
        </h2>
        <p>
          {new Date(report.start * 1000).toLocaleString()} ·{" "}
          {Math.round((report.end - report.start) / 60)} min · {seats.length}{" "}
          registered · {seats.filter((s) => !s.online).length} unavailable
        </p>
        <ResponsiveContainer width="100%" height={170}>
          <BarChart data={counts}>
            <XAxis dataKey="name" />
            <Tooltip />
            <Bar dataKey="n" radius={5}>
              {["#09aa8b", "#ef5e66", "#9ba9ba", "#346af2", "#825dea"].map(
                (c) => (
                  <Cell key={c} fill={c} />
                ),
              )}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
        <p>
          Requests: {report.stats.requested} · Resolved: {report.stats.resolved}{" "}
          · Revalidated recoveries: {report.stats.repaired} · Shared groups:{" "}
          {report.stats.shared}
        </p>
        {Object.entries(report.stats.errors).map(([k, n]) => (
          <p key={k}>
            {k} · {String(n)} attempts
          </p>
        ))}
        {report.stats.concepts.map((r: Row) => (
          <p key={r.concept}>
            {r.concept} · {r.students} students · {r.attempts} attempts
          </p>
        ))}
        <p>
          Current incident groups ·{" "}
          {Object.keys(report.groups).join(", ") || "None"} · Help requests
          open: {seats.filter((s) => s.help && s.help !== "Resolved").length} ·
          Resolved: {seats.filter((s) => s.help === "Resolved").length}
        </p>
        {seats.map((s) => (
          <div className="item" key={s.id}>
            <strong>
              {s.id} · {s.alias}
            </strong>{" "}
            <Badge value={s.status} /> {s.blockers.join(", ")} {s.run.error} ·{" "}
            {s.submission?.state || "Not submitted"}
          </div>
        ))}
      </section>
      <Decision lab={report} />
      <Timeline lab={{ ...lab, events: report.events, seats }} />
    </>
  );
}

function Conversation({ s, act }: { s: Seat; act: Context["act"] }) {
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const send = async (value: string, withMessage = false) => {
    setBusy(true);
    try {
      if (
        (await act("help", {
          ids: [s.id],
          value,
          content: withMessage ? draft.trim() : "",
        })) &&
        withMessage
      )
        setDraft("");
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="conversation">
      <div className="row">
        <strong>{s.help || "Repeated failure"}</strong>
        {s.help && s.help !== "Resolved" && s.asked && (
          <small>Opened {time(s.asked)}</small>
        )}
        {s.run.error && (
          <small>
            {s.run.error} · {s.hint}
          </small>
        )}
      </div>
      <div className="messages" aria-live="polite">
        {s.messages?.length ? (
          [...s.messages].reverse().map((m: Row) => (
            <div key={m.time} className={m.author === "Faculty" ? "sent" : ""}>
              <small>
                {m.author} · {time(m.time)}
              </small>
              <p>{m.text}</p>
            </div>
          ))
        ) : (
          <p>{s.question || "No messages yet"}</p>
        )}
      </div>
      <textarea
        value={draft}
        disabled={busy}
        placeholder="Reply to this student…"
        aria-label={"Message " + s.id}
        maxLength={500}
        onChange={(e) => setDraft(e.target.value)}
      />
      <div className="row">
        <button
          className="primary"
          disabled={busy || !draft.trim()}
          onClick={() => send("In progress", true)}
        >
          Send reply
        </button>
        {[
          "Acknowledged",
          "Assigned",
          "In progress",
          "Resolved",
          "Requested",
        ].map((k) => (
          <button
            key={k}
            disabled={busy}
            onClick={() => send(k, k === "Resolved")}
          >
            {k === "Requested"
              ? "Reopen"
              : k === "Assigned"
                ? "Assign to assistant"
                : k === "Resolved"
                  ? draft.trim()
                    ? "Reply and resolve"
                    : "Resolve"
                  : k}
          </button>
        ))}
      </div>
    </div>
  );
}
export function Pages(ctx: Context & { page: string }) {
  const { lab: l, act, go, open, page, switchMode, logout } = ctx,
    sim = l.mode === "sim",
    seats = l.seats,
    p = l.practical;
  const [versions, show] = useState<Row[]>([]);
  const focus = useLocation().state?.pc;
  const [ids, select] = useState<string[]>(
      page === "Seat Allocation"
        ? l.reserved
        : page === "Software Distribution" && seats.some((s) => s.id === focus)
          ? [focus]
          : [],
    ),
    [v, value] = useState(""),
    [count, num] = useState(l.required as number),
    [seed, setSeed] = useState(42),
    [size, setSize] = useState(10),
    [ref, setRef] = useState(seats[0]?.id || ""),
    [file, setFile] = useState<File>(),
    [text, input] = useState(
      page !== "Seat Allocation"
        ? ""
        : Object.entries(l.requests)
            .map(([a, b]) => a + "," + b)
            .join("\n"),
    ),
    [notice, msg] = useState("");
  const chosen = seats.filter((s) => ids.includes(s.id)),
    pkg = v || "pandas",
    target = seats.find((s) => s.id === ref);
  const computers = (list: Seat[]) =>
    list.map((s) => (
      <button key={s.id} onClick={() => open(s.id)}>
        {s.id} <Badge value={s.status} />
      </button>
    ));
  const targets = (
    <section>
      <div className="row">
        <h2>Select computers · {ids.length}</h2>
        <button
          onClick={() =>
            select(seats.filter((s) => !s.disabled).map((s) => s.id))
          }
        >
          Select all
        </button>
        <button onClick={() => select([])}>Clear</button>
      </div>
      <div className="row">
        {seats.map((s) => (
          <button
            key={s.id}
            disabled={s.disabled}
            className={ids.includes(s.id) ? "chosen" : ""}
            onClick={() =>
              select(
                ids.includes(s.id)
                  ? ids.filter((i) => i !== s.id)
                  : [...ids, s.id],
              )
            }
          >
            {ids.includes(s.id) && <Check />}
            {s.id}
          </button>
        ))}
      </div>
      {!seats.length && <p>No computers registered.</p>}
    </section>
  );
  const jobs = !sim && (
    <section>
      <h2>Job history</h2>
      {!l.jobs.length && <p>No jobs yet.</p>}
      {l.jobs.slice(0, 40).map((j) => (
        <div className="item" key={j.id}>
          {time(j.time)} · {j.pc} · {j.kind} {j.package} · {j.practical}{" "}
          <Badge value={j.state} />
          <small>{j.result}</small>
          {j.state === "Failed" && (
            <button
              onClick={() => {
                select([j.pc]);
                msg("Target selected. Review inputs and confirm a new job.");
              }}
            >
              Select for retry
            </button>
          )}
        </div>
      ))}
    </section>
  );
  const selector = (
    choices: string[],
    current: string,
    fn: (x: string) => void,
  ) => (
    <select value={current} onChange={(e) => fn(e.target.value)}>
      {choices.map((k) => (
        <option key={k} value={k}>
          {l.titles[k] || k}
        </option>
      ))}
    </select>
  );
  const confirmAction = (op: string, data: Row, label: string) => {
    if (confirm(label)) return act(op, { ...data, confirmed: true });
  };
  const reset = async (scenario: number) => {
    if (
      await confirmAction(
        "reset",
        { count: size, seed, scenario },
        "Replace only the current simulated lab and timeline? Save a report snapshot first if needed.",
      )
    )
      go("Faculty Dashboard");
  };
  const form = (
    <section>
      <h2>Active practical</h2>
      <div className="row">
        {selector(Object.keys(l.titles), v || p, value)} Students{" "}
        <input
          type="number"
          min="1"
          max="100"
          value={count}
          onChange={(e) => num(+e.target.value)}
        />
        <button
          onClick={async () => {
            if (
              v &&
              v !== p &&
              !confirm(
                "Switch practical and clear current exercise views? Save a report first.",
              )
            )
              return;
            await act("select", { value: v || p, count });
          }}
        >
          Apply
        </button>
        <button
          className="primary"
          disabled={!seats.length}
          onClick={() => act("check")}
        >
          <Play />
          RUN COMPLETE LAB CHECK
        </button>
      </div>
      <p>
        Current: {l.titles[p]} · {l.needs[p].join(" + ")} → expected 50. Apply
        changes before checking.
      </p>
    </section>
  );
  const correction = (k: string, list: string[]) =>
    sim ? (
      <button
        onClick={() =>
          confirmAction(
            "repair",
            { value: k, ids: list },
            "Simulate restoring " +
              k +
              " on " +
              list.join(", ") +
              " and rerun checks?",
          )
        }
      >
        Repair & revalidate
      </button>
    ) : seats.some((s) => list.includes(s.id) && s.caps.Client === "Windows") &&
      k !== "marks.csv" ? (
      <button onClick={() => go("Software Distribution")}>
        Review software
      </button>
    ) : fixFor(l, k) && !(k in l.packages) ? (
      <button onClick={() => promptInstall(ctx, list, fixFor(l, k)!)}>
        Preview tool repair
      </button>
    ) : k in l.packages ? (
      <button
        onClick={() =>
          confirmAction(
            "install",
            { value: k, ids: list },
            "Install " +
              k +
              " " +
              l.packages[k] +
              " inside approved environments on " +
              list.join(", ") +
              " and revalidate?",
          )
        }
      >
        Preview installation
      </button>
    ) : (
      <button
        onClick={() =>
          go(k === "marks.csv" ? "File Distribution" : "Practical Validation")
        }
      >
        Inspect & recheck
      </button>
    );
  const incidents = (
    <>
      {Object.entries(l.groups).map(([k, list]) => (
        <section key={k}>
          <h2>
            {k} unavailable · {list.length} affected
          </h2>
          <p>
            Reference check failed at {k} in {l.titles[p]}.{" "}
            {l.reviewed.includes(k) ? "Reviewed" : "Awaiting review"}
          </p>
          <div className="row">
            {computers(seats.filter((s) => list.includes(s.id)))}
          </div>
          <div className="row">
            {correction(k, list)}
            <button onClick={() => act("review", { value: k })}>
              Mark reviewed
            </button>
            <button onClick={() => act("check", { ids: list })}>
              Revalidate
            </button>
          </div>
        </section>
      ))}
      {!Object.keys(l.groups).length && (
        <section>
          No active blockers. Unknown seats need a fresh reference check.
        </section>
      )}
    </>
  );
  if (
    !sim &&
    [
      "Virtual Laboratory",
      "Fault Injection",
      "Expo Demo",
      "Environment Rollback",
    ].includes(page)
  )
    return (
      <section>
        These actions are isolated from real computers.{" "}
        <button onClick={() => switchMode("sim")}>Switch to simulation</button>
      </section>
    );
  if (sim && page === "Device Registration")
    return (
      <section>
        <button onClick={() => switchMode("real")}>
          Switch to real devices
        </button>
      </section>
    );
  if (page === "Practical Validation")
    return (
      <>
        {form}
        <Decision lab={l} />
        {incidents}
        <section>
          <h2>Stage evidence</h2>
          <div className="row">{computers(seats)}</div>
        </section>
        {jobs}
      </>
    );
  if (page === "Common Incidents") return incidents;
  if (page === "Repair Planner")
    return (
      <>
        <Decision lab={l} />
        <section>
          <h2>Estimated capacity · {l.plan.estimated}</h2>
          <p>
            Smallest sufficient combination, or best available:{" "}
            {l.plan.actions.join(" + ") ||
              "None needed or no actionable failures"}
            . A seat counts only if every observed blocker is removed.
            Revalidate to confirm.
          </p>
          {Object.entries(l.plan.individual).map(([k, n]) => (
            <p key={k}>
              {k} alone → +{String(n)} verified candidates
            </p>
          ))}
        </section>
        {incidents}
      </>
    );
  if (page === "Expo Demo")
    return (
      <>
        <p className="banner">
          Each scenario resets simulation only. Use Fault Injection to change
          inputs and Practical Validation to rerun checks.
        </p>
        <div className="tools">
          {l.scenarios.map((s, i) => (
            <button key={s} onClick={() => reset(i + 1)}>
              <b>
                0{i + 1} · {s}
              </b>
              <small>
                {
                  [
                    "Compare SyntaxError with two failed imports.",
                    "Switch from Basic Python to Data Analysis.",
                    "Change two failed seats to lost heartbeat.",
                    "Recover the first checkpoint onto a spare.",
                    "Match Python and Java students.",
                    "Repair one dependency on 20 seats.",
                    "Compare single fixes with combined gains.",
                    "Review successful execution with output 49.",
                  ][i]
                }
              </small>
              <span className="text">
                Launch scenario <ArrowRight />
              </span>
            </button>
          ))}
        </div>
      </>
    );
  if (page === "Virtual Laboratory")
    return (
      <>
        <section>
          <h2>
            Virtual lab · {seats.length} computers · seed {l.seed}
          </h2>
          <div className="row">
            Size{" "}
            {selector(["5", "10", "20", "30", "60"], String(size), (s) =>
              setSize(+s),
            )}{" "}
            Seed{" "}
            <input
              type="number"
              value={seed}
              onChange={(e) => setSeed(+e.target.value)}
            />
            <button className="primary" onClick={() => reset(0)}>
              Start / reset
            </button>
          </div>
          <div className="row">
            <button onClick={() => act(l.paused ? "resume" : "pause")}>
              {l.paused ? "Resume" : "Pause"} metrics
            </button>{" "}
            Simulation speed{" "}
            {selector(["1", "2", "4"], String(l.speed), (s) =>
              act("speed", { count: +s }),
            )}{" "}
            ×{" "}
            <button onClick={() => go("Fault Injection")}>Inject faults</button>
            <button onClick={() => go("Expo Demo")}>Scenarios</button>
          </div>
        </section>
        <Timeline lab={l} />
      </>
    );
  if (page === "Fault Injection")
    return (
      <>
        {targets}
        <section>
          <div className="row">
            {Array.from({ length: Math.ceil(seats.length / 5) }, (_, i) => (
              <button
                key={i}
                onClick={() =>
                  select(seats.slice(5 * i, 5 * i + 5).map((s) => s.id))
                }
              >
                Group {i + 1}
              </button>
            ))}
          </div>
          <div className="row">
            <input
              type="number"
              min={1}
              max={100}
              value={count}
              onChange={(e) => num(+e.target.value)}
            />
            %{" "}
            <button
              onClick={() =>
                select(
                  [...seats]
                    .sort(() => Math.random() - 0.5)
                    .slice(0, Math.ceil((seats.length * count) / 100))
                    .map((s) => s.id),
                )
              }
            >
              Random selection
            </button>
          </div>
          <div className="row">
            {selector(l.faultOptions, v || l.faultOptions[0], value)}
            <button
              className="primary"
              disabled={!ids.length}
              onClick={() =>
                act("inject", { ids, value: v || l.faultOptions[0] })
              }
            >
              Apply input
            </button>
          </div>
          <p>
            Package faults affect practicals requiring that package. Lost
            heartbeat stays unknown until Recover system.
          </p>
          <div className="row">{computers(chosen)}</div>
        </section>
        <Decision lab={l} />
      </>
    );
  if (page === "Device Registration")
    return (
      <section>
        <h2>Register a student laptop</h2>
        {l.lanProfiles?.length ? (
          <>
            <p>
              Local demo · Share the Windows app and the profile for the faculty
              PC’s Wi-Fi address. Use a trusted transfer. Choose LAN profile in
              the student app, then enter the code below.
            </p>
            <div className="row">
              <a href="/LabPulse-Student.exe" download>
                Download student app
              </a>
              {l.lanProfiles.map((profile: Row) => (
                <a
                  key={profile.server}
                  className="text"
                  download="LabPulse-LAN.json"
                  href={
                    "data:application/json;charset=utf-8," +
                    encodeURIComponent(JSON.stringify(profile))
                  }
                >
                  {profile.server.includes("127.0.0.1")
                    ? "This PC only"
                    : "LAN profile"}{" "}
                  · {profile.server}
                </a>
              ))}
            </div>
            <p>
              Open{" "}
              <a className="text" href="/join" target="_blank" rel="noreferrer">
                student downloads
              </a>{" "}
              on this computer for optional extensions.
            </p>
          </>
        ) : (
          <>
            {" "}
            <p>
              Share this student link. Open it on the laptop and download the
              launcher. Once setup finishes, generate a code and approve the
              matching PC.
            </p>
            <p>
              <a className="text" href="/join" target="_blank" rel="noreferrer">
                {window.location.origin}/join
              </a>
              <button
                onClick={async () => {
                  try {
                    await navigator.clipboard.writeText(
                      window.location.origin + "/join",
                    );
                    msg("Student link copied");
                  } catch {
                    msg("Select and copy the student link above.");
                  }
                }}
              >
                Copy student link
              </button>
            </p>
            {["127.0.0.1", "localhost"].includes(location.hostname) && (
              <p>
                For Windows laptops use start_demo.bat and select the LAN
                profile. The Python client can use --lan on an isolated network.
              </p>
            )}
          </>
        )}
        <h3>One-use pairing code</h3>
        <p>Expires after 5 minutes. Approve the device after registration.</p>
        <button
          className="primary"
          onClick={async () => {
            try {
              value((await api("/api/pairing", {})).code);
            } catch {
              msg("Pairing unavailable");
            }
          }}
        >
          Generate code
        </button>{" "}
        <strong>{v || notice}</strong>
        {seats.map((s) => (
          <div className="row item" key={s.id}>
            {s.id} ·{" "}
            {s.disabled ? "Pending" : s.online ? "Connected" : "Unavailable"}{" "}
            {s.disabled && (
              <button onClick={() => act("approve", { ids: [s.id] })}>
                Approve
              </button>
            )}
            <button
              onClick={() =>
                confirmAction(
                  "remove",
                  { ids: [s.id] },
                  "Revoke this device and remove its current seat?",
                )
              }
            >
              Revoke & remove
            </button>
          </div>
        ))}
      </section>
    );
  if (page === "Approved Packages")
    return (
      <section>
        {!sim &&
          Object.entries(l.tools).map(([k, x]) => (
            <p key={k}>
              {l.toolLabels[k]} · {String(x)} ·{" "}
              {seats.filter((s) => s.caps[k] === x).length} managed
            </p>
          ))}
        {Object.entries(l.packages).map(([k, x]) => (
          <p key={k}>
            {k} · {x} · {seats.filter((s) => s.caps[k] === x).length} matching
          </p>
        ))}
        <button onClick={() => go("Software Distribution")}>
          Distribute software
        </button>
      </section>
    );
  if (page === "Practical Templates")
    return (
      <>
        {form}
        {Object.entries(l.titles).map(([k, t]) => (
          <section key={k}>
            <h2>{t}</h2>
            <p>{l.needs[k].join(" → ")} → Execute → Write → Verify total 50</p>
            <button
              onClick={() => {
                value(k);
                window.scrollTo(0, 0);
              }}
            >
              Select template
            </button>
          </section>
        ))}
      </>
    );
  if (page === "Dependency Analysis")
    return (
      <section>
        <h2>Predict removal or mismatch</h2>
        {selector(Object.keys(l.packages), pkg, value)}
        <p>Registered requirements only. No changes will be applied.</p>
        {Object.keys(l.needs)
          .filter((k) => l.needs[k].includes(pkg))
          .map((k) => (
            <div key={k}>
              <h3>
                {l.titles[k]} → {l.needs[k].join(" + ")}
              </h3>
              <p>
                Revalidate after changing {pkg}. Keep pinned version{" "}
                {l.packages[pkg]}.
              </p>
              <div className="row">
                {computers(seats.filter((s) => s.caps[pkg]))}
              </div>
            </div>
          ))}
        {!Object.values(l.needs).some((a) => a.includes(pkg)) && (
          <p>No registered practical depends on {pkg}.</p>
        )}
      </section>
    );
  if (page === "Software Distribution" && !sim)
    return (
      <>
        {targets}
        <WindowsApps ctx={ctx} chosen={chosen} />
        {(!chosen.length ||
          chosen.some((s) => s.caps.Client !== "Windows")) && (
          <Distribution
            ctx={ctx}
            chosen={chosen.filter((s) => s.caps.Client !== "Windows")}
          />
        )}
        {notice && <p>{notice}</p>}
        {jobs}
      </>
    );
  if (["Software Distribution", "Environment Replication"].includes(page)) {
    const rep = page === "Environment Replication";
    return (
      <>
        {targets}
        <section>
          {rep && (
            <div className="row">
              Reference{" "}
              {selector(
                seats.map((s) => s.id),
                ref,
                setRef,
              )}{" "}
              {target?.status}
            </div>
          )}
          <div className="row">
            Package {selector(Object.keys(l.packages), pkg, value)} →{" "}
            {l.packages[pkg]}
          </div>
          <p>
            {rep
              ? "Only approved pinned versions from a ready reference may be applied."
              : "Installs inside the LabPulse environment and reruns the practical."}{" "}
            {pkg === "pandas" && "Includes NumPy " + l.packages.numpy + "."}
          </p>
          {rep && target && (
            <p>
              Reference · {target.caps.OS} {target.caps.arch} Python{" "}
              {target.caps.Python} · {pkg} {target.caps[pkg] || "missing"}
            </p>
          )}
          {chosen.map((s) => (
            <p key={s.id}>
              {s.id} · {s.caps.OS} {s.caps.arch} Python {s.caps.Python} ·{" "}
              {s.caps[pkg] || "Missing"} →{" "}
              {s.caps[pkg] === l.packages[pkg]
                ? "Compatible"
                : "Install " + l.packages[pkg]}
            </p>
          ))}
          <button
            disabled={
              !ids.length ||
              (rep &&
                (target?.status !== "Ready" ||
                  target?.caps[pkg] !== l.packages[pkg] ||
                  ids.includes(ref)))
            }
            onClick={() =>
              confirmAction(
                "install",
                { ids, value: pkg },
                "Install " +
                  pkg +
                  " " +
                  l.packages[pkg] +
                  " on " +
                  ids.join(", ") +
                  "?",
              )
            }
          >
            Confirm installation
          </button>
          <button onClick={() => act("check", { ids })}>Revalidate</button>
          <p>{notice}</p>
        </section>
        {jobs}
      </>
    );
  }
  if (page === "File Distribution")
    return (
      <>
        {targets}
        {!sim && <SendFolder ctx={ctx} chosen={chosen} />}
        <section>
          <h2>Send a dataset or instructions</h2>
          <p>
            CSV, JSON, TXT or PDF · up to 500 KiB · simple filenames without
            spaces
          </p>
          <input
            type="file"
            accept=".csv,.json,.txt,.pdf"
            onChange={(e) => setFile(e.target.files?.[0])}
          />
          <button
            disabled={!ids.length || !file}
            onClick={() => {
              if (!file || file.size > 512000) {
                msg("File too large");
                return;
              }
              const reader = new FileReader();
              reader.onload = () =>
                confirmAction(
                  "deliver",
                  {
                    ids,
                    value: file.name,
                    content: String(reader.result).split(",")[1],
                  },
                  "Deliver " + file.name + " to " + ids.join(", ") + "?",
                );
              reader.readAsDataURL(file);
            }}
          >
            Send file
          </button>
          <p>{notice}</p>
          {seats.map((s) => (
            <p key={s.id}>
              {s.id} · {s.delivery || "No receipt"}
            </p>
          ))}
        </section>
        {jobs}
      </>
    );
  if (page === "Environment Rollback")
    return (
      <>
        {targets}
        <section>
          <p>
            Simulation only. Save the current package and fault state, reset
            system faults and package versions, and rerun the practical. Saved
            work remains.
          </p>
          <button
            disabled={!ids.length}
            onClick={() =>
              confirmAction("rollback", { ids }, "Restore simulated baselines?")
            }
          >
            Restore baseline
          </button>
        </section>
      </>
    );
  if (page === "Seat Allocation") {
    const a = l.allocation;
    return (
      <>
        <section>
          <h2>One alias and practical per line</h2>
          <p>
            Use python, pandas, sqlite, c, cpp, javascript or java. Selected
            computers below are reserved and excluded.
          </p>
          <textarea
            placeholder={"Student A,python\nStudent B,java"}
            value={text}
            onChange={(e) => input(e.target.value)}
          />
          <button
            onClick={() => {
              const lines = text
                .trim()
                .split("\n")
                .map((r) => r.split(",").map((x) => x.trim()));
              if (
                lines.some(([n, p]) => !n || !l.titles[p]) ||
                new Set(lines.map((x) => x[0])).size !== lines.length
              ) {
                msg("Use unique aliases and valid practical IDs");
                return;
              }
              msg("");
              act("allocate", { requests: Object.fromEntries(lines), ids });
            }}
          >
            Match & assign
          </button>
          {notice}
        </section>
        {targets}
        {!!a.required && (
          <>
            <Decision lab={a} />
            <section>
              <h2>Maximum matching</h2>
              <p>
                Flexible students can move to preserve scarce compatible seats.
                Unknown seats count only toward possible capacity.
              </p>
              {Object.keys(l.requests).map((k) => (
                <p key={k}>
                  {k} ({l.requests[k]}) → {a.assignments[k] || "Unassigned"} ·
                  eligible: {a.options[k].join(", ") || "None"}
                </p>
              ))}
            </section>
          </>
        )}
      </>
    );
  }
  if (page === "Workspace Rescue")
    return (
      <section>
        <h2>Restore into a new folder</h2>
        <p>
          Select a verified spare. Student confirmation on the destination is
          required for real recovery. Only saved text is recoverable.
        </p>
        {selector(
          seats.map((s) => s.id),
          ref,
          setRef,
        )}{" "}
        {target?.status}
        {seats
          .filter((s) => s.checkpoint)
          .map((s) => (
            <div className="item" key={s.id}>
              {s.id} · {s.checkpoint.alias} · {time(s.checkpoint.time)}
              <small>{s.checkpoint.hash}</small>
              <button
                disabled={s.id === ref || target?.status !== "Ready"}
                onClick={() =>
                  confirmAction(
                    "restore",
                    { ids: [ref], value: s.id },
                    "Confirm reassignment and restore saved exercise to " +
                      ref +
                      "?",
                  )
                }
              >
                Restore checkpoint
              </button>
            </div>
          ))}
        {!seats.some((s) => s.checkpoint) && <p>No checkpoints available.</p>}
        {seats
          .filter((s) => s.restored)
          .map((s) => (
            <p key={s.id}>
              Verified restore · {s.id} · {s.restored}
            </p>
          ))}
        {jobs}
      </section>
    );
  if (page === "Session Reports") return <Reports {...ctx} />;
  if (page === "Activity History") return <Timeline lab={l} />;
  if (page === "What-if Analysis") {
    const loss = Number(v || 0),
      spares = Number(text) || 0,
      b = Math.floor((size * (100 - loss)) / 100) + spares;
    return (
      <>
        <Decision lab={l} />
        <section>
          <h2>Alternative · estimated only</h2>
          <p>
            Assumes the same practical, all remaining seats compatible, and
            verified spares.
          </p>
          <div className="row">
            Students{" "}
            <input
              type="number"
              min="1"
              value={count}
              onChange={(e) => num(+e.target.value)}
            />{" "}
            Computers{" "}
            <input
              type="number"
              min="0"
              value={size}
              onChange={(e) => setSize(+e.target.value)}
            />{" "}
            Failure %{" "}
            <input
              type="number"
              value={v}
              min={0}
              max={100}
              onChange={(e) => value(e.target.value)}
            />{" "}
            Spares{" "}
            <input
              type="number"
              min={0}
              value={text}
              onChange={(e) => input(e.target.value)}
            />
          </div>
          <h3>
            {loss > 100 || loss < 0 || size < 0 || spares < 0 || count < 1
              ? "Enter valid quantities"
              : b +
                " estimated seats · " +
                (b - l.passed) +
                " change · " +
                Math.max(0, count - b) +
                " more spares needed"}
          </h3>
          <button onClick={() => go("Repair Planner")}>
            Explore real blockers
          </button>
        </section>
      </>
    );
  }
  if (page === "Settings")
    return (
      <section>
        <h2>Assistance threshold</h2>Repeated attempts{" "}
        <input
          type="number"
          min="1"
          placeholder={String(l.threshold)}
          onChange={(e) => value(e.target.value)}
        />
        <button onClick={() => act("settings", { count: +v })}>
          Save threshold
        </button>
        <h3>Class announcement</h3>
        <input
          value={text}
          maxLength={100}
          onChange={(e) => input(e.target.value)}
        />
        <button
          disabled={!text.trim()}
          onClick={() => act("broadcast", { value: text })}
        >
          Broadcast
        </button>
        <p>{l.notice}</p>
        <button onClick={logout}>Sign out</button>
      </section>
    );
  if (page === "Teaching Insights") {
    const list = seats.filter((s) => s.cause === "Probable programming error");
    return (
      <section>
        <h2>Programming concepts</h2>
        {l.concepts.map((r: Row) => (
          <p key={r.concept}>
            {r.students > 1 ? "Review together · " : ""}
            {r.concept} · {r.students} students · {r.attempts} attempts
          </p>
        ))}
        <h3>Unresolved</h3>
        <p>
          Shared environment failures excluded. Suggestions reflect exercise
          observations only.
        </p>
        {Array.from(new Set(list.map((s) => s.run.error))).map((k) => {
          const group = list.filter((s) => s.run.error === k);
          return (
            <p key={k}>
              {k} · {group.length} students ·{" "}
              {group.reduce((a, b) => a + b.attempts, 0)} attempts ·{" "}
              {group[0].hint}
            </p>
          );
        })}
        {!list.length && (
          <p>
            No active programming difficulties with passing reference evidence.
          </p>
        )}
        <button onClick={() => go("Coding Errors")}>Inspect errors</button>
      </section>
    );
  }
  const help = page === "Student Assistance";
  const list = seats
    .filter((s) =>
      page === "Coding Errors"
        ? hasErrors(s)
        : help
          ? s.help || s.attempts >= l.threshold
          : true,
    )
    .sort((a, b) => (help ? (a.asked || Infinity) - (b.asked || Infinity) : 0));
  return (
    <>
      {page === "Submission Management" && versions.length > 0 && (
        <section>
          <button onClick={() => show([])}>Close versions</button>
          {versions.map((r) => (
            <div key={r.id}>
              <p>
                {r.alias} · {time(r.created)} · {r.state} at submission
              </p>
              <pre>{r.code}</pre>
            </div>
          ))}
        </section>
      )}
      {!list.length && (
        <section>
          No matching reports yet.{" "}
          <button onClick={() => go("Faculty Dashboard")}>
            Return to dashboard
          </button>
        </section>
      )}
      {list.map((s) => (
        <section key={s.id}>
          <div className="row">
            <button onClick={() => open(s.id)}>
              {s.id} · {s.alias || "Unassigned"}
            </button>
            <Badge value={s.status} />
          </div>
          {page === "Coding Errors" && <EditorActivity seat={s} errorsOnly />}
          {page === "Coding Errors" && s.labRun && (
            <>
              <h3>
                {s.labRun.source} · {s.labRun.name || "Question"}
              </h3>
              <p>
                {s.labRun.status} ·{" "}
                {s.labRun.category && s.labRun.category + " · "}
                {time(s.labRun.time)}
              </p>
              <RunReview key={s.id + s.labRun.time} seat={s} go={go} />
            </>
          )}
          {page === "Coding Errors" && !s.run.error ? (
            <button onClick={() => act("check", { ids: [s.id] })}>
              Check lab environment
            </button>
          ) : help ? (
            <Conversation key={l.start + ":" + p} s={s} act={act} />
          ) : page === "Workspace Preview" ? (
            <>
              <p>
                {!s.online
                  ? "Student unavailable"
                  : s.preview
                    ? "Sharing enabled until " + time(s.preview.until)
                    : "Sharing disabled or expired"}
              </p>
              {s.preview && <pre>{s.preview.code}</pre>}
            </>
          ) : page === "Submission Management" ? (
            <>
              <p>{s.submission?.state || "Not submitted"}</p>
              {s.submission && (
                <>
                  <pre>{s.submission.code}</pre>
                  <button
                    onClick={async () => {
                      show(
                        await api(
                          "/api/submissions?pc=" + s.id + "&practical=" + p,
                        ),
                      );
                      window.scrollTo(0, 0);
                    }}
                  >
                    Submission history
                  </button>
                </>
              )}
              {s.submission?.state === "Submitted" && (
                <button onClick={() => act("confirm", { ids: [s.id] })}>
                  Confirm reviewed
                </button>
              )}
            </>
          ) : page === "Output Verification" ? (
            <p>
              Expected 50 · Actual {s.run.output || "—"} ·{" "}
              {s.run.error || (s.run.time ? "Passed 1/1" : "Not run")} ·{" "}
              {s.run.ms ?? "—"} ms
            </p>
          ) : (
            <>
              <h3>{s.cause}</h3>
              <p>
                {s.blockers.join(", ")} {s.run.error} {s.run.message} · line{" "}
                {s.run.line ?? "—"} · {time(s.run.time)} · {s.attempts} repeated
                attempts
              </p>
              <p>
                {s.hint} Reference: {s.status} · {l.titles[p]}
              </p>
            </>
          )}
        </section>
      ))}
    </>
  );
}
