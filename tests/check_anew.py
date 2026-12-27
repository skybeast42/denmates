# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try "a new conversation" (ticket 39, row 1) without a box, a real AI program or a port: the person empties a Mate's window.

What is tried, through the server's own handler on a scratch folder of pretend Mates: that the messages, the answers and what
the program remembers of them are gone, and nothing else of the Mate is touched; that another Mate's question which waits for
its answer stays; the Mate's notes, cleared only when the person said so, with its role, its skills, its fields and its work as
they were; a run that is going, ended first, and nothing of it beginning again; what is refused, with nothing changed; a run
that cannot be ended and a file that cannot be removed; that the Mate then begins fresh. A family: tests/check_persons.py.

usage: python3 tests/check_anew.py <apps/den folder> <empty scratch folder>
The requests go straight into the server's handler through a pretend connection: nothing listens anywhere.
Required at the end of the last line: "problems: 0"
"""
import atexit, hashlib, io, json, os, re, shutil, signal, subprocess, sys, threading, time
from pathlib import Path

src, scratch = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
if scratch.exists() and any(scratch.iterdir()):
    sys.exit("the scratch folder must be empty")
app, beasts, conf, home = scratch / "app", scratch / "beasts", scratch / "conf", scratch / "home"
for d in (app, beasts, conf, home):
    d.mkdir(parents=True)
for part in ("bin", "template", "beasts"):
    shutil.copytree(src / part, app / part, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
os.environ.update(DEN_CONF=str(conf), DEN_BEASTS=str(beasts), DEN_APP=str(app), DEN_DEFAULT_HARNESS="opencode",
                  GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1")
os.environ["PATH"] = str(app / "bin") + ":" + os.environ["PATH"]
for k in ("DEN_OPENCODE_MODEL", "DEN_CLAUDE_MODEL", "DEN_VIBE_MODEL", "DEN_PASSWORD", "DEN_LANGUAGE", "DEN_AGENT"):
    os.environ.pop(k, None)
sys.dont_write_bytecode = True
sys.path.insert(0, str(src / "server"))
import den  # noqa: E402

bad, checks = [], [0]


def ok(cond, what, said=""):
    checks[0] += 1
    print(("ok   " if cond else "FAIL ") + what + ("" if cond or said == "" else "   | " + " ".join(str(said).split())[:400]), flush=True)
    if not cond:
        bad.append(what)


def stopped(kind, e, tb):
    import traceback
    traceback.print_exception(kind, e, tb)
    print(f"FAIL the check stopped here: {kind.__name__}: {e}\n\nchecks: {checks[0]}  problems: {len(bad) + 1}", flush=True)
    stop_started()
    os._exit(1)


sys.excepthook = stopped
den.installed = lambda h: False          # no program of this computer is asked anything
den.opencode_models = lambda refresh=True: ["opencode/deepseek-v4.1-flash-free"]
den.model_window = lambda m, fetch=True: None
den.log = lambda *a: den.LOG.append(" ".join(str(x) for x in a))
den.HOME = home
started = []


def stop_started():
    for pid in started:
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass


atexit.register(stop_started)


class Wire:
    def __init__(self, data):
        self.r, self.w = io.BytesIO(data), io.BytesIO()

    def makefile(self, mode, *a, **k):
        return self.r if "r" in mode else self.w

    def sendall(self, b):
        self.w.write(b)

    def close(self):
        pass


def ask(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else b""
    head = {"Host": "localhost:7300", "Content-Type": "application/json", "X-Den": "1", "Content-Length": len(data)}
    w = Wire((f"{method} {path} HTTP/1.1\r\n" + "".join(f"{k}: {v}\r\n" for k, v in head.items()) + "\r\n").encode() + data)
    den.H(w, ("127.0.0.1", 1), None)
    top, _, rest = w.w.getvalue().partition(b"\r\n\r\n")
    return int(top.split()[1]), json.loads(rest)


anew = lambda name, body: ask("POST", f"/api/agents/{name}/anew", body)
talk = lambda name: ask("GET", f"/api/agents/{name}/talk")[1]


def tree(top, but=()):
    """Every file below with its fingerprint, without the history: to see what changed."""
    return {p.relative_to(top).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(top.rglob("*"))
            if p.is_file() and ".git" not in p.relative_to(top).parts and not p.relative_to(top).as_posix().startswith(tuple(but) or ("\0",))}


def spawn(name):
    p = subprocess.run(["den-spawn", name, "opencode", "Looks after the garden."], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert p.returncode == 0, p.stderr
    return beasts / name


garten, nutrition = spawn("garten"), spawn("nutrition")
inbox, outbox = garten / "talk" / "inbox", garten / "talk" / "outbox"


def message(n, text, answer=None):
    (inbox / f"20261226T10000{n}Z-aaa{n}.md").write_text(text + "\n")
    if answer:
        (outbox / f"20261226T10000{n}Z-aaa{n}.md").write_text(answer + "\n")
    return f"20261226T10000{n}Z-aaa{n}.md"


def fill():
    """A Mate that has lived: a conversation, notes, work, a skill and a field of its own."""
    ms = [message(1, "Was wächst im Januar?", "Winterling."), message(2, "From: box\n\nNeue Fassung.", "Danke."),
          message(3, "From: nutrition\n\nWas ist reif?", "Feldsalat."), message(4, "From: nutrition\n\nUnd Lauch?", "Ja."),
          message(5, "From: nutrition\n\nUnd Kohl?"), message(6, "From: nutrition\nRe: x1\n\nSuppe.", "Gut."), message(7, "Und im Februar?")]
    (conf / "delivered.txt").write_text(f"garten/{ms[2][:-3]}\n")
    (inbox / "note.txt").write_text("no message")
    (inbox / "folder").mkdir(exist_ok=True)
    for rel, text in {"STATE.md": "# STATE\n\nAnna tried me out.\n", "MASTERPLAN.md": "a goal\n", "TODOLIST.md": "a date\n", "DECISIONS.md": "a decision\n", "guidance/person.md": "short answers\n",
                      "guidance/balkon/distilled.md": "a field\n", ".agents/skills/giessen/SKILL.md": "a skill\n", "work/plan/index.html": "<title>Plan</title>"}.items():
        (garten / rel).parent.mkdir(parents=True, exist_ok=True)
        (garten / rel).write_text(text)
    den.write_file(den.session_file("garten"), json.dumps({"id": "ses-1", "harness": "opencode"}))
    den.KNOW.note_seen("garten", ["x"])
    return ms


print("1. the window is emptied, and nothing else is touched")
ms = fill()
before, others = tree(garten, ["talk/"]), tree(nutrition)
ok([m["id"] for m in talk("garten")["talk"]] == [m[:-3] for m in ms] and talk("garten")["anew"] is False, "a conversation of seven messages")
r = anew("garten", {"notes": False})
ok(r == (200, {"ok": True}), "the box answers with ok", r)
ok(sorted(p.name for p in inbox.iterdir()) == sorted([".keep", ms[3], ms[4], "note.txt", "folder"]) and sorted(p.name for p in outbox.iterdir()) == [".keep", ms[3]],
   "gone are the messages and answers; another Mate's question that waits for its answer stays, also one that is answered and not carried back yet", (list(inbox.iterdir()), list(outbox.iterdir())))
ok(tree(garten, ["talk/"]) == before and tree(nutrition) == others, "its notes, its role, its skill, its field and its work are as they were, and so is every other Mate")
ok(not den.session_file("garten").exists() and not den.KNOW.seen("garten"), "what its program remembers is forgotten: the next message begins a conversation of its own")
t = talk("garten")
ok(t["anew"] is True and [m["id"] for m in t["talk"]] == [m[:-3] for m in ms[3:5]] and den.open_messages(garten) == [ms[4]], "the page is told that the person has begun anew", t)
ok(not den.MOVING and not den.ENDING and den.beast_conf(garten)["loop"], "nothing of it stays under way, and the Mate is not paused")

print("\n2. what it asked other Mates before is not in the new window")
(nutrition / "talk/inbox/20261226T090000Z-bbb1.md").write_text("From: garten\n\nWer isst Lauch?\n")
ok(talk("garten")["sent"] == [], "a question of its own from before is not shown any more", talk("garten")["sent"])
now_ = den.message_id()
(nutrition / f"talk/inbox/{now_}.md").write_text("From: garten\n\nWer isst Kohl?\n")
time.sleep(1.1)
with den.small(den.ANEW) as since:
    since["garten"] -= 5
ok([x["q"] for x in talk("garten")["sent"]] == ["Wer isst Kohl?"], "one from after it is", talk("garten")["sent"])

print("\n3. with the notes")
ms = fill()
kept_ = ("ROLE.md", "AGENTS.md", "beast.toml", "guidance/balkon/distilled.md", ".agents/skills/giessen/SKILL.md", "work/plan/index.html")
before = {k: (garten / k).read_bytes() for k in kept_}
r = anew("garten", {"notes": True})
template = lambda rel: (app / "template" / rel).read_text()
ok(r == (200, {"ok": True}) and all((garten / rel).read_text() == template(rel) for rel in den.NOTES if rel != "STATE.md"), "its plan, its list, its decisions and what it noted of the person are as on its first day", r)
s = (garten / "STATE.md").read_text()
ok("Anna" not in s and "began a new conversation" in s and "`work/`" in s and "Just born" not in s and s.startswith("# STATE"), "its first look says what happened, and where its work lies", s)
ok({k: (garten / k).read_bytes() for k in kept_} == before, "its role, its skill, its field and its work stay")
ok(not [p for p in garten.rglob("*") if p.is_file() and ".git" not in p.parts and b"Anna tried" in p.read_bytes()], "and nothing in its folder tells of what was before")
git = lambda *a: subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@x", *a], cwd=garten, capture_output=True, text=True)
for with_notes in (False, True):   # as a Mate does it: every message is committed, and Vibe looked there for what was deleted
    fill()
    (garten / "work/plan/index.html").write_text("<title>Plan, second</title>")
    git("add", "-A"), git("commit", "-qm", "tick: what grows in January")
    had = git("log", "--all", "-p").stdout
    (conf / "runs" / "garten-20261226T100000-ab12").mkdir(parents=True, exist_ok=True)
    (conf / "runs" / "garten-20261226T100000-ab12" / "stdout.txt").write_text("Winterling")
    (conf / "runs" / "gartenbau-20261226T100000-ab12").mkdir(parents=True, exist_ok=True)
    r = anew("garten", {"notes": with_notes})
    found = [p for p in (garten / ".git").rglob("*") if p.is_file() and "objects" in p.parts]
    ok("Winterling" in had and r[0] == 200 and git("log", "--all").stdout == "" and git("status", "--porcelain").returncode == 0 and not found, f"its history held the messages, and begins anew with them (notes: {with_notes})", (r, found[:3]))
    ok(not (conf / "runs" / "garten-20261226T100000-ab12").exists() and (conf / "runs" / "gartenbau-20261226T100000-ab12").exists(), "the records of its runs are gone, and no other Mate's")
    ok((garten / "work/plan/index.html").read_text() == "<title>Plan, second</title>" and ("Anna" in (garten / "STATE.md").read_text()) != with_notes, "what it made is there as it is now, and the notes as the person said")
    ok(git("add", "-A").returncode == 0 and git("commit", "-qm", "tick: x").returncode == 0 and git("log", "--oneline").stdout.count("\n") == 1, "the next commit of the Mate is the first one")
ok(not [p for p in beasts.iterdir() if p.name.startswith(".anew")], "nothing is left beside the Mates")

print("\n4. a run that is going")


def working(script):
    den.harness_cmd = lambda *a, **k: ["bash", "-c", script]
    (garten / "kid.pid").unlink(missing_ok=True)
    den.run_begin("garten")
    t = threading.Thread(target=den.tick, args=("garten", "opencode", garten), daemon=True)
    t.start()
    for _ in range(200):
        if "garten" in den.PROCS and (garten / "kid.pid").exists() and (garten / "kid.pid").read_text().strip():
            break
        time.sleep(0.05)
    started.extend([den.PROCS["garten"].pid, int((garten / "kid.pid").read_text())])
    return t


for p in list(inbox.glob("2*.md")) + list(outbox.glob("2*.md")):
    p.unlink()
ask("POST", "/api/agents/garten/message", {"text": "Schreib mir ein Buch."})
t = working("sleep 300 & echo $! > kid.pid; wait")
r = anew("garten", {"notes": False})
t.join(5)
alive = [p for p in started if Path("/proc", str(p)).exists() and "Z" not in Path("/proc", str(p), "stat").read_text().rsplit(")", 1)[1].split()[0]]
ok(r == (200, {"ok": True}) and not alive and not t.is_alive(), "it is ended first: both programs are gone", (r, alive))
ok(not list(inbox.glob("2*.md")) and not list(outbox.glob("2*.md")) and not den.RUNS.get("garten") and not den.HALTED and not den.ENDING, "its message is gone with the rest, no line stands in its place, and nothing begins again")
ask("POST", "/api/agents/garten/message", {"text": "Noch ein Buch."})
t = working("sleep 300 & echo $! > kid.pid; wait")
real, said = den.end_run, []


def slow(name, wait=None):
    """While it is under way: what the page is told when it asks for something else."""
    said.extend([ask("POST", "/api/agents/garten/message", {"text": "x"}), anew("garten", {"notes": False}), ask("POST", "/api/agents/garten/retire", {})])
    return False


den.end_run = slow
before = tree(garten)
r = anew("garten", {"notes": True})
den.end_run = real
ok([c for c, _ in said] == [409, 409, 409] and not [1 for _, j in said if j.get("ok")], "meanwhile nothing else is taken for this Mate", said)
ok(r[0] == 503 and r[1]["code"] == "running" and tree(garten) == before and not den.MOVING, "a run that cannot be ended: the page is told, and nothing was removed", r)
real("garten")
t.join(5)

print("\n5. what is refused")
fill()
before = tree(beasts)
r = [anew("garten", b)[0] for b in ({}, {"notes": "yes"}, {"notes": 1}, {"notes": None}, {"notes": True, "all": True}, {"all": True})]
ok(set(r) == {400} and tree(beasts) == before, "a request that does not say whether the notes go, or says more", r)
r = [anew(n, {"notes": True})[0] for n in ("nobody", "..", "_household", "_archive", "garten/..", "../conf", "Garten")]
ok(set(r) <= {404, 400} and tree(beasts) == before, "a name that is no Mate's", r)

print("\n6. a file that cannot be removed")
unlink = Path.unlink


def stuck(self, missing_ok=False):
    if self.parent == inbox and self.name.startswith("20261226T100002Z"):
        raise PermissionError(13, "Permission denied")
    return unlink(self, missing_ok=missing_ok)


Path.unlink = stuck
r = anew("garten", {"notes": True})
Path.unlink = unlink
ok(r[0] == 500 and r[1]["code"] == "left" and not den.MOVING and (garten / "STATE.md").read_text().startswith("# STATE\n\nAnna"), "the page is told, the notes are not touched, and it can be tried once more", r)
r = anew("garten", {"notes": False})
ok(r[0] == 200 and not (inbox / "20261226T100002Z-aaa2.md").exists(), "which then goes through", r)

print("\n7. after it")
ask("POST", "/api/agents/garten/message", {"text": "Hallo."})
for m in [m for m in den.open_messages(garten) if m.startswith("20261226T10")]:   # the other Mate's question
    (inbox / m).unlink()
seen = []
den.harness_cmd = lambda *a, **k: seen.append(a) or ["bash", "-c", "true"]
real_prompt = den.tick_prompt
prompts = []
den.tick_prompt = lambda d, opened, fresh, *a, **k: prompts.append((fresh, real_prompt(d, opened, fresh, *a, **k))) or prompts[-1][1]
den.run_begin("garten")
den.tick("garten", "opencode", garten)
ok(prompts and prompts[0][0] is True and "Winterling" not in prompts[0][1], "the next message begins fresh, with nothing of the old conversation in its task", prompts[:1])
ask("POST", "/api/agents/garten/delete", {"name": "garten", "where": "here"})
ok(not garten.exists() and "garten" not in den.kept(den.ANEW), "a Mate that is deleted takes the note of it along: one made anew under its name is new")

print(f"\nchecks: {checks[0]}  problems: {len(bad)}")
sys.exit(1 if bad else 0)
