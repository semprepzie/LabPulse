import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import CodeMirror from "@uiw/react-codemirror";
import { python } from "@codemirror/lang-python";
import { Play, Save, Send, Hand, Eye } from "lucide-react";
import { Brand, api, Row, Badge, time } from "./shared";
const extensions = [python()];
function Student() {
  const [info, set] = useState<Row>({}),
    [code, edit] = useState(""),
    [runs, history] = useState<Row[]>([]),
    [notice, msg] = useState(""),
    [sharing, share] = useState(0),
    [backup, saved] = useState(0);
  const p = info.practical;
  useEffect(() => {
    async function load() {
      try {
        set(await api("/local"));
      } catch {
        set({ message: "Start the local agent to reconnect." });
      }
    }
    load();
    const id = setInterval(load, 1500);
    return () => clearInterval(id);
  }, []);
  useEffect(() => {
    if (p) {
      edit(localStorage.getItem(info.id + info.session + p) ?? info.starter);
      history([]);
      saved(0);
      share((info.sharing || 0) * 1000);
    }
  }, [p, info.session]);
  async function send(kind: string, text = code) {
    try {
      const r = await api("/local", {
        kind,
        text,
        practical: p,
        session: info.session,
      });
      msg(r.message);
      if (r.run) history([{ ...r.run, time: Date.now() / 1000 }, ...runs]);
      if (kind === "checkpoint") saved(Date.now() / 1000);
      if (kind === "share") share(Date.now() + 60000);
      if (kind === "stop") share(0);
    } catch (e) {
      msg((e as Error).message);
    }
  }
  function change(s: string) {
    edit(s);
    localStorage.setItem(info.id + info.session + p, s);
  }
  return (
    <div className="student">
      <header>
        <Brand />
        <strong>Student workspace · {info.id}</strong>
        <Badge value={info.online ? "Connected" : "Offline"} />
      </header>
      {!info.online && <div className="warn">{info.message}</div>}
      {p && (
        <>
          <h1>
            {info.titles[p]} <small>{info.alias}</small>
          </h1>
          {info.notice && <p className="banner">Faculty · {info.notice}</p>}
          {info.restore && (
            <section>
              Restore a verified copy for {info.restore} into a new folder?{" "}
              <button onClick={() => send("accept")}>Accept</button>
              <button onClick={() => send("decline")}>Decline</button>
            </section>
          )}
          {info.recovered && (
            <section>
              <h3>Recovered checkpoint</h3>
              <pre>{info.recovered}</pre>
              <button
                onClick={() => {
                  if (
                    confirm("Replace current editor text with recovered copy?")
                  )
                    change(info.recovered);
                }}
              >
                Load recovered copy
              </button>
            </section>
          )}
          <div className="columns">
            <section>
              <h2>Marks total · restricted Python exercise</h2>
              <p>
                Use the marks in marks.csv (12, 18, 20) and print their total.
                Expected output: 50. Use numeric lists, indexing, arithmetic,
                sum, len and print. The reference check for {info.titles[p]}{" "}
                runs separately.
              </p>
              <CodeMirror
                height="260px"
                value={code}
                extensions={extensions}
                onChange={change}
              />
              <div className="row">
                <button className="primary" onClick={() => send("run")}>
                  <Play />
                  Run
                </button>
                <button onClick={() => send("checkpoint")}>
                  <Save />
                  Save checkpoint
                </button>
                <button onClick={() => send("submit")}>
                  <Send />
                  Submit practical
                </button>
              </div>
              <p>
                Last backup this visit · {time(backup)} ·{" "}
                {info.submission || "Not submitted"}
              </p>
              <button
                onClick={() => send(sharing > Date.now() ? "stop" : "share")}
              >
                <Eye />
                {sharing > Date.now()
                  ? "Sharing snapshot • Stop sharing"
                  : "Share editor snapshot for 60s"}
              </button>
            </section>
            <div>
              <section>
                <h2>Assistance</h2>
                <p>
                  {info.help || "No requests"} {info.reply}
                </p>
                <button
                  onClick={() => {
                    const s = prompt("What do you need help with?");
                    if (s) send("help", s);
                  }}
                >
                  <Hand />
                  Request assistance
                </button>
              </section>
              <section>
                <h2>Run history</h2>
                {!runs.length && <p>Run the exercise to see output.</p>}
                {runs.map((r) => (
                  <div className="item" key={r.time}>
                    <strong>
                      {time(r.time)} · {r.ms} ms
                    </strong>
                    <pre>{r.output}</pre>
                    <b className={r.error ? "red" : "green"}>
                      {r.error
                        ? r.error +
                          " " +
                          r.message +
                          " · line " +
                          (r.line ?? "—")
                        : "Passed · 1/1"}
                    </b>
                  </div>
                ))}
              </section>
            </div>
          </div>
        </>
      )}
      {notice && (
        <button className="toast" onClick={() => msg("")}>
          {notice} ×
        </button>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<Student />);
