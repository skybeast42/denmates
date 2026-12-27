# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try the server's rules of tickets 12 to 15 without a box, a real AI program or a port. Ticket 12: what counts
toward the daily limit, the person's own midnight, a continued Claude run that fails, a message sent while a Mate
works, many saves at once, the door of the page (host names, the rules for a request that changes something, no
frame), the files view, a failed update, the helper's report, the one state per Mate. Ticket 13: the time to the
answer, what the task hands a Mate and its limits, the steps a running Mate shows, that reading a program's output
while it runs changes nothing about its result, the sentence when no free model answers. (The free models' order
by measured speed, and that a refused one is not asked before its time, are in tests/check_limit.py.) Ticket 15: a
question is one only by the mark a Mate sets (read, not guessed), its words reach the page and the mark does not,
it is gone once the person wrote; a Mate's own model (set, cleared, cleared on a change of program, fallen back
when the service does not offer it, used by the run, by what counts as money and by the report). Ticket 14: what
all Mates know about the person (the page's requests and the door's rules for them, what a fresh start and a
continued conversation are handed of it and what the box notes of that, the limits; tests/check_know.sh tries the
command, two Mates at once, a file changed by hand and the history). Ticket 16: the person's own note, added on
the page (the same rules as a Mate's entry, a line without a name, not added twice, the person's commit).
usage: python3 tests/check_server.py <apps/den folder> <empty scratch folder>
The requests go straight into the server's handler through a pretend connection: nothing listens anywhere.
"""
import io, itertools, json, os, re, shutil, stat, subprocess, sys, threading, time
from pathlib import Path

app, scratch = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
os.environ.update(DEN_CONF=str(scratch / "conf"), DEN_BEASTS=str(scratch / "beasts"), DEN_APP=str(app),
                  DEN_HOSTS="box.home.example, other.example", TZ="DENTEST-5:30")  # a zone five and a half hours ahead of UTC
time.tzset()
os.environ["PATH"] = str(app / "bin") + ":" + os.environ["PATH"]
for k in ("DEN_OPENCODE_MODEL", "DEN_CLAUDE_MODEL", "DEN_VIBE_MODEL", "DEN_PASSWORD", "DEN_LANGUAGE"):
    os.environ.pop(k, None)
sys.path.insert(0, str(app / "server"))
import datetime  # noqa: E402
import den  # noqa: E402

page_text = (app / "server" / "static" / "index.html").read_text()

bad = []


def ok(cond, what):
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        bad.append(what)


conf = scratch / "conf"
den.installed = lambda h: False          # no program of this computer is asked anything
den.opencode_models = lambda refresh=True: ["opencode/deepseek-v4.1-flash-free", "opencode/mimo-v2.6-flash-free", "openai/gpt-5.5"]
den.model_window = lambda m, fetch=True: None
den.log = lambda *a: den.LOG.append(" ".join(str(x) for x in a))   # kept for the report, not printed here
(scratch / "beasts").mkdir(parents=True, exist_ok=True)
for name, harness in (("helper", "opencode"), ("writer", "claude"), ("cook", "vibe")):
    subprocess.run(["den-spawn", name, harness, "Helps."], check=True, capture_output=True, env=dict(os.environ))
helper, writer, cook = scratch / "beasts" / "helper", scratch / "beasts" / "writer", scratch / "beasts" / "cook"
rows = lambda: [json.loads(x) for x in (conf / "costs.jsonl").read_text().splitlines()] if (conf / "costs.jsonl").exists() else []


class Program:
    """What a pretend `claude -p` prints."""
    def __init__(self, cost, ok=True, session="s1"):
        self.stdout = json.dumps({"result": "done" if ok else "API Error", "total_cost_usd": cost, "is_error": not ok,
                                  "session_id": session, "usage": {"input_tokens": 100, "output_tokens": 10}, "num_turns": 1})
        self.stderr, self.returncode = "", 0 if ok else 1


class Call(list):
    """A program the box started: its command line, and as `task` what it got on its standard input."""
    def __init__(self, cmd, task):
        super().__init__(cmd)
        self.task = task


def pretend(answers, calls):
    """In place of den.run_program: the next canned program answers, its output handed over line by line."""
    def run(cmd, cwd, env, timeout, on_line=None, task=""):
        calls.append(Call(cmd, task))
        a = answers.pop(0)
        for line in a.stdout.splitlines(True):
            if on_line:
                try:
                    on_line(line)
                except Exception:  # noqa: BLE001  (as the box does: a line it cannot read changes nothing)
                    pass
        return a.stdout, a.stderr, a.returncode
    return run


def no_program(cmd, *a, **k):
    raise AssertionError("this check would have started a real program: " + " ".join(cmd[:2]))


real_run, real_program = den.subprocess.run, den.run_program
den.run_program = no_program   # every run of this check is a pretend one

# ---------- 1. the daily limit counts only money spent through an API key (DEC 69) ----------
print("\n1. what counts toward the daily limit")
calls = []
den.run_program = pretend([Program(1.25)], calls)
r = den.run_harness("claude", "p", writer, agent="writer")
ok(r["usd"] == 1.25 and r["paid"] is False and den.costs()["today_usd"] == 0 and den.costs()["uncounted_usd"] == 1.25,
   "a Claude run on a subscription books 0 toward the limit; the program's figure is kept apart: " + json.dumps(rows()[-1]))
ok(rows()[-1]["usd"] == 0 and rows()[-1]["uncounted_usd"] == 1.25 and rows()[-1]["paid"] is False, "its row says usd 0, uncounted_usd 1.25, paid false")
den.save_settings({"daily_cap_usd": 1.0})
ok(not den.over_cap() and den.costs_money("claude") is False, "a subscription's figure above the limit does not reach the limit")
den.write_keys({"ANTHROPIC_API_KEY": "sk-ant-test-0123456789abcdef0123456789"})
den.run_program = pretend([Program(0.4)], calls)
r = den.run_harness("claude", "p", writer, agent="writer")
ok(r["paid"] is True and den.costs()["today_usd"] == 0.4 and den.costs()["per_agent"] == {"writer": 0.4} and den.costs()["uncounted_usd"] == 1.25,
   "with an Anthropic key in the box the same run is money: 0.40 counted, the Mate's share named")
ok((den.costs_money("vibe"), den.costs_money("opencode", "opencode/deepseek-v4.1-flash-free"), den.costs_money("opencode", "openai/gpt-5.5"),
    den.costs_money("opencode", "anthropic/claude-sonnet-5")) == (False, False, False, True),
   "Vibe without a Mistral key, OpenCode's free model, and OpenCode on a provider whose key is not in the box cost nothing; a provider whose key is there does")
den.write_keys({"MISTRAL_API_KEY": "mistral-test-key-000111222", "OPENAI_API_KEY": "sk-openai-test-000111222333"})
ok((den.costs_money("vibe"), den.costs_money("opencode", "openai/gpt-5.5"), den.costs_money("opencode", "opencode/big-pickle"),
    den.costs_money("opencode", "opencode/mimo-v2.6-flash-free")) == (True, True, False, False),
   "with the keys set Vibe and OpenCode on OpenAI cost money; OpenCode's own free models never do")
(conf / "costs.jsonl").open("a").write(json.dumps({"ts": den.now().isoformat(timespec="seconds"), "agent": "old", "harness": "claude", "usd": 5.02, "secs": 9, "ok": True}) + "\n")
ok(den.costs()["today_usd"] == 0.4, "a row from before the box told the two apart is not counted")

# the limit stops only a Mate whose run would cost money
den.post_message(helper, "Hallo")
den.post_message(writer, "Hallo")
den.save_settings({"daily_cap_usd": 0.3})
state = lambda: {a["name"]: a["state"] for a in den.agents()}
ok(den.over_cap() and state()["writer"] == "limit" and state()["helper"] == "work",
   "at the limit a Mate on an API key is stopped (limit); a Mate on the free model goes on (work): " + json.dumps(state()))
den.write_keys({"ANTHROPIC_API_KEY": ""})
ok(den.over_cap() and state()["writer"] == "work", "the same Mate on a subscription is not stopped by the limit")
den.write_keys({"ANTHROPIC_API_KEY": "sk-ant-test-0123456789abcdef0123456789"})
den.save_settings({"daily_cap_usd": 0})
ok(state()["writer"] == "work", "a limit of 0 stops nobody")
den.save_settings({"daily_cap_usd": 5})

# ---------- the day turns at the person's own midnight ----------
print("\nthe person's own midnight")
keep = (conf / "costs.jsonl").read_text()
midnight = datetime.datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
utc = lambda t: t.astimezone(datetime.timezone.utc).isoformat(timespec="seconds")
(conf / "costs.jsonl").write_text("".join(json.dumps({"ts": utc(t), "agent": "writer", "harness": "claude", "usd": u, "secs": 1, "ok": True, "paid": True}) + "\n"
                                           for t, u in ((midnight - datetime.timedelta(minutes=1), 3.0), (midnight + datetime.timedelta(seconds=1), 0.5))))
ok(time.strftime("%z") == "+0530" and den.costs()["today_usd"] == 0.5,
   f"the box's clock is at UTC{time.strftime('%z')}: a run one minute before local midnight ({utc(midnight - datetime.timedelta(minutes=1))}) is yesterday's, one a second after it is today's")
(conf / "costs.jsonl").write_text(keep)

# ---------- D5: a continued Claude run that fails is charged once ----------
print("\nD5: a continued Claude run that fails")
(conf / "costs.jsonl").write_text("")
for f in (writer / "talk" / "inbox").glob("*.md"):
    f.unlink()
m1 = den.post_message(writer, "Erste Frage")
calls.clear()
den.run_program = pretend([Program(1.0, session="s1")], calls)
den.tick("writer", "claude", writer)
ok(den.costs()["today_usd"] == 1.0 and den.load_session("writer")["cost_total"] == 1.0, "the first run of a conversation: 1.00 booked")
m2 = den.post_message(writer, "Zweite Frage")
calls.clear()
den.run_program = pretend([Program(1.7, ok=False, session="s1"), Program(0.4, session="s2")], calls)   # the continued run fails having spent 0.70 more; a fresh one follows
den.tick("writer", "claude", writer)
ok(len(calls) == 2 and "--resume" in calls[0] and "--resume" not in calls[1], "the continued run fails and the box starts fresh, once")
ok(abs(den.costs()["today_usd"] - 2.1) < 1e-9, f"booked is what was spent, 1.00 + 0.70 + 0.40 = 2.10: {den.costs()['today_usd']} (the review saw the whole session booked again)")
ok([round(x["usd"], 2) for x in rows()] == [1.0, 0.7, 0.4] and all(x["usd"] >= 0 for x in rows()), "one row per run with that run's share, none taken off afterwards")
m3 = den.post_message(writer, "Dritte Frage")
calls.clear()
den.run_program = pretend([Program(0.65, session="s2")], calls)
den.tick("writer", "claude", writer)
ok(abs(den.costs()["today_usd"] - 2.35) < 1e-9 and den.load_session("writer")["cost_total"] == 0.65, "a continued run that goes well books its share too: 0.25 more")
den.run_program = no_program

# ---------- D1: a message sent while a Mate works ----------
print("\nD1: a message sent while a Mate works")
for f in (helper / "talk" / "inbox").glob("*.md"):
    f.unlink()
first = den.post_message(helper, "Erste Nachricht")
late = {}


def works(harness, prompt, cwd, agent="test", session=None, extra_env=None, booked=0.0, model=None, on_step=None, done=None, pictures=()):
    late["id"] = den.post_message(Path(cwd), "Zweite Nachricht, waehrend der Mate arbeitet")   # the person writes again
    late.setdefault("all", []).append(late["id"] + ".md")
    return {"ok": late.get("ok", True), "text": "I answered the message and committed.", "usd": 0.0, "secs": 1, "run": "x", "session_id": "s",
            "context_tokens": 10, "window": 200000, "model": "opencode/deepseek-v4.1-flash-free", "problem": None}


real_harness, den.run_harness = den.run_harness, works
den.tick("helper", "opencode", helper)
out = helper / "talk" / "outbox"
ok((out / f"{first}.md").read_text().startswith("I answered the message"), "the run's last text becomes the answer to the message that was open before the run")
ok(den.open_messages(helper) == [f"{late['id']}.md"], "the message that came in during the run stays open: it is worked on next")
late["ok"] = False
second = late["id"]
den.tick("helper", "opencode", helper)   # the continued run fails, the box starts fresh once: two runs, a message comes in during each
ok((out / f"{second}.md").exists() and "That did not work" in (out / f"{second}.md").read_text()
   and sorted(den.open_messages(helper)) == sorted(late["all"][1:]) and len(late["all"]) == 3,
   "a run that fails writes its words to the message it was for, and not to the ones that came in meanwhile")
den.run_harness = real_harness

# ---------- D2: many saves at once ----------
print("\nD2: many saves at once")
den.set_password("geheim")
seen, errors, stop = [], [], threading.Event()


def reader():
    while not stop.is_set():
        try:
            seen.append(den.password_set())
            den.settings()
        except Exception as e:  # noqa: BLE001
            errors.append(repr(e))


readers = [threading.Thread(target=reader) for _ in range(4)]
for t in readers:
    t.start()
rounds = 30
for i in range(rounds):
    jobs = [threading.Thread(target=den.save_settings, args=(x,)) for x in (
        {"language": f"Sprache{i}"}, {"daily_cap_usd": 10 + i}, {"refresh_tokens": 100000 + 1000 * i}, {"look": "cd"[i % 2]},
        {"claude_model": f"model-{i}"}, {"vibe_model": f"vibe-{i}"})]
    if i % 10 == 0:
        jobs.append(threading.Thread(target=den.set_password, args=(f"geheim{i}",)))
    for t in jobs:
        t.start()
    for t in jobs:
        t.join()
    st = den.settings()
    if not (st["language"] == f"Sprache{i}" and st["daily_cap_usd"] == 10 + i and st["refresh_tokens"] == 100000 + 1000 * i
            and st["look"] == "cd"[i % 2] and st["claude_model"] == f"model-{i}" and st["vibe_model"] == f"vibe-{i}" and st.get("password_hash")):
        errors.append(f"round {i}: a save was lost: " + json.dumps({k: v for k, v in st.items() if not k.startswith("password_")}))
stop.set()
for t in readers:
    t.join()
ok(not errors, f"{rounds} rounds of six or seven saves at once: every save arrived and the password stayed" + (": " + errors[0] if errors else ""))
ok(len(seen) > 100 and all(seen), f"{len(seen)} looks at the password during the saves: none saw 'no password'")
ok(den.password_ok("geheim20") and not den.password_ok("geheim"), "the password is the one set last")
ok(not [f.name for f in conf.iterdir() if f.name.endswith(".tmp")], "no temporary file is left behind")
# the other small files
jobs = [threading.Thread(target=den.write_keys, args=({k: f"value-of-{k}-0123456789"},)) for k in den.KEY_NAMES] + \
       [threading.Thread(target=den.block_free, args=(f"opencode/m{i}-free", 600)) for i in range(12)] + \
       [threading.Thread(target=den.seen_models, args=({f"k{i}": i},)) for i in range(12)] + \
       [threading.Thread(target=den.set_loop, args=(helper, i % 2 == 0)) for i in range(6)] + \
       [threading.Thread(target=den.set_harness, args=(helper, "opencode")) for i in range(6)]
for t in jobs:
    t.start()
for t in jobs:
    t.join()
ok(sorted(den.read_keys()) == sorted(den.KEY_NAMES) and stat.S_IMODE((conf / "keys.env").stat().st_mode) == 0o600, "five keys saved at once are all there; the file is readable by the box's user only")
ok(len(json.loads((conf / "free_blocked.json").read_text())) == 12 and all(f"k{i}" in json.loads((conf / "models_seen.json").read_text()) for i in range(12)),
   "twelve pauses and twelve notes on models written at once are all in their files")
c = den.beast_conf(helper)
ok(c["harness"] == "opencode" and c["loop"] in (True, False) and str(c.get("born", "")).startswith("20") and (helper / "beast.toml").read_text().count("\n") == 3,
   "a Mate's beast.toml written twelve times at once is whole and keeps its birth mark")
den._FREE["blocked"].clear()
den.set_loop(helper, True)
for k in den.KEY_NAMES:
    den.write_keys({k: ""})
den.write_keys({"ANTHROPIC_API_KEY": "sk-ant-test-0123456789abcdef0123456789"})


# ---------- the door: a pretend connection straight into the handler ----------
class Wire:
    def __init__(self, data):
        self.r, self.w = io.BytesIO(data), io.BytesIO()

    def makefile(self, mode, *a, **k):
        return self.r if "r" in mode else self.w

    def sendall(self, b):
        self.w.write(b)


def ask(method, path, head=None, body=None, auth=None):
    head = {"Host": "localhost:7300", **(head or {})}
    data = b"" if body is None else body if isinstance(body, bytes) else json.dumps(body).encode()
    if body is not None:
        head["Content-Length"] = len(data)
    if auth:
        import base64
        head["Authorization"] = "Basic " + base64.b64encode(("x:" + auth).encode()).decode()
    w = Wire((f"{method} {path} HTTP/1.1\r\n" + "".join(f"{k}: {v}\r\n" for k, v in head.items() if v is not None) + "\r\n").encode() + data)
    den.H(w, ("127.0.0.1", 1), None)
    top, _, rest = w.w.getvalue().partition(b"\r\n\r\n")
    lines = top.decode().split("\r\n")
    heads = {k.lower(): v for k, v in (ln.split(": ", 1) for ln in lines[1:] if ": " in ln)}
    try:
        j = json.loads(rest)
    except Exception:
        j = None
    return int(lines[0].split()[1]) if lines[0] else 0, heads, j, rest


print("\nD2: a settings file that cannot be read")
good = (conf / "settings.json").read_text()
(conf / "settings.json").write_text(good[: len(good) // 2])
try:
    den.password_set()
    refused = False
except den.Unreadable:
    refused = True
code_page, h_page, _, text_page = ask("GET", "/")
code_api, _, j_api, _ = ask("GET", "/api/state")
code_post, _, _, _ = ask("POST", "/api/password", {"Content-Type": "application/json", "X-Den": "1"}, {"password": ""})
ok(refused and (code_page, code_api, code_post) == (503, 503, 503) and "settings.json" in text_page.decode() and j_api == {"error": den.UNREADABLE} and den.UNREADABLE in page_text,
   "half a settings file: the page, the API and a save are refused (503) in place of opening without a password")
ok((conf / "settings.json").read_text() == good[: len(good) // 2], "and the file is left as it is for whoever repairs it")
(conf / "settings.json").write_text(good)
ok(ask("GET", "/")[0] == 401 and ask("GET", "/", auth="geheim20")[0] == 200, "repaired: the page asks for the password again and opens with it")
den.set_password("")

print("\nS1: the door")
A = {"Content-Type": "application/json", "X-Den": "1"}
code, heads, _, page = ask("GET", "/")
ok(code == 200 and page.startswith(b"<!doctype html") and heads.get("content-security-policy") == "frame-ancestors 'none'" and heads.get("x-frame-options") == "DENY",
   "the page is served to localhost and may stand in no frame")
code, heads, j, _ = ask("GET", "/api/state")
ok(code == 200 and "agents" in j and heads.get("x-frame-options") == "DENY" and "frame-ancestors 'none'" in heads.get("content-security-policy", ""), "so may no answer of the API")
ok([ask("GET", "/", {"Host": h})[0] for h in ("localhost", "127.0.0.1:7300", "[::1]:7300", "LOCALHOST:47300", "box.home.example", "other.example:8443")] == [200] * 6,
   "known names answer: localhost, 127.0.0.1, [::1], any port, and the names in DEN_HOSTS")
ok([ask("GET", p, {"Host": h})[0] for h in ("evil.example", "localhost.evil.example:7300", "den.tail1a2b3.ts.net", "100.64.0.7", None, "")
    for p in ("/", "/api/state")] == [403] * 12, "another name gets 403 for the page and for the API: a stranger's name, a look-alike, a tailnet name while Tailscale is off, no name at all")


class Runs:
    def poll(self):
        return None


den.TS["proc"] = Runs()
den._TS_NAMES.update(at=time.time(), names={"den.tail1a2b3.ts.net", "den", "100.64.0.7", "fd7a:115c:a1e0::7"})
ok([ask("GET", "/", {"Host": h})[0] for h in ("den.tail1a2b3.ts.net", "den", "100.64.0.7", "[fd7a:115c:a1e0::7]", "Den.Tail1a2b3.ts.net.")] == [200] * 5
   and ask("GET", "/", {"Host": "other.tail1a2b3.ts.net"})[0] == 403, "while the box is in a tailnet its own name, short name and addresses answer, another machine's name does not")
J = {"Content-Type": "application/json", "X-Den": "1"}
phone = [ask("POST", "/api/settings", {**J, **h}, {"look": "d"})[0] for h in (
    {"Host": "den.tail1a2b3.ts.net", "Origin": "https://den.tail1a2b3.ts.net"},                                             # the proxy passes the name on
    {"Host": "den", "Origin": "http://den"},
    {"Host": "127.0.0.1:7300", "Origin": "https://den.tail1a2b3.ts.net", "X-Forwarded-Host": "den.tail1a2b3.ts.net"},      # the proxy names itself and says what it was asked under
    {"Host": "127.0.0.1:7300", "Origin": "http://evil.example", "X-Forwarded-Host": "evil.example"},
    {"Host": "127.0.0.1:7300", "Origin": "https://den.tail1a2b3.ts.net"},
    {"Host": "den.tail1a2b3.ts.net", "Origin": "https://other.tail1a2b3.ts.net"})]
ok(phone == [200, 200, 200, 403, 403, 403], f"a phone in the tailnet may change something under the box's own name, whichever way the proxy hands the name on; a stranger's origin may not: {phone}")
den.TS["proc"] = None

lang = lambda: den.settings()["language"]
den.save_settings({"language": "Deutsch"})
ok(ask("POST", "/api/settings", A, {"language": "English"})[0] == 200 and lang() == "English", "the page's own request changes a setting: JSON, the header X-Den, no origin")
ok(ask("POST", "/api/settings", {**A, "Origin": "http://localhost:7300"}, {"language": "Deutsch"})[0] == 200 and lang() == "Deutsch", "and with the box's own origin")
tries = {"no header X-Den": ({"Content-Type": "application/json"}, 403), "X-Den: 0": ({"Content-Type": "application/json", "X-Den": "0"}, 403),
         "a form's content type": ({"Content-Type": "application/x-www-form-urlencoded", "X-Den": "1"}, 415),
         "text/plain, as a page elsewhere can send without asking": ({"Content-Type": "text/plain", "X-Den": "1"}, 415), "no content type": ({"X-Den": "1"}, 415),
         "another site's origin": ({**A, "Origin": "http://evil.example"}, 403), "the same name on another port": ({**A, "Origin": "http://localhost:9999"}, 403),
         "origin null": ({**A, "Origin": "null"}, 403), "a stranger's host name": ({**A, "Host": "evil.example", "Origin": "http://evil.example"}, 403)}
got = {k: ask("POST", "/api/settings", h, {"language": "Hacked"})[0] for k, (h, _) in tries.items()}
ok(got == {k: c for k, (_, c) in tries.items()} and lang() == "Deutsch", "refused, and nothing changed: " + ", ".join(f"{k} ({c})" for k, c in got.items()))
before = len(den.open_messages(helper))
ok(ask("POST", "/api/password", {"Content-Type": "text/plain"}, b'{"password": "locked-out"}')[0] == 415 and not den.password_set()
   and ask("POST", "/api/agents/helper/message", {"Content-Type": "text/plain", "Origin": "http://evil.example"}, b'{"text": "do harm"}')[0] == 415
   and len(den.open_messages(helper)) == before, "the two things the review named do not work from another site: setting a password, writing to a Mate")
ok(ask("POST", "/api/agents/helper/message", A, {"text": "Eine Nachricht von der Seite"})[0] == 200 and len(den.open_messages(helper)) == before + 1, "the page itself still writes to a Mate")
den.set_password("geheim")
ok(ask("POST", "/api/settings", A, {"language": "Hacked"})[0] == 401 and ask("POST", "/api/settings", {"Content-Type": "text/plain"}, b"{}", auth="geheim")[0] == 415
   and ask("POST", "/api/settings", A, {"language": "Deutsch"}, auth="geheim")[0] == 200 and lang() == "Deutsch", "with a password set the rules hold as well, for the one who knows it too")
den.set_password("")

print("\nS11 and the Mates' pages")
(helper / "work" / "2026-12-24_test").mkdir(parents=True, exist_ok=True)
(helper / "work" / "2026-12-24_test" / "index.html").write_text("<!doctype html><title>Test</title><p>Seite</p>")
files = lambda p: ask("GET", "/api/agents/helper/files?path=" + p)[2]
ok((helper / ".git" / "config").is_file() and files(".git/config") == {"error": "not found"} and files(".git") == {"error": "not found"}
   and files("work/../.git/HEAD") == {"error": "not found"} and files(".git/refs/heads") == {"error": "not found"}, "the files view serves nothing under .git")
ok("entries" in files("") and all(e["name"] != ".git" for e in files("")["entries"]) and "text" in files("ROLE.md") and files("../writer/ROLE.md") == {"error": "outside"},
   "it still lists the Mate's folder and shows a file, and nothing outside the Mate")
code, heads, _, body = ask("GET", "/m/helper/2026-12-24_test/")
ok(code == 200 and b"Seite" in body and heads.get("content-security-policy") == den.PAGE_RULES and ask("GET", "/m/helper/")[0] == 200 and ask("GET", "/m/helper/.git/config")[0] == 404,
   "a Mate's page under /m/<mate>/ opens as before, under its own page rules")
ok(ask("GET", "/m/helper/2026-12-24_test/", {"Host": "evil.example"})[0] == 403, "and only under a name of the box")

# ---------- S7: a failed update is kept, said and tried again; the helper's report ----------
print("\nS7: a failed update, the helper's report")


class Script:
    def __init__(self, out, code=0):
        self.stdout, self.stderr, self.returncode = out, "", code


den.versions = lambda: {"claude": "2.1.119 (Claude Code)", "vibe": "1.4.2", "opencode": "0.9.14"}
den.subprocess.run = lambda cmd, **kw: Script("update 2026-12-24T06:00:00Z\nclaude: update failed\nclaude: 2.1.119\nvibe: 1.4.2\nopencode: 0.9.14\n")
den.run_update()
f = den.UPDATE["failed"]
ok(bool(f) and f["programs"] == ["claude"] and den.UPDATE["last"] is None and json.loads((conf / "update_failed.json").read_text())["programs"] == ["claude"]
   and not (conf / "last_update").exists(), "an update in which a program could not be updated counts as failed, names the program and is kept in a file")
ok(den.update_due() is False, "it is not tried again at once")
den.UPDATE["failed"]["at"] = (den.now() - datetime.timedelta(minutes=61)).isoformat(timespec="seconds")
ok(den.update_due() is True, "it is tried again after an hour")
den.subprocess.run = lambda cmd, **kw: Script("update\nclaude: 2.1.120\nvibe: missing\nopencode: 0.9.14\n")
den.run_update()
ok(den.UPDATE["failed"]["programs"] == ["vibe"], "a program that is gone after the update counts as failed too")
den.subprocess.run = lambda cmd, **kw: Script("", 127)
den.run_update()
ok(den.UPDATE["failed"]["programs"] == [] and "127" in den.UPDATE["failed"]["why"], "so does a script that ends with an error")
code, _, j, _ = ask("GET", "/api/state")
ok(j["update"]["failed"]["why"].endswith("127") and j["update"]["last"] is None and j["update"]["running"] is False, "the page is told: update.failed in the box's state")

secret = "sk-ant-test-0123456789abcdef0123456789"
den.post_message(writer, "MEINGEHEIMNIS steht in dieser Nachricht")
den.TESTS["claude"] = {"running": False, "ok": False, "secs": 2, "text": f"Invalid API key {secret} see https://example.org/login?code=ABCDEF0123456789"}
den.LOG.append("12:00:00 tailscale serve https True https://den.tail1a2b3.ts.net (tailnet only) tskey-auth-kAbCdEf123456-XYZxyz0123456789")
try:
    raise ValueError("eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIn0 is no number")
except ValueError:
    err, sys.stderr = sys.stderr, io.StringIO()
    den.log_exc("test")
    sys.stderr = err
code, _, j, _ = ask("GET", "/api/report")
text = j["text"]
print("   " + "\n   ".join(text.strip().splitlines()))
ok(code == 200 and all(x in text for x in ("box version", "Claude Code: version 2.1.119", "- helper: ", "- writer: ", "- cook: ", "Updates of the programs",
                                            "last try: failed at", "Free models", "The server's last lines", "error test: ValueError")),
   "the report names versions, each service, each Mate with its state, the last update, the free model's pause and the server's last lines")
states = {a["name"]: a["state"] for a in den.agents()}
ok(all(f"- {n}: {s}" in text for n, s in states.items()), "each Mate's state is the one the page shows: " + json.dumps(states))
ok(not any(x in text for x in (secret, "0123456789abcdef", "MEINGEHEIMNIS", "Erste Frage", "://", "tail1a2b3", "tskey-auth-k", "eyJhbGci", "password_hash",
                               den.settings().get("password_salt") or "no salt", "Helps.")),
   "it carries no key, no token, no link, no tailnet name and no word of a message or a job")
den.subprocess.run = lambda cmd, **kw: Script("update\nclaude: 2.1.120\nvibe: 1.4.2\nopencode: 0.9.14\n")
den.run_update()
ok(den.UPDATE["failed"] is None and den.UPDATE["last"] and not (conf / "update_failed.json").exists() and (conf / "last_update").read_text() == den.UPDATE["last"]
   and den.update_due() is False, "an update that goes well clears the failure; the next one is due a day later")
den.subprocess.run = real_run
den.TESTS.clear()

# ---------- U2: one state per Mate, from one rule ----------
print("\nU2: one state per Mate")
for d in (helper, writer):
    for f in list((d / "talk" / "inbox").glob("*.md")) + list((d / "talk" / "outbox").glob("*.md")):
        f.unlink()
den.RUNS.clear()
S = lambda d, harness="opencode", loop=True, busy=False, opened=0, last=None, cap=False, wait=None: \
    den.mate_state(d, harness, loop, busy, opened, last, cap, wait)[0]
soon = time.time() + 600
table = [
    ("a Mate with nothing to do rests", S(helper), "rest"),
    ("a run is going: it works", S(helper, busy=True), "work"),
    ("a message is open: the next look of the loop starts it, it works", S(helper, opened=1), "work"),
    ("the person stopped it: paused", S(helper, loop=False), "pause"),
    ("stopped with a message open: paused, not working", S(helper, loop=False, opened=1), "pause"),
    ("its last run failed: problem", S(helper, last={"ok": False}), "problem"),
    ("the free models pause: it waits", S(helper, wait=soon), "wait"),
    ("they pause and a message is open: it waits, the limit of money is not its matter", S(helper, opened=1, cap=True, wait=soon), "wait"),
    ("they pause while its run is still going: it works", S(helper, busy=True, wait=soon), "work"),
    ("they pause and the person stopped it: paused, it does not go on by itself", S(helper, loop=False, opened=1, wait=soon), "pause"),
    ("a Mate on an API key at the limit: limit", S(writer, "claude", cap=True), "limit"),
    ("the limit comes first, also with a message open and a failed run before", S(writer, "claude", opened=2, last={"ok": False}, cap=True), "limit"),
    ("at the limit while its run is still going: it works", S(writer, "claude", busy=True, cap=True), "work"),
    ("the free pause is no matter for a Mate on Claude", S(writer, "claude", opened=1, wait=soon), "work"),
]
ok(all(got == want for _, got, want in table), "the rule, case by case: " + "; ".join(f"{w} [{g}]" for w, g, _ in table if True) if all(g == w for _, g, w in table)
   else "the rule fails for: " + "; ".join(f"{w}: got {g}, wanted {x}" for w, g, x in table if g != x))
q = den.post_message(helper, "Plan die Woche")
(helper / "talk" / "outbox" / f"{q}.md").write_text("Die Woche steht.\n\nSoll ich auch die Einkaufsliste schreiben?\n")
ok(S(helper) == "rest" and den.asks(helper) is None, "an answer whose last line ends with a question mark holds no question: without the mark the Mate rests (ticket 15)")
(helper / "talk" / "outbox" / f"{q}.md").write_text("Die Woche steht.\n\nQUESTION: Soll ich auch die Einkaufsliste schreiben?\n")
ok(S(helper) == "need" and S(helper, loop=False) == "need" and S(helper, busy=True) == "work" and S(helper, wait=soon) == "wait",
   "its last answer to the person ends with the mark for a question: it has a question (the wait and the work come first)")
time.sleep(0.01)
q2 = den.post_message(helper, "Ja bitte")
ok(S(helper, opened=1) == "work", "the person answered: it works again")
(helper / "talk" / "outbox" / f"{q2}.md").write_text("Die Liste liegt bei meinen Dateien.\n")
ok(S(helper) == "rest", "an answer that ends without a question: it rests")
den.UPDATE["running"] = True
ok(den.mate_state(helper, "opencode", True, False, 1, None, False, None) == ("rest", "update"), "a message that comes in while the programs are updated waits for the update, and the state says so")
den.UPDATE["running"] = False

# The page exercise (tests/page_stub.py) runs on a pretend box that decides the state itself. It must decide as
# the server does: both rules are run over every combination of what a Mate can be in.
rule = re.search(r"  function paid\(h, own\) \{.*?\n  function rule\(\) \{.*?\n  \}\n", (app / "tests" / "page_stub.py").read_text(), re.S)
if not shutil.which("node") or not rule:
    ok(bool(rule), "the pretend box's rule was found in tests/page_stub.py" if rule else "the pretend box's rule was not found in tests/page_stub.py")
    print("     (node is not here: the two rules were not compared)")
else:
    cases = list(itertools.product(("opencode", "vibe", "claude"), *[(False, True)] * 8))   # harness; loop, busy, open, failed, asks, cap, wait, updating
    js = "var B, out = [];\n" + rule.group(0) + "\n" + \
        "JSON.parse(process.argv[1]).forEach(function (c) { B = {state: {keys: {MISTRAL_API_KEY: true}, opencode: {chosen: '', auto: 'opencode/x-free'}, " \
        "harnesses: {claude: {}, vibe: {}, opencode: {}}, costs: {cap_usd: 5, today_usd: c[6] ? 5 : 0}, free: {wait_until: c[7] ? '2026-12-24T12:00:00Z' : null}, " \
        "update: {running: c[8]}, agents: [{harness: c[0], loop: c[1], busy: c[2], open: c[3] ? 1 : 0, last: c[4] ? {ok: false} : null, asks: c[5]}]}}; " \
        "rule(); out.push([B.state.agents[0].state, B.state.agents[0].hold, B.state.agents[0].paid]); });\nconsole.log(JSON.stringify(out));"
    theirs = json.loads(subprocess.run(["node", "-e", js, json.dumps(cases)], capture_output=True, text=True, check=True).stdout)
    real_asks, differ = den.asks, []
    for c, got in zip(cases, theirs):
        harness, loop, busy, opened, failed, asking, cap, wait, updating = c
        den.asks, den.UPDATE["running"] = (lambda d, a=asking: a), updating
        mine = den.mate_state(helper, harness, loop, busy, int(opened), {"ok": False} if failed else None, cap, soon if wait else 0, harness == "vibe")
        if [mine[0], mine[1], harness == "vibe"] != got:
            differ.append(f"{c}: the server says {mine}, the pretend box {got}")
    den.asks, den.UPDATE["running"] = real_asks, False
    ok(not differ and len(theirs) == 768, f"the pretend box of the page exercise decides as the server does, in all {len(cases)} combinations" + (": " + differ[0] if differ else ""))

den.write_keys({"ANTHROPIC_API_KEY": "sk-ant-test-0123456789abcdef0123456789"})
den.post_message(writer, "Noch etwas")
den.save_settings({"daily_cap_usd": 0.01})
a = {x["name"]: x for x in den.agents()}
ok(den.over_cap() and a["writer"]["state"] == "limit" and a["writer"]["paid"] is True and a["helper"]["state"] == "rest" and a["helper"]["paid"] is False
   and a["cook"]["state"] == "rest", "what the page gets: the state of each Mate and whether its runs cost money")

# ---------- ticket 13: a faster first answer, and a run the person can see ----------
# A pretend OpenCode that takes its time: it prints its events one by one, as the real one does, and writes into
# the Mate's folder in between. The box reads the lines while the "program" runs.
for k in den.KEY_NAMES:
    den.write_keys({k: ""})
den.save_settings({"daily_cap_usd": 0, "language": "Deutsch"})
den._FREE["blocked"].clear()
den.RUNS.clear()
den._SPEED["data"] = {}   # the runs of the checks above were pretend ones that took no time
(conf / "speeds.json").unlink(missing_ok=True)
den._OC_DIR = True   # the box does not ask a real OpenCode which arguments it knows
FREE = ["opencode/deepseek-v4.1-flash-free", "opencode/mimo-v2.6-flash-free", "opencode/hy4-flash-free", "opencode/flint-v1.1-free"]
den.opencode_models = lambda refresh=True: FREE + ["openai/gpt-5.5"]
subprocess.run(["den-spawn", "runner", "opencode", "Helps."], check=True, capture_output=True, env=dict(os.environ))
runner = scratch / "beasts" / "runner"
inbox, outbox = runner / "talk" / "inbox", runner / "talk" / "outbox"


def event(kind, **part):
    return json.dumps({"type": kind, "sessionID": "ses1", "part": part}) + "\n"


def used(tool, **given):
    """OpenCode's line for a tool it used."""
    return event("tool_use", tool=tool, state={"status": "completed", "input": given})


FINISH = event("step_finish", cost=0, tokens={"input": 900, "output": 40, "reasoning": 0, "cache": {"read": 60, "write": 0}})
REFUSED = json.dumps({"type": "error", "sessionID": "ses1", "error": {"type": "provider.free-limit", "message": "Free usage limit reached.", "retryAfterMs": 3600000}}) + "\n"
BROKE = json.dumps({"type": "error", "sessionID": "ses1", "error": {"type": "unknown", "message": "boom"}}) + "\n"
writes = lambda name, text: (lambda cwd: (cwd / "talk" / "outbox" / name).write_text(text))   # the Mate writes its answer file


def play(scripts, calls):
    """In place of den.run_program. A script is a list of (seconds to wait, what): a line the program prints, or
    something it does in the Mate's folder."""
    def run(cmd, cwd, env, timeout, on_line=None, task=""):
        calls.append(Call(cmd, task))
        out = []
        for pause, what in scripts.pop(0):
            time.sleep(pause)
            if callable(what):
                what(Path(cwd))
                continue
            out.append(what)
            if on_line:
                try:
                    on_line(what)
                except Exception:  # noqa: BLE001
                    pass
        return "".join(out), "", 0
    return run


print("\nticket 13, 1: the time to the answer")
first = (den.now() - datetime.timedelta(seconds=30)).strftime("%Y%m%dT%H%M%SZ") + "-aaaa.md"   # written half a minute ago
(inbox / first).write_text("hallo\n")
calls = []
den.run_program = play([[(0.3, used("read", filePath=str(runner / "guidance" / "person.md"))), (0.3, writes(first, "Hallo!\n")),
                         (0.0, used("write", filePath=str(outbox / first), content="Hallo!\n")),
                         (0.6, used("bash", command='git add -A && git commit -m "tick: hallo"')), (0.0, FINISH), (0.0, event("text", text="Done."))]], calls)
den.LOG.clear()
den.tick("runner", "opencode", runner)
last = den.RUNS["runner"]["last"]
ok(last["ok"] is True and last["secs"] == 1 and 0.55 <= last.get("answer_secs", -1) <= 1.1,
   f"the answer file appeared 0.6 s into a run of 1.2 s: the box notes {last.get('answer_secs')} s from the run's start (it looks five times a second)")
ok(30.5 <= (last.get("answer_wait") or 0) <= 32.3 and last.get("answers") == [{"run": last["answer_secs"], "message": last["answer_wait"]}],
   f"and {last.get('answer_wait')} s from the message, which was written 30 s before the run (its file name carries the time)")
ok(any("tick done runner True" in x and f"answer after {last['answer_secs']} s" in x for x in den.LOG), "the server's line says it: " + next((x for x in den.LOG if "tick done" in x), "no line"))
kept = json.loads((conf / "speeds.json").read_text())
ok(list(kept) == [FREE[0]] and len(kept[FREE[0]]) == 1 and 0.5 <= kept[FREE[0]][0] <= 1.1 and den.speeds() == kept,
   f"the time from the model's start to the answer is kept for that model, in a file: {kept}")
text = den.report()
ok(f"answer after {last['answer_secs']} s ({last['answer_wait']} s after the message)" in text and "fresh start" in text
   and "Seconds to the answer, by model" in text and f"- {FREE[0]}: not enough runs yet (1 run: " in text, "the helper's report names both times and the seconds per model")
j = ask("GET", "/api/state")[2]
got = next(a for a in j["agents"] if a["name"] == "runner")
ok(got["last"]["answer_secs"] == last["answer_secs"] and got["last"]["answer_wait"] == last["answer_wait"] and got["now"] is None, "the page gets both with the Mate's last run")
second = den.post_message(runner, "Und jetzt?") + ".md"
den.run_program = play([[(0.3, FINISH), (0.0, event("text", text="Mir geht es gut."))]], calls)
den.tick("runner", "opencode", runner)
last = den.RUNS["runner"]["last"]
ok((outbox / second).read_text() == "Mir geht es gut.\n" and last["continued"] is True and "-s" in calls[-1] and 0.25 <= last.get("answer_secs", -1) <= 0.8,
   f"a run that ends without an answer file: the box writes the run's last words, and the answer's time is the run's end ({last.get('answer_secs')} s)")
third = den.post_message(runner, "Noch da?") + ".md"
before, n = den.speeds(), len(calls)
den.LOG.clear()
den.run_program = play([[(0.1, BROKE)], [(0.1, BROKE)]], calls)   # the continued run fails, the fresh start after it too
den.tick("runner", "opencode", runner)
last = den.RUNS["runner"]["last"]
ok(last["ok"] is False and len(calls) == n + 2 and "answer_secs" not in last and "answers" not in last and "Das hat nicht geklappt" in (outbox / third).read_text()
   and den.speeds() == before and any("tick done runner False" in x and x.endswith("no answer") for x in den.LOG),
   "a run that fails: the box's words about it are no answer, no time is noted and no speed kept")

print("\nthe languages of the box's own words")
FIVE = {"de", "fr", "it", "en", "es"}
upgrade, family = den.load_command("den-upgrade-beasts"), den.load_command("den-family")
tables = {"the sentences for a failed run": den.FAIL, "settings that cannot be read": den.REFUSED, "the family's name": den.FAMILY_NAME, "den-know": den.KNOW.HEADER,
          "den-away": den.AWAY.HEADER, "den-skills": den.SKILLS.INTRO_TEXT, "den-upgrade-beasts": upgrade.TEXT, "den-family": family.TEXT}
gaps = lambda x: sorted(g for t in (x.values() if isinstance(x, dict) else [x] if isinstance(x, str) else x) for g in re.findall(r"\{\w+\}", t))
ok(all(set(t) == FIVE and all(len(x) == len(t["de"]) or isinstance(x, str) for x in t.values()) and all(set(gaps(x)) == set(gaps(t["de"])) for x in t.values()) for t in tables.values()),
   f"each of the {len(tables)} tables has the five languages, the same parts and the same gaps in each: " + ", ".join(k for k, t in tables.items() if set(t) != FIVE))
upgrade.CONF, was = conf, den.settings()["language"]
spelled = {"Deutsch": "de", "german": "de", "Français": "fr", "Italiano": "it", "it": "it", "Italian": "it", "italienisch": "it", "Español": "es", "Spanish": "es", "English": "en", "Nederlands": "en"}
read = {}
for name in spelled:
    den.save_settings({"language": name})
    read[name] = {m.language() for m in (den.KNOW, den.AWAY, den.SKILLS, upgrade)}
den.save_settings({"language": was})
ok(read == {k: {v} for k, v in spelled.items()}, "the four commands know the five languages however they are spelled, and write English for another one")
said = {n: den.fail_text({"problem": {"kind": "limit", "free": True, "wait_secs": 600}}, n) for n in spelled}
ok(all(said[n].startswith(den.FAIL[c]["limit"][:20]) and "{" not in said[n] and "10" in said[n] for n, c in spelled.items()) and "Riprende tra circa 10 min." in said["Italiano"],
   "and so does the sentence in a chat when the free model is at its limit")
ok("The person's language is Italiano: write every answer and every file for the person in Italiano." in den.task_tail("Italiano"), "a Mate is told Italiano as the person's language")

print("\nticket 13, 2: what the task hands a Mate, and its limits")
fresh_task, cont_task = calls[0].task, calls[1].task
tail = den.task_tail("Deutsch")
ok(fresh_task == den.TICK_PROMPT + tail, "a fresh start on OpenCode keeps the plain task (with the files handed over the free model thought longer and answered later: tests/time_answer.py)")
ok(cont_task.startswith(f"A new message is open: talk/inbox/{second}, from the person. It stands below, so you have read it: do not open it again.")
   and f"===== talk/inbox/{second} =====\nUnd jetzt?\n===== end of talk/inbox/{second} =====" in cont_task and f"the answer goes into talk/outbox/{second} first, then the records." in cont_task
   and "ROLE.md" not in cont_task and cont_task.endswith(tail.strip()) and len(cont_task) < 700,
   f"a continued conversation is handed the new message itself, with its file name and who wrote it ({len(cont_task)} characters)")
probe = den.post_message(runner, "Guten Morgen") + ".md"
task = den.tick_prompt(runner, [probe], True, "claude")
ok(all(x in task for x in (f"A message waits for your answer: talk/inbox/{probe}, from the person.", f"===== talk/inbox/{probe} =====\nGuten Morgen\n", "===== ROLE.md =====", "Name: runner",
                           "===== MASTERPLAN.md =====", "===== STATE.md =====", "Just born", "===== guidance/person.md =====", f"1. Write your answer into the file talk/outbox/{probe}.",
                           "do not open them again"))
   and task.index(f"===== talk/inbox/{probe}") < task.index("Do this, in this order:") < task.index("===== ROLE.md ====="),
   f"a fresh start on Claude Code is handed the message and the Mate's role, plan, state and notes on the person; what to do stands before the files ({len(task)} characters)")
ok(den.tick_prompt(runner, [probe], True, "opencode") == den.TICK_PROMPT == den.tick_prompt(runner, [probe], True, "vibe") and den.HAND_FRESH == ("claude",),
   "the files are handed over only where that was measured to help: on Claude Code, not on OpenCode, and not on Vibe (not measured)")
den.session_file("writer").unlink(missing_ok=True)
den.run_program = pretend([Program(0.1, session="w1")], calls)
den.tick("writer", "claude", writer)
ok("===== ROLE.md =====" in calls[-1].task and "Name: writer" in calls[-1].task and "Write your answer into the file talk/outbox/" in calls[-1].task and calls[-1].task.endswith(tail.strip()),
   "a Mate's fresh run on Claude Code gets that task")
ok((runner / ".agents" / "skills" / "tick" / "SKILL.md").read_text() == (app / "template" / ".agents" / "skills" / "tick" / "SKILL.md").read_text()
   and "so you have read it: do not open it again" in cont_task and "You have read them with this task: do not open them again" in task,
   "that what was handed over is not to be read again is said by the task itself, where something is handed over; the skill tick is left as it was")
keep = {rel: (runner / rel).read_text() for rel, _ in den.HAND_FILES}
for rel, _ in den.HAND_FILES:
    (runner / rel).write_text(rel[0].upper() * 50000 + " END-OF-" + rel)
(inbox / probe).unlink()
big = den.post_message(runner, "M" * 50000 + "\x00 END-OF-MESSAGE") + ".md"
task = den.tick_prompt(runner, [big], True, "claude")
most = den.HAND_MESSAGE + sum(n for _, n in den.HAND_FILES) + 2500
ok("M" * den.HAND_MESSAGE in task and "M" * (den.HAND_MESSAGE + 1) not in task and "END-OF-" not in task and "\x00" not in task and len(task) <= most,
   f"a message and four files of 50,000 characters each: every part is cut at its limit, the task holds {len(task)} characters (at most {most})")
ok(f"===== end of talk/inbox/{big}: cut after {den.HAND_MESSAGE} characters, the rest is in the file talk/inbox/{big} =====" in task
   and all(f"===== end of {rel}: cut after {n} characters, the rest is in the file {rel} =====" in task for rel, n in den.HAND_FILES),
   "each part that was cut says so and names the file that holds the rest")
ok(len(den.tick_prompt(runner, [big], False, "opencode")) <= den.HAND_MESSAGE + 900, "the same limit holds for the message of a continued conversation")
for rel, was in keep.items():
    (runner / rel).write_text(was)
(inbox / big).unlink()
whose = {"From: cook\nHops: 1\n\nWas gibt es heute?\n": "the Mate cook, who asks you something",
         "From: cook\nRe: 20261224T101500Z-0a0a\nHops: 1\n\nNudeln.\n": "the Mate cook, as the answer to a question you sent",
         "From: box\n\nDie Box hat eine Datei neben deine gelegt.\n": "the box itself",
         "From: Somebody; rm -rf /\n\nx\n": "another Mate, who asks you something"}
said = []
for i, (body, want) in enumerate(whose.items()):
    name = f"20270101T00000{i}Z-cccc.md"
    (inbox / name).write_text(body)
    said.append(f"talk/inbox/{name}, from {want}." in den.tick_prompt(runner, [name], False, "opencode") and f"talk/inbox/{name}, from {want}." in den.tick_prompt(runner, [name], True, "claude"))
opened = den.open_messages(runner)
both = (den.tick_prompt(runner, opened, False, "vibe"), den.tick_prompt(runner, opened, True, "claude"))
ok(all(said) and len(opened) == 4 and all(f"===== talk/inbox/{opened[0]} =====" in x and "After it, 3 more messages are open: list talk/inbox/" in x and f"talk/inbox/{opened[1]}" not in x for x in both)
   and "more message" not in den.tick_prompt(runner, opened[:1], False, "vibe"),
   "the task says who wrote the message (the person, a Mate that asks, a Mate that answers, the box), hands over the oldest and says how many more are open")
ok(den.tick_prompt(runner, ["gone.md"], False, "claude") == den.CONTINUE_PROMPT and den.tick_prompt(runner, ["gone.md"], True, "claude") == den.TICK_PROMPT
   and den.tick_prompt(runner, [], True, "claude") == den.TICK_PROMPT, "a message that cannot be read here is left for the Mate to find and read: the plain task")
for f in inbox.glob("2027*.md"):
    f.unlink()

print("\nticket 13, 5: the steps a running Mate shows")
for f in list(inbox.glob("*.md")) + list(outbox.glob("*.md")):
    f.unlink()
den.session_file("runner").unlink(missing_ok=True)
den._SPEED["data"] = {}
for x in (12, 11, 13):
    den.note_speed(FREE[0], x)
for x in (41, 40, 42):
    den.note_speed(FREE[1], x)   # the box has measured the second free model as slower than the first
msg = den.post_message(runner, "Was kannst du?") + ".md"
calls.clear()
den.LOG.clear()
den.run_program = play([
    [(0.2, REFUSED)],   # the first free model is at its limit
    [(0.3, used("read", filePath=str(runner / "ROLE.md"))), (0.2, used("bash", command="ls guidance", workdir=str(runner))),
     (0.2, used("bash", command="cat /etc/hostname")), (0.5, writes(msg, "Ich helfe.\n")),
     (0.0, used("write", filePath=str(outbox / msg), content="Ich helfe.\n")), (0.8, used("edit", filePath=str(runner / "STATE.md"), oldString="a", newString="b")),
     (0.2, used("bash", command='git add -A && git commit -m "tick: geantwortet"')), (0.2, used("webfetch", url="https://example.org/geheim")),
     (0.3, FINISH), (0.0, event("text", text="Fertig."))]], calls)
shots, mid, noted, real_step = [], None, [], den.run_step
den.run_step = lambda name, kind, head=None, **what: (noted.append(dict(what, kind=kind)), real_step(name, kind, head, **what))[1]
den.run_begin("runner")   # as the loop does when it takes the message up
t = threading.Thread(target=den.tick, args=("runner", "opencode", runner))
t.start()
while t.is_alive():
    m = ask("GET", "/api/agents/runner/talk")[2]["mate"]
    if m["now"] and m["now"]["steps"]:
        shots.append(m)
        if mid is None and [x["kind"] for x in m["now"]["steps"]][-1:] == ["answer"]:
            mid = (den.report(), ask("GET", "/api/state")[2])[::-1]
    time.sleep(0.04)
t.join()
den.run_step = real_step
kinds = [x["kind"] for x in noted]
ok(kinds == ["ask", "limit", "ask", "slow", "read", "run", "run", "answer", "write", "commit", "web"], "while a run goes the box notes each step: " + ", ".join(kinds))
soon = time.time() + 3660
ok(noted[0] == {"kind": "ask", "model": FREE[0], "svc": "opencode", "free": True, "fresh": True} and noted[1]["model"] == FREE[0]
   and abs(datetime.datetime.fromisoformat(noted[1]["until"]).timestamp() - soon) < 30 and noted[2]["model"] == FREE[1] and noted[2]["fresh"] is True,
   "the box's own steps: which model it asks, that it starts a new conversation, that the model is at its limit (with the time) and the next one is asked")
ok(noted[3] == {"kind": "slow", "model": FREE[1], "secs": 41} and den.slower(FREE[0]) is None and den.slower(FREE[2]) is None,
   "that the model now asked is slower is said because the box measured it (41 s against 12 s); of a model not measured, nothing is said")
ok(noted[4]["file"] == "ROLE.md" and noted[8]["file"] == "STATE.md" and not any(x in json.dumps(noted) for x in ("hostname", "geheim", "example.org", "ls guidance", "Ich helfe", str(runner))),
   "the program's steps: a file by its name inside the Mate's folder; never a command, an address or what was written")
steps = shots[-1]["now"]["steps"]
early = next((x["now"]["steps"] for x in shots if x["now"]["steps"][-1]["kind"] == "run" and x["now"]["steps"][-1].get("n") == 2), [])
ok([x["kind"] for x in steps] == ["limit", "ask", "slow", "write", "commit", "web"] and [x["kind"] + (f" x{x['n']}" if x.get("n") else "") for x in early][-5:] == ["limit", "ask", "slow", "read", "run x2"],
   "the page gets the box's last three steps and the program's last three, the same step twice as one with its count: at the end " + ", ".join(x["kind"] for x in steps))
ok(shots[0]["now"]["steps"][0]["kind"] == "ask" and all(x["state"] == "work" and x["busy"] for x in shots)
   and [x["now"]["secs"] for x in shots] == sorted(x["now"]["secs"] for x in shots) and shots[-1]["now"]["secs"] >= 2
   and all(a["t"] <= b["t"] for a, b in zip(steps, steps[1:])) and shots[-1]["now"]["model"] == FREE[1] and shots[-1]["now"]["free"] is True,
   f"from the first look on the Mate is shown as working, with the model asked and the seconds so far (up to {shots[-1]['now']['secs']} s in {len(shots)} looks)")
ok(any(s["open"] == 0 for s in shots) and shots[0]["open"] == 1, "the answer shows in the conversation as soon as its file is there, while the Mate still writes its records")
after = ask("GET", "/api/agents/runner/talk")[2]
ok(after["mate"]["now"] is None and after["mate"]["busy"] is False and after["talk"][-1]["a"] == "Ich helfe.\n" and den.RUNS["runner"]["last"]["model"] == FREE[1],
   "when the run has ended nothing more is shown as going")
ok(mid is not None and next(a for a in mid[0]["agents"] if a["name"] == "runner")["now"]["steps"][1]["kind"] == "ask" and "running now:" in mid[1]
   and f"asks {FREE[1]}, fresh start, steps: limit ask slow read runx2 answer" in mid[1] and "ROLE.md" not in mid[1],
   "the box's state carries the same, and the helper's report names the kinds of steps without a file's name")
ok([x for x in den.LOG if x.startswith("tick runner")][:3] == [f"tick runner opencode fresh {FREE[0]}", f"tick runner free limit on {FREE[0]}", f"tick runner opencode fresh {FREE[1]}"],
   "the server's lines name each model asked")
noted.clear()
den.run_step = lambda name, kind, head=None, **what: (noted.append(dict(what, kind=kind)), real_step(name, kind, head, **what))[1]
den.post_message(runner, "Danke")
den.run_program = play([[(0.0, FINISH), (0.0, event("text", text="Gern."))]], calls)
den.tick("runner", "opencode", runner)
den.run_step = real_step
ok(noted[0] == {"kind": "ask", "model": FREE[1], "svc": "opencode", "free": True, "fresh": False} and "-s" in calls[-1] and calls[-1][calls[-1].index("-m") + 1] == FREE[1],
   "the next message continues the conversation, and the first step says so; it stays on the model that holds it")

line = json.dumps({"type": "assistant", "message": {"content": [
    {"type": "text", "text": "Ich lese."}, {"type": "tool_use", "name": "Read", "input": {"file_path": str(writer / "STATE.md")}},
    {"type": "tool_use", "name": "Bash", "input": {"command": "git add -A && git commit -m x"}},
    {"type": "tool_use", "name": "Write", "input": {"file_path": str(writer / "talk" / "outbox" / "a.md"), "content": "geheim"}},
    {"type": "tool_use", "name": "mcp__calendar__create_event", "input": {"title": "geheim"}}]}}) + "\n"
want = [{"kind": "read", "file": "STATE.md"}, {"kind": "commit"}, {"kind": "answer"}, {"kind": "tool"}]
ok(den.program_steps("claude", line, writer) == want and den.program_steps("vibe", line, writer) == [] and den.program_steps("claude", "plain words\n", writer) == []
   and den.program_steps("opencode", "{broken\n", runner) == [] and den.program_steps("opencode", FINISH, runner) == [],
   "Claude Code's lines tell its steps too; Vibe prints none while it runs, so a Mate on Vibe shows the box's own steps only")
result = {"type": "result", "subtype": "success", "is_error": False, "result": "done", "total_cost_usd": 0.5, "session_id": "s9", "num_turns": 3,
          "usage": {"input_tokens": 120, "output_tokens": 18, "iterations": [{"input_tokens": 50, "output_tokens": 5}, {"input_tokens": 70, "cache_read_input_tokens": 1000, "output_tokens": 8}]},
          "modelUsage": {"claude-fable-5-2": {"contextWindow": 1000000}}}
stream = json.dumps({"type": "system", "subtype": "init", "model": "claude-fable-5-2"}) + "\n" + line + json.dumps({"type": "user", "message": {"content": []}}) + "\n" + json.dumps(result) + "\n"
got = []
den.run_program = pretend([Script(json.dumps(result)), Script(stream), Script(stream)], calls)
r_alone = den.run_harness("claude", "p", writer, agent="writer")                      # the result alone, as Claude Code printed it before
r_stream = den.run_harness("claude", "p", writer, agent="writer", on_step=got.append)   # the steps and the result as the last line
r_broken = den.run_harness("claude", "p", writer, agent="writer", on_step=lambda s: 1 / 0)   # whoever reads the steps fails at every one
same = ("ok", "text", "usd", "session_id", "context_tokens", "window", "model", "cost", "paid", "problem")
ok(all(r_alone[k] == r_stream[k] == r_broken[k] for k in same) and (r_stream["ok"], r_stream["text"], r_stream["usd"], r_stream["session_id"], r_stream["context_tokens"],
                                                                 r_stream["window"], r_stream["model"]) == (True, "done", 0.5, "s9", 1078, 1000000, "claude-fable-5-2"),
   "reading a program's steps while it runs changes nothing about the run's result: the same answer, cost, conversation and tokens, also when the reader fails")
ok(got == want and [x["uncounted_usd"] for x in rows()[-3:]] == [0.5, 0.5, 0.5] and calls[-1][calls[-1].index("--output-format") + 1] == "stream-json" and "--verbose" in calls[-1],
   "and nothing about what is booked: three runs, three rows of 0.50")
den.run_program = pretend([Script(stream.rsplit("\n", 2)[0] + "\n")], calls)
r = den.run_harness("claude", "p", writer, agent="writer")
ok(r["ok"] is False and "{" not in r["text"], "a Claude run whose output ends without a result counts as failed, and its raw lines are not taken for an answer")

prog = scratch / "slow_program.py"
prog.write_text('import sys, time\nfor i in range(4):\n    print("line", i, flush=True)\n    time.sleep(0.15)\nsys.stderr.write("warn\\n")\nsys.exit(3)\n')
got, t0 = [], time.time()
out, err, code = real_program([sys.executable, str(prog)], str(scratch), dict(os.environ), 30, lambda ln: got.append((time.time() - t0, ln)))
ok((out, err, code) == ("line 0\nline 1\nline 2\nline 3\n", "warn\n", 3) and [g[1] for g in got] == out.splitlines(True) and got[-1][0] - got[0][0] > 0.3,
   "a real program: its lines arrive while it runs, and its whole output, its errors and its exit code come back as before")
out2, err2, code2 = real_program([sys.executable, str(prog)], str(scratch), dict(os.environ), 30, lambda ln: 1 / 0)
ok((out2, err2, code2) == (out, err, code), "the same when whoever reads the lines fails at every line")
hang = scratch / "hang.py"
hang.write_text('import time\nprint("started", flush=True)\ntime.sleep(60)\n')
t0 = time.time()
out3, err3, code3 = real_program([sys.executable, str(hang)], str(scratch), dict(os.environ), 1, None)
ok(code3 is None and out3 == "started\n" and time.time() - t0 < 10, "a program that runs out of time is stopped, and what it had printed is kept")
# ticket 29: a run's task goes in on the standard input, because every user of the box can read a command line
WORD = "Grüße an Mia, 7 Uhr\n" * 20000   # more than a pipe holds at once
echo = scratch / "echo.py"
echo.write_text('import sys\nprint(" ".join(sys.argv[1:]))\nsys.stdout.write(sys.stdin.read())\n')
out4, _, code4 = real_program([sys.executable, str(echo), "x"], str(scratch), dict(os.environ), 30, None, WORD)
ok(code4 == 0 and out4 == "x\n" + WORD, f"a program gets its task on its standard input, whole ({len(WORD.encode())} bytes) and with an end")
ok(real_program([sys.executable, str(echo), "x"], str(scratch), dict(os.environ), 30, None)[0] == "x\n", "without a task its input is empty and ends at once")
t0 = time.time()
out5, _, code5 = real_program([sys.executable, str(hang)], str(scratch), dict(os.environ), 1, None, WORD)
ok(code5 is None and out5 == "started\n" and time.time() - t0 < 10, "a program that never reads its task is stopped when its time is over, as any other")
calls.clear()
den.run_program = pretend([Script("ok") for _ in den.HARNESSES], calls)
later = [den.run_harness(h, "Mia hat am Montag Geburtstag", writer, agent="writer")["problem"] for h in den.makers.FILES]
ok(not calls and [x["kind"] for x in later] == ["signin"] * 2, "Grok and Antigravity are not started while nobody has signed in there, and the answer says so")
real_barred, den.barred = den.barred, lambda harness, p: ""
for h in den.HARNESSES:
    den.run_harness(h, "Mia hat am Montag Geburtstag", writer, agent="writer", session="s1")
den.barred = real_barred
ok([c[0] for c in calls] == [x["bin"] for x in den.HARNESSES.values()] and all(c.task == den.makers.task(h, "Mia hat am Montag Geburtstag") and "Mia" not in " ".join(c) for h, c in zip(den.HARNESSES, calls)) and json.loads(calls[list(den.HARNESSES).index("antigravity")].task)["message"]["content"] == "Mia hat am Montag Geburtstag",
   "on each of the five programs the task is handed over that way and is nowhere in the command line")
ok(den.shown_path(str(runner / "work" / "2026-12-24_plan" / "index.html"), runner) == "work/2026-12-24_plan/index.html" and den.shown_path("STATE.md", runner) == "STATE.md"
   and den.shown_path("/etc/passwd", runner) == "passwd" and den.shown_path("../writer/ROLE.md", runner) == "ROLE.md" and den.shown_path("a\nb\x1b.md", runner) == "ab.md"
   and len(den.shown_path("work/" + "x" * 300 + ".md", runner)) == 80 and den.shown_path(None, runner) == "",
   "a file's name for the page: its path inside the Mate's folder, of a file elsewhere only its own name, never longer than 80 characters")

print("\nticket 13, 5: when no free model answers")
den.run_program = play([], calls)
for i, m in enumerate(FREE):
    den.block_free(m, 1800 + 600 * i)
calls.clear()
hello = den.post_message(runner, "Hallo?") + ".md"
m = ask("GET", "/api/agents/runner/talk")[2]["mate"]
iso = lambda x: datetime.datetime.fromtimestamp(x, datetime.timezone.utc).isoformat(timespec="seconds")
ok(m["state"] == "wait" and m["open"] == 1 and m["busy"] is False and m["now"] is None and m["until"] == iso(den.free_wait_until())
   and 1800 < den.free_wait_until() - time.time() < 1900, "the first answer to the page after the message says it: the Mate waits, until about when (the service's guess)")
ok(next(a for a in den.agents() if a["name"] == "runner")["state"] == "wait", "the loop starts no run")
den.tick("runner", "opencode", runner)   # and a run started all the same asks nobody
ok(calls == [] and den.open_messages(runner) == [hello] and den.RUNS["runner"]["last"]["ok"] is None and den.load_session("runner")["id"] == "ses1",
   "no model the box knows to be refused is asked; the message stays open and the Mate keeps its conversation for afterwards")
ok(all(page_text.count(f'"{k}": "') == 5 for k in ("nofree", "nofree_wait", "nofree_connect")) and '"wait_free"' not in page_text,
   "the page has the sentence for it in its five languages: wait, or connect a subscription or an API key")
den._FREE["blocked"][FREE[2]] = time.time() - 1
ok(ask("GET", "/api/agents/runner/talk")[2]["mate"]["state"] == "work", "when the first model's time is over the Mate goes on")
den.run_program = no_program

# ---------- ticket 15: a Mate's view after his first look ----------
print("\nticket 15, rows 1 and 2: a question is one by the mark a Mate sets")
den._FREE["blocked"].clear()
den.RUNS.clear()
subprocess.run(["den-spawn", "asker", "opencode", "Helps."], check=True, capture_output=True, env=dict(os.environ))
asker = scratch / "beasts" / "asker"
a_in, a_out = asker / "talk" / "inbox", asker / "talk" / "outbox"
stamp = lambda i: f"20270105T10{i:02d}00Z-aaaa"   # file names in the order they were written, one a minute


def wrote(i, text, answer=None, head=""):
    """A message in the Mate's inbox, and the Mate's answer file if one is given."""
    (a_in / f"{stamp(i)}.md").write_text(head + text + "\n")
    if answer is not None:
        (a_out / f"{stamp(i)}.md").write_text(answer)


seen_by_page = lambda: ask("GET", "/api/agents/asker/talk")[2]
card = lambda name="asker": next(a for a in ask("GET", "/api/state")[2]["agents"] if a["name"] == name)
wrote(1, "hallo", "Hallo! Ich bin dein Concierge. Womit soll ich anfangen?\n")
wrote(2, "hallo", "Schön, dass du da bist.\n\nWas kann ich für dich tun?\n")
t = seen_by_page()
ok(den.asks(asker) is None and card()["state"] == "rest" and card()["question"] is None and t["mate"]["state"] == "rest" and t["mate"]["question"] is None
   and {k: v for k, v in t["talk"][1].items() if k not in ("at", "done")} == {"id": stamp(2), "q": "hallo\n", "a": "Schön, dass du da bist.\n\nWas kann ich für dich tun?\n", "ask": None, "from": None, "re": None},
   'his two greetings ("womit soll ich anfangen?", "Was kann ich für dich tun?"): a polite last sentence is no question, the Mate rests')
whole = "Wofür soll der neue Mate sein: für den Garten, die Küche oder etwas anderes? Und wie soll er heißen?"
wrote(3, "Leg bitte einen neuen Mate an", f"Gern, das mache ich.\nDafür brauche ich noch etwas von dir.\n\nQUESTION: {whole}\n")
t, c = seen_by_page(), card()
want = {"id": stamp(3), "text": whole, "short": whole}
ok(den.asks(asker) == want and c["state"] == "need" and c["question"] == want and t["mate"]["state"] == "need" and t["mate"]["question"] == want,
   "an answer that ends with the line QUESTION: ... holds a question: the state is need, and the page gets the message it belongs to and the question's own words")
ok(t["talk"][2]["a"] == "Gern, das mache ich.\nDafür brauche ich noch etwas von dir.\n" and t["talk"][2]["ask"] == whole
   and "QUESTION" not in json.dumps(t) and "QUESTION" not in json.dumps(ask("GET", "/api/state")[2]),
   "the page gets the answer without the question's line and the question's words beside it; the mark itself is never passed on")
forms = {
    "QUESTION: Wie heißt er?": ("", "Wie heißt er?"),
    "Text.\n\n**QUESTION:** Wie heißt er?\n": ("Text.\n", "Wie heißt er?"),
    "Text.\n> QUESTION: Wie heißt er?": ("Text.\n", "Wie heißt er?"),
    "Text.\n- **QUESTION: Wie heißt er?**\n\n": ("Text.\n", "Wie heißt er?"),
    "Text.\nQUESTION:\nWie heißt er?\n": ("Text.\n", "Wie heißt er?"),
    "Text.\nQUESTION: Wie heißt er?\nQUESTION: Und wofür ist er da?\n": ("Text.\n", "Wie heißt er?\nUnd wofür ist er da?"),
    "Text.\nQUESTION: Wie heißt er?\n\nSag es mir einfach.\n": ("Text.\n", "Wie heißt er?\nSag es mir einfach."),
    "QUESTION: früh\n\nDann viel Text.\n\nQUESTION: Wie heißt er?\n": ("früh\n\nDann viel Text.\n", "Wie heißt er?"),
}
got = {k: den.split_answer(k) for k in forms}
ok(got == forms, "the mark as models type it: alone, in bold, quoted, in a list, with the question on the next line, twice, with a line after it. Read: "
   + "; ".join(repr(v[1]) for v in got.values()) if got == forms else "the mark is read wrongly: " + "; ".join(f"{k!r} -> {v!r}" for k, v in got.items() if v != forms[k]))
none = ["Was kann ich für dich tun?\n", "Soll ich anfangen? QUESTION: nicht am Zeilenanfang\n", "Question: klein geschrieben?\n", "FRAGE: Wie heißt er?\n",
        "QUESTION Wie heißt er?\n", "question: wie heißt er?\n", "Die QUESTION: steht mitten im Satz?\n", "", "Fertig.\n"]
ok(all(den.split_answer(x) == (x, "") for x in none) and den.split_answer("Fertig.\nQUESTION:\n") == ("Fertig.\n", "") and den.split_answer("QUESTION:   \n") == ("", ""),
   "nothing is guessed: a question mark, the word in small letters, in another language, without its colon or inside a line makes no question; the mark with nothing after it makes none either")
long_q = "Wie soll der neue Mate heißen und was genau soll er tun? " * 30
cut_q = den.cut(long_q, den.ASK_CARD)
wrote(4, "Noch einer", "Gern.\n\nQUESTION: " + long_q + "\n", head="From: box\n\n")
q4 = den.asks(asker)
ok(q4["id"] == stamp(4) and len(q4["short"]) <= den.ASK_CARD and q4["short"].endswith(" ...") and long_q.startswith(q4["short"][:-4]) and q4["short"] == cut_q
   and len(q4["text"]) <= den.ASK_KEEP and den.cut("kurz", 160) == "kurz" and den.cut("zwei  Zeilen\nwerden eine", 160) == "zwei Zeilen werden eine",
   f"for a card the question's words are cut at a word, with three dots ({len(q4['short'])} of {len(long_q)} characters); a long question is kept up to {den.ASK_KEEP}")
(a_in / f"{stamp(4)}.md").unlink()
(a_out / f"{stamp(4)}.md").unlink()

# gone once the person wrote, before the Mate has answered
wrote(5, "Für den Garten. Er soll Beet heißen.")
t, c = seen_by_page(), card()
ok(den.asks(asker) is None and c["question"] is None and c["state"] == "work" and t["mate"]["question"] is None and t["mate"]["state"] == "work"
   and t["talk"][2]["ask"] == whole and t["talk"][3]["a"] is None and t["talk"][3]["ask"] is None,
   "once the person has sent a message after it no question is open, before the Mate has answered; the question's words stay with their answer")
(a_out / f"{stamp(5)}.md").write_text("Beet ist angelegt. Du findest ihn auf der Seite.\n")
ok(den.asks(asker) is None and card()["state"] == "rest", "the Mate's answer without the mark: it rests, the earlier question is answered")

# what else the person reads, and what goes to another Mate
wrote(6, "Feldsalat und Grünkohl.", "Der Garten sagt: Feldsalat und Grünkohl.\n\nQUESTION: Soll ich beides auf die Liste setzen?\n", head="From: cook\nRe: 20270105T100000Z-0a0a\nHops: 1\n\n")
ok((den.asks(asker) or {}).get("id") == stamp(6) and card()["state"] == "need", "a question in the answer to what another Mate sent back counts: the person reads that answer")
wrote(7, "Was wächst im Januar?", "Feldsalat.\n\nQUESTION: Meinst du drinnen oder draußen?\n", head="From: cook\nHops: 1\n\n")
ok((den.asks(asker) or {}).get("id") == stamp(6), "an answer to another Mate's question goes to that Mate: its mark is no question for the person, and it does not hide the one that is open")
wrote(8, "Die Box hat eine Datei neben deine gelegt.", "Ich habe die neue Fassung gelesen.\n", head="From: box\n\n")
ok((den.asks(asker) or {}).get("id") == stamp(6) and seen_by_page()["talk"][-2]["ask"] == "Meinst du drinnen oder draußen?",
   "nor does a later answer to the box or to a Mate: the question stays open until the person writes")
wrote(9, "Ja, beides.")
ok(den.asks(asker) is None, "the person writes: it is gone")
(a_out / f"{stamp(9)}.md").write_text("Steht auf der Liste.\n")
wrote(10, "Danke", "Gern.\n\nQUESTION: Soll ich dich morgen daran erinnern?\n")
den.post_message(writer, "GEHEIMEFRAGE")
text = den.report()
ok("- asker: need · on opencode · model: the service's · has a question: yes" in text and "erinnern" not in text and "- cook: " in text and "has a question: no" in text,
   "the helper's report says which Mate has a question, without a word of it")
rules, skill = (app / "template" / "AGENTS.md").read_text(), (app / "template" / ".agents" / "skills" / "tick" / "SKILL.md").read_text()
ok(all(den.ASK_MARK in x and "every language" in x and "greeting" in x for x in (rules, skill)) and "When you need the person's answer" in rules and "What can I do" in rules
   and (asker / "AGENTS.md").read_text() == rules and (asker / ".agents" / "skills" / "tick" / "SKILL.md").read_text() == skill,
   "the template tells a Mate the mark, that it has one form in every language, when to set it and that a greeting or a polite last sentence gets none; a new Mate is born with both files")
ok('endswith(("?"' not in (app / "server" / "den.py").read_text(), "the old rule (a last line that ends with a question mark) is gone from the server")

print("\nticket 15, rows 4 and 5: a model for each Mate, the service's being the default")
for d in (runner, writer, helper, asker):
    for f in list((d / "talk" / "inbox").glob("*.md")) + list((d / "talk" / "outbox").glob("*.md")):
        f.unlink()
    den.session_file(d.name).unlink(missing_ok=True)
den.RUNS.clear()
den._FREE["blocked"].clear()
for k in den.KEY_NAMES:
    den.write_keys({k: ""})
den.save_settings({"daily_cap_usd": 0, "claude_model": "", "opencode_model": "", "vibe_model": ""})
OFFERS = FREE + ["openai/gpt-5.5", "anthropic/claude-sonnet-5", "tiny/model-1"]
den.opencode_models = lambda refresh=True: list(OFFERS)
den.model_window = lambda m, fetch=True: 64000 if m in SMALL else None
SMALL = {"tiny/model-1"}
den._CL_MODELS.update(at=time.time(), list=[{"value": "opus", "name": "Opus 5.6"}, {"value": "sonnet", "name": "Sonnet 5.6"}, {"value": "haiku", "name": "Haiku 5.5"}])
den._VIBE.update(at=time.time(), list=["mistral-large-4-0", "mistral-5-0-flash"], windows={})
toml = lambda d: (d / "beast.toml").read_text()
mine = lambda name: card(name)["mine"]
post = lambda path, body: ask("POST", path, {"Content-Type": "application/json", "X-Den": "1"}, body)
born = den.beast_conf(runner)["born"]
ok(den.mate_model(runner, "opencode") == {"own": "", "lost": False, "small": False, "model": ""} and mine("runner") is None and "model" not in toml(runner),
   "a Mate without a model of its own follows its service: nothing about a model stands in its beast.toml")

# set, on the Mate's card
den.write_file(den.session_file("runner"), json.dumps({"id": "old", "harness": "opencode", "born": born}))
code, _, j, _ = post("/api/agents/runner/model", {"model": "openai/gpt-5.5"})
ok(code == 200 and j == {"ok": True} and toml(runner) == f'harness = "opencode"\nloop = true\nborn = "{born}"\nmodel = "openai/gpt-5.5"\n'
   and den.mate_model(runner, "opencode") == {"own": "openai/gpt-5.5", "lost": False, "small": False, "model": "openai/gpt-5.5"}
   and mine("runner") == {"model": "openai/gpt-5.5", "lost": False, "small": False}, "set: the Mate's own model stands in its beast.toml (key model), beside what stood there: " + toml(runner).replace("\n", " | "))
ok(den.load_session("runner") is None and den.settings()["opencode_model"] == "" and mine("helper") is None, "another model starts that Mate's conversation fresh; the service's model and the other Mates are untouched")
refused = [post("/api/agents/runner/model", {"model": m})[0] for m in ("openai/gpt-9", "tiny/model-1", "bad name; rm -rf /", "mistral-large-4-0")]
ok(refused == [400] * 4 and den.beast_conf(runner)["model"] == "openai/gpt-5.5" and post("/api/agents/runner/model", {"model": "openai/gpt-5.5"})[0] == 200,
   "only a model the Mate's service offers now can be set: one it does not list, one that holds too little, a name that is none and another service's model are refused")

# used by the run, by what counts as money, by the state and by the report
m1 = den.post_message(runner, "Hallo") + ".md"
calls.clear()
den.LOG.clear()
noted, real_step = [], den.run_step
den.run_step = lambda name, kind, head=None, **what: (noted.append(dict(what, kind=kind)), real_step(name, kind, head, **what))[1]
den.run_program = play([[(0.0, writes(m1, "Hallo!\n")), (0.0, FINISH), (0.0, event("text", text="ok"))]], calls)
den.tick("runner", "opencode", runner)
ok(len(calls) == 1 and calls[0][calls[0].index("-m") + 1] == "openai/gpt-5.5" and noted[0] == {"kind": "ask", "model": "openai/gpt-5.5", "svc": "opencode", "free": False, "fresh": True}
   and "tick runner opencode fresh openai/gpt-5.5" in den.LOG and den.RUNS["runner"]["last"]["model"] == "openai/gpt-5.5" and den.load_session("runner")["model"] == "openai/gpt-5.5",
   "the Mate's run asks its own model, not the free one the service would take: " + " ".join(calls[0][:8]))
m2 = den.post_message(runner, "Und jetzt?") + ".md"
den.run_program = play([[(0.0, writes(m2, "Gut.\n")), (0.0, FINISH), (0.0, event("text", text="ok"))]], calls)
den.tick("runner", "opencode", runner)
ok(den.RUNS["runner"]["last"]["continued"] is True and "-s" in calls[-1] and calls[-1][calls[-1].index("-m") + 1] == "openai/gpt-5.5", "its conversation continues on that model")
m3 = den.post_message(runner, "Noch da?") + ".md"
n = len(calls)
den.run_program = play([[(0.0, REFUSED)], [(0.0, REFUSED)]], calls)
den.tick("runner", "opencode", runner)
ok(all(c[c.index("-m") + 1] == "openai/gpt-5.5" for c in calls[n:]) and den.free_blocked() == {} and den.RUNS["runner"]["last"]["ok"] is False and (runner / "talk" / "outbox" / m3).exists(),
   "a model that was chosen is never replaced: when it refuses, no free model is asked in its place, and the person is told")
den.run_step = real_step
den.RUNS.clear()
ok(card("runner")["paid"] is False and card("helper")["paid"] is False and ask("GET", "/api/state")[2]["costs"]["counted"] == [],
   "without the key of its model's provider the Mate's runs cost nothing")
den.write_keys({"OPENAI_API_KEY": "sk-openai-test-000111222333"})
state_now = ask("GET", "/api/state")[2]
ok(card("runner")["paid"] is True and card("helper")["paid"] is False and card("asker")["paid"] is False and state_now["costs"]["counted"] == ["opencode"] and den.costs_money("opencode") is False,
   "with that key in the box a run of this Mate costs money; the Mates that follow the service's free model do not, and the page is told that money is counted")
(conf / "costs.jsonl").write_text("")
m4 = den.post_message(runner, "Was kostet das?") + ".md"
den.session_file("runner").unlink(missing_ok=True)
den.run_program = play([[(0.0, writes(m4, "Etwas.\n")), (0.0, event("step_finish", cost=0.25, tokens={"input": 10, "output": 5, "reasoning": 0, "cache": {"read": 0, "write": 0}})), (0.0, event("text", text="ok"))]], calls)
den.tick("runner", "opencode", runner)
ok(rows()[-1]["paid"] is True and rows()[-1]["usd"] == 0.25 and den.costs()["per_agent"] == {"runner": 0.25}, "its run is booked as money spent: " + json.dumps(rows()[-1]))
den.save_settings({"daily_cap_usd": 0.2})
for m in FREE:
    den.block_free(m, 1800)
den.post_message(runner, "Weiter")
den.post_message(helper, "Weiter")
st = {a["name"]: (a["state"], a["waits_free"]) for a in den.agents()}
ok(den.over_cap() and st["runner"] == ("limit", False) and st["helper"] == ("wait", True) and den.mate_now(runner)["state"] == "limit" and den.mate_now(helper)["state"] == "wait"
   and den.mate_state(runner, "opencode", True, False, 1, None)[0] == "limit" and den.mate_state(helper, "opencode", True, False, 1, None)[0] == "wait",
   "the one rule follows the Mate's model: at the daily limit the Mate on a paid model of its own is stopped, and the free models' pause holds only the Mates that run on them: " + json.dumps(st))
den.save_settings({"daily_cap_usd": 0})
ok({a["name"]: a["state"] for a in den.agents()}["runner"] == "work" and den.mate_now(runner)["until"] is None, "without the limit it works, while every free model pauses")
text = den.report()
ok("- runner: work · on opencode · model: openai/gpt-5.5 (its own) · has a question: no · costs money: yes" in text
   and "- helper: wait · on opencode · model: the service's · has a question: no · costs money: no" in text, "the helper's report names the Mate's own model, and whether its runs cost money")

# the pretend box of the page exercise decides the same about a Mate with a model of its own
if shutil.which("node") and rule:
    facts = []
    for key, lost in itertools.product((True, False), (False, True)):
        den.write_keys({"OPENAI_API_KEY": "sk-openai-test-000111222333" if key else ""})
        den.opencode_models = lambda refresh=True, lost=lost: [m for m in OFFERS if not (lost and m == "openai/gpt-5.5")]
        den.save_settings({"daily_cap_usd": 0.2})
        a = next(x for x in den.agents() if x["name"] == "runner")
        facts.append(([key, lost], [a["state"], a["paid"], a["waits_free"], a["mine"]["lost"]]))
    den.opencode_models = lambda refresh=True: list(OFFERS)
    den.save_settings({"daily_cap_usd": 0})
    js = "var B, out = [];\n" + rule.group(0) + "\nJSON.parse(process.argv[1]).forEach(function (c) { B = {state: {keys: {OPENAI_API_KEY: c[0]}, opencode: {chosen: '', auto: 'opencode/x-free'}, " \
        "harnesses: {claude: {}, vibe: {}, opencode: {}}, costs: {cap_usd: 5, today_usd: 5}, free: {wait_until: '2026-12-24T12:00:00Z'}, update: {running: false}, " \
        "agents: [{harness: 'opencode', loop: true, busy: false, open: 1, last: null, mine: {model: 'openai/gpt-5.5', lost: c[1]}}]}}; rule(); var a = B.state.agents[0]; " \
        "out.push([a.state, a.paid, a.waits_free, a.mine.lost]); });\nconsole.log(JSON.stringify(out));"
    theirs = json.loads(subprocess.run(["node", "-e", js, json.dumps([f[0] for f in facts])], capture_output=True, text=True, check=True).stdout)
    ok(theirs == [f[1] for f in facts] and [f[1][0] for f in facts] == ["limit", "wait", "work", "wait"],
       "the pretend box of the page exercise decides as the server does for a Mate with a model of its own (the provider's key there or not, the model still offered or not): "
       + json.dumps([f[1] for f in facts]) + (" against " + json.dumps(theirs) if theirs != [f[1] for f in facts] else ""))
den.write_keys({"OPENAI_API_KEY": "sk-openai-test-000111222333"})

# fallen back: the service does not offer the model any more
den._FREE["blocked"].clear()
for f in list((runner / "talk" / "inbox").glob("*.md")) + list((helper / "talk" / "inbox").glob("*.md")):
    f.unlink()
den.session_file("runner").unlink(missing_ok=True)
den.opencode_models = lambda refresh=True: [m for m in OFFERS if m != "openai/gpt-5.5"]
ok(den.mate_model(runner, "opencode") == {"own": "openai/gpt-5.5", "lost": True, "small": False, "model": ""} and mine("runner") == {"model": "openai/gpt-5.5", "lost": True, "small": False}
   and card("runner")["paid"] is False and den.beast_conf(runner)["model"] == "openai/gpt-5.5",
   "a model of its own that the service no longer offers: the Mate follows the service's model, the page is told (lost), and its choice is kept in beast.toml")
m5 = den.post_message(runner, "Geht es noch?") + ".md"
calls.clear()
den.LOG.clear()
den.run_program = play([[(0.0, writes(m5, "Ja.\n")), (0.0, FINISH), (0.0, event("text", text="ok"))]], calls)
den.tick("runner", "opencode", runner)
ok(len(calls) == 1 and calls[0][calls[0].index("-m") + 1] == FREE[0] and any("tick runner its own model is not offered now" in x for x in den.LOG) and rows()[-1]["paid"] is False,
   "for that run the service's model is asked (here the first free model), the server's line says so, and the run costs nothing")
ok("- runner: rest · on opencode · model: openai/gpt-5.5 (its own, not offered now: the service's is asked)" in den.report(), "the report says it too")
den.opencode_models = lambda refresh=True: []
ok(den.mate_model(runner, "opencode")["lost"] is False and den.mate_model(runner, "opencode")["model"] == "openai/gpt-5.5",
   "while the box does not know the service's list (just started) nothing is said to be missing from it")
den.opencode_models = lambda refresh=True: list(OFFERS)
ok(mine("runner") == {"model": "openai/gpt-5.5", "lost": False, "small": False}, "when the service offers it again the Mate runs on it again")

# the rules of ticket 11: a chosen model that holds too little is kept and named as small
SMALL.add("openai/gpt-5.5")
ok(den.too_small("opencode", "openai/gpt-5.5") and den.mate_model(runner, "opencode") == {"own": "openai/gpt-5.5", "lost": False, "small": True, "model": "openai/gpt-5.5"}
   and mine("runner")["small"] is True and "openai/gpt-5.5" not in ask("GET", "/api/state")[2]["opencode"]["models"] and "model: openai/gpt-5.5 (its own, small)" in den.report(),
   "a model of its own that is known to hold less than the minimum is kept and named as small (the list no longer offers it to others)")
SMALL.discard("openai/gpt-5.5")

# cleared, and cleared on a change of program
den.write_file(den.session_file("runner"), json.dumps({"id": "old", "harness": "opencode", "born": born}))
code, _, j, _ = post("/api/agents/runner/model", {"model": ""})
ok(code == 200 and toml(runner) == f'harness = "opencode"\nloop = true\nborn = "{born}"\n' and mine("runner") is None and den.load_session("runner") is None
   and den.mate_model(runner, "opencode")["model"] == "", "cleared: the key is gone from beast.toml, the Mate follows its service again, its conversation starts fresh")
post("/api/agents/runner/model", {"model": "anthropic/claude-sonnet-5"})
code = post("/api/agents/runner/harness", {"harness": "opencode"})[0]
ok(code == 200 and den.beast_conf(runner).get("model") == "anthropic/claude-sonnet-5", "choosing the same program again changes nothing about the Mate's model")
code = post("/api/agents/runner/harness", {"harness": "claude"})[0]
ok(code == 200 and "model" not in den.beast_conf(runner) and den.beast_conf(runner)["harness"] == "claude" and den.beast_conf(runner)["born"] == born and mine("runner") is None
   and "Harness: claude" in (runner / "ROLE.md").read_text(), "a change of program clears the Mate's model: on the new program it follows that service")

# Claude Code and Vibe: the Mate's own model is the one the program is started with, the others get the service's
den.save_settings({"claude_model": "opus"})
ok(post("/api/agents/runner/model", {"model": "sonnet"})[0] == 200 and post("/api/agents/runner/model", {"model": "openai/gpt-5.5"})[0] == 400, "on Claude Code the Mate's model is one of Claude Code's")
den.post_message(runner, "Hallo")
den.post_message(writer, "Hallo")
calls.clear()
den.run_program = pretend([Program(0.1, session="r1"), Program(0.1, session="w2")], calls)
den.tick("runner", "claude", runner)
den.tick("writer", "claude", writer)
model_of = lambda cmd: cmd[cmd.index("--model") + 1] if "--model" in cmd else None
ok([model_of(c) for c in calls] == ["sonnet", "opus"], "a Mate with a model of its own is started with it, a Mate without one with the service's: " + json.dumps([model_of(c) for c in calls]))
den.save_settings({"claude_model": "haiku"})
ok(den.load_session("runner") is not None and den.load_session("writer") is None,
   "another model for the service starts fresh the conversations of the Mates that follow it; the Mate with a model of its own keeps its conversation")
os.environ["DEN_CLAUDE_MODEL"] = "opus"
ok(den.mate_model(runner, "claude")["model"] == "opus" and den.mate_model(runner, "claude")["own"] == "sonnet", "a model set through the environment (the bench) comes before both")
os.environ.pop("DEN_CLAUDE_MODEL")
den.save_settings({"claude_model": ""})
ok(post("/api/agents/cook/model", {"model": "mistral-large-4-0"})[0] == 200 and mine("cook")["model"] == "mistral-large-4-0", "a Mate on Vibe takes one of Vibe's models")
den.post_message(cook, "Hallo")
calls.clear()
den.run_program = pretend([Script("ok")], calls)
den.tick("cook", "vibe", cook)
ok(model_of(calls[0]) == "mistral-large-4-0" and calls[0][0] == "vibe", "on Vibe too: " + " ".join(calls[0][:1] + calls[0][-4:]))
ok(post("/api/agents/nobody/model", {"model": ""})[0] == 404 and ask("POST", "/api/agents/cook/model", {"Content-Type": "text/plain"}, {"model": ""})[0] == 415,
   "the route keeps the door's rules: no such Mate, and no request that is not JSON")
den.run_program = no_program

# ---------- ticket 14: what the box knows about the person and the family, shared by all Mates ----------
print("\nticket 14: what all Mates know about the person")
K, day = den.KNOW, datetime.date.today().isoformat()
den.save_settings({"language": "Deutsch"})
for name, harness in (("lena", "claude"), ("otto", "opencode")):
    subprocess.run(["den-spawn", name, harness, "Helps."], check=True, capture_output=True, env=dict(os.environ))
lena, otto = scratch / "beasts" / "lena", scratch / "beasts" / "otto"
notes = lambda who, text: subprocess.run(["den-know", text], cwd=scratch / "beasts" / who, capture_output=True, text=True, env=dict(os.environ, DEN_AGENT=who))
line = lambda who, text: f"- {day}{' ' + who if who else ''}: {text}"
view = lambda: ask("GET", "/api/know")[2]
mark = lambda text: [e["id"] for e in view()["entries"] if e["text"] == text][0]
shared = K.path(den.BEASTS)
ok(K.FOLDER == "_household" and den.agent_dir(K.FOLDER) is None and den.KNOW_CMD == "den-know" and not (app / "bin" / "__pycache__").exists() and den.run_env()["DEN_CONF"] == str(conf),
   "the folder is _household and no Mate can have that name; the server runs the command's own code and leaves nothing beside it; a Mate's run is told where the box keeps its small files")
code, _, j, _ = ask("GET", "/api/state")
ok(code == 200 and j["know"] == {"count": 0, "stamp": ""} and not shared.exists(), "before anything is known the box's state says so, and asking for the state lays no file")
j = view()
ok(j["entries"] == [] and j["where"] == ["_household", "about.md"] and j["max"] == K.ENTRY_MAX and j["left_out"] == 0 and shared.read_text() == K.HEADER[K.language()] + "\n"
   and shared.read_text().startswith("# Was die Box"), "the page's look at the notes lays the file with the lines that explain it, in the person's language")
r = notes("otto", "Mia isst keinen Fisch.")
j, st = view(), ask("GET", "/api/state")[2]["know"]
ok(r.returncode == 0 and st["count"] == 1 and st["stamp"] == j["stamp"] != "" and {k: v for k, v in j["entries"][0].items() if k != "id"} == {"when": day, "who": "otto", "text": "Mia isst keinen Fisch."}
   and re.fullmatch(r"[0-9a-f]{12}", j["entries"][0]["id"]), "a Mate's entry reaches the page with a mark, the day, the Mate's name and its words; the state names the number and a mark of the file")
text = den.report()
ok("Mia" not in text and "Fisch" not in text, "the helper's report holds no word of what the box knows about the person")
# a fresh start
den.session_file("lena").unlink(missing_ok=True)
probe = den.post_message(lena, "Hallo") + ".md"
task = den.tick_prompt(lena, [probe], True, "claude")
block = f"===== ../_household/about.md: what the box knows about the person and the family =====\n{line('otto', 'Mia isst keinen Fisch.')}\n===== end of ../_household/about.md ====="
ok(block in task and task.index("===== guidance/person.md") < task.index("What the box knows about the person and the family, shared by all Mates") < task.index(block)
   and "do not run `den-know` to read it" in task, "a fresh start on Claude Code is handed the file after the Mate's own files, and is told that it has read it")
ok(den.tick_prompt(otto, [probe], True, "opencode") == den.TICK_PROMPT and "den-know" in (otto / ".agents" / "skills" / "tick" / "SKILL.md").read_text().split("2. ")[0],
   "where the box hands no files the fresh task stays the plain one, and the first step of the skill tick has the Mate run den-know")
calls.clear()
den.run_program = pretend([Program(0.1, session="k1")], calls)
den.tick("lena", "claude", lena)
ok(block in calls[0].task and K.seen("lena") == [line("otto", "Mia isst keinen Fisch.")] and (conf / "know" / "lena.json").is_file(),
   "the fresh run gets that task, and the box notes in a small file of its own what the Mate has of the shared file")
# a continued conversation
again = lambda: (den.post_message(lena, "Und jetzt?"), calls.clear(), setattr(den, "run_program", pretend([Program(0.1, session="k1")], calls)), den.tick("lena", "claude", lena), calls[0])[-1]
cmd = again()
ok("--resume" in cmd and "box knows" not in cmd.task and "_household" not in cmd.task and len(cmd.task) < 700, f"nothing changed: a continued run is handed nothing of the file ({len(cmd.task)} characters)")
plain = len(cmd.task)
notes("otto", "Ben ist sechs.")
news = den.know_news("lena", False)
ok(news[0] == "\n\nWhat the box knows about the person and the family (shared by all Mates; `den-know` prints it) changed since you last had it.\nNew entries:\n" + line("otto", "Ben ist sechs.")
   and den.know_news("lena", False) == news and K.seen("lena") == [line("otto", "Mia isst keinen Fisch.")],
   f"another Mate notes something: the Mate that goes on is handed that entry as new ({len(news[0])} characters); working that out notes nothing yet")
cmd = again()
ok("--resume" in cmd and cmd.task.count(news[0]) == 1 and len(cmd.task) == plain + len(news[0]) and K.seen("lena") == [line("otto", "Mia isst keinen Fisch."), line("otto", "Ben ist sechs.")],
   "its continued run gets exactly that more, and after the run the box has noted that the Mate has it")
cmd = again()
ok("box knows" not in cmd.task and len(cmd.task) == plain, "the run after it is handed nothing of the file again")
# the person changes one entry and removes another on the page
code, _, j, _ = post("/api/know", {"id": mark("Mia isst keinen Fisch."), "text": "Mia isst wieder Fisch."})
ok(code == 200 and j["ok"] is True and [(e["who"], e["when"], e["text"]) for e in j["entries"]] == [("", day, "Mia isst wieder Fisch."), ("otto", day, "Ben ist sechs.")],
   "the person changes an entry on the page: it is theirs now, with today's date, in its old place; the answer is the list as it stands")
code, _, j, _ = post("/api/know", {"id": mark("Ben ist sechs."), "remove": True})
ok(code == 200 and [e["text"] for e in j["entries"]] == ["Mia isst wieder Fisch."] and shared.read_text().count("\n- ") == 1, "and removes one: it is gone from the file")
cmd = again()
ok("\nThese entries no longer hold: the person removed or changed them. Do not use them any more:\n" + line("otto", "Mia isst keinen Fisch.") + "\n" + line("otto", "Ben ist sechs.")
   + "\nNew entries, among them the new words of a changed one:\n" + line("", "Mia isst wieder Fisch.") in cmd.task and K.seen("lena") == [line("", "Mia isst wieder Fisch.")],
   "the Mate that goes on is told in a sentence that the two entries no longer hold, and is handed the new words")
# the Mate notes something itself while a run hands it news: both are what it has afterwards
notes("otto", "Tom kocht dienstags.")


def noting(cmd, cwd, env, timeout, on_line=None, task=""):
    """A pretend run in which the Mate runs den-know itself, with the environment the box gives its run."""
    calls.append(Call(cmd, task))
    done = subprocess.run(["den-know", "Anna arbeitet donnerstags lang."], cwd=cwd, env=env, capture_output=True, text=True)
    calls.append(done)
    return Program(0.1, session="k1").stdout, "", 0


den.post_message(lena, "Merk dir das.")
calls.clear()
den.run_program = noting
den.tick("lena", "claude", lena)
ok(calls[1].returncode == 0 and line("lena", "Anna arbeitet donnerstags lang.") in calls[1].stdout and line("otto", "Tom kocht dienstags.") in calls[0].task
   and K.seen("lena") == [line("", "Mia isst wieder Fisch."), line("otto", "Tom kocht dienstags."), line("lena", "Anna arbeitet donnerstags lang.")],
   "a Mate that notes something during its run does so under its own name, and has it: with what the run handed it")
cmd = again()
ok("box knows" not in cmd.task and line("lena", "Anna arbeitet donnerstags lang.") in den.know_news("otto", False)[0], "its own entry is not handed back to it as new; another Mate gets it")
K.note_seen("lena", [x for x in K.lines(den.BEASTS) if " lena: " not in x])   # as after a fresh run in which the Mate noted something
news = den.know_news("lena", False)
ok(news[0] == "" and news[1] == K.lines(den.BEASTS) and len(news[1]) == 3, "an entry of its own that the box had not noted yet is not handed to the Mate either, and counts as what it has")
# a conversation that begins anew has nothing of the file: the whole file again
K.note_seen("lena", ["- an entry that is long gone"])
den.session_file("lena").unlink(missing_ok=True)
cmd = again()
ok("--resume" not in cmd and "no longer hold" not in cmd.task and cmd.task.split("===== ../_household/about.md")[-1].count("\n- ") == 3 and len(K.seen("lena")) == 3,
   "a conversation that begins anew is handed the file whole, and what the Mate had before is forgotten")
K.forget_seen("lena")
whole = den.know_news("lena", False)
ok("as it stands now. It replaces what you had of it before: an entry that is not below no longer holds." in whole[0] and whole[0].count("\n- ") == 3 and len(whole[1]) == 3,
   "a Mate that goes on and was handed nothing since its conversation began is handed the file whole, once")
# the limits
K.note_seen("lena", K.lines(den.BEASTS))
old = shared.read_text()
shared.write_text(old + "".join(f"- 2026-11-01 otto: Etwas Älteres, Nummer {i}, das die Familie vor langer Zeit erzählt hat.\n" for i in range(1, 201)))
much = den.know_news("lena", False)[0]
left = re.search(r"end of \.\./_household/about\.md: the (\d+) oldest entries are left out here, `den-know --all` prints every entry =====$", much)
ok("as it stands now. It replaces what you had of it before" in much and left and int(left.group(1)) == 203 - much.count("\n- ") > 100
   and len(much) <= K.HAND_MAX + 600, f"a difference longer than the limit: the file as it stands, up to the limit ({len(much)} characters, the limit is {K.HAND_MAX})")
task = den.tick_prompt(lena, [probe], True, "claude")
ok(len(task) <= den.HAND_MESSAGE + sum(n for _, n in den.HAND_FILES) + 2500 + K.HAND_MAX + 600 and "Nummer 200," in task and "Nummer 1," not in task and ask("GET", "/api/know")[2]["left_out"] > 100,
   f"a fresh start is handed the newest entries up to the limit, and the page is told how many are left out ({ask('GET', '/api/know')[2]['left_out']})")
shared.write_text(old)
# the door
before = shared.read_bytes()
ok(ask("POST", "/api/know", {"Content-Type": "application/json"}, {"id": mark("Mia isst wieder Fisch."), "remove": True})[0] == 403
   and ask("POST", "/api/know", {"Content-Type": "text/plain", "X-Den": "1"}, {"id": mark("Mia isst wieder Fisch."), "remove": True})[0] == 415
   and ask("POST", "/api/know", {"Content-Type": "application/json", "X-Den": "1", "Origin": "https://example.org"}, {"id": mark("Mia isst wieder Fisch."), "remove": True})[0] == 403
   and shared.read_bytes() == before, "a change to the notes keeps the door's rules: the page's own header, JSON, the box's own page")
code, _, j, _ = post("/api/know", {"id": "0" * 12, "text": "nie da gewesen"})
code2, _, j2, _ = post("/api/know", {"id": mark("Mia isst wieder Fisch."), "text": "Das WLAN-Passwort ist Sommer2024"})
code3, _, j3, _ = post("/api/know", {"id": mark("Mia isst wieder Fisch."), "text": "x" * (K.ENTRY_MAX + 1)})
ok((code, j["error"], code2, j2["error"], code3, j3["error"]) == (409, "gone", 400, "secret", 400, "long") and len(j["entries"]) == 3 and shared.read_bytes() == before
   and all(f'"know_err_{k}"' in page_text for k in ("gone", "secret")),
   "an entry that is no longer as the page showed it, a password and too many words are refused, each with its reason and the list as it stands; the page has a sentence for the first two")
# ticket 16, row 8: the person adds a note of their own on the page
print("\nticket 16: the person's own note")
history = lambda: subprocess.run(["git", "-C", str(shared.parent), "log", "--format=%an | %s"], capture_output=True, text=True).stdout.splitlines()
had, commits = view()["entries"], len(history())
code, _, j, _ = post("/api/know", {"add": "  - Wir essen sonntags\n   bei Oma.  "})
ok(code == 200 and j.get("ok") is True and j.get("added") is True and j["entries"][:-1] == had
   and {k: v for k, v in j["entries"][-1].items() if k != "id"} == {"when": day, "who": "", "text": "Wir essen sonntags bei Oma."}
   and shared.read_text().endswith("\n" + line("", "Wir essen sonntags bei Oma.") + "\n"),
   "the person's own note stands at the end of the file as one line with the day and no name; the answer is the list as it stands and says that the note is new")
ok(history()[0] == "person | + Wir essen sonntags bei Oma." and len(history()) == commits + 1, f"it is the person's commit in the folder's history: {history()[0]}")
before = shared.read_bytes()
code, _, j2, _ = post("/api/know", {"add": "wir essen SONNTAGS bei oma"})
code3, _, j3, _ = post("/api/know", {"add": "Mia isst wieder Fisch."})
ok((code, j2.get("ok"), j2.get("added"), code3, j3.get("added")) == (200, True, False, 200, False) and j2["entries"] == j["entries"] and shared.read_bytes() == before and len(history()) == commits + 1,
   "the same thing written again is not added twice, be it the person's own or a note that stood there: the answer says so, the file and the history stay as they are")
refused = [post("/api/know", {"add": text}) for text in ("Das WLAN-Passwort ist Sommer2024", "x" * (K.ENTRY_MAX + 1), "   ", "", None, [])]
ok([(r[0], r[2].get("error")) for r in refused] == [(400, "secret"), (400, "long")] + [(400, "empty")] * 4 and all(r[2]["entries"] == j["entries"] for r in refused) and shared.read_bytes() == before,
   "a password, too many words and nothing at all are refused, each with its reason and the list as it stands: the person's own note is held to what a Mate's entry is held to")
ok(post("/api/know", {"add": "y" * K.ENTRY_MAX})[0] == 200 and shared.read_text().endswith(line("", "y" * K.ENTRY_MAX) + "\n"), f"a note of {K.ENTRY_MAX} characters is taken")
before = shared.read_bytes()
ok(ask("POST", "/api/know", {"Content-Type": "application/json"}, {"add": "Ohne den Kopf der Seite."})[0] == 403
   and ask("POST", "/api/know", {"Content-Type": "text/plain", "X-Den": "1"}, {"add": "Als Text."})[0] == 415
   and ask("POST", "/api/know", {"Content-Type": "application/json", "X-Den": "1", "Origin": "https://example.org"}, {"add": "Von einer anderen Seite."})[0] == 403
   and shared.read_bytes() == before, "the person's own note keeps the door's rules: the page's own header, JSON, the box's own page")
K.note_seen("lena", [x for x in K.lines(den.BEASTS) if "sonntags" not in x])
news = den.know_news("lena", False)[0]
ok("\nNew entries:\n" + line("", "Wir essen sonntags bei Oma.") in news and "no longer hold" not in news and "An entry without a name is the person's own word" in den.know_news("otto", True, "claude")[0],
   "a Mate that goes on with its conversation is handed the person's note as a new entry; a fresh start is told that an entry without a name is the person's own word")
ok(all(f'"{k}"' in page_text for k in ("know_add", "know_add_ph", "know_same")) and '{add: text}' in page_text, "the page has the field's name, the button's word and the sentence for a note that is already there, and sends the note's words alone")
den.run_program = no_program


print("\nTicket 41: a subscription that is used up for now")
VIBE_SAYS = "Your plan's monthly included Vibe usage is used up · resets 2027-01-01 00:00 UTC. Enable pay-as-you-go to keep going."
soon = time.time() + 7200
event = lambda status, at: json.dumps({"type": "rate_limit_event", "rate_limit_info": {"status": status, "resetsAt": at, "rateLimitType": "five_hour"}})
real_time, time.time = time.time, lambda: 1798340000.0     # 2026-12-27, 02:53 UTC
u = den.used_up("vibe", VIBE_SAYS, "")
ok(u["kind"] == "used" and u["until"] == 1798761600.0 and u["service"] == "Mistral", "Vibe's words are known, with the day on which it goes on")
late = den.used_up("vibe", VIBE_SAYS.replace("2027-01-01", "2029-01-01"), "")["until"], den.used_up("vibe", VIBE_SAYS.replace("2027-01-01 00:00 UTC", "soon"), "")["until"]
time.time = real_time
ok(late == (None, None), "a day that cannot be is not told")
u = den.used_up("claude", "You've hit your session limit · resets 3pm (Europe/Zurich)", event("allowed", 1) + "\n" + event("rejected", soon) + "\nno json rate_limit_event\n")
ok(u["until"] == soon and u["service"] == "Claude" and den.used_up("claude", "You've hit your weekly limit", "")["until"] is None, "Claude Code's event names the time; without one no time is told")
ok(not any(den.used_up(h, t, event("rejected", soon)) for h in ("claude", "vibe") for t in ("Invalid API key", "", None, "the speed limit on this road")), "any other failure stays what it is")
words = {l: den.fail_text({"problem": dict(u, until=soon)}, l) for l in ("Deutsch", "English", "Français", "Español", "Italiano")}
hour = f"{datetime.datetime.fromtimestamp(soon):%H:%M}"
ok(len(set(words.values())) == 5 and all("Claude" in w and hour in w and "{" not in w and "session limit" not in w for w in words.values()), "and the person reads it in each language, with the time")
w = den.fail_text({"problem": dict(u, until=None)}, "Deutsch")
ok("aufgebraucht. Schick mir" in w and "Läuft auf" in w, "without a time the sentence closes up")
w = den.fail_text({"problem": dict(u, until=time.time() + 5 * 86400)}, "Deutsch")
ok(re.search(r"Es geht am \d+\. [A-ZM]\w+ um \d\d:\d\d Uhr weiter", w), "a later day is named")

print("\nproblems:", len(bad))
sys.exit(1 if bad else 0)
