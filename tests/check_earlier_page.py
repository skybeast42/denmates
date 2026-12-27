# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try a child's new conversation (ticket 39) as it is used: the real page in a real browser, the real server behind it on a free port of
this computer, a family with a pretend keeper, a pretend Mate and no AI program. The child presses the button, is told who can still
read what stood there, and has an empty window; the admin finds it above the conversation, reads it with its pictures, and empties all.
The server alone, and who may do what: tests/check_earlier.py.
usage: python3 tests/check_earlier_page.py <apps/den folder> <empty scratch folder> [language] [look: d or c]      needs google-chrome
It leaves pictures of the page in the scratch folder. Required at the end of the last line: "problems: 0"
"""
import base64, json, os, shutil, subprocess, sys, threading
from pathlib import Path

app, scratch, language, look = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), (sys.argv[3:] or ["Deutsch"])[0], (sys.argv[4:] or ["d"])[0]
if scratch.exists() and any(scratch.iterdir()):
    sys.exit("the scratch folder must be empty")
chrome = shutil.which("google-chrome") or shutil.which("chromium") or sys.exit("no browser: google-chrome is not here")
beasts, conf = scratch / "beasts", scratch / "conf"
for d in (beasts, conf, scratch / "home"):
    d.mkdir(parents=True)
os.environ.update(DEN_CONF=str(conf), DEN_BEASTS=str(beasts), DEN_APP=str(app), HOME=str(scratch / "home"), GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", DEN_DEFAULT_HARNESS="claude")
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


class Conn:
    def close(self):
        pass


def keeper(req, fds=()):
    """As server/keeper.py answers, without users and rights."""
    if req["do"] == "way":
        return {"way": "landlock", "why": "", "rights": True}, Conn(), None
    if req["do"] == "person":
        (beasts / req["place"]).mkdir(exist_ok=True)
    elif req["do"] == "move":
        os.rename(beasts / req["mate"], beasts / req["place"] / req["mate"])
    return {}, Conn(), None


den.keeper = keeper
den.installed = den.signed_in = lambda h: True
den.opencode_models = lambda refresh=True: ["opencode/deepseek-v4.1-flash-free"]
den.claude_models = lambda refresh=True: [{"value": "sonnet", "name": "Sonnet 5.6"}]
den.vibe_models = lambda small=False: []
den.ts_status = lambda: {"available": False, "state": "missing"}
den.log = lambda *a: None
den.save_settings({"language": language, "look": look})
subprocess.run(["den-spawn", "concierge", "claude", "Hilft."], check=True, capture_output=True, stdin=subprocess.DEVNULL)
den.become_family({"admin": {"name": "Paul", "pin": "1111"}, "name": "Mia", "kind": "child", "pin": "2222"})
M = "@Mia/schule"
subprocess.run(["den-spawn", "schule", "claude", "Hilft Mia bei den Hausaufgaben."], check=True, capture_output=True, stdin=subprocess.DEVNULL)
den.give_mate("schule", "p2")
den.set_loop(beasts / M, False)
(beasts / M / "work/bild").mkdir()
(beasts / M / "work/bild/teiler.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="320" height="200"><rect width="320" height="200" fill="#cfe8c6"/><g fill="#2f6b5a"><circle cx="60" cy="100" r="24"/><circle cx="130" cy="100" r="24"/><circle cx="200" cy="100" r="24"/><circle cx="270" cy="100" r="24"/></g></svg>')
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAoAAAAKCAYAAACNMs+9AAAAFUlEQVR42mNkYPhfz0AEYBxVSF+FABJADveWkH6oAAAAAElFTkSuQmCC")


def talk():
    """What stands in the child's window."""
    d = den.agent_dir(M)
    for i, (q, a) in enumerate((("Was ist eine Primzahl?", "Eine Zahl, die sich nur durch **1** und sich selbst teilen lässt."), ("Ist die 4 eine?", "Nein. Sie hat drei Teiler: 1, 2 und 4.\n\nwork/bild/teiler.svg\n\nQUESTION: Magst du die nächste suchen?"), ("Schau mal, mein Blatt", None))):
        id_ = f"20261226T10000{i}Z-00{i}a"
        den.write_to(M, d, "p2", q, [PNG] if a is None else ())
        new = sorted((beasts / M / "talk/inbox").glob("*.md"))[-1]
        for f in [new, *(beasts / M / "talk/pictures").glob(new.stem + "-*")]:
            f.rename(f.with_name(f.name.replace(new.stem, id_)))
        text = (beasts / M / f"talk/inbox/{id_}.md").read_text()
        (beasts / M / f"talk/inbox/{id_}.md").write_text(text.replace(new.stem, id_))
        if a:
            (beasts / M / f"talk/outbox/{id_}.md").write_text(a + "\n")


talk()
DRIVE = r"""<script>
(async function () {
  var K = "den-drive", at = Number(sessionStorage.getItem(K) || 0), out = JSON.parse(sessionStorage.getItem(K + "-out") || "[]"), wait = function (ms) { return new Promise(function (r) { setTimeout(r, ms || 60); }); };
  var shot = new URLSearchParams(location.search).get("shot");
  if (!at && !shot && location.search.indexOf("drive=1") < 0) return;
  window.addEventListener("error", function (e) { if (e.message) say(false, "script error: " + e.message + " @" + e.lineno); }); window.addEventListener("unhandledrejection", function (e) { say(false, "rejection: " + (e.reason && e.reason.stack || e.reason)); });
  function say(ok, what, said) { out.push([!!ok, what, ok ? "" : String(said === undefined ? "" : said)]); }
  async function until(f, what, ms) { var t = Date.now(); while (Date.now() - t < (ms || 10000)) { try { if (f()) { say(true, what); return true; } } catch (e) {} await wait(60); } say(false, what, "not in time"); return false; }
  function press(s, what) { var e = typeof s === "string" ? $(s) : s; if (!e || e.disabled || !e.getClientRects().length) { say(false, "there to press: " + (what || s)); return; } e.click(); }
  function post(p, b) { return fetch(p, {method: "POST", headers: {"Content-Type": "application/json", "X-Den": "1"}, body: JSON.stringify(b || {})}).then(function (r) { return r.json(); }); }
  async function on(url) { sessionStorage.setItem(K, at + 1); sessionStorage.setItem(K + "-out", JSON.stringify(out)); location.href = url; await wait(20000); say(false, "left the page for " + url); }
  var HERE = "/?view=helfer&h=" + encodeURIComponent("@Mia/schule"), T = function (e) { return e ? e.textContent.replace(/\s+/g, " ").trim() : ""; };
  try {
    if (shot) {   // a picture, not a check
      while (!S || !LIVE.n || !$("#msgs").children.length) await wait(50); await document.fonts.ready; if ($(".dlg")) dropDialog();
      if (shot === "ask") $("#hv-new").click(); if (shot === "list" || shot === "old") { $("#old-fold").open = true; await wait(50); } if (shot === "old") { $('#hv-old [data-act="readold"]').click(); } return; }
    if (at === 0) { await post("/api/signin", {who: "p2", pin: "2222"}); await on(HERE); }
    if (at === 1) {
      await until(function () { return S && LIVE.talk.length === 3; }, "the child's conversation"); if ($(".dlg")) dropDialog(); press("#hv-new", "a new conversation"); await wait(100);
      say(T($("#newdlg-p")) === t("nt_p_kid", {boss: "Paul", n: 60}) && !$("#newdlg-notes") && T($("#newdlg")).indexOf(t("nt_kept", {name: "Schule"})) > 0, "she is told that Paul can still read it for 60 days, and not asked about the notes", T($("#newdlg")));
      press('#newdlg [data-act="newgo"]', "start anew"); await until(function () { return !$("#newdlg") && LIVE.talk.length === 0 && T($("#msgs")) === t("chat_hello", {name: "Mia"}); }, "her window is empty and greets her"); say($("#hv-old").hidden && $("#hv-new").hidden, "with nothing of what was before");
      var r = await fetch("/api/agents/@Mia/schule/earlier"); say(r.status === 403, "and asking the box for it herself is refused", r.status); $("#say").value = "Hallo."; $("#composer").requestSubmit(); await until(function () { return LIVE.talk.length === 1 && LIVE.talk[0].q.trim() === "Hallo."; }, "she goes on writing");
      await post("/api/signout"); await post("/api/signin", {who: "p1", pin: "1111"}); await on(HERE);
    } else if (at === 2) {
      await until(function () { return S && S.me.admin && LIVE.earlier.length === 1; }, "the admin opens that conversation"); if ($(".dlg")) dropDialog(); say(T($("#hv-old summary")) === t("old_1") && $("#hv-old summary").getBoundingClientRect().height >= 44, "one line above it: an earlier one", T($("#hv-old")));
      press("#hv-old summary", "the line"); await wait(100); say(T($("#hv-old")).indexOf(t("old_msg_n", {n: 3})) > 0 && T($("#hv-old")).indexOf(t("old_p", {who: "Mia", n: 60})) > 0, "when, how many messages, how long", T($("#hv-old"))); press('#hv-old [data-act="readold"]', "it"); await until(function () { return $("#olddlg .msgs"); }, "it opens");
      var D = $("#olddlg"), pics = [...D.querySelectorAll("a.pic img")]; say(D.querySelectorAll(".msg").length === 6 && T(D).indexOf("Was ist eine Primzahl?") > 0 && T(D).indexOf("Magst du die nächste suchen?") > 0 && T(D).indexOf(t("old_open")) > 0 && T(D).indexOf("teiler.svg") < 0, "all of it, word for word, a picture in place of its path", T(D)); pics.forEach(function (e) { e.loading = "eager"; e.scrollIntoView(); });
      await until(function () { return pics.length === 2 && pics.every(function (e) { return e.complete && e.naturalWidth > 1; }); }, "with the picture she sent and the one the Mate showed"); say(!D.querySelector("textarea,input,.ask") && D.querySelectorAll("button").length === 1, "to read and no more"); var b = D.querySelector(".dlg-box").getBoundingClientRect(); say(b.top >= 0 && b.bottom <= innerHeight && document.documentElement.scrollWidth <= innerWidth, "it stays on the screen", JSON.stringify(b));
      document.dispatchEvent(new KeyboardEvent("keydown", {key: "Escape", bubbles: true})); await wait(60); say(!$(".dlg") && document.activeElement.dataset.act === "readold", "Escape closes it");
      press("#hv-new", "a new conversation"); await wait(60); say(T($("#newdlg-p")).indexOf(t("old_gone")) > 0 && !!$("#newdlg-notes"), "his question says that what stood there before goes too", T($("#newdlg-p"))); press('#newdlg [data-act="newgo"]', "start anew"); await until(function () { return !$("#newdlg") && !LIVE.talk.length && !LIVE.earlier.length && $("#hv-old").hidden; }, "and it does");
      sessionStorage.setItem(K, 99);
    }
  } catch (e) { say(false, "the run stopped: " + (e.stack || e)); }
  await fetch("/drive-say", {method: "POST", body: JSON.stringify(out)});
})();
</script></body>"""

said, came = [], threading.Event()


class Box(den.H):
    def _own(self, code, ctype, b, more=None):
        if ctype.startswith("text/html") and b"</body>" in b:
            b = b.replace(b"</body>", DRIVE.encode()).replace(b"<head>", b"<head><script>try{localStorage.setItem('den-look-asked','1')}catch(e){}</script>", 1)
        super()._own(code, ctype, b, more)

    def do_POST(self):
        if not self.path.startswith("/drive-"):
            return super().do_POST()
        b = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.path == "/drive-say" and not came.is_set():
            said.extend(json.loads(b))
            came.set()
        self.send_response(204)
        self.end_headers()


server = den.Page(("127.0.0.1", 0), Box)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_address[1]}"
run = [chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-first-run", "--password-store=basic", "--hide-scrollbars"]
p = subprocess.Popen([*run, "--window-size=1280,900", f"--user-data-dir={scratch / 'browser'}", "--remote-debugging-port=0", f"{base}/?drive=1"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
came.wait(90)
p.terminate()
p.wait()
ok(bool(said), "the browser said what it saw")
for good, what, why in said:
    ok(good, what, why)
ok(den.earlier(M) == [] and not (conf / den.EARLIER / M).exists(), "nothing of it is left in the box")
# pictures, without signing in: who looks is said here
for x in (beasts / M / "talk/inbox").glob("*.md"):
    x.unlink()
talk()
who = ["p2"]
for w in ("p1", "p2"):
    den.set_own(w, {"look": look})
den.signed_in_as = lambda device: who[0]
url = f"{base}/?view=helfer&h={M}&shot="
shots = [("ask390", "390,844", "p2", "ask"), ("ask", "1280,900", "p2", "ask"), ("list390", "390,844", "p1", "list"), ("list", "1280,900", "p1", "list"), ("old390", "390,844", "p1", "old"), ("old", "1280,900", "p1", "old")]
for name, size, who[0], what in shots:
    if name == "list390":   # the child has emptied its window twice, a day apart
        den.anew(M, {"notes": False}, "p2")
        one = conf / den.EARLIER / M / den.earlier(M)[0]["id"]
        shutil.copytree(one, one.with_name("20261220T161500Z-00aa-1"))
        talk()
        den.write_to(M, den.agent_dir(M), "p2", "Hallo.")
    subprocess.run([*run, f"--window-size={size}", f"--user-data-dir={scratch / 'browser' / name}", "--virtual-time-budget=6000", f"--screenshot={scratch / (name + '.png')}", url + what], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    ok((scratch / (name + ".png")).is_file(), f"a picture: {name}.png")
print(f"\nchecks: {checks[0]}  problems: {len(bad)}", flush=True)
os._exit(1 if bad else 0)
