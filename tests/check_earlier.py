# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try what stood in a child's window before it began a new conversation (ticket 39) without a box, a real AI program or a port: a
family with a pretend keeper, asked through the server's own handler. That the child empties its window as a grown-up does; that all
that stood there is kept, words and pictures; where it lies, and that neither the child nor its Mate, nor another grown-up, nor
somebody who has not signed in gets at it; that the admin reads it; that the child's day and its time for playing go on as they
were; that it goes after 60 days, when the admin empties the window, and with the Mate; what happens when it cannot be kept.
That no run of the Mate reaches the box's own folder, with real users and rights: tests/check_family.sh.
usage: python3 tests/check_earlier.py <apps/den folder> <empty scratch folder>
Nothing listens anywhere. Required at the end of the last line: "problems: 0"
"""
import base64, io, json, os, shutil, stat, sys, threading, time
from pathlib import Path

app, scratch = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
if scratch.exists() and any(scratch.iterdir()):
    sys.exit("the scratch folder must be empty")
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


def stopped(kind, e, tb):
    import traceback
    traceback.print_exception(kind, e, tb)
    print(f"FAIL the check stopped here: {kind.__name__}: {e}\n\nchecks: {checks[0]}  problems: {len(bad) + 1}", flush=True)


sys.excepthook = stopped
shift = [0.0]   # the box's clock can be put forward


class Clock:
    def __getattr__(self, name):
        return getattr(time, name)

    def time(self):
        return time.time() + shift[0]


class Conn:
    def close(self):
        pass


def keeper(req, fds=()):
    """As server/keeper.py answers, without users and rights."""
    if req["do"] == "way":
        return {"way": "landlock", "why": "", "rights": True}, Conn(), None
    if req["do"] == "person":
        (beasts / req["place"]).mkdir(exist_ok=True)
    elif req["do"] == "move":
        os.rename(beasts / req["mate"], beasts / req["place"] / req["mate"])
    return {}, Conn(), None


den.time, den.keeper = Clock(), keeper
den.installed = den.signed_in = lambda h: True
den.opencode_models = lambda refresh=True: ["opencode/deepseek-v4.1-flash-free"]
den.claude_models = lambda refresh=True: []
den.vibe_models = lambda small=False: []
den.model_window = lambda m, fetch=True: None
den.ts_status = lambda: {"available": False, "state": "missing"}
den.log = lambda *a: den.LOG.append(" ".join(str(x) for x in a))


class Wire:
    def __init__(self, data):
        self.r, self.w = io.BytesIO(data), io.BytesIO()

    def makefile(self, mode, *a, **k):
        return self.r if "r" in mode else self.w

    def sendall(self, b):
        self.w.write(b)


def ask(method, path, body=None, word=""):
    """(code, the answer as JSON or its bytes, its header lines)"""
    data = b"" if body is None else json.dumps(body).encode()
    head = {"Host": "localhost:7300", "Content-Length": len(data), **({"X-Den": "1", "Content-Type": "application/json"} if method == "POST" else {}), **({"Cookie": f"den={word}"} if word else {})}
    w = Wire((f"{method} {path} HTTP/1.1\r\n" + "".join(f"{k}: {v}\r\n" for k, v in head.items()) + "\r\n").encode() + data)
    den.H(w, ("127.0.0.1", 1), None)
    top, _, rest = w.w.getvalue().partition(b"\r\n\r\n")
    try:
        rest = json.loads(rest)
    except ValueError:
        pass
    return int(top.split()[1]), rest, top.decode()


get, post = lambda path, word="": ask("GET", path, None, word), lambda path, body, word="": ask("POST", path, body, word)


def mate(where):
    d = beasts / where
    for sub in ("talk/inbox", "talk/outbox", "work"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    (d / "AGENTS.md").write_text("x")
    (d / "ROLE.md").write_text("# x\n\n## Job\n\nHelps.\n")
    (d / "beast.toml").write_text('harness = "opencode"\nloop = false\n')
    for rel in den.NOTES:
        (d / rel).parent.mkdir(exist_ok=True)
        (d / rel).write_text("a note of the Mate\n")
    if den.persons():
        den.set_mate(where, {})
    return d


def holding(top, *words):
    """The files below that hold one of these words."""
    return [str(p) for p in top.rglob("*") if p.is_file() and not p.is_symlink() and any(w in p.read_bytes() for w in words)]


print("1. a box with one person has none of it")
mate("concierge")
post("/api/agents/concierge/message", {"text": "Hallo."})
r = get("/api/agents/concierge/talk")[1], get("/api/agents/concierge/earlier?id=x")[0], post("/api/agents/concierge/anew", {"notes": False})[0]
ok("earlier" not in r[0] and r[1:] == (404, 200) and not (conf / den.EARLIER).exists() and "earlier" not in json.dumps(get("/api/state")[1]["retired"]), "nothing is kept there, and nothing speaks of it", r)

den.become_family({"admin": {"name": "Paul", "pin": "1111"}, "name": "Mia", "kind": "child", "pin": "2222"})
den.add_person({"name": "Tom", "kind": "adult", "pin": "3333"}, "p1")
den.add_person({"name": "Ben", "kind": "child", "pin": "4444"}, "p1")
paul, mia, tom, ben = (den.remember(w, "", den.persons()[w]["pin"]) for w in ("p1", "p2", "p3", "p4"))
M, A = "@Mia/schule", "/api/agents/@Mia/schule/"
d = mate(M)
mate("@Mia/tiere")
mate("@Tom/reisen")
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
SVG = b'<svg xmlns="http://www.w3.org/2000/svg"><circle r="3"/></svg>'
SECRET = "Ich habe heute geschwindelt"


def answer(id_, text, m=M):
    (beasts / m / f"talk/outbox/{id_}.md").write_text(text + "\n")


def fill():
    """A conversation as a child has it. Returns the ids of its messages."""
    a = post(A + "message", {"text": SECRET, "pictures": [base64.b64encode(PNG).decode()]}, mia)[1]["id"]
    answer(a, "Danke, dass du es sagst.\n\nHier: work/bild/a.svg\n\nQUESTION: Magst du mehr erzählen?")
    b = post(A + "message", {"text": "Ich lese mit."}, paul)[1]["id"]
    answer(b, "Gut.")
    c = post(A + "message", {"text": "Und jetzt?"}, mia)[1]["id"]
    return [a, b, c]


print("\n2. a child begins a new conversation")
(d / "work/bild").mkdir()
(d / "work/bild/a.svg").write_bytes(SVG)
ids = fill()
(d / "talk/inbox/20260102T000000Z-0001.md").write_text("From: @Mia/tiere\nHops: 1\n\nWer hat heute Geburtstag?\n")
(d / "talk/inbox/20260102T000000Z-0002.md").write_text("From: @Mia/tiere\nHops: 1\n\nUnd morgen?\n")
answer("20260102T000000Z-0002", "Niemand.")
with den.small(den.LETTERS) as known:
    known[f"{M}/20260102T000000Z-0001"] = {"from": "@Mia/tiere", "hops": "1"}
    known[f"{M}/20260102T000000Z-0002"] = {"from": "@Mia/tiere", "hops": "1", "done": "carried"}
den.change_person("p2", {"messages": 2})
held = post(A + "message", {"text": "Das wartet bis morgen."}, mia)[1]
with den.playing("p2") as mine:
    mine["all"], mine["games"] = 600, {"x": 170}
shown = [x for x in get(A + "talk", mia)[1]["talk"] if x["id"] != "20260102T000000Z-0001"]
had = den.used("p2"), den.play_left("p2", "x"), {rel: (d / rel).read_text() for rel in den.NOTES}
ok(held.get("held") and len(shown) == 5 and had[0] == 2, "a conversation of five messages, one of them waiting for the next day, and the day is used up", (held, shown, had))
r = post(A + "anew", {"notes": True}, mia)
ok(r[:2] == (403, {"error": "admin"}) and len(get(A + "talk", mia)[1]["talk"]) == 6 and not (conf / den.EARLIER).exists(), "the notes are not hers to clear: nothing happens", r)
r = post(A + "anew", {"notes": False}, mia)
t = get(A + "talk", mia)[1]
ok(r[:2] == (200, {"ok": True}) and [x["id"] for x in t["talk"]] == ["20260102T000000Z-0001"] and t["anew"] is True, "she empties her window; another Mate's question that waits for its answer stays", (r, t))
ok(not list((d / "talk/outbox").glob("*.md")) and not (d / "talk/pictures").exists() and not den.kept(den.HELD) and not den.session_file(M).exists() and not [p for p in (d / ".git").rglob("*") if p.is_file() and "objects" in p.parts],
   "the messages, the answers, the pictures, what waited, what its program remembers and its history are gone, as for a grown-up")
ok({rel: (d / rel).read_text() for rel in den.NOTES} == had[2] and (d / "work/bild/a.svg").read_bytes() == SVG, "its notes and its work stay")
ok((den.used("p2"), den.play_left("p2", "x")) == had[:2] and post(A + "message", {"text": "Noch eine?"}, mia)[1].get("held") is True, "her day is used up as before, and so is her time for playing", (den.used("p2"), den.play_left("p2", "x")))
with den.small(den.HELD) as waits:
    waits.clear()
den.change_person("p2", {"messages": 1000})

print("\n3. the admin reads it")
t = get(A + "talk", paul)[1]
ok([x["n"] for x in t["earlier"]] == [5] and abs(t["earlier"][0]["at"] - time.time()) < 60 and set(t["earlier"][0]) == {"id", "at", "n"}, "the admin's look at that Mate names it: when, and how many messages", t.get("earlier"))
one = t["earlier"][0]["id"]
r = get(A + f"earlier?id={one}", paul)
x = {m["id"]: m for m in r[1]["talk"]}
ok(r[0] == 200 and [m["id"] for m in r[1]["talk"]] == [m["id"] for m in shown] and r[1]["n"] == 5, "opened, it has all five in their order", r)
ok([p["named"] for m in r[1]["talk"] for k in ("pics", "shows") for p in m.get(k, ())] == [p["path"] for m in shown for k in ("pics", "shows") for p in m.get(k, ())], "each picture says too how it was called")
strip = lambda m: {k: v for k, v in m.items() if k not in ("pics", "shows")}
ok([strip(m) for m in r[1]["talk"]] == [strip(m) for m in shown] and x[ids[0]]["q"] == SECRET and x[ids[0]]["ask"] == "Magst du mehr erzählen?" and x[ids[1]]["by"] == "Paul" and x[ids[2]]["a"] is None and x[held["id"]]["held"] is True,
   "word for word as it stood there: who wrote it, when, the Mate's question, one without an answer, one that waited", r[1]["talk"])
pics = [p["path"] for m in r[1]["talk"] for k in ("pics", "shows") for p in m.get(k, ())]
got = [get(A + f"earlier?id={one}&picture={p}", paul) for p in pics]
top = "\n".join(g[2] for g in got)
ok(len(pics) == 2 and got[0][1] == PNG and got[1][1] == SVG and "image/png" in got[0][2] and "image/svg+xml" in got[1][2] and top.count("sandbox") == 2 and top.count("no-store") == 2, "with its pictures, the one she sent and the one the Mate showed; no browser keeps them", (pics, got))
(d / "work/bild/a.svg").unlink()
ok(get(A + f"earlier?id={one}&picture={pics[1]}", paul)[0] == 200, "they are copies: what the Mate does with its own changes nothing")
r = [get(A + q, paul)[0] for q in ("earlier", "earlier?id=", "earlier?id=..", f"earlier?id={one}x", f"earlier?id={one}/../{one}", f"earlier?id={one}&picture=../talk.json", f"earlier?id={one}&picture=talk.json", f"earlier?id={one}&picture=9.png", f"earlier?id=..&picture={pics[0]}")]
ok(set(r) == {404} and get(f"/api/agents/@Tom/reisen/earlier?id={one}", paul)[0] == 404 and post(A + f"earlier?id={one}", {}, paul)[0] == 404, "no other name leads anywhere, no other Mate has it, and it can be read and nothing else", r)

print("\n4. nobody else, and no Mate")
want = f"earlier?id={one}"
r = {n: [get(A + q, w)[:2] for q in (want, want + "&picture=" + pics[0], "earlier")] for n, w in (("Mia", mia), ("Tom", tom), ("Ben", ben), ("nobody", ""), ("a wrong word", "0" * 64))}
ok(all(x == (403, {"error": "admin"}) for n in ("Mia", "Tom", "Ben") for x in r[n]) and all(x == (401, {"error": "signin"}) for n in ("nobody", "a wrong word") for x in r[n]), "the child, another grown-up, another child and who has not signed in are refused", r)
ok(get(A + "earlier?id=20260101T000000Z-0000-1", mia)[:2] == r["Mia"][0], "and not told whether there is one")
told = {n: [get(p, w)[1] for p in ("/api/state", A + "talk", "/api/grapevine", "/api/know", "/api/shared", A + "files", A + "skills", A + "pages")] for n, w in (("Mia", mia), ("Tom", tom))}
ok("earlier" not in json.dumps(told) and one not in json.dumps(told) and SECRET not in json.dumps(told), "nothing else that the page gives them speaks of it")
ok(told["Mia"][0]["me"]["keeps"] == den.EARLIER_DAYS == 60 and told["Mia"][0]["reads"] == ["Paul"], "but the child's page can tell her who can read it, and for how long")
box = conf / den.EARLIER
ok(holding(conf, SECRET.encode()) == [str(box / M / one / "talk.json")] and not holding(beasts, SECRET.encode(), PNG) and not holding(scratch / "home", SECRET.encode()), "it lies in the box's own folder, once, and nowhere in DENMATES", (holding(conf, SECRET.encode()), holding(beasts, SECRET.encode(), PNG)))
ok({stat.S_IMODE(p.stat().st_mode) for p in (box, box / "@Mia", box / M, box / M / one)} == {0o700} and stat.S_IMODE((box / M / one / "talk.json").stat().st_mode) == 0o600, "behind folders that only the box's own user opens")
opened = [post(A + "message", {"text": "Hallo noch mal."}, mia)[1]["id"] + ".md"]
sess = den.tick_prompt(den.agent_dir(M), opened, True)
ok(SECRET not in str(sess) and one not in str(sess) and den.EARLIER + "/" not in str(sess), "the next run of the Mate is told nothing of it", sess)
ok(not [ln for ln in den.LOG if SECRET in ln or "geschwindelt" in ln] and any("kept for the admin: 5 messages" in ln for ln in den.LOG), "the box's log says that it was kept, and no word of it", den.LOG)

print("\n5. more of them, and what a grown-up empties")
answer(opened[0][:-3], "Hallo!")
ok(post(A + "anew", {"notes": False}, mia)[0] == 200 and [x["n"] for x in get(A + "talk", paul)[1]["earlier"]] == [1, 5], "a second one stands above the first", get(A + "talk", paul)[1].get("earlier"))
ok(post(A + "anew", {"notes": False}, mia)[0] == 200 and len(den.earlier(M)) == 2, "an empty window is no conversation")
T = "/api/agents/@Tom/reisen/"
post(T + "message", {"text": "Wohin?"}, tom)
ok(post(T + "anew", {"notes": True}, tom)[0] == 200 and "earlier" not in get(T + "talk", paul)[1] and not den.earlier("@Tom/reisen"), "a grown-up's window is emptied for good, as ever")
many = [f"20260103T{i // 3600:02d}{i // 60 % 60:02d}{i % 60:02d}Z-0000" for i in range(450)]
for i, m in enumerate(many):
    (d / f"talk/inbox/{m}.md").write_text(f"Frage {i}\n")
    answer(m, f"Antwort {i}")
post(A + "anew", {"notes": False}, mia)
long_ = get(A + "earlier?id=" + den.earlier(M)[0]["id"], paul)[1]
ok(long_["n"] == 450 and [(m["q"].strip(), m["a"].strip()) for m in long_["talk"]] == [(f"Frage {i}", f"Antwort {i}") for i in range(450)], "a long one is kept whole, also what the page did not show any more", long_["n"])
room, den.EARLIER_PICTURES = den.EARLIER_PICTURES, len(PNG)
b64 = base64.b64encode(PNG).decode()
post(A + "message", {"text": "Zwei Bilder", "pictures": [b64, b64]}, mia)
post(A + "anew", {"notes": False}, mia)
den.EARLIER_PICTURES = room
x = get(A + "earlier?id=" + den.earlier(M)[0]["id"], paul)[1]["talk"][0]
ok([p["path"] for p in x["pics"]] == ["1.png", None] and x["q"] == "Zwei Bilder", "pictures over the bound are left out, and the page is told which", x)

print("\n6. when it cannot be kept, nothing goes")
c = fill()
real, before = den.write_file, len(den.earlier(M))


def full(path, *a, **k):
    if Path(path).name == "talk.json":
        raise OSError(28, "No space left on device")
    return real(path, *a, **k)


den.write_file = full
r = post(A + "anew", {"notes": False}, mia)
den.write_file = real
ok(r[0] == 500 and r[1]["code"] == "left" and [x["id"] for x in get(A + "talk", mia)[1]["talk"] if x["from"] is None] == c and len(den.earlier(M)) == before and not [p for p in (box / M).iterdir() if p.name.startswith(".new")] and not den.MOVING,
   "a full disk: the window stays as it was, the page is told, and nothing half is left", r)
(d / "work/bild/a.svg").write_bytes(SVG)
reads = den.picture
den.picture = lambda d_, rel: (_ for _ in ()).throw(PermissionError(13, "Permission denied")) if rel.startswith("work/") else reads(d_, rel)
r = post(A + "anew", {"notes": False}, mia)
den.picture = reads
x = get(A + "earlier?id=" + den.earlier(M)[0]["id"], paul)[1]["talk"][0]
ok(r[0] == 200 and x["pics"][0]["path"] == "1.png" and x["shows"][0]["path"] is None, "a picture that cannot be read keeps the words from nothing", x)

print("\n7. it goes")
n = len(den.earlier(M))
day = 86400
shift[0] = 59 * day
den.SWEPT[0] = 0.0
den.forget_old()
ok(len(get(A + "talk", paul)[1]["earlier"]) == n and len(list((box / M).iterdir())) == n and get(A + want, paul)[0] == 200, "after 59 days all of it is there", n)
shift[0] = 60 * day + 5
ok("earlier" not in get(A + "talk", paul)[1] and get(A + want, paul)[0] == 404 and get(A + f"{want}&picture={pics[0]}", paul)[0] == 404, "after 60 days the page has it no more")
(box / M / ".new-cut").mkdir()
den.SWEPT[0] = den.time.time() - 3500
den.forget_old()
ok(len(list((box / M).iterdir())) == n + 1, "the box looks once an hour")


def once(secs):
    raise SystemExit   # ends the thread after one round


shift[0] += 200
loop, den.time.sleep = threading.Thread(target=den.loop_thread, daemon=True), once
den.agents, keep = (lambda *a: []), den.agents
loop.start()
loop.join(20)
den.agents = keep
del den.time.sleep
ok(not list((box / M).iterdir()), "then, by itself, nothing of it is on the disk, nor what a write that was cut off left there", list((box / M).iterdir()))
shift[0] = 0.0
den.SWEPT[0] = 0.0
fill()
post(A + "anew", {"notes": False}, mia)
(box / M / ".new-now").mkdir()
den.forget_old()
ok(len(den.earlier(M)) == 1 and (box / M / ".new-now").exists(), "one that is being written this moment is left alone")
T = "/api/agents/@Mia/tiere/"
post(T + "message", {"text": "Was frisst ein Igel?"}, mia)
post(T + "anew", {"notes": False}, mia)
fill()
ok(post(A + "anew", {"notes": False}, paul)[0] == 200 and not (box / M).exists() and "earlier" not in get(A + "talk", paul)[1] and len(den.earlier("@Mia/tiere")) == 1, "when the admin empties the window, what was kept of that Mate goes too, and no other Mate's")
post(T + "retire", {}, paul)
r = get("/api/state", paul)[1]["retired"], get("/api/state", mia)[1]["retired"]
ok([x["earlier"] for x in r[0]] == [1] and "earlier" not in r[1][0] and len(den.earlier("@Mia/tiere")) == 1, "a Mate that rests keeps it, and the admin's list says so", r)
r = post(T + "delete", {"name": "@Mia/tiere", "where": "archive"}, mia)
ok(r[:2] == (403, {"error": "admin"}) and len(den.earlier("@Mia/tiere")) == 1, "the child does not delete its Mate: what the admin can still read would go with it", r)
r = post(T + "delete", {"name": "@Mia/tiere", "where": "archive"}, paul)
ok(r[0] == 200 and not (box / "@Mia/tiere").exists(), "deleted for good, it takes it along", r)
fill()
post(A + "anew", {"notes": False}, mia)
r = len(den.earlier(M)), post(A + "delete", {"name": M, "where": "here"}, paul)[0]
ok(r == (1, 200) and not (box / M).exists() and not holding(scratch, SECRET.encode()), "and so does one that is deleted without resting before: no word is left anywhere", (r, holding(scratch, SECRET.encode())))

print(f"\nchecks: {checks[0]}  problems: {len(bad)}")
sys.exit(1 if bad else 0)
