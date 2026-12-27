// Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
// A tablet or a phone is turned: does the page follow, and is the field to write in on the screen without scrolling?
//   node tests/check_turned.js <scratch folder>      from apps/den; needs Chrome and Python; runs on the copies of tests/page_stub.py
// One page stays open while its screen changes its shape, as on a device: upright, on its side, back, with a keyboard that makes
// the page lower (browsers that shrink the page for it). The pictures lie in the scratch folder afterwards, to be looked at.
const {spawn, execFileSync} = require("node:child_process"), fs = require("node:fs"), path = require("node:path");
const out = path.resolve(process.argv[2] || "."); fs.mkdirSync(out, {recursive: true});
let bad = 0, good = 0; const say = (ok, what) => { ok ? good++ : bad++; console.log((ok ? "ok    " : "FAIL  ") + what); };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const SEEN = `(() => { const q = s => document.querySelector(s), r = e => { if (!e) return null; const b = e.getBoundingClientRect(); return b.width ? {l: Math.round(b.left), t: Math.round(b.top), r: Math.round(b.right), b: Math.round(b.bottom)} : null; };
  return {w: innerWidth, h: innerHeight, wide: document.documentElement.scrollWidth, cls: document.documentElement.className, y: Math.round(scrollY), chat: r(q("#v-helfer .chat")), field: r(q("#composer")), msgs: r(q("#msgs")), bar: r(q("#nav-bottom")),
    pic: r([...document.querySelectorAll("#scene-wide,#scene-stack")].find(e => e.getBoundingClientRect().width)), text: q("#say") ? q("#say").value : null}; })()`;
(async () => {
  const prof = path.join(out, "browser"); fs.rmSync(prof, {recursive: true, force: true});
  const p = spawn("google-chrome", ["--headless=new", "--disable-gpu", "--no-sandbox", "--no-first-run", "--password-store=basic", "--hide-scrollbars", "--remote-debugging-port=0", "--user-data-dir=" + prof, "about:blank"], {stdio: ["ignore", "ignore", "pipe"]});
  try {
    const at = await new Promise((r, no) => { let b = ""; p.stderr.on("data", d => { b += d; const m = b.match(/ws:\/\/[^/]+:(\d+)\//); if (m) r(m[1]); }); setTimeout(() => no(new Error("Chrome did not start")), 20000).unref(); });
    const tab = (await (await fetch(`http://127.0.0.1:${at}/json`)).json()).find(x => x.type === "page");
    const s = new WebSocket(tab.webSocketDebuggerUrl); await new Promise(r => { s.onopen = r; });
    let n = 0; const wait = {}; s.onmessage = m => { const d = JSON.parse(m.data); if (wait[d.id]) { wait[d.id](d.result || d); delete wait[d.id]; } };
    const cmd = (method, params = {}) => new Promise(r => { wait[++n] = r; s.send(JSON.stringify({id: n, method, params})); });
    const js = async e => { const v = await cmd("Runtime.evaluate", {expression: e, returnByValue: true}); if (v.exceptionDetails) throw new Error(JSON.stringify(v.exceptionDetails).slice(0, 400)); return v.result.value; };
    const size = async (w, h) => { await cmd("Emulation.setDeviceMetricsOverride", {width: w, height: h, deviceScaleFactor: 1, mobile: true, screenWidth: w, screenHeight: h}); await sleep(600); return js(SEEN); };
    const open = async (name, args, query, w, h) => {
      const f = path.join(out, name + ".html"); execFileSync("python3", ["tests/page_stub.py", "server/static/index.html", f, "Deutsch", "https", "4", ...args], {stdio: "ignore"});
      await size(w, h); await cmd("Page.enable"); await cmd("Page.navigate", {url: "file://" + f + "?ruhig=1&" + query}); await sleep(3000); return size(w, h);
    };
    const pic = async name => fs.writeFileSync(path.join(out, name + ".png"), Buffer.from((await cmd("Page.captureScreenshot", {format: "png"})).data, "base64"));
    const inSight = (o, what) => { const low = o.bar ? o.bar.t : o.h;
      say(o.y === 0 && !!o.field && o.field.t >= 0 && o.field.b <= low, `${what}: the field is on the screen (${o.field && o.field.b} of ${low})`);
      say(o.msgs && o.msgs.b - o.msgs.t >= 60, `${what}: the conversation has room above it (${o.msgs && o.msgs.b - o.msgs.t} px)`); say(o.wide <= o.w, `${what}: nothing is wider than the screen`); };
    for (const look of ["d", "c"]) {
      const L = `look ${look}, a child, `, extra = look === "c" ? ["--look=c"] : [];
      let o = await open("child_" + look, ["--family=child", ...extra], "shot=inmia", 800, 1180);
      say(!/beside/.test(o.cls) && o.pic.b <= o.chat.t, L + "a tablet upright: the picture above the conversation"); inSight(o, L + "a tablet upright"); await pic(`child_${look}_upright`);
      await js(`(() => { const e = document.querySelector("#say"); e.value = "halb geschrieben"; e.dispatchEvent(new Event("input", {bubbles: true})); })()`);
      for (const [w, h] of [[1280, 690], [1180, 700], [1280, 620], [1024, 640], [1920, 960], [844, 390]]) {
        o = await size(w, h); say(/beside/.test(o.cls) && o.pic.r <= o.chat.l, `${L}${w}x${h}: the picture beside the conversation`); inSight(o, `${L}${w}x${h}`); if (w === 1280 && h === 690) await pic(`child_${look}_side`); }
      say(o.text === "halb geschrieben", L + "turned: what was half written is still there");
      o = await size(800, 1180); say(!/beside/.test(o.cls) && o.pic.b <= o.chat.t, L + "turned back: the picture above the conversation again"); inSight(o, L + "turned back");
      await js(`document.querySelector("#say").focus()`);
      o = await size(800, 640); say(!/beside/.test(o.cls), L + "upright with a keyboard: it stays as it is"); say(o.field.t >= 0 && o.field.b <= o.h, `${L}upright with a keyboard: the field is above it (${o.field.b} of ${o.h})`); await pic(`child_${look}_upright_keyboard`);
      o = await size(800, 1180); say(!/beside/.test(o.cls), L + "the keyboard is gone: as before");
      await size(1280, 690); const was = await js(SEEN); o = await size(1280, 330); say(/beside/.test(o.cls) && o.field.t >= 0 && o.field.b <= o.h, `${L}on its side with a keyboard: the field is above it (${o.field.b} of ${o.h})`); say(o.pic.r - o.pic.l === was.pic.r - was.pic.l, L + "on its side with a keyboard: the picture keeps its size"); await pic(`child_${look}_side_keyboard`);
      o = await size(800, 700); o = await size(800, 1180); say(!/beside/.test(o.cls), L + "turned while the keyboard was there, and then it goes: the picture above the conversation");
      const vp = () => js(`document.querySelector('meta[name="viewport"]').content`);
      say(/resizes-content/.test(await vp()), L + "a tablet: a keyboard on the glass makes the page lower, where the browser can");
      await js(`document.querySelector("#say").blur(); document.querySelector("#say").value = ""; window.scrollTo(0, 0)`);
      // a phone, turned while the child looks at its picture, and while it is in the conversation
      o = await open("phone_" + look, ["--family=child", ...extra], "shot=1&view=start", 390, 844); say(!o.chat && !!o.pic, L + "a phone upright: the picture alone"); say(!/resizes-content/.test(await vp()), L + "a phone upright: the keyboard lies over the page as before");
      o = await size(844, 390); say(/beside/.test(o.cls), L + "the phone turned: both side by side"); inSight(o, L + "the phone turned");
      o = await size(390, 844); say(!o.chat && !!o.pic, L + "the phone turned back: the picture again");
      await js(`go("helfer", null, false)`); o = await size(391, 844); inSight(o, L + "a phone upright in the conversation");
      await size(844, 390); o = await size(390, 844); say(!!o.chat && !o.pic, L + "turned there and back: the conversation again"); inSight(o, L + "turned there and back");
      o = await size(667, 375); inSight(o, L + "a small phone on its side"); await pic(`child_${look}_phone`);
      const G = `look ${look}, a grown-up, `;
      o = await open("one_" + look, extra, "shot=long", 390, 844); inSight(o, G + "a phone upright"); say(!!o.bar, G + "a phone upright: the bar at the bottom is there");
      for (const [w, h] of [[844, 390], [740, 360], [667, 375], [1280, 690], [800, 1180], [1024, 640]]) { o = await size(w, h); inSight(o, `${G}${w}x${h}`); if (w === 844) await pic(`one_${look}_phone`); }
      o = await size(390, 844); inSight(o, G + "turned back"); say(!!o.bar, G + "turned back: the bar at the bottom is there again");
    }
    s.close();
  } finally { p.kill(); await sleep(400); fs.rmSync(prof, {recursive: true, force: true, maxRetries: 5}); }
  console.log(`check_turned: ${bad} problems (${good} checks without a fault)`); process.exit(bad ? 1 : 0);
})().catch(e => { console.log("FAIL  " + e.message); process.exit(1); });
