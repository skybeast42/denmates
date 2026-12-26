# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try ticket 19 without a box, a real AI program or a port: what the Mates write to each other, as the page gets it.

What is tried, on scratch Mates whose messages are written by den-send itself and carried back by the server's own
deliver_answers: nothing yet (no talk folder, none but the person's messages); a message that is awaited, its answer
before and after the box carried it back, the words of both, a question to the person inside an answer; the box's own
messages and the person's, which are not in it; which exchanges belong to one chain of hand-offs, and that a chain
ends where den-send refuses; the order, the bound on their number, ?n=; long texts cut with a flag; broken and huge
files, an answer that is still empty, folders, pipes and links in place of files, headers that name no Mate; a Mate
retired or deleted on either side; what a Mate asked others, in its own conversation; the small part in the state
(the mark, the new ones at most a minute old, not more than a few); that a look stores and changes nothing, and what
it costs with many messages.

usage: python3 tests/check_grapevine.py <apps/den folder> <empty scratch folder>
Nothing in the repository or in a running box is touched. The requests go straight into the server's handler
through a pretend connection. Required at the end of the last line: "problems: 0"
"""
import hashlib, io, json, os, shutil, subprocess, sys, time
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
for k in ("DEN_OPENCODE_MODEL", "DEN_CLAUDE_MODEL", "DEN_VIBE_MODEL", "DEN_PASSWORD", "DEN_LANGUAGE", "DEN_AGENT", "DEN_HOPS", "DEN_MAX_HOPS", "XDG_CONFIG_HOME"):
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
if den.HOME != home:
    sys.exit("the pretend box's home is not in the scratch folder: nothing was tried")
den.installed = lambda h: False          # no program of this computer is asked anything
den.opencode_models = lambda refresh=True: ["opencode/deepseek-v4.1-flash-free"]
den.model_window = lambda m, fetch=True: None
den.log = lambda *a: den.LOG.append(" ".join(str(x) for x in a))


def no_program(cmd, *a, **k):
    raise AssertionError("this check would have started a real program: " + " ".join(cmd[:2]))


den.run_program = no_program


class Wire:
    def __init__(self, data):
        self.r, self.w = io.BytesIO(data), io.BytesIO()

    def makefile(self, mode, *a, **k):
        return self.r if "r" in mode else self.w

    def sendall(self, b):
        self.w.write(b)


def ask(method, path, body=None):
    """One request, straight into the server's handler: (http code, the answer as JSON or None)."""
    head = {"Host": "localhost:7300", **({"Content-Type": "application/json", "X-Den": "1"} if method == "POST" else {})}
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


def mate(name, talk=True):
    d = beasts / name
    d.mkdir()
    (d / "AGENTS.md").write_text("# Rules\n")
    (d / "ROLE.md").write_text(f"# Role\n\n## Job\n\n{name}'s job.\n")
    (d / "beast.toml").write_text('harness = "opencode"\nloop = false\n')
    if talk:
        for box in ("inbox", "outbox"):
            (d / "talk" / box).mkdir(parents=True)
    return d


clock = [time.time() - 86400]   # the pretend time of the messages, a day ago: each one is a minute later than the one before


def aged(path):
    """Give a message that was written just now a name and a time of the pretend past, a minute after the last."""
    clock[0] += 60
    to = path.with_name(time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(clock[0])) + path.name[16:])
    path.rename(to)
    os.utime(to, (clock[0], clock[0]))
    return to


def send(who, to, text, hops=0, old=True):
    """den-send, as the Mate runs it while the box has given it a message with this many hand-offs: the message's id."""
    had = set((beasts / to / "talk" / "inbox").glob("*.md"))
    p = subprocess.run([str(app / "bin" / "den-send"), to, text], cwd=beasts / who, capture_output=True, text=True,
                       env=dict(os.environ, DEN_AGENT=who, DEN_HOPS=str(hops), PATH=str(app / "bin") + ":" + os.environ["PATH"]))
    new = set((beasts / to / "talk" / "inbox").glob("*.md")) - had
    if p.returncode or len(new) != 1:
        return ""
    return to + "/" + (aged(new.pop()) if old else new.pop()).stem


def answer(xid, text, carry=True, old=True):
    """The Mate that was asked writes its answer, and the box carries it back: the name of the carried message."""
    to, stem = xid.split("/")
    f = beasts / to / "talk" / "outbox" / f"{stem}.md"
    f.write_text(text)
    if old:
        clock[0] += 60
        os.utime(f, (clock[0], clock[0]))
    if not carry:
        return None
    had = {p for d in beasts.iterdir() for p in d.glob("talk/inbox/*.md")}
    den.deliver_answers()
    new = {p for d in beasts.iterdir() for p in d.glob("talk/inbox/*.md")} - had
    return [(aged(p) if old else p) for p in new][0] if len(new) == 1 else None


def person(name, text, old=True):
    f = beasts / name / "talk" / "inbox" / (den.post_message(beasts / name, text) + ".md")
    return (aged(f) if old else f).stem


view = lambda **k: den.grapevine(**k)
by = lambda xid: next((x for x in view()["exchanges"] if x["id"] == xid), None)


def tree(d):
    """Every file, folder and link below a folder with its time and fingerprint."""
    out = []
    for p in sorted(Path(d).rglob("*")):
        st = p.lstat()
        out.append((p.relative_to(d).as_posix(), st.st_mtime_ns, st.st_size, os.readlink(p) if p.is_symlink() else
                    hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""))
    return out


# ---------- nothing yet ----------
print("nothing yet")
ok(view() == {"exchanges": [], "more": False, "max_hops": 6, "stamp": den.grapevine_now()["stamp"]}, "a box without a Mate: no exchange, the limit of hand-offs, a mark")
concierge, nutrition, garden, study = (mate(n) for n in ("concierge", "nutrition", "garden", "study"))
bare = mate("bare", talk=False)
(beasts / "_household").mkdir()
(beasts / "_shared" / "talk" / "inbox").mkdir(parents=True)
(beasts / "_shared" / "AGENTS.md").write_text("x")
(beasts / "_shared" / "talk" / "inbox" / "20261225T100000Z-aaaa.md").write_text("From: nutrition\nHops: 1\n\nin no Mate's folder\n")
person("concierge", "Hallo")
person("concierge", "From the garden: what grows?\nHops: none")
(concierge / "talk" / "inbox" / "20261225T080000Z-b0b0.md").write_text("From: box\n\nThe box wrote its rules anew.\n")
ok(view()["exchanges"] == [] and den.grapevine_now()["fresh"] == [], "a Mate without a talk folder, the person's messages (one that begins with the word From), the box's own message, a folder that is no Mate: none of it is an exchange")
code, got = ask("GET", "/api/grapevine")
ok(code == 200 and got == view(), "the page's request gives the same")

# ---------- one exchange ----------
print("\none message and its answer")
mark = den.grapevine_now()["stamp"]
ok(den.grapevine_now()["stamp"] == mark, "the mark stays the same while nothing happens")
first = send("concierge", "nutrition", "Was gibt es **Mittwoch**?\n\n- schnell\n- ohne Fisch")
x = by(first)
ok(bool(first) and x and (x["from"], x["to"], x["q"], x["hops"], x["chain"]) == ("concierge", "nutrition", "Was gibt es **Mittwoch**?\n\n- schnell\n- ohne Fisch", 1, first),
   "a message sent with den-send: from, to, its own words without the header, the first hand-off, a chain of its own")
ok(x["a"] is None and x["ask"] is None and x["answered"] is None and x["q_cut"] is False and x["a_cut"] is False, "it is awaited")
ok(x["at"] == time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(clock[0])), "when: the time in the message's name, with its zone")
moved = den.grapevine_now()["stamp"]
ok(moved != mark, "the mark changed with the message")
(nutrition / "talk" / "outbox" / (first.split("/")[1] + ".md")).write_text("")
ok(by(first)["answered"] is None, "an answer file that is still empty: the answer is awaited")
answer(first, "Linsensuppe.\n", carry=False)
x = by(first)
ok(x["a"] == "Linsensuppe." and x["answered"] == time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(clock[0])) and den.grapevine_now()["stamp"] != moved,
   "the answer lies in the asked Mate's outbox: its words, its time, another mark, before the box has carried it")
moved = den.grapevine_now()["stamp"]
carried = answer(first, "Linsensuppe.\n")
x = by(first)
ok(carried and carried.parent == concierge / "talk" / "inbox" and den.message_head(carried) == {"from": "nutrition", "re": first.split("/")[1], "hops": "1"}
   and len(view()["exchanges"]) == 1 and x["a"] == "Linsensuppe." and den.grapevine_now()["stamp"] != moved, "carried back it is still one exchange, and the mark changed")
ok(x["answered"] == time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(clock[0])), "when it was answered: when the box carried it, by that message's name")
second = send("garden", "study", "Wie schreibt man Rhabarber?")
answer(second, "Mit h nach dem R.\nQUESTION: Soll ich üben lassen?\n")
x = by(second)
ok(x["a"] == "Mit h nach dem R." and x["ask"] == "Soll ich üben lassen?" and "QUESTION" not in json.dumps(view()), "a question inside an answer comes apart from it, and the mark for one is not passed on")
ok([y["id"] for y in view()["exchanges"]] == [second, first], "the newest first")
ok(ask("POST", "/api/grapevine", {})[0] == 404, "the path takes no change")

# ---------- chains ----------
print("\nchains of hand-offs")
one = send("concierge", "nutrition", "Plan das Fest.")
two = send("nutrition", "garden", "Was ist reif?", hops=1)
three = send("garden", "study", "Wann ist Vollmond?", hops=2)
other = send("study", "concierge", "Wie heißt der Hund?")
ok([by(i)["hops"] for i in (one, two, three, other)] == [1, 2, 3, 1] and {by(i)["chain"] for i in (one, two, three)} == {one} and by(other)["chain"] == other,
   "a Mate that is itself answering asks a third, and that one a fourth: the three belong to the exchange that began it, a message beside them does not")
answer(three, "Am Samstag.")
answer(two, "Feldsalat.")
four = send("nutrition", "study", "Reicht der für zwölf?", hops=2)
ok(by(four)["hops"] == 3 and by(four)["chain"] == one, "what a Mate asks after an answer came back goes on with the chain of that answer")
answer(one, "Der Plan steht.")
five = send("concierge", "garden", "Bitte ernten.", hops=1)
ok(by(five)["chain"] == one and by(first)["chain"] == first, "so does what the first Mate asks next; what was finished before stays a chain of its own")
ok(send("study", "garden", "Noch einer", hops=6) == "" and len(view()["exchanges"]) == 8, "after six hand-offs den-send refuses: there is nothing to show")
last = send("study", "garden", "Der sechste", hops=5)
ok(by(last)["hops"] == 6 and by(last)["chain"] == last and view()["max_hops"] == 6, "a hand-off whose step before is not to be found stands for itself, with its count")

# ---------- long, broken, hostile ----------
print("\nlong texts, broken files, links")
fits, long_ = send("concierge", "study", "ä" * den.GRAPE_TEXT), send("concierge", "study", "wort " * 9000)
answer(long_, "satz " * 9000)
ok(len(by(fits)["q"]) == den.GRAPE_TEXT and by(fits)["q_cut"] is False, "a text as long as the bound comes whole")
x = by(long_)
ok(len(x["q"]) <= den.GRAPE_TEXT and x["q_cut"] and len(x["a"]) <= den.GRAPE_TEXT and x["a_cut"], "a longer message and a longer answer are cut, and each says so")
inbox, outbox = garden / "talk" / "inbox", garden / "talk" / "outbox"
before = {y["id"] for y in view()["exchanges"]}
(outside / "secret.md").write_text("From: concierge\nHops: 1\n\nGEHEIM\n")
(inbox / "20261225T070000Z-0001.md").symlink_to(outside / "secret.md")
(inbox / "20261225T070001Z-0002.md").mkdir()
os.mkfifo(inbox / "20261225T070002Z-0003.md")
for i, head in enumerate(("From: ../../etc\nHops: 1", "From: garden\nHops: 1", "From: Someone Else\nHops: 1", "From: concierge\nRe: ../../outside/secret\nHops: 1", "Hops: 1", "From: ")):
    (inbox / f"20261225T0701{i:02d}Z-000a.md").write_text(head + "\n\nnichts\n")
(inbox / "notes.txt").write_text("From: concierge\n\nno message\n")
t0 = time.time()
ok({y["id"] for y in view()["exchanges"]} == before and time.time() - t0 < 5, "a link out of the folder, a folder and a pipe in place of a message, headers that name no other Mate, a file that is no message: passed over, and nothing waits")
(inbox / "20261225T070200Z-0b0b.md").write_bytes(b"From: concierge\nHops: abc\n\n\xff\xfe\x00kaputt \xc3")
x = by("garden/20261225T070200Z-0b0b")
ok(x and x["hops"] == 1 and "kaputt" in x["q"] and "\x00" not in x["q"], "broken bytes and a count that is no number: shown as far as it can be read")
with open(inbox / "20261225T070300Z-0c0c.md", "wb") as f:
    f.write(b"From: concierge\nHops: 1\n\n" + b"x" * 1000)
    f.truncate(400_000_000)
t0 = time.time()
x = by("garden/20261225T070300Z-0c0c")
ok(x and x["q_cut"] and len(x["q"]) <= den.GRAPE_TEXT and time.time() - t0 < 2, "a file of 400 MB: its first letters, at once")
(outbox / "20261225T070200Z-0b0b.md").symlink_to(outside / "secret.md")
(outbox / "20261225T070300Z-0c0c.md").mkdir()
ok(by("garden/20261225T070200Z-0b0b")["answered"] is None and by("garden/20261225T070300Z-0c0c")["answered"] is None and "GEHEIM" not in json.dumps(view()),
   "a link or a folder in place of an answer: the answer is awaited, and what the link leads to is nowhere")
(inbox / "von-hand.md").write_text("From: concierge\nHops: 2\n\nVon Hand gelegt.\n")
os.utime(inbox / "von-hand.md", (clock[0] - 500000, clock[0] - 500000))
ok(by("garden/von-hand")["at"] and view()["exchanges"][-1]["id"] == "garden/von-hand", "a message whose name has no time goes by its file's")
shutil.copytree(study, outside / "study")
(beasts / "elsewhere").symlink_to(outside / "study")
fake = mate("faraway", talk=False)
(fake / "talk").symlink_to(outside / "study" / "talk")
ok(not any(y["to"] in ("elsewhere", "faraway") for y in view()["exchanges"]) and {"elsewhere", "faraway"} & set(den.living()) == {"faraway"},
   "a Mate's folder that is a link, and a talk folder that is one: nothing is read through them")
(beasts / "elsewhere").unlink()
shutil.rmtree(fake)
for f in list(inbox.glob("20261225T07*")) + list(outbox.glob("20261225T07*")) + [inbox / "von-hand.md", inbox / "notes.txt"]:
    shutil.rmtree(f) if f.is_dir() and not f.is_symlink() else f.unlink()

# ---------- a Mate that is not here any more ----------
print("\nretired and deleted Mates")
to_study, from_study = send("concierge", "study", "Frage an study"), send("study", "nutrition", "Frage von study")
answer(to_study, "Antwort von study")
answer(from_study, "Antwort an study")
open_one = send("study", "garden", "Noch offen")
count = len(view()["exchanges"])
ok(ask("POST", "/api/agents/study/retire", {})[0] == 200 and not study.exists(), "(study goes into retirement)")
x, y, z = by(to_study), by(from_study), by(open_one)
ok(x and x["to"] == "study" and x["q"] is None and x["a"] == "Antwort von study" and x["at"] and x["answered"], "what it was asked lies with it: of that the answer that came back is shown, and that the question is not to be had")
ok(y and y["from"] == "study" and y["q"] == "Frage von study" and y["a"] == "Antwort an study" and z["answered"] is None, "what it asked a Mate that is here is shown whole, and what is open as awaited")
ok(not any(e["to"] == "study" and e["q"] is not None for e in view()["exchanges"]), "nothing is read out of the archive")
ask("POST", "/api/agents/study/restore", {})
ok(len(view()["exchanges"]) == count and by(to_study)["q"] == "Frage an study", "brought back, everything is as it was")
ask("POST", "/api/agents/study/delete", {"name": "study", "where": "here"})
ok(by(to_study)["q"] is None and by(from_study)["q"] == "Frage von study", "deleted, the same holds as for a retired one")

# ---------- how many ----------
print("\nhow many")
many = [send("garden", "nutrition", f"Nummer {i}") for i in range(den.GRAPE_SHOWN + 5)]
v = view()
ok(len(v["exchanges"]) == den.GRAPE_SHOWN and v["more"] is True and v["exchanges"][0]["id"] == many[-1] and [e["id"] for e in v["exchanges"]] == many[:-den.GRAPE_SHOWN - 1:-1],
   f"of many exchanges the newest {den.GRAPE_SHOWN}, in order, and that there are more")
ok([e["id"] for e in ask("GET", "/api/grapevine?n=2")[1]["exchanges"]] == many[:-3:-1] and ask("GET", "/api/grapevine?n=2")[1]["more"] is True, "?n=2 gives the newest two")
ok([len(ask("GET", f"/api/grapevine?n={n}")[1]["exchanges"]) for n in ("0", "9999", "x", "-3", "")] == [den.GRAPE_SHOWN] + [den.GRAPE_SHOWN] * 4, "any other number keeps to the bound")

# ---------- in a Mate's own conversation ----------
print("\nwhat a Mate asked others, in its own conversation")
for d in (nutrition, garden, concierge):
    for box in ("inbox", "outbox"):
        for f in (d / "talk" / box).glob("*.md"):
            f.unlink()
told = person("concierge", "Was kochen wir zum Fest?")
a1 = send("concierge", "nutrition", "Drei Ideen, bitte.")
a2 = send("concierge", "garden", "Was ist reif?")
clock[0] += 60
(concierge / "talk" / "outbox" / f"{told}.md").write_text("Ich habe die beiden gefragt.")
os.utime(concierge / "talk" / "outbox" / f"{told}.md", (clock[0], clock[0]))
answer(a1, "Suppe, Braten, Kuchen.")
a3 = send("nutrition", "garden", "Und Kräuter?", hops=1)
code, r = ask("GET", "/api/agents/concierge/talk")
sent = r["sent"]
ok(code == 200 and [s["id"] for s in sent] == [a2, a1] and [s["to"] for s in sent] == ["garden", "nutrition"] and sent[1]["q"] == "Drei Ideen, bitte." and [s["answered"] for s in sent] == [False, True],
   "what it asked others: to whom, the words, whether an answer is there; not what another Mate asked")
at = {i["id"]: i for i in r["talk"]}
ok(at[told]["at"] < sent[1]["at"] < sent[0]["at"] < at[told]["done"] < [i for i in r["talk"] if i["re"]][0]["at"], "every message, answer and hand-off has its time, so the page can put them in the order in which they happened")
ok([i["q"].strip() for i in r["talk"] if i["re"] == a1.split("/")[1]] == ["Suppe, Braten, Kuchen."], "what came back stands in the conversation itself")
ok([s["id"] for s in ask("GET", "/api/agents/nutrition/talk")[1]["sent"]] == [a3] and ask("GET", "/api/agents/garden/talk")[1]["sent"] == [], "each Mate's conversation has its own")
for i in range(55):
    person("concierge", f"Noch etwas {i}")
r = ask("GET", "/api/agents/concierge/talk")[1]
ok(len(r["talk"]) == 50 and r["sent"] == [], "a conversation of which only the newest fifty messages are shown has nothing older than those from the others either")

# ---------- in the state ----------
print("\nthe small part in the box's state")
ok(den.grapevine_now()["fresh"] == [], "messages of yesterday are not new")
now_, old = time.time(), clock[0]
q1 = send("concierge", "garden", "Neu", old=False)
person("garden", "Hallo Garten", old=False)
g = ask("GET", "/api/state")[1]["grapevine"]
ok(sorted(g) == ["fresh", "max_hops", "stamp"] and len(g["fresh"]) == 1 and {k: g["fresh"][0][k] for k in ("id", "kind", "from", "to")} == {"id": q1, "kind": "question", "from": "concierge", "to": "garden"}
   and 0 <= g["fresh"][0]["age"] <= 5 and "Neu" not in json.dumps(g), "a message of this moment: the exchange, that it is a question, from, to, its age; none of its words; the person's is not there")
answer(q1, "Ja.", old=False)
g = den.grapevine_now()
ok([(n["kind"], n["from"], n["to"], n["id"]) for n in g["fresh"] if n["kind"] == "answer"] == [("answer", "garden", "concierge", q1)], "its answer goes the other way and names the same exchange")
stem = lambda back: time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(time.time() - back))
for f in (garden / "talk" / "inbox").glob("*.md"):
    f.unlink()
for back in (55, 70, -120):
    (garden / "talk" / "inbox" / f"{stem(back)}-dddd.md").write_text("From: nutrition\nHops: 1\n\nx\n")
ages = [n["age"] for n in den.grapevine_now()["fresh"] if n["from"] == "nutrition"]
ok(len(ages) == 1 and 54 <= ages[0] <= 60, "only what is at most a minute old, and nothing that claims to come from the future")
for d in (garden, concierge):
    for f in (d / "talk" / "inbox").glob("*.md"):
        f.unlink()
for i in range(12):
    (garden / "talk" / "inbox" / f"{stem(12 - i)}-{i:04x}.md").write_text("From: nutrition\nHops: 1\n\nx\n")
g = den.grapevine_now()["fresh"]
ok(len(g) == den.GRAPE_NOTES and g[0]["id"].endswith("-000b") and [n["at"] for n in g] == sorted((n["at"] for n in g), reverse=True), f"of many new ones the newest {den.GRAPE_NOTES}")
text = ask("GET", "/api/report")[1]["text"]
ok("Suppe, Braten" not in text and "Drei Ideen" not in text, "the report for whoever helps has no word of it")

# ---------- nothing is stored, and what it costs ----------
print("\nnothing is stored; what a look costs")
was = tree(beasts), tree(conf)
view(), den.grapevine_now(), ask("GET", "/api/agents/concierge/talk"), ask("GET", "/api/grapevine?n=2")
ok((tree(beasts), tree(conf)) == was, "a look writes and changes nothing, in the Mates' folders and in the box's own")
for i in range(9):
    d = mate("mate" + "abcdefghi"[i])
    for k in range(700):
        s_ = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(old - k * 60))
        (d / "talk" / "inbox" / f"{s_}-{k:04x}.md").write_text("From: garden\nHops: 1\n\nx\n" if k % 7 == 0 else "Vom Menschen.\n")
        (d / "talk" / "outbox" / f"{s_}-{k:04x}.md").write_text("y\n")


def cost(f, n=5):
    best = 9.0
    for _ in range(n):
        t = time.perf_counter()
        f()
        best = min(best, time.perf_counter() - t)
    return best * 1000


cold = cost(view, 1)
warm, small = cost(view), cost(den.grapevine_now, 20)
print(f"     12 Mates, 6300 messages: the first look {cold:.0f} ms, the next {warm:.0f} ms; the part in the state {small:.1f} ms")
ok(len(view()["exchanges"]) == den.GRAPE_SHOWN and cold < 3000 and warm < 600 and small < 60, "with thousands of messages a look stays short, and the part that is asked every four seconds shorter still")

print(f"\nchecks: {checks[0]}  problems: {len(bad)}")
sys.exit(1 if bad else 0)
