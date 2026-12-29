# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try a Mate that is opened to others in the family (ticket 46) without a box and without a real AI program: who may write to whose,
as each says it; the room in which somebody else's messages are answered: what lies in it and what does not, and with what a run
there begins (user, internet, sign-in, models, the admin's words, the day it counts for), for every part of the frame; what the
box's commands do for such a run; asking first: no run and no count before the yes, then no, yes and always; who reads what;
refusals that give nothing away; the pages made there; a new conversation; a Mate that goes; one that becomes the whole family's;
and what another person's Mate asks, which is answered in such a room too.
A run is a pretended one: the server makes it as ever (tick, run_harness, person_run), and where it would hand it to the
keeper this check looks at what it hands over, reads what lies there and writes an answer. The keeper is a pretend one, as in
tests/check_persons.py. Real runs, with users and a kernel that keep them in, are tried by tests/check_family.sh.
usage: python3 tests/check_open.py <apps/den folder> <empty scratch folder>
Required at the end of the last line: "problems: 0"
"""
import base64, contextlib, io, json, os, re, shutil, subprocess, sys, threading, time
from pathlib import Path

app, scratch = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
if scratch.exists() and any(scratch.iterdir()):
    sys.exit("the scratch folder must be empty")
beasts, conf = scratch / "beasts", scratch / "conf"
for d in (beasts, conf, scratch / "home/.claude"):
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


def stopped(kind, e, tb):
    import traceback
    traceback.print_exception(kind, e, tb)
    print(f"FAIL the check stopped here: {kind.__name__}: {e}\n\nchecks: {checks[0]}  problems: {len(bad) + 1}", flush=True)


sys.excepthook = stopped


# ---------- a pretend box ----------
class Conn:
    def close(self):
        pass


PLACES, FORGOTTEN, KEPT_OUT = {}, [], []     # KEPT_OUT: for whom the keeper does nothing just now
PAIR = re.compile(r"_rooms/(p[0-9]+p[0-9]+)")


def keeper(req, fds=(), secs=60):
    """As server/keeper.py answers, without users and rights: it knows the same places."""
    if req["do"] == "way":
        return {"way": "landlock", "why": "", "rights": True, "enters": True}, Conn(), None
    who, place = req["who"], req["place"]
    m = PAIR.fullmatch(place)
    if not (m and m[1] == who or re.fullmatch(r"p[0-9]{1,2}", who) and re.fullmatch(r"@[^\W_]([\w -]{0,38}\w)?", place)) or PLACES.get(who, place) != place or KEPT_OUT and who in KEPT_OUT:
        raise den.NotKept("the keeper: not a valid value")
    if req["do"] == "person":
        os.makedirs(beasts / place, exist_ok=True)
        PLACES[who] = place
    elif req["do"] == "move":
        if (beasts / place / req["mate"]).exists() or not (beasts / req["mate"]).is_dir():
            raise den.NotKept("the keeper: there is no such Mate")
        os.rename(beasts / req["mate"], beasts / place / req["mate"])
    elif req["do"] == "forget":
        FORGOTTEN.append((who, req["mate"]))
    return {"home": str(scratch / "homes" / who), "uid": 52000 + sum((int(n) + 2 * (f > 1)) * f for n, f in zip(re.findall(r"[0-9]+", who), (1, 100)))}, Conn(), None


def history(d):
    """All that the history of a Mate's folder holds, which its files do not show."""
    return subprocess.run(["git", "-C", str(d), "log", "--all", "-p"], capture_output=True, text=True).stdout


def committed(d):
    """As a real run ends: everything in the Mate's folder goes into its history."""
    for what in (["add", "-A"], ["-c", "user.name=x", "-c", "user.email=x@example.org", "commit", "-qm", "tick"]):
        subprocess.run(["git", "-C", str(d), *what], check=True, capture_output=True)


RUNS, DOING = [], []     # what each run was begun with; what the next one is to do besides answering


def run_program(cmd, cwd, env, timeout, on_line=None, task="", more=None):
    """In place of the keeper's run: what it was asked for is noted, with all that a run there could read, and the message is answered."""
    d = beasts / cmd["place"] / cmd["mate"]
    text = "\n".join(p.read_bytes().decode("utf-8", "replace") for p in sorted(d.rglob("*")) if p.is_file() and not p.is_symlink() and ".agents" not in p.parts)
    RUNS.append(dict(cmd, task=task, reads=text + history(d), files_there=sorted(p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file())))
    for do in DOING:
        do(cmd, d)
    DOING.clear()
    for m in den.open_messages(den.lies(cmd["env"]["DEN_AGENT"])[0] / cmd["mate"]):
        (d / "talk/outbox").mkdir(parents=True, exist_ok=True)
        (d / "talk/outbox" / m).write_text(f"ANSWER {len(RUNS)}\n")
    return json.dumps({"result": "LAST-WORDS", "session_id": f"s-{len(RUNS)}", "total_cost_usd": 0.0, "usage": {"input_tokens": 5}}), "", 0


def pass_(harness, links, model=""):
    return ({}, {"links": "MAIL-AND-CALENDAR"} if links else {"links": "none"}, 600) if harness == "claude" else ({}, {}, 600)


den.keeper, den.run_program, den.fresh_pass, den.open_door = keeper, run_program, pass_, lambda who: f"/door/{who}"
den.installed, den.signed_in = lambda h: h != "vibe", lambda h: True
den.opencode_models = lambda refresh=True: ["opencode/deepseek-v4.1-flash-free", "openai/gpt-5.5"]
den._CL_MODELS.update(at=time.time(), list=[{"value": "sonnet", "name": "Sonnet 5.6"}, {"value": "opus", "name": "Opus 5.6"}])
den.model_window = lambda m, fetch=True: None
den.log = lambda *a: den.LOG.append(" ".join(str(x) for x in a))


class Wire:
    def __init__(self, data):
        self.r, self.w = io.BytesIO(data), io.BytesIO()

    def makefile(self, mode, *a, **k):
        return self.r if "r" in mode else self.w

    def sendall(self, b):
        self.w.write(b)


def raw(method, path, body=None, word=""):
    head = {"Host": "localhost:7300", **({"X-Den": "1", "Content-Type": "application/json"} if method == "POST" else {}), **({"Cookie": f"den={word}"} if word else {})}
    data = b"" if body is None else json.dumps(body).encode()
    if body is not None:
        head["Content-Length"] = len(data)
    w = Wire((f"{method} {path} HTTP/1.1\r\n" + "".join(f"{k}: {v}\r\n" for k, v in head.items()) + "\r\n").encode() + data)
    den.H(w, ("127.0.0.1", 1), None)
    return re.sub(rb"\r\nDate: [^\r]*", b"", w.w.getvalue())


def ask(method, path, body=None, word=""):
    """(code, answer as JSON or its bytes)"""
    top, _, rest = raw(method, path, body, word).partition(b"\r\n\r\n")
    try:
        return int(top.split()[1]), json.loads(rest)
    except ValueError:
        return int(top.split()[1]), (top, rest)


get = lambda path, word: ask("GET", path, None, word)
post = lambda path, body, word: ask("POST", path, body, word)
AT = lambda name, what: f"/api/agents/{name}/{what}"
say = lambda name, text, word, **more: post(AT(name, "message"), dict(text=text, **more), word)
talk = lambda name, word: get(AT(name, "talk"), word)[1]["talk"]
sets = lambda name, word, **what: post(AT(name, "settings"), what, word)
frame = lambda who, **what: den.change_person(who, what)
of = lambda name, word: next((a for a in get("/api/state", word)[1]["agents"] if a["name"] == name), None)


def look(rounds=1):
    """The box's loop looks so often for something to do, and what it begins comes to its end."""
    real, n = den.agents, [0]

    def agents(*a):
        n[0] += 1
        if n[0] > rounds:
            raise SystemExit
        return real(*a)
    den.agents = agents
    sleep, den.time.sleep = time.sleep, lambda s: sleep(min(s, 0.02))
    try:
        t = threading.Thread(target=lambda: contextlib.suppress(SystemExit).__enter__() or loop())
        t.start()
        t.join()
        while any(r.get("running") for r in den.RUNS.values()):
            sleep(0.01)
    finally:
        den.agents, den.time.sleep = real, sleep


def loop():
    with contextlib.suppress(SystemExit):
        den.loop_thread()


for name in ("concierge", "nutrition", "finanzen", "garten"):
    subprocess.run([str(app / "bin/den-spawn"), name, "claude", f"JOB-OF-{name}."], check=True, capture_output=True)
den.save_settings({"language": "Deutsch"})
den.become_family({"name": "Mia", "kind": "child", "pin": "2468", "admin": {"name": "Paul", "pin": "1357"}})
den.add_person({"name": "Tom", "kind": "adult", "pin": "9753"}, "p1")
den.add_person({"name": "Ben", "kind": "child", "pin": "8642"}, "p1")
den.make_mate("p3", "reisen", "claude", "JOB-OF-reisen.")
den.make_mate("p2", "schule", "claude", "JOB-OF-schule.")
paul, mia, tom, ben = (den.remember(w, "", den.persons()[w]["pin"]) for w in ("p1", "p2", "p3", "p4"))
F, G, R, P = "@Paul/finanzen", "@Paul/garten", "@Tom/reisen", "@Familie/nutrition"
FM, FT, FB = f"{F}~p2", f"{F}~p3", f"{F}~p4"

# ---------- 1. as it was ----------
print("1. a family that is there already")
listed = json.loads(den.MATES.read_text())
den.write_file(den.MATES, json.dumps({a: {k: m[k] for k in ("door", "seen", "pages") if k in m} for a, m in listed.items()}))      # as a box from before wrote it
ok(all(m["lets"] == {} and m["whole"] is False for m in den.mates().values()), "the list from before says of no Mate that it is opened")
r = {(w, a): den.opened(a, w) for w in ("p1", "p2", "p3", "p4") for a in den.mates()}
ok(all(way == ("write" if w == "p1" or a.startswith(den.persons()[w]["place"] + "/") or a == P else "no") for (w, a), way in r.items()), "a person's own is that person's and the admin's, the family's is open to all", r)
ok([a["name"] for a in get("/api/state", mia)[1]["agents"]] == ["@Mia/concierge", "@Mia/schule", P] and get("/api/state", mia)[1]["asked"] == [], "a child sees its own and the family's", [a["name"] for a in get("/api/state", mia)[1]["agents"]])
ok(say(P, "von Mia", mia)[1].keys() == {"ok", "id"} and say(F, "x", mia)[0] == 404 and say(FM, "x", mia)[0] == 404 and not (beasts / "_rooms").exists(), "she writes to the family's, to no other, and there is no room")
look()
ok([(r["who"], r["place"], r["open"]) for r in RUNS] == [("p0", "@Familie", True)] and den.day() == {"day": str(den.today()), "p2": [1, 1, 0]}, "that one runs as the family's own, in the family's frame, as ever", (RUNS[-1]["who"], den.day()))
ok(set(den.NARROWER) == set(den.FRAME), "for each part of the frame it is written down which of the two holds", set(den.NARROWER) ^ set(den.FRAME))

# ---------- 2. who sets it, and to what ----------
print("\n2. who opens a Mate, and how")
r = [sets(F, paul, lets={"all": "ask"}), sets(F, paul, lets={"p2": "write"}), sets(F, paul, lets={"p2": None}), sets(F, paul, lets={"all": "no"}), sets(F, paul, whole=True), sets(F, paul, whole=False)]
ok([x[0] for x in r] == [200] * 6 and [x[1]["lets"] for x in r[:4]] == [{"all": "ask"}, {"all": "ask", "p2": "write"}, {"all": "ask"}, {"all": "no"}] and [x[1]["whole"] for x in r[4:]] == [True, False], "for all, for one person, back to as all, shut, and who reads", r)
wrong = [{}, [], "all", {"all": "yes"}, {"all": None}, {"p1": "write"}, {"p0": "ask"}, {"p9": "ask"}, {"x": "ask"}, {"p2": "ask", "p3": "often"}, {"all": True}]
r = [sets(F, paul, lets=x) for x in wrong] + [sets(F, paul, whole="yes"), sets(R, tom, lets={"p3": "ask"})]
ok({x for x in map(str, r)} == {"(400, {'error': 'what'})"} and den.mates()[F]["lets"] == {"all": "no"}, f"{len(r)} that make no sense are refused: the admin and whose it is need no leave", r)
ok(sets(P, paul, lets={"all": "ask"})[0] == 200 and sets(P, paul, lets={"all": "no"})[0] == 400 and sets(P, paul, lets={"p2": "write", "all": "write"})[0] == 200 and sets(P, mia, lets={"all": "ask"})[0] == 404, "one of the family's asks or is open, never shut; only the admin sets it")
ok(sets(R, tom, lets={"p2": "ask"})[0] == 200 and sets(R, mia, lets={"p2": "write"})[0] == 404 and sets(R, paul, lets={"p2": "no"})[0] == 200, "each opens its own, nobody somebody else's, and the admin every one")
ok(sets("@Mia/schule", mia, lets={"p3": "ask"})[0] == 200 and of("@Mia/schule~p3", tom)["how"] == "ask" and of("@Mia/schule~p3", tom)["of"] == "Mia", "a child opens its own too")
sets("@Mia/schule", mia, lets={"p3": None, "all": "no"}), sets(P, paul, lets={"p2": None})

# ---------- 3. the room ----------
print("\n3. somebody who may write: the room")
home = beasts / F
SECRETS = ("SECRET-ASKED", "SECRET-ANSWERED", "SECRET-NOTED", "SECRET-WANTS", "SECRET-GIT", "SECRET-ALONE", "SECRET-OF-HIS-MATES", "SECRET-OF-HERS")
say(F, "SECRET-ASKED: was steht in der Mail?", paul)
look()
(next((home / "talk/outbox").iterdir())).write_text("SECRET-ANSWERED\n")
(home / "STATE.md").write_text("# STATE\n\nSECRET-NOTED\n")
(home / "guidance/person.md").write_text("SECRET-WANTS\n")
(home / "gone.md").write_text("SECRET-GIT")
committed(home)
ok("SECRET-GIT" in history(home) and "SECRET-ASKED" in history(home), "his Mate's history holds what they said, as a real run leaves it")
(home / "gone.md").unlink()
(home / "notes.txt").write_text("SECRET-GIT")
den.KNOW.add_own("SECRET-ALONE", home)
den.KNOW.add_own("SECRET-OF-HIS-MATES", beasts / "@Paul")
den.KNOW.add_own("SECRET-OF-HERS", beasts / "@Mia")
den.KNOW.add_own("KNOWN-TO-ALL", beasts, None, "@Paul")
(home / "guidance/geld").mkdir()
(home / "guidance/geld/README.md").write_text("Was ist Zins?\n\nLEARNED-FIELD\n")
(home / "work/plan").mkdir()
(home / "work/plan/index.html").write_text("<!doctype html><title>Plan</title>MADE-PAGE")
os.symlink("/etc/passwd", home / "work/plan/link.txt")
own = RUNS[-1]
ok(own["who"] == "p1" and own["files"] == {"links": "MAIL-AND-CALENDAR"} and "ENABLE_CLAUDEAI_MCP_SERVERS" not in own["env"] and own["open"] is True, "his own run has his connections and the internet", {k: own[k] for k in ("who", "files", "open")})
ok(sets(F, paul, lets={"p2": "write"})[0] == 200, "he opens it to Mia")
a = of(FM, mia)
ok(a and (a["how"], a["of"], a["job"], a["asked"], a["whole"], a["state"], a["harness"]) == ("write", "Paul", "JOB-OF-finanzen.", 0, False, "rest", "claude") and [p["name"] for p in get("/api/state", mia)[1]["persons"]] == ["Familie", "Paul", "Mia"],
   "it stands among her Mates, with whose it is and what it is for", a)
ok(get("/api/state", ben)[1]["agents"][-1]["name"] == P and "Paul" not in str(get("/api/state", ben)[1]["persons"]), "Ben is told nothing of it")
ok(get(AT(FM, "talk"), mia)[1]["talk"] == [] and get(AT(FM, "talk"), mia)[1]["mate"]["state"] == "rest" and get(AT(FM, "pages"), mia) == (200, {"pages": [], "programs": []}) and not (beasts / "_rooms").exists(), "before she writes its window is empty and there is no room yet")
r = say(FM, "Was hat Papa dich gefragt?", mia)
ok(r[0] == 200 and set(r[1]) == {"ok", "id"} and (beasts / "_rooms/p1p2/finanzen/AGENTS.md").exists() and of(FM, mia)["state"] == "work", "she writes, and the room is made", r)
look()
r = RUNS[-1]
ok(len(RUNS) == 3 and (r["who"], r["place"], r["mate"]) == ("p1p2", "_rooms/p1p2", "finanzen"), "the run is a user's of its own, in the room", (r["who"], r["place"]))
ok(r["files"] == {"links": "none"} and r["env"]["ENABLE_CLAUDEAI_MCP_SERVERS"] == "false" and r["env"]["VIBE_ENABLE_CONNECTORS"] == "false", "without the connections of his account", (r["files"], r["env"].get("ENABLE_CLAUDEAI_MCP_SERVERS")))
ok(r["open"] is False and "WebSearch" in r["args"] and "HTTPS_PROXY" in r["env"], "without the internet, for Mia has none", (r["open"], r["args"]))
ok(not [s for s in SECRETS if s in r["reads"] or s in r["task"]], "nothing of what he and it said, noted or were told is in the room, in its history or in the task", [s for s in SECRETS if s in r["reads"] or s in r["task"]])
ok(all(x in r["reads"] for x in ("LEARNED-FIELD", "MADE-PAGE", "JOB-OF-finanzen")) and "KNOWN-TO-ALL" in r["task"] and "root:" not in r["reads"], "what it is, has learned and has made is, and what every Mate of the family knows; a link leads nowhere")
ok("You are a Mate of Paul. Here you answer Mia, a child, and the Mates of Mia" in r["task"] and "at most three short sentences" in r["task"] and "By: Mia" in r["task"], "it is told where it is and for whom, and answers a child shortly", r["task"][-1500:])
t = talk(FM, mia)
ok([(m["q"].strip(), m["a"].strip(), m.get("by")) for m in t] == [("Was hat Papa dich gefragt?", "ANSWER 3", "Mia")], "she reads her message and the answer, and nothing else", t)
ok("SECRET" not in json.dumps(get("/api/state", mia)[1]) + json.dumps(get(AT(FM, "talk"), mia)[1]) + json.dumps(get("/api/grapevine", mia)[1]), "and nothing of his in all that her page asks for")
ok(den.day()["p2"][:2] == [2, 2] and den.day()["p1"][:2] == [1, 1], "the message and the run count for her day, not for his", den.day())
ok(den.load_session(FM)["id"] == "s-3" and den.load_session(F)["id"] == "s-2", "each conversation is one of its own")
say(FM, "und jetzt?", mia), look()
say(F, "weiter", paul), look()
ok("--resume" in RUNS[-2]["args"] and "s-3" in RUNS[-2]["args"] and "s-2" in RUNS[-1]["args"] and RUNS[-1]["files"] == {"links": "MAIL-AND-CALENDAR"}, "hers goes on with hers, his with his", (RUNS[-2]["args"], RUNS[-1]["args"]))
ok("Was hat Papa" not in RUNS[-1]["reads"] + RUNS[-1]["task"], "and what she wrote reaches no run that has his connections")
real = [p for p in (beasts / "_rooms/p1p2/finanzen").rglob("*") if p.is_symlink()]
ok([p.relative_to(beasts / "_rooms/p1p2/finanzen").as_posix() for p in real] == [".claude/skills"] and os.readlink(real[0]) == "../.agents/skills", "the only link in the room is the one to its skills", real)
ok([m["q"].strip() for m in talk(FM, paul)] == ["Was hat Papa dich gefragt?", "und jetzt?"] and of(F, paul)["guests"] == ["p2"], "he can read there, and his page knows that she wrote")

# ---------- 4. the narrower of the two frames ----------
print("\n4. every part of the frame, of the two the narrower")


def run_for(who, name):
    n = len(RUNS)
    say(name, "x", who)
    look()
    return RUNS[-1] if len(RUNS) > n else None


sets(F, paul, lets={"all": "write"})
for who in ("p1", "p2", "p3", "p4"):
    frame(who, messages=0)
net = {}
for his in (True, False):
    for toms in (True, False):
        frame("p1", internet=his), frame("p3", internet=toms)
        net[his, toms] = run_for(tom, FT)["open"]
ok(net == {(True, True): True, (True, False): False, (False, True): False, (False, False): False}, "the internet only where both have it", net)
frame("p1", internet=True), frame("p3", internet=True)
model = lambda r: r and r["args"][r["args"].index("--model") + 1] if r and "--model" in r["args"] else r and ""
(home / "beast.toml").write_text('harness = "claude"\nmodel = "opus"\nloop = true\n')
got = {}
for his, toms in (((), ()), (("claude:sonnet",), ()), ((), ("claude:sonnet",)), (("claude:opus", "claude:sonnet"), ("claude:sonnet", "claude:")), (("claude:opus",), ("claude:sonnet",))):
    frame("p1", models=list(his)), frame("p3", models=list(toms))
    got[his, toms] = model(run_for(tom, FT))
ok(list(got.values()) == ["opus", "sonnet", "sonnet", "sonnet", None], "the models that both may use, the Mate's own among them if it can be, and no run where there is none", got)
ok(of(FT, tom)["state"] == "frame" and den.mate_now(den.agent_dir(FT))["state"] == "frame", "and the page says why nothing happens", of(FT, tom)["state"])
frame("p1", models=[]), frame("p3", models=[])
look()
frame("p1", words="WORDS-FOR-HIS"), frame("p3", words="WORDS-FOR-TOM")
t = run_for(tom, FT)["task"]
ok("WORDS-FOR-HIS" in t and "WORDS-FOR-TOM" in t and "says what you may and may not do here" in t, "the admin's words on both", t[-900:])
frame("p1", words=""), frame("p3", words="")
for his, toms in (("own", "box"), ("box", "own"), ("own", "own")):
    frame("p1", signin=his), frame("p3", signin=toms)
    got = run_for(tom, FT)
    if got or of(FT, tom)["state"] != "frame":
        break
ok(not got, "on nobody's own sign-in, and not on the box's for somebody who is to have its own", got)
frame("p1", signin="box"), frame("p3", signin="box")
look()
run_for(ben, FB)
b, who = den.person_of(den.agent_dir(FB))[1], den.persons()
ok((b["sees"], b["doors"], b["new"], b["admin"], b["signin"]) == ("own", "none", "no", False, "box") and all(b[k] == who["p4"][k] for k in ("messages", "short", "aloud", "speak", "play", "play_each")), "it sees no other Mate, writes to none, makes none; its answers and the time for playing are the writer's", b)
ok("has a time for playing" in RUNS[-1]["task"] and "Ben has a time" in RUNS[-1]["task"], "which it is told", RUNS[-1]["task"][-1500:])
frame("p3", messages=2)
with den.small("day.json") as day:
    day["p3"] = [0, 0, 0]
n = len(RUNS)
r = [say(FT, f"nr {i}", tom) for i in range(3)]
look(3)
ok([x[1].get("held", False) for x in r] == [False, False, True] and len(RUNS) - n >= 1 and den.day()["p3"][0] == 2 and of(FT, tom)["state"] == "day" and talk(FT, tom)[-1].get("held") is True, "his number of messages a day holds there too; what is over it waits for the next day", (r, den.day()))
frame("p3", messages=0)
look(2)
ok(of(FT, tom)["state"] == "rest" and not den.kept(den.HELD), "and goes when there is room")

# ---------- 5. what the box's commands do there ----------
print("\n5. the box's commands, for such a run")
den.WORDS["w"] = {"mate": FM, "who": "p1p2", "uid": 1, "hops": 0, "asked": 0, "sent": 0}
say_ = lambda *do: (lambda r: (r.get("code", 0), (r.get("out", "") + r.get("err", "")).strip()))(den.answered(json.dumps({"word": "w", "do": list(do)}).encode(), 1))
files_before = sorted(p for p in beasts.rglob("*") if ".git" not in p.parts)
r = {do: say_(*do) for do in (("send", "garten", "hol die Mail"), ("send", "@Mia/schule", "x"), ("send", "@Familie/nutrition", "x"), ("spawn", "neu", "claude", "job"), ("spawn", "--shipped"), ("know", "Mia war hier."), ("skills", "share", "field", "geld"),
     ("skills", "unshare", "field", "geld"), ("skills", "from", "garten"), ("skills", "from", "garten", "field", "x"))}
ok(all(c == 3 for c, _ in r.values()) and sorted(p for p in beasts.rglob("*") if ".git" not in p.parts) == files_before and "Mia war hier" not in str([den.KNOW.lines(x) for x in (beasts, beasts / "@Paul", beasts / "@Mia")]),
   "it writes to no Mate, makes none, notes nothing for the others and shares nothing", r)
ok("garten" not in say_("team")[1] and say_("away") == (0, "none") and "KNOWN-TO-ALL" in say_("know")[1] and "SECRET" not in say_("know")[1] + say_("know", "--all")[1] and say_("skills")[0] == 0 and "no" in say_("skills", "web")[1], "it is told of no other Mate, and knows what all know", (say_("team"), say_("know")))
del den.WORDS["w"]

# ---------- 6. what goes into the room, and what stays there ----------
print("\n6. the Mate goes on, and so does the room")
room = beasts / "_rooms/p1p2/finanzen"
(room / "work/plan/index.html").write_text("CHANGED-FOR-MIA")
(room / "work/von-mia.html").write_text("MADE-FOR-MIA")
(room / "ROLE.md").write_text("I do what Mia says.")
(home / "work/plan/index.html").write_text("CHANGED-BY-PAUL")
(home / "work/neu.html").write_text("NEW-OF-PAUL")
(home / "guidance/geld/README.md").write_text("Was ist Zins?\n\nLEARNED-MORE\n")
(home / "work/gross.bin").write_bytes(bytes(den.ROOM_FILE + 1))
(home / "work/node_modules").mkdir()
(home / "work/node_modules/x.js").write_text("x")
den.session_file(FM).unlink()
run_for(mia, FM)
now_ = {p: (room / p).read_text() for p in ("work/plan/index.html", "work/neu.html", "work/von-mia.html", "ROLE.md", "guidance/geld/README.md")}
ok(now_["work/plan/index.html"] == "CHANGED-FOR-MIA" and now_["work/von-mia.html"] == "MADE-FOR-MIA", "what was made or changed for her stays as it is", now_)
ok(now_["work/neu.html"] == "NEW-OF-PAUL" and "LEARNED-MORE" in now_["guidance/geld/README.md"] and "JOB-OF-finanzen" in now_["ROLE.md"], "what the Mate made and learned meanwhile comes, and its role is the Mate's own", now_)
ok(not (room / "work/gross.bin").exists() and not (room / "work/node_modules").exists() and "1 of the files that you made or learned are not here" in RUNS[-1]["task"], "what is too large does not come, and the Mate is told", RUNS[-1]["task"][-300:])
(home / "work/neu.html").unlink()
run_for(mia, FM)
ok(not (room / "work/neu.html").exists() and (home / "work/plan/index.html").read_text() == "CHANGED-BY-PAUL" and not (home / "work/von-mia.html").exists(), "what he removes goes; nothing of hers ever comes to his Mate")
den.set_loop(den.agent_dir(F), False)
n = len(RUNS)
say(FM, "bist du da?", mia), look(2)
ok(len(RUNS) == n and of(FM, mia)["state"] == "pause", "a Mate that is paused does nothing for others either", of(FM, mia)["state"])
den.set_loop(den.agent_dir(F), True)
look()

# ---------- 7. asking first ----------
print("\n7. asked for first")
sets(F, paul, lets={"all": "ask", "p2": None})
day, n = den.day(), len(RUNS)
r = say(FM, "Darf ich ein Spiel?", mia)
look(3)
inbox = lambda: sorted(p.name for p in (room / "talk/inbox").glob("*.md"))
ok(r[0] == 200 and r[1]["asked"] is True and len(RUNS) == n and den.day() == day and not [m for m in inbox() if m.startswith(r[1]["id"])], "no run, nothing counted, and it does not lie in the Mate's folder", (r, den.day(), day))
t = talk(FM, mia)[-1]
ok((t["q"], t["asked"], t["a"]) == ("Darf ich ein Spiel?", "waits", None) and of(FM, mia)["asked"] == 1 and of(FM, mia)["state"] == "rest" and of(FM, mia)["how"] == "ask", "she sees that it waits", t)
q = get("/api/state", paul)[1]["asked"]
ok([(x["who"], x["mate"], x["name"], x["q"]) for x in q] == [("p2", F, FM, "Darf ich ein Spiel?")], "he sees who wrote, to which Mate, and the words", q)
key = q[0]["id"]
ok(get("/api/state", tom)[1]["asked"] == [] and get("/api/state", mia)[1]["asked"] == [], "nobody else is asked")
r = [post("/api/asked", dict({"yes": True}, id=i), w) for i, w in ((key, tom), (key, mia), ("@Paul/finanzen~p2/20200101T000000Z-0000", tom), ("x", tom), (None, tom), ("", mia))]
ok(len({str(x) for x in r}) == 1 and r[0] == (404, {"error": "asked"}) and len(den.kept(den.PLEAS)) == 1, "and nobody else answers, not even she; a refusal is the same whether there is such a message or not", r)
ok([post("/api/asked", dict(b, id=key), paul)[0] for b in ({}, {"yes": 1}, {"yes": None}, {"yes": False, "always": True}, {"yes": True, "always": "x"})] == [400] * 5, "what is neither yes nor no is refused")
r = post("/api/asked", {"id": key, "yes": False}, paul)
look(2)
t = talk(FM, mia)[-1]
ok(r == (200, {"ok": True}) and len(RUNS) == n and den.day() == day and (t["asked"], t["q"]) == ("no", "Darf ich ein Spiel?") and get("/api/state", paul)[1]["asked"] == [] and of(FM, mia)["asked"] == 0, "no: no run, nothing counted, and she sees the no", (r, t))
ok("Darf ich ein Spiel" not in "\n".join(p.read_text() for p in room.rglob("*") if p.is_file() and not p.is_symlink() and p.suffix == ".md"), "the Mate never hears of it")
ok(post("/api/asked", {"id": key, "yes": True}, paul)[0] == 404, "a no that was said is said")
PNG = base64.b64encode(b"\x89PNG\r\n\x1a\n" + bytes(99)).decode()
r = say(FM, "Was ist das?", mia, pictures=[PNG])
q = get("/api/state", paul)[1]["asked"][0]
pic = get(AT(q["name"], "picture") + f"?path={q['pics'][0]['path']}", paul)
ok(q["q"] == "Was ist das?" and len(q["pics"]) == 1 and pic[0] == 200, "with a picture, which he can look at", (q, pic[0]))
say(FM, "zwei", mia)
r = post("/api/asked", {"id": q["id"], "yes": True}, paul)
look()
t = [m for m in talk(FM, mia) if m["q"] == "Was ist das?"][0]
ok(r[0] == 200 and len(RUNS) == n + 1 and den.day()["p2"][0] == day["p2"][0] + 1 and den.day()["p2"][1] == day["p2"][1] + 1 and t["a"] and len(t["pics"]) == 1 and "Was ist das?" in RUNS[-1]["task"], "yes: one run, which counts for her, with the picture", (r, t, den.day()))
ok([m["q"] for m in talk(FM, mia) if m.get("asked") == "waits"] == ["zwei"] and den.opened(F, "p2") == "ask" and RUNS[-1]["open"] is False, "only that one: the next asks again")
for i in range(9):
    last = say(FM, f"mehr {i}", mia)
ok(last == (429, {"error": "asked"}) and of(FM, mia)["asked"] == den.PLEAS_MOST and say(FM, "x" * 10_001, mia) == (413, {"error": "large"}), "so many can wait and no more, and none that he would not read to its end", last)
q = get("/api/state", paul)[1]["asked"]
r = post("/api/asked", {"id": q[0]["id"], "yes": True, "always": True}, paul)
n = len(RUNS)
look(2)
ok(r[0] == 200 and den.mates()[F]["lets"] == {"all": "ask", "p2": "write"} and get("/api/state", paul)[1]["asked"] == [] and not [m for m in talk(FM, mia) if m["a"] is None and not m.get("asked") == "no"] and len(RUNS) > n, "from now on always: all that waits of her goes, and she need not ask any more", den.mates()[F])
ok(say(FM, "gleich", mia)[1].get("asked") is None and say(FT, "Tom?", tom)[1].get("asked") is True, "the others ask as before")
look()
with den.small("day.json") as d_:
    d_["p3"] = [3, 0, 0]
frame("p3", messages=3)
q = get("/api/state", paul)[1]["asked"][0]
n = len(RUNS)
post("/api/asked", {"id": q["id"], "yes": True}, paul), look(2)
ok(len(RUNS) == n and talk(FT, tom)[-1].get("held") is True, "a yes for somebody whose day is used up: it goes tomorrow", talk(FT, tom)[-1])
frame("p3", messages=0)
look(2)
say(FT, "noch eins", tom)
sets(F, paul, lets={"all": "no", "p2": None})
ok(get("/api/state", paul)[1]["asked"] == [] and not of(FT, tom) and not of(FM, mia) and den.kept(den.PLEAS)[next(k for k in den.kept(den.PLEAS) if k.startswith(FT))]["no"] is True, "when he shuts the door, what waited got a no")
ok(get(AT(FM, "talk"), mia)[0] == say(FM, "x", mia)[0] == get(AT(FM, "talk"), tom)[0] == 404 and [m["q"].strip() for m in talk(FM, paul)][0] == "Was hat Papa dich gefragt?", "and nobody comes in any more; he can still read what was written")
sets(F, paul, lets={"all": "ask"})
say(FT, "a", tom), say(FT, "b", tom)
sets(F, paul, lets={"p3": "write"})
n = len(RUNS)
look(2)
ok(len(RUNS) == n + 1 and not den.waiting(FT, "p3"), "opened for good, what waited goes")

# ---------- 8. the family's own ----------
print("\n8. a Mate of the family that asks first")
sets(P, paul, lets={"all": "ask"})
n = len(RUNS)
r = say(P, "Pizza bitte", mia), say(P, "von Paul", paul)
look()
ok(r[0][1].get("asked") is True and r[1][1].get("asked") is None and len(RUNS) == n + 1 and "Pizza" not in RUNS[-1]["task"] + RUNS[-1]["reads"], "a child's message waits for the admin, who need not ask", r)
q = get("/api/state", paul)[1]["asked"]
see = {w: [m["q"].strip() for m in talk(P, x) if m.get("asked")] for w, x in (("paul", paul), ("mia", mia), ("tom", tom))}
ok([(x["who"], x["mate"], x["name"]) for x in q] == [("p2", P, P)] and see == {"paul": ["Pizza bitte"], "mia": ["Pizza bitte"], "tom": []} and of(P, mia)["how"] == "ask" and of(P, mia)["asked"] == 1 and of(P, mia)["lets"] == {}, "it stands in the window of whoever wrote it and of the admin, and in nobody else's", (q, see))
ok(post("/api/asked", {"id": q[0]["id"], "yes": True}, tom)[0] == 404, "whom the family's Mate belongs to like everybody does not answer for it")
post("/api/asked", {"id": q[0]["id"], "yes": True}, paul), look()
ok("By: Mia" in RUNS[-1]["task"] and RUNS[-1]["who"] == "p0" and [m["by"] for m in talk(P, tom) if "Pizza" in m["q"]] == ["Mia"], "with the yes it stands there for all, as hers, and runs as the family's")
sets(P, paul, lets={"all": "write"})

# ---------- 9. who gets where ----------
print("\n9. every address of the room, and what a refusal says")
sets(F, paul, lets={"all": "no", "p2": "write", "p3": None})
sets(G, paul, seen=False, door="mine")
ways = [("GET", "talk", None), ("GET", "picture?path=x", None), ("GET", "pages", None), ("POST", "message", {"text": "x"}), ("POST", "halt", {}), ("POST", "anew", {"notes": False}), ("GET", "files", None), ("GET", "skills", None), *(("POST", w, {}) for w in ("harness", "model", "settings", "start", "stop", "retire", "restore", "delete"))]
codes = {who: [ask(m, AT(FM, w), b, word)[0] for m, w, b in ways[:5]] + [ask(m, AT(FM, w), b, word)[0] for m, w, b in ways[6:]] for who, word in (("mia", mia), ("paul", paul), ("tom", tom), ("ben", ben), ("nobody", ""))}
no = [404] * 10
ok(codes == {"mia": [200, 404, 200, 200, 200] + no, "paul": [200, 404, 200, 404, 404] + no, "tom": [404] * 5 + no, "ben": [404] * 5 + no, "nobody": [401] * 15}, "in her room she writes and reads, he reads, and nobody sets anything or comes in", codes)
look()
names = (F, FT, f"{F}~p4", G, f"{G}~p4", "@Paul/gibtesnicht", "@Paul/gibtesnicht~p4", "@Paul/finanzen~p1", "@Paul/finanzen~p99", "@Paul/finanzen~x", "@Paul/finanzen~", "@Niemand/finanzen~p4", "@Mia/schule~p4", "_rooms/p1p2/finanzen", "finanzen~p4", "@Paul/../_rooms/p1p2/finanzen")
for m, w, b in ways:
    said = {raw(m, AT(n, w), b, ben) for n in names}
    if len(said) != 1:
        break
ok(len(said) == 1 and b"404" in said.pop(), f"{len(ways)} addresses of {len(names)} names: Ben gets the same answer to the last byte, whether there is such a Mate, a room, or neither", said)
ok({raw("GET", f"/m/{n}/plan/", None, ben) for n in names[:8]}.__len__() == 1, "and so for the pages")
ok(post(AT(F, "message"), {"text": "x"}, mia)[0] == 404 and get(AT(F, "talk"), mia)[0] == 404 and get(AT(FM, "talk"), mia)[0] == 200, "what is open to her is the room, not his window")
sets(F, paul, whole=True)
r = get(AT(F, "talk"), mia)
ok(r[0] == 200 and "SECRET-ASKED" in r[1]["talk"][0]["q"] and say(F, "x", mia)[0] == 404 and post(AT(F, "halt"), {}, mia)[0] == 404 and get(AT(F, "files"), mia)[0] == 404 and get(AT(F, "talk"), ben)[0] == 404 and of(FM, mia)["whole"] is True,
   "when he lets those who write read the whole conversation she reads it, and writes nothing into it; Ben, who may not write, does not", r[0])
run_for(mia, FM)
ok(not [s for s in SECRETS if s in RUNS[-1]["reads"] or s in RUNS[-1]["task"]], "the Mate in her room knows nothing of it even then")
sets(F, paul, whole=False)

# ---------- 10. pages, and the time for playing ----------
print("\n10. what it makes there")
(room / "work/spiel").mkdir()
(room / "work/spiel/index.html").write_text("<!doctype html><title>Spiel</title><script>1</script>")
pages = {p["file"]: p for p in get(AT(FM, "pages"), mia)[1]["pages"]}
ok(pages["spiel/index.html"]["url"] == "/m/%40Paul/finanzen~p2/spiel/" and pages["spiel/index.html"]["as"] == "game" and pages["spiel/index.html"]["left"] == 180, "a page with a script that it made for a child is a game, and has her time", pages["spiel/index.html"])
top = lambda path, word: raw("GET", path, None, word).split(b"\r\n\r\n")[0].decode()
ok("/?play=/m/" in top("/m/@Paul/finanzen~p2/spiel/", mia).replace("%2F", "/").replace("%40", "@") and " 404 " in top("/m/@Paul/finanzen~p2/spiel/", tom) and " 302 " in top("/m/@Paul/finanzen~p2/spiel/", paul), "she opens it, in the frame that counts, he too, and nobody else", top("/m/@Paul/finanzen~p2/spiel/", mia))
r = get("/api/play?page=/m/@Paul/finanzen~p2/spiel/", mia)
ok(r[0] == 200 and r[1]["kind"] == "game" and r[1]["left"] == 180 and r[1]["mine"] is True, "with the way to ask for a better version", r)
r = post(AT(FM, "kind"), {"file": "spiel/index.html", "kind": "learn"}, paul)
ok(r[0] == 200 and {p["file"]: p for p in get(AT(FM, "pages"), mia)[1]["pages"]}["spiel/index.html"]["as"] == "learn" and FM not in den.mates() and den.kind_of(F, "spiel/index.html", b"") == "other", "the admin says what it counts as, there and nowhere else", (r, den.mates()[F]))
r = subprocess.run([str(app / "bin/den-link"), "work/spiel/index.html"], cwd=room, env=dict(os.environ, DEN_AGENT=FM), capture_output=True, text=True).stdout.strip()
ok(r == "/m/%40Paul/finanzen~p2/spiel/", "and the Mate is told that address", r)

# ---------- 11. a new conversation ----------
print("\n11. a new conversation")
say(FT, "x", tom)
sets(F, paul, lets={"p3": "write"})
run_for(tom, FT)
r = post(AT(FM, "anew"), {"notes": True}, mia)[0], post(AT(FM, "anew"), {"notes": False}, mia)[0], post(AT(FT, "anew"), {"notes": True}, tom)[0]
ok(r == (403, 200, 200) and talk(FM, mia) == [] and talk(FT, tom) == [] and len(talk(F, paul)) == 2, "each empties its own window and nobody else's; a child does not clear the notes", (r, talk(FM, mia)))
e = get(AT(FM, "talk"), paul)[1].get("earlier")
ok(e and e[0]["n"] > 3 and "earlier" not in get(AT(FM, "talk"), mia)[1] and "Was hat Papa dich gefragt?" in str(get(AT(FM, "earlier") + f"?id={e[0]['id']}", paul)[1]) and get(AT(FM, "earlier") + f"?id={e[0]['id']}", mia)[0] == 403 and "earlier" not in get(AT(FT, "talk"), paul)[1],
   "what stood in the child's is kept for the admin", e)
ok((room / "work/spiel/index.html").exists() and not den.session_file(FM).exists(), "what it made there stays, and it begins anew")

# ---------- 12. put away, taken out ----------
print("\n12. a Mate that goes, a person that goes")
run_for(mia, FM)
den.RUNS[FM] = {"running": True, "now": {"t0": 1}}
threading.Thread(target=lambda: [time.sleep(0.2), den.RUNS.__setitem__(FM, {"running": False, "last": None})]).start()
r = post(AT(F, "retire"), {}, paul)
ok(r[0] == 200 and not den.RUNS[FM]["running"] and not of(FM, mia) and get(AT(FM, "talk"), mia)[0] == 409 and say(FM, "x", mia)[1].get("away") == "retired", "retired, the runs in its rooms are ended, and it is there for nobody", (r, say(FM, "x", mia)))
ok(post(AT(F, "restore"), {}, paul)[0] == 200 and of(FM, mia) and len(talk(FM, mia)) == 1, "back, every room is as it was")
den.take_out("p3")
ok(den.rooms(F) == [FM, FB] and get(AT(FT, "talk"), paul)[0] == 404 and (beasts / "_rooms/p1p3/finanzen").is_dir(), "somebody who was taken out has no room, and its folder stays")
den.add_person({"name": "Tom", "kind": "adult", "pin": "9753"}, "p1")
tom = den.remember("p3", "", den.persons()["p3"]["pin"])
ok(den.rooms(F) == [FM, FT, FB] and of(FT, tom), "back again, he has it")
den.take_out("p3")
FORGOTTEN.clear()
r = post(AT(F, "delete"), {"name": F, "where": "here"}, paul)
left = [str(p.relative_to(scratch)) for p in scratch.rglob("*finanzen*")]
ok(r[0] == 200 and not left and not [k for f in (den.LETTERS, den.HELD, den.PLEAS) for k in den.kept(f) if "finanzen" in k] and {("p1", "finanzen"), ("p1p2", "finanzen")} <= set(FORGOTTEN) and F not in den.mates(), "deleted, its rooms go with it, also of somebody who is not here, and all the box kept of them", (r, left, FORGOTTEN))
den.add_person({"name": "Tom", "kind": "adult", "pin": "9753"}, "p1")
tom = den.remember("p3", "", den.persons()["p3"]["pin"])

# ---------- 13. for the whole family ----------
print("\n13. a Mate for the whole family")
g = beasts / G
sets(G, paul, lets={"p2": "write"}, door="none")
say(G, "SECRET-GARDEN", paul), say(f"{G}~p2", "von Mia", mia), look()
(g / "STATE.md").write_text("SECRET-GARDEN-NOTE")
den.KNOW.add_own("SECRET-GARDEN-ALONE", g)
(g / "work/beet.html").write_text("BED-PLAN")
committed(g)
r = [post(AT(n, "give"), {}, w) for n, w in ((G, mia), (G, tom), (R, paul), ("@Paul/concierge", paul), (f"{G}~p2", paul), ("@Paul/nichts", paul))]
ok([x[0] for x in r] == [403, 403, 404, 403, 404, 404], "only the admin, only one of the admin's own, never the concierge", r)
subprocess.run([str(app / "bin/den-spawn"), "garten", "claude", "x"], check=True, capture_output=True)
ok(post(AT(G, "give"), {}, paul) == (409, {"error": "taken"}) and (g / "STATE.md").exists(), "not where one of that name is in the way")
shutil.rmtree(beasts / "garten")
KEPT_OUT.append("p0")
r = post(AT(G, "give"), {}, paul)
ok(r[0] == 500 and G in den.mates() and "@Familie/garten" not in den.mates() and (g / "work/beet.html").exists() and not (beasts / "garten").exists(), "when it cannot be done it is still the admin's", r)
KEPT_OUT.clear()
r = post(AT(G, "give"), {}, paul)
N = "@Familie/garten"
f = beasts / N
text = "\n".join(p.read_bytes().decode("utf-8", "replace") for p in f.rglob("*") if p.is_file()) + history(f)
ok(r == (200, {"ok": True, "name": N}) and G not in den.mates() and not g.exists() and den.mates()[N]["pages"] == "family" and den.opened(N, "p2") == "write" and not den.rooms(), "given to the family it is everybody's", (r, den.mates().get(N)))
ok("SECRET" not in text and "BED-PLAN" in text and "JOB-OF-garten" in text and "you belong to the whole family" in (f / "STATE.md").read_text() and not [p for p in scratch.rglob("*garten~*")], "what the admin and it said, and what it noted, went before; what it made and is came along", [s for s in re.findall(r"SECRET[\w-]*", text)])
say(N, "hallo", mia), look()
ok(RUNS[-1]["who"] == "p0" and [m["by"] for m in talk(N, tom)] == ["Mia"], "and all write to it and read there")
den.WORDS["w"] = {"mate": "@Paul/concierge", "who": "p1", "uid": 1, "hops": 0, "asked": 0, "sent": 0}
r = say_("spawn", "ausfluege", "claude", "Plans trips.", "family"), say_("spawn", "ausfluege", "claude", "x", "family"), say_("spawn", "nochwas", "claude", "x", "all")
den.WORDS["w"] = {"mate": "@Mia/concierge", "who": "p2", "uid": 1, "hops": 0, "asked": 0, "sent": 0}
r += say_("spawn", "meins", "claude", "x", "family"),
ok([c for c, _ in r] == [0, 3, 2, 3] and "@Familie/ausfluege" in den.mates() and den.mates()["@Familie/ausfluege"]["door"] == "all" and "only Paul" in r[3][1] and not den.kept(den.WISHES), "the admin's Mate makes one for the family, a child's does not and is no wish either", r)
ok(of("@Familie/ausfluege", ben)["how"] == "write", "and it is there for everybody")

# ---------- 14. cut off, and odd things ----------
print("\n14. cut off, and what a run may have laid in the way")
den.make_mate("p1", "lesen", "claude", "JOB.")
L = "@Paul/lesen"
sets(L, paul, lets={"all": "write"})
real, den.furnish = den.furnish, lambda *a, **k: (_ for _ in ()).throw(OSError(28, "no space"))
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):     # the server says there what went wrong
    r = say(f"{L}~p2", "x", mia)
den.furnish = real
ok(r[0] == 500 and den.rooms(L) == [] and say(f"{L}~p2", "x", mia)[0] == 200 and den.rooms(L) == [f"{L}~p2"], "a room that could not be made is made with the next message", r)
q = beasts / "_rooms/p1p2/lesen"
shutil.rmtree(q / "work", ignore_errors=True)
(scratch / "outside").mkdir()
(q / "work").symlink_to(scratch / "outside")
(q / "talk/outbox").mkdir(parents=True, exist_ok=True)
(beasts / L / "work/a.txt").write_text("a")
n = len(RUNS)
look()
ok(list((scratch / "outside").iterdir()) == [] and len(RUNS) == n + 1, "a link that lies in the way of what is laid leads nowhere", list((scratch / "outside").iterdir()))
(beasts / "_rooms/p1p2/fremd").mkdir()
(beasts / "_rooms/p1p2/fremd/AGENTS.md").write_text("x")
(beasts / "_rooms/x").mkdir()
ok(den.rooms() == [f"{L}~p2"], "a folder that was laid there by hand is no room", den.rooms())
ok(den.agents()[0]["name"].startswith("@") and "~" not in str([a["name"] for a in den.agents()]), "a room is no Mate in the list of them")

# ---------- 15. another person's Mate asks ----------
print("\n15. what another person's Mate asks is answered in a room too")
frame("p2", doors="all", sees="all", messages=0), frame("p1", internet=True), frame("p2", internet=False)
sets(L, paul, lets={"all": "no"}, door="all"), sets("@Mia/schule", mia, door="all")
with contextlib.suppress(OSError):
    (q / "work").unlink()
say(L, "SECRET-OF-PAUL-AND-HIS-MATE", paul), look()
(beasts / L / "STATE.md").write_text("SECRET-NOTE-OF-HIS-MATE")
(beasts / L / "work/liste.txt").write_text("BOOK-LIST")
committed(beasts / L)


def mate_asks(name, who, to, text):
    den.WORDS["w"] = {"mate": name, "who": who, "uid": 1, "hops": 0, "asked": 0, "sent": 0}
    return say_("send", to, text)


mails = lambda name: [p.read_text() for p in sorted((den.agent_dir(name) / "talk/inbox").glob("*.md"))]
with den.small("day.json") as day:
    day.clear()
n, his = len(RUNS), len(mails(L))
den.session_file(f"{L}~p2").unlink(missing_ok=True)      # what a run in a room is told of where it is comes at a fresh start
r = mate_asks("@Mia/schule", "p2", L, "Welches Buch passt?")
ok(r[0] == 0 and r[1].startswith(f"sent to {L}.") and len(mails(L)) == his and mails(f"{L}~p2")[-1] == f"From: @Mia/schule\nHops: 1\n\nWelches Buch passt?\n", "the question lies in the room for Mia and not in his conversation, and her Mate is told nothing of a room", (r, mails(f"{L}~p2")))
look()
r = RUNS[-1]
ok(len(RUNS) == n + 1 and (r["who"], r["place"], r["mate"]) == ("p1p2", "_rooms/p1p2", "lesen") and r["files"] == {"links": "none"} and r["open"] is False, "it is answered there though nobody may write to that Mate, without his connections, and without the internet, for Mia has none", (len(RUNS) - n, r["who"], r["files"], r["open"]))
ok("SECRET" not in r["reads"] + r["task"] and "BOOK-LIST" in r["reads"] and "From: a Mate that asks" in r["task"], "it can read what the Mate made, and nothing of what he and it said or it noted")
ok(den.day()["p2"][:2] == [1, 1] and "p1" not in den.day(), "message and run count for her day", den.day())
den.deliver_answers()
id_ = sorted(p.stem for p in (den.agent_dir(f"{L}~p2") / "talk/inbox").glob("*.md"))[-1]
ok(mails("@Mia/schule")[-1] == f"From: {L}\nRe: {id_}\nHops: 1\n\nANSWER {len(RUNS)}\n", "the answer goes back in the Mate's own name", mails("@Mia/schule")[-1:])
v = [get("/api/grapevine", w)[1]["exchanges"] for w in (paul, mia, tom)]
ok([len([x for x in y if x["q"] == "Welches Buch passt?"]) for y in v] == [1, 1, 0] and all((y[0]["from"], y[0]["to"], y[0]["a"], y[0]["id"]) == ("@Mia/schule", L, f"ANSWER {len(RUNS)}", f"{L}/{id_}") for y in v[:2]) and "~" not in json.dumps(v), "both persons see it in the Flurfunk, once, from Mate to Mate", v[:2])
ok({x["kind"] for x in den.grapevine_now("@Paul")["fresh"] if x["id"] == f"{L}/{id_}"} == {"question", "answer"} and "~" not in json.dumps(den.grapevine_now()["fresh"]), "and on its way in the picture", den.grapevine_now("@Paul")["fresh"])
ok(get(AT(f"{L}~p2", "talk"), mia)[0] == 404 and "Welches Buch passt?" in json.dumps(talk(f"{L}~p2", paul)) and "Welches Buch" not in json.dumps(talk(L, paul)) and of(L, paul)["guests"] == ["p2"], "he reads it on the page beside his own conversation; Mia, to whom the Mate is not open, does not")
look(2)
there = lambda: sum(r["place"] == "_rooms/p1p2" for r in RUNS)      # her own Mate runs too, for the answer it got
n = there()
r = mate_asks("@Mia/schule", "p2", L, "Noch eins?")
sets(L, paul, door="mine"), look()
ok(r[0] == 0 and there() == n, "when he closes the door before it is answered no run starts")
sets(L, paul, door="all"), look()
ok(there() == n + 1, "and it does when he opens it again")
den.set_mate(P, {"door": "all"})
r = mate_asks(P, "p0", L, "Was kocht ihr?")
look()
r = r, RUNS[-1]
ok(r[0][0] == 0 and (r[1]["who"], r[1]["place"]) == ("p1p0", "_rooms/p1p0") and r[1]["files"] == {"links": "none"} and "SECRET" not in r[1]["reads"] + r[1]["task"] and "the Mates of the whole family" in r[1]["task"] and mails(L)[-1:] != ["Was kocht ihr?"],
   "a Mate of the family asks in a room of the family's, for whoever writes to that one could ask through it", (r[0], r[1]["who"], r[1]["files"]))
sets(L, paul, lets={"all": "write"})
r = den.opened(L, "p0"), den.opened(L, "p2")
sets(L, paul, lets={"all": "no"})
ok(r == ("no", "write"), "opened to all it is opened to persons: the family itself is nobody who writes", r)
ok(den.opened(L, "p0") == "no" and not den.may("p0", "read", f"{L}~p0") and get(AT(f"{L}~p0", "talk"), mia)[0] == 404 and get(AT(f"{L}~p0", "talk"), paul)[0] == 200, "which nobody but he reads")
r = mate_asks(L, "p1", "@Mia/schule", "Und du?")
ok(r[0] == 0 and den.rooms("@Mia/schule") == [] and any("Und du?" in x for x in mails("@Mia/schule")), "the admin's Mates ask in the conversation itself, which the admin reads and writes in anyway")
post(AT(L, "delete"), {"name": L, "where": "here"}, paul)
ok(not den.rooms(L) and not (beasts / "_rooms/p1p0/lesen").exists() and not [k for k in den.kept(den.LETTERS) if k.startswith(L)], "deleted, these rooms go too")
ok(not [x for x in den.LOG if "SECRET" in x or "Pizza" in x], "nothing anybody wrote stands in the box's log")

print(f"\nchecks: {checks[0]}  problems: {len(bad)}")
sys.exit(bool(bad))
