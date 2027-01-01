// Exercise panel.js with synthetic Chrome tabs and a real local test bridge.
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { setTimeout: wait } = require("node:timers/promises");
const nodes = {};
let tabs = [
  { url: "https://docs.python.org/3/private", title: "private" },
  { url: "https://personal.invalid", title: "unrelated" },
];
const event = () => ({
  addListener(fn) {
    this.change = fn;
  },
});
global.window = { addEventListener() {} };
global.document = {
  querySelector: (key) =>
    (nodes[key] = {
      replaceChildren(...children) {
        this.labels = children.map((c) => c.textContent);
      },
    }),
  createElement: () => ({}),
};
global.location = { href: "chrome-extension://fake/panel.html?window=7" };
global.chrome = {
  windows: { onRemoved: event() },
  tabs: {
    query: async (q) => {
      assert.deepEqual(q, { windowId: 7 });
      return tabs;
    },
    onUpdated: event(),
    onCreated: event(),
    onRemoved: event(),
    onMoved: event(),
    onAttached: event(),
    onDetached: event(),
  },
};
global.setInterval = () => {};
const original = global.fetch;
const requests = [];
global.fetch = async (url, options) => {
  requests.push(JSON.parse(options.body));
  options.headers.Origin =
    "chrome-extension://aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
  return original(url, options);
};
require("./panel");
(async () => {
  await wait(30);
  assert.deepEqual(nodes["#sites"].labels, ["Python Docs", "Other tab"]);
  assert.equal(requests.length, 0);
  nodes["#key"].value = readFileSync(process.argv[2], "utf8").trim();
  nodes["#share"].onclick();
  await wait(550);
  assert.match(nodes["#state"].textContent, /Sharing/);
  tabs = [{ url: "https://developer.mozilla.org/private", title: "Private" }];
  chrome.tabs.onUpdated.change();
  await wait(Number(process.env.PANEL_WAIT) || 500);
  nodes["#stop"].onclick();
  await wait(100);
  assert.deepEqual(requests, [["Python Docs", "Other tab"], ["MDN"], null]);
  console.log("Preview, labels, update and stop passed");
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
