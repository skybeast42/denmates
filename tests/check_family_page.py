# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try the page of a family (ticket 29, part 3) as it is used: the real page in a real browser, the real server behind it on a
free port of this computer, and a pretend keeper as in check_persons.py (it makes and moves folders and starts nothing).
A box with one person becomes a family by the page; a second browser, which knows nothing, is a child's device: a wrong
PIN, the right one, a message to its own Mate, everything else refused, also by hand past the page; the admin reads along
and changes the frame; a link to a Mate's page asks who one is and then leads there; signed out. Then he opens a Mate of his own to the
others: she asks, he says yes, she reads the answer and nothing of his; and he gives one to the whole family (ticket 46).
Each device is a browser of its own (a profile in the scratch folder). It opens the page as anybody would, and a script that
the pretend box adds at the end of the page presses what a person presses and says what it saw. tests/page_stub.py
--family=... has the exercise of every control, in both looks and all languages; this one holds the page against the server.
usage: python3 tests/check_family_page.py <apps/den folder> <empty scratch folder> [language]      needs google-chrome
Required at the end of the last line: "problems: 0"
"""
import contextlib, json, os, re, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path

app, scratch, language = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), (sys.argv[3:] or ["Deutsch"])[0]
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


# ---------- the pretend keeper, and what the box would ask the net for ----------
class Conn:
    def close(self):
        pass


def keeper(req, fds=()):
    if req["do"] == "way":
        return {"way": "landlock", "why": "", "rights": True}, Conn(), None
    if req["do"] == "person":
        with contextlib.suppress(FileExistsError):
            os.makedirs(beasts / req["place"])
    elif req["do"] == "move":
        time.sleep(0.4)   # the page waits meanwhile
        os.rename(beasts / req["mate"], beasts / req["place"] / req["mate"])
    return {}, Conn(), None


den.keeper = keeper
den.installed = lambda h: True
den.signed_in = lambda h: True
den.opencode_models = lambda refresh=True: ["opencode/deepseek-v4.1-flash-free", "openai/gpt-5.5"]
den.claude_models = lambda refresh=True: [{"value": "sonnet", "name": "Sonnet 5.6"}, {"value": "opus", "name": "Opus 5.6"}]
den._CL_MODELS["list"] = den.claude_models()
den.vibe_models = lambda small=False: ["mistral-5-0-flash"]
den.model_window = lambda m, fetch=True: None
den.ts_status = lambda: {"available": False, "state": "missing"}


def mate(where, listed=True, **said):
    d = beasts / where
    for sub in ("talk/inbox", "talk/outbox", "work"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    (d / "AGENTS.md").write_text("x")
    (d / "ROLE.md").write_text("# x\n\n## Job\n\nDoes something.\n")
    (d / "beast.toml").write_text('harness = "opencode"\nloop = false\n')
    if listed and den.persons():
        den.set_mate(where, said)
    return d


DRIVE = r"""<script>
(async function () {
  var q = new URLSearchParams(location.search), role = q.get("drive"), out = [], wait = function (ms) { return new Promise(function (r) { setTimeout(r, ms || 60); }); };
  if (!role) return;
  try { localStorage.setItem("den-look-asked", "1"); } catch (e) {}   // a device that was offered the look before
  window.addEventListener("error", function (e) { say(false, "script error: " + e.message + " @" + e.lineno); }); window.addEventListener("unhandledrejection", function (e) { say(false, "rejection: " + (e.reason && e.reason.stack || e.reason)); });
  function say(ok, what, said) { out.push([!!ok, role + ": " + what, ok ? "" : String(said === undefined ? "" : said)]); }
  async function until(f, what, ms) { var t = Date.now(); while (Date.now() - t < (ms || 8000)) { try { if (f()) { say(true, what); return true; } } catch (e) {} await wait(80); } say(false, what, "not in time"); return false; }
  function press(s, what) { var e = typeof s === "string" ? $(s) : s; if (!e || e.disabled || !e.getClientRects().length) { say(false, "there to press: " + (what || s)); return false; } e.click(); return true; }
  async function status(method, path, body) { var r = await fetch(path, method === "GET" ? {} : {method: method, headers: {"Content-Type": "application/json", "X-Den": "1"}, body: JSON.stringify(body || {})}); return r.status; }
  async function signIn(who, pin) { press('#who [data-door="' + who + '"]', "the door of " + who); await wait(80); pin.split("").forEach(function (d) { press('#who [data-digit="' + d + '"]', "a key"); }); await wait(60); press('#who [data-act="pingo"]', "done"); }
  var names = function () { return S.agents.map(function (a) { return a.name; }); };
  var ROLES = {
    setup: async function () {
      await until(function () { return S && S.agents.length === 4; }, "a box with one person, four Mates"); say(!S.me && $("#fam-chip").hidden, "nothing of a family");
      go("einstellungen", null, true); await wait(100); press('#fam-way button', "set up for the family"); await wait(100);
      $("#su-you").value = "Paul"; $("#su-youpin").value = "7391"; $("#su-name").value = "Mia"; $("#su-pin").value = "2468"; $("#su-form").requestSubmit(); await wait(200);
      say(!!$("#movedlg"), "the page waits while the box moves house"); await until(function () { return S && S.me && S.me.admin; }, "then it is a family and this device the admin's", 40000);
      say(view === "familie" && !$(".dlg"), "its page is open", view); say(S.persons.map(function (p) { return p.name; }).join() === S.persons[0].name + ",Paul,Mia", "the family itself, Paul and Mia live here", JSON.stringify(S.persons));
      say(names().indexOf("@Paul/garten") >= 0 && names().some(function (n) { return /^@[^/]+\/nutrition$/.test(n) && placeOf(n) !== "@Paul"; }) && names().indexOf("nutrition") < 0, "the planner is the family's, the others are his", names().join());
      await until(function () { return $('#v-familie [data-person="p2"]'); }, "Mia stands in the list"); press('#v-familie [data-person="p2"]', "Mia"); await wait(150);
      press('#v-familie [data-fset="messages"], #v-familie [data-fstep="messages"][data-d="-1"]', "fewer messages"); await until(function () { return FAM.persons.p2.messages === 30; }, "the frame is kept: 30 messages a day");
      press('#v-familie [data-fmodel="opencode:"]', "one model"); await until(function () { return FAM.persons.p2.models.join() === "opencode:"; }, "and the one model"); $("#fv-words").value = "Keine Gruselgeschichten."; $("#fv-words").dispatchEvent(new Event("input", {bubbles: true})); press('#v-familie [data-act="famwords"]', "the words"); await until(function () { return FAM.persons.p2.words === "Keine Gruselgeschichten."; }, "and the words");
      press('#v-familie [data-act="famadd"]', "add somebody"); await wait(100); $("#fv-name").value = "Ben"; $("#fv-pin").value = "4444"; $("#fv-new").requestSubmit(); await until(function () { return FAM.persons.p3 && FAM.persons.p3.name === "Ben"; }, "Ben is there too", 20000);
      go("start", null, true); await wait(300); say($$("#scene-wide .room:not(.empty)").length === S.agents.length, "the picture has a room for each Mate", $$("#scene-wide .room").length); await fetch("/drive-ready", {method: "POST"}); },
    child: async function () {
      await until(function () { return whoAt && $$("#who .door").length === 3; }, "a new device: three doors, nothing else"); say(!S && !$("#hlist").innerHTML, "no word of who lives behind them"); say(await status("GET", "/api/state") === 401 && await status("GET", "/api/family") === 401, "nor by hand");
      await signIn("p2", "1111"); await until(function () { return $("#pin-say") && $("#pin-say").textContent === t("fm_pin_wrong_n", {n: 4}); }, "a wrong PIN: how many tries are left"); await wait(100);
      "2468".split("").forEach(function (d) { press('#who [data-digit="' + d + '"]', "a key"); }); press('#who [data-act="pingo"]', "done"); await until(function () { return S && S.me && S.me.who === "p2"; }, "the right one opens her page");
      say(kid() && document.documentElement.classList.contains("together") && !whoAt, "it is a child's page"); say(S.persons.every(function (p) { return p.who === "p2" || p.kind === "family"; }) && S.others.length === 0 && names().every(function (n) { return n.indexOf("@Mia/") === 0 || common(n); }), "only what is hers", names().join());
      var mine = names().filter(function (n) { return n === "@Mia/schule"; })[0]; await showAgent(mine, "talk"); await wait(300); say($(".liest").textContent.indexOf(t("fm_reads", {name: "Paul"})) >= 0, "it says that Paul can read along"); $("#say").value = "Was ist 7 mal 8?"; $("#composer").requestSubmit();
      await until(function () { return LIVE.talk.some(function (m) { return m.q.trim() === "Was ist 7 mal 8?"; }) && !SENT; }, "her message is with her Mate");
      go("tuer", mine, true); await wait(200); say($('#v-tuer [data-door-to="all"]').disabled, "her Mate's door opens no further than the frame"); press('#v-tuer [data-door-to="none"]', "nobody"); await until(function () { return S.agents.filter(function (a) { return a.name === mine; })[0].door === "none"; }, "narrower she sets herself");
      var R = {"/api/family": 403, "/api/report": 403, "/api/agents/@Paul/garten/talk": 404, "/api/agents/@Paul/garten/files?path=": 404, "/api/login/claude": 403}; for (var p in R) { var c = await status("GET", p); say(c === R[p], "refused by hand: " + p, c); }
      var W = {"/api/settings": {language: "English"}, "/api/keys": {}, "/api/update": {}, "/api/family/p2/change": {messages: 0}, "/api/family/p1/pin": {pin: "0000"}, "/api/agents/@Paul/garten/message": {text: "x"}, "/api/agents/@Mia/schule/model": {model: "openai/gpt-5.5"}}; for (var w in W) { var d = await status("POST", w, W[w]); say(d === 403 || d === 404, "refused by hand: " + w, d); }
      ["start", "helfer", "einstellungen", "hilfe", "wissen", "flurfunk"].forEach(function (v) { go(v, null, true); }); await wait(500); say($("#offline").hidden, "each of her views holds"); go("einstellungen", null, true); await setLook("c"); await wait(200); say(LOOK === "c", "the look is her own"); await fetch("/drive-ready", {method: "POST"}); },
    admin: async function () {
      await until(function () { return S && S.me && S.me.admin; }, "his device remembers him"); say(LOOK === "d", "her look is not his"); await showAgent("@Mia/schule", "talk"); await wait(400);
      say($$("#msgs .msg.kin .txt").some(function (e) { return e.textContent === "Was ist 7 mal 8?"; }) && $("#msgs .msg.kin .who").textContent === "Mia", "he reads what Mia wrote, as hers", $("#msgs").textContent.slice(0, 200)); say($("#hv-read").textContent.indexOf(t("fm_in_of", {of: ofName("Mia")})) >= 0, "and is told how his words arrive there");
      $("#say").value = "Gut gefragt"; $("#composer").requestSubmit(); await until(function () { return LIVE.talk.some(function (m) { return m.q.trim() === "Gut gefragt"; }) && !SENT; }, "his message is there"); say(!byWho() || $$("#msgs .msg.me .txt").some(function (e) { return e.textContent === "Gut gefragt"; }), "where the box tells who wrote, it is his");
      ["start", "helfer", "familie", "einstellungen", "hilfe", "netzwerk", "wissen", "flurfunk"].forEach(function (v) { go(v, null, true); }); await wait(600); say($("#offline").hidden, "each of his views holds"); go("wissen", null, true); await until(function () { return KNOWN && KNOWN.entries && $("#know3 .know3"); }, "what the Mates know is there"); say($$("#know3 .know3 > .card").length === (S.wishes ? 3 : 1), "with as many levels as the box has", $$("#know3 .know3 > .card").length);
      $("#fk-new").value = "Der Hund heißt Bello."; $("#fk-add").requestSubmit(); await until(function () { return KNOWN.entries.some(function (e) { return e.text === "Der Hund heißt Bello."; }); }, "a note of his is kept");
      go("familie", null, true); await wait(300); press('#v-familie [data-person="p2"]', "Mia"); await wait(100); press('#v-familie [data-act="fampin"]', "a new PIN"); await wait(100); $("#np-pin").value = "1357"; $("form.dlg-box").requestSubmit(); await until(function () { return !$(".dlg") && $("#fv-say") && $("#fv-say").textContent === t("fm_newpin_done"); }, "a new PIN for Mia"); await fetch("/drive-ready", {method: "POST"}); },
    out: async function () { await until(function () { return whoAt; }, "the new PIN has signed her device out"); say(!S && LOOK === "c", "the doors, in the look this device had"); await signIn("p2", "1357"); await until(function () { return S && S.me && S.me.who === "p2"; }, "the new one opens"); await signOut(); await until(function () { return whoAt && !S; }, "she signs out"); say(await status("GET", "/api/state") === 401, "and the box knows it"); },
    opens: async function () {
      await until(function () { return S && S.me && S.me.admin; }, "his device again"); go("tuer", "@Paul/garten", true); await wait(200); var b = function (v) { return $('#v-tuer [data-mset="lets"][data-v="' + v + '"]'); };
      say(b("no") && b("no").getAttribute("aria-pressed") === "true" && $("#v-tuer").textContent.indexOf(t("op_tells", {name: "Garten"})) < 0, "his Mate is his alone"); press(b("ask"), "asks me each time");
      await until(function () { return S.agents.filter(function (a) { return a.name === "@Paul/garten"; })[0].lets.all === "ask" && b("ask").getAttribute("aria-pressed") === "true"; }, "now the others may ask"); say($("#v-tuer").textContent.indexOf(t("op_tells", {name: "Garten"})) > 0, "and the page says what it may tell them"); },
    asks: async function () {
      await until(function () { return whoAt; }, "the doors"); await signIn("p2", "1357"); await until(function () { return S && S.me && S.me.who === "p2"; }, "Mia signs in"); var G = "@Paul/garten~p2", a = S.agents.filter(function (x) { return x.name === G; })[0]; say(!!a && a.how === "ask" && a.of === "Paul", "his Mate stands among hers", names().join());
      await showAgent(G, "talk"); await wait(300); say($("#hv-read").textContent.indexOf(t("fm_reads", {name: "Paul"})) >= 0, "it says that Paul can read along"); $("#say").value = "Wann sind die Erdbeeren reif?"; $("#composer").requestSubmit(); await until(function () { return !SENT && $("#msgs").textContent.indexOf(t("op_waits", {name: "Paul"})) >= 0; }, "her message waits for his yes, and the page says so", 20000);
      say(!$("#msgs .is-work") && stateOf(S.agents.filter(function (x) { return x.name === G; })[0]) !== "work", "nothing seems to work on it");
      var R = {"/api/agents/@Paul/garten/talk": 404, "/api/agents/@Paul/garten~p2/files?path=": 404, "/api/agents/@Paul/finanzen~p2/talk": 404, "/api/agents/@Paul/garten~p3/talk": 404}; for (var p in R) { var c = await status("GET", p); say(c === R[p], "refused by hand: " + p, c); } var d = await status("POST", "/api/asked", {id: G + "/" + LIVE.talk[LIVE.talk.length - 1].id, yes: true}); say(d === 404, "she cannot say yes herself", d); },
    yes: async function () {
      await until(function () { return S && S.me && S.me.admin && $("#fam-wish .wish.asked"); }, "he sees that somebody asks"); say($("#fam-wish .says").textContent === "Wann sind die Erdbeeren reif?" && $("#fam-wish .wish.asked b").textContent === t("op_asks", {who: "Mia", name: "Garten"}), "who, which Mate, and the words", $("#fam-wish").textContent);
      press('#fam-wish [data-act="askedyes"]', "yes"); await until(function () { return !$("#fam-wish .wish.asked"); }, "answered, it is gone"); await showAgent("@Paul/garten", "talk"); await wait(400); say($("#msgs").textContent.indexOf("Erdbeeren") < 0 && $("#hv-guests").textContent.indexOf("Mia") > 0, "it is not in his own conversation, which says that she has one"); $("#guest-fold").open = true; press('#hv-guests [data-act="readguest"]', "hers"); await until(function () { return $("#guestdlg .msgs") && $("#guestdlg .msgs").textContent.indexOf("Erdbeeren") >= 0; }, "he reads it there"); },
    reads: async function () {
      await until(function () { return S && S.me && S.me.who === "p2"; }, "her device"); await showAgent("@Paul/garten~p2", "talk"); await until(function () { return $("#msgs").textContent.indexOf("Mitte Juni.") >= 0; }, "she reads the answer"); say($("main").textContent.indexOf("GEHEIM") < 0 && JSON.stringify(S).indexOf("GEHEIM") < 0, "and nothing of what Paul and it wrote"); },
    gives: async function () {
      await until(function () { return S && S.me && S.me.admin; }, "his device"); go("tuer", "@Paul/finanzen", true); await wait(200); press('#v-tuer [data-act="askgive"]', "to the whole family"); await wait(100); say(!!$("#givedlg"), "asked once"); press('#givedlg [data-act="givego"]', "give"); await until(function () { return cur === "@Familie/finanzen" && !$(".dlg") && S.agents.some(function (a) { return a.name === cur && a.common; }); }, "it is the family's", 20000); say($("#hv-read").textContent.indexOf(t("fm_reads_all")) >= 0, "and its page says that everybody reads along"); },
    then: async function () { await until(function () { return whoAt; }, "a link to a Mate's page asks who one is"); say(THEN === "/m/@Mia/schule/plan/", "and keeps where it led", THEN); await fetch("/drive-say", {method: "POST", body: JSON.stringify(out)}); out = null; await signIn("p2", "1357"); }
  };
  try { await ROLES[role](); } catch (e) { if (out) say(false, "the run stopped: " + (e.stack || e)); }
  if (out) await fetch("/drive-say", {method: "POST", body: JSON.stringify(out)});
})();
</script></body>"""

said, came, opened = [], threading.Event(), []


class Box(den.H):
    """The box's own handler. It adds the driving script to the page, and takes what the script says."""
    def _own(self, code, ctype, b, more=None):
        if ctype.startswith("text/html") and b"</body>" in b:
            b = b.replace(b"</body>", DRIVE.encode())
        super()._own(code, ctype, b, more)

    def do_GET(self):
        if self.path.startswith(("/m/", "/?then=")):
            opened.append(self.path)
        super().do_GET()

    def do_POST(self):
        if self.path in ("/drive-say", "/drive-ready"):
            b = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if self.path == "/drive-say":
                said.extend(json.loads(b))
                came.set()
            self.send_response(204)
            self.end_headers()
            return
        super().do_POST()


server = den.Page(("127.0.0.1", 0), Box)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_address[1]}"


def device(name, path, secs=60, until=None, quiet=False):
    """Open an address in this device's browser and wait for what its script says."""
    came.clear()
    said.clear()
    # password-store: else the browser waits for the desktop's keyring before its first request, up to half a minute
    p = subprocess.Popen([chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-first-run", "--password-store=basic", "--window-size=1280,900", f"--user-data-dir={scratch / 'browser' / name}", "--remote-debugging-port=0", base + path],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        came.wait(secs)
        t = time.time()
        while until and not until() and time.time() - t < 20:
            time.sleep(0.2)
        time.sleep(1)   # the browser writes its cookies to the disk
    finally:
        p.terminate()
        p.wait(20)
    if not said and not quiet:
        ok(False, f"{name}: the browser said nothing")
    for good, what, why in said:
        ok(good, what, why)


try:
    for m in ("concierge", "nutrition", "garten", "finanzen"):
        mate(m)
    den.save_settings({"language": language})
    device("paul", "/?drive=setup")
    ok(den.persons() and den.persons()["p1"]["name"] == "Paul", "the box has it on its disk", den.persons())
    page = mate("@Mia/schule", door="mine") / "work" / "plan"
    page.mkdir()
    (page / "index.html").write_text("<!doctype html><title>Plan</title><body>the-plan")
    device("mia", "/?drive=child")
    ok([f.read_text().strip() for f in (beasts / "@Mia/schule/talk/inbox").glob("*.md")] == ["Was ist 7 mal 8?"], "her message lies with her Mate and nowhere else", list(beasts.glob("*/*/talk/inbox/*.md")))
    device("paul", "/?drive=admin")
    device("mia", "/?drive=out")
    device("guest", "/m/@Mia/schule/plan/", 1, lambda: len(opened) > 1, quiet=True)
    ok(opened[:1] == ["/m/@Mia/schule/plan/"] and opened[1:] and opened[1].startswith("/?then=/m/"), "on a device that nobody has signed in on, a link to a Mate's page leads to the doors", opened)
    opened.clear()
    device("oma", "/?then=/m/@Mia/schule/plan/&drive=then", until=lambda: any(x.startswith("/m/~") for x in opened))
    ok(any(x.startswith("/m/~") and x.endswith("/@Mia/schule/plan/") for x in opened), "signed in, it leads to that page, at an address with a key", opened)
    # a Mate of his own that he opens to the others (ticket 46)
    (beasts / "@Paul/garten/talk/inbox/20260101T000000Z-0001.md").write_text("GEHEIM-gefragt\n")
    (beasts / "@Paul/garten/talk/outbox/20260101T000000Z-0001.md").write_text("GEHEIM-gesagt\n")
    device("paul", "/?drive=opens")
    device("mia", "/?drive=asks")
    room = beasts / "_rooms/p1p2/garten/talk"
    ok(room.parent.is_dir() and not list(room.glob("inbox/*.md")), "what waits for a yes does not lie with the Mate", list(room.rglob("*")))
    device("paul", "/?drive=yes")
    lies = list(room.glob("inbox/*.md"))
    ok([f.read_text() for f in lies] == ["By: Mia\n\nWann sind die Erdbeeren reif?\n"] and len(list(beasts.glob("@Paul/garten/talk/inbox/*.md"))) == 1, "with the yes it lies in her room, under her name", lies)
    for f in lies:
        (room / "outbox").mkdir(exist_ok=True)
        (room / "outbox" / f.name).write_text("Mitte Juni.\n")
    device("mia", "/?drive=reads")
    device("paul", "/?drive=gives")
    ok((beasts / "@Familie/finanzen/AGENTS.md").exists() and not (beasts / "@Paul/finanzen").exists(), "and lies in the family's folder")
finally:
    server.shutdown()
print(f"\nchecks: {checks[0]}  problems: {len(bad)}")
sys.exit(1 if bad else 0)
