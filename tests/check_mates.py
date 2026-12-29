# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try the Mates among themselves (ticket 29, part 2b) without a box and without a real AI program: the Mates' door and the word
of a run; who writes to whom, for every pair of doors, of one person and of two; what a Mate is told of one that it may not
know; an answer that goes back, and one that does not since a door was closed meanwhile; messages a Mate laid into its own
inbox; the messages of a day, counted for whoever asked, what waits and what the next day does with it; the models of the
frame, whatever beast.toml says; the admin's words; the three levels of what the Mates know, for the Mates and at the page;
skills and fields shared and taken; new Mates: none, a wish, a number; the family's own Mate, to which everybody writes.
A run is a pretended one: it has a word as a real one has and asks what the box's commands ask. The keeper is a pretend one too, as
in tests/check_persons.py. Real runs, with users and a kernel that keep them in, are tried by tests/check_family.sh.
usage: python3 tests/check_mates.py <apps/den folder> <empty scratch folder>
Required at the end of the last line: "problems: 0"
"""
import contextlib, datetime, json, os, re, shutil, socket, subprocess, sys, threading, time
from pathlib import Path

app, scratch = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
if scratch.exists() and any(scratch.iterdir()):
    sys.exit("the scratch folder must be empty")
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
    print(("ok   " if cond else "FAIL ") + what + ("" if cond or said == "" else "   | " + " ".join(str(said).split())[:500]), flush=True)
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


PLACES = {}


def keeper(req, fds=()):
    if req["do"] == "person":
        os.makedirs(beasts / req["place"], exist_ok=True)
        PLACES[req["who"]] = req["place"]
    elif req["do"] == "move":
        os.rename(beasts / req["mate"], beasts / req["place"] / req["mate"])
    return {"way": "landlock", "why": "", "home": "/x", "uid": 52000 + int(req.get("who", "p0").replace("p", ""))}, Conn(), None


den.keeper, den.installed, den.signed_in = keeper, lambda h: h != "vibe", lambda h: True
den.opencode_models = lambda refresh=True: ["opencode/deepseek-v4.1-flash-free", "openai/gpt-5.5"]
den._CL_MODELS.update(at=time.time(), list=[{"value": "sonnet", "name": "Sonnet 5.6"}, {"value": "opus", "name": "Opus 5.6"}, {"value": "haiku", "name": "Haiku 5.5"}])
den.model_window = lambda m, fetch=True: None
den.log = lambda *a: den.LOG.append(" ".join(str(x) for x in a))
begun, given = den.now() - datetime.timedelta(hours=5), [0]


def message_id():      # each a second after the one before: two of one second have no order
    given[0] += 1
    return (begun + datetime.timedelta(seconds=given[0])).strftime("%Y%m%dT%H%M%SZ") + "-0000"


den.message_id = message_id


def quiet(name):
    d = den.agent_dir(name)
    den.set_loop(d, False)
    return d


def spawn(name):
    subprocess.run([str(app / "bin/den-spawn"), name, "claude", f"JOB-OF-{name}."], check=True, capture_output=True)


for name in ("concierge", "nutrition", "schule"):
    spawn(name)
den.save_settings({"language": "Deutsch"})
den.KNOW.add("schule", "Wir haben einen Hund.", beasts)
before_family = sorted(p.name for p in beasts.iterdir())
ok(den.deliver_answers() is None and den.know_news("schule", True, "claude")[0].count("shared by all Mates") == 1 and before_family == ["_household", "concierge", "nutrition", "schule"] and not den.WORDS and not den._DOOR,
   "a box with one person has no door for its Mates and no list, and its Mates are told what they always were", before_family)
den.become_family({"name": "Mia", "kind": "child", "pin": "2468", "doors": "all", "sees": "all", "messages": 0, "admin": {"name": "Paul", "pin": "1357"}})
den.add_person({"name": "Tom", "kind": "adult", "pin": "9753"}, "p1")
WHO = {"@Paul": "p1", "@Mia": "p2", "@Tom": "p3", "@Familie": "p0"}
for who, names in {"p2": ("rechnen", "malen"), "p3": ("reisen", "garten")}.items():
    for name in names:
        den.make_mate(who, name, "claude", f"JOB-OF-{name}.")
for name in list(den.mates()):
    quiet(name)


def door(name, to, **more):
    den.set_mate(name, dict({"door": to, "seen": True}, **more))


def frame(who, **what):
    den.change_person(who, what)


def begin(name, hops=0):
    """A run of this Mate, as person_run makes it: its word."""
    who = WHO[name.partition("/")[0]]
    word = os.urandom(32).hex()
    den.WORDS[word] = {"mate": name, "who": who, "uid": 52000 + int(who[1:]), "hops": hops, "asked": 0, "sent": 0}
    return word


def asked(name, *words, word=None, uid=None, hops=0):
    """What the box answers a run of this Mate: (code, everything it says)."""
    w = word or begin(name, hops)
    r = den.answered(json.dumps({"word": w, "do": list(words)}).encode(), den.WORDS[w]["uid"] if uid is None else uid)
    if not word:
        del den.WORDS[w]
    return r.get("code", 0), (r.get("out", "") + r.get("err", "")).strip()


def folder(name):
    """Where this address lies, a room too."""
    top, mate = den.lies(name)
    return beasts / top.relative_to(beasts) / mate


def asked_at(a, b):
    """Where a question of the Mate a to the Mate b lies: another person's asks in a room of its own there, but for the admin's and in the family's (ticket 46)."""
    return den.asks_in(b, WHO[a.partition("/")[0]]) or b if a.partition("/")[0] != b.partition("/")[0] else b


def inbox(name):
    d = folder(name) / "talk/inbox"
    return {p.stem: p.read_text() for p in sorted(d.glob("*.md"))} if d.is_dir() else {}


def answer(name, id_, text):
    (folder(name) / "talk/outbox").mkdir(parents=True, exist_ok=True)
    (folder(name) / "talk/outbox" / f"{id_}.md").write_text(text + "\n")


def clear():
    for f in (den.LETTERS, den.HELD, den.WISHES, conf / "day.json"):
        f.unlink(missing_ok=True)
    for name in [*den.mates(), *den.rooms()]:
        for box in ("inbox", "outbox"):
            shutil.rmtree(folder(name) / "talk" / box, ignore_errors=True)
            (folder(name) / "talk" / box).mkdir(parents=True, exist_ok=True)


# ---------- 1. the word ----------
print("1. the word of a run")
door("@Mia/rechnen", "all"), door("@Mia/malen", "all"), door("@Tom/reisen", "all"), door("@Tom/garten", "all")
w = begin("@Mia/rechnen")
ok(asked("", "send", "malen", "hi", word=w)[0] == 0 and [x.split("\n")[0] for x in inbox("@Mia/malen").values()] == ["From: rechnen"], "a run writes to another Mate of its person, and is named by its word", inbox("@Mia/malen"))
r = [asked("", "team", word=w, uid=u) for u in (52003, 52001, 1000, 0)]
ok(set(r) == {(4, "the box does not know this run.")}, "with the word of a run of Mia's another person's user gets nothing, nor den or root", r)
del den.WORDS[w]
ok(den.answered(json.dumps({"word": w, "do": ["team"]}).encode(), 52002) == {"err": "the box does not know this run.", "code": 4}, "nor anybody when that run has ended")
w = begin("@Mia/rechnen")
junk = [b"", b"{", b"[]", b"5", b"null", b'"x"', b"[" * 100_000, json.dumps({"word": w}).encode(), json.dumps({"word": w, "do": "team"}).encode()[:-1], json.dumps({"word": w, "do": [1]}).encode(), json.dumps({"word": w, "do": {"a": 1}}).encode(),
        json.dumps({"word": [w], "do": ["team"]}).encode(), json.dumps({"word": None, "do": []}).encode(), b"\xff\xfe" * 50, b'{"word": ' + b"9" * 5000 + b', "do": []}']
r = [den.answered(j, 52002) for j in junk]
ok(all(x.get("code") in (2, 4) and "err" in x for x in r), f"{len(junk)} requests that are none break nothing", r)
r = asked("", "exec", "id", word=w), asked("", word=w), asked("", "send", word=w), asked("", "skills", "from", "../../x", "field", "..", word=w), asked("", "spawn", "../x", "claude", "x", word=w), asked("", "away", "../x", word=w)
ok([x[0] for x in r] == [2, 2, 2, 3, 2, 1], "nor do words that no command has, or names that are paths", r)
r = asked("", "send", "malen", "a\x00b\ud800 c", word=w)
ok(r[0] == 0 and any("ab? c" in x for x in inbox("@Mia/malen").values()), "a text with signs that no file takes arrives without them", r)
r = [asked("", "send", "malen", "again", word=w)[0] for _ in range(30)]
ok(r.count(0) == den.SENDS_MOST - 1 and set(r[den.SENDS_MOST - 1:]) == {3}, "one run sends so many messages and no more", r)
r = [asked("", "team", word=w)[0] for _ in range(den.ASKS_MOST)]
ok(r[0] == 0 and r[-1] == 3, "and asks so often and no oftener", (r.count(0), r.count(3)))
ok(asked("@Mia/rechnen", "send", "malen", "x" * (den.SEND_MAX + 1))[0] == 3, "a message has a length that it can have")
del den.WORDS[w]
clear()

# ---------- 2. who writes to whom ----------
print("\n2. who writes to whom")
wrong = []
for a_door in den.DOORS:
    for b_door in den.DOORS:
        for b in ("malen", "@Tom/reisen"):
            door("@Mia/rechnen", a_door), door("@Mia/malen", b_door), door("@Tom/reisen", b_door)
            to = b if b.startswith("@") else "@Mia/" + b
            want = (a_door, b_door) == ("all", "all") if b.startswith("@") else "none" not in (a_door, b_door)
            clear()
            code, said = asked("@Mia/rechnen", "send", b, "hello")
            back = asked(to, "send", "@Mia/rechnen", "hello")[0]      # both ways or not at all
            if (code == 0, len(inbox(asked_at("@Mia/rechnen", to))) == 1, back == 0, len(inbox(asked_at(to, "@Mia/rechnen"))) == 1) != (want,) * 4 or b.startswith("@") and (inbox(to) or inbox("@Mia/rechnen")) or code == 0 and f"sent to {b}" not in said:
                wrong.append((a_door, b_door, b, code, back, said))
ok(not wrong, "every pair of doors, of one person and of two: both must be open, to all for another person's Mate, and it goes both ways or not at all; another person's asks in a room of its own", wrong)
door("@Mia/rechnen", "all"), door("@Mia/malen", "all"), door("@Tom/reisen", "all")
frame("p2", doors="mine")
r = asked("@Mia/rechnen", "send", "@Tom/reisen", "x")[0], asked("@Tom/reisen", "send", "@Mia/rechnen", "x")[0], asked("@Mia/rechnen", "send", "malen", "x")[0]
ok(r == (3, 2, 0) or r == (3, 3, 0), "a frame that the admin makes narrower closes the doors in it, whatever stands at the Mate", r)
frame("p2", doors="none")
ok(asked("@Mia/rechnen", "send", "malen", "x")[0] == 3, "down to nobody")
frame("p2", doors="all")
ok(asked("@Mia/rechnen", "send", "rechnen", "x") == (2, "that is you") and asked("@Mia/rechnen", "send", "malen", " ")[0] == 2 and asked("@Mia/rechnen", "send", "malen", "x", hops=den.MAX_HOPS)[0] == 3 and asked("@Mia/rechnen", "send", "malen", "x", hops=den.MAX_HOPS - 1)[0] == 0,
   "not to itself, nothing empty, and not after too many hand-offs")
clear()

# ---------- 3. who gets to know of whom ----------
print("\n3. who gets to know of whom")
looks, real = [], den.agent_dir
door("@Tom/garten", "mine", seen=False), door("@Tom/reisen", "mine"), door("@Mia/malen", "none", seen=False)
den.agent_dir = lambda name: looks.append(name) or real(name)
same = lambda words, names: {asked("@Mia/rechnen", *[w.replace("NAME", n) for w in words])[1].replace(n, "NAME") for n in names}
r = {" ".join(w): same(w, ("@Tom/garten", "@Tom/nix", "@Udo/nix", "malen", "nix", "_family", "@Tom/../@Tom/garten")) for w in (("send", "NAME", "hello"), ("skills", "from", "NAME"), ("skills", "from", "NAME", "field", "x"))}
ok(all(len(x) == 1 for x in r.values()) and "no such helper" in str(r["send NAME hello"]), "a hidden Mate, of another person or one's own, is answered as a name that is not there", r)
ok(set(looks) == {"@Mia/rechnen"}, "and before any look at its folder, so it takes no longer", set(looks))
den.agent_dir = real
r = asked("@Mia/rechnen", "send", "@Tom/reisen", "hello")
ok(r[0] == 3 and "takes no message from you" in r[1], "of one that is seen and closed it is told that it is closed", r)
frame("p2", sees="own")
r = asked("@Mia/rechnen", "send", "@Tom/reisen", "hello")
ok(r[0] == 2 and "no such helper" in r[1], "but not in a frame that sees only its own burrow", r)
door("@Tom/reisen", "all")
t = asked("@Mia/rechnen", "team")[1]
ok("reisen" not in t and asked("@Mia/rechnen", "send", "@Tom/reisen", "hello")[0] == 0, "there an open one is not listed; the admin opened the doors, so who knows its name reaches it", t)
frame("p2", sees="all")
t = asked("@Mia/rechnen", "team")[1].split("\n")
ok({x.partition(":")[0] for x in t[:-1]} == {"@Familie/nutrition", "@Paul/concierge", "@Paul/schule", "concierge", "rechnen", "@Tom/reisen"} and "@Tom/reisen: a Mate of Tom. Ask it what it does." in t and "JOB-OF-reisen" not in str(t) and "rechnen: JOB-OF-rechnen. (you)" in t,
   "den-team lists those it writes to, its own person's with their job, the others' without", t)
door("@Mia/malen", "none")
t = [asked("@Mia/malen", *w)[1] for w in (("team",), ("send", "rechnen", "x"), ("send", "nix", "x"), ("send", "@Tom/reisen", "x"), ("away",))]
ok(not re.search("rechnen|Tom|Paul|nutrition", " ".join(t)) and t[1] == t[2] == t[3], "a Mate that writes to nobody is told of nobody", t)
r = asked("@Mia/rechnen", "send", "malen", "hello")
ok(r[0] == 3 and "malen takes no message" in r[1], "and one of its own person's, that is not hidden, hears that its door is closed", r)
s = {a["name"]: a for a in den.agents()}
ok(set(s["@Mia/rechnen"]["talks"]) == {"@Mia/concierge", "@Familie/nutrition", "@Paul/concierge", "@Paul/schule", "@Tom/reisen"} and s["@Mia/malen"]["talks"] == [], "the page is told whom each writes to now", (s["@Mia/rechnen"]["talks"], s["@Mia/malen"]["talks"]))
door("@Mia/malen", "mine")
clear()

# ---------- 4. the answer ----------
print("\n4. the answer goes back, or not")


def question(a, b, text="q"):
    before = set(inbox(asked_at(a, b)))
    code, said = asked(a, "send", den.called(a, b), text)
    assert code == 0, said
    return (set(inbox(asked_at(a, b))) - before).pop()


ROOM = "@Tom/reisen~p2"
m = question("@Mia/rechnen", "@Tom/reisen")
den.deliver_answers()
ok(not inbox("@Mia/rechnen"), "nothing goes back before there is an answer")
answer(ROOM, m, "ANSWER-1")
den.deliver_answers(), den.deliver_answers()
ok(list(inbox("@Mia/rechnen").values()) == [f"From: @Tom/reisen\nRe: {m}\nHops: 1\n\nANSWER-1\n"], "the answer goes back once, to the Mate that asked", inbox("@Mia/rechnen"))
v = [den.grapevine(None, p)["exchanges"] for p in ("@Mia", "@Tom", "@Paul", None)]
ok([len(x) for x in v] == [1, 1, 0, 1] and v[0][0]["a"] == "ANSWER-1" and v[0][0]["from"] == "@Mia/rechnen", "both persons see it in the Flurfunk, the admin all, a third person nothing", v)
for how, close in {"its own person closed the door of the one that asked": lambda: door("@Mia/rechnen", "mine"), "the other person closed theirs": lambda: door("@Tom/reisen", "none"),
                   "the admin made the frame narrower": lambda: frame("p2", doors="mine")}.items():
    clear()
    m = question("@Mia/rechnen", "@Tom/reisen")
    answer(ROOM, m, "ANSWER-2")
    close()
    den.deliver_answers()
    first = inbox("@Mia/rechnen")
    v = json.dumps(den.grapevine(None, "@Mia"))
    door("@Mia/rechnen", "all"), door("@Tom/reisen", "all"), frame("p2", doors="all")
    den.deliver_answers()
    ok(not first and not inbox("@Mia/rechnen") and "ANSWER-2" not in v, f"it does not when meanwhile {how}, nor later when it is open again, and the Flurfunk does not show it", (first, inbox("@Mia/rechnen"), v[:300]))
ok(den.grapevine(None, "@Mia")["exchanges"][0].get("closed") is True, "the page is told that it was closed")
clear()
m = question("@Mia/rechnen", "@Tom/reisen")
answer(ROOM, m, "ANSWER-3")
den.AWAY.retire("rechnen", beasts / "@Mia")
den.deliver_answers()
den.AWAY.restore("rechnen", beasts / "@Mia")
none = dict(inbox("@Mia/rechnen"))
den.deliver_answers()
ok(not none and "ANSWER-3" in str(inbox("@Mia/rechnen")), "an asker that is retired gets it when it is back")
clear()
for who in ("@Mia/malen", "@Tom/reisen", "box", "@Mia/rechnen"):      # a Mate lays into its own folder a question that nobody asked, and its answer
    (beasts / "@Mia/rechnen/talk/inbox" / f"20260101T000000Z-{len(who):04}.md").write_text(f"From: {who}\nHops: 1\n\nFORGED\n")
    answer("@Mia/rechnen", f"20260101T000000Z-{len(who):04}", "FORGED-ANSWER")
den.deliver_answers()
v = json.dumps([den.grapevine(), den.talk(den.agent_dir("@Mia/rechnen")), den.grapevine_now()])
ok(not inbox("@Mia/malen") and not inbox("@Tom/reisen") and den.grapevine()["exchanges"] == [] and '"from": "@' not in v, "a message that a Mate laid into its own inbox under another's name is nobody's: its answer goes nowhere, and it is in no Flurfunk", v[:300])
clear()

# ---------- 5. the day ----------
print("\n5. the messages of a day")
today = [datetime.date(2026, 12, 26)]
den.today = lambda: today[0]
write = lambda name, text, who: den.mate_change(name, "message", {"text": text}, who)
frame("p2", messages=2)
r = [write("@Mia/rechnen", f"M{i}", "p2") for i in range(3)]
ok([x[1] for x in r] == [200] * 3 and [x[0].get("held") for x in r] == [None, None, True] and len(inbox("@Mia/rechnen")) == 2, "two a day: the third is taken, and waits outside of the Mate's folder", r)
t = den.talk(den.agent_dir("@Mia/rechnen"))
ok([(x["q"].strip(), bool(x.get("held"))) for x in t] == [("M0", False), ("M1", False), ("M2", True)] and den.me("p2")["used"] == 2 and den.family_view()["persons"]["p2"]["used"] == 2, "the page shows it with why, and how much is used up", t)
r = write("@Mia/malen", "elsewhere", "p2")[0], write("@Mia/malen", "from Paul", "p1")[0], write("@Tom/reisen", "T", "p3")[0]
ok(r[0].get("held") and not r[1].get("held") and not r[2].get("held"), "the day is the person's, for all of its Mates; nobody else waits", r)
d = den.agent_dir("@Mia/rechnen")
den.set_loop(d, True)
state = lambda name: next(a for a in den.agents() if a["name"] == name)["state"]
ok(state("@Mia/rechnen") == "work" and den.take("@Mia/rechnen", d) and den.day()["p2"] == [2, 1, 0], "a run is counted when it starts")
for m in inbox("@Mia/rechnen"):
    answer("@Mia/rechnen", m, "ok")
ok(state("@Mia/rechnen") == "day", "with those answered the Mate says that it waits for the next day", state("@Mia/rechnen"))
den.lay_held()
ok(len(inbox("@Mia/rechnen")) == 2, "and nothing is laid today")
(beasts / "@Mia/rechnen/talk/inbox/20260101T000000Z-0009.md").write_text("to myself\n")
ok(den.take("@Mia/rechnen", d) and not den.take("@Mia/rechnen", d) and state("@Mia/rechnen") == "day", "a Mate that writes to itself has as many runs as its person has messages, and then waits")
today[0] += datetime.timedelta(days=1)
den.lay_held()
ok(len(inbox("@Mia/rechnen")) == 4 and any("M2" in x for x in inbox("@Mia/rechnen").values()) and den.kept(den.HELD) == {} and den.day()["p2"][0] == 2 and any("elsewhere" in x for x in inbox("@Mia/malen").values()), "the next day what waited is laid, and counts for that day", (den.day(), den.kept(den.HELD)))
write("@Mia/rechnen", "M5", "p2")
frame("p2", messages=0)
den.lay_held()
ok(any("M5" in x for x in inbox("@Mia/rechnen").values()), "when the admin takes the limit away it comes at once")
frame("p2", messages=1)
r = [write("@Mia/rechnen", f"N{i}", "p2") for i in range(den.HELD_MOST + 3)]
ok(r[-1] == ({"error": "day"}, 429) and len(den.kept(den.HELD)) == den.HELD_MOST and write("@Mia/rechnen", "x" * (den.TALK_MAX + 1), "p2")[1] == 413, "only so many wait, and none that is too long", r[-1])
clear()

frame("p1", messages=2), frame("p3", messages=2)
frame("p3", messages=1)
t = den.agent_dir("@Tom/reisen")
den.set_loop(t, True)
a = [question("@Paul/schule", "@Tom/reisen", f"Q{i}") for i in range(2)]
r = asked("@Paul/schule", "send", "@Tom/reisen", "Q2")
ok(r[0] == 3 and "used up" in r[1] and den.day() == {"day": str(today[0]), "p1": [2, 0, 0]}, "a question to another person's Mate counts for whoever asks, and is refused when that day is used up", (r, den.day()))
ok(asked("@Paul/schule", "send", "concierge", "x")[0] == 0 and den.day()["p1"][0] == 2, "one to a Mate of the same person does not")
ok(den.take("@Tom/reisen", t) and den.day()["p1"][1] == 1 and "p3" not in den.day(), "and so does the run that answers it", den.day())
den.give_back("@Tom/reisen")
ok(den.day()["p1"][1] == 0 and den.take("@Tom/reisen", t) and den.day()["p1"][1] == 1, "a run that asked no model is given back", den.day())
ok(den.take("@Tom/reisen", t) and den.day()["p3"][1] == 1, "but only once: a Mate that takes its answer away again runs on its own person's day", den.day())
ok(not den.take("@Tom/reisen", t) and state("@Tom/reisen") == "day", "and then waits", den.day())
clear()
write("@Tom/reisen", "T1", "p3"), den.take("@Tom/reisen", t)
question("@Paul/schule", "@Tom/reisen")
ok(state("@Tom/reisen") == "day", "where a message of its own person waits too, a question of another does not pay for that")
frame("p1", messages=0), frame("p3", messages=0)
clear()

# ---------- 6. the frame at the run ----------
print("\n6. what a run is made of")
tasks, sent = [], []


def run_harness(harness, prompt, cwd, **k):
    tasks.append(prompt)
    sent.append((harness, k.get("model"), k.get("session")))
    for m in den.open_messages(cwd):
        if not ANSWERS.get("none"):
            answer(den.address(cwd), m[:-3], "ANSWERED")
    return dict({"ok": True, "text": "LAST-WORDS", "usd": 0, "secs": 1, "run": "", "session_id": "s1", "model": "claude-x", "context_tokens": 5}, **{k: v for k, v in ANSWERS.items() if k != "none"})


ANSWERS, real_run, den.run_harness = {}, den.run_harness, run_harness


def tick(name, text="hello", who=None):
    write(name, text, who or WHO[name.partition("/")[0]])
    den.tick(name, "claude", den.agent_dir(name))
    return tasks[-1], sent[-1]


toml = lambda name, text: (beasts / name / "beast.toml").write_text(text)
entry = lambda name: next(a for a in den.agents() if a["name"] == name)
frame("p2", models=["claude:sonnet", "vibe:", "opencode:"])
want = {'harness = "claude"\nmodel = "sonnet"': (("claude", "sonnet"), None), 'harness = "claude"\nmodel = "opus"': (("claude", "sonnet"), {"harness": "claude", "model": "sonnet"}),
        'harness = "claude"': (("claude", "sonnet"), {"harness": "claude", "model": "sonnet"}), 'harness = "opencode"\nmodel = "openai/gpt-5.5"': (("opencode", "opencode/deepseek-v4.1-flash-free"), {"harness": "opencode", "model": ""}),
        'harness = "vibe"': (("claude", "sonnet"), {"harness": "claude", "model": "sonnet"}), 'harness = "bash"\nmodel = "x y"': (("claude", "sonnet"), {"harness": "claude", "model": "sonnet"})}
got = {}
for text in want:
    toml("@Mia/rechnen", text + "\n")
    got[text] = (tick("@Mia/rechnen")[1][:2], entry("@Mia/rechnen")["instead"])
del want['harness = "vibe"'], got['harness = "vibe"']      # Vibe is not installed here: in the frame, and not offered
ok(got == want, "whatever a Mate writes into its beast.toml, the run asks what the frame names, and the page is told what runs instead", got)
# which one it takes (ticket 48): whatever order the admin named them in, of its own program the model that is set for the service, then
# the first of the service's list. Looked at for each run: what is taken away is asked no more, what comes back is the Mate's again
shown = den.listed("claude")
ok(shown[:1] != ["haiku"] and {"opus", "sonnet", "haiku"} <= set(shown), "the pretend service lists what the next checks need", shown)
toml("@Mia/rechnen", 'harness = "claude"\nmodel = "opus"\n')
ran = lambda: (tick("@Mia/rechnen")[1][:2], entry("@Mia/rechnen")["instead"])
frame("p2", models=["opencode:", "claude:haiku", "claude:sonnet", "claude:opus"])
got = [ran()]
frame("p2", models=["opencode:", "claude:haiku", "claude:sonnet"]); got.append(ran())
frame("p2", models=["opencode:", "claude:haiku"]); got.append(ran())
frame("p2", models=["opencode:", "claude:haiku", "claude:opus"]); got.append(ran())
of = lambda m: (("claude", m), {"harness": "claude", "model": m})
ok(got == [(("claude", "opus"), None), of("sonnet"), of("haiku"), (("claude", "opus"), None)], "a model taken away: the next run asks the first that is left, and its own again when it is back", got)
frame("p2", models=["claude:sonnet", "claude:haiku"]); set_ = den.settings()["claude_model"]
den.save_settings({"claude_model": "haiku"}); got = [ran()]
toml("@Mia/rechnen", 'harness = "claude"\n'); got.append(ran())
den.save_settings({"claude_model": set_})
ok(got == [of("haiku"), of("haiku")], "the model that is set for the service comes first where it is named", got)
frame("p2", models=["claude:haiku"]); toml("@Mia/rechnen", 'harness = "opencode"\n')
r = den.mate_change("@Mia/rechnen", "model", {"model": "haiku"}, "p2")
ok(r[1] == 200 and {k: den.beast_conf(den.agent_dir("@Mia/rechnen")).get(k) for k in ("harness", "model")} == {"harness": "claude", "model": "haiku"} and entry("@Mia/rechnen")["instead"] is None, "a Mate whose program is not in the frame is put on the other one with the model that is chosen there", r)
ok(den.mate_change("@Mia/rechnen", "model", {"model": "opus"}, "p2")[1] == 403, "and still on none that the frame does not name")
frame("p2", models=["vibe:", "claude:gone"])
n = len(sent)
den.set_loop(den.agent_dir("@Mia/rechnen"), True)
write("@Mia/rechnen", "x", "p2")
ok(entry("@Mia/rechnen")["state"] == "frame" and den.mate_now(den.agent_dir("@Mia/rechnen"))["state"] == "frame" and len(sent) == n, "where nothing of the frame is offered here no run starts, and the state says so", entry("@Mia/rechnen"))
frame("p2", models=[])
toml("@Mia/rechnen", 'harness = "claude"\nmodel = "sonnet"\nloop = false\n')
a, b = tick("@Mia/rechnen")[1], tick("@Mia/rechnen")[1]
toml("@Mia/rechnen", 'harness = "claude"\nmodel = "opus"\nloop = false\n')
c = tick("@Mia/rechnen")[1]
ok((b[2], c) == ("s1", ("claude", "opus", None)), "a conversation goes on, and begins anew when the Mate itself wrote down another model", (a, b, c))

frame("p2", words="")
den.session_file("@Mia/rechnen").unlink()
t = [tick("@Mia/rechnen")[0]]
frame("p2", words="Keine Gruselgeschichten.")
t += [tick("@Mia/rechnen")[0], tick("@Mia/rechnen")[0]]
frame("p2", words="Um acht ist Schluss.")
t += [tick("@Mia/rechnen")[0]]
den.session_file("@Mia/rechnen").unlink()
t += [tick("@Mia/rechnen")[0]]
frame("p2", words="")
t += [tick("@Mia/rechnen")[0], tick("@Mia/rechnen")[0]]
w = [("Gruselgeschichten" in x, "acht ist Schluss" in x, "Paul, who looks after this box, says" in x, "holds no longer" in x, "The person you work for is Mia, a child." in x) for x in t]
ok(w == [(False, False, False, False, True), (True, False, True, False, False), (False,) * 5, (False, True, True, False, False), (False, True, True, False, True), (False, False, False, True, False), (False,) * 5],
   "the admin's words come at a fresh start and when they change, as the admin's; when they are gone that is said", w)
toml("@Mia/rechnen", 'harness = "opencode"\nloop = false\n')
frame("p2", words="Keine Gruselgeschichten.")
t = tick("@Mia/rechnen")[0]
ok(t.startswith(den.TICK_PROMPT) and "Gruselgeschichten" in t, "also on a program that is handed nothing else at a fresh start", t[-300:])
frame("p2", words="")
r = tick("@Tom/reisen")[0]
ok("Gruselgeschichten" not in r and "The person you work for is Tom." in r, "and only to that person's Mates")

# short answers (ticket 39, row 4): a child's from the start, said once and again when it changes
toml("@Mia/rechnen", 'harness = "claude"\nloop = false\n')
den.session_file("@Mia/rechnen").unlink(missing_ok=True)
t = [tick("@Mia/rechnen")[0], tick("@Mia/rechnen")[0]]
frame("p2", short=False)
t += [tick("@Mia/rechnen")[0], tick("@Mia/rechnen")[0]]
frame("p2", short=True, words="Keine Gruselgeschichten.")
t += [tick("@Mia/rechnen")[0]]
frame("p2", words="Um acht ist Schluss.")
t += [tick("@Mia/rechnen")[0]]
frame("p2", words="")
t += [tick("@Mia/rechnen")[0]]
w = [("How you answer Mia: at most three short sentences" in x, "as long again" in x, "looks after this box, says" in x, "holds no longer" in x) for x in t]
ok(w == [(True, False, False, False), (False,) * 4, (False, True, False, False), (False,) * 4, (True, False, True, False), (False, False, True, False), (False, False, False, True)],
   "a child's Mates are told to answer shortly: at a fresh start, when it changes, and not with every message; the admin's words beside it, each by itself", w)
s = json.loads(den.session_file("@Mia/rechnen").read_text())
den.write_file(den.session_file("@Mia/rechnen"), json.dumps(dict(s, words="")))
ok("How you answer Mia" in tick("@Mia/rechnen")[0], "a conversation from before this version is told too")
ok("How you answer" not in tick("@Tom/reisen")[0] and "How you answer" not in den.frame_words(den.agent_dir("@Tom/reisen"), None)[0], "a grown-up's Mates are not, as they come")
frame("p3", short=True)
f = den.frame_words(den.agent_dir("@Familie/nutrition"), None)
ok("How you answer Tom" in den.frame_words(den.agent_dir("@Tom/reisen"), None)[0] and "How you answer Mia or Tom:" in f[0], "a grown-up's on the admin's word; a Mate of the whole family answers those so for whom it is set", f)
frame("p3", short=False)
ok("How you answer Mia:" in den.frame_words(den.agent_dir("@Familie/nutrition"), f[1])[0], "and is told when that changes")

clear()
ANSWERS.update(none=True)
a = question("@Paul/schule", "@Tom/reisen", "asked by Paul's")
write("@Tom/reisen", "Tom's own", "p3")
own, out = next(m for m in inbox("@Tom/reisen") if m != a), lambda m: (lambda p: p.read_text() if p.exists() else "")(beasts / f"@Tom/reisen/talk/outbox/{m}.md")
den.tick("@Tom/reisen", "claude", den.agent_dir("@Tom/reisen"))
ok("LAST-WORDS" in out(own) and not out(a), "when a run had messages of its own person too and wrote no answer, what it said last goes to that person and not to another one's Mate", (out(own), out(a)))
den.tick("@Tom/reisen", "claude", den.agent_dir("@Tom/reisen"))
ok("LAST-WORDS" in out(a), "alone in its run, it is its answer, as in a box with one person", out(a))
two = [question("@Paul/schule", "@Tom/reisen", "one"), question("@Paul/schule", "@Tom/reisen", "two")]
den.tick("@Tom/reisen", "claude", den.agent_dir("@Tom/reisen"))
ok(sorted(bool(out(m)) for m in two) == [False, True] and "LAST-WORDS" not in out(two[0]) + out(two[1]), "of two such questions one is told that it did not work: no run goes round and round", [out(m) for m in two])
clear()
a = question("@Paul/schule", "@Tom/reisen", "asked by Paul's")
ANSWERS.update(ok=False, text="SECRET-TRACE of Tom")
den.tick("@Tom/reisen", "claude", den.agent_dir("@Tom/reisen"))
r = (beasts / f"@Tom/reisen/talk/outbox/{a}.md").read_text()
ok(r.strip() and "SECRET-TRACE" not in r, "of a run that failed it is told that, and not what the program said", r)
clear()
a = question("@Mia/rechnen", "@Tom/reisen", "asked by Mia")
answer(ROOM, a, "x")
den.deliver_answers()
write("@Mia/rechnen", "her own", "p2")
[den.tick("@Mia/rechnen", "claude", den.agent_dir("@Mia/rechnen")) for _ in range(2)]
ok(den.open_messages(den.agent_dir("@Mia/rechnen")) == [], "and a Mate with an answer and a message open comes to an end with both, also when each run fails", den.open_messages(den.agent_dir("@Mia/rechnen")))
ANSWERS.clear()
clear()
a = question("@Paul/schule", "@Tom/reisen")
h = [den.head_of(den.agent_dir("@Tom/reisen"), a + ".md")["hops"]]
(beasts / f"@Tom/reisen/talk/inbox/{a}.md").write_text("From: @Paul/schule\nHops: 0\n\nq\n")      # its own copy, changed
env = []
den.run_harness = lambda harness, prompt, cwd, **k: env.append(k["extra_env"]) or run_harness(harness, prompt, cwd, **k)
den.tick("@Tom/reisen", "claude", den.agent_dir("@Tom/reisen"))
ok(h == ["1"] and env[0]["DEN_HOPS"] == "1", "how often a thing was handed on the box knows from its list, whatever the Mate makes of the file", (h, env))
den.run_harness = run_harness
clear()

# ---------- 7. what the Mates know ----------
print("\n7. what the Mates know: all, my Mates, only one")
K = den.KNOW
r = asked("@Mia/rechnen", "know", "Mia mag keine Pilze.")
ok(r[0] == 0 and r[1].startswith("noted for the Mates of your person: - (my Mates) ") and "Pilze" in (beasts / "@Mia/_household/about.md").read_text() and "Pilze" not in (beasts / "_household/about.md").read_text(), "a note of a Mate is for its person's Mates", r)
sees = lambda text, names=("@Mia/rechnen", "@Mia/malen", "@Mia/concierge", "@Tom/reisen", "@Paul/schule", "@Familie/nutrition"): [n for n in names if text in asked(n, "know")[1]]
ok(sees("Pilze") == ["@Mia/rechnen", "@Mia/malen", "@Mia/concierge"], "and only those have it", sees("Pilze"))
door("@Mia/malen", "none")
ok("@Mia/malen" in sees("Hund") and len(sees("Hund")) == 6, "what was known before the family every Mate knows, also one that writes to nobody", sees("Hund"))
ok(" schule:" not in asked("@Tom/reisen", "know")[1] and "@Paul: Wir haben einen Hund." in asked("@Tom/reisen", "know")[1], "under a person's name, not under that of a Mate that may be hidden")
v = den.know_levels("p2", "p2")
e = next(x for x in v["entries"] if "Pilze" in x["text"])
ok((e["level"], e["who"], e["can"]) == ("mine", "rechnen", True) and [(x["level"], x["who"], x["can"]) for x in v["entries"] if "Hund" in x["text"]] == [("all", "", False)] and v["where"] == ["@Mia", "_household", "about.md"], "the page shows who knows each note, and what this person may change", v)
ok([x["who"] for x in den.know_levels("p1", "p1")["entries"] if "Hund" in x["text"]] == ["schule"] and not any("Pilze" in x["text"] for x in den.know_levels("p1", "p1")["entries"] + den.know_levels("p3", "p3")["entries"]), "the admin's own notes are the admin's; Mia's are not among Tom's")
r = den.know_give({"id": e["id"], "to": "all"}, "p2", "p2")
ok(r[1] == 200 and len(sees("Pilze")) == 6 and "Pilze" not in (beasts / "@Mia/_household/about.md").read_text() and "@Mia: Mia mag keine Pilze." in asked("@Tom/reisen", "know")[1], "the person gives it to all: every Mate has it, under the person's name", r)
e = next(x for x in r[0]["entries"] if "Pilze" in x["text"])
r = den.know_give({"id": e["id"], "remove": True}, "p3", "p3"), den.know_give({"id": e["id"], "text": "x"}, "p3", "p3"), den.know_give({"id": e["id"], "to": "mine"}, "p3", "p3")
ok({x[1] for x in r} == {403} and len(sees("Pilze")) == 6, "another person does not change it", [x[1] for x in r])
r = den.know_give({"id": e["id"], "to": "@Mia/malen"}, "p2", "p2")
ok(r[1] == 200 and sees("Pilze") == ["@Mia/malen"] and "(only you)" in asked("@Mia/malen", "know")[1], "given to one Mate, only that one has it, in its own folder", (r[1], sees("Pilze")))
e = next(x for x in r[0]["entries"] if "Pilze" in x["text"])
ok(e["level"] == "@Mia/malen" and "Pilze" in (beasts / "@Mia/malen/_household/about.md").read_text(), "and the page says which", e)
r = den.know_give({"id": e["id"], "to": "mine"}, "p2", "p2")
ok(r[1] == 200 and sees("Pilze") == ["@Mia/rechnen", "@Mia/malen", "@Mia/concierge"], "and back to all of hers")
r = [den.know_give(b, "p2", "p2")[1] for b in ({"add": "Oma heißt Ida."}, {"add": "Oma wohnt in Bern.", "level": "@Mia/rechnen"}, {"add": "Wir sind drei.", "level": "all"}, {"add": "x", "level": "@Tom/reisen"}, {"add": "x", "level": ["all"]}, {"id": "all/x", "remove": True}, {"id": "@Tom/reisen/x", "text": "y"}, {"add": ""}, {"add": "Passwort: geheim1"}, {})]
ok(r == [200] * 3 + [400, 400, 409, 409, 400, 400, 400] and sees("Ida") == ["@Mia/rechnen", "@Mia/malen", "@Mia/concierge"] and sees("Bern") == ["@Mia/rechnen"] and len(sees("Wir sind drei")) == 6, "a person writes a note of its own to one of its levels, and to nobody else's", r)
r = den.know_give({"add": "Zahnarzt am Montag."}, "p1", "p2")
ok(r[1] == 200 and "@Paul: Zahnarzt" in asked("@Mia/rechnen", "know")[1] and not [n for n in sees("Zahnarzt") if "@Mia" not in n], "the admin writes one for a child's Mates, under the admin's name", r[1])
r = asked("@Familie/nutrition", "know", "Mia will jeden Tag Pizza.")
ok(r[0] == 0 and sees("Pizza") == ["@Familie/nutrition"], "what somebody told the planner, and it noted, no other Mate has", sees("Pizza"))

frame("p2", models=[], words="")
toml("@Mia/rechnen", 'harness = "claude"\nloop = false\n')
den.session_file("@Mia/rechnen").unlink(missing_ok=True)
fresh, on = tick("@Mia/rechnen")[0], tick("@Mia/rechnen")[0]
asked("@Mia/malen", "know", "Mia malt gern.")
asked("@Mia/rechnen", "know", "Mia rechnet gern.")
later = tick("@Mia/rechnen")[0]
ok("(all) " in fresh and "Ida" in fresh and "Bern" in fresh and "tell only what is marked (all)" in fresh and "Ida" not in on and "Mia malt gern." in later and "Ida" not in later and "rechnet gern" not in later,
   "a fresh start is handed what this Mate may know, each with who knows it; a conversation that goes on what is new", (fresh[-1500:], on[-300:], later[-600:]))
(beasts / "@Mia/rechnen/_household/about.md").unlink()
(beasts / "@Mia/rechnen/_household/about.md").symlink_to(beasts / "@Tom/reisen/ROLE.md")
r = asked("@Mia/rechnen", "know")
den.know_give({"add": "Hinter dem Link.", "level": "@Mia/rechnen"}, "p2", "p2")
ok("JOB-OF-reisen" not in r[1] and "Ida" in r[1] and "Link" not in (beasts / "@Tom/reisen/ROLE.md").read_text() and not (beasts / "@Mia/rechnen/_household/about.md").is_symlink(), "a link that a Mate lays in place of its own file leads nowhere", r[1][-300:])
(beasts / "@Mia/rechnen/_household/about.md").write_text("- x\n" * 200_000)
r = asked("@Mia/rechnen", "know"), den.know_levels("p2", "p2")
ok("Ida" in r[0][1] and any("Ida" in x["text"] for x in r[1]["entries"]), "nor does one that is too large take the others away")
(beasts / "@Mia/rechnen/_household/about.md").unlink()

# ---------- 8. skills and fields ----------
print("\n8. skills and fields")


def skill(name, what="reihe", text="Steps."):
    d = beasts / name / ".agents/skills" / what
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(f"---\nname: {what}\ndescription: SKILL-{what}.\n---\n{text}\n")


skill("@Mia/rechnen")
(beasts / "@Mia/rechnen/guidance/latein").mkdir()
(beasts / "@Mia/rechnen/guidance/latein/README.md").write_text("# Latein\n\nWie geht der Ablativ?\n")
(beasts / "@Mia/rechnen/guidance/latein/notes.md").write_text("Notes.\n")
door("@Mia/malen", "mine"), door("@Mia/rechnen", "all")
r = asked("@Mia/rechnen", "skills", "share", "skill", "reihe")
have = lambda text: [n for n in ("@Mia/rechnen", "@Mia/malen", "@Tom/reisen", "@Paul/schule") if text in asked(n, "skills")[1]]
ok(r[0] == 0 and "shared with the Mates of your person" in r[1] and (beasts / "@Mia/_shared/skills/reihe/SKILL.md").exists() and have("SKILL-reihe") == ["@Mia/rechnen", "@Mia/malen"] and "../_shared/skills/reihe/SKILL.md" in asked("@Mia/malen", "skills")[1],
   "a Mate shares a skill with the Mates of its person", (r, have("SKILL-reihe")))
(beasts / "_shared/skills/alle").mkdir(parents=True)
(beasts / "_shared/skills/alle/SKILL.md").write_text("---\nname: alle\ndescription: SKILL-alle.\n---\n")
ok(len(have("SKILL-alle")) == 4 and "../../_shared/skills/alle/SKILL.md" in asked("@Mia/malen", "skills")[1], "what lies in DENMATES every Mate reads")
r = [asked("@Mia/malen", "skills", "name", n)[0] for n in ("neu", "reihe", "alle", "tick")]
ok(r == [0, 3, 3, 3], "a new skill gets no name that is taken in either", r)
w = begin("@Mia/malen")
r = den.answered(json.dumps({"word": w, "do": ["skills", "from", "rechnen", "field", "latein"]}).encode(), 52002)
ok(r.get("folder") == str(beasts / "@Mia/malen/guidance/latein") and set(r["files"]) == {"README.md", "notes.md"} and "Learned from the Mate rechnen" in den.base64.b64decode(r["files"]["README.md"]).decode() and "latein" in asked("@Mia/malen", "skills", "from", "rechnen")[1],
   "a Mate takes a field of another Mate of its person: the box hands over the files", r)
r = {n: asked(n, "skills", "from", "@Mia/rechnen", "field", "latein") for n in ("@Tom/reisen", "@Paul/schule")}
ok(all(x[0] == 3 and "stays with its person" in x[1] for x in r.values()), "a Mate of another person does not, though both write to each other", r)
door("@Mia/rechnen", "none")
ok(asked("@Mia/malen", "skills", "from", "rechnen")[0] == 3 and asked("@Mia/rechnen", "skills", "from", "malen")[0] == 3, "nor one of the same person when a door is closed")
door("@Mia/rechnen", "all")
v = den.shared_view("p2", "p2")
ok([(x["name"], x["level"], x["can"]) for x in v["items"]] == [("reihe", "mine", True), ("alle", "all", False)], "the page shows both, and what this person takes back", v)
r = den.shared_change({"kind": "skill", "name": "alle", "remove": True, "level": "all"}, "p2", "p2")[1], den.shared_change({"kind": "skill", "name": "reihe", "remove": True, "level": "mine"}, "p3", "p3")[1], den.shared_change({"kind": "skill", "name": "reihe", "remove": True, "level": "mine"}, "p2", "p2")[1]
ok(r == (403, 409, 200) and not have("SKILL-reihe")[1:], "each takes back its own", r)
frame("p2", internet=False)
r = [asked(n, "skills", "web")[1][:11] for n in ("@Mia/rechnen", "@Tom/reisen")]
ok(r == ["search: no.", "search: yes"], "without internet a Mate is told that it cannot search", r)

# ---------- 9. new Mates ----------
print("\n9. new Mates")
frame("p2", new="no")
r = asked("@Mia/concierge", "spawn", "garten", "claude", "Plants.")
ok(r[0] == 3 and "Paul" in r[1] and "@Mia/garten" not in den.mates(), "no: none is made", r)
frame("p2", new=len([a for a in den.mates() if a.startswith("@Mia/")]) + 1)
r = asked("@Mia/concierge", "spawn", "Garten", "claude", "Plants."), asked("@Mia/concierge", "spawn", "pflanzen", "claude", "Plants.")
ok(r[0][0] == 0 and (beasts / "@Mia/garten/ROLE.md").is_file() and den.agent_dir("@Mia/garten") and r[1][0] == 3 and "can have" in r[1][1] and "@Mia/pflanzen" not in den.mates() and not (beasts / "garten").exists(), "a number: up to it and no further", r)
ok(den.mates()["@Mia/garten"]["door"] == "mine" and den.person_of(den.agent_dir("@Mia/garten"))[0] == "p2", "it is that person's, with the frame of that person", den.mates()["@Mia/garten"])
r = [asked("@Mia/concierge", "spawn", *w)[0] for w in (("garten", "claude", "x"), ("box", "claude", "x"), ("a/b", "claude", "x"), ("x" * 40, "claude", "x"), ("neu", "bash", "x"), ("neu", "claude", " "), ("concierge", "claude", "x"))]
ok(r == [3, 2, 2, 2, 2, 2, 3], "no name that is taken or that no Mate can have, no other program, no empty job", r)
frame("p2", new="ask")
r = asked("@Mia/concierge", "spawn", "pflanzen", "claude", "Plants.\nAnd <b>more</b> " + "x" * 5000)
wish = den.wishes("p1")
ok(r[0] == 3 and "Paul has to say yes first" in r[1] and "@Mia/pflanzen" not in den.mates() and [(x["who"], x["name"], len(x["job"]) <= 600, "\n" in x["job"]) for x in wish] == [("p2", "pflanzen", True, False)] and den.wishes("p2") == wish and den.wishes("p3") == [],
   "ask: a wish that the admin sees, and the person that has it", (r, wish))
asked("@Mia/concierge", "spawn", "pflanzen", "claude", "Plants.")
r = [asked("@Mia/concierge", "spawn", f"mehr{i}", "claude", "x")[1] for i in range(6)]
ok(len(den.wishes("p1")) == den.WISHES_MOST and "enough wishes" in r[-1], "the same wish twice is one, and only so many wait", (len(den.wishes("p1")), r[-1]))
for x in den.wishes("p1")[1:]:
    den.answer_wish({"id": x["id"], "yes": False})
r = [asked("@Mia/concierge", "spawn", f"noch{i}", "claude", "x")[1] for i in range(6)]
ok(den.day()["p2"][2] == den.WISHES_DAY and "enough wishes" in r[-1], "nor can a Mate go on and on when it is told no: so many in a day", (den.day(), r[-1]))
told = inbox("@Mia/concierge")
ok(sum("Paul has said no" in x for x in told.values()) == 2 and all(x.startswith("From: box\n") for x in told.values()), "the Mate is told no, by the box", told)
r = []
for body in ({"id": wish[0]["id"]}, {"id": "x", "yes": True}, {"id": None, "yes": True}):
    try:
        den.answer_wish(body)
    except den.No as e:
        r.append(e.said["error"])
den.answer_wish({"id": wish[0]["id"], "yes": True})
t = [x for x in den.talk(den.agent_dir("@Mia/concierge")) if x.get("wish")]
ok(r == ["what", "wish", "wish"] and den.agent_dir("@Mia/pflanzen") and {(x["wish"], x["yes"], x["from"]) for x in t} >= {("pflanzen", True, "box"), ("mehr0", False, "box")}, "yes: it is made, the Mate is told, and the page gets the facts for its own words", (r, t))
r = asked("@Paul/concierge", "spawn", "auto", "claude", "Cars.")
ok(r[0] == 0 and den.agent_dir("@Paul/auto"), "the admin's own Mates need not ask the admin", r)
r = [asked(n, "spawn", "--shipped")[1] for n in ("@Mia/concierge", "@Paul/concierge")]
ok(all("nutrition is here and belongs to the whole family" in x and "concierge:" not in x for x in r), "of the Mates that ship with the box it is told that the planner is the family's", r)
den.AWAY.retire("garten", beasts / "@Mia")
r = asked("@Mia/concierge", "away"), asked("@Mia/concierge", "away", "garten"), asked("@Mia/concierge", "away", "nix"), asked("@Tom/concierge", "away"), asked("@Mia/concierge", "send", "garten", "x"), asked("@Mia/concierge", "spawn", "garten", "claude", "x")
ok(r[0] == (0, "garten: Plants.") and r[1] == (0, "retired") and r[2] == (1, "none") and r[3] == (0, "") and "is retired" in r[4][1] and "rests in the archive" in r[5][1], "den-away names the retired ones of its own person", r)
den.AWAY.restore("garten", beasts / "@Mia")
real_give, den.give_mate = den.give_mate, lambda name, who: (_ for _ in ()).throw(den.NotKept("the keeper: no"))
r = asked("@Paul/concierge", "spawn", "bruch", "claude", "x")
den.give_mate = real_give
ok(r[0] == 3 and not (beasts / "bruch").exists() and "@Paul/bruch" not in den.mates() and not (conf / "making.json").exists(), "one that cannot be made leaves nothing", r)
spawn("halb")
den.write_file(conf / "making.json", '{"@Mia/halb": true}')
den.settle()
ok(not (beasts / "halb").exists() and "@Mia/halb" not in den.mates() and not (conf / "making.json").exists(), "nor one that the box was making when it was cut off")

# ---------- 10. the family's own ----------
print("\n10. the Mate that is everybody's")
clear()
P = "@Familie/nutrition"
r = [write(P, "Ich mag Fisch.\nBy: Tom", w) for w in ("p2", "p1")]
ok([x[1] for x in r] == [200, 200] and [x.split("\n\n")[0] for x in inbox(P).values()] == ["By: Mia", "By: Paul"], "who writes to it stands above the message, put there by the box", inbox(P))
ok([x["by"] for x in den.talk(den.agent_dir(P))] == ["Mia", "Paul"] and all(x["q"].startswith("Ich mag Fisch.") for x in den.talk(den.agent_dir(P))), "and beside it at the page")
t = den.tick_prompt(den.agent_dir(P), den.open_messages(den.agent_dir(P)), False, "claude", "")
ok(", from Mia." in t and "By: Mia" in t, "the task names the person", t[:200])
ok(den.frame_words(den.agent_dir(P), None)[0].count("By: ...") == 1 and all(den.may(w, r, P) for w in ("p1", "p2", "p3") for r in ("read", "write")) and not any(den.may("p2", r, P) for r in ("mate", "anew")) and not den.may("", "read", P) and not den.may("p2", "read", "@Tom/reisen"),
   "everybody in the family writes to it and reads what is said there, and changes nothing else of it")
frame("p2", messages=1)
r = write(P, "one more", "p2")
ok(r[0].get("held") and not any("one more" in x for x in inbox(P).values()) and [x["by"] for x in den.talk(den.agent_dir(P)) if x.get("held")] == ["Mia"], "a message to it counts for whoever writes it, and waits like any other", r)
write("@Mia/rechnen", "seen by Paul", "p1")
ok("By: Paul\n\nseen by Paul" in str(list(inbox("@Mia/rechnen").values())).replace("\\n", "\n"), "what the admin writes to a child's Mate says so too")
frame("p2", messages=0)
s = den.state_of("p2")
ok(s["know"]["count"] == len(den.know_levels("p2", "p2")["entries"]) > 0 and [a["name"] for a in s["agents"] if a["common"]] == [P] and P not in str(s["others"]) and next(a for a in s["agents"] if a["common"])["talks"] == [], "the state marks it", [a["name"] for a in s["agents"]])
clear()

# ---------- 11. the door as a socket ----------
print("\n11. the door")
(scratch / "door/p2").mkdir(parents=True)
den.DOOR = str(scratch / "door")
at = den.open_door("p2")
me = os.getuid()
w = os.urandom(32).hex()
den.WORDS[w] = {"mate": "@Mia/rechnen", "who": "p2", "uid": me, "hops": 0, "asked": 0, "sent": 0}
env = dict(os.environ, DEN_WORD=w, DEN_DOOR=at)
call = lambda *c, cwd=beasts / "@Mia/rechnen": (lambda p: (p.returncode, p.stdout.strip(), p.stderr.strip()))(subprocess.run(c, env=env, cwd=cwd, capture_output=True, text=True))
r = call("den-send", "malen", "by command"), call("den-team"), call("den-know"), call("den-know", "Mia hat Husten."), call("den-skills"), call("den-away"), call("den-spawn", "--shipped"), call("den-send", "nix", "x")
ok([x[0] for x in r] == [0, 0, 0, 0, 0, 0, 0, 2] and "sent to malen" in r[0][1] and any("by command" in x for x in inbox("@Mia/malen").values()) and "Ida" in r[2][1] and "no such helper: nix" in r[7][2] and not r[7][1], "the box's commands ask there by themselves, print what the box says and end as it says", r)
(beasts / "@Mia/malen/guidance/farben").mkdir()
(beasts / "@Mia/malen/guidance/farben/README.md").write_text("Was mischt Grün?\n")
(beasts / "@Mia/malen/guidance/farben/b.bin").write_bytes(bytes(range(256)))
r = call("den-skills", "from", "malen", "field", "farben"), call("den-skills", "from", "malen", "field", "farben")
got = beasts / "@Mia/rechnen/guidance/farben"
ok(r[0][0] == 0 and (got / "b.bin").read_bytes() == bytes(range(256)) and "Learned from the Mate malen" in (got / "README.md").read_text() and r[1][0] == 3 and not list(got.parent.glob(".new*")), "what is taken from another Mate the run lays itself, whole", r)
many = []
ts = [threading.Thread(target=lambda: many.append(call("den-team")[0])) for _ in range(12)]
[t.start() for t in ts], [t.join() for t in ts]
ok(many == [0] * 12, "twelve at once of one person are all answered, a few at a time", many)
s = [socket.socket(socket.AF_UNIX) for _ in range(den.AT_ONCE)]
[x.connect(at) for x in s]      # they say nothing
t0, slow = time.time(), socket.socket(socket.AF_UNIX)
slow.connect(at)
ok(slow.recv(10) == b"" and time.time() - t0 < 2, "who holds the door open and says nothing is not waited for: the next one of the same person is turned away at once", time.time() - t0)
[x.close() for x in s]
s = socket.socket(socket.AF_UNIX)
s.connect(at)
s.settimeout(10)
try:
    s.sendall(b"x" * (den.ASK_MAX * 3))
    s.shutdown(socket.SHUT_WR)
    got = s.recv(100)
except OSError:
    got = b""
ok(got == b"", "who says too much is not heard to the end", got)
del den.WORDS[w]
ok(call("den-team")[0] == 4 and call("den-send", "malen", "late")[0] == 4 and not any("late" in x for x in inbox("@Mia/malen").values()), "when the run has ended its word opens nothing")

# The box's sign-in for a run, with the clock and the program made up. On 2026-12-26 a message to a Mate on Vibe waited 15 minutes: Vibe's
# new pass lasts only that long, and the box took it for an old one and waited for its end (ticket 36).
class Clock:
    now, slept = 1e6, 0
    def time(self): return self.now
    def sleep(self, n): self.now += n; self.slept += n
    def __getattr__(self, a): return getattr(time, a)


def passes(left, lasts, renews_in=30):
    """fresh_pass with a pass that has `left` seconds; the program renews it in its last `renews_in`, and the new one `lasts`."""
    clock, asked, ends = Clock(), [], [1e6 + left]
    def program(*a, **k):
        asked.append(1)
        if ends[0] - clock.now < renews_in:
            ends[0] = clock.now + lasts
        return "", "", 0
    kept = den.time, den.read_pass, den.run_program
    den.time, den.read_pass, den.run_program = clock, lambda h, links: ({}, {}, ends[0]), program
    den.ASKED.clear()
    try:
        may = den.fresh_pass("vibe", False)[2]
        return clock.slept, may, len(asked)
    finally:
        den.time, den.read_pass, den.run_program = kept
        den.ASKED.clear()


for left, lasts, wait, what in ((-1800, 900, 0, "a pass that has run out, and a new one of 15 minutes: the run begins at once"), (600, 900, 0, "a pass with ten minutes left: the run begins at once"),
                                (60, 900, 61, "a pass with one minute left, which the program does not renew yet: the box waits for its end and no longer"), (7200, 900, 0, "a pass that outlasts every run: nothing is asked")):
    slept, may, asked = passes(left, lasts)
    ok(slept == wait and 500 < may <= den.RUN_TIMEOUT and (left < 7200 or not asked), what, (slept, may, asked))

# While the box has a sign-in renewed the page says that the Mate waits for it, not that it works (ticket 44).
def waits_told(left, taken=False):
    """What run_view says of the Mate before, while and after its run waits: with a pass of `left` seconds, or while another run has it renewed."""
    clock, ends, said = Clock(), [1e6 + left], []
    look = lambda: said.append(den.run_view("@Mia/malen")["waits"])
    def program(*a, **k):
        look()
        ends[0] = clock.now + 7200
        return "", "", 0
    kept = den.time, den.read_pass, den.run_program
    den.run_begin("@Mia/malen")
    den.RUNNER.mate = "@Mia/malen"
    den.time, den.read_pass, den.run_program = clock, lambda h, links: ({}, {}, ends[0]), program
    den.ASKED.clear()
    look()
    try:
        if taken:
            den.PASSES["vibe"].acquire()
            def let_go():
                time.sleep(0.4)
                look()
                den.PASSES["vibe"].release()
            threading.Thread(target=let_go).start()
        den.fresh_pass("vibe", False)
        look()
        return said, [x["kind"] for x in den.run_view("@Mia/malen")["steps"]]
    finally:
        den.time, den.read_pass, den.run_program = kept
        den.ASKED.clear()
        den.RUNS.pop("@Mia/malen", None)
        den.RUNNER.mate = None


ok(waits_told(-5) == (["", "vibe", ""], ["pass"]), "while a sign-in is renewed the run says that it waits, and for which; then no more", waits_told(-5))
ok(waits_told(7200) == (["", ""], []), "with a sign-in that lasts nothing of it is said", waits_told(7200))
ok(waits_told(7200, True) == (["", "vibe", ""], ["pass"]), "it is said too while another run has the sign-in renewed", waits_told(7200, True))
ok(not den.PASSES["vibe"].locked(), "and the sign-in is free for the next run")

print(f"\nchecks: {checks[0]}  problems: {len(bad)}")
sys.exit(bool(bad))
