# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try a Mate's routines (ticket 20) on the page as a person uses them: the real page in a real browser, the real server behind it with its own loop, and in
place of an AI program a function that goes through the planner's routine by the box's own command. The person starts it in the Mate's card, sees above the
conversation where it stands, wants a change, says yes by the button under the question, says that the cooking is done, answers the last question, and it has
ended. A Mate that stops halfway is sent on by the box, and then by the person's button. One that is going is ended, after a question. The start page says
where one stands. The server's part one by one: tests/check_routine.py.
usage: python3 tests/check_routine_page.py <apps/den folder> <empty scratch folder> [language] [look: d or c]      needs google-chrome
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
for k in ("DEN_OPENCODE_MODEL", "DEN_CLAUDE_MODEL", "DEN_VIBE_MODEL", "DEN_PASSWORD", "DEN_LANGUAGE", "DEN_AGENT", "DEN_WORD"):
    os.environ.pop(k, None)
sys.dont_write_bytecode = True
sys.path.insert(0, str(app / "server"))
import den  # noqa: E402

bad, checks = [], [0]


def ok(cond, what, said=""):
    checks[0] += 1
    print(("ok   " if cond else "FAIL ") + what + ("" if cond or said == "" else "   | " + " ".join(str(said).split())[:600]), flush=True)
    if not cond:
        bad.append(what)


den.installed = den.signed_in = lambda h: True
den.opencode_models = lambda refresh=True: ["opencode/deepseek-v4.1-flash-free"]
den.claude_models = lambda refresh=True: [{"value": "sonnet", "name": "Sonnet 5.6"}]
den.vibe_models = lambda small=False: ["mistral-5-0-flash"]
den.model_window = lambda m, fetch=True: None
den.ts_status = lambda: {"available": False, "state": "missing"}
LAZY = [0]      # so many runs do nothing for the routine


def says(name, *words):
    d = den.agent_dir(name)
    den.WORDS["w"] = {"mate": name, "who": den.runner_of(d)[0], "uid": 5, "hops": 0, "asked": 0, "sent": 0}
    return den.answered(json.dumps({"word": "w", "do": ["routine", *words]}).encode(), 5)


def run_harness(harness, prompt, cwd, agent="test", **kw):
    """The Mate: it goes by what the box tells it and nothing else."""
    time.sleep(1.2)
    text, last = "ok", (den.letter(cwd / "talk" / "inbox" / den.open_messages(cwd)[-1])).lower()
    for _ in range(6):
        g = den.ROUTINE.going(cwd, "week")
        if not g:
            break
        n, kind = g["at"], den.ROUTINE.turn(g)["kind"]
        if LAZY[0]:
            LAZY[0] -= 1
            text = "Ich bin gleich so weit."
            break
        if kind == "yes" and "fisch" in last:
            says(agent, "back", "week", "2")
            last = ""
        elif kind == "" or n == 1:
            says(agent, "done", "week", str(n))
        elif kind == "ask" and "error" not in (r := says(agent, "done", "week", str(n))) and not r.get("err"):
            text = "Danke, das merke ich mir."
        else:
            text = {"yes": "Montag Nudeln, Dienstag Suppe.\n\nQUESTION: Passt der Entwurf so?", "person": "Die Rezepte und die Liste sind da. Guten Appetit.", "ask": "QUESTION: Wie war die Woche?"}[kind]
            break
    for m in den.open_messages(cwd):
        (cwd / "talk" / "outbox" / m).write_text(text + "\n")
    return {"ok": True, "text": text, "usd": 0.0, "secs": 1, "run": "", "session_id": "s1", "context_tokens": 1000, "window": 200000, "problem": None, "model": ""}


den.run_harness = run_harness
den.APART["why"] = ""
den.keeper = lambda req, fds=(), secs=60: ({"home": str(scratch), "uid": 5, "way": "landlock", "why": "", "rights": True}, type("C", (), {"close": lambda s: None})(), None)

DRIVE = r"""<script>
(async function () {
  var q = new URLSearchParams(location.search), role = q.get("drive"), out = [], wait = function (ms) { return new Promise(function (r) { setTimeout(r, ms || 60); }); };
  if (!role) return;
  try { localStorage.setItem("den-look-asked", "1"); } catch (e) {}
  window.addEventListener("error", function (e) { say(false, "script error: " + e.message + " @" + e.lineno); }); window.addEventListener("unhandledrejection", function (e) { say(false, "rejection: " + (e.reason && e.reason.stack || e.reason)); });
  function say(ok, what, said) { out.push([!!ok, what, ok ? "" : String(said === undefined ? "" : said)]); }
  async function until(f, what, ms) { var t = Date.now(); while (Date.now() - t < (ms || 15000)) { try { if (f()) { say(true, what); return true; } } catch (e) {} await wait(80); } say(false, what, "not in time: " + ($("#hv-runs") || {}).innerText + " / " + ($("#skills") || {}).innerText); return false; }
  function press(s, what) { var e = typeof s === "string" ? $(s) : s; if (!e || e.disabled || !e.getClientRects().length) { say(false, "there to press: " + (what || s)); return false; } e.click(); return true; }
  var at = function () { var g = (liveOf("nutrition").routines || [])[0]; return g ? g.at : 0; }, runs = function () { return $("#hv-runs").innerText; }, still = function () { return !SENT && !liveOf("nutrition").open && !liveOf("nutrition").busy; };
  var seen = function (el) { return el && !el.hidden && el.getClientRects().length > 0; };
  try {
    await until(function () { return S && S.agents.length === 2; }, "the page is there"); go("helfer", "nutrition", true);
    if (role === "way") {
      await until(function () { return seen($("#skills")) && $('#skills [data-act="rtstart"]'); }, "the card has the routine with a button to begin it");
      var title = raw("rt_own_nutrition_week"); say($("#skills h3").textContent === t("rt_h") && $("#skills .rtlist").innerText.indexOf(title) >= 0, "under its name in the person's language", $("#skills").innerText);
      say($("#skills .rtlist").innerText.indexOf(t("rt_sum", {n: 6, y: 4})) >= 0, "with how many steps, and how many are the person's", $("#skills .rtlist").innerText); say(!seen($("#hv-runs")), "nothing stands above the conversation");
      press('#skills [data-act="rtstart"]', "start"); await until(function () { return at() >= 1 && seen($("#hv-runs")); }, "it is going, and stands above the conversation");
      say($("#msgs").innerText.indexOf(raw("rt_said_start").replace("{name}", title)) >= 0, "the person's words stand in the conversation", $("#msgs").innerText); say(!$("#hv-runs button"), "no button while the Mate works", runs());
      await until(function () { return at() === 3 && still() && $("#ask-open"); }, "it comes to the person's yes"); say(runs().indexOf(t("rt_step", {n: 3, of: 6})) >= 0 && runs().indexOf(raw("rt_own_nutrition_week_3")) >= 0 && runs().indexOf(t("rt_turn")) >= 0, "which step it is, and whose turn", runs());
      say($("#ask-open [data-act='rtyes']") && $("#ask-open [data-act='rtchange']") && !$("#hv-runs button"), "the buttons stand under the question, once"); say($$("#hv-runs .rtrun-b i").length === 6 && $$("#hv-runs .rtrun-b .ok").length === 2 && $$("#hv-runs .rtrun-b .now").length === 1, "the bar shows it");
      await until(function () { return $$("#skills .rtsteps li").length === 6 && $("#skills .rtsteps .now").innerText.indexOf(raw("rt_own_nutrition_week_3")) >= 0; }, "the card shows its steps"); say(!$('#skills [data-act="rtstart"]'), "and no second start");
      await shot("yes"); press('#ask-open [data-act="rtchange"]', "change something"); say(document.activeElement === $("#say") && $("#say").placeholder === raw("rt_change_ph"), "a change is written", $("#say").placeholder);
      $("#say").value = "Am Dienstag lieber Fisch."; $("#composer").requestSubmit(); await wait(100); say(!$("#hv-runs button") && $("#say").placeholder !== raw("rt_change_ph"), "sent, no button is left"); await wait(1500); await until(function () { return at() === 3 && still() && $("#ask-open [data-act='rtyes']"); }, "the Mate asks again");
      go("start", null, true); await wait(200); say($("#hlist").innerText.indexOf(title + ": " + t("rt_step", {n: 3, of: 6})) >= 0, "the start page says where it stands", $("#hlist").innerText); go("helfer", "nutrition", true); await until(function () { return $("#ask-open [data-act='rtyes']"); }, "back at the question");
      press('#ask-open [data-act="rtyes"]', "yes"); await until(function () { return at() === 5 && still() && $("#hv-runs [data-act='rtyes']"); }, "with the yes it goes on, to the step that the person does"); say($("#msgs").innerText.indexOf(raw("rt_said_yes")) >= 0, "the yes stands in the conversation");
      say($("#hv-runs [data-act='rtyes']").textContent === t("rt_done") && !$("#ask-open") && stateOf(liveOf("nutrition")) === "rest", "a button says that it is done, and nothing is asked", runs()); await shot("person");
      press("#hv-runs [data-act='rtyes']", "done"); await until(function () { return at() === 6 && still() && $("#ask-open"); }, "it asks how it was"); say($("#msgs").innerText.indexOf(raw("rt_said_done").replace("{step}", raw("rt_own_nutrition_week_5"))) >= 0, "the person's word names the step", $("#msgs").innerText); say(!$("#ask-open button[data-act]") && !$("#hv-runs button"), "an answer in words has no button");
      $("#say").value = "Gut, nur zu viel Reis."; $("#composer").requestSubmit(); await until(function () { return at() === 0 && still() && !seen($("#hv-runs")); }, "after the last step nothing stands above the conversation"); await until(function () { return $('#skills [data-act="rtstart"]'); }, "and the card offers it anew");
    }
    if (role === "stands") {
      await until(function () { return $('#skills [data-act="rtstart"]'); }, "the card is there"); press('#skills [data-act="rtstart"]', "start"); await wait(1500);
      await until(function () { return at() === 2 && still() && $("#hv-runs [data-act='rtgo']"); }, "a Mate that stops halfway is sent on, and then the person has a button", 40000);
      say($$("#msgs .msg.peer").filter(function (e) { return e.innerText.indexOf(raw("rt_goes").replace("{name}", raw("rt_own_nutrition_week")).replace("{n}", 2).replace("{of}", 6)) >= 0; }).length === 2, "twice the box sent it on, said in the person's language", $("#msgs").innerText); await shot("stands");
      press("#hv-runs [data-act='rtgo']", "go on"); await until(function () { return at() === 3 && still() && $("#ask-open"); }, "then it goes on");
      press('#skills [data-act="rtend"]', "end"); say(at() === 3 && $("#skills .ksure") && document.activeElement === $('#skills [data-act="rtcancel"]'), "one question before it is ended"); press('#skills [data-act="rtcancel"]', "cancel"); say($('#skills [data-act="rtend"]') && at() === 3, "not ended");
      press('#skills [data-act="rtend"]', "end"); press('#skills [data-act="rtstop"]', "really"); await until(function () { return at() === 0 && !seen($("#hv-runs")) && $('#skills [data-act="rtstart"]'); }, "ended");
    }
  } catch (e) { say(false, "the script stopped: " + (e.stack || e)); }
  async function shot(name) { await wait(300); await fetch("/shot", {method: "POST", body: JSON.stringify({name: name, html: "<!doctype html>" + document.documentElement.outerHTML.replace(/<script[\s\S]*?<\/script>/g, ""), dark: 0})}); }
  await fetch("/said", {method: "POST", body: JSON.stringify(out)});
})();
</script>"""
said, came = [], threading.Event()


class Box(den.H):
    """The box, with the script at the end of its page, and two addresses for what the script says."""

    def _own(self, code, ctype, b, more=None):
        if ctype.startswith("text/html") and b"</body>" in b:
            i = b.rindex(b"</body>")
            b = b[:i] + DRIVE.encode() + b[i:]
        return super()._own(code, ctype, b, more)

    def do_POST(self):
        if self.path not in ("/said", "/shot"):
            return super().do_POST()
        got = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/shot":
            (scratch / f"{got['name']}.html").write_text(got["html"].replace("/fonts/", f"file://{app}/server/static/fonts/"))
        else:
            said.extend(got)
            came.set()
        self.send_response(204)
        self.end_headers()


server = den.Page(("127.0.0.1", 0), Box)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_address[1]}"


def browser(role, secs=150):
    came.clear()
    said.clear()
    p = subprocess.Popen([chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-first-run", "--password-store=basic", "--window-size=1280,1000", f"--user-data-dir={scratch / 'browser' / role}", "--remote-debugging-port=0",
                          f"{base}/?drive={role}&look={look}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        came.wait(secs)
    finally:
        p.terminate()
        p.wait(20)
    if not said:
        ok(False, f"{role}: the browser said nothing")
    for good, what, why in said:
        ok(good, what, why)


try:
    for m, job in (("concierge", ""), ("nutrition", "")):
        subprocess.run(["den-spawn", m, "claude", job or "x"], check=True, capture_output=True, stdin=subprocess.DEVNULL)
    den.save_settings({"language": language, "look": look})
    threading.Thread(target=den.loop_thread, daemon=True).start()
    browser("way")
    nu = beasts / "nutrition"
    ok(den.ROUTINE.state(nu)["ended"][-1]["how"] == "done" and not den.ROUTINE.going(nu), "on the disk it has ended too", den.ROUTINE.state(nu))
    LAZY[0] = 0
    real = run_harness

    def lazy_at_two(harness, prompt, cwd, agent="test", **kw):
        g = den.ROUTINE.going(cwd, "week")
        if g and g["at"] == 1:
            says(agent, "done", "week", "1")
            LAZY[0] = 3
        return real(harness, prompt, cwd, agent, **kw)

    den.run_harness = lazy_at_two
    browser("stands")
    ok(den.ROUTINE.state(nu)["ended"][-1]["how"] == "stopped", "and stopped is kept as that")
    for f in sorted(scratch.glob("*.html")):
        for size, name in (("1280,1500", ""), ("390,844", "_phone")):
            subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", f"--window-size={size}", f"--screenshot={f.with_suffix('')}{name}.png", f"file://{f}"], capture_output=True, timeout=60)
finally:
    server.shutdown()
print(f"\nchecks: {checks[0]}  problems: {len(bad)}", flush=True)
os._exit(1 if bad else 0)
