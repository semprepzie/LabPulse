import { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import { HashRouter, Link, useLocation, useNavigate } from "react-router-dom";
import {
  PanelLeft,
  Search,
  Bell,
  ChevronRight,
  Monitor,
  Wifi,
  ShieldCheck,
  TriangleAlert,
  Hand,
  FileCheck2,
  Play,
  X,
  ArrowRight,
  FlaskConical,
  Layers,
  Activity,
} from "lucide-react";
import { LineChart, ResponsiveContainer, Line, Tooltip } from "recharts";
import { api, Brand, Lab, Row, Seat, time, Badge } from "./shared";
import { workspaces, tools, dash, slug } from "./nav";
import { hasErrors, DeviceLive, RunReview, Inventory } from "./device";
import { Pages } from "./pages";

export type Context = {
  lab: Lab;
  act: (op: string, data?: Row) => Promise<boolean>;
  go: (s: string, pc?: string) => void;
  open: (id: string) => void;
  switchMode: (s: string) => void;
  logout: () => void;
};
function Login({ done }: { done: () => void }) {
  const [err, set] = useState("");
  return (
    <div className="login">
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          try {
            await api("/api/login", {
              password: new FormData(e.currentTarget).get("password"),
            });
            done();
          } catch (e) {
            set((e as Error).message);
          }
        }}
      >
        <Brand />
        <h1>Faculty sign in</h1>
        <p>Enter the password set on the faculty server.</p>
        <input
          aria-label="Password"
          name="password"
          type="password"
          required
          autoFocus
          placeholder="Faculty password"
        />
        <button className="primary">
          Open control centre <ArrowRight />
        </button>
        <span className="red">{err}</span>
        <a className="student-download" href="/join">
          Student setup instructions &amp; download →
        </a>
      </form>
    </div>
  );
}
function App() {
  const [lab, set] = useState<Lab>(),
    [other, extra] = useState<Lab>(),
    [mode, change] = useState(localStorage.mode || "sim"),
    [auth, login] = useState<boolean | null>(null),
    [live, online] = useState(false),
    [mini, collapse] = useState(false),
    [search, query] = useState(""),
    [pc, open] = useState(""),
    [toast, say] = useState(""),
    [filter, status] = useState("All");
  const nav = useNavigate(),
    route = useLocation(),
    seq = useRef(0);
  const [page, Icon] =
    tools.find((t) => slug(t[0]) === route.pathname) ?? tools[0];
  const [workspace, pages] = workspaces.find(([, pages]) =>
    pages.includes(page),
  )!;
  const go = (s: string, pc?: string) => {
    open("");
    nav(slug(s), { state: { pc } });
  };
  const source = mode === "hybrid" ? "real" : mode;
  useEffect(() => {
    api("/api/session")
      .then((s) => login(s.authenticated))
      .catch(() => login(false));
  }, []);
  async function load() {
    const n = ++seq.current;
    try {
      const [next, b] = await Promise.all([
        api("/api/state?mode=" + source),
        mode === "hybrid" ? api("/api/state?mode=sim") : undefined,
      ]);
      if (n === seq.current) {
        set(next);
        extra(b);
      }
    } catch (e) {
      if ((e as Error).message === "Sign in required") login(false);
      else say((e as Error).message);
    }
  }
  useEffect(() => {
    if (!auth) return;
    let stop = false,
      ws: WebSocket,
      t: number;
    let fetching = false,
      pending = false;
    async function refresh() {
      if (stop) return;
      if (fetching) {
        pending = true;
        return;
      }
      fetching = true;
      do {
        pending = false;
        await load();
      } while (pending && !stop);
      fetching = false;
    }
    function connect() {
      ws = new WebSocket(location.origin.replace(/^http/, "ws") + "/live");
      ws.onopen = () => online(true);
      ws.onmessage = refresh;
      ws.onclose = () => {
        online(false);
        if (!stop) t = window.setTimeout(connect, 2000);
      };
    }
    refresh();
    connect();
    const fallback = setInterval(() => {
      if (ws.readyState !== 1) refresh();
    }, 4000);
    return () => {
      stop = true;
      clearTimeout(t);
      clearInterval(fallback);
      ws.close();
      seq.current++;
    };
  }, [mode, auth]);
  useEffect(() => {
    query("");
    status("All");
    open("");
    window.scrollTo(0, 0);
  }, [page, mode]);
  useEffect(() => {
    if (toast) {
      const id = setTimeout(() => say(""), 4200);
      return () => clearTimeout(id);
    }
  }, [toast]);
  function switchMode(m: string) {
    localStorage.mode = m;
    change(m);
    if (m !== mode) {
      set(undefined);
      extra(undefined);
    }
  }
  async function act(action: string, data: Row = {}) {
    try {
      await api("/api/action", { action, mode: source, ...data });
      await load();
      say(
        ["check", "scan", "install", "reinstall"].includes(action) &&
          source === "real"
          ? "Task queued • results update automatically"
          : "Saved • " + action,
      );
      return true;
    } catch (e) {
      say((e as Error).message);
      return false;
    }
  }
  async function logout() {
    await api("/api/logout", {});
    set(undefined);
    login(false);
  }
  if (auth === null) return <div className="login">Connecting…</div>;
  if (!auth) return <Login done={() => login(true)} />;
  if (!lab)
    return <div className="login">{toast || "Connecting to LabPulse…"}</div>;
  const ctx = { lab, act, go, open, switchMode, logout };
  const seats = lab.seats,
    all = [...seats, ...(other?.seats || [])];
  const tickets = seats.filter((s) => s.help && s.help !== "Resolved");
  const cards = [
    {
      label: "Registered",
      n: seats.length,
      icon: Monitor,
      color: "blue",
      key: "All",
    },
    {
      label: "Connected",
      n: seats.filter((s) => s.online).length,
      icon: Wifi,
      color: "cyan",
      key: "Online",
    },
    {
      label: "Practical ready",
      n: lab.passed,
      icon: ShieldCheck,
      color: "teal",
      key: "Ready",
    },
    {
      label: "System faults",
      n: seats.filter((s) => s.status === "Failed").length,
      icon: TriangleAlert,
      color: "rose",
      key: "Failed",
    },
    {
      label: "Need help",
      n: tickets.length,
      icon: Hand,
      color: "amber",
      key: "Help",
    },
    {
      label: "Submissions",
      n: seats.filter((s) => s.submission).length,
      icon: FileCheck2,
      color: "purple",
      key: "Submitted",
    },
  ];
  const selected = all.find((s) => s.id === pc);
  const map = [dash, "Computer Map", "Computer Monitoring"].includes(page);
  const shown = all.filter(
    (s) =>
      (s.id + " " + s.alias + " " + s.status)
        .toLowerCase()
        .includes(search.toLowerCase()) &&
      (filter === "All" ||
        s.status === filter ||
        (filter === "Help" && s.help && s.help !== "Resolved") ||
        (filter === "Online" && s.online) ||
        (filter === "Submitted" && s.submission)),
  );
  return (
    <div className={mini ? "shell mini" : "shell"}>
      <aside>
        <Brand />
        {workspaces.map(([name, items]) => {
          const [, I] = tools.find(([t]) => t === items[0])!;
          return (
            <Link
              key={name}
              title={name}
              aria-label={name}
              data-pages={items.join("|")}
              to={slug(items[0])}
              className={name === workspace ? "active" : ""}
            >
              <I />
              <span>{name}</span>
            </Link>
          );
        })}
      </aside>
      <main>
        <header>
          <button
            aria-label="Toggle sidebar"
            className="plain"
            onClick={() => collapse(!mini)}
          >
            <PanelLeft />
          </button>
          <b>{lab.name || "Computer Lab 01"}</b>
          <span className="divider" />
          <div className="switch">
            {["real", "sim", "hybrid"].map((m, i) => (
              <button
                className={mode === m ? "on " + m : ""}
                key={m}
                onClick={() => switchMode(m)}
              >
                {i === 1 && <FlaskConical />}
                {["Real", "Simulation", "Hybrid"][i]}
              </button>
            ))}
          </div>
          <div className="grow" />
          <span className="clock">{time(lab.now)}</span>
          <button
            className="plain"
            title={tickets.length ? "Open student requests" : "Notifications"}
            onClick={() =>
              go(tickets.length ? "Student Assistance" : "Activity History")
            }
          >
            <Bell />
            {tickets.length > 0 && <span>{tickets.length}</span>}
          </button>
          <button className="plain" onClick={() => go("Settings")}>
            <strong className="avatar">FC</strong>
            <span>Faculty</span>
          </button>
        </header>
        <article>
          {pages.length > 1 && (
            <nav className="context-nav" aria-label={workspace}>
              {pages.map((t) => (
                <Link
                  key={t}
                  aria-current={page === t ? "page" : undefined}
                  to={slug(t)}
                >
                  {t}
                </Link>
              ))}
            </nav>
          )}
          {mode === "hybrid" && (
            <div className="warn">
              Hybrid map · Only real computers count toward decisions, reports
              and actions. Switch to Simulation to manage virtual seats.
            </div>
          )}
          <div className="heading">
            <div>
              <div className="eyebrow">
                <i className={live ? "dot" : "dot off"} />
                {live ? "Live updates" : "Reconnecting"} <span> / </span>{" "}
                {source === "sim" ? "Virtual laboratory" : "Real laboratory"}
              </div>
              <h1>{page}</h1>
            </div>
            {map ? (
              <div className="row">
                <button onClick={() => go("Practical Validation")}>
                  <Layers />
                  {lab.titles[lab.practical]} <ChevronRight />
                </button>
                <button
                  className="primary"
                  disabled={!seats.length}
                  onClick={async () => {
                    if (await act("check")) go("Practical Validation");
                  }}
                >
                  <Play />
                  RUN COMPLETE LAB CHECK
                </button>
              </div>
            ) : (
              <Icon className="heroicon" />
            )}
          </div>
          {map ? (
            <>
              <div className="stats">
                {cards.map((c) => (
                  <button
                    key={c.label}
                    onClick={() => status(c.key)}
                    className={
                      filter === c.key && filter !== "All" ? "chosen" : ""
                    }
                  >
                    <span className={"square " + c.color}>
                      <c.icon />
                    </span>
                    <div>
                      <b>{c.n}</b>
                      <small>{c.label}</small>
                    </div>
                  </button>
                ))}
              </div>
              <div className={page === dash ? "columns" : ""}>
                <div>
                  <section>
                    <div className="row">
                      <h2>Computer map</h2>
                      <span className="grow" />
                      <div className="search">
                        <Search />
                        <input
                          placeholder="Find a computer"
                          value={search}
                          onChange={(e) => query(e.target.value)}
                        />
                      </div>
                      <select
                        aria-label="Filter"
                        value={filter}
                        onChange={(e) => status(e.target.value)}
                      >
                        {[
                          "All",
                          "Ready",
                          "Failed",
                          "Unknown",
                          "Online",
                          "Help",
                          "Submitted",
                        ].map((f) => (
                          <option key={f}>{f}</option>
                        ))}
                      </select>
                    </div>
                    <div className="legend">
                      {["Ready", "Failed", "Unknown", "Coding error"].map(
                        (t) => (
                          <span key={t}>
                            <i className={"dot " + t} />
                            {t}
                          </span>
                        ),
                      )}
                    </div>
                    <div className="map">
                      {shown.map((s) => (
                        <button
                          className={"pc " + s.status}
                          key={s.id}
                          onClick={() => open(s.id)}
                        >
                          <div>
                            <Monitor />
                            <b>{s.id}</b>
                            <small>
                              {s.id.startsWith("SIM") ? "SIM" : "REAL"}
                            </small>
                          </div>
                          <span>{s.alias || "Unassigned"}</span>
                          {s.busy && <small>{s.busy}</small>}
                          {s.labRun && (
                            <small>
                              {s.labRun.source} · {s.labRun.status}
                            </small>
                          )}
                          <div>
                            <Badge value={s.status} />
                            {hasErrors(s) && (
                              <em
                                title={s.run.error || "Review coding reports"}
                              >
                                Review
                              </em>
                            )}
                            {s.help && s.help !== "Resolved" && <Hand />}
                          </div>
                          <small>
                            {s.online
                              ? "CPU " +
                                s.metrics.cpu +
                                "% · RAM " +
                                s.metrics.ram +
                                "%"
                              : "No current report"}
                          </small>
                        </button>
                      ))}
                    </div>
                    {!shown.length && (
                      <div className="empty">
                        {seats.length ? (
                          "No matching computers."
                        ) : (
                          <button onClick={() => go("Device Registration")}>
                            Register a computer <ArrowRight />
                          </button>
                        )}
                      </div>
                    )}
                  </section>
                  {page === "Computer Monitoring" &&
                    shown.map((s) => (
                      <section key={s.id}>
                        <h2>{s.id} · CPU and RAM (%)</h2>
                        <p>{s.warnings.join(" · ")}</p>
                        <Trend seat={s} />
                        {s.id.startsWith("PC-") && (
                          <>
                            <DeviceLive seat={s} />
                            <div className="row">
                              <button onClick={() => open(s.id)}>
                                Manage software
                              </button>
                              <button
                                disabled={!s.online}
                                onClick={() => act("check", { ids: [s.id] })}
                              >
                                Run practical check
                              </button>
                            </div>
                          </>
                        )}
                      </section>
                    ))}
                </div>
                {page === dash && (
                  <div>
                    <section>
                      <h2>Practical readiness</h2>
                      <div className="capacity">
                        <strong>
                          {lab.passed}
                          <small> / {seats.length}</small>
                        </strong>
                        <Badge value={lab.decision} />
                      </div>
                      <div className="bar">
                        <i
                          style={{
                            width:
                              (100 * lab.passed) / (seats.length || 1) + "%",
                          }}
                        />
                        <i
                          style={{
                            width:
                              (100 *
                                (seats.length - lab.passed - lab.unknown)) /
                                (seats.length || 1) +
                              "%",
                          }}
                        />
                      </div>
                      <p>
                        {lab.required} students · {lab.maximum} possible seats
                      </p>
                      <button
                        className="text"
                        onClick={() => go("Repair Planner")}
                      >
                        View repair plan <ArrowRight />
                      </button>
                    </section>
                    <section>
                      <div className="row">
                        <h2>Active incidents</h2>
                        <b className="count">
                          {Object.keys(lab.groups).length}
                        </b>
                      </div>
                      {Object.entries(lab.groups).map(([k, v]) => (
                        <button
                          className="issue"
                          onClick={() => go("Common Incidents")}
                          key={k}
                        >
                          <span className="square rose">
                            <TriangleAlert />
                          </span>
                          <div>
                            {k} unavailable
                            <small>{v.length} affected computers</small>
                          </div>
                          <ChevronRight />
                        </button>
                      ))}
                      {!Object.keys(lab.groups).length && (
                        <p>No confirmed system failures.</p>
                      )}
                      <button
                        className="issue"
                        onClick={() => go("Coding Errors")}
                      >
                        <span className="square amber">
                          <Activity />
                        </span>
                        <div>
                          Coding errors
                          <small>
                            {seats.filter(hasErrors).length} student reports
                          </small>
                        </div>
                        <ChevronRight />
                      </button>
                      <button
                        className="issue"
                        onClick={() => go("Student Assistance")}
                      >
                        <span className="square blue">
                          <Hand />
                        </span>
                        <div>
                          Assistance queue
                          <small>{tickets.length} open requests</small>
                        </div>
                        <ChevronRight />
                      </button>
                    </section>
                    <section>
                      <h2>Recent activity</h2>
                      {lab.events.slice(0, 4).map((e, i) => (
                        <p key={i}>
                          {time(e.time)} · {e.pc} {e.action}
                        </p>
                      ))}
                      <button
                        className="text"
                        onClick={() => go("Activity History")}
                      >
                        View timeline <ArrowRight />
                      </button>
                    </section>
                  </div>
                )}
              </div>
            </>
          ) : page === "All Tools" ? (
            <>
              <section>
                <input
                  type="search"
                  placeholder="Find a tool"
                  value={search}
                  onChange={(e) => query(e.target.value)}
                />
              </section>
              <div className="tools">
                {tools
                  .filter(
                    ([name, , desc]) =>
                      name !== page &&
                      (name + " " + desc)
                        .toLowerCase()
                        .includes(search.toLowerCase()),
                  )
                  .map(([t, I, d]) => (
                    <button key={t} onClick={() => go(t)}>
                      <span className="square blue">
                        <I />
                      </span>
                      <b>{t}</b>
                      <small>{d}</small>
                    </button>
                  ))}
              </div>
            </>
          ) : (
            <Pages
              key={page + mode + (route.state?.pc || "")}
              page={page}
              {...ctx}
            />
          )}
        </article>
      </main>
      {selected && (
        <Drawer
          s={selected}
          ctx={
            selected.id.startsWith("SIM") && other
              ? { ...ctx, lab: other }
              : ctx
          }
        />
      )}
      {toast && (
        <button className="toast" onClick={() => say("")}>
          {toast} ×
        </button>
      )}
    </div>
  );
}
function Trend({ seat }: { seat: Seat }) {
  return (
    <div style={{ height: 120 }}>
      <ResponsiveContainer>
        <LineChart data={seat.history}>
          <Tooltip />
          <Line dataKey="cpu" stroke="#3269ed" />
          <Line dataKey="ram" stroke="#00a989" />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
function Drawer({ s, ctx: { lab, open, act, go } }: { s: Seat; ctx: Context }) {
  const check = s.checks[lab.practical];
  return (
    <div className="overlay" onClick={() => open("")}>
      <div className="drawer" onClick={(e) => e.stopPropagation()}>
        <div className="row">
          <h1>{s.id}</h1>
          <Badge value={lab.mode === "sim" ? "Simulation" : "Real"} />
          <span className="grow" />
          <button onClick={() => open("")}>
            <X />
          </button>
        </div>
        <p>
          {s.alias || "Unassigned"} · {s.online ? "Connected" : "Unavailable"} ·
          Last heartbeat {time(s.seen)}
        </p>
        <h2>
          {lab.titles[lab.practical]} <Badge value={s.status} />
        </h2>
        <p>
          {s.cause} ·{" "}
          {s.run.error ||
            (s.labRun?.status === "Failed"
              ? "External run failed"
              : "No exercise error")}
        </p>
        {check && (
          <>
            <p>
              {check.ms} ms · {check.stages.length} stages ·{" "}
              {["PASS", "FAIL", "SKIPPED"]
                .map(
                  (st) =>
                    check.stages.filter((x: Row) => x.state === st).length +
                    " " +
                    st,
                )
                .join(" / ")}
            </p>
            {check.stages.map((t: Row) => (
              <div className="item" key={t.name}>
                <Badge value={t.state} /> <b>{t.name}</b>
                <small>{t.evidence}</small>
              </div>
            ))}
          </>
        )}
        {!s.disabled &&
          !(localStorage.mode === "hybrid" && lab.mode === "sim") && (
            <button onClick={() => act("check", { ids: [s.id] })}>
              Revalidate
            </button>
          )}
        <h3>CPU (blue) · RAM (green)</h3>
        <Trend seat={s} />
        <p>
          {s.metrics.free} GB free · {s.metrics.available ?? "—"} GB available
          RAM · Disk {s.metrics.disk ?? "—"}% · Uptime {s.metrics.uptime ?? "—"}{" "}
          s
        </p>
        <p className="red">{s.warnings.join(" · ")}</p>
        {lab.mode === "real" ? (
          <>
            <DeviceLive seat={s} />
            {s.labRun && (
              <RunReview key={s.id + s.labRun.time} seat={s} go={go} />
            )}
            <Inventory s={s} lab={lab} act={act} />
          </>
        ) : (
          <>
            <h3>Environment</h3>
            {Object.entries(s.caps).map(([k, v]) => (
              <p key={k}>
                {k} · {v}
              </p>
            ))}
          </>
        )}
        <p>
          Files · {s.delivery || "No deliveries"}
          <br />
          Checkpoint · {time(s.checkpoint?.time)}
          <br />
          Help · {s.help || "None"}
        </p>
        <h3>History</h3>
        {lab.events
          .filter((e) => e.pc.split(", ").includes(s.id))
          .slice(0, 15)
          .map((e, i) => (
            <p key={i}>
              {time(e.time)} · {e.action} {e.detail}
            </p>
          ))}
      </div>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(
  <HashRouter>
    <App />
  </HashRouter>,
);
