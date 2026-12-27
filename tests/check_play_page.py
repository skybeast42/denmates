# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try the time for playing (ticket 45) as it is used: the real page in a real browser, the real server behind it on a free port of
this computer, a family with a pretend keeper, pretend Mates and no AI program. A child opens a game that its Mate made: it stands
in a frame that reaches nothing, the time runs, the box is told, the game closes, the child's wish goes to the Mate; a new version
has fresh minutes and what the game kept is still there; the day ends it, the admin gives more; what the admin sees and sets. The
server alone, and who may do what: tests/check_persons.py, part 10b.
usage: python3 tests/check_play_page.py <apps/den folder> <empty scratch folder> [language] [look: d or c]      needs google-chrome
It leaves pictures of the page in the scratch folder. Required at the end of the last line: "problems: 0"
"""
import json, os, shutil, subprocess, sys, threading, time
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
subprocess.run(["den-spawn", "schule", "claude", "Baut mit Mia."], check=True, capture_output=True, stdin=subprocess.DEVNULL)
den.give_mate("schule", "p2")
den.set_loop(beasts / M, False)
GAME = """<!doctype html><html><head><meta charset="utf-8"><meta name="den-kind" content="game"><title>Schlange</title><style>body{margin:0;background:#cfe8c6;font:20px sans-serif}</style></head><body><p>Spiel VERSION</p><script>
var r = {best: Number(localStorage.getItem("best") || 0)}; localStorage.setItem("best", r.best + 1);
try { parent.document.title; r.reach = 1; } catch (e) { r.reach = 0; } try { parent.PLAY.left = 999; r.reach = 2; } catch (e) {}
try { top.location.href = "/?away=1"; r.top = 1; } catch (e) { r.top = 0; }
addEventListener("keydown", function (e) { parent.postMessage({key: e.key}, "*"); });
fetch("/api/play", {method: "POST"}).then(function () { r.net = 1; }, function () { r.net = 0; }).then(function () { parent.postMessage({game: r}, "*"); });
</script></body></html>"""
work = beasts / M / "work"
for name, text in {"schlange": GAME.replace("VERSION", "1"), "rechnen": GAME.replace('content="game"', 'content="learn"').replace("Schlange", "Rechnen")}.items():
    (work / name).mkdir()
    (work / name / "index.html").write_text(text)
PAGE = f"/m/{M}/schlange/"


def mark():
    a = den.page_at(PAGE)
    return den.print_of(a[1], a[2], a[4])


def leave(secs, by="game"):
    """So many seconds are left."""
    with den.playing("p2") as mine:
        if by == "game":
            mine["games"][mark()] = 180 - secs
        else:
            mine["all"] = 1800 + 60 * mine["more"] - secs


DO = {"leave": lambda: leave(13), "new": lambda: (work / "schlange/index.html").write_text(GAME.replace("VERSION", "2")), "day": lambda: leave(4, "day"), "more": lambda: den.play_more("p2", {"minutes": 10})}
DRIVE = r"""<script>
(async function () {
  var K = "den-drive", at = Number(sessionStorage.getItem(K) || 0), out = JSON.parse(sessionStorage.getItem(K + "-out") || "[]"), wait = function (ms) { return new Promise(function (r) { setTimeout(r, ms || 60); }); };
  if (!at && location.search.indexOf("drive=1") < 0) return;
  var game = null, keys = []; window.addEventListener("message", function (e) { if (e.data && e.data.game) game = e.data.game; if (e.data && e.data.key) keys.push(e.data.key); });
  window.addEventListener("error", function (e) { if (e.message) say(false, "script error: " + e.message + " @" + e.lineno); }); window.addEventListener("unhandledrejection", function (e) { say(false, "rejection: " + (e.reason && e.reason.stack || e.reason)); });
  function say(ok, what, said) { out.push([!!ok, what, ok ? "" : String(said === undefined ? "" : said)]); }
  async function until(f, what, ms) { var t = Date.now(); while (Date.now() - t < (ms || 10000)) { try { if (f()) { say(true, what); return true; } } catch (e) {} await wait(60); } say(false, what, "not in time"); return false; }
  function press(s, what) { var e = typeof s === "string" ? $(s) : s; if (!e || e.disabled || !e.getClientRects().length) { say(false, "there to press: " + (what || s)); return; } e.click(); }
  function post(p, b) { return fetch(p, {method: "POST", headers: {"Content-Type": "application/json", "X-Den": "1"}, body: JSON.stringify(b || {})}).then(function (r) { return r.json(); }); }
  function make(w) { return fetch("/drive-do/" + w, {method: "POST"}); }
  async function on(url) { sessionStorage.setItem(K, at + 1); sessionStorage.setItem(K + "-out", JSON.stringify(out)); location.href = url; await wait(20000); say(false, "left the page for " + url); }
  var PAGE = "/m/@Mia/schule/schlange/", bar = function () { return $("#pl-time").textContent; }, frame = function () { return $("#pl-stage iframe"); }, left = function () { var x = bar().match(/(\d+):(\d\d)/); return x ? x[1] * 60 + Number(x[2]) : NaN; };
  try {
    if (at === 0) { await post("/api/signin", {who: "p2", pin: "2222"}); await make("leave"); await on(PAGE); }
    if (at === 1) {
      say(location.search.indexOf("?play=") === 0, "the game's address leads into the box's page", location.href);
      await until(function () { return S && frame() && game; }, "the game is there and runs"); say(!$(".dlg"), "and nothing is asked over it");
      say(game.best === 0 && game.reach === 0 && game.top === 0 && game.net === 0, "from its frame it reaches neither the page around it nor the box, and cannot lead away", JSON.stringify(game));
      say(!$(".top").getClientRects().length && !$("main").getClientRects().length && $("#play h1").textContent === "Schlange" && document.title.indexOf("Schlange") === 0, "only the bar and the game are seen");
      var b = frame().getBoundingClientRect(); say(b.width === innerWidth && b.height > innerHeight - 70 && document.documentElement.scrollHeight <= innerHeight + 1, "the game has the room", JSON.stringify(b));
      say(document.activeElement === frame(), "the keys go to the game"); var l = left(); say(l > 5 && l <= 13 && $("#pl-time").classList.contains("low"), "the time that is left stands there, red at the end", bar()); await wait(3000); say(left() <= l - 2 && left() >= l - 4, "and runs", l + " " + bar());
      var real = Object.getOwnPropertyDescriptor(Document.prototype, "hidden"); Object.defineProperty(document, "hidden", {configurable: true, get: function () { return true; }}); await wait(700); l = left(); await wait(2500); say(left() >= l - 1 && !PLAY.over, "while the page is out of sight it stands still", l + " " + bar()); delete document.hidden;
      await until(function () { return !frame() && $("#pl-form"); }, "the time is over: the game closes", 20000);
      say($("#pl-form h2").textContent === t("pl_over_game") && $("#pl-form").textContent.indexOf(t("pl_over_game_p")) >= 0 && document.activeElement === $("#pl-form h2") && bar() === "", "and the page asks what the next version should do");
      say($("#pl-form [type=submit]").textContent === t("pl_send", {name: "Schule"}), "the button names the Mate"); $("#pl-form").requestSubmit(); await wait(200); say(document.activeElement === $("#pl-wish"), "without a word nothing is sent");
      $("#pl-wish").value = "Die Schlange soll springen."; at = 1; sessionStorage.setItem(K, 2); sessionStorage.setItem(K + "-out", JSON.stringify(out)); $("#pl-form").requestSubmit(); await wait(15000); say(false, "the wish leads to the conversation");
    } else if (at === 2) {
      await until(function () { return S && view === "helfer" && cur === "@Mia/schule" && LIVE.talk.length === 1; }, "the wish stands in the conversation with the Mate"); if ($(".dlg")) dropDialog();
      var q = LIVE.talk[0].q; say(q.indexOf("Die Schlange soll springen.") > 0 && q.indexOf("Schlange") >= 0 && q.indexOf("work/schlange/index.html") > 0, "with the game it is about", q);
      await until(function () { return $$("#pages li").length === 2; }, "beside it what the Mate made"); var T = $("#pages").textContent; say(T.indexOf(t("pl_badge_0")) >= 0 && !$("#pages select"), "at the game: time is up; the child has nothing to change there", T);
      await make("new"); await loadPages(); say($("#pages").textContent.indexOf(t("pl_badge", {n: 3})) >= 0, "a new version: three minutes"); await on(PAGE);
    } else if (at === 3) {
      await until(function () { return S && frame() && game; }, "the new version opens"); say(game.best === 1, "what the game had kept is still there", JSON.stringify(game)); say(left() > 170 && !$("#pl-time").classList.contains("low"), "with fresh minutes", bar());
      await make("day"); await until(function () { return !frame() && $("#pl-form"); }, "the day's minutes are used up: it closes as well", 25000); say($("#pl-form h2").textContent === t("pl_over_day") && !!$("#pl-wish"), "and says that it was the day's, and that building goes on");
      await make("more"); await until(function () { return $('[data-act="playgo"]'); }, "the admin gives ten minutes more: the page offers to play on", 25000); press('[data-act="playgo"]'); await until(function () { return frame() && left() > 100; }, "and does");
      press("#pl-back", "back"); sessionStorage.setItem(K, 4); sessionStorage.setItem(K + "-out", JSON.stringify(out)); await wait(15000); say(false, "back leads to the Mate");
    } else if (at === 4) {
      await until(function () { return S && view === "helfer" && cur === "@Mia/schule"; }, "back leads to the Mate"); at = 4; await on("/m/@Mia/schule/rechnen/");
    } else if (at === 5) {
      await until(function () { return S && frame() && game; }, "what is to learn with opens in the box's page too"); say(bar() === "" && $("#play h1").textContent === "Rechnen", "without a time"); await wait(12500); say(!!frame() && !PLAY.over && bar() === "", "and nothing ends it");
      await post("/api/play", {page: PLAYS, secs: 0}); await post("/api/signout"); await post("/api/signin", {who: "p1", pin: "1111"}); await on("/?view=helfer&h=" + encodeURIComponent("@Mia/schule"));
    } else if (at === 6) {
      await until(function () { return S && S.me.admin && $$("#pages select").length === 2; }, "the admin sees at each page of the child what it counts as"); if ($(".dlg")) dropDialog();
      var s = $('#pages [data-kindof="schlange/index.html"]'); say(s.value === "game" && $('#pages [data-kindof="rechnen/index.html"]').value === "learn", "as the Mate marked it"); s.value = "learn"; s.dispatchEvent(new Event("change", {bubbles: true}));
      await until(function () { var x = $('#pages [data-kindof="schlange/index.html"]'); return x && x !== s ? x.value === "learn" : x.value === "learn"; }, "and changes it"); await wait(400);
      go("familie", null, true); await until(function () { return FAM && $("#v-familie .rahmen"); }, "the page Family"); famPick("p2"); await wait(200); var V = function () { return $("#v-familie").textContent; };
      say(V().indexOf(t("fm_play_day", {n: 30})) >= 0 && V().indexOf(t("fm_play_each", {n: 3})) >= 0 && V().indexOf(t("fm_play_given", {n: 10})) >= 0, "says the child's thirty and three, and what was added today", V()); var sp = FAM.persons.p2.spent; say(sp.play > 20 && sp.learn >= 10 && sp.learn < 25 && sp.pages.length === 2 && $("#fv-spent").textContent.indexOf(t("fm_played", {p: famTime(sp.play), l: famTime(sp.learn)})) >= 0 && $("#fv-spent").textContent.indexOf("Rechnen 1 min (" + t("pl_k_learn") + ")") >= 0 && $("#fv-spent").textContent.indexOf(t("fm_played_week", {p: famTime(sp.week.play), l: famTime(sp.week.learn)})) >= 0, "and how long it played and learned, today by page and in seven days", JSON.stringify(sp) + $("#fv-spent").textContent);
      say(famTime(0) === "0 min" && famTime(5) === "1 min" && famTime(3540) === "59 min" && famTime(3600) === "1 h" && famTime(7500) === "2 h 5 min", "the times are said in words that every language knows");
      press('[data-fstep="play"][data-d="1"]'); await until(function () { return V().indexOf(t("fm_play_day", {n: 45})) >= 0; }, "a step more a day"); press('[data-fstep="play_each"][data-d="-1"]'); await until(function () { return V().indexOf(t("fm_play_each", {n: 2})) >= 0; }, "a step less for each game");
      press('[data-act="fammore"]'); await until(function () { return V().indexOf(t("fm_play_given", {n: 20})) >= 0; }, "ten minutes more for today"); press('[data-fstep="messages"][data-d="1"]'); await until(function () { return V().indexOf(t("fm_msgs", {n: 60})) >= 0; }, "the messages a day are set as before");
      famPick("p1"); await wait(150); say(V().indexOf(t("fm_play_p")) < 0, "nothing of it at the admin's own"); say(document.documentElement.scrollWidth <= innerWidth, "nothing stands out at the side");
      sessionStorage.setItem(K, 99); await fetch("/drive-say", {method: "POST", body: JSON.stringify(out)});
    }
  } catch (e) { say(false, "the run stopped: " + (e.stack || e)); await fetch("/drive-say", {method: "POST", body: JSON.stringify(out)}); }
  if (at < 7) { await wait(500); await fetch("/drive-say", {method: "POST", body: JSON.stringify(out)}); }
})();
</script></body>"""

said, came = [], threading.Event()


class Box(den.H):
    def _own(self, code, ctype, b, more=None):
        if ctype.startswith("text/html") and b"</body>" in b:
            b = b.replace(b"</body>", DRIVE.encode()).replace(b"<head>", b"<head><script>try{localStorage.setItem('den-look-asked','1')}catch(e){}</script>" if came.is_set() else b"<head>", 1)
        super()._own(code, ctype, b, more)

    def do_POST(self):
        if not self.path.startswith("/drive-"):
            return super().do_POST()
        b = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.path == "/drive-say":
            if not came.is_set():
                said.extend(json.loads(b))
                came.set()
        else:
            DO[self.path.rpartition("/")[2]]()
        self.send_response(204)
        self.end_headers()


server = den.Page(("127.0.0.1", 0), Box)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_address[1]}"
run = [chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-first-run", "--password-store=basic", "--hide-scrollbars"]
p = subprocess.Popen([*run, "--window-size=1280,900", f"--user-data-dir={scratch / 'browser'}", "--remote-debugging-port=0", f"{base}/?drive=1"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
came.wait(150)
p.terminate()
p.wait()
ok(bool(said), "the browser said what it saw")
for good, what, why in said:
    ok(good, what, why)
ok((den.mates()[M].get("kinds") or {}) == {"schlange/index.html": "learn"} and [den.persons()["p2"][k] for k in ("play", "play_each", "messages")] == [45, 2, 60], "and it stands in the box as it was set", (den.mates()[M], den.persons()["p2"]))
# pictures, without signing in: who looks is said here
den.set_kind(M, {"file": "schlange/index.html", "kind": None})
who = ["p2"]
for w in ("p1", "p2"):
    den.set_own(w, {"look": look})
den.signed_in_as = lambda device: who[0]
shots = [("game", "390,844", "p2", f"/?play={PAGE}", lambda: leave(95)), ("over", "390,844", "p2", f"/?play={PAGE}", lambda: leave(-1200)), ("day", "844,390", "p2", f"/?play={PAGE}", lambda: leave(0, "day")),
         ("list", "390,1500", "p1", f"/?view=helfer&h={M}", lambda: None), ("family", "1280,1500", "p1", "/?view=familie", lambda: None), ("family390", "390,2400", "p1", "/?view=familie", lambda: None)]
for name, size, who[0], url, first in shots:
    first()
    subprocess.run([*run, f"--window-size={size}", f"--user-data-dir={scratch / 'browser' / name}", "--virtual-time-budget=6000", f"--screenshot={scratch / (name + '.png')}", base + url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    ok((scratch / (name + ".png")).is_file(), f"a picture: {name}.png")
print(f"\nchecks: {checks[0]}  problems: {len(bad)}", flush=True)
os._exit(1 if bad else 0)
