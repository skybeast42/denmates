// Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
// How long an answer of 200,000 characters takes in a real browser, by the real clock (ticket 16).
// The page exercise runs on the browser's pretend clock, where a script takes no time at all, so it cannot measure
// this. Here a headless Chrome opens a copy of the page made by tests/page_stub.py, and this script asks it over the
// browser's own debugging line (on this computer only, a port the system picks) to put the answer into a Mate's
// chat and to say how long each step took.
//   python3 tests/page_stub.py server/static/index.html /tmp/t/de.html Deutsch off 4
//   node tests/time_markdown.js /tmp/t/de.html            a window of 1280 x 900
//   node tests/time_markdown.js /tmp/t/de.html 390 c      a phone's width, look C
// It prints one line: the page's code (md), the chat put into the page and laid out, the next frame drawn, the chat
// put together again while nothing changed (what happens every second while a Mate works), a scroll through the
// answer, and a keystroke in the field. Needs node 22 or newer (its own WebSocket) and google-chrome. No library.
const {spawn} = require("child_process"), fs = require("fs"), os = require("os"), path = require("path");
const file = process.argv[2], width = +process.argv[3] || 1280, look = process.argv[4] === "c" ? "c" : "d";
if (!file || !fs.existsSync(file)) { console.log("usage: node tests/time_markdown.js <a copy of the page made by tests/page_stub.py> [width] [c|d]"); process.exit(1); }
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "den-time-"));
const chrome = spawn("google-chrome", ["--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", "--remote-debugging-port=0", "--remote-debugging-address=127.0.0.1", "--user-data-dir=" + dir, "about:blank"], {stdio: ["ignore", "ignore", "pipe"]});
let over = false;
const stop = code => { over = true; try { chrome.kill(); } catch (e) {} setTimeout(() => { try { fs.rmSync(dir, {recursive: true, force: true}); } catch (e) {} process.exit(code); }, 300); };
setTimeout(() => { console.log("no answer from the browser after 120 seconds"); stop(1); }, 120000);

// what the page is asked to do, in the page
const IN_PAGE = async () => {
  const wait = ms => new Promise(r => setTimeout(r, ms)), frame = () => new Promise(r => requestAnimationFrame(() => setTimeout(r, 0)));
  for (let i = 0; i < 100 && !S; i++) await wait(50);
  const B = window.__box, mate = B.state.agents[0];
  let big = ""; while (big.length < 200000) big += B.md.a + "\n";
  big = big.slice(0, 200000);
  await showAgent(mate.name, "talk"); await frame();
  B.talk[mate.name] = [{id: "t1", q: B.md.q, a: big, from: null, re: null}]; mate.open = 0;
  const t0 = performance.now(); const html = md(big); const t1 = performance.now();
  MD.clear();
  const a0 = performance.now(); await loadTalk(true); const height = $("#msgs").scrollHeight; const a1 = performance.now();
  await frame(); const a2 = performance.now();
  const b0 = performance.now(); for (let i = 0; i < 10; i++) paintTalk(mate.name, false); const b1 = performance.now();
  const el = $("#msgs"); const c0 = performance.now();
  for (let y = 0; y < el.scrollHeight; y += Math.ceil(el.scrollHeight / 20)) { el.scrollTop = y; el.getBoundingClientRect(); await frame(); }
  const c1 = performance.now();
  const say = $("#say"); say.focus(); const d0 = performance.now(); say.value = "Danke"; say.dispatchEvent(new Event("input", {bubbles: true})); say.getBoundingClientRect(); await frame(); const d1 = performance.now();
  return {chars: big.length, page: html.length, elements: $("#msgs .md").querySelectorAll("*").length, height, md: t1 - t0, put: a1 - a0, drawn: a2 - a1, again: (b1 - b0) / 10, scroll: (c1 - c0) / 20, key: d1 - d0,
    sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth || el.scrollWidth > el.clientWidth, width: innerWidth, look: document.documentElement.dataset.look};
};

let buf = "";
chrome.stderr.on("data", async d => {
  buf += d; const m = buf.match(/DevTools listening on (ws:\/\/127\.0\.0\.1:\d+\/\S+)/);
  if (!m || chrome.asked) return;
  chrome.asked = true;
  const ws = new WebSocket(m[1]), waiting = new Map(); let id = 0, session = null, loaded = null;
  const call = (method, params) => new Promise((yes, no) => { waiting.set(++id, {yes, no}); ws.send(JSON.stringify(Object.assign({id, method, params: params || {}}, session ? {sessionId: session} : {}))); });
  ws.onmessage = ev => { const x = JSON.parse(ev.data);
    if (x.id && waiting.has(x.id)) { const w = waiting.get(x.id); waiting.delete(x.id); x.error ? w.no(new Error(x.error.message)) : w.yes(x.result); }
    else if (x.method === "Page.loadEventFired" && loaded) loaded(); };
  ws.onerror = () => { if (over) return; console.log("the browser's debugging line could not be opened"); stop(1); };
  ws.onopen = async () => {
    try {
      const {targetId} = await call("Target.createTarget", {url: "about:blank"});
      session = (await call("Target.attachToTarget", {targetId, flatten: true})).sessionId;
      await call("Emulation.setDeviceMetricsOverride", {width, height: width < 600 ? 844 : 900, deviceScaleFactor: 1, mobile: false});
      await call("Page.enable");
      const done = new Promise(r => { loaded = r; });
      await call("Page.navigate", {url: "file://" + path.resolve(file) + "?shot=1&ruhig=1&look=" + look});
      await done;
      const r = await call("Runtime.evaluate", {expression: "(" + IN_PAGE + ")()", awaitPromise: true, returnByValue: true});
      if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception ? r.exceptionDetails.exception.description : r.exceptionDetails.text);
      const v = r.result.value, ms = x => x.toFixed(x < 10 ? 1 : 0) + " ms";
      console.log(`${v.chars} characters at ${v.width} px, look ${v.look}: ${v.elements} elements, ${v.height} px high | the page's code ${ms(v.md)} | into the page and laid out ${ms(v.put)} | the next frame ${ms(v.drawn)} | ` +
        `put together again, nothing changed ${ms(v.again)} | a scroll step ${ms(v.scroll)} | a keystroke in the field ${ms(v.key)} | scrolls sideways: ${v.sideways ? "YES" : "no"}`);
      stop(v.sideways ? 1 : 0);
    } catch (e) { console.log("the measure stopped: " + e.message); stop(1); }
  };
});
chrome.on("exit", () => { if (!chrome.asked && !over) { console.log("google-chrome did not start"); stop(1); } });
