const labels = {
  "developer.mozilla.org": "MDN",
  "docs.python.org": "Python Docs",
  "learn.microsoft.com": "Microsoft Learn",
  "nodejs.org": "Node.js",
  "docs.oracle.com": "Java Docs",
  "go.dev": "Go Docs",
  "doc.rust-lang.org": "Rust Docs",
  "www.w3schools.com": "W3Schools",
  "code.visualstudio.com": "VS Code Docs",
  "stackoverflow.com": "Stack Overflow",
};
const windowId = Number(new URL(location.href).searchParams.get("window"));
const field = document.querySelector("#key"),
  share = document.querySelector("#share"),
  stopButton = document.querySelector("#stop"),
  state = document.querySelector("#state"),
  sites = document.querySelector("#sites");
let connection = null,
  timer,
  pending = false,
  busy = false;
async function transmit(session, items) {
  const res = await fetch("http://127.0.0.1:" + session.port + "/browser", {
    method: "POST",
    headers: {
      Authorization: "Bearer " + session.token,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(items),
    signal: AbortSignal.timeout(3000),
    redirect: "error",
    keepalive: true,
  });
  if (!res.ok) throw new Error();
}
function stop(label) {
  const previous = connection;
  connection = null;
  share.disabled = false;
  stopButton.disabled = true;
  field.disabled = false;
  state.textContent = label;
  if (previous) transmit(previous, null).catch(() => {});
}
async function refresh() {
  if (busy) {
    pending = true;
    return;
  }
  busy = true;
  try {
    const tabs = await chrome.tabs.query({ windowId });
    if (!tabs.length || tabs.some((t) => t.incognito)) {
      stop("Window unavailable");
      return;
    }
    const items = tabs.slice(0, 100).map((tab) => {
      try {
        const u = new URL(tab.url);
        if (u.protocol === "https:" && Object.hasOwn(labels, u.hostname))
          return labels[u.hostname];
      } catch {}
      return "Other tab";
    });
    sites.replaceChildren(
      ...items.map((label) => {
        const item = document.createElement("li");
        item.textContent = label;
        return item;
      }),
    );
    const session = connection;
    if (session) {
      await transmit(session, items);
      if (connection === session)
        state.textContent =
          "Sharing · " +
          items.length +
          " tabs" +
          (tabs.length > 100 ? " (first 100)" : "");
    }
  } catch {
    stop("Check your local key and LabPulse connection.");
  } finally {
    busy = false;
    if (pending) {
      pending = false;
      schedule();
    }
  }
}
function schedule() {
  clearTimeout(timer);
  timer = setTimeout(refresh, 120);
}
share.onclick = () => {
  const match = /^(\d{1,5})-([a-f0-9]{40})$/.exec(field.value.trim());
  if (!match) {
    state.textContent = "Copy the key from LabPulse Student.";
    return;
  }
  connection = { port: match[1], token: match[2] };
  field.value = "";
  field.disabled = true;
  share.disabled = true;
  stopButton.disabled = false;
  refresh();
};
stopButton.onclick = () => stop("Sharing stopped");
window.addEventListener("pagehide", () => stop("Sharing stopped"));
chrome.windows.onRemoved.addListener((id) => {
  if (id === windowId) window.close();
});
for (const event of [
  chrome.tabs.onCreated,
  chrome.tabs.onUpdated,
  chrome.tabs.onRemoved,
  chrome.tabs.onMoved,
  chrome.tabs.onAttached,
  chrome.tabs.onDetached,
])
  event.addListener(schedule);
setInterval(refresh, 4000);
refresh();
