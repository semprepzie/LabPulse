import { useState } from "react";
import type { Context } from "./index";
import type { Seat } from "./shared";

export function eligible(seat: Seat, name: string) {
  if (
    seat.caps.Client !== "Windows" ||
    !seat.online ||
    seat.disabled ||
    seat.busy ||
    seat.caps.WinGet !== "Installed"
  )
    return "";
  if (seat.caps["update." + name]) return "Update";
  return seat.caps[name] === "Missing" ? "Install" : "";
}

function matches(s: Seat, name: string, action: string, id: string) {
  if (action !== "Uninstall") return eligible(s, name) === action;
  return (
    !!id &&
    s.online &&
    !s.disabled &&
    !s.busy &&
    s.caps.Client === "Windows" &&
    s.caps.WinGet === "Installed" &&
    s.caps["managed." + name] === id
  );
}

export function requestApp(
  ctx: Pick<Context, "lab" | "act">,
  name: string,
  seats: Seat[],
  action: string,
  automatic = false,
) {
  const ids = seats
    .filter((s) => !automatic || s.autoSetup)
    .filter((s) => matches(s, name, action, ctx.lab.windowsApps[name]))
    .map((s) => s.id);
  const id = ctx.lab.windowsApps[name];
  if (
    ids.length &&
    id &&
    confirm(
      action +
        " " +
        id +
        " on " +
        ids.join(", ") +
        (automatic
          ? " using approved WinGet defaults? Windows can still require administrator permission."
          : "? Each laptop must approve the request. The Windows installer may require administrator approval."),
    )
  )
    return ctx.act(
      action === "Uninstall"
        ? "app_remove"
        : action === "Update"
          ? "app_update"
          : "app_install",
      {
        value: name,
        ids,
        confirmed: true,
        automatic,
      },
    );
}

export function WindowsApps({ ctx, chosen }: { ctx: Context; chosen: Seat[] }) {
  const [name, setName] = useState("VS Code");
  const [automatic, auto] = useState(false);
  const pcs = chosen.filter((s) => s.caps.Client === "Windows");
  const available = pcs.filter((s) => s.online && !s.busy && !s.disabled);
  return (
    <section>
      <h2>Windows applications</h2>
      <p>
        Use automatic setup after a supervisor enables it on the selected
        laptops in Lab setup. WinGet uses the installer defaults. If an app
        requires interaction, retry with automatic setup off. Removal always
        requires local confirmation for a LabPulse installation.
      </p>
      <div className="row">
        <select
          aria-label="Windows application"
          value={name}
          onChange={(e) => setName(e.target.value)}
        >
          {Object.keys(ctx.lab.windowsApps || {}).map((key) => (
            <option key={key}>{key}</option>
          ))}
        </select>
        <small>{ctx.lab.windowsApps?.[name]}</small>
        <button
          disabled={!available.length}
          onClick={() => ctx.act("scan", { ids: available.map((s) => s.id) })}
        >
          Check for updates
        </button>
      </div>
      <label className="setup-mode">
        <input
          type="checkbox"
          checked={automatic}
          onChange={(e) => auto(e.target.checked)}
        />
        Automatic setup · {available.filter((s) => s.autoSetup).length} approved
      </label>
      {automatic && (
        <p>
          Only approved PCs are included in automatic install and update
          requests. Other PCs are skipped.
        </p>
      )}
      {!pcs.length && (
        <p>Select a laptop running LabPulse Student for Windows.</p>
      )}
      {pcs.map((s) => (
        <div key={s.id} className="inventory-line">
          <button onClick={() => ctx.open(s.id)}>{s.id}</button>
          <span>
            {s.caps[name] || "Unknown"}{" "}
            {s.caps["update." + name] && " → " + s.caps["update." + name]}
          </span>
          <small>
            {s.online &&
              (s.autoSetup ? "Automatic enabled · " : "Local confirmation · ")}
            {!s.online
              ? "Offline"
              : s.busy ||
                (s.caps.WinGet !== "Installed"
                  ? "WinGet unavailable"
                  : eligible(s, name) ||
                    (s.caps.Updates === "Checked via WinGet"
                      ? "No matching update reported"
                      : "Updates unknown"))}
          </small>
        </div>
      ))}
      <div className="row">
        {["Install", "Update", "Uninstall"].map((action) => {
          const unattended = automatic && action !== "Uninstall";
          const count = pcs
            .filter((s) => !unattended || s.autoSetup)
            .filter((s) =>
              matches(s, name, action, ctx.lab.windowsApps[name]),
            ).length;
          return (
            <button
              key={action}
              disabled={!count}
              onClick={() => requestApp(ctx, name, pcs, action, unattended)}
            >
              {action} on {count} eligible
            </button>
          );
        })}
      </div>
    </section>
  );
}

export function SendFolder({ ctx, chosen }: { ctx: Context; chosen: Seat[] }) {
  const [files, select] = useState<File[]>([]);
  const [error, msg] = useState("");
  const [busy, setBusy] = useState(false);
  const size = files.reduce((n, f) => n + f.size, 0);
  const path = (f: File) => f.webkitRelativePath || f.name;
  const ready = chosen.filter(
    (s) => s.online && !s.disabled && s.caps.Folders === "1",
  );
  const invalid =
    files.length > 50 ||
    size > 512000 ||
    files.some((f) => !/[.](csv|json|txt|pdf)$/.test(path(f)));
  async function send() {
    if (
      !confirm(
        "Send " +
          files.length +
          " files to " +
          ready.map((s) => s.id).join(", ") +
          "?",
      )
    )
      return;
    setBusy(true);
    try {
      const items = await Promise.all(
        files.map(async (f) => {
          const bytes = new Uint8Array(await f.arrayBuffer());
          let data = "";
          for (let i = 0; i < bytes.length; i += 8192)
            data += String.fromCharCode(...bytes.subarray(i, i + 8192));
          return { name: path(f), content: btoa(data) };
        }),
      );
      const ok = await ctx.act("bundle", {
        files: items,
        ids: ready.map((s) => s.id),
        confirmed: true,
      });
      msg(
        ok
          ? "Delivery queued. Check job history for receipts."
          : "Delivery failed. Check file names and selection.",
      );
    } catch {
      msg("Could not read selected files.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <section>
      <h2>Share files or a folder</h2>
      <p>
        Up to 50 TXT, CSV, PDF or JSON files, 500 KiB combined. Use simple names
        with letters, numbers, spaces, underscores or hyphens. Each laptop gets
        a new folder in its selected destination (default .labpulse).
      </p>
      <div className="row">
        {["Files", "Folder"].map((k) => (
          <label key={k}>
            {k}{" "}
            <input
              type="file"
              multiple
              aria-label={k}
              {...(k === "Folder" ? { webkitdirectory: "" } : {})}
              onChange={(e) => {
                select(Array.from(e.target.files || []));
                msg("");
                e.target.value = "";
              }}
            />
          </label>
        ))}
      </div>
      {files.length > 0 && (
        <details>
          <summary>
            {files.length} files · {Math.ceil(size / 1024)} KiB
          </summary>
          {files.slice(0, 50).map((f) => (
            <p key={path(f)}>{path(f)}</p>
          ))}
        </details>
      )}
      {invalid && (
        <p className="red">
          Unsupported file type or size. Choose a smaller set of supported
          documents.
        </p>
      )}
      <p>
        {ready.length} of {chosen.length} selected laptops can receive folders.
        Offline and older clients are excluded.
      </p>
      <button
        disabled={busy || !ready.length || !files.length || invalid}
        onClick={send}
      >
        Send to eligible laptops
      </button>
      <p>{error}</p>
    </section>
  );
}
