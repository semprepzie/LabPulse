import { eligible, requestApp } from "./windows";
import { useState, useEffect } from "react";
import {
  ArrowDownToLine,
  ArrowUpFromLine,
  Boxes,
  HardDrive,
  RefreshCw,
  Wrench,
  Activity,
} from "lucide-react";
import { Lab, Seat, Row, time, Badge, api } from "./shared";
import type { Context } from "./index";

const fixes: Record<string, string> = {
  "Node.js": "node",
  npm: "node",
  java: "jdk",
  javac: "jdk",
  "C compiler": "zig",
  "C++ compiler": "zig",
};
export function fixFor(lab: Lab, k: string) {
  return fixes[k] || (lab.packages[k] ? k : null);
}
export function nameOf(lab: Lab, k: string) {
  return lab.toolLabels?.[k] || k;
}
export function promptInstall(
  ctx: Pick<Context, "lab" | "act">,
  ids: string[],
  k: string,
  force = false,
) {
  const { lab, act } = ctx;
  const version = lab.tools?.[k] || lab.packages[k];
  const bundle = lab.tools?.[k]
    ? "Download and replace the managed tool bundle"
    : "Install the pinned Python package" +
      (k === "pandas" ? " and NumPy" : "");
  if (
    confirm(
      (force ? "Reapply" : "Install or update") +
        " " +
        nameOf(lab, k) +
        " " +
        version +
        " on " +
        ids.join(", ") +
        "?\n\n" +
        bundle +
        " in each consenting laptop’s LabPulse folder. This can replace a newer managed version. The active practical will run again.",
    )
  ) {
    return act(force ? "reinstall" : "install", {
      ids,
      value: k,
      confirmed: true,
    });
  }
}

export function hasErrors(s: Seat) {
  return Boolean(
    s.run?.error ||
    ["Failed", "Review"].includes(s.labRun?.status) ||
    s.editor?.some((t: Row) => t.errors > 0),
  );
}
const hints: Record<string, string> = {
  "Missing dependency": "Check the selected interpreter and required packages.",
  "Unknown name": "Check the spelling and where this name is defined.",
  "Type mismatch": "Compare the expected type with the supplied value.",
  "Syntax error": "Check brackets, punctuation and indentation near this line.",
  "Undefined reference": "Check the linked library and symbol name.",
  "Editor error": "Review the Problems panel with the student.",
};
export function EditorActivity({
  seat: s,
  errorsOnly = false,
}: {
  seat: Seat;
  errorsOnly?: boolean;
}) {
  if (!s.editor) return null;
  const tabs = s.editor.filter((t: Row) => !errorsOnly || t.errors);
  if (errorsOnly && !tabs.length) return null;
  return (
    <div className="code-tabs">
      <b>
        {errorsOnly
          ? "VS Code problems"
          : "VS Code · " + tabs.length + " open lab files"}
      </b>
      {tabs.map((t: Row, i: number) => (
        <div className="code-tab" key={i}>
          <strong>
            {t.active ? "● " : ""}
            {t.name}
          </strong>
          {t.errors ? (
            <>
              <span className="red">
                {t.issue} · line {t.line} · {t.errors} total
              </span>
              <small>{hints[t.issue]}</small>
            </>
          ) : (
            <small>No reported errors</small>
          )}
        </div>
      ))}
    </div>
  );
}
export function DeviceLive({ seat: s }: { seat: Seat }) {
  const m = s.metrics;
  if (!s.online) return <p>Waiting for a fresh heartbeat.</p>;
  if (s.allows_install == null)
    return <p>Legacy agent · update the student kit for desktop monitoring.</p>;
  return (
    <div className="device-live">
      <div className="flow-stats">
        <span>
          <HardDrive />
          {m.free} GB free
        </span>
        <span>
          <ArrowDownToLine />
          {m.rx} kB/s
        </span>
        <span>
          <ArrowUpFromLine />
          {m.tx} kB/s
        </span>
      </div>
      <p>
        {s.caps.OS} · {m.cores} logical cores · {m.memory} GB RAM ·{" "}
        {s.caps.Client === "Windows"
          ? s.autoSetup
            ? "Windows · automatic setup approved"
            : "Windows · approval per install"
          : s.allows_install
            ? "Installs enabled"
            : "Installs disabled locally"}
      </p>
      <div className="row">
        <Activity />
        <b>Running lab apps</b>
        <Badge value={s.apps ? "Shared" : "Sharing off"} />
      </div>
      {s.apps && (
        <div className="row app-list">
          {s.apps.length ? (
            s.apps.map((app: Row) => (
              <span key={app.name}>
                {app.name} ·{" "}
                {[
                  "VS Code",
                  "Notepad++",
                  "Sublime Text",
                  "Vim",
                  "Neovim",
                  "Cursor",
                  "VSCodium",
                  "Obsidian",
                ].includes(app.name)
                  ? "Code editor"
                  : [
                        "PyCharm",
                        "Visual Studio",
                        "Eclipse",
                        "IntelliJ IDEA",
                        "Android Studio",
                      ].includes(app.name)
                    ? "IDE"
                    : ["Slack", "Discord", "Teams"].includes(app.name)
                      ? "Messaging"
                      : "Development tool"}{" "}
                · {app.instances}× · {app.mb} MB
                {s.caps[app.name] && s.caps[app.name] !== "Missing" && (
                  <> · {s.caps[app.name]}</>
                )}
                {s.caps["update." + app.name] && (
                  <strong> · Update {s.caps["update." + app.name]}</strong>
                )}
              </span>
            ))
          ) : (
            <small>No supported apps detected</small>
          )}
        </div>
      )}
      <EditorActivity seat={s} />
      {s.browser && (
        <details open>
          <summary>Shared browser window · {s.browser.length} tabs</summary>
          <div className="row app-list">
            {s.browser.map((label: string, i: number) => (
              <span key={i}>
                {i + 1}. {label}
              </span>
            ))}
          </div>
        </details>
      )}
      {s.environment && (
        <details>
          <summary>Environment checks</summary>
          <p>Optional variables can be missing on a working computer.</p>
          {Object.entries(s.environment).map(([key, value]) => (
            <div className="row" key={key}>
              <strong>{key}</strong>
              <Badge value={String(value)} />
            </div>
          ))}
        </details>
      )}
      {s.labRun && (
        <p className="run-summary">
          <Badge value={s.labRun.status} /> {s.labRun.source} ·{" "}
          {s.labRun.name || "Question"} ·{" "}
          {s.labRun.category && s.labRun.category + " · "}
          {time(s.labRun.time)}
        </p>
      )}
      {s.busy && <p className="banner">Running · {s.busy}</p>}
    </div>
  );
}

export function Inventory({
  s,
  lab,
  act,
}: { s: Seat } & Pick<Context, "lab" | "act">) {
  const [all, expand] = useState(false);
  const [filter, search] = useState("");
  const required = lab.needs[lab.practical];
  const keys = Array.from(
    new Set([
      ...required,
      ...(s.caps.Client === "Windows" ? [] : Object.keys(lab.packages)),
      ...Object.keys(s.caps),
    ]),
  ).filter(
    (k) =>
      !["OS", "arch", "Folders", "Client"].includes(k) &&
      !k.startsWith("managed.") &&
      !k.startsWith("update.") &&
      !lab.tools?.[k],
  );
  const current = s.online && !s.disabled && s.allows_install != null;
  return (
    <div className="inventory">
      <div className="row">
        <h3>Software inventory</h3>
        <button
          disabled={!current}
          onClick={() => act("scan", { ids: [s.id] })}
        >
          <RefreshCw />
          Rescan
        </button>
      </div>
      <small>
        {s.scanned
          ? "Last scan " + time(s.scanned)
          : "Waiting for software scan"}{" "}
        · {lab.titles[lab.practical]}
      </small>
      {all && (
        <input
          type="search"
          aria-label="Search software inventory"
          placeholder="Find a tool or version"
          value={filter}
          onChange={(e) => search(e.target.value)}
        />
      )}
      {keys
        .filter((k) =>
          all
            ? (k + " " + (s.caps[k] || ""))
                .toLowerCase()
                .includes(filter.toLowerCase())
            : required.includes(k),
        )
        .map((k) => {
          const tool = s.caps.Client === "Windows" ? null : fixFor(lab, k);
          const action = eligible(s, k);
          const present =
            s.caps[k] ||
            (s.scanned && s.caps.Client !== "Windows" ? "Missing" : "Unknown");
          const issue =
            ["Check failed", "Missing", "Mismatch"].includes(present) ||
            (lab.packages[k] && present !== lab.packages[k]);
          return (
            <div className="inventory-line" key={k}>
              <div>
                <strong>{k}</strong>
                {required.includes(k) && <small>Required</small>}
              </div>
              <div>
                <span className={issue ? "red" : ""}>{present}</span>
                {s.caps["update." + k] && (
                  <small>Available {s.caps["update." + k]}</small>
                )}
                {lab.packages[k] && <small>Target {lab.packages[k]}</small>}
                {tool && lab.tools?.[tool] && (
                  <small>
                    {s.caps[tool]
                      ? "Managed · " + s.caps[tool]
                      : "System check"}
                  </small>
                )}
              </div>
              {action ? (
                <button
                  onClick={() => requestApp({ lab, act }, k, [s], action)}
                >
                  {action}
                </button>
              ) : tool && current && s.allows_install ? (
                <button
                  title={nameOf(lab, tool)}
                  onClick={() =>
                    promptInstall(
                      { lab, act },
                      [s.id],
                      tool,
                      !issue && !!s.caps[tool],
                    )
                  }
                >
                  <Wrench />
                  {issue
                    ? "Repair"
                    : s.caps[tool]
                      ? "Reapply"
                      : "Install bundle"}
                </button>
              ) : (
                <small>
                  {issue
                    ? tool
                      ? "Enable installs locally"
                      : "Manual review"
                    : ""}
                </small>
              )}
            </div>
          );
        })}
      <button className="text" onClick={() => expand(!all)}>
        <Boxes />
        {all ? "Show required only" : "Show all " + keys.length + " checks"}
      </button>
    </div>
  );
}

export function Distribution({
  ctx,
  chosen,
}: {
  ctx: Context;
  chosen: Seat[];
}) {
  const { lab, act } = ctx;
  const [tool, set] = useState(Object.keys(lab.tools)[0]);
  const keys = [...Object.keys(lab.tools), ...Object.keys(lab.packages)];
  const enabled = chosen.filter((s) => s.online && s.allows_install && !s.busy);
  const ids = enabled.map((s) => s.id);
  const ready = chosen
    .filter((s) => s.online && s.allows_install != null)
    .map((s) => s.id);
  const version = lab.tools[tool] || lab.packages[tool];
  return (
    <section>
      <div className="row">
        <h2>Managed software</h2>
        <span className="grow" />
        <button
          disabled={!ready.length}
          onClick={() => act("scan", { ids: ready })}
        >
          <RefreshCw />
          Rescan selected
        </button>
      </div>
      <p>
        Choose a pinned version for the lab terminal. Existing system software
        stays in place. Each student controls installation permission on their
        laptop.
      </p>
      <div className="row">
        <select
          aria-label="Managed software"
          value={tool}
          onChange={(e) => set(e.target.value)}
        >
          {keys.map((k) => (
            <option key={k} value={k}>
              {nameOf(lab, k)} · {lab.tools[k] || lab.packages[k]}
            </option>
          ))}
        </select>
        <Badge value={ids.length + " eligible"} />
      </div>
      {chosen.map((s) => (
        <div key={s.id} className="inventory-line">
          <button onClick={() => ctx.open(s.id)}>{s.id}</button>
          <span>
            {s.caps[tool] || "Not installed in LabPulse"} → {version}
          </span>
          <small>
            {!s.online
              ? "Offline"
              : s.allows_install == null
                ? "Update agent"
                : s.busy
                  ? "Busy"
                  : s.allows_install
                    ? "Eligible"
                    : "Permission off"}
          </small>
        </div>
      ))}
      <div className="row">
        <button
          className="primary"
          disabled={!ids.length}
          onClick={() => promptInstall(ctx, ids, tool)}
        >
          <ArrowDownToLine />
          Install / update
        </button>
        <button
          disabled={!ids.length}
          onClick={() => promptInstall(ctx, ids, tool, true)}
        >
          <Wrench />
          Reapply
        </button>
        <button
          disabled={!ready.length}
          onClick={() => act("check", { ids: ready })}
        >
          Revalidate
        </button>
      </div>
      <p>
        Install and reapply target eligible laptops only. A successful reference
        check is reported separately from the download.
      </p>
    </section>
  );
}

export function RunReview({ seat, go }: { seat: Seat; go: Context["go"] }) {
  const [details, set] = useState<Row>();
  const [expired, expire] = useState(false);
  const report = seat.labRun;
  useEffect(() => {
    const timer = setTimeout(
      () => expire(true),
      Math.max(0, report.until * 1000 - Date.now()),
    );
    return () => clearTimeout(timer);
  }, [report.until]);
  if (expired) return <small>Shared report expired</small>;
  return (
    <div className="run-review">
      {report.shared && (
        <>
          <button
            onClick={async () => {
              if (details) {
                set(undefined);
                return;
              }
              try {
                const next = await api(
                  "/api/lab-run?pc=" + encodeURIComponent(seat.id),
                );
                if (next.time === report.time) set(next);
              } catch {
                expire(true);
              }
            }}
          >
            {details ? "Close report" : "Review shared report"}
          </button>
          {details && (
            <>
              {details.error && (
                <>
                  <h4>Message or error</h4>
                  <pre>{details.error}</pre>
                </>
              )}
              {details.code && (
                <>
                  <h4>Shared source</h4>
                  <pre>{details.code}</pre>
                </>
              )}
            </>
          )}
        </>
      )}
      {(report.shared || report.status === "Failed") && (
        <button onClick={() => go("Software Distribution", seat.id)}>
          Review software
        </button>
      )}
    </div>
  );
}
