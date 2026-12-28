# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try a Mate's routines (ticket 20) without Docker and without a real AI program: how a file is read and what is said to be wrong with it; that only the step
a routine stands at can be finished; that a step of the person's ends only after they have written, or by the page's button; what each run is told of where it
stands, also after a new conversation; that the box sends a Mate on that stops halfway, how often, and when it does not; the question that stands for a Mate
that forgot its mark; the page's requests and who may make them; a family, and a room of somebody a Mate was opened to; a state that cannot be read or was
written by somebody else; and what an update, a retirement and cleared notes do to one that is going. The runs are the server's own (den.tick); in place of
the AI program stands a function that does what the check tells it, by the box's own command.
usage: python3 tests/check_routine.py <apps/den folder> <empty scratch folder>
Required at the end of the last line: "problems: 0"
"""
import contextlib, datetime, json, os, re, shutil, subprocess, sys, types
from pathlib import Path

app, scratch = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
if scratch.exists() and any(scratch.iterdir()):
    sys.exit("the scratch folder must be empty")
beasts, conf = scratch / "beasts", scratch / "conf"
for d in (beasts, conf, scratch / "home"):
    d.mkdir(parents=True)
os.environ.update(DEN_CONF=str(conf), DEN_BEASTS=str(beasts), DEN_APP=str(app), HOME=str(scratch / "home"), GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
                  DEN_DEFAULT_HARNESS="claude", TZ="Europe/Zurich")
os.environ["PATH"] = str(app / "bin") + ":" + os.environ["PATH"]
for k in ("DEN_OPENCODE_MODEL", "DEN_CLAUDE_MODEL", "DEN_VIBE_MODEL", "DEN_PASSWORD", "DEN_LANGUAGE", "DEN_AGENT", "DEN_WORD", "DEN_HOSTS"):
    os.environ.pop(k, None)
sys.dont_write_bytecode = True
sys.path.insert(0, str(app / "server"))
import den  # noqa: E402

R = den.ROUTINE
bad, checks = [], [0]


def ok(cond, what, said=""):
    checks[0] += 1
    print(("ok   " if cond else "FAIL ") + what + ("" if cond or said == "" else "   | " + " ".join(str(said).split())[:900]), flush=True)
    if not cond:
        bad.append(what)


def stopped(kind, e, tb):
    import traceback
    traceback.print_exception(kind, e, tb)
    print(f"FAIL the check stopped here: {kind.__name__}: {e}\n\nchecks: {checks[0]}  problems: {len(bad) + 1}", flush=True)
    os._exit(1)


sys.excepthook = stopped

# a clock of the check's own: a message's name and a step's beginning hold seconds
CLOCK = [1_800_000_000]
den.now = lambda: datetime.datetime.fromtimestamp(CLOCK[0], datetime.timezone.utc)
R.time = types.SimpleNamespace(time=lambda: CLOCK[0], monotonic_ns=__import__("time").monotonic_ns)
later = lambda n=5: CLOCK.__setitem__(0, CLOCK[0] + n)


def keeper(req, fds=(), secs=60):
    if req["do"] == "move":
        os.makedirs(beasts / req["place"], exist_ok=True)
        os.rename(beasts / req["mate"], beasts / req["place"] / req["mate"])
    if req["do"] == "person":
        os.makedirs(beasts / req["place"], exist_ok=True)
    return {"home": str(scratch / "homes" / req.get("who", "")), "uid": 5, "way": "landlock", "why": "", "rights": True, "enters": True}, types.SimpleNamespace(close=lambda: None), None


den.keeper = keeper
den.installed = den.signed_in = lambda h: True
den.log = lambda *a: den.LOG.append(" ".join(str(x) for x in a))
TOLD, DOES = [], []      # what each run was told; what the next runs do


def run_harness(harness, prompt, cwd, agent="test", **kw):
    TOLD.append(prompt)
    act = DOES.pop(0) if DOES else (lambda say: "ok")
    out = act(lambda *w: says(agent, *w))
    for m in den.open_messages(cwd):
        (cwd / "talk" / "outbox" / m).write_text(out + "\n")
    later()
    return {"ok": not out.startswith("FAIL"), "text": out, "usd": 0.0, "secs": 1, "run": "", "session_id": "s1", "context_tokens": 1000, "window": 200000, "problem": None, "model": ""}


den.run_harness = run_harness


def says(name, *words, do="routine"):
    """What a command of the box prints in a run of this Mate, and its code: by the Mates' door."""
    d = den.agent_dir(name)
    den.WORDS["w"] = {"mate": name, "who": den.runner_of(d)[0] if d else "", "uid": 5, "hops": 0, "asked": 0, "sent": 0}
    r = den.answered(json.dumps({"word": "w", "do": [do, *words]}).encode(), 5)
    return r.get("out") or r.get("err"), r.get("code") or 0


def go(name, *acts):
    """The loop as the server has it: runs, as long as a message is open. Returns what each run was told."""
    first = len(TOLD)
    DOES[:] = acts
    for _ in range(12):
        d = den.agent_dir(name)
        if not den.open_messages(d):
            break
        den.tick(name, "claude", d)
    return TOLD[first:]


def writes(name, text, who=""):
    later()
    r = den.mate_change(name, "message", {"text": text}, who)
    later()
    return r


press = lambda mate, who="", /, **body: den.mate_change(mate, "routine", body, who)
going = lambda name: R.going(den.agent_dir(name))
at = lambda name, which="week": (R.going(den.agent_dir(name), which) or {}).get("at")
asking = lambda q: (lambda say: f"Here it is.\n\nQUESTION: {q}")


def spawn(name):
    p = subprocess.run(["den-spawn", name, "claude", "Looks after the garden."], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert p.returncode == 0, p.stderr
    return beasts / name


def lay(d, name, text):
    f = Path(str(d)) / R.OWN / name / R.FILE
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)


HEAD = "---\nname: {}\ntitle: {}\ndescription: Does a thing. Use when asked.\n---\n"
THREE = HEAD.format("trip", "Reise") + "1. Ziel [ask]\n   Ask where to.\n2. Plan\n   Write the plan.\n3. Dein Ja [yes]\n   Show it.\n4. Buchen\n   Write the list of what to book.\n"

# ---------- the file ----------
p = lambda text, name="trip": R.parsed(text.encode(), name)
r = p(THREE)
ok(not r["wrong"] and [(x["title"], x["kind"], x["back"]) for x in r["steps"]] == [("Ziel", "ask", 0), ("Plan", "", 0), ("Dein Ja", "yes", 2), ("Buchen", "", 0)] and r["steps"][1]["text"] == "Write the plan.",
   "a file is read: titles, marks, and a yes without a number goes back to the Mate's step before it", r)
for how, text in {"headings": re.sub(r"(?m)^(\d)\. ", r"## \1. ", THREE), "bold titles": re.sub(r"(?m)^(\d)\. ([^\[\n]+?)( \[.*)?$", r"\1. **\2**\3", THREE), "Step 1:": re.sub(r"(?m)^(\d)\. ", r"Step \1: ", THREE),
                  "Windows' line ends": THREE.replace("\n", "\r\n"), "a mark in capitals and in bold": THREE.replace("Dein Ja [yes]", "**Dein Ja** **[YES, else step 2]**")}.items():
    ok([(x["title"], x["kind"], x["back"], x["text"]) for x in p(text)["steps"]] == [(x["title"], x["kind"], x["back"], x["text"]) for x in r["steps"]] and not p(text)["wrong"], f"written with {how} it is the same", p(text))
ok(len(p(THREE.replace("   Write the plan.", "   Write the plan:\n   1. days\n   2. places\n   3. costs"))["steps"]) == 4, "a numbered list inside a step is no step")
for text, word in {THREE.replace("title: Reise\n", ""): "title:", THREE.replace("name: trip", "name: other"): "has to say trip", THREE.replace("   Write the plan.\n", ""): "Step 2 does not say what to do",
                   THREE.replace("[yes]", "[yes, else 4]"): "names an earlier step", THREE.replace("[ask]", "[wait]"): "[wait]", HEAD.format("trip", "x") + "1. A\n   b\n": "1 steps", "1. A\n   b\n2. C\n   d\n": "begin with a line ---",
                   THREE.replace("Write the plan.", "x" * 1600): "Step 2 is longer", THREE.replace("Ziel", "Z" * 70): "title of step 1", HEAD.format("trip", "x") + "".join(f"{n}. S\n   do\n" for n in range(1, 14)): "13 steps",
                   THREE.replace("1. Ziel [ask]\n   Ask where to.\n2. Plan\n   Write the plan.\n3. Dein Ja [yes]", "1. Dein Ja [yes]").replace("4. Buchen", "2. Buchen"): "names an earlier step"}.items():
    ok(any(word in w for w in p(text)["wrong"]), f"what is wrong is said: {word}", p(text)["wrong"])
for f, n in ((app / "template/.agents/skills/routine/example.md", "letter-to-an-office"), (app / "beasts/nutrition/.agents/routines/week/ROUTINE.md", "week")):
    x = R.parsed(f.read_bytes(), n)
    ok(not x["wrong"] and {s["kind"] for s in x["steps"]} == {"", "ask", "yes", "person"}, f"what the box ships can be used: {n}", x["wrong"])
skill = (app / "template/.agents/skills/routine/SKILL.md").read_text()
ok(all(f"[{k}" in skill for k in R.KINDS) and all(w in skill for w in ("den-routine check", "den-routine start", "den-routine done", "den-routine back", "den-routine stop")), "the skill names each mark and each command")

# ---------- one person: the Mate's command, by the door ----------
den.APART["why"] = ""       # its runs go through the keeper, and its commands through the door
nu, garden = spawn("nutrition"), spawn("garden")
ok((nu / R.OWN / "week" / R.FILE).is_file() and not (garden / R.OWN).exists(), "the planner is born with its routine, another Mate with none")
ok("- week:" in says("nutrition")[0] and "no routine of your own" in says("garden")[0], "the command lists what a Mate has")
ok("Routines of your own" in "\n".join(den.SKILLS.told(nu, beasts, app)) and "Routines" not in "\n".join(den.SKILLS.told(garden, beasts, app)), "so does the list of skills that a Mate is handed")
ok(says("nutrition", "check", "week")[0].startswith("ready: 1. Your wishes") and "step 1, 3, 5, 6" in says("nutrition", "check", "week")[0], "check says that it can be used, and which steps are the person's", says("nutrition", "check", "week"))
for words in (["start", "nothing"], ["start", "../week"], ["done", "week", "1"], ["back", "week", "1"], ["stop", "week"], ["check", "nothing"], ["done", "week"], ["done", "week", "x"], ["odd"], ["start"]):
    said, code = says("nutrition", *words)
    ok(code in (2, 3) and said and not (nu / R.STATE).exists(), f"refused, with a reason: {' '.join(words)}", said)
lay(garden, "trip", THREE.replace("   Write the plan.\n", ""))
ok(says("garden", "start", "trip")[1] == 3 and "Step 2 does not say" in says("garden", "start", "trip")[0] and "Not ready: trip" in says("garden")[0], "one whose file is not whole does not begin")
lay(garden, "trip", THREE)

# ---------- the whole way ----------
writes("nutrition", "Plan die nächste Woche.")


def first(say):
    ok("Step 1 of 6: Your wishes" in say("start", "week")[0], "the Mate begins it and is told the first step")
    ok(say("start", "week")[1] == 3 and "stands at step 1" in say("start", "week")[0], "a second time it does not begin")
    ok(say("done", "week", "3")[1] == 3 and "not its turn yet" in say("done", "week", "3")[0] and at("nutrition") == 1, "no step can be skipped")
    ok("Step 2 of 6" in say("done", "week", "1")[0], "what the person wrote to begin with can answer the first step")
    ok(say("done", "week", "1")[1] == 3 and "finished already" in say("done", "week", "1")[0] and at("nutrition") == 2, "a step reported twice counts once")
    ok("needs the person's yes" in say("done", "week", "2")[0], "it goes on to the person's yes")
    said, code = say("done", "week", "3")
    ok(code == 3 and "have not written" in said and at("nutrition") == 3, "and cannot say it in the person's place", said)
    ok(say("back", "week", "2")[1] == 3 and at("nutrition") == 3, "nor ask itself for a change")
    return "Montag Nudeln.\n\nQUESTION: Passt es?"


told = go("nutrition", first)
ok(len(told) == 1 and "den-routine: what is going" not in told[0], "one run, told of no routine that was not there")
m = den.mate_now(den.agent_dir("nutrition"))
ok(m["state"] == "need" and m["question"]["text"] == "Passt es?" and m["routines"] == [dict(m["routines"][0], name="week", title="The week's plan", at=3, kind="yes", stands=False)] and len(m["routines"][0]["steps"]) == 6
   and "text" not in m["routines"][0]["steps"][0], "the page is told: it waits for the person, at step 3 of 6", m)
writes("nutrition", "Am Dienstag lieber Fisch.")
told = go("nutrition", lambda say: (say("back", "week", "2"), say("done", "week", "2"), "Dienstag Fisch.\n\nQUESTION: Passt es jetzt?")[2])
ok("Step 3 of 6: Your yes to the draft." in told[0] and "den-routine back week 2" in told[0] and at("nutrition") == 3 and len(told) == 1, "the next run is told the step it is at; a change goes back and comes again", told)

# a new conversation
(conf / "sessions/nutrition.json").unlink()
writes("nutrition", "Wie viel Reis ist da?")
told = go("nutrition", lambda say: "Zwei Packungen.")
ok("Step 3 of 6" in told[0] and "leave the routine where it is" in told[0] and at("nutrition") == 3, "after a fresh start it is told the same, and another question moves nothing")
q = den.asks(den.agent_dir("nutrition"))
ok(q and q["routine"] == "week" and "Your yes to the draft" in q["text"] and den.mate_now(den.agent_dir("nutrition"))["state"] == "need", "the yes is still asked for, though the last answer holds no question", q)

# the button
later()
r = press("nutrition", do="yes", name="week", at=2, text="Passt.")
ok(r[1] == 409 and at("nutrition") == 3 and not den.open_messages(nu), "a yes to another step than the one it stands at changes nothing", r)
r = press("nutrition", do="yes", name="week", at=3, text="Passt.")
ok(r[1] == 200 and at("nutrition") == 4 and len(den.open_messages(nu)) == 1 and r[0]["routines"][0]["stands"] is False, "the button's yes is booked by the box, and stands in the conversation", r)
told = go("nutrition", lambda say: "Ich fange an.", lambda say: "Noch dran.", lambda say: "Noch immer.")
ok(len(told) == 3 and all("Step 4 of 6" in t and "Do it now" in t for t in told) and "goes on" not in told[0], "a Mate that stops halfway is sent on twice, and then no more", len(told))
m = den.mate_now(den.agent_dir("nutrition"))
ok(m["state"] == "rest" and m["routines"][0]["stands"] is True, "then the page has the button for it", m)
t = den.talk(den.agent_dir("nutrition"))
ok([x.get("routine") for x in t[-2:]] == [{"title": "The week's plan", "at": 4, "of": 6}] * 2 and t[-1]["from"] == "box", "what the box wrote is known as that in the conversation", t[-1])
later()
ok(press("nutrition", do="go", name="week")[1] == 200 and len(den.open_messages(nu)) == 1 and press("nutrition", do="go", name="week")[1] == 200 and len(den.open_messages(nu)) == 1, "pressed twice it sends one message")
told = go("nutrition", lambda say: (say("done", "week", "4"), "Fertig.")[1])
ok(at("nutrition") == 5 and len(told) == 1 and den.mate_now(den.agent_dir("nutrition"))["state"] == "rest", "at a step that the person does it rests, and nobody is sent on", den.mate_now(den.agent_dir("nutrition")))
ok(den.asks(den.agent_dir("nutrition")) is None and says("nutrition", "done", "week", "5")[1] == 3, "that is no question, and the Mate cannot end it")
later()
ok(press("nutrition", do="yes", name="week", at=5, text="Erledigt.")[1] == 200 and at("nutrition") == 6, "the person says that it is done")
go("nutrition", lambda say: (ok(say("done", "week", "6")[1] == 3, "the look back is not finished before it was asked for"), "QUESTION: Wie war es?")[1])
writes("nutrition", "Gut, nur zu viel Reis.")
told = go("nutrition", lambda say: say("done", "week", "6")[0])
ok("finished: that was its last step" in (nu / "talk/outbox" / sorted(os.listdir(nu / "talk/outbox"))[-1]).read_text() and not going("nutrition") and len(told) == 1, "after the last step it has ended")
v = den.ROUTINE.view(nu)
ok(v[0]["last"] and v[0]["ready"] and [x["kind"] for x in v[0]["steps"]] == ["ask", "", "yes", "", "person", "ask"], "the page's list says when it ended last", v)

# ---------- begun at the page, stopped, more than one, and when nobody is sent on ----------
later()
ok(press("nutrition", do="start", name="week", text="Starte den Ablauf.")[1] == 200 and at("nutrition") == 1 and "Starte den Ablauf." in den.talk(nu)[-1]["q"], "the person begins it at the page")
ok(press("nutrition", do="start", name="week", text="x") == ({"error": "going"}, 409) and press("nutrition", do="start", name="nothing", text="x")[1] == 404 and len(den.open_messages(nu)) == 1, "not a second time, and none that is not there; and no message says otherwise")
for body in ({}, {"do": "odd", "name": "week"}, {"do": "start", "name": "week"}, {"do": ["start"], "name": {}}, {"do": "yes", "name": "week", "text": "x"}, {"do": "yes", "name": "week", "at": "1", "text": "x"}, {"do": "go", "name": "week"}):
    ok(press("nutrition", **body)[1] in (400, 404, 409) and at("nutrition") == 1, f"refused: {json.dumps(body)}", press("nutrition", **body))
go("nutrition", lambda say: (say("done", "week", "1"), "QUESTION: Wer isst mit?")[1])
ok(at("nutrition") == 2 and not den.open_messages(nu) and not den.mate_now(nu)["routines"][0]["stands"], "a Mate that asks something is not sent on, and the page offers no button for it")
writes("nutrition", "Wir vier.")
told = go("nutrition", lambda say: "FAIL")
ok(len(told) == 1 or all("Step 2" in t for t in told[:1]) and not den.open_messages(nu), "nor one whose run failed", len(told))
writes("nutrition", "Frag den Garten.")
told = go("nutrition", lambda say: (says("nutrition", "garden", "Was wächst?", do="send"), "Ich habe gefragt.")[1])
ok(len(told) == 1 and den.open_messages(garden), "nor one that waits for another Mate", len(told))
go("garden", lambda say: "Kohl.")
den.set_loop(nu, False)
writes("nutrition", "Weiter.")
told = go("nutrition", lambda say: "ok")
ok(len(told) == 1, "nor one that the person paused")
den.set_loop(nu, True)
ok(press("nutrition", do="stop", name="week")[1] == 200 and not going("nutrition") and R.state(nu)["ended"][-1]["how"] == "stopped", "the person ends it")
for n in range(6):
    lay(garden, f"r{n}", THREE.replace("name: trip", f"name: r{n}"))
said = [says("garden", "start", f"r{n}") for n in range(6)]
ok([c for _, c in said] == [0] * 5 + [3] and len(going("garden")) == 5, "five go at a time, and no more", said[-1])
ok(says("garden", "stop", "r0")[1] == 0 and len(going("garden")) == 4 and all(f"The routine r{n} " in R.told(garden) for n in range(1, 5)), "each that is going is told")
lay(garden, "r1", THREE.replace("name: trip", "name: r1").replace("2. Plan", "2. Anders"))
ok(says("garden", "done", "r1", "1")[0].startswith("noted") and "Plan" in R.turn(R.going(garden, "r1"))["title"], "a file that changes does not move one that is going")

# ---------- the state is a file that the Mate can write ----------
good = json.loads((garden / R.STATE).read_text())
for how, text in {"no JSON": "{", "a list": "[]", "nothing": "", "a deep one": "[" * 90000, "too large": " " * 400000 + "{}", "going is a word": '{"going": "x"}',
                  **{f"{k} is {v!r}": json.dumps({"going": [dict(good["going"][0], **{k: v})]}) for k, v in {"at": 9, "name": "../x", "steps": [], "turn": "now", "title": 5, "log": None, "pushed": True}.items()}}.items():
    (garden / R.STATE).write_text(text)
    ok(R.state(garden)["going"] == [] and R.told(garden) == "" and den.routines_now(garden, False) == [] and says("garden")[1] == 0, f"a state that is not sound is no routine that goes: {how}")
(garden / R.STATE).unlink()
(scratch / "elsewhere.json").write_text(json.dumps(good))
(garden / R.STATE).symlink_to(scratch / "elsewhere.json")
ok(R.state(garden)["going"] == [], "and none is read through a link")
(garden / R.STATE).unlink()
(garden / R.STATE).write_text(json.dumps(good))

# ---------- what outlives what ----------
ask = den.anew("garden", {"notes": False})
ok(ask[1] == 200 and len(going("garden")) == 4 and den.mate_now(garden)["routines"], "a new conversation leaves it where it is", ask)
for f in (garden / "talk/inbox").glob("*.md"):
    f.unlink()
ok(den.asks(garden)["id"] == "" and den.mate_now(garden)["state"] == "need" and den.talk(garden) == [], "and the person is still asked, also in an empty window", den.asks(garden))
subprocess.run([str(app / "bin/den-upgrade-beasts")], check=True, capture_output=True)
ok(len(going("garden")) == 4 and (garden / R.OWN / "r1" / R.FILE).is_file(), "an update of the box does too, and leaves the Mate's own files")
ok(den.mate_away("retire", "garden")[1] == 200 and den.mate_away("restore", "garden")[1] == 200 and len(going("garden")) == 4, "so does a retirement")
ok(den.anew("garden", {"notes": True})[1] == 200 and not going("garden") and (garden / R.OWN / "r1" / R.FILE).is_file(), "with the notes cleared what was going has ended, and the routines themselves stay")

# ---------- a box whose runs are not kept apart: the command alone ----------
env = dict(os.environ, DEN_AGENT="garden")
run = lambda *w: subprocess.run(["den-routine", *w], capture_output=True, text=True, env=env, cwd=garden)
ok(run("start", "trip").returncode == 0 and "Step 1 of 4" in run().stdout and run("done", "trip", "1").returncode == 0 and run("done", "trip", "2").returncode == 0, "the command does the same without the server")
r = run("done", "trip", "3")
ok(r.returncode == 3 and "have not written" in r.stderr, "and holds to the person's yes there too", r.stderr)
(garden / "talk/inbox/20990101T000000Z-aaaa.md").write_text("From: nutrition\n\nja\n")
ok(run("done", "trip", "3").returncode == 3, "another Mate's word is not the person's")
(garden / "talk/inbox/20990101T000001Z-aaaa.md").write_text("Ja, passt.\n")
ok(run("done", "trip", "3").returncode == 0 and "Step 4 of 4" in run().stdout, "the person's is")
for m in ("20990101T000000Z-aaaa.md", "20990101T000001Z-aaaa.md"):
    (garden / "talk/inbox" / m).unlink()
run("stop", "trip")

# ---------- a family ----------
later(100)
mia, _ = den.become_family({"name": "Mia", "pin": "1357", "kind": "child", "admin": {"name": "Paul", "pin": "2468"}})
fam = next(a for a in den.mates() if a.endswith("/nutrition"))
own_ = f"{den.persons()[mia]['place']}/schule"
den.make_mate(mia, "schule", "claude", "Helps with school.")
lay(beasts / own_, "trip", THREE)
later()
ok(den.common(fam) and press(fam, mia, do="start", name="week", text="Los.")[1] == 200 and at(fam) == 1, "in a family anybody begins one of a Mate that belongs to all")
told = go(fam, lambda say: (say("done", "week", "1"), say("done", "week", "2"), "QUESTION: Passt es?")[2])
ok("By: Mia" in told[0] and at(fam) == 3, "its command goes by the door there", (told[0][:300], at(fam)))
writes(fam, "Ja.", "p1")
go(fam, lambda say: (say("done", "week", "3"), "QUESTION: Und jetzt?")[1])
ok(at(fam) == 4, "and anybody's yes counts")
later()
ok(press(own_, mia, do="start", name="trip", text="Los.")[1] == 200 and at(own_, "trip") == 1, "a person begins one of its own Mate")
told = go(own_, lambda say: (say("done", "trip", "1"), "Gleich.")[1], lambda say: (say("done", "trip", "2"), "Fertig.\n\nQUESTION: Gut so?")[1])
ok(len(told) == 2 and at(own_, "trip") == 3 and den.talk(den.agent_dir(own_))[-1].get("routine") == {"title": "Reise", "at": 2, "of": 4}, "and the box sends it on there too", len(told))
mine = lambda who: next((a for a in den.state_of(who)["agents"] if a["name"] == own_), None)
ok(mine(mia)["routines"][0]["at"] == 3, "her page has it with the state", mine(mia))
rights = {w: (den.may(w, "write", own_), den.may(w, "write", fam)) for w in (mia, "p1", "")}
ok(rights == {mia: (True, True), "p1": (True, True), "": (False, False)} and all(x in den.MAY["write"] for x in ("GET /api/agents/*/routines", "POST /api/agents/*/routine")), "who may write to a Mate may do this, and nobody else", rights)
ben, _ = den.add_person({"name": "Ben", "pin": "9753", "kind": "adult"}, "p1")
den.set_mate(own_, {"lets": {ben: "write"}})
room = f"{own_}~{ben}"
later()
ok(den.opened(own_, ben) == "write" and press(room, ben, do="start", name="trip", text="Los.")[1] in (200, 404), "a room")
writes(room, "Hallo.", ben)
go(room, lambda say: "Hallo Ben.")
if not going(room):
    later()
    press(room, ben, do="start", name="trip", text="Los.")
ok(at(room, "trip") == 1 and at(own_, "trip") == 3, "somebody a Mate was opened to has a run of its own, in its room", (at(room, "trip"), at(own_, "trip")))
ok(den.guest_view(own_, ben)["routines"][0]["at"] == 1, "and sees that one alone")
den.set_mate(own_, {"lets": {ben: "ask"}})
ok(press(room, ben, do="yes", name="trip", at=1, text="x") == ({"error": "ask"}, 403), "whoever has to ask first has no buttons")
trap = Path(str(den.agent_dir(own_)))
(trap / R.STATE).unlink()
(trap / R.STATE).symlink_to(scratch / "elsewhere.json")
ok(going(own_) == [] and says(own_, "start", "trip")[1] == 0 and not (trap / R.STATE).is_symlink() and json.loads((scratch / "elsewhere.json").read_text()) == good, "nothing is read or written through a link")

print(f"\nchecks: {checks[0]}  problems: {len(bad)}" + ("" if not bad else ": " + "; ".join(bad)), flush=True)
os._exit(1 if bad else 0)
