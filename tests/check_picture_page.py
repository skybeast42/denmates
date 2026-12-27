# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try pictures in the conversation (ticket 38) as they are used: the real page in a real browser, the real server behind it on a
free port of this computer, pretend Mates and no AI program. A picture is pasted, chosen and dragged in; it is made smaller, and
what a camera writes beside it stays here; the tray, the message, the answer that names a picture, the large view; a model
without eyes; what is refused. The server alone: tests/check_pictures.py.
usage: python3 tests/check_picture_page.py <apps/den folder> <empty scratch folder> [language] [look: d or c]      needs google-chrome
It leaves pictures of the page in the scratch folder (wide.png, narrow.png, large.png). Required at the end of the last line: "problems: 0"
"""
import json, os, shutil, struct, subprocess, sys, threading, time, zlib
from pathlib import Path

app, scratch, language, look = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), (sys.argv[3:] or ["Deutsch"])[0], (sys.argv[4:] or ["d"])[0]
if scratch.exists() and any(scratch.iterdir()):
    sys.exit("the scratch folder must be empty")
chrome = shutil.which("google-chrome") or shutil.which("chromium") or sys.exit("no browser: google-chrome is not here")
beasts, conf = scratch / "beasts", scratch / "conf"
for d in (beasts, conf, scratch / "home"):
    d.mkdir(parents=True)
os.environ.update(DEN_CONF=str(conf), DEN_BEASTS=str(beasts), DEN_APP=str(app), HOME=str(scratch / "home"), GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", DEN_DEFAULT_HARNESS="opencode")
os.environ["PATH"] = str(app / "bin") + ":" + os.environ["PATH"]
for k in ("DEN_OPENCODE_MODEL", "DEN_CLAUDE_MODEL", "DEN_VIBE_MODEL", "DEN_PASSWORD", "DEN_LANGUAGE", "DEN_AGENT"):
    os.environ.pop(k, None)
sys.dont_write_bytecode = True
sys.path.insert(0, str(app / "server"))
import den  # noqa: E402

bad, checks = [], [0]


def ok(cond, what, said=""):
    checks[0] += 1
    print(("ok   " if cond else "FAIL ") + what + ("" if cond or said == "" else "   | " + " ".join(str(said).split())[:500]), flush=True)
    if not cond:
        bad.append(what)


BLIND, SEES = "opencode/deepseek-v4.1-flash-free", "opencode/muse-ember-1.1-free"
kinds = lambda *k: {"modalities": {"input": list(k)}, "limit": {"context": 200000}}
den._MD.update(at=time.time(), data={"opencode": {"models": {BLIND.split("/")[1]: kinds("text"), SEES.split("/")[1]: kinds("text", "image")}}})
den.installed = lambda h: True
den.signed_in = lambda h: True
den.opencode_models = lambda refresh=True: [BLIND, SEES]
den.claude_models = lambda refresh=True: [{"value": "sonnet", "name": "Sonnet 5.6"}]
den.vibe_models = lambda small=False: []
den.ts_status = lambda: {"available": False, "state": "missing"}
den.save_settings({"language": language})
for name in ("concierge", "garten"):
    subprocess.run(["den-spawn", name, "claude" if name == "garten" else "opencode", "Hilft im Garten."], check=True, capture_output=True, stdin=subprocess.DEVNULL)
    den.set_loop(beasts / name, False)


def png(w, h, dot):
    """A picture without any program: a sky, a lawn, and what dot(x, y) says."""
    rows = b"".join(b"\0" + b"".join(bytes(dot(x, y) or ((120, 180, 235) if y < h * .6 else (110, 170, 80))) for x in range(w)) for y in range(h))
    part = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(rows)) + part(b"IEND", b"")


sun = lambda x, y: (250, 210, 60) if (x - 250) ** 2 + (y - 50) ** 2 < 900 else (200, 60, 50) if (x - 110) ** 2 + (y - 130) ** 2 < 1600 else None
work = beasts / "garten" / "work" / "2026-12-27_beet"
work.mkdir(parents=True)
(work / "beet.png").write_bytes(png(320, 200, sun))
(work / "hoch.png").write_bytes(png(300, 640, sun))
(work / "plan.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 200" width="300" height="200"><rect width="300" height="200" fill="#f3ead8"/><rect x="30" y="40" width="100" height="120" fill="#7fa65a"/><rect x="160" y="40" width="110" height="120" fill="#c98b4b"/><text x="50" y="105" font-size="18">Salat</text><text x="180" y="105" font-size="18">Rüben</text></svg>')

DRIVE = r"""<script>
(async function () {
  var role = new URLSearchParams(location.search).get("drive"), out = [], wait = function (ms) { return new Promise(function (r) { setTimeout(r, ms || 60); }); };
  if (!role) return;
  window.addEventListener("error", function (e) { if (e.message) say(false, "script error: " + e.message + " @" + e.lineno); }); window.addEventListener("unhandledrejection", function (e) { say(false, "rejection: " + (e.reason && e.reason.stack || e.reason)); });
  function say(ok, what, said) { out.push([!!ok, what, ok ? "" : String(said === undefined ? "" : said)]); }
  async function until(f, what, ms) { var t = Date.now(); while (Date.now() - t < (ms || 10000)) { try { if (f()) { say(true, what); return true; } } catch (e) {} await wait(60); } say(false, what, "not in time"); return false; }
  function press(s, what) { var e = $(s); if (!e || e.disabled || !e.getClientRects().length) { say(false, "there to press: " + (what || s)); return; } e.click(); }
  async function file(w, h, type, name, exif) { var c = document.createElement("canvas"); c.width = w; c.height = h; var x = c.getContext("2d"), g = x.createLinearGradient(0, 0, w, h); g.addColorStop(0, "#2a62b8"); g.addColorStop(1, "#e8a03a"); x.fillStyle = g; x.fillRect(0, 0, w, h); x.fillStyle = "#c22"; x.beginPath(); x.arc(w * .35, h * .5, h * .25, 0, 7); x.fill();
    var b = await new Promise(function (r) { c.toBlob(r, type, .95); }), a = new Uint8Array(await b.arrayBuffer());
    if (exif) { var e = new TextEncoder().encode("Exif\0\0GPS-SECRET-PLACE"), s = new Uint8Array(a.length + e.length + 4); s.set(a.slice(0, 2)); s.set([0xff, 0xe1, 0, e.length + 2], 2); s.set(e, 6); s.set(a.slice(2), 6 + e.length); a = s; }
    return new File([a], name, {type: type}); }
  function give(kind, files, text) { var d = new DataTransfer(); files.forEach(function (f) { d.items.add(f); }); if (text) d.setData("text/plain", text); var at = kind === "paste" ? $("#say") : $("#msgs");
    var e = kind === "paste" ? new ClipboardEvent("paste", {clipboardData: d, bubbles: true, cancelable: true}) : new DragEvent(kind, {dataTransfer: d, bubbles: true, cancelable: true}); at.dispatchEvent(e); return e.defaultPrevented; }
  var last = function () { return LIVE.talk[LIVE.talk.length - 1]; }, thumbs = function () { return $$("#tray .thumb").length; };
  try {
    await until(function () { return S && S.agents.length === 2; }, "the page is there"); if ($(".dlg")) dropDialog(); await showAgent("garten", "talk"); await wait(200);
    say($("#msgs .empty").textContent === t("chat_hello_0") && $("#tray").hidden, "an empty conversation, nothing chosen");
    var big = await file(4000, 3000, "image/jpeg", "foto.jpg", true); say(new TextDecoder("latin1").decode(await big.arrayBuffer()).indexOf("GPS-SECRET") > 0, "the photo to send names a place");
    say(give("paste", [big]), "pasted: the page takes it"); await until(function () { return thumbs() === 1; }, "it stands in the tray, small");
    say(!give("paste", [big], "Worte"), "copied words with a picture beside them stay words"); give("dragover", [big]); say($(".chat").classList.contains("drop"), "the chat says that it can be dropped here");
    give("drop", [await file(300, 200, "image/png", "zeichnung.png")]); await until(function () { return thumbs() === 2 && !$(".chat").classList.contains("drop"); }, "dropped: the second");
    say($("#pick").accept === "image/*" && $("#pick").multiple, "the phone's own chooser is asked for pictures"); addPics([new File(["no picture"], "x.png", {type: "image/png"})]); await until(function () { return $("#tray .bad") && $("#tray .bad").textContent === t("pic_kind"); }, "what is no picture is said, and the others stay"); say(thumbs() === 2, "two");
    press('#tray [data-act="picoff"]', "leave the first out"); say(thumbs() === 1 && !$("#tray .bad"), "it is gone, and the note too"); addPics([big]); await until(function () { return thumbs() === 2; }, "and chosen again");
    say($$("#tray button, .addpic").every(function (e) { var r = e.getBoundingClientRect(); return r.width >= 24 && r.height >= 24 && e.getAttribute("aria-label"); }), "every button can be hit and has a name"); say(document.documentElement.scrollWidth <= innerWidth, "nothing is wider than the screen");
    $("#say").value = "Was ist das?"; $("#composer").requestSubmit(); await wait(30); say(thumbs() === 0 && $("#tray").hidden && $$("#msgs .pics img").length === 2, "sent: they stand in the conversation at once"); await until(function () { return !SENT && LIVE.talk.length === 1; }, "the box has the message");
    say(last().q === "Was ist das?" && last().pics.length === 2 && $$("#msgs .msg.me .txt")[0].textContent === "Was ist das?" && $("#msgs").textContent.indexOf("talk/pictures") < 0, "with two pictures, and no word of a file on the page", JSON.stringify(last()));
    await until(function () { return $$("#msgs .pic img").length === 2 && $$("#msgs .pic img").every(function (i) { return i.complete && i.naturalWidth > 0; }); }, "the browser shows them from the box"); var W = $$("#msgs .pic img").map(function (i) { return i.naturalWidth + "x" + i.naturalHeight; }).sort().join(); say(W === "2048x1536,300x200", "the large one made smaller, the small one as it was", W);
    for (var f of [await file(200, 100, "image/png", "a"), await file(100, 200, "image/webp", "b"), await file(90, 90, "image/jpeg", "c"), await file(80, 80, "image/png", "d"), await file(70, 70, "image/png", "e")]) addPics([f]); await until(function () { return $("#tray .bad") && $("#tray .bad").textContent === t("pic_many"); }, "four at most, and it is said"); say(thumbs() === 4, "four");
    $("#composer").requestSubmit(); await until(function () { return !SENT && LIVE.talk.length === 2 && last().q === ""; }, "pictures without a word are a message"); say(!$$("#msgs .msg.me")[1].querySelector(".txt"), "and no empty bubble stands above them");
    var real = window.fetch; window.fetch = function (u, o) { return String(u).indexOf("/message") > 0 ? Promise.resolve(new Response(JSON.stringify({error: "pictures", why: "large", n: 1}))) : real(u, o); }; addPics([big]); await until(function () { return thumbs() === 1; }, "one more"); $("#say").value = "Und das?"; $("#composer").requestSubmit(); await until(function () { return thumbs() === 1 && $("#tray .bad") && $("#tray .bad").textContent === t("pic_err") && $("#say").value === "Und das?"; }, "when the box does not take it, words and picture are still there"); window.fetch = real; press('#tray [data-act="picoff"]', "leave it out"); $("#say").value = "";
    await fetch("/drive-answer", {method: "POST"}); await loadTalk(true); await until(function () { return $$("#msgs .msg.them .pic img").length === 2 && $$("#msgs .msg.them .pic img").every(function (i) { return i.complete && i.naturalWidth > 0; }); }, "an answer that names two pictures shows them, a drawing too"); var A = $("#msgs .msg.them .txt").textContent; say(A.split("plan.svg").length === 2 && A.indexOf("beet.png") < 0, "a line that is only a path is not shown, one in a sentence stays", A); say(A.indexOf("![") < 0 && A.indexOf("Hier ist das Beet") >= 0 && !document.querySelector('#msgs img[src*="example.org"]'), "and nothing from outside the box", A);
    var box = function (e) { var r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; }, T = $$("#msgs .msg.them .pic").map(box); say(T.length === 2 && T.every(function (b) { return b[0] >= 130 && Math.abs(b[0] - b[1]) <= 1; }), "two are tiles, as high as wide", JSON.stringify(T));
    await fetch("/drive-answer?one", {method: "POST"}); var M = $("#msgs"), drawn = 0; await loadTalk(true); await until(function () { return $$("#msgs .msg.them").pop().querySelector(".pic.on"); }, "an answer with one picture, high and narrow"); var one = $$("#msgs .msg.them").pop().querySelector(".pic"), H = box(one); say(H[0] >= 130 && Math.abs(H[0] / H[1] - .5) < .02 && H[1] <= innerHeight * .56, "it is shown large, and a very high one is cut a little", JSON.stringify(H)); say(nearEnd(M) && one.getBoundingClientRect().bottom <= M.getBoundingClientRect().bottom + 1, "and the conversation stands at its end, with all of the picture in sight");
    new MutationObserver(function () { drawn++; }).observe(M, {childList: true}); await loadTalk(false); await loadTalk(false); say(drawn === 0 && one.isConnected, "nothing is drawn anew once the browser has it", drawn); M._h = ""; paintTalk(cur, false); say(JSON.stringify(box($$("#msgs .msg.them").pop().querySelector(".pic"))) === JSON.stringify(H), "a conversation drawn anew keeps its form at once");
    press("#msgs .msg.them .pic", "a picture"); await wait(100); say(!!$("#picdlg img") && $("main").inert && document.activeElement === $('#picdlg [data-act="langclose"]') && $("#picdlg a").getAttribute("download") === "beet.png", "it opens large, and can be saved"); document.dispatchEvent(new KeyboardEvent("keydown", {key: "Escape", bubbles: true})); await wait(60); say(!$(".dlg") && !$("main").inert, "Escape closes it"); if ($(".dlg")) dropDialog();
    await setMateModel("garten", ""); await setH("garten", "opencode"); await setMateModel("garten", "opencode/deepseek-v4.1-flash-free"); await loadTalk(false); addPics([big]); await until(function () { return $("#tray .saynote") && $("#tray .saynote").textContent.indexOf(t("pic_blind", {name: disp("garten")})) >= 0; }, "a model without eyes: said before sending", $("#tray").textContent); await setMateModel("garten", "opencode/muse-ember-1.1-free"); await loadTalk(false); await until(function () { return !$("#tray .saynote") && thumbs() === 1; }, "and gone with a model that sees");
    $("#say").focus(); await wait(60); say($("#composer").classList.contains("wide"), "while one writes the field may take a row of its own"); $("#say").blur(); await wait(600); say(!$("#composer").classList.contains("wide"), "and goes back");
    await showAgent("concierge", "talk"); await wait(150); say(thumbs() === 0, "the pictures for one Mate do not go to another");
  } catch (e) { say(false, "the run stopped: " + (e.stack || e)); }
  await fetch("/drive-say", {method: "POST", body: JSON.stringify(out)});
})();
</script></body>"""

said, came = [], threading.Event()


class Box(den.H):
    def _own(self, code, ctype, b, more=None):
        if ctype.startswith("text/html") and b"</body>" in b:
            b = b.replace(b"</body>", DRIVE.encode())
        super()._own(code, ctype, b, more)

    def do_POST(self):
        if self.path in ("/drive-say", "/drive-answer", "/drive-answer?one"):
            b = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if self.path == "/drive-say":
                said.extend(json.loads(b))
                came.set()
            else:
                for m in den.open_messages(beasts / "garten"):
                    (beasts / "garten/talk/outbox" / m).write_text("Eine Sonnenblume.\n\nwork/2026-12-27_beet/hoch.png\n" if "one" in self.path else "Hier ist das Beet:\n\n![Beet](work/2026-12-27_beet/beet.png)\n\nDazu ein Plan: `work/2026-12-27_beet/plan.svg`.\n\n`work/2026-12-27_beet/beet.png`\n\nwork/2026-12-27_beet/plan.svg\n\n![x](https://example.org/a.png)\n")
                    break
            self.send_response(204)
            self.end_headers()
            return
        super().do_POST()


server = den.Page(("127.0.0.1", 0), Box)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_address[1]}"
run = [chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-first-run", "--password-store=basic", "--hide-scrollbars"]
p = subprocess.Popen([*run, "--window-size=1280,900", f"--user-data-dir={scratch / 'browser'}", "--remote-debugging-port=0", f"{base}/?drive=1&look={look}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
came.wait(90)
p.terminate()
p.wait()
ok(bool(said), "the browser said what it saw")
for good, what, why in said:
    ok(good, what, why)
sent = [f.read_bytes() for f in sorted((beasts / "garten/talk/pictures").glob("2*"))]
ok(len(sent) == 6 and max(map(len, sent)) <= den.PICTURE_MAX, "six pictures came to the box, none too large", [len(x) for x in sent])
ok(not any(b"SECRET" in x or b"Exif" in x for x in sent), "and none says where it was taken")
for name, size in (("wide", "1280,1000"), ("narrow", "390,844")):
    subprocess.run([*run, f"--window-size={size}", f"--user-data-dir={scratch / 'browser' / name}", "--virtual-time-budget=7000", f"--screenshot={scratch / (name + '.png')}", f"{base}/?view=helfer&h=garten&look={look}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
print(f"\nchecks: {checks[0]}  problems: {len(bad)}", flush=True)
os._exit(1 if bad else 0)
