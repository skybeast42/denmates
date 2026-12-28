# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try ticket 25 without a box, a real AI program or a port: skills and what a Mate learns.

What is tried: the one list of the skills of the box (the template's folders, the command, the server's state,
the template's own text); what the page reads of a Mate's skills and fields, for a scratch Mate with skills of
the box, of its own and shared ones, with a broken and a huge SKILL.md, names that are none, and links out of
the folder (nothing behind a link is read, shown or copied); the shared folder: its name refused for a Mate by
den-spawn, what a Mate shares and what is refused, many Mates sharing at the same moment, two that share under
one name, the folder's history; that the shared folder is no Mate for the server, den-team, den-upgrade-beasts
and den-away; what a fresh start and a continued conversation are handed of a Mate's own and the shared skills,
on a program where the box hands files and on one where the Mate runs the command; one Mate learning from
another (a copy with its line of origin, nothing changed in the other, never person.md or talk/, a retired, a
deleted and an unknown Mate refused); retiring and deleting a Mate, which leave what it shared; the person
taking a shared thing back on the page (the door's rules, names that are none, the Mate's own untouched);
Claude Code's link to the skills folder. Row 9, web search for Mates on OpenCode: the default from the one
constant, OpenCode's settings file written, changed and left alone (a missing file, a file with other keys, a
broken file), off surviving a start, the service stopped only while no Mate on OpenCode works, what the command
tells a Mate; and a run of OpenCode judged right when a form it could not answer was cancelled.

usage: python3 tests/check_skills.py <apps/den folder> <empty scratch folder>
The box's parts (bin, template, beasts) are copied into the scratch folder, and the home of the pretend box's user
lies there too: OpenCode's settings file of this computer is never touched. Nothing in the repository or in a
running box is touched. The requests go straight into the server's handler through a pretend connection.
Required at the end of the last line: "problems: 0"
"""
import datetime, hashlib, inspect, io, json, os, re, shutil, subprocess, sys, threading, time
from pathlib import Path

src, scratch = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
if scratch.exists() and any(scratch.iterdir()):
    sys.exit("the scratch folder must be empty")
app, beasts, conf, home, outside = scratch / "app", scratch / "beasts", scratch / "conf", scratch / "home", scratch / "outside"
for d in (app, beasts, conf, home, outside):
    d.mkdir(parents=True)
for part in ("bin", "template", "beasts"):
    shutil.copytree(src / part, app / part, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
os.environ.update(DEN_CONF=str(conf), DEN_BEASTS=str(beasts), DEN_APP=str(app), HOME=str(home), TZ="UTC",
                  GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1")
os.environ["PATH"] = str(app / "bin") + ":" + os.environ["PATH"]
for k in ("DEN_OPENCODE_MODEL", "DEN_CLAUDE_MODEL", "DEN_VIBE_MODEL", "DEN_PASSWORD", "DEN_LANGUAGE", "DEN_AGENT", "XDG_CONFIG_HOME"):
    os.environ.pop(k, None)
time.tzset()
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
    """The check itself broke: say so as a failure and still end with the closing line."""
    import traceback
    traceback.print_exception(kind, e, tb)
    print(f"FAIL the check stopped here: {kind.__name__}: {e}")
    print(f"\nchecks: {checks[0]}  problems: {len(bad) + 1}", flush=True)
    os._exit(1)


sys.excepthook = stopped
S, AWAY, KNOW = den.SKILLS, den.AWAY, den.KNOW
OC = S.opencode_config(den.HOME)
if den.HOME != home or scratch not in OC.parents:   # before anything is written: never this computer's own file
    sys.exit(f"the pretend box's home is not in the scratch folder ({den.HOME}): nothing was tried")
den.installed = lambda h: False          # no program of this computer is asked anything
den.opencode_models = lambda refresh=True: ["opencode/deepseek-v4.1-flash-free", "opencode/mimo-v2.6-flash-free", "openai/gpt-5.5"]
den.model_window = lambda m, fetch=True: None
den.log = lambda *a: den.LOG.append(" ".join(str(x) for x in a))   # kept for the report, not printed here
J = {"Content-Type": "application/json", "X-Den": "1"}
day = datetime.date.today().isoformat()
shared = beasts / S.FOLDER


def run(*cmd, cwd=None, **env):
    """A command of the box, as the box's start or a Mate runs it: (exit code, stdout, stderr)."""
    p = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, env=dict(os.environ, **env), stdin=subprocess.DEVNULL)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def mate(name, *args):
    """The command den-skills as the Mate of this name runs it, in its own folder."""
    return run("den-skills", *args, cwd=beasts / name, DEN_AGENT=name)


def tree(d, git=False):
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
    head = {"Host": "localhost:7300", **(J if method == "POST" and head is None else {}), **(head or {})}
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


def skill(d, name, description, steps="1. Do the first thing.\n2. Do the second thing.\n", head=None):
    """Lay a skill into a folder of skills: SKILL.md with its name and description between two lines ---."""
    (d / name).mkdir(parents=True, exist_ok=True)
    top = head if head is not None else f"---\nname: {name}\ndescription: {description}\n---\n"
    (d / name / "SKILL.md").write_text(top + steps)
    return d / name


def field(d, name, asked, notes="- Ivy survives frost [1]\n", sources=True):
    (d / name).mkdir(parents=True, exist_ok=True)
    if asked is not None:
        (d / name / "README.md").write_text(asked)
    if notes is not None:
        (d / name / "notes.md").write_text(notes)
    if sources:
        (d / name / "sources").mkdir(exist_ok=True)
        (d / name / "sources" / "1_office.txt").write_text("what the office wrote\n")
        (d / name / "sources.md").write_text("1 | the office's page | https://example.org/frost | read 2026-12-25\n")
    return d / name


class Program:
    """What a pretend `claude -p` prints."""
    def __init__(self, session="s1"):
        self.stdout = json.dumps({"result": "done", "total_cost_usd": 0.1, "is_error": False, "session_id": session,
                                  "usage": {"input_tokens": 100, "output_tokens": 10}, "num_turns": 1})
        self.stderr, self.returncode = "", 0


def no_program(cmd, *a, **k):
    raise AssertionError("this check would have started a real program: " + " ".join(cmd[:2]))


den.run_program = no_program   # every run of this check is a pretend one
calls, sent = [], []   # the commands of the last pretend run; the messages this check wrote, the newest last


class Call(list):
    """A program the box started: its command line, and as `task` what it got on its standard input."""
    def __init__(self, cmd, task):
        super().__init__(cmd)
        self.task = task


def one_run(name, harness, text, during=None, out=None, code=0):
    """One run of a Mate with a new message, on a pretend program: the task it was handed. `during`: what the
    pretend program does in the Mate's folder while it runs; `out`: what it prints (else a Claude Code result)."""
    d = beasts / name
    sent.append(den.post_message(d, text) + ".md")   # by its name: two messages of one second are in no order

    def program(cmd, cwd, env, timeout, on_line=None, task=""):
        calls.append(Call(cmd, task))
        if during:
            during(cwd, env)
        return (out, "", code) if out is not None else (Program(session=f"s-{name}").stdout, "", 0)
    den.run_program = program
    calls.clear()
    den.tick(name, harness, d)
    den.run_program = no_program
    return calls[0].task if calls else ""


for name, harness in (("cook", "opencode"), ("planner", "claude"), ("writer", "vibe"), ("garden", "opencode"), ("reader", "claude")):
    code, _, err = run("den-spawn", name, harness, f"Helps with {name}.")
    if code:
        sys.exit(f"den-spawn {name}: {err}")
cook, planner, writer, garden, reader = (beasts / n for n in ("cook", "planner", "writer", "garden", "reader"))
SK = ".agents/skills"
HEAD = f"===== {den.SKILLS_CMD}: your own skills, and what all Mates share ====="

# ---------- the one list of the skills of the box ----------
print("\nthe skills of the box: one list")
in_template = sorted(p.parent.name for p in (app / "template" / SK).glob("*/SKILL.md"))
box = S.box(app)
ok(sorted(box) == in_template and len(box) == 12 and box[:9] == ["page", "server", "pdf", "picture", "ground", "research", "skill", "routine", "learn-from"] and box[9:] == ["resume", "tick", "wrap"],
   f"the command's list is the template's folders, what a Mate makes and learns first: {', '.join(box)}")
code, st = ask("GET", "/api/state")
ok(code == 200 and st["skills"]["box"] == box and st["skills"]["shared"] == [S.FOLDER] == ["_shared"] and st["skills"]["stamp"] == "",
   "the server's state names the same list for the page, the shared folder, and an empty mark while nothing is shared")
heads = {n: S.skill_head((app / "template" / SK / n / "SKILL.md").read_bytes()) for n in box}
texts = {n: (app / "template" / SK / n / "SKILL.md").read_text() for n in box}
ok(all(h and h[0] == n and len(h[1]) > 40 and " Use when " in h[1] for n, h in heads.items()),
   "every skill of the box names itself as its folder is named and says in one line what it is for and when it is used")
ok(all(re.search(r"(?m)^1\. ", t) and len(re.sub(r"(?ms)^```python$.*?^```$", "", t).encode()) < 4300 and not re.search(r"[–—]", t) for t in texts.values()),
   "each is a list of numbered steps of at most 4.3 kB beside an example to copy, without a long dash: " + ", ".join(f"{n} {len(t.encode())}" for n, t in texts.items()))
agents_md = (app / "template" / "AGENTS.md").read_text()
closing = re.search(r"This file and the skills ([^.]*?) belong to the box", agents_md.replace("\n", " "))
ok(bool(closing) and sorted(re.findall(r"[a-z][a-z-]+", closing.group(1).replace(" and ", ", "))) == in_template,
   "the template's rules name the same skills as the box's own: " + (closing.group(1) if closing else "not found"))
ok(all(f"`{SK}/{n}/SKILL.md` |" in agents_md for n in box[:6]) and all(f"{SK}/{n}/SKILL.md" in agents_md for n in box[6:]) and "`den-skills`" in agents_md
   and "den-skills share skill <name>" in agents_md and "den-skills unshare field <name>" in agents_md and f"`../{S.FOLDER}/`" in agents_md,
   "the rules route to each of them by its file, and say in a few lines how a Mate sees its own and the shared skills, shares one and takes one back")
ok("den-know; den-skills" in texts["tick"].split("\n2. ")[0] and "den-skills" in texts["resume"] and "research/SKILL.md" in texts["ground"] and "den-skills web" in texts["research"]
   and "den-skills name" in texts["skill"] and "den-skills from <mate>" in texts["learn-from"],
   "the skill tick has a Mate print the list in its first step, ground sends to research for its sources, and the three new skills name the command's steps")
skill(app / "template" / SK, "extra", "A skill the box gets with a later version. Use when the box says so.")
ok(S.box(app) == box + ["extra"] and ask("GET", "/api/state")[1]["skills"]["box"] == box + ["extra"], "a skill added to the template is in the list at the next look")
shutil.rmtree(app / "template" / SK / "extra")
ok(S.box(app) == box, "(and gone from it when it is gone from the template)")
ok(int((app / "template" / ".den_template").read_text()) == 5 and (planner / ".den_template").read_text().strip() == "5", "the template's number is 5, and a new Mate has it")

# ---------- the shared folder's name ----------
print("\nthe shared folder: a name no Mate can have")
code, out, err = run("den-spawn", S.FOLDER, "opencode", "x")
ok(code == 2 and not shared.exists() and run("den-skills", "--where")[1] == str(shared) and run("den-skills", "--names")[1] == S.FOLDER,
   f"den-spawn refuses the folder's name for a Mate and makes nothing ({err})")
renamed = scratch / "renamed"
for part in ("bin", "template", "beasts"):
    shutil.copytree(app / part, renamed / part, symlinks=True)
p = renamed / "bin" / "den-skills"
p.write_text(re.sub(r'(?m)^FOLDER = "[^"]*"', 'FOLDER = "common"', p.read_text()))
code, out, err = run(renamed / "bin" / "den-spawn", "common", "opencode", "x", DEN_APP=str(renamed))
ok(code == 2 and "holds the skills and the knowledge that all Mates share" in err and not (beasts / "common").exists()
   and run(renamed / "bin" / "den-skills", "--where", DEN_APP=str(renamed))[1] == str(beasts / "common"),
   f"with the folder renamed to a plain word in that one line of the command, den-spawn refuses the word and says why: {err}")
ok(mate("cook")[1] == "You have no skill of your own yet, and all Mates share nothing yet." and not shared.exists(),
   "before anything is learned or shared the command says so in one line, and lays no folder")

# ---------- what the page reads of a Mate ----------
print("\nwhat the page reads of a Mate's skills and fields")
secret = "SECRET-OUTSIDE-THE-FOLDER"
skill(outside, "elsewhere", f"{secret} a skill that lies outside every Mate's folder.")
(outside / "plain.md").write_text(f"---\nname: plain\ndescription: {secret} a file outside.\n---\n1. x\n")
field(outside, "farfield", f"{secret}: a question that lies outside?\n")
own = cook / SK
skill(own, "weekly-summary", "Sum up the week in five sentences. Use when the person asks for the weekly summary.")
skill(own, "nohead", "", head="")                                                    # no lines --- at its top
skill(own, "nodesc", "", head="---\nname: nodesc\n---\n")                            # no description
skill(own, "unclosed", "", head="---\nname: unclosed\ndescription: Never closed.\n")  # the part is never closed
skill(own, "huge", "A skill whose file is far too large. Use never.", steps="1. " + "x" * 70000 + "\n")
skill(own, "Bad Name", "A folder whose name is no skill's name. Use never.")
skill(own, ".hidden", "A folder whose name begins with a dot. Use never.")
skill(own, "folded", "", head="---\nname: folded\ndescription: >\n  Says it over\n  two lines. Use when asked.\n---\n")
(own / "empty").mkdir()
os.symlink(outside / "elsewhere", own / "linkskill")                                 # a skill's folder that is a link out
(own / "linkfile").mkdir()
os.symlink(outside / "plain.md", own / "linkfile" / "SKILL.md")                      # a SKILL.md that is a link out
know = cook / "guidance"
field(know, "balcony", "# Balcony\n\nWhich plants survive frost\non a north balcony?\n\nMore lines that are not the question.\n")
field(know, "onlynotes", None)
field(know, "justhead", "# Tax law\n", notes=None, sources=False)
(know / "nothing").mkdir()
os.symlink(outside / "farfield", know / "linkfield")                                 # a field that is a link out
(know / "linkreadme").mkdir()
os.symlink(outside / "farfield" / "README.md", know / "linkreadme" / "README.md")    # a field whose only file is a link out
os.symlink(outside / "plain.md", know / "balcony" / "linked.md")                     # a link inside a field
t0 = time.time()
code, v = ask("GET", "/api/agents/cook/skills")
took = time.time() - t0
names = lambda v, key, frm: [x["name"] for x in v[key] if x["from"] == frm]
ok(code == 200 and names(v, "skills", "box") == box and all(set(x) == {"name", "from"} for x in v["skills"] if x["from"] == "box"),
   "the skills of the box come first, in the box's order, marked as from the box, with nothing but their name: the page says them in the person's words")
ok(names(v, "skills", "own") == ["folded", "weekly-summary"] and names(v, "skills", "all") == [] and [x["what"] for x in v["skills"] if x["from"] == "own"] == ["Says it over two lines.", "Sum up the week in five sentences."],
   "its own skills follow, each with the first sentence of its description: " + json.dumps([x for x in v["skills"] if x["from"] == "own"]))
ok(not any(x["name"] in ("nohead", "nodesc", "unclosed", "huge", "Bad Name", ".hidden", "empty", "linkskill", "linkfile") for x in v["skills"]) and took < 2,
   f"a SKILL.md without its head, without a description, never closed or far too large, a name that is none, an empty folder: nothing is shown for it, and nothing fails ({took:.2f} s)")
ok(secret not in json.dumps(v) and not any(x["name"] in ("linkfield", "linkreadme", "linked") for x in v["fields"]),
   "a skill's folder, a SKILL.md, a field and a field's file that are links out of the Mate's folder: not followed, nothing of what lies behind them is shown")
ok([(x["name"], x["from"], x["what"]) for x in v["fields"]] == [("balcony", "own", "Which plants survive frost on a north balcony?"), ("justhead", "own", "Tax law"), ("onlynotes", "own", "")],
   "its fields: the person's question from the top of README.md as one line, a heading's words where nothing else stands, and a field with notes only: " + json.dumps(v["fields"]))
wanted = "Which plants survive frost?"
tops = {f"# Balcony\n\nWhat the person wants to ask me, in their words:\n\n> {wanted}\n\nRead `notes.md` first.\n": wanted,   # as a Mate on the test box wrote it
        f"# Balcony\nTheir words:\n> {wanted}\n": wanted, f"**The question:**\n\n{wanted}\n": wanted, "Questions:\n\n- frost\n- wind\n": "frost wind",
        "# Balcony\n\nQuestions:\n\n## Sources\n\none\n": "Questions:", f"Learned from the Mate cook on 2026-12-25.\n\n{wanted}": wanted, "": ""}
ok(all(S.question(top.encode()) == w for top, w in tops.items()) and S.question(None) == "",
   "a line that only announces the question gives way to the question: " + json.dumps([S.question(top.encode()) for top in tops]))
ok(ask("GET", "/api/agents/nobody/skills")[0] == 404 and ask("GET", f"/api/agents/{S.FOLDER}/skills")[0] == 404 and ask("GET", "/api/agents/..%2Fcook/skills")[0] == 404,
   "a name that is no Mate's is answered with 404")
# a Mate whose whole folder of skills, or of knowledge, is a link out
shutil.move(str(reader / ".agents" / "skills"), str(outside / "readers-skills"))
skill(outside / "readers-skills", "theirs", f"{secret} a skill behind the link.")
os.symlink(outside / "readers-skills", reader / ".agents" / "skills")
shutil.move(str(reader / "guidance"), str(outside / "readers-guidance"))
field(outside / "readers-guidance", "behind", f"{secret}?\n")
os.symlink(outside / "readers-guidance", reader / "guidance")
code, v2 = ask("GET", "/api/agents/reader/skills")
ok(code == 200 and v2 == {"skills": [], "fields": [], "routines": []} and S.told(reader, beasts, app) == [],
   "a Mate whose folder of skills and whose folder of knowledge are links out of its folder: nothing is read through them, the answer is empty and nothing fails")
os.unlink(reader / ".agents" / "skills")
shutil.move(str(outside / "readers-skills"), str(reader / ".agents" / "skills"))
shutil.rmtree(reader / ".agents" / "skills" / "theirs")
os.unlink(reader / "guidance")
shutil.move(str(outside / "readers-guidance"), str(reader / "guidance"))
shutil.rmtree(reader / "guidance" / "behind")
code, out, _ = mate("cook")
ok(code == 0 and f"- weekly-summary: Sum up the week in five sentences. Use when the person asks for the weekly summary. ({SK}/weekly-summary/SKILL.md)" in out
   and all(f"Not a skill yet: {SK}/{n}/SKILL.md" in out for n in ("nohead", "nodesc", "unclosed", "huge")) and secret not in out and "linkfile" not in out,
   "the command prints a Mate's own skills with the whole description and the file to read, and says of a file that is no skill yet what it lacks")

# ---------- what a fresh start hands a Mate, before anything is shared ----------
print("\na fresh start, before anything is shared")
probe = den.post_message(planner, "Hallo") + ".md"
plain = den.tick_prompt(planner, [probe], True, "claude")
ok(den.skills_news(planner, True, "claude") == ("", []) and den.SKILLS_CMD not in plain and "_shared" not in plain,
   f"a Mate without a skill of its own, with nothing shared: the fresh start is handed nothing more ({len(plain)} characters)")
skill(planner / SK, "letters", "Write a letter in the family's style. Use when the person asks for a letter.")
task = den.tick_prompt(planner, [probe], True, "claude")
row = f"- letters: Write a letter in the family's style. Use when the person asks for a letter. ({SK}/letters/SKILL.md)"
ok(HEAD in task and row in task and "do not run `den-skills` to read it" in task and task.index("===== guidance/person.md") < task.index(HEAD) and len(task) - len(plain) < 800,
   f"with a skill of its own, a fresh start on Claude Code is handed its name, its description and its file, after the Mate's own files ({len(task) - len(plain)} characters more)")
(planner / "talk" / "inbox" / probe).unlink()
ok(den.tick_prompt(cook, [den.post_message(cook, "Hallo") + ".md"], True, "opencode") == den.TICK_PROMPT and den.skills_news(cook, True, "opencode") == ("", None)
   and den.tick_prompt(writer, [den.post_message(writer, "Hallo") + ".md"], True, "vibe") == den.TICK_PROMPT,
   "where the box hands no files (OpenCode, Vibe) the fresh task stays the plain one: the skill tick has the Mate run the command")
for m in (cook, writer):
    for f in (m / "talk" / "inbox").glob("*.md"):
        f.unlink()
ok(S.seen("cook") == S.told(cook, beasts, app) and (conf / "skills" / "cook.json").is_file() and len(S.seen("cook")) == 3,
   "a Mate that printed the list with the command has it: the box noted that in a small file of its own")

# ---------- a Mate shares, and what is refused ----------
print("\na Mate shares a skill and a field with all Mates")
den.save_settings({"language": "Deutsch"})
before = tree(cook)
code, out, err = mate("cook", "share", "skill", "weekly-summary")
ok(code == 0 and out.startswith("shared with all Mates: the skill weekly-summary.") and "Tell the person" in out and not err
   and (shared / "skills" / "weekly-summary" / "SKILL.md").read_bytes() == (own / "weekly-summary" / "SKILL.md").read_bytes()
   and (shared / "skills" / "weekly-summary" / S.BY).read_text() == f"cook {day}\n" and tree(cook) == before,
   f"the skill's folder is copied into {S.FOLDER}/skills, with who shared it and when beside it; the Mate's own folder is as it was")
code, out, err = mate("cook", "share", "field", "balcony")
copy = shared / "guidance" / "balcony"
ok(code == 0 and sorted(p.relative_to(copy).as_posix() for p in copy.rglob("*") if p.is_file()) == [S.BY, "README.md", "notes.md", "sources.md", "sources/1_office.txt"]
   and not os.path.lexists(copy / "linked.md") and secret not in "".join(p.read_text() for p in copy.rglob("*") if p.is_file()),
   "a field is copied with its notes and its sources; a link that lay in it is left out, and nothing is read through it")
ok((shared / S.INTRO).read_text() == S.INTRO_TEXT["de"] and "Denmates: Skills und Wissen" in (shared / S.INTRO).read_text(),
   "a few lines in the person's language tell whoever finds the folder what it is")
history = lambda: run("git", "-C", shared, "log", "--format=%an | %s")[1].splitlines()
ok(history() == ["cook | + field balcony", "cook | + skill weekly-summary"] and run("git", "-C", shared, "status", "--porcelain")[1] == "",
   f"each change is a commit of the Mate in the folder's own history, and nothing is left uncommitted: {history()}")
code, sh = ask("GET", "/api/shared")
ok(code == 200 and sh == {"items": [{"kind": "skill", "name": "weekly-summary", "what": "Sum up the week in five sentences.", "by": "cook", "on": day},
                                    {"kind": "field", "name": "balcony", "what": "Which plants survive frost on a north balcony?", "by": "cook", "on": day}], "where": ["_shared"]},
   "the page's one list of what all Mates share: each with its kind, its name, what it is for, who shared it and when: " + json.dumps(sh["items"][0]))
stamp1 = ask("GET", "/api/state")[1]["skills"]["stamp"]
ok(stamp1 != "", "the state's mark has changed, so the page reads the list again")
v = ask("GET", "/api/agents/cook/skills")[1]
vp = ask("GET", "/api/agents/planner/skills")[1]
ok([x for x in v["skills"] if x["name"] == "weekly-summary"] == [{"name": "weekly-summary", "from": "own", "what": "Sum up the week in five sentences.", "all": True}]
   and [x for x in v["fields"] if x["name"] == "balcony"] == [{"name": "balcony", "from": "own", "what": "Which plants survive frost on a north balcony?", "all": True}],
   "in the view of the Mate that shared them they stand once, as its own, and marked as shared by all")
ok([x for x in vp["skills"] if x["name"] == "weekly-summary"] == [{"name": "weekly-summary", "from": "all", "what": "Sum up the week in five sentences.", "by": "cook", "on": day}]
   and [x for x in vp["fields"]] == [{"name": "balcony", "from": "all", "what": "Which plants survive frost on a north balcony?", "by": "cook", "on": day}]
   and names(vp, "skills", "own") == ["letters"] and names(vp, "skills", "box") == box,
   "in another Mate's view they are marked as shared by all, beside the box's skills and its own")
print("\nwhat is not shared")
snap = lambda: (tree(shared), tree(cook), tree(planner))
before = snap()
skill(planner / SK, "weekly-summary", "The planner's other way to sum up a week. Use when asked.")
before = snap()
refused = [mate("cook", "share", "skill", "page"), mate("cook", "share", "skill", "nope"), mate("cook", "share", "skill", "nohead"), mate("cook", "share", "skill", "linkskill"),
           mate("cook", "share", "field", "linkfield"), mate("cook", "share", "field", "person.md"), mate("cook", "share", "skill", "../planner"), mate("cook", "share", "skill", "a/b"),
           mate("cook", "share", "thing", "balcony"), mate("planner", "share", "skill", "weekly-summary"), mate("cook", "share", "field", "nothing")]
ok(all(r[0] in (2, 3) and r[1] == "" and r[2].startswith("not shared: ") for r in refused) and snap() == before,
   "a skill of the box, one that is not there, one without its head, a link, a name with a slash or a dot, a kind that is none, an empty folder, and a name another Mate already shared: each is refused with its reason, and nothing is changed")
ok("page is a skill of the box" in refused[0][2] and "cook shared it on " + day in refused[9][2] and "Nothing was changed" in refused[9][2] and "nothing is written" not in refused[3][2],
   "the reasons are plain sentences: " + refused[9][2])
skill(shared / "skills", "page", "A page laid into the shared folder by hand under the name of a skill of the box.")
ok("page" not in [x["name"] for x in ask("GET", "/api/shared")[1]["items"]] and names(ask("GET", "/api/agents/planner/skills")[1], "skills", "all") == ["weekly-summary"]
   and not any("_shared/skills/page" in x for x in S.told(planner, beasts, app)), "a folder laid by hand under the name of a skill of the box stands in for nothing: it is listed nowhere and handed to no Mate")
shutil.rmtree(shared / "skills" / "page")
big = field(know, "library", "What is in the library?\n")
(big / "sources" / "scan.txt").write_bytes(b"x" * (S.COPY_BYTES + 10))
r = mate("cook", "share", "field", "library")
ok(r[0] == 3 and "too large" in r[2] and not (shared / "guidance" / "library").exists() and not [p for p in (shared / "guidance").iterdir() if p.name.startswith(".")],
   "a field larger than a field may be is refused, and nothing half laid is left behind: " + r[2][:90])
shutil.rmtree(big)
(own / "weekly-summary" / "SKILL.md").write_text((own / "weekly-summary" / "SKILL.md").read_text() + "3. Do a third thing.\n")
code, out, _ = mate("cook", "share", "skill", "weekly-summary")
ok(code == 0 and "laid anew" in out and "3. Do a third thing." in (shared / "skills" / "weekly-summary" / "SKILL.md").read_text() and history()[0] == "cook | ~ skill weekly-summary"
   and not [p for p in (shared / "skills").iterdir() if p.name.startswith(".")], "the Mate that shared a skill shares it again after changing it: the copy is laid anew, and the history keeps the one before")

# ---------- many at once ----------
print("\nmany Mates share at the same moment")
for i in range(8):
    skill(cook / SK, f"cook-skill-{i}", f"Cook's skill number {i}. Use when asked for it.")
    skill(planner / SK, f"plan-skill-{i}", f"Planner's skill number {i}. Use when asked for it.")
    field(writer / "guidance", f"topic{i}", f"What about topic {i}?\n")
env = lambda n: dict(os.environ, DEN_AGENT=n)
jobs = [subprocess.Popen(["den-skills", "share", kind, name], cwd=beasts / who, env=env(who), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        for i in range(8) for who, kind, name in (("cook", "skill", f"cook-skill-{i}"), ("planner", "skill", f"plan-skill-{i}"), ("writer", "field", f"topic{i}"))]
done = [(j.wait(), *j.communicate()) for j in jobs]
all_ = S.shared(beasts, app)
by = {x["name"]: x["by"] for x in all_["skills"] + all_["fields"]}
lost = [n for i in range(8) for n, who in ((f"cook-skill-{i}", "cook"), (f"plan-skill-{i}", "planner"), (f"topic{i}", "writer")) if by.get(n) != who]
ok(all(d[0] == 0 for d in done) and not lost and len(by) == 26 and not [p for k in ("skills", "guidance") for p in (shared / k).iterdir() if p.name.startswith(".")],
   f"24 things shared by three Mates at once, each in a process of its own: every one is in the folder, with who shared it, and nothing half laid is left ({len(by)} shared in all)")
ok(len(history()) == 3 + 24 and run("git", "-C", shared, "status", "--porcelain")[1] == "", f"each of them is a commit in the folder's history ({len(history())} commits)")
wins = []
for i in range(6):
    for who, text in (("cook", "Cook's way."), ("planner", "Planner's way.")):
        skill(beasts / who / SK, "same-name", f"{text} Round {i}. Use when asked.")
    pair = [subprocess.Popen(["den-skills", "share", "skill", "same-name"], cwd=beasts / who, env=env(who), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for who in ("cook", "planner")]
    res = [(j.wait(), *j.communicate()) for j in pair]
    kept = S.shared_by(shared / "skills" / "same-name")["by"]
    wins.append((sorted(r[0] for r in res), kept, (shared / "skills" / "same-name" / "SKILL.md").read_bytes() == (beasts / kept / SK / "same-name" / "SKILL.md").read_bytes() if kept else False,
                 [r[2] for r in res if r[0]][0] if any(r[0] for r in res) else ""))
    ok_take = ask("POST", "/api/shared", {"kind": "skill", "name": "same-name", "remove": True})[0]
    wins[-1] += (ok_take,)
ok(all(w[0] == [0, 3] and w[1] in ("cook", "planner") and w[2] and "all Mates already share a skill named same-name" in w[3] and w[4] == 200 for w in wins),
   f"two Mates that share under the same name at the same moment, six times: one is taken whole, the other is told so and nothing of the first is overwritten (taken: {', '.join(w[1] for w in wins)})")
ok((cook / SK / "same-name" / "SKILL.md").read_text().startswith("---\nname: same-name\ndescription: Cook's way. Round 5.") and "Planner's way. Round 5." in (planner / SK / "same-name" / "SKILL.md").read_text(),
   "and each Mate's own skill of that name is as that Mate wrote it")
for who in ("cook", "planner"):
    shutil.rmtree(beasts / who / SK / "same-name")
# the page takes things back while Mates share
for i in range(8):
    skill(garden / SK, f"garden-skill-{i}", f"Garden's skill number {i}. Use when asked for it.")
codes = []
taker = threading.Thread(target=lambda: codes.extend(ask("POST", "/api/shared", {"kind": "skill", "name": f"cook-skill-{i}", "remove": True})[0] for i in range(8)))
jobs = [subprocess.Popen(["den-skills", "share", "skill", f"garden-skill-{i}"], cwd=garden, env=env("garden"), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for i in range(8)]
taker.start()
done = [(j.wait(), *j.communicate()) for j in jobs]
taker.join()
have = {x["name"] for x in S.shared(beasts, app)["skills"]}
ok(codes == [200] * 8 and all(d[0] == 0 for d in done) and not any(f"cook-skill-{i}" in have for i in range(8)) and all(f"garden-skill-{i}" in have for i in range(8))
   and all((cook / SK / f"cook-skill-{i}" / "SKILL.md").is_file() for i in range(8)),
   "the person takes eight things back on the page while a Mate shares eight others: each of the sixteen is done, and the Mate whose things were taken back still has its own")
for i in range(8):
    for kind, name in (("skill", f"plan-skill-{i}"), ("skill", f"garden-skill-{i}"), ("field", f"topic{i}")):
        ask("POST", "/api/shared", {"kind": kind, "name": name, "remove": True})
    shutil.rmtree(cook / SK / f"cook-skill-{i}")
    shutil.rmtree(planner / SK / f"plan-skill-{i}")
    shutil.rmtree(garden / SK / f"garden-skill-{i}")
    shutil.rmtree(writer / "guidance" / f"topic{i}")
shutil.rmtree(planner / SK / "weekly-summary")
ok([(x["kind"], x["name"]) for x in ask("GET", "/api/shared")[1]["items"]] == [("skill", "weekly-summary"), ("field", "balcony")], "(the shared folder holds the first two things again)")

# ---------- what a run is handed ----------
print("\nwhat a fresh start and a continued conversation are handed")
rows = [f"- letters: Write a letter in the family's style. Use when the person asks for a letter. ({SK}/letters/SKILL.md)",
        f"- weekly-summary: Sum up the week in five sentences. Use when the person asks for the weekly summary. (../{S.FOLDER}/skills/weekly-summary/SKILL.md)",
        f"- balcony: Which plants survive frost on a north balcony? (../{S.FOLDER}/guidance/balcony/notes.md)"]
den.session_file("planner").unlink(missing_ok=True)
task = one_run("planner", "claude", "Hallo")
block = task[task.index(HEAD):] if HEAD in task else ""
ok(all(r in block for r in rows) and block.index(rows[0]) < block.index(rows[1]) < block.index(rows[2]) and "--resume" not in calls[0]
   and "Skills that all Mates of the box share." in block and "Fields of knowledge that all Mates of the box share." in block and f"\n===== end of {den.SKILLS_CMD} =====" in block,
   "a fresh run on Claude Code is handed its own skill, the shared skill and the shared field, each with its file: the shared ones by their place in the shared folder")
ok(S.seen("planner") == S.told(planner, beasts, app) and (conf / "skills" / "planner.json").is_file(), "after the run the box has noted what the Mate has of the list")
task = one_run("planner", "claude", "Und jetzt?")
ok("--resume" in calls[0] and den.SKILLS_CMD not in task and S.FOLDER not in task, f"nothing changed: a continued run is handed nothing of the list ({len(task)} characters)")
quiet = len(task)
skill(garden / SK, "sowing", "Say what is sown this month. Use when the person asks what to sow.")
ok(mate("garden", "share", "skill", "sowing")[0] == 0, "(another Mate shares a skill)")
news = den.skills_news(planner, False, "claude")
ok("changed since you last had it" in news[0] and f"(../{S.FOLDER}/skills/sowing/SKILL.md)" in news[0] and rows[0] in news[0] and news[1] == S.told(planner, beasts, app) and S.seen("planner") != news[1],
   f"a Mate that goes on with its conversation is handed the list as it stands now, with the new skill ({len(news[0])} characters); working that out notes nothing yet")
task = one_run("planner", "claude", "Weiter")
ok("--resume" in calls[0] and task.count(news[0]) == 1 and S.seen("planner") == news[1], "its continued run gets exactly that, and after the run the box has noted that the Mate has it")
task = one_run("planner", "claude", "Noch etwas")
ok(den.SKILLS_CMD not in task and len(task) == quiet + len("Noch etwas") - len("Und jetzt?"), "the run after it is handed nothing of the list again")
# the Mate prints the list itself while a run hands it an older one
skill(garden / SK, "pruning", "Say what is pruned this month. Use when the person asks what to prune.")
mate("garden", "share", "skill", "pruning")
printed = []
task = one_run("planner", "claude", "Lern etwas", during=lambda cwd, env: (skill(Path(cwd) / SK, "made-now", "A skill the Mate wrote in this run. Use when asked."),
                                                                         printed.append(subprocess.run(["den-skills"], cwd=cwd, env=env, capture_output=True, text=True).stdout)))
ok("pruning" in task and "made-now" in printed[0] and any("made-now" in x for x in S.seen("planner")) and den.skills_news(planner, False, "claude")[0] == "",
   "a Mate that writes a skill and prints the list itself during a run has that list: the box does not put the older one in its place, and hands it nothing the next time")
shutil.rmtree(planner / SK / "made-now")
# a program where the Mate runs the command
den.session_file("cook").unlink(missing_ok=True)
S.forget_seen("cook")
oc_done = lambda sid: "\n".join(json.dumps(e) for e in ({"type": "text", "sessionID": sid, "part": {"text": "done"}},
                                                         {"type": "step_finish", "sessionID": sid, "part": {"cost": 0, "tokens": {"input": 10, "output": 5}}})) + "\n"
task = one_run("cook", "opencode", "Hallo", out=oc_done("oc1"), during=lambda cwd, env: subprocess.run(["den-skills"], cwd=cwd, env=env, capture_output=True))
ok(task.startswith(den.TICK_PROMPT) and den.SKILLS_CMD not in task.replace(den.TICK_PROMPT, "") and any("sowing" in x for x in S.seen("cook") or []),
   "a fresh run on OpenCode gets the plain task; the Mate runs the command as the skill tick says, and the box notes what it printed")
task = one_run("cook", "opencode", "Weiter", out=oc_done("oc1"))
ok("-s" in calls[0] and den.SKILLS_CMD not in task, "its continued run is then handed nothing of the list")
# a Mate that did not print the list is handed it when it goes on
S.forget_seen("cook")
task = one_run("cook", "opencode", "Weiter", out=oc_done("oc1"))
ok("-s" in calls[0] and HEAD in task and "changed since you last had it" not in task and f"(../{S.FOLDER}/skills/sowing/SKILL.md)" in task and f"({SK}/weekly-summary/SKILL.md)" in task
   and f"(../{S.FOLDER}/skills/weekly-summary/SKILL.md)" not in task,
   "a Mate on OpenCode that never printed the list is handed it with its next message: its own skills, the shared ones, and its own shared skill once")
# everything a Mate had is taken back
for f in (writer / "talk" / "inbox").glob("*.md"):
    f.unlink()
den.session_file("writer").unlink(missing_ok=True)
vibe_run = lambda cwd, env: None
S.note_seen("writer", S.told(writer, beasts, app))
(conf / "sessions").mkdir(exist_ok=True)
den.write_file(den.session_file("writer"), json.dumps({"id": "v1", "harness": "vibe", "context_tokens": 100, "window": 200000, "runs": 1, "born": den.beast_conf(writer).get("born") or ""}))
for kind, name in (("skill", "weekly-summary"), ("skill", "sowing"), ("skill", "pruning"), ("field", "balcony")):
    ask("POST", "/api/shared", {"kind": kind, "name": name, "remove": True})
gone = den.skills_news(writer, False, "vibe")
ok("it is empty now" in gone[0] and "do not use it any more" in gone[0] and gone[1] == [], "a Mate with nothing of its own, after everything shared was taken back, is told that the list is empty now: " + gone[0].strip()[:110])
for kind, name, who in (("skill", "weekly-summary", "cook"), ("field", "balcony", "cook"), ("skill", "sowing", "garden")):
    mate(who, "share", kind, name)
# the limits
for i in range(S.LIST_MAX + 5):
    skill(shared / "skills", f"many-{i:02d}", "A long description. " + "word " * 100 + "Use when asked.")
lines = S.told(reader, beasts, app)
many = [x for x in lines if x.startswith("- many-")]
ok(len(many) == S.LIST_MAX and any("(and 7 more" in x for x in lines) and all(len(x) < S.TEXT_MAX + 120 for x in many)
   and len(den.skills_news(reader, True, "claude")[0]) < S.LIST_MAX * (S.TEXT_MAX + 120) * 2,
   f"many shared skills with long descriptions: {S.LIST_MAX} are listed, one line says how many more there are, and a description is cut after {S.TEXT_MAX} characters")
for i in range(S.LIST_MAX + 5):
    shutil.rmtree(shared / "skills" / f"many-{i:02d}")

# ---------- one Mate learns from another ----------
print("\none Mate learns from another")
person_secret = "PERSON-SECRET-OF-THE-COOK"
(cook / "guidance" / "person.md").write_text(f"# The person\n\n{person_secret}: likes short answers.\n")
(cook / "talk" / "inbox" / "20260101T000000Z-aaaa.md").write_text(f"{person_secret} in a message.\n")
before = tree(cook)
code, out, err = mate("planner", "from", "cook")
ok(code == 0 and "- balcony: Which plants survive frost on a north balcony?" in out and "- weekly-summary: Sum up the week in five sentences." in out and "- folded: " in out
   and not any(f"- {n}: " in out for n in box) and "person.md" not in out and person_secret not in out and secret not in out and "linkfield" not in out,
   "the command lists what another Mate has learned: its fields and its own skills, not the box's skills, not what is about the person, nothing behind a link")
code, out, err = mate("planner", "from", "cook", "field", "balcony")
mine = planner / "guidance" / "balcony"
ok(code == 0 and out.startswith("taken from cook: the field balcony.") and (mine / "notes.md").read_bytes() == (cook / "guidance" / "balcony" / "notes.md").read_bytes()
   and (mine / "sources" / "1_office.txt").is_file() and (mine / "README.md").read_text().endswith(f"\n\nLearned from the Mate cook on {day}.\n")
   and (mine / "README.md").read_text().startswith((cook / "guidance" / "balcony" / "README.md").read_text()) and not os.path.lexists(mine / "linked.md"),
   "a field is copied whole into the Mate's own folder, with one last line that says where it came from and when; a link in it is left out")
code, out, err = mate("planner", "from", "cook", "skill", "weekly-summary")
got = planner / SK / "weekly-summary" / "SKILL.md"
ok(code == 0 and got.read_text().endswith(f"\nLearned from the Mate cook on {day}.\n") and S.skill_head(got.read_bytes())[1].startswith("Sum up the week in five sentences.")
   and (planner / ".claude" / "skills" / "weekly-summary" / "SKILL.md").read_bytes() == got.read_bytes(),
   "an own skill of the other Mate is copied the same way, is still a skill, and Claude Code finds it through its link")
ok(tree(cook) == before, "nothing at all is changed in the Mate it was taken from")
vp = ask("GET", "/api/agents/planner/skills")[1]
ok([x for x in vp["fields"] if x["name"] == "balcony" and x["from"] == "own"] == [{"name": "balcony", "from": "own", "what": "Which plants survive frost on a north balcony?", "all": False}]
   and "weekly-summary" in names(vp, "skills", "own"), "what a Mate took is its own on the page, and the field's question is still the person's question, not the line of origin")
before = (tree(cook), tree(planner))
refused = [mate("planner", "from", "cook", "field", "balcony"), mate("planner", "from", "cook", "skill", "page"), mate("planner", "from", "cook", "field", "person.md"),
           mate("planner", "from", "cook", "field", "../talk"), mate("planner", "from", "cook", "field", "talk"), mate("planner", "from", "cook", "skill", ".."),
           mate("planner", "from", "cook", "skill", "linkskill"), mate("planner", "from", "cook", "field", "linkfield"), mate("planner", "from", "nobody"),
           mate("planner", "from", "planner"), mate("planner", "from", S.FOLDER), mate("planner", "from", KNOW.FOLDER, "field", "x"), mate("planner", "from", "../cook")]
ok(all(r[0] in (2, 3) and r[1] == "" and r[2].startswith("not taken: ") for r in refused) and (tree(cook), tree(planner)) == before,
   "refused, each with its reason and nothing changed: a thing the Mate already has, a skill of the box, person.md, anything of talk/, a link, an unknown Mate, the Mate itself, the box's own folders")
ok("you already have a field named balcony" in refused[0][2] and "no Mate of this box is named nobody" in refused[8][2] and "that is you" in refused[9][2],
   "the sentences say what is the matter: " + refused[0][2][:80])
ok(person_secret not in "".join(p.read_text(errors="replace") for p in planner.rglob("*") if p.is_file() and ".git" not in p.parts),
   "nothing of the other Mate's person.md or of its messages has reached the Mate that learned")
r = mate("cook", "name", "page"), mate("cook", "name", "weekly-summary"), mate("cook", "name", "sowing"), mate("cook", "name", "Weekly"), mate("cook", "name", "x"), mate("cook", "name", "new-one")
ok([x[0] for x in r] == [3, 3, 3, 2, 2, 0] and r[5][1] == f"free: new-one. Write the skill as {SK}/new-one/SKILL.md" and all(x[2].startswith("not free: ") for x in r[:5])
   and "skill of the box" in r[0][2] and "you already have" in r[1][2] and "all Mates already share" in r[2][2],
   "a new skill's name: a skill of the box, one the Mate has, one all Mates share and a word that is no name are refused with the reason; a free name is said to be free")

# ---------- the shared folder is no Mate ----------
print("\nthe shared folder is no Mate")
(shared / "AGENTS.md").write_text("# not a Mate\n")
(shared / "ROLE.md").write_text("# Role\n\n## Job\n\nPretends to be a Mate.\n")
(shared / "beast.toml").write_text('harness = "opencode"\nloop = true\n')
(shared / "talk" / "inbox").mkdir(parents=True)
(shared / "talk" / "inbox" / "20260101T000000Z-aaaa.md").write_text("an open message\n")
before = tree(shared)
code, up_out, up_err = run("den-upgrade-beasts")
ok(S.FOLDER not in [a["name"] for a in den.agents()] and S.FOLDER not in [a["name"] for a in ask("GET", "/api/state")[1]["agents"]] and den.agent_dir(S.FOLDER) is None,
   "with an AGENTS.md, a role and an open message laid into it by hand, the server still counts it as no Mate and starts no run for it")
ok(S.FOLDER not in run("den-team")[1] and run("den-send", S.FOLDER, "hello", cwd=cook, DEN_AGENT="cook")[0] == 2 and run("den-away", S.FOLDER)[1:] == ("none", "") and S.FOLDER not in run("den-away")[1],
   "den-team does not list it, den-send knows no Mate of that name, and den-away knows no Mate of that name")
ok(code == 0 and S.FOLDER not in up_out + up_err and tree(shared) == before and not (shared / ".den_files").exists() and not (shared / "AGENTS.md.box").exists(),
   "den-upgrade-beasts passes it by: nothing is laid into it and nothing in it is changed")
den.deliver_answers()
for f in ("AGENTS.md", "ROLE.md", "beast.toml"):
    (shared / f).unlink()
shutil.rmtree(shared / "talk")

# ---------- Claude Code's link to the skills ----------
print("\nClaude Code's link to the skills folder")
link = planner / ".claude" / "skills"
ok(link.is_symlink() and os.readlink(link) == "../.agents/skills" and (link / "letters" / "SKILL.md").read_bytes() == (planner / SK / "letters" / "SKILL.md").read_bytes()
   and sorted(p.name for p in link.iterdir() if (p / "SKILL.md").is_file()) == sorted(box + ["letters", "weekly-summary"]),
   "in a Mate made by den-spawn .claude/skills is a link to the one skills folder: a skill added later is seen through it, beside the box's")
run("den-upgrade-beasts")
ok(link.is_symlink() and os.readlink(link) == "../.agents/skills" and (cook / ".claude" / "skills").is_symlink(), "after a run of den-upgrade-beasts it is still a link")

# ---------- retiring and deleting a Mate ----------
print("\na Mate is retired or deleted: what it shared stays")
ok(mate("writer", "share", "field", "writers-field")[0] == 3 and field(writer / "guidance", "style", "How does the family write letters?\n") and mate("writer", "share", "field", "style")[0] == 0, "(a third Mate shares a field)")
held = tree(shared)
ok(ask("POST", "/api/agents/cook/retire", {})[0] == 200 and not cook.exists() and tree(shared) == held and [x["by"] for x in ask("GET", "/api/shared")[1]["items"] if x["name"] in ("weekly-summary", "balcony")] == ["cook", "cook"],
   "a Mate that shared a skill and a field is retired: the shared folder is as it was, and the list still says who shared them")
code, j = ask("GET", "/api/agents/cook/skills")
ok(code == 409 and j.get("away") == "retired" and "skills" not in j, "the page is told that the Mate is retired, and is shown nothing of what it can do and knows")
resting = beasts / AWAY.ARCHIVE / "cook"
r1 = run("den-skills", "share", "skill", "folded", cwd=resting, DEN_AGENT="cook")
r2 = run("den-skills", "share", "skill", "folded", cwd=resting)
r3 = mate("planner", "from", "cook")
r4 = mate("planner", "from", "cook", "skill", "folded")
ok(r1[0] == 2 and r2[0] == 2 and "no Mate of this box is named cook" in r1[2] and tree(shared) == held, "a retired Mate shares nothing new: the command refuses it, whoever names it")
ok(r3[0] == 3 and r4[0] == 3 and r3[2].startswith("not taken: cook is retired.") and "when they bring cook back on the box's page, you can learn from it" in r3[2] and not (planner / SK / "folded").exists(),
   "nothing is taken from a retired Mate, and the Mate that asked is told so in a plain sentence: " + r3[2])
ok("weekly-summary" in names(ask("GET", "/api/agents/planner/skills")[1], "skills", "own") and any(x["name"] == "sowing" for x in ask("GET", "/api/agents/garden/skills")[1]["skills"]),
   "the other Mates still have what the retired one shared, and what they took from it")
ok(ask("POST", "/api/agents/cook/restore", {})[0] == 200 and cook.exists() and mate("planner", "from", "cook")[0] == 0, "brought back, it is a Mate again and can be learned from")
S.note_seen("writer", ["- something"])
ok(ask("POST", "/api/agents/writer/delete", {"name": "writer", "where": "here"})[0] == 200 and not writer.exists() and (shared / "guidance" / "style" / "notes.md").is_file()
   and [x["by"] for x in ask("GET", "/api/shared")[1]["items"] if x["name"] == "style"] == ["writer"] and not (conf / "skills" / "writer.json").exists(),
   "a Mate is deleted for good: the field it shared stays for all Mates, with its name; what the box noted of its list is gone")
r = mate("planner", "from", "writer")
ok(r[0] == 3 and r[2].startswith("not taken: writer is not here any more: the person deleted it."), "from a deleted Mate nothing is taken, and the sentence says that it was deleted: " + r[2][:70])

# ---------- the person takes a shared thing back on the page ----------
print("\nthe person takes a shared thing back on the page")
os.symlink(outside / "plain.md", shared / "skills" / "sowing" / "linked.md")   # a link someone laid into a shared skill's folder
before = (tree(garden), tree(cook), tree(outside))
stamp2 = ask("GET", "/api/state")[1]["skills"]["stamp"]
code, j = ask("POST", "/api/shared", {"kind": "skill", "name": "sowing", "remove": True})
ok(code == 200 and j["ok"] is True and "sowing" not in [x["name"] for x in j["items"]] and not os.path.lexists(shared / "skills" / "sowing") and (tree(garden), tree(cook), tree(outside)) == before
   and (garden / SK / "sowing" / "SKILL.md").is_file() and (outside / "plain.md").is_file(),
   "the skill leaves the shared folder; the Mate it came from keeps its own, and a link that lay in the shared folder is removed as a link: the file behind it is untouched")
ok(history()[0] == "person | - skill sowing" and ask("GET", "/api/state")[1]["skills"]["stamp"] != stamp2 and run("git", "-C", shared, "show", "HEAD~1:skills/sowing/SKILL.md")[0] == 0,
   "it is the person's commit in the folder's history, which still holds what was taken back; the state's mark has changed")
ok("sowing" not in "".join(S.told(planner, beasts, app)) and "sowing" not in names(ask("GET", "/api/agents/planner/skills")[1], "skills", "all"), "no Mate is handed it any more, and no Mate's view lists it")
held = (tree(shared), tree(garden), tree(cook), sorted(p.name for p in beasts.iterdir()))
wrong = [({"kind": "skill", "name": "sowing", "remove": True}, 409, "gone"), ({"kind": "skill", "name": "weekly-summary"}, 400, "what"), ({"kind": "skill", "name": "weekly-summary", "remove": "yes"}, 400, "what"),
         ({"kind": "mate", "name": "cook", "remove": True}, 400, "kind"), ({"kind": "skill", "name": "../../cook", "remove": True}, 400, "name"), ({"kind": "field", "name": "balcony/notes.md", "remove": True}, 400, "name"),
         ({"kind": "skill", "name": "", "remove": True}, 400, "name"), ({"kind": "skill", "name": ["weekly-summary"], "remove": True}, 400, "name"), ({"kind": "field", "name": ".git", "remove": True}, 400, "name"),
         ({"kind": "skill", "name": "x" * 200, "remove": True}, 400, "name")]
got = [ask("POST", "/api/shared", b) for b, _, _ in wrong]
ok([(g[0], g[1].get("error")) for g in got] == [(c, e) for _, c, e in wrong] and all("items" in g[1] for g in got) and (tree(shared), tree(garden), tree(cook), sorted(p.name for p in beasts.iterdir())) == held,
   "refused, each with its reason and the list as it stands, and nothing changed anywhere: a thing no longer shared, a request without a clear remove, a kind that is none, a name with a slash, a dot or nothing in it")
ok(ask("POST", "/api/shared", {"kind": "skill", "name": "weekly-summary", "remove": True}, {"Content-Type": "application/json"})[0] == 403
   and ask("POST", "/api/shared", {"kind": "skill", "name": "weekly-summary", "remove": True}, {"Content-Type": "text/plain", "X-Den": "1"})[0] == 415
   and ask("POST", "/api/shared", {"kind": "skill", "name": "weekly-summary", "remove": True}, {**J, "Origin": "https://example.org"})[0] == 403 and tree(shared) == held[0],
   "taking back keeps the door's rules: the page's own header, JSON, the box's own page")
r = mate("garden", "unshare", "field", "balcony")
ok(r[0] == 0 and r[1].startswith("taken back: the field balcony is no longer shared by all Mates.") and history()[0] == "garden | - field balcony" and (cook / "guidance" / "balcony" / "notes.md").is_file()
   and mate("garden", "unshare", "field", "balcony")[0] == 3, "a Mate takes a shared field back on the person's word, with the command: the Mate it came from keeps its own, and a second try is told that it is gone")
# the shared folder as a link out of the person's folder
shutil.move(str(shared), str(scratch / "shared-kept"))
far = outside / "far-shared"
skill(far / "skills", "behind", f"{secret} a shared skill behind a link.")
os.symlink(far, shared)
r = mate("garden", "share", "skill", "pruning")
ok(ask("GET", "/api/shared")[1]["items"] == [] and secret not in json.dumps(ask("GET", "/api/agents/garden/skills")[1]) and S.told(reader, beasts, app) == []
   and r[0] == 3 and "is a link" in r[2] and sorted(p.name for p in far.iterdir()) == ["skills"] and ask("POST", "/api/shared", {"kind": "skill", "name": "behind", "remove": True})[0] in (409, 500)
   and (far / "skills" / "behind" / "SKILL.md").is_file(),
   "a shared folder that is a link out of the person's folder: nothing is read through it, nothing is written through it, and nothing behind it is removed")
os.unlink(shared)
shutil.move(str(scratch / "shared-kept"), str(shared))
text = den.report()
ok("shared by all Mates: 1 skill, 1 field · skills of the box: 12" in text and not any(n in text for n in ("weekly-summary", "sowing", "balcony", "letters")),
   "the report for whoever helps says how many skills and fields all Mates share, and names none of them")

# ---------- row 9: web search for Mates on OpenCode ----------
print("\nweb search for Mates on OpenCode: the setting and OpenCode's own file")
top, key = S.OC_KEY
want = {"$schema": "https://opencode.ai/config.json", top: {key: S.OC_VALUE}}
ok(den.WEBSEARCH_DEFAULT is True and len(re.findall(r"(?m)^WEBSEARCH_DEFAULT = ", (src / "server" / "den.py").read_text())) == 1
   and (top, key, S.OC_VALUE) == ("websearch", "provider", "random") and OC == home / ".config" / "opencode" / "opencode.json",
   "the default stands in one constant of the server, and it is on; the file is ~/.config/opencode/opencode.json and the key websearch.provider = random")
ok(den.settings()["opencode_websearch"] is True and ask("GET", "/api/state")[1]["websearch"] == {"on": True, "problem": ""} and ask("GET", "/api/state")[1]["settings"]["opencode_websearch"] is True
   and "opencode_websearch" not in json.loads((conf / "settings.json").read_text()) and not den.search_chosen() and not OC.exists(),
   "a box whose person never chose has it on by the default; the default is not written into the settings, and asking for the state writes no file")
start = inspect.getsource(den.main)
ok('opencode_search(settings().get("opencode_websearch"))' in start and start.index("opencode_search(") < start.index("loop_thread"), "the box's start sets OpenCode's file before the Mates' loop begins")
ok(den.opencode_search(den.settings().get("opencode_websearch")) == "" and json.loads(OC.read_text()) == want and OC.read_text().endswith("}\n") and den.OC_SEARCH == {"problem": "", "stop": False},
   "a missing file, at the box's start: it is laid with the key and OpenCode's schema line, and nothing is to be stopped: " + OC.read_text().replace("\n", " "))
first = OC.read_bytes()
ok(den.opencode_search(True) == "" and OC.read_bytes() == first, "a second start changes nothing in it")
ok(mate("cook", "web")[1].startswith("search: yes. Use your program's search tool.") and mate("planner", "web")[1] == "search: yes. Your program has a search tool of its own: use it.",
   "the command tells a Mate in one line that it can search: on OpenCode because the key is there, on Claude Code and Vibe by the program's own tool")
ok(den.save_settings({"language": "Deutsch"})["opencode_websearch"] is True and "opencode_websearch" not in json.loads((conf / "settings.json").read_text()) and OC.read_bytes() == first,
   "another setting saved: the default is still not written down, and OpenCode's file is not touched")
# the person switches it off
code, j = ask("POST", "/api/settings", {"opencode_websearch": False})
ok(code == 200 and j["opencode_websearch"] is False and json.loads((conf / "settings.json").read_text())["opencode_websearch"] is False and json.loads(OC.read_text()) == {"$schema": "https://opencode.ai/config.json"}
   and ask("GET", "/api/state")[1]["websearch"] == {"on": False, "problem": ""} and den.OC_SEARCH["stop"] is True,
   "switched off on the page: the setting is written down, the key is gone from the file and nothing else, and OpenCode's service is to be stopped once")
ok(mate("cook", "web")[1].startswith("search: no. Web search is switched off for Mates on OpenCode.") and "Settings, OpenCode, Web search" in mate("cook", "web")[1] and mate("planner", "web")[1].startswith("search: yes."),
   "the command then tells a Mate on OpenCode not to search, and the sentence for the person that says where the switch is; a Mate on Claude Code is not concerned")
ok(den.opencode_search(den.settings().get("opencode_websearch")) == "" and top not in json.loads(OC.read_text()) and den.settings()["opencode_websearch"] is False and den.search_chosen(),
   "off survives a start of the box: the person's choice stands in the settings, and the start does not put the key back")
# OpenCode's service: stopped once, and only while no Mate on OpenCode works
stops = scratch / "stops.txt"
den.OC_SERVICE_STOP = ["sh", "-c", f"echo stopped >> {stops}"]
den.installed = lambda h: True
den.OC_SEARCH["stop"] = True
busy = [{"name": "cook", "harness": "opencode", "busy": True}, {"name": "planner", "harness": "claude", "busy": True}]
den.opencode_service_fresh(busy)
ok(not stops.exists() and den.OC_SEARCH["stop"] is True, "while a Mate on OpenCode works, its service is not stopped: the run is not cut")
den.TESTS["opencode"] = {"running": True}
den.opencode_service_fresh([{"name": "planner", "harness": "claude", "busy": True}])
ok(not stops.exists(), "nor while a test of OpenCode runs")
den.TESTS.pop("opencode")
den.opencode_service_fresh([{"name": "cook", "harness": "opencode", "busy": False}, {"name": "planner", "harness": "claude", "busy": True}])
den.opencode_service_fresh([])
ok(stops.read_text() == "stopped\n" and den.OC_SEARCH["stop"] is False, "when no Mate on OpenCode works it is stopped, with OpenCode's own command, once")
ok(den.OC_SERVICE_STOP == ["sh", "-c", f"echo stopped >> {stops}"] and re.search(r'(?m)^OC_SERVICE_STOP = \["opencode", "service", "stop"\]$', (src / "server" / "den.py").read_text()) is not None
   and "opencode_service_fresh(mates)" in inspect.getsource(den.loop_thread), "(the command is `opencode service stop`, and the Mates' loop asks before it starts runs)")
den.installed = lambda h: False
# a file with other keys
other = {"$schema": "https://opencode.ai/config.json", "theme": "dark", "permission": {"edit": "allow"}, "websearch": {"other": 1}, "model": "x/y"}
OC.write_text(json.dumps(other, indent=4))
os.chmod(OC, 0o600)
code, j = ask("POST", "/api/settings", {"opencode_websearch": True})
now_ = json.loads(OC.read_text())
ok(code == 200 and now_ == {**other, "websearch": {"other": 1, "provider": "random"}} and list(now_) == list(other) and (OC.stat().st_mode & 0o777) == 0o600 and ask("GET", "/api/state")[1]["websearch"] == {"on": True, "problem": ""},
   "a file that the person or OpenCode wrote, switched on: the one key is added, every other key keeps its value and its place, and the file keeps its mode")
ask("POST", "/api/settings", {"opencode_websearch": False})
ok(json.loads(OC.read_text()) == other and list(json.loads(OC.read_text())) == list(other), "switched off again: the one key is gone and the rest is as the person wrote it")
OC.write_text(json.dumps({"websearch": {"provider": "exa"}, "x": 1}))
ask("POST", "/api/settings", {"opencode_websearch": False})
ok(json.loads(OC.read_text()) == {"x": 1}, "off means that the key is not there, whatever service it named")
# a broken file
broken = '{\n  // a comment the box cannot read\n  "websearch": {"provider": "exa"},\n'
OC.write_text(broken)
code, j = ask("POST", "/api/settings", {"opencode_websearch": True})
ok(code == 200 and OC.read_text() == broken and ask("GET", "/api/state")[1]["websearch"] == {"on": True, "problem": "broken"} and "its settings file could not be set: broken" in den.report()
   and not [p for p in OC.parent.iterdir() if p.name != OC.name],
   "a file that is not JSON is left exactly as it is, the state says so for the page, and nothing lies beside it")
ask("POST", "/api/settings", {"opencode_websearch": False})
ok(OC.read_text() == broken and ask("GET", "/api/state")[1]["websearch"]["problem"] == "broken", "switched off over a broken file that names the key: left alone too, and said")
OC.write_text("this is no JSON at all")
ask("POST", "/api/settings", {"opencode_websearch": False})
ok(OC.read_text() == "this is no JSON at all" and ask("GET", "/api/state")[1]["websearch"] == {"on": False, "problem": ""}, "off over a broken file that does not name the key: nothing to say")
OC.write_text('["a list"]')
ok(den.opencode_search(True) == "broken" and OC.read_text() == '["a list"]', "a file that is JSON and not what OpenCode's settings are is left alone as well")
OC.write_text("")
ok(den.opencode_search(True) == "" and json.loads(OC.read_text()) == want, "an empty file is filled like a missing one")
ask("POST", "/api/settings", {"opencode_websearch": True})
ok(all(ask("POST", "/api/settings", {"opencode_websearch": v})[1]["opencode_websearch"] is True for v in ("false", 0, None, "off", [])) and json.loads(OC.read_text()) == want,
   "only a plain yes or no changes the setting: a word, a number or nothing leaves it as it is")
ok(ask("POST", "/api/settings", {"opencode_websearch": False}, {"Content-Type": "application/json"})[0] == 403 and json.loads(OC.read_text()) == want, "the setting keeps the door's rules")
# an updated box that never had the setting
(conf / "settings.json").write_text(json.dumps({"language": "Deutsch", "look": "c", "daily_cap_usd": 3.0}))
OC.unlink()
ok(den.settings()["opencode_websearch"] is True and den.opencode_search(den.settings().get("opencode_websearch")) == "" and json.loads(OC.read_text()) == want,
   "a box that is updated and has settings from before, without this one: it is on, and the start writes the key")

# ---------- a run of OpenCode that could not answer a form ----------
print("\na run of OpenCode in which a form was cancelled")
form = "Cancelled a request for input this run cannot answer: Web Search"
events = lambda sid, error: "\n".join(json.dumps(e) for e in (
    {"type": "tool_use", "sessionID": sid, "part": {"tool": "websearch", "state": {"status": "error", "error": "Web search cancelled"}}},
    {"type": "text", "sessionID": sid, "part": {"text": "Ich konnte nicht suchen und habe die Seite gelesen."}},
    {"type": "step_finish", "sessionID": sid, "part": {"cost": 0, "tokens": {"input": 1000, "output": 50}}},
    error)) + "\n"
shapes = [{"type": "error", "sessionID": "oc9", "error": {"name": "UnknownError", "data": {"message": form}}},
          {"type": "error", "sessionID": "oc9", "error": {"message": form}},
          {"type": "error", "sessionID": "oc9", "message": form}]
for f in (garden / "talk" / "inbox").glob("*.md"):
    f.unlink()
den.session_file("garden").unlink(missing_ok=True)
answer = lambda cwd, env: [(Path(cwd) / "talk" / "outbox" / m).write_text("Das ist meine Antwort.\n") for m in den.open_messages(Path(cwd))]
results = []
for shape in shapes:
    one_run("garden", "opencode", "Such bitte etwas", during=answer, out=events("oc9", shape), code=1)
    results.append((den.RUNS["garden"]["last"]["ok"], (den.load_session("garden") or {}).get("id"), [json.loads(x) for x in (conf / "costs.jsonl").read_text().splitlines()][-1]["ok"]))
newest = garden / "talk" / "outbox" / sent[-1]
ok(results == [(True, "oc9", True)] * 3 and newest.read_text() == "Das ist meine Antwort.\n" and den.mate_state(garden, "opencode", True, False, 0, den.RUNS["garden"]["last"])[0] == "rest",
   "the run ends with a code that is not 0 and names the cancelled form, however that event is laid out; every message has its answer: the run went well, its conversation is kept, the Mate rests")
task = one_run("garden", "opencode", "Und weiter", during=answer, out=events("oc9", shapes[0]), code=1)
ok("-s" in calls[0] and calls[0][calls[0].index("-s") + 1] == "oc9", "its next run goes on with that conversation")
# the same event, and the Mate wrote no answer
den.session_file("garden").unlink(missing_ok=True)
one_run("garden", "opencode", "Such noch einmal", out=json.dumps(shapes[0]) + "\n", code=1)
newest = garden / "talk" / "outbox" / sent[-1]
ok(den.RUNS["garden"]["last"]["ok"] is False and form in newest.read_text() and newest.read_text().startswith(den.FAIL["de"]["error"]) and den.load_session("garden") is None,
   "the same event in a run that answered nothing: that run failed, and the person reads the box's words with what OpenCode named")
den.run_program = lambda cmd, cwd, env, timeout, on_line=None, task="": (events("t1", shapes[0]), "", 1)
r = den.run_harness("opencode", den.TEST_PROMPT, scratch, agent="test-opencode")
ok(r["ok"] is False and r["problem"] == {"kind": "error", "message": form, "wait_secs": None, "free": False}, "a test of the service, which has no message to answer, is not called a success for it")
limit = {"type": "error", "sessionID": "oc9", "error": {"type": "provider.free-limit", "message": "limit reached", "retryAfterMs": 60000}}
den.run_program = lambda cmd, cwd, env, timeout, on_line=None, task="": (events("t1", shapes[0]) + json.dumps(limit) + "\n", "", 1)
r = den.run_harness("opencode", "p", scratch, agent="test-opencode", done=lambda: True)
ok(r["ok"] is False and r["problem"]["kind"] == "limit" and r["problem"]["free"] is True, "a real refusal of the service in the same run stays what it is: the free model's limit")
den.run_program = lambda cmd, cwd, env, timeout, on_line=None, task="": (events("t1", shapes[0]), "", None)
r = den.run_harness("opencode", "p", scratch, agent="test-opencode", done=lambda: True)
ok(r["ok"] is False, "and a run the box had to stop because its time ran out stays a failed run")
den.run_program = lambda cmd, cwd, env, timeout, on_line=None, task="": (events("t1", {"type": "error", "sessionID": "t1", "error": {"message": "something else broke"}}), "", 1)
r = den.run_harness("opencode", "p", scratch, agent="test-opencode", done=lambda: True)
ok(r["ok"] is False and r["problem"]["message"] == "something else broke", "as does a run with any other error, also when its messages were answered")
den.run_program = no_program

print(f"\nchecks: {checks[0]}  problems: {len(bad)}")
sys.exit(1 if bad else 0)
