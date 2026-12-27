# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try ticket 24, rows 2 to 7, without a box, a real AI program or a port: a Mate goes into retirement, comes back,
or is deleted for good.

What is tried: the page's three requests (retire, restore, delete) on a scratch folder of pretend Mates, through
the server's own handler; that a retired Mate is whole in the archive and as it was when it comes back (its
files, its conversation's record, its open message, its loop); that it is in no list, gets no run, serves no page
and takes no message while it rests; the concierge refused by its name, also past the page; names that are no
Mate's names refused, with nothing changed anywhere; a run that is going ended first, and no half-moved folder
when the move fails; two requests at once; what the box keeps about a deleted Mate outside its folder, gone, and
what stays on purpose; a link in a Mate's folder never followed out of it; the box's start (the lines of
image/entrypoint.sh that make the first Mates) and den-upgrade-beasts leaving a retired and a deleted Mate as the
person left it; den-spawn refusing the name of a retired Mate and taking the name of a deleted one; a fresh
planner from the box's example after the person deleted it; den-send and den-team for a Mate that is away, and
an answer that waits for an asker who rests.

usage: python3 tests/check_retire.py <apps/den folder> <empty scratch folder>
The box's parts (bin, template, beasts, the start script) are copied into the scratch folder: the check changes a
file of that copy to stand for an update of the box. Nothing in the repository or in a running box is touched.
The requests go straight into the server's handler through a pretend connection: nothing listens anywhere.
Required at the end of the last line: "problems: 0"
"""
import atexit, errno, hashlib, io, json, os, re, shutil, signal, subprocess, sys, threading, time
from pathlib import Path

src, scratch = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
if scratch.exists() and any(scratch.iterdir()):
    sys.exit("the scratch folder must be empty")
app, beasts, conf, home, outside = scratch / "app", scratch / "beasts", scratch / "conf", scratch / "home", scratch / "outside"
for d in (app, beasts, conf, home, outside):
    d.mkdir(parents=True)
for part in ("bin", "template", "beasts"):
    shutil.copytree(src / part, app / part, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
(app / "image").mkdir()
shutil.copy(src / "image" / "entrypoint.sh", app / "image" / "entrypoint.sh")
os.environ.update(DEN_CONF=str(conf), DEN_BEASTS=str(beasts), DEN_APP=str(app), DEN_DEFAULT_HARNESS="opencode",
                  GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1")
os.environ["PATH"] = str(app / "bin") + ":" + os.environ["PATH"]
for k in ("DEN_OPENCODE_MODEL", "DEN_CLAUDE_MODEL", "DEN_VIBE_MODEL", "DEN_PASSWORD", "DEN_LANGUAGE", "DEN_AGENT"):
    os.environ.pop(k, None)
sys.dont_write_bytecode = True
sys.path.insert(0, str(src / "server"))
import den  # noqa: E402

bad, checks = [], [0]


def ok(cond, what):
    checks[0] += 1
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        bad.append(what)


def stopped(kind, e, tb):
    """The check itself broke (after a failure the scratch box may be in no state the next step expects): say so
    as a failure and still end with the closing line."""
    import traceback
    traceback.print_exception(kind, e, tb)
    print(f"FAIL the check stopped here: {kind.__name__}: {e}")
    print(f"\nchecks: {checks[0]}  problems: {len(bad) + 1}", flush=True)
    globals().get("stop_started", lambda: None)()   # no pretend program is left behind
    os._exit(1)


sys.excepthook = stopped

den.installed = lambda h: False          # no program of this computer is asked anything
den.opencode_models = lambda refresh=True: ["opencode/deepseek-v4.1-flash-free", "opencode/mimo-v2.6-flash-free", "openai/gpt-5.5"]
den.model_window = lambda m, fetch=True: None
den.log = lambda *a: den.LOG.append(" ".join(str(x) for x in a))   # kept for the report, not printed here
den.HOME = home                          # what a program keeps in the person's home lies in the scratch folder here
AWAY = den.AWAY
KNOW_FOLDER = den.KNOW.FOLDER
archive = beasts / AWAY.ARCHIVE
record = beasts / AWAY.RECORD
J = {"Content-Type": "application/json", "X-Den": "1"}


def run(*cmd, cwd=None, **env):
    """A command of the box, as the box's start or a Mate runs it: (exit code, stdout, stderr)."""
    p = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, env=dict(os.environ, **env), stdin=subprocess.DEVNULL)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


FIRST = re.search(r"(?ms)^# the-first-mates: begin.*?^# the-first-mates: end", (app / "image" / "entrypoint.sh").read_text())


def box_start():
    """The lines of the box's start script that make the first Mates, run as they stand."""
    return run("bash", "-c", FIRST.group(0)) if FIRST else (1, "", "the lines were not found in image/entrypoint.sh")


def tree(d, git=True):
    """Every file, folder and link below a folder, each file with its fingerprint: two equal trees are the same folder."""
    out = []
    for root, dirs, names in os.walk(d):
        if not git and ".git" in dirs:
            dirs.remove(".git")
        dirs.sort()
        for n in sorted(dirs + names):
            p = Path(root) / n
            rel = p.relative_to(d).as_posix()
            if p.is_symlink():
                out.append((rel, "link", os.readlink(p)))
            elif p.is_dir():
                out.append((rel, "dir", ""))
            else:
                out.append((rel, "file", hashlib.sha256(p.read_bytes()).hexdigest()))
    return out


class Wire:
    def __init__(self, data):
        self.r, self.w = io.BytesIO(data), io.BytesIO()

    def makefile(self, mode, *a, **k):
        return self.r if "r" in mode else self.w

    def sendall(self, b):
        self.w.write(b)


def ask(method, path, body=None, head=None):
    """One request, straight into the server's handler: (http code, the answer as JSON or None)."""
    head = {"Host": "localhost:7300", **(J if method == "POST" else {}), **(head or {})}
    data = b"" if body is None else json.dumps(body).encode()
    if method == "POST":
        head["Content-Length"] = len(data)
    w = Wire((f"{method} {path} HTTP/1.1\r\n" + "".join(f"{k}: {v}\r\n" for k, v in head.items()) + "\r\n").encode() + data)
    den.H(w, ("127.0.0.1", 1), None)
    top, _, rest = w.w.getvalue().partition(b"\r\n\r\n")
    try:
        j = json.loads(rest)
    except Exception:
        j = None
    return int(top.split()[1]) if top else 0, j


def post(name, op, body=None):
    return ask("POST", f"/api/agents/{name}/{op}", body or {})


def state():
    return ask("GET", "/api/state")[1]


names = lambda: [a["name"] for a in state()["agents"]]
resting = lambda: [a["name"] for a in state()["retired"]]
alive = lambda pid: Path("/proc", str(pid)).exists() and "Z" not in Path("/proc", str(pid), "stat").read_text().rsplit(")", 1)[1].split()[0]
started = []   # the pretend programs this check starts: none is left behind, whatever the box did or did not do with them


def stop_started():
    for pid in started:
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass


atexit.register(stop_started)


# ---------- the box's first start ----------
print("\nthe box's first start")
code, out, err = box_start()
ok(FIRST is not None and code == 0 and den.agent_dir("concierge") and den.agent_dir("nutrition") and not archive.exists() and not record.exists(),
   f"the lines of image/entrypoint.sh make the concierge and the planner in an empty folder, and no archive and no record ({err or 'no complaint'})")
for name, program in (("garten", "opencode"), ("post", "claude"), ("postman", "claude"), ("musik", "vibe")):
    run("den-spawn", name, program, f"Helps with {name}.")
ok(names() == ["concierge", "garten", "musik", "nutrition", "post", "postman"] and resting() == [] and state()["keeper"] == "concierge" == AWAY.KEEPER
   and state()["archive"] == [AWAY.ARCHIVE], "the box lists six Mates, none retired, and names the Mate that always stays and where the archive lies")

# ---------- 1. a Mate goes into retirement ----------
print("\n1. a Mate goes into retirement")
nutrition = beasts / "nutrition"
(nutrition / "work" / "2026-12-20_woche").mkdir(parents=True)
(nutrition / "work" / "2026-12-20_woche" / "index.html").write_text("<!doctype html><title>Woche</title><p>Plan</p>")
(nutrition / "guidance" / "household.md").write_text("Mia isst keinen Fisch.\n")
run("git", "-C", nutrition, "add", "-A")
run("git", "-C", nutrition, "-c", "user.name=nutrition", "-c", "user.email=n@den.local", "commit", "-qm", "work")
ask("POST", "/api/agents/nutrition/message", {"text": "Was essen wir am Montag?"})
den.set_loop(nutrition, False)   # the person had paused it: it comes back paused
den.write_file(den.session_file("nutrition"), json.dumps({"id": "ses-n1", "harness": "opencode", "context_tokens": 9000, "born": den.beast_conf(nutrition).get("born"), "runs": 3}))
den.KNOW.note_seen("nutrition", ["- 2026-12-20 nutrition: Mia isst keinen Fisch."])
(conf / "runs" / "nutrition-20261220T101010-ab12").mkdir(parents=True)
(conf / "runs" / "nutrition-20261220T101010-ab12" / "stdout.txt").write_text("what the program printed")
den.add_cost("nutrition", "opencode", 0.75, 12, True, paid=True)
before, kept = tree(nutrition), {p: p.read_bytes() for p in (den.session_file("nutrition"), den.KNOW.seen_file("nutrition"))}
spent = den.costs()["today_usd"]
ok(ask("GET", "/m/nutrition/2026-12-20_woche/")[0] == 200 and den.open_messages(nutrition) and state()["agents"][3]["state"] == "pause",
   "before: the planner has a page, an open message, a conversation the box keeps a record of, and is paused")
code, j = post("nutrition", "retire")
ok((code, j) == (200, {"ok": True}), f"the page's request to retire it is answered with ok ({code} {j})")
ok(not nutrition.exists() and tree(archive / "nutrition") == before, "its folder lies in the archive, whole: every file, link and its history as it was")
ok(record.is_file() and AWAY.read_record(beasts).get("nutrition", ("",))[0] == "retired" and record.read_text().startswith("# "),
   "the record of what the person removed names it, under lines that say what the file is")
s = state()
ok("nutrition" not in [a["name"] for a in s["agents"]] and [(a["name"], bool(a["job"]), a["since"]) for a in s["retired"]] == [("nutrition", True, den.today().isoformat())],
   "the box lists it with the retired, with its job and the day, and no longer with the Mates")
ok(all(p.read_bytes() == b for p, b in kept.items()) and (conf / "runs" / "nutrition-20261220T101010-ab12" / "stdout.txt").is_file(),
   "what the box keeps about it outside its folder stays where it is: its conversation's record, what it has of the shared file, its runs")
ok(den.costs()["today_usd"] == spent == 0.75 and "nutrition" not in den.report().split("Mates\n", 1)[1].split("\nretired by the person")[0]
   and "retired by the person (in the archive, no runs): nutrition" in den.report(),
   "money it spent today stays counted; the report for a helper names it as retired and not among the Mates")
code_t, j_t = ask("GET", "/api/agents/nutrition/talk")
code_m, j_m = ask("POST", "/api/agents/nutrition/message", {"text": "Bist du da?"})
ok((code_t, j_t.get("away")) == (409, "retired") and (code_m, j_m.get("away")) == (409, "retired") and "retired" in str(j_m.get("error")) and not nutrition.exists()
   and tree(archive / "nutrition") == before, f"a message to it from the page is answered plainly and written nowhere ({code_m}: {j_m.get('error')})")
ok(ask("GET", "/m/nutrition/2026-12-20_woche/")[0] == 404 and ask("GET", "/m/nutrition/")[0] == 404 and ask("GET", "/api/agents/nutrition/files?path=work")[0] == 409
   and ask("GET", "/m/_archive/nutrition/work/2026-12-20_woche/")[0] == 404, "its pages and files are not served, by no address")
den.RUNS.clear()
started = []
real_tick, den.tick = den.tick, lambda *a: started.append(a[0])
looked = [a for a in den.agents() if a["state"] == "work"]
den.tick = real_tick
ok("nutrition" not in [a["name"] for a in den.agents()] and not looked and den.agent_dir("nutrition") is None,
   "the loop does not see it: its open message starts no run")
ok(post("nutrition", "retire") == (200, {"ok": True, "already": True}) and tree(archive / "nutrition") == before, "retiring it once more changes nothing and says so")
for h in den.HARNESSES:
    ok(post("nutrition", "harness", {"harness": h})[0] == 409 and post("nutrition", "start")[0] == 409 and post("nutrition", "model", {"model": ""})[0] == 409, f"nothing of the page changes it while it rests ({h}, start, model)") if h == "claude" else None
ok(tree(archive / "nutrition") == before, "and its folder is still as it was")

# ---------- 2. what the Mates see of each other ----------
print("\n2. what the Mates see of each other")
code, out, err = run("den-team")
(archive / "ROLE.md").write_text("# Role\n\n## Job\n\nAs if the archive had a role.\n")   # the archive itself is no helper either
listed = run("den-team")[1]
(archive / "ROLE.md").unlink()
ok(code == 0 and [ln.split(":")[0] for ln in out.splitlines()] == ["concierge", "garten", "musik", "post", "postman"] and "nutrition" not in out
   and [ln.split(":")[0] for ln in listed.splitlines()] == ["concierge", "garten", "musik", "post", "postman"],
   "den-team lists the five that are here: not the retired one, and not the archive")
code, out, err = run("den-send", "nutrition", "Was wächst im Januar?", cwd=beasts / "garten", DEN_AGENT="garten")
ok(code == 2 and "retired" in err and "not sent" in err and tree(archive / "nutrition") == before and not nutrition.exists(),
   f"den-send to it is refused in plain words and writes nothing, not into the archive either ({err[:70]}...)")
code, out, err = run("den-away", "nutrition")
ok((code, out) == (0, "retired") and run("den-away", "garten")[:2] == (1, "here") and run("den-away", "nobody")[:2] == (1, "none") and run("den-away")[1].startswith("nutrition: "),
   "den-away says in one word where a Mate is: retired, here, none")
code, out, err = run("den-spawn", "nutrition", "opencode", "meals")
ok(code == 3 and "retired" in err and "name taken" in err and "bring" in err and not nutrition.exists(), f"den-spawn refuses the name of a retired Mate and says why ({err[:60]}...)")
code, out, err = run("den-spawn", "--shipped")
ok(code == 0 and "nutrition is retired" in out and "none to make" in out, "den-spawn --shipped says that the planner is retired and not to be made anew")

# ---------- 3. what is put away stays so: the box's start, an update of the box ----------
print("\n3. what is put away stays so")
code, out, err = box_start()
ok(code == 0 and not nutrition.exists() and tree(archive / "nutrition") == before and names() == ["concierge", "garten", "musik", "post", "postman"],
   "the box's start does not make the retired planner anew")
rules = app / "template" / "AGENTS.md"
rules.write_text(rules.read_text() + "\nA rule the box brings with an update.\n")   # the box is updated while the planner rests
code, out, err = run("den-upgrade-beasts")
ok(code == 0 and "concierge" in out and "nutrition" not in out and "update" in (beasts / "concierge" / "AGENTS.md").read_text() and tree(archive / "nutrition") == before,
   "den-upgrade-beasts brings the Mates that are here up to date and leaves the one in the archive as it is")
record.unlink()   # the record lost: the folder in the archive still says it
ok(box_start()[0] == 0 and not nutrition.exists(), "without the record the planner in the archive is still not made anew")
AWAY.note("nutrition", "retired", beasts)
os.chmod(record, 0)
unreadable = run("den-away", "nutrition") if os.geteuid() else (0, "unknown", "")
shutil.move(archive / "nutrition", scratch / "aside")   # as if its folder were gone too: only the record could say it
code, out, err = box_start()
ok(not nutrition.exists() and (os.geteuid() == 0 or run("den-away", "nutrition")[1] == "unknown"), "a record that is there and cannot be read: the box cannot tell, and makes nothing anew")
os.chmod(record, 0o644)
ok(box_start()[0] == 0 and not nutrition.exists() and run("den-away", "nutrition")[:2] == (0, "deleted"), "a planner whose folder was taken out of the archive by hand counts as removed: not made anew")
shutil.move(scratch / "aside", archive / "nutrition")

# ---------- 4. it comes back as it was ----------
print("\n4. it comes back as it was")
memory = lambda d: [x for x in tree(d, git=False) if x[0].split("/")[0] in ("talk", "work", "guidance", "beast.toml", "STATE.md", "MASTERPLAN.md", "DECISIONS.md", "TODOLIST.md", "ROLE.md", "tools", "ref")]
own = memory(archive / "nutrition")
code, j = post("nutrition", "restore")
ok((code, j) == (200, {"ok": True}) and nutrition.is_dir() and not archive.exists() and not record.exists(),
   "bringing it back is answered with ok; its folder is beside the others, the empty archive and the empty record are gone")
ok(memory(nutrition) == own and den.beast_conf(nutrition)["loop"] is False and [a["state"] for a in state()["agents"] if a["name"] == "nutrition"] == ["pause"],
   "its own files are as they were, and its loop: it was paused, so it is paused")
ok(len(den.open_messages(nutrition)) == 1 and all(p.read_bytes() == b for p, b in kept.items()) and den.load_session("nutrition")["id"] == "ses-n1",
   "its open message is open, and the box has its conversation's record and what it has of the shared file")
ok("A rule the box brings with an update." in (nutrition / "AGENTS.md").read_text() and run("git", "-C", nutrition, "status", "--porcelain", "--", "AGENTS.md", ".den_files")[1] == ""
   and run("git", "-C", nutrition, "log", "-1", "--format=%an", "--", "AGENTS.md")[1] == "box",
   "it has the box's files as the box is now: the update it rested through reached it the moment it came back, as the box's commit")
ok(ask("GET", "/m/nutrition/2026-12-20_woche/")[0] == 200 and ask("POST", "/api/agents/nutrition/message", {"text": "Schön, dass du wieder da bist."})[0] == 200
   and run("den-send", "nutrition", "Hallo", cwd=beasts / "garten", DEN_AGENT="garten")[0] == 0, "its page opens again, and it takes messages from the page and from a Mate")
ok(post("nutrition", "restore") == (200, {"ok": True, "already": True}) and post("nobody", "restore")[0] == 404, "bringing it back once more changes nothing and says so; a name the box does not know is not found")
den.set_loop(nutrition, True)

# ---------- 5. never the concierge ----------
print("\n5. never the concierge")
whole = tree(beasts)
got = [post("concierge", "retire"), post("concierge", "delete", {"name": "concierge", "where": "here"}), post("concierge", "delete", {"name": "concierge", "where": "archive"})]
ok([c for c, _ in got] == [403] * 3 and all(j.get("code") == "keeper" for _, j in got) and tree(beasts) == whole, f"the server refuses to retire or delete it, by its name ({got[0][1].get('error')})")
refused = []
for call in (lambda: AWAY.retire("concierge", beasts), lambda: AWAY.delete("concierge", "here", beasts)):
    try:
        call()
        refused.append("done")
    except AWAY.Refused as e:
        refused.append(e.code)
ok(refused == ["keeper", "keeper"] and tree(beasts) == whole, "so does the box's own code beneath the server")
archive.mkdir()
shutil.move(beasts / "concierge", archive / "concierge")   # put into the archive by hand
ok(run("den-spawn", "concierge", "opencode", "concierge")[0] == 3 and resting() == ["concierge"], "a concierge someone put into the archive by hand is listed there")
code, out, err = box_start()
ok(code == 0 and den.agent_dir("concierge") and not archive.exists() and tree(beasts) == whole, "and the box's start brings it back, as it was")
shutil.move(beasts / "concierge", scratch / "aside")
ok(box_start()[0] == 0 and den.agent_dir("concierge") and (beasts / "concierge" / ".agents" / "skills" / "spawn" / "SKILL.md").is_file(), "a concierge that is missing altogether is made anew")
shutil.rmtree(beasts / "concierge")
shutil.move(scratch / "aside", beasts / "concierge")
ok(run("den-away", "--back", "garten")[0] == 2 and den.agent_dir("garten"), "den-away brings back nobody but the concierge: a Mate cannot fetch another one out of the archive")

# ---------- 6. names that are no Mate's names ----------
print("\n6. names that are no Mate's names")
(outside / "keep.txt").write_text("not the box's")
(outside / "AGENTS.md").write_text("a folder beside the Mates' folder that looks like a Mate's")   # what a name with ../ in it would reach
for own in (KNOW_FOLDER, AWAY.ARCHIVE):   # as if the box's own two folders were Mates
    (beasts / own).mkdir(exist_ok=True)
    (beasts / own / "AGENTS.md").write_text("looks like a Mate's rules")
listed = names()
shutil.rmtree(archive)
(beasts / KNOW_FOLDER / "AGENTS.md").unlink()
ok(listed == ["concierge", "garten", "musik", "nutrition", "post", "postman"], f"the box's own folders are no Mates, whatever lies in them ({AWAY.ARCHIVE}, {KNOW_FOLDER})")
everything = lambda: (tree(beasts), tree(conf), tree(outside))
whole = everything()
gets = [ask("GET", f"/api/agents/garten/{op}")[0] for op in ("retire", "restore", "delete")]
door = [ask("POST", "/api/agents/garten/" + op, body, head)[0] for op, body in (("retire", {}), ("delete", {"name": "garten", "where": "here"}))
        for head in ({"X-Den": "0"}, {"Content-Type": "text/plain"}, {"Origin": "http://evil.example"}, {"Host": "evil.example"})]
ok(gets == [404] * 3 and door == [403, 415, 403, 403] * 2 and everything() == whole and not den.MOVING,
   f"a request that only asks changes nothing, and the page's door holds for these requests too: no header, no JSON, another site, another name ({door[:4]})")
hostile = ["..", "%2e%2e", ".", "_archive", "_household", "_removed.txt", ".git", "Nutrition", "n", "x" * 40, "garten%2F..", "garten%00", "..%2Fgarten", "-rf", "garten%20", "gärten",
           "%2Fetc", "concierge%2F..%2Fgarten", "*", "garten "]   # the last one breaks the request's first line: refused (400) before the server looks at a name
codes = {(n, op): post(n, op, {"name": n, "where": "here"})[0] for n in hostile for op in ("retire", "restore", "delete")}
odd = {k: v for k, v in codes.items() if v != (400 if k[0] == "garten " else 404)}
ok(not odd and everything() == whole, f"{len(codes)} requests with {len(hostile)} names that are none are not found, and nothing changed anywhere" + (f": {odd}" if odd else ""))
deeper = [ask("POST", p, {"name": "garten", "where": "here"})[0] for p in ("/api/agents/garten/../concierge/delete", "/api/agents/_archive/garten/delete", "/api/agents//delete",
                                                                           "/api/agents/garten/delete/..", "/api/agents/..//..//delete", "/api/agents/garten/delete/extra")]
ok(set(deeper) <= {404} and everything() == whole, f"a path with more parts leads nowhere ({deeper})")
body = [post("garten", "delete", b)[0] for b in ({}, {"name": "garten"}, {"name": "post", "where": "here"}, {"name": "garten", "where": "../.."}, {"name": "garten", "where": "/"},
                                                    {"name": ["garten"], "where": "here"}, {"where": "here"}, {"name": "garten", "where": ["here"]})]
ok(set(body) == {400} and everything() == whole, "deleting must name the Mate once more and say where it lies: anything else is refused (400) and deletes nothing")
tried = []
for name in ("..", "../outside", "/etc", "garten/..", "_household", "_archive", "", None, "garten/../post", ".", "Garten"):
    for call in (lambda n=name: AWAY.retire(n, beasts), lambda n=name: AWAY.restore(n, beasts), lambda n=name: AWAY.delete(n, "here", beasts), lambda n=name: AWAY.delete(n, "archive", beasts)):
        try:
            call()
            tried.append("done")
        except AWAY.Refused as e:
            tried.append(e.code)
ok(set(tried) == {"name"} and everything() == whole, "the box's own code beneath the server refuses each such name too, before it touches a folder")
ok(post("garten", "delete", {"name": "garten", "where": "archive"})[0] == 404 and post("nobody", "retire")[0] == 404 and post("box", "delete", {"name": "box", "where": "here"})[0] == 404
   and everything() == whole, "a Mate that is not where the request looks for it, and a name the box does not know, are not found")
code, _, err = run("den-spawn", AWAY.ARCHIVE, "opencode", "x")
ok(code == 2 and not (archive / "AGENTS.md").exists(), "no Mate can be named like the archive")
renamed = scratch / "renamed"
shutil.copytree(app, renamed, symlinks=True)
(renamed / "bin" / "den-away").write_text((app / "bin" / "den-away").read_text().replace('ARCHIVE = "_archive"', 'ARCHIVE = "attic"').replace('RECORD = "_removed.txt"', 'RECORD = "removed"'))
got = [run(renamed / "bin" / "den-spawn", n, "opencode", "x", DEN_APP=str(renamed), PATH=str(renamed / "bin") + ":" + os.environ["PATH"]) for n in ("attic", "removed")]
ok([c for c, _, _ in got] == [2, 2] and "box's own" in got[0][2] and not (beasts / "attic").exists() and not (beasts / "removed").exists(),
   "with the archive and the record renamed to plain words in den-away's two lines, den-spawn refuses those words")

# ---------- 7. a run that is going ----------
print("\n7. a run that is going")


def working(name, script):
    """Start a run of this Mate as the loop does, with a pretend program: a shell that starts a second program."""
    den.harness_cmd = lambda *a, **k: ["bash", "-c", script]
    den.run_begin(name)
    t = threading.Thread(target=den.tick, args=(name, den.beast_conf(beasts / name)["harness"], beasts / name), daemon=True)
    t.start()
    pid = beasts / name / "kid.pid"
    for _ in range(200):
        if name in den.PROCS and pid.exists() and pid.read_text().strip():
            break
        time.sleep(0.05)
    started.extend([den.PROCS[name].pid, int(pid.read_text())])
    return t, den.PROCS[name].pid, int(pid.read_text())


real_cmd = den.harness_cmd
garten = beasts / "garten"
ask("POST", "/api/agents/garten/message", {"text": "Was wächst im Januar?"})
opened = den.open_messages(garten)
t, top, kid = working("garten", "sleep 300 & echo $! > kid.pid; wait")
ok(alive(top) and alive(kid) and den.RUNS["garten"]["running"] and [a["busy"] for a in den.agents() if a["name"] == "garten"] == [True], "a Mate works: its program runs, and a program that one started")
t0 = time.time()
code, j = post("garten", "retire")
took = time.time() - t0
t.join(5)
ok((code, j) == (200, {"ok": True}) and took < den.END_TERM and not t.is_alive(), f"retiring it ends the run first and then answers with ok ({took:.1f} s)")
ok(not alive(top) and not alive(kid), "both programs were told to end and are gone")
ok(not garten.exists() and (archive / "garten" / "AGENTS.md").is_file() and "garten" not in den.RUNS and "garten" not in den.PROCS and "garten" not in den.ENDING and not den.MOVING,
   "the folder moved only after that, whole, and the box holds nothing of the run any more")
ok(den.open_messages(archive / "garten") == opened and not list((archive / "garten" / "talk" / "outbox").glob("*.md")),
   "its message is still open: no words about a failed run were written as its answer")
ok(post("garten", "restore")[0] == 200 and den.open_messages(garten) == opened, "brought back, it has the open message again and its loop will take it up")
# the button beside the running answer (ticket 37)
(garten / "kid.pid").unlink(missing_ok=True)
t, top, kid = working("garten", "sleep 300 & echo $! > kid.pid; wait")
t0 = time.time()
code, j = post("garten", "halt")
took = time.time() - t0
t.join(5)
said = [(garten / "talk" / "outbox" / m).read_text() for m in opened]
ok((code, j) == (200, {"ok": True, "was": True}) and took < den.END_TERM and not alive(top) and not alive(kid) and not t.is_alive(), f"the person stops a run: both programs are gone before the box answers ({took:.1f} s)")
ok(garten.exists() and den.beast_conf(garten)["loop"] and not den.open_messages(garten) and said == [den.halt_text(den.settings().get("language"))] * len(opened),
   f"its message is answered with the one line of the box, so it does not begin again; the Mate stays, and it is not paused ({said})")
ok("garten" not in den.ENDING and "garten" not in den.HALTED and "garten" not in den.PROCS and den.RUNS["garten"]["running"] is False and den.RUNS["garten"]["last"]["ok"] is None, "nothing of the stop stays behind, and it is no failure")
before = tree(garten)
ok(post("garten", "halt") == (200, {"ok": True, "was": False}) and tree(garten) == before and post("nobody", "halt")[0] == 404, "where no run is going nothing is stopped and nothing is written; a Mate that is not there is not found")
# seen with real runs on 2026-12-26: the person writes while the Mate still tidies up after its last answer, sees it work on the new message, and stops it
(garten / "kid.pid").unlink(missing_ok=True)
ask("POST", "/api/agents/garten/message", {"text": "Und im Februar?"})
first = den.open_messages(garten)
t, top, kid = working("garten", "sleep 300 & echo $! > kid.pid; wait")
(garten / "talk" / "outbox" / first[0]).write_text("Schneeglöckchen.\n")
ask("POST", "/api/agents/garten/message", {"text": "Schreib mir ein langes Buch darüber."})
late = [m for m in den.open_messages(garten) if m not in first]
(garten / "talk" / "inbox" / "20991231T235959Z-aaaa.md").write_text("From: nutrition\n\nWas ist reif?\n")
code, j = post("garten", "halt")
t.join(5)
box = garten / "talk" / "outbox"
ok(j == {"ok": True, "was": True} and len(late) == 1 and (box / late[0]).read_text() == den.halt_text(den.settings().get("language")), "what the person wrote after the run had begun is stopped with it")
ok((box / first[0]).read_text() == "Schneeglöckchen.\n", "an answer that is there already stays as it is")
ok(den.open_messages(garten) == ["20991231T235959Z-aaaa.md"], "another Mate's question that came meanwhile is not answered by the stop: the next run takes it up")
(garten / "talk" / "inbox" / "20991231T235959Z-aaaa.md").unlink()
# the same, and the run ends by itself in the moment the person presses: nothing is left to end, and what they stopped must not begin
(garten / "kid.pid").unlink(missing_ok=True)
ask("POST", "/api/agents/garten/message", {"text": "Und im März?"})
first = den.open_messages(garten)
t, top, kid = working("garten", "sleep 2 & echo $! > kid.pid; wait")
(box / first[0]).write_text("Krokusse.\n")
ask("POST", "/api/agents/garten/message", {"text": "Schreib mir noch ein Buch."})
late = den.open_messages(garten)
den.HALTED["garten"] = list(late)   # as halt notes it, and the run is over before end_run looks
t.join(10)
ok(not t.is_alive() and len(late) == 1 and (box / late[0]).read_text() == den.halt_text(den.settings().get("language")) and (box / first[0]).read_text() == "Krokusse.\n" and not den.HALTED and not den.RUNS["garten"]["running"],
   "a run that ends by itself as the person stops it: what they wrote last is stopped all the same")
den.RUNS["garten"] = {"running": True, "last": None, "now": {"t0": 1.0, "steps": []}}
def next_run():
    time.sleep(.2); den.RUNS["garten"] = {"running": True, "last": None, "now": {"t0": 2.0, "steps": []}}
threading.Thread(target=next_run).start()
ok(den.end_run("garten", 3) and den.RUNS["garten"]["now"]["t0"] == 2.0, "ending a run leaves the one alone that begins after it")
den.RUNS["garten"] = {"running": False, "last": None}; den.ENDING.discard("garten")
ask("POST", "/api/agents/garten/message", {"text": "Und im April?"})
late = den.open_messages(garten)
(garten / "talk" / "inbox" / "20991231T235959Z-bbbb.md").write_text("From: nutrition\n\nWas ist reif?\n")
code, j = post("garten", "halt")
ok(j == {"ok": True, "was": True} and (box / late[0]).read_text() == den.halt_text(den.settings().get("language")) and den.open_messages(garten) == ["20991231T235959Z-bbbb.md"],
   "pressed between two runs: the person's message that waits for the next one is stopped, another Mate's is not")
(garten / "talk" / "inbox" / "20991231T235959Z-bbbb.md").unlink()
ok(len({den.halt_text(x) for x in ("Deutsch", "Français", "Italiano", "English", "Español", None)}) == 5 and den.halt_text("Nederlands") == den.halt_text("English"), "the line is there in the five languages, and in English for any other")
kept = den.read_pass, den.run_program, den.ASKED.copy()
asked, begun = [], time.time()
den.read_pass = lambda h, links: ({}, {}, begun + 60)   # a pass with a minute left that the program does not renew: the run would wait for its end
den.run_program = lambda *a, **k: asked.append(getattr(den.RUNNER, "mate", None)) or ("", "", 0)
got = []


def waits_for_a_pass():
    den.RUNNER.mate = "garten"
    try:
        got.append(den.fresh_pass("vibe", False))
    except den.NotKept as e:
        got.append(str(e))


t = threading.Thread(target=waits_for_a_pass, daemon=True)
t.start()
time.sleep(0.5)
den.ENDING.add("garten")
t.join(5)
den.ENDING.discard("garten")
den.read_pass, den.run_program = kept[:2]
den.ASKED.clear(); den.ASKED.update(kept[2])
ok(got == ["stopped"] and asked == [None], f"a run that still waits for its sign-in can be stopped too, and the program that renews the sign-in is not the one that is ended ({got}, {asked})")
ask("POST", "/api/agents/garten/message", {"text": "Was wächst im Februar?"})
(garten / "kid.pid").unlink(missing_ok=True)
t, top, kid = working("garten", "trap '' TERM; (trap '' TERM; sleep 300) & echo $! > kid.pid; wait; sleep 300")
den.END_TERM, was_term = 1, den.END_TERM
t0 = time.time()
code, j = post("garten", "delete", {"name": "garten", "where": "here"})
took = time.time() - t0
t.join(5)
den.END_TERM = was_term
ok((code, j) == (200, {"ok": True}) and not alive(top) and not alive(kid) and not garten.exists() and not archive.exists(),
   f"programs that do not end when told are stopped after the time they get, and the Mate is deleted ({took:.1f} s)")
den.harness_cmd = real_cmd
run("den-spawn", "garten", "opencode", "Plans the garden.")
before = tree(garten)
den.RUNS["garten"] = {"running": True, "last": None, "now": None}   # a run the box cannot end: its thread never finishes
den.END_WAIT, was_wait = 0.4, den.END_WAIT
got = [post("garten", "retire"), post("garten", "delete", {"name": "garten", "where": "here"})]
den.END_WAIT = was_wait
ok([c for c, _ in got] == [503, 503] and all(j.get("code") == "running" for _, j in got) and tree(garten) == before and not den.MOVING and not archive.exists(),
   "a run that does not end in time: the request is refused in plain words and the Mate stays as it is")
den.RUNS.pop("garten")
den.ENDING.discard("garten")

# ---------- 8. the move fails ----------
print("\n8. the move fails")
real_rename = AWAY.os.rename


def no_rename(a, b):
    raise OSError(errno.EXDEV, "Invalid cross-device link")


AWAY.os.rename = no_rename
got = [post("garten", "retire"), post("garten", "delete", {"name": "garten", "where": "here"})]
AWAY.os.rename = real_rename
ok([c for c, _ in got] == [500, 500] and all(j.get("code") == "move" for _, j in got) and tree(garten) == before and "garten" in names(),
   f"when the folder cannot be moved, the request fails in plain words and the Mate is whole where it was ({got[0][1].get('error')})")
ok(not record.exists() and not den.MOVING and not list(archive.glob("*")) and den.costs()["today_usd"] == spent, "and nothing else was changed: no line in the record, nothing in the archive")
ok(post("garten", "retire")[0] == 200, "the next try, with the disk as it should be, goes through")
AWAY.os.rename = no_rename
got = [post("garten", "restore"), post("garten", "delete", {"name": "garten", "where": "archive"})]
AWAY.os.rename = real_rename
ok([c for c, _ in got] == [500, 500] and tree(archive / "garten") == before and AWAY.read_record(beasts)["garten"][0] == "retired" and resting() == ["garten"],
   "the same from the archive: it stays retired, whole, and the record says retired as before")
(beasts / "garten").mkdir()
(beasts / "garten" / "something").write_text("in the way")
code, j = post("garten", "restore")
ok((code, j.get("code")) == (409, "taken") and tree(archive / "garten") == before and (beasts / "garten" / "something").read_text() == "in the way",
   "a folder of its name in the way: it is not brought back over it, and nothing is overwritten")
shutil.rmtree(beasts / "garten")
ok(post("garten", "restore")[0] == 200 and tree(garten) == before, "with the way free it comes back, whole")

# ---------- 9. two requests at once ----------
print("\n9. two requests at once")
hold, entered = threading.Event(), threading.Event()
real_retire = AWAY.retire


def slow_retire(name, root=None):
    entered.set()
    hold.wait(10)
    return real_retire(name, root)


AWAY.retire = slow_retire
first = []
t = threading.Thread(target=lambda: first.append(post("garten", "retire")), daemon=True)
t.start()
entered.wait(5)
inbox = sorted((garten / "talk" / "inbox").glob("*.md"))
second = [post("garten", "retire"), post("garten", "delete", {"name": "garten", "where": "here"}), post("garten", "restore")]
written = [ask("POST", "/api/agents/garten/message", {"text": "noch schnell"}), post("garten", "stop"), post("garten", "harness", {"harness": "claude"})]
ok([c for c, _ in second] == [409] * 3 and all(j.get("code") == "busy" for _, j in second), f"while a request for a Mate is under way, a second one for it is told so and does nothing ({second[0][1].get('error')})")
ok([c for c, _ in written] == [409] * 3 and all(j.get("away") == "moving" for _, j in written) and sorted((garten / "talk" / "inbox").glob("*.md")) == inbox
   and den.beast_conf(garten)["harness"] == "opencode" and den.beast_conf(garten)["loop"] is True, "and nothing is written into its folder meanwhile: no message, no setting")
ok([a.get("moving") for a in state()["agents"] if a["name"] == "garten"] == ["retire"], "the box tells the page that the request is under way")
hold.set()
t.join(10)
AWAY.retire = real_retire
ok(first == [(200, {"ok": True})] and not garten.exists() and (archive / "garten" / "AGENTS.md").is_file() and not den.MOVING, "the first one goes through, once")
post("garten", "restore")
before = tree(garten, git=False)
answers = []
many = [threading.Thread(target=lambda: answers.append(post("garten", "retire")), daemon=True) for _ in range(12)]
for t in many:
    t.start()
for t in many:
    t.join(20)
done = [j for c, j in answers if c == 200 and not j.get("already")]
ok(len(answers) == 12 and len(done) == 1 and all((c == 409 and j.get("code") == "busy") or (c == 200 and j.get("ok")) for c, j in answers)
   and tree(archive / "garten", git=False) == before and not garten.exists() and not den.MOVING,
   f"twelve requests to retire one Mate in the same moment: one does it, the others are told busy or done ({sorted(c for c, _ in answers)})")
answers = []
many = [threading.Thread(target=lambda op=op: answers.append((op, *post("garten", op, {"name": "garten", "where": "archive"}))), daemon=True) for op in ["restore", "delete"] * 4]
for t in many:
    t.start()
for t in many:
    t.join(20)
here, away = den.agent_dir("garten") is not None, (archive / "garten").exists()
ok(len(answers) == 8 and not (here and away) and all(c in (200, 404, 409) for _, c, _ in answers) and not den.MOVING and not list(archive.glob(AWAY.TRASH + "*") if archive.exists() else [])
   and (tree(garten, git=False) == before if here else not garten.exists()),
   f"bring back and delete at the same moment: the Mate is whole here or gone, never both and never half ({'here' if here else 'gone'})")
if not here:
    run("den-spawn", "garten", "opencode", "Plans the garden.")

# ---------- 10. a Mate is deleted for good ----------
print("\n10. a Mate is deleted for good")
post_dir, postman = beasts / "post", beasts / "postman"
for name in ("post", "postman"):
    den.write_file(den.session_file(name), json.dumps({"id": "ses-" + name, "harness": "claude"}))
    den.KNOW.note_seen(name, ["- 2026-12-20: Der Hund heißt Bello."])
    for stamp in ("20261220T101010-ab12", "20261221T111111-cd34"):
        (conf / "runs" / f"{name}-{stamp}").mkdir(parents=True)
        (conf / "runs" / f"{name}-{stamp}" / "stdout.txt").write_text("what the program printed, with the Mate's words")
    den.add_cost(name, "claude", 0.5, 20, True, paid=True)
    den.RUNS[name] = {"running": False, "last": {"ok": True, "at": "2026-12-25T10:00:00+00:00"}}
    kept_by_claude = home / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(beasts / name))
    kept_by_claude.mkdir(parents=True)
    (kept_by_claude / "ses.jsonl").write_text("the whole conversation")
(conf / "runs" / "test-claude-20261220T101010-ab12").mkdir()
(conf / "delivered.txt").write_text("post/20261220T101010Z-aa11\npostman/20261220T101010Z-bb22\ngarten/20261220T101010Z-cc33\npost/20261221T101010Z-dd44\n")
run("den-know", "Die Post kommt um zehn.", cwd=post_dir, DEN_AGENT="post")
(post_dir / "work" / "2026-12-22_brief").mkdir(parents=True)
(post_dir / "work" / "2026-12-22_brief" / "brief.md").write_text("Sehr geehrte Frau Müller")
os.symlink(outside, post_dir / "work" / "elsewhere")                    # a link in its folder to a folder outside
os.symlink(outside / "keep.txt", post_dir / "work" / "elsewhere.txt")   # and one to a file outside
os.symlink("../../postman", post_dir / "work" / "neighbour")            # and one to another Mate
(post_dir / "work" / "locked").mkdir()
(post_dir / "work" / "locked" / "note.md").write_text("in a folder that may not be written")
os.chmod(post_dir / "work" / "locked", 0o500)
(post_dir / "work" / "sealed" / "inner").mkdir(parents=True)   # folders that may not even be opened, one in the other
(post_dir / "work" / "sealed" / "inner" / "note.md").write_text("in a folder that may not be opened")
os.chmod(post_dir / "work" / "sealed" / "inner", 0)
os.chmod(post_dir / "work" / "sealed", 0)
spent, others = den.costs()["today_usd"], (tree(postman), tree(outside), tree(beasts / "concierge"))
code, j = post("post", "delete", {"name": "post", "where": "here"})
ok((code, j) == (200, {"ok": True}), f"the page's request to delete it, naming it once more, is answered with ok ({code} {j})")
ok(not post_dir.exists() and not archive.exists() and "post" not in names() and "post" not in resting(),
   "its folder is gone, with the folders in it that could not be written or opened; nothing of it is left in an archive")
ok((tree(postman), tree(outside), tree(beasts / "concierge")) == others, "what its links pointed to is untouched: the folder and the file outside, and the other Mate")
ok(not den.session_file("post").exists() and den.KNOW.seen("post") is None and not list((conf / "runs").glob("post-*")) and "post" not in den.RUNS
   and not (home / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(post_dir))).exists()
   and (conf / "delivered.txt").read_text().split() == ["postman/20261220T101010Z-bb22", "garten/20261220T101010Z-cc33"],
   "what the box keeps about it outside its folder is gone: its conversation's record, what it has of the shared file, its runs, its delivered answers, Claude Code's conversations")
ok(den.session_file("postman").exists() and den.KNOW.seen("postman") and len(list((conf / "runs").glob("postman-*"))) == 2 and (conf / "runs" / "test-claude-20261220T101010-ab12").is_dir()
   and "postman" in den.RUNS and (home / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(postman)) / "ses.jsonl").is_file(),
   "a Mate whose name begins the same keeps all of its own")
ok(den.costs()["today_usd"] == spent and any("Die Post kommt um zehn." in e["text"] and e["who"] == "post" for e in den.KNOW.entries(beasts)),
   "on purpose these stay: the money it spent today counts as before, and what it noted for all Mates is still known")
ok(AWAY.read_record(beasts).get("post", ("",))[0] == "deleted" and run("den-away", "post")[:2] == (0, "deleted"), "the record names it as deleted")
code_m, j_m = ask("POST", "/api/agents/post/message", {"text": "Bist du da?"})
code, out, err = run("den-send", "post", "Hallo", cwd=beasts / "garten", DEN_AGENT="garten")
ok((code_m, j_m.get("away")) == (404, "deleted") and code == 2 and "deleted" in err and not post_dir.exists(), f"a message to it, from the page or from a Mate, is answered plainly and written nowhere ({err[:60]}...)")
ok(post("post", "delete", {"name": "post", "where": "here"}) == (200, {"ok": True, "already": True}) and post("post", "retire")[0] == 404 and post("post", "restore")[0] == 404,
   "deleting it once more says that it is done; it can be neither retired nor brought back")
code, out, err = run("den-spawn", "post", "vibe", "Sorts the letters.")
ok(code == 0 and den.agent_dir("post") and "post" not in AWAY.read_record(beasts) and not record.exists() and den.load_session("post") is None and not list((post_dir / "work").glob("*/brief.md")),
   "a new Mate takes the name of the deleted one: it begins with nothing of the old one, and the record no longer names it")
os.symlink(postman, beasts / "linked")   # a Mate's folder that is itself a link to another place
got = [post("linked", "retire"), post("linked", "delete", {"name": "linked", "where": "here"})]
ok([(c, j.get("code")) for c, j in got] == [(409, "link")] * 2 and (beasts / "linked").is_symlink() and tree(postman) == others[0], "a Mate's folder that is a link is neither moved nor deleted, and what it points to is untouched")
os.unlink(beasts / "linked")
post("postman", "retire")
before = tree(beasts / "concierge")
code, j = post("postman", "delete", {"name": "postman", "where": "archive"})
ok((code, j) == (200, {"ok": True}) and not archive.exists() and not den.session_file("postman").exists() and AWAY.read_record(beasts)["postman"][0] == "deleted" and resting() == [],
   "a retired Mate is deleted from the list of the retired: its folder in the archive and what the box kept about it are gone, the empty archive too")
archive.mkdir()
(archive / (AWAY.TRASH + "old-1a2b3c") / "work").mkdir(parents=True)
(archive / (AWAY.TRASH + "old-1a2b3c") / "work" / "rest.md").write_text("left by a deletion that was cut off")
ok(resting() == [] and box_start()[0] == 0 and not archive.exists(), "what a deletion left behind that was cut off is no Mate, and the box's start removes it")

# ---------- 11. the planner, deleted and made fresh ----------
print("\n11. the planner, deleted and made fresh")
(nutrition / "guidance" / "household.md").write_text("Mia isst keinen Fisch. Ben mag keine Pilze.\n")
ok(post("nutrition", "delete", {"name": "nutrition", "where": "here"}) == (200, {"ok": True}) and not nutrition.exists(), "the person deletes the planner")
code, out, err = box_start()
ok(code == 0 and not nutrition.exists() and names() == ["concierge", "garten", "musik", "post"], "the box's start does not make the deleted planner anew")
ok(run("den-upgrade-beasts")[0] == 0 and not nutrition.exists() and box_start()[0] == 0 and not nutrition.exists(), "nor does den-upgrade-beasts, nor a second start")
code, out, err = run("den-spawn", "--shipped", cwd=beasts / "concierge", DEN_AGENT="concierge")
ok(code == 0 and out.startswith("nutrition: You plan a household's meals"), "den-spawn --shipped tells the concierge that the box brings a planner that is not here now, with its job")
skill = (beasts / "concierge" / ".agents" / "skills" / "spawn" / "SKILL.md").read_text()
ok("den-spawn --shipped" in skill and "retired" in skill and "den-spawn <name> <program>" in skill, "the concierge's skill has it look there before it makes a Mate, and says what to do about a retired one")
code, out, err = run("den-spawn", "nutrition", "opencode", "You plan a household's meals for the week together with the person.", cwd=beasts / "concierge", DEN_AGENT="concierge")
ok(code == 0 and (nutrition / "tools" / "portions.py").is_file() and (nutrition / "ref" / "catalog.csv").is_file() and "Harness: opencode" in (nutrition / "ROLE.md").read_text()
   and "Ben mag keine Pilze" not in (nutrition / "guidance" / "household.md").read_text() if (nutrition / "guidance" / "household.md").exists() else code == 0,
   "made under its name it is the box's planner, fresh: its role, its tools and its catalog, and nothing of the deleted one")
ok(not record.exists() or "nutrition" not in AWAY.read_record(beasts), "and the record no longer names the planner")
post("nutrition", "retire")
ok(box_start()[0] == 0 and resting() == ["nutrition"] and not nutrition.exists(), "the fresh one can be retired like any other, and stays so at the next start")
post("nutrition", "restore")

# ---------- 12. an answer for a Mate that is away ----------
print("\n12. an answer for a Mate that is away")
musik = beasts / "musik"
code, out, err = run("den-send", "garten", "Welche Blumen passen zu einem Ständchen?", cwd=musik, DEN_AGENT="musik")
question = sorted((garten / "talk" / "inbox").glob("*.md"))[-1]
ok(code == 0 and den.message_head(question).get("from") == "musik", "a Mate asks another one")
post("musik", "retire")
(garten / "talk" / "outbox").mkdir(parents=True, exist_ok=True)
(garten / "talk" / "outbox" / question.name).write_text("Rosen.\n")
inbox = tree(archive / "musik")
den.deliver_answers()
den.deliver_answers()
ok(tree(archive / "musik") == inbox and not musik.exists() and f"garten/{question.stem}" not in (conf / "delivered.txt").read_text().split(),
   "the asker was retired meanwhile: the answer is written nowhere, not into the archive either, and waits")
post("musik", "restore")
den.deliver_answers()
den.deliver_answers()
got = [p for p in (musik / "talk" / "inbox").glob("*.md") if den.message_head(p).get("re") == question.stem]
ok(len(got) == 1 and "Rosen." in got[0].read_text() and f"garten/{question.stem}" in (conf / "delivered.txt").read_text().split(), "brought back, it gets the answer, once")
run("den-send", "garten", "Und für den Winter?", cwd=musik, DEN_AGENT="musik")
question = sorted((garten / "talk" / "inbox").glob("*.md"))[-1]
post("musik", "delete", {"name": "musik", "where": "here"})
(garten / "talk" / "outbox" / question.name).write_text("Christrosen.\n")
den.deliver_answers()
ok(not musik.exists() and not archive.exists() and f"garten/{question.stem}" in (conf / "delivered.txt").read_text().split(), "an asker that was deleted gets none, and no folder is made under its name")

# ---------- 13. a retired Mate with a model of its own ----------
print("\n13. the box's settings and the retired")
for name in ("garten", "post"):
    den.write_file(den.session_file(name), json.dumps({"id": "ses-" + name, "harness": "opencode"}))
den.set_harness(beasts / "post", "opencode")
den.write_file(den.session_file("post"), json.dumps({"id": "ses-post", "harness": "opencode"}))
ok(den.set_model(garten, "openai/gpt-5.5"), "a Mate gets a model of its own")
den.write_file(den.session_file("garten"), json.dumps({"id": "ses-garten", "harness": "opencode"}))
post("garten", "retire")
post("post", "retire")
den.save_settings({"opencode_model": "opencode/mimo-v2.6-flash-free"})
ok(den.session_file("garten").exists() and not den.session_file("post").exists(),
   "the service gets another model while both rest: the one with a model of its own keeps its conversation, the one that follows the service starts fresh when it is back")
post("garten", "restore")
post("post", "restore")
ok(den.beast_conf(garten).get("model") == "openai/gpt-5.5" and not archive.exists() and not den.MOVING and not den.ENDING
   and {n: s for n, (s, _) in AWAY.read_record(beasts).items()} == {"postman": "deleted", "musik": "deleted"},
   "both are back, the model with them; no archive and nothing under way is left, and the record names the two Mates that were deleted and not made anew")

print(f"\nchecks: {checks[0]}  problems: {len(bad)}")
sys.exit(1 if bad else 0)
