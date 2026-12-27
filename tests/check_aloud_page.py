# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try the reading aloud (ticket 42) as it is used: the real page in a real browser, the real server behind it on a free port of this
computer, pretend Mates and no AI program. In place of the browser's voice stands one that writes down what it was given to say, and
behaves as the browsers do: silent before the first tap, one piece after the other. A box with one person: off from the start,
switched on under Settings; what is read and what is not; again, stop, quiet; the microphone; a device without a voice. In a family
each person's frame says it: tests/check_persons.py, tests/check_family_page.py.
usage: python3 tests/check_aloud_page.py <apps/den folder> <empty scratch folder> [language] [look: d or c]      needs google-chrome
It leaves pictures of the page in the scratch folder (wide.png, narrow.png, settings.png). Required at the end of the last line: "problems: 0"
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


den.installed = lambda h: True
den.signed_in = lambda h: True
den.opencode_models = lambda refresh=True: []
den.claude_models = lambda refresh=True: [{"value": "sonnet", "name": "Sonnet 5.6"}]
den.vibe_models = lambda small=False: []
den.ts_status = lambda: {"available": False, "state": "missing"}
den.save_settings({"language": language})
ok(den.settings()["aloud"] is False, "a new box reads nothing aloud")
ok(den.save_settings({"aloud": "yes"})["aloud"] is False and den.save_settings({"aloud": True})["aloud"] is True and den.save_settings({"language": language})["aloud"] is True and den.save_settings({"aloud": False})["aloud"] is False, "the setting takes yes and no, and is kept")
for name in ("concierge", "garten"):
    subprocess.run(["den-spawn", name, "claude", "Hilft im Garten."], check=True, capture_output=True, stdin=subprocess.DEVNULL)
    den.set_loop(beasts / name, False)
LONG = " ".join(f"Das ist der Satz Nummer {i}, und er sagt etwas ueber Tomaten." for i in range(1, 13))
ANSWERS = ["## Hallo!\n\nDie **Tomaten** brauchen *Wasser* 🍅. Mehr steht auf https://example.org/tomaten und in `work/plan/index.html`.\n\n- morgens giessen\n- abends schauen\n\n```\ncode = 1\n```\n\nBis 3.5 Liter am Tag.",
           LONG, "Kurz.", "Vier.", "Fuenf.", "Sechs.", "Sieben.", "Acht."]

VOICE = r"""<script>
(function () {
  var V = window.__voice = {said: [], refuse: true, voices: [{lang: "de_DE", name: "x"}, {lang: "en-US", name: "y"}, {lang: "fr-FR"}, {lang: "es-ES"}, {lang: "it-IT"}], queue: [], now: null, hold: false};
  function U(text) { this.text = text; this.volume = 1; } window.SpeechSynthesisUtterance = U;
  document.addEventListener("click", function () { V.tapped = true; }, true);
  function next() { if (V.now || !V.queue.length) return; var u = V.now = V.queue.shift(); setTimeout(function () { if (V.now !== u) return; if (u.onstart) u.onstart({}); V.tick = function () { if (V.now !== u) return; V.now = null; if (u.onend) u.onend({}); next(); }; if (!V.hold) setTimeout(V.tick, 15); }, 5); }
  Object.defineProperty(window, "speechSynthesis", {configurable: true, value: {
    get speaking() { return !!V.now; }, get pending() { return V.queue.length > 0; }, getVoices: function () { return V.voices; },
    speak: function (u) { if (V.refuse && !V.tapped) { setTimeout(function () { if (u.onerror) u.onerror({error: "not-allowed"}); }, 0); V.refused = (V.refused || 0) + 1; return; } if (u.volume) V.said.push({text: u.text, lang: u.lang}); else V.opened = (V.opened || 0) + 1; V.queue.push(u); next(); },
    cancel: function () { var q = V.queue.concat(V.now ? [V.now] : []); V.queue = []; V.now = null; V.cancelled = (V.cancelled || 0) + 1; q.forEach(function (u) { setTimeout(function () { if (u.onerror) u.onerror({error: "interrupted"}); }, 0); }); }}});
  function R() {} R.prototype = {start: function () { window.__mic = this; }, stop: function () { var me = this; setTimeout(function () { me.onend(); }, 5); }, abort: function () {}}; window.SpeechRecognition = window.webkitSpeechRecognition = R;
})();
</script>"""

DRIVE = r"""<script>
(async function () {
  var role = new URLSearchParams(location.search).get("drive"), out = [], V = window.__voice, wait = function (ms) { return new Promise(function (r) { setTimeout(r, ms || 60); }); };
  if (!role) return;
  window.addEventListener("error", function (e) { if (e.message) say(false, "script error: " + e.message + " @" + e.lineno); }); window.addEventListener("unhandledrejection", function (e) { say(false, "rejection: " + (e.reason && e.reason.stack || e.reason)); });
  function say(ok, what, said) { out.push([!!ok, what, ok ? "" : String(said === undefined ? "" : said)]); }
  async function until(f, what, ms) { var t0 = Date.now(); while (Date.now() - t0 < (ms || 10000)) { try { if (f()) { say(true, what); return true; } } catch (e) {} await wait(40); } say(false, what, "not in time: " + JSON.stringify(V.said.slice(-4))); return false; }
  function press(s, what) { var e = typeof s === "string" ? $(s) : s; if (!e || e.disabled || !e.getClientRects().length) { say(false, "there to press: " + (what || s)); return; } e.click(); }
  var words = function () { return V.said.map(function (x) { return x.text; }).join(" | "); }, clear = function () { V.said = []; }, quietly = function () { return !V.now && !V.queue.length && !ALOUD.now; };
  async function ask(q) { $("#say").value = q; $("#composer").requestSubmit(); await until(function () { return !SENT && LIVE.talk.length && LIVE.talk[LIVE.talk.length - 1].q.trim() === q; }, "sent: " + q); }
  async function answer() { await fetch("/drive-answer", {method: "POST"}); await loadTalk(false); await wait(120); }
  try {
    await until(function () { return S && S.agents.length === 2; }, "the page is there"); if ($(".dlg")) dropDialog(); await showAgent("garten", "talk"); await wait(150);
    await ask("Eins?"); await answer(); say(!V.said.length && !V.opened && $("#hv-aloud").hidden && !$(".again"), "off from the start: nothing is read, and the chat shows nothing of it", words());
    go("einstellungen", null, true); await wait(60); say(!$("#aloudcard").hidden && $("#aloudcard").textContent.indexOf(t("al_p")) >= 0 && $('#aloudseg [data-v="false"]').getAttribute("aria-pressed") === "true", "a box with one person has it under Settings, off");
    V.tapped = false; press('#aloudseg [data-v="true"]', "read aloud"); await until(function () { return S.settings.aloud === true && $('#aloudseg [data-v="true"]').getAttribute("aria-pressed") === "true"; }, "switched on"); await wait(80);
    await showAgent("garten", "talk"); await wait(200); say(!V.said.length && !$("#hv-aloud").hidden && $("#hv-aloud").getAttribute("aria-pressed") === "true" && $$(".again").length === 1, "on: the chat has the loudspeaker; what stood there before is not read", words());
    press(".again", "read this one"); await until(function () { return V.said.length && quietly(); }, "an answer is read when one asks for it"); var W = words();
    say(/Hallo!/.test(W) && /Tomaten brauchen Wasser\./.test(W) && /morgens giessen/.test(W) && /Bis 3\.5 Liter am Tag\./.test(W) && !/[*#`🍅]|https|example|index\.html|code|(^|\| )-/.test(W) && W.indexOf("Eins?") < 0, "as a person would read it: no signs, no address, no path, no code, no emoji, not the question", W);
    say(V.said.every(function (x) { return x.lang === MIC_LANG[S.settings.language.toLowerCase()]; }), "in the page's language", JSON.stringify(V.said[0]));
    clear(); await ask("Zwei?"); await answer(); await until(function () { return V.said.length > 3 && quietly(); }, "a new answer is read by itself"); say(V.said.every(function (x) { return x.text.length <= ALOUD_PART; }) && V.said.map(function (x) { return x.text; }).join(" ") === LIVE.talk[1].a.trim(), "a long one in pieces, every word of it once", words());
    clear(); await loadTalk(false); await loadTalk(false); await wait(100); say(!V.said.length, "and only once");
    V.hold = true; press($$(".again")[1], "again"); await until(function () { return V.now && $$(".again")[1].classList.contains("on") && $("#hv-aloud").classList.contains("on"); }, "while it reads both loudspeakers show it"); say($$(".again")[1].title === t("al_stop"), "and the small one stops it"); press($$(".again")[1], "stop"); await wait(60); say(quietly() && !$(".again.on"), "it is quiet");
    press($$(".again")[1], "again"); await until(function () { return V.now; }, "it reads"); await ask("Drei?"); say(quietly(), "who sends the next message is done listening"); V.hold = false; clear();
    press("#hv-aloud", "quiet"); say($("#hv-aloud").getAttribute("aria-pressed") === "false" && $("#hv-aloud").title === t("al_loud"), "the loudspeaker off"); await answer(); say(!V.said.length && $$(".again").length === 3, "a new answer is not read then", words()); press("#hv-aloud", "loud"); await wait(60); say(!V.said.length && localStorage.getItem("den-quiet") === "0", "on again, it does not catch up on what was missed");
    await ask("Vier?"); micStart(); say(!!MIC, "the microphone listens"); await answer(); say(!V.said.length, "it does not talk into the microphone"); micStop(); await until(function () { return /Vier\./.test(words()); }, "but afterwards"); await until(quietly, "and is quiet again");
    clear(); await ask("Fuenf?"); go("start", null, true); await fetch("/drive-answer", {method: "POST"}); await wait(100); say(!V.said.length, "elsewhere on the page nothing is read"); await showAgent("garten", "talk"); await until(function () { return /Fuenf\./.test(words()); }, "back at the Mate: the answer that came meanwhile"); await until(quietly, "read to its end");
    clear(); await ask("Sechs?"); ALOUD.open = false; V.tapped = false; await answer(); say(!V.said.length && !V.refused, "a page nobody has tapped yet does not try to speak"); $("#msgs").click(); await until(function () { return /Sechs\./.test(words()); }, "the first tap lets it"); await until(quietly, "to its end");
    clear(); await ask("Sieben?"); V.tapped = false; await answer(); say(V.refused > 0 && !V.said.length, "the browser refuses"); $("#msgs").click(); await until(function () { return /Sieben\./.test(words()); }, "the next tap makes up for it"); await until(quietly, "to its end");
    clear(); V.voices = [{lang: "ja-JP"}]; await ask("Acht?"); await answer(); say(!V.said.length && $("#saynote").textContent === t("al_novoice"), "a device without a voice for the language says so", $("#saynote").textContent);
    say($$("#hv-aloud,.again").every(function (e) { var r = e.getBoundingClientRect(); return r.width >= 24 && r.height >= 24 && e.getAttribute("aria-label"); }) && document.documentElement.scrollWidth <= innerWidth, "every button can be hit and has a name, and nothing is wider than the screen");
    go("hilfe", null, true); await wait(60); say($("#help").innerHTML.indexOf(t("q35")) >= 0, "the help says how");
  } catch (e) { say(false, "the run stopped: " + (e.stack || e)); }
  await fetch("/drive-say", {method: "POST", body: JSON.stringify(out)});
})();
</script></body>"""

said, came, turn = [], threading.Event(), iter(ANSWERS)


class Box(den.H):
    def _own(self, code, ctype, b, more=None):
        if ctype.startswith("text/html") and b"</body>" in b:
            b = b.replace(b"<head>", b"<head>" + VOICE.encode(), 1).replace(b"</body>", DRIVE.encode())
        super()._own(code, ctype, b, more)

    def do_POST(self):
        if self.path in ("/drive-say", "/drive-answer"):
            b = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if self.path == "/drive-say":
                said.extend(json.loads(b))
                came.set()
            else:
                for m in den.open_messages(beasts / "garten"):
                    (beasts / "garten/talk/outbox" / m).write_text(next(turn) + "\n")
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
came.wait(120)
p.terminate()
p.wait()
ok(bool(said), "the browser said what it saw")
for good, what, why in said:
    ok(good, what, why)
for name, size, where in (("wide", "1280,1000", "helfer&h=garten"), ("narrow", "390,844", "helfer&h=garten"), ("settings", "1280,1000", "einstellungen")):
    subprocess.run([*run, f"--window-size={size}", f"--user-data-dir={scratch / 'browser' / name}", "--virtual-time-budget=7000", f"--screenshot={scratch / (name + '.png')}", f"{base}/?view={where}&look={look}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
print(f"\nchecks: {checks[0]}  problems: {len(bad)}", flush=True)
os._exit(1 if bad else 0)
