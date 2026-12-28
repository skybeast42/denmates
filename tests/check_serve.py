# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try what the server makes of a Mate's small program (ticket 18) without Docker and without a real AI program: how a Mate adds one, and what is
refused; that it begins again when it falls, how often, and that its Mate is told once; that it runs again after the box has started; its address: the
key, what of a request reaches the program and what of its answer the browser, who is let in, what a program's page may do; that not a word goes to
a port on which somebody else listens; what it counts as and the time for playing; the switch for the internet; and every way in which a Mate moves or goes.
The programs are real ones and run, as the user of this check: the pretend keeper starts them where the real one would shut them in. That it does, and
who gets to their ports, is tried by tests/check_serve.sh with Docker.
usage: python3 tests/check_serve.py <apps/den folder> <empty scratch folder>
Required at the end of the last line: "problems: 0"
"""
import contextlib, http.client, json, os, re, shutil, signal, socket, subprocess, sys, threading, time
from pathlib import Path

app, scratch = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
if scratch.exists() and any(scratch.iterdir()):
    sys.exit("the scratch folder must be empty")
beasts, conf = scratch / "beasts", scratch / "conf"
for d in (beasts, conf, scratch / "home/.claude"):
    d.mkdir(parents=True)
os.environ.update(DEN_CONF=str(conf), DEN_BEASTS=str(beasts), DEN_APP=str(app), HOME=str(scratch / "home"), GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", DEN_DEFAULT_HARNESS="claude", TZ="Europe/Zurich")
os.environ["PATH"] = str(app / "bin") + ":" + os.environ["PATH"]
for k in ("DEN_OPENCODE_MODEL", "DEN_CLAUDE_MODEL", "DEN_VIBE_MODEL", "DEN_PASSWORD", "DEN_LANGUAGE", "DEN_AGENT", "DEN_WORD", "DEN_HOSTS"):
    os.environ.pop(k, None)
sys.dont_write_bytecode = True
sys.path.insert(0, str(app / "server"))
import den  # noqa: E402

bad, checks = [], [0]


def ok(cond, what, said=""):
    checks[0] += 1
    print(("ok   " if cond else "FAIL ") + what + ("" if cond or said == "" else "   | " + " ".join(str(said).split())[:700]), flush=True)
    if not cond:
        bad.append(what)


def stopped(kind, e, tb):
    import traceback
    traceback.print_exception(kind, e, tb)
    print(f"FAIL the check stopped here: {kind.__name__}: {e}\n\nchecks: {checks[0]}  problems: {len(bad) + 1}", flush=True)
    for p in list(GOING):
        p.end()
    os._exit(1)


sys.excepthook = stopped


# ---------- a pretend keeper, which starts what the server asks for ----------
class Conn:
    def close(self):
        pass


class Going(Conn):
    """The connection behind which a program lives."""

    def __init__(self, req, fds):
        self.req, d = req, beasts / ("" if req["place"] == "." else req["place"]) / req["mate"] / "work" / req["folder"]
        (d / "data").mkdir(exist_ok=True)
        self.p = subprocess.Popen(["/usr/bin/python3", "-I", "-B", "-u", req["file"]], cwd=d, stdin=fds[0], stdout=fds[1], stderr=fds[2], start_new_session=True,
                                  env={"PORT": str(req["port"]), "BASE_PATH": req["base"], "DEN_DATA": str(d / "data"), "TZ": req["tz"], "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"})
        GOING.append(self)
        DONE.append(("begin", req["who"], req["mate"], req["folder"], req["open"]))

    def settimeout(self, secs):
        pass

    def end(self):
        with contextlib.suppress(ProcessLookupError):
            os.killpg(self.p.pid, signal.SIGKILL)

    def shutdown(self, how):
        self.end()

    def readline(self):
        code = self.p.wait()
        with contextlib.suppress(ValueError):
            GOING.remove(self)
        DONE.append(("end", self.req["who"], self.req["mate"], self.req["folder"], self.req["open"]))
        return json.dumps({"code": code}).encode()


GOING, DONE, PLACES, SHUT = [], [], {}, []      # SHUT: the keeper starts nothing now


def keeper(req, fds=(), secs=60):
    if req["do"] == "way":
        return {"way": "landlock", "why": "", "rights": True, "enters": True}, Conn(), None
    who, place = req["who"], req["place"]
    if req["do"] == "person" and PLACES and (place == ".") != ("." in PLACES.values()):
        if GOING:
            raise den.NotKept("the keeper: a run is still going")      # as the real one: one person becomes a family
        PLACES.clear()
    if PLACES.get(who, place) != place:
        raise den.NotKept("the keeper: that folder does not belong to that person")
    if req["do"] == "person":
        os.makedirs(beasts / place, exist_ok=True)
        PLACES[who] = place
    elif req["do"] == "move":
        if any(g.req["mate"] == req["mate"] for g in GOING):
            raise den.NotKept("the keeper: it runs while its folder moves")
        os.rename(beasts / req["mate"], beasts / place / req["mate"])
    elif req["do"] == "serve":
        if SHUT:
            raise den.NotKept("the keeper: this disk keeps no access lists")
        if any(g.req["who"] == who and g.req["open"] != req["open"] for g in GOING):
            raise den.NotKept("the keeper: a small program of that person still runs with the other rules")
        g = Going(req, fds)
        return {"ok": True, "pid": g.p.pid, "uid": os.getuid()}, g, g
    return {"home": str(scratch / "homes" / who), "uid": 52000}, Conn(), None


den.keeper = keeper
den.installed = den.signed_in = lambda h: True
den.log = lambda *a: den.LOG.append(" ".join(str(x) for x in a))
den.tick = lambda *a: None
first = 10_000 + os.getpid() % 200 * 100       # a hundred ports of this computer that nobody uses, most likely, and others than a check beside this one
den.SERVE_PORTS = range(first, first + 100)
den.APART["why"] = ""       # one person, whose Mates' runs go through the keeper

PROGRAM = '''import http.server, json, os, sys, time
data = os.environ["DEN_DATA"]
print("begun at", os.environ["BASE_PATH"], os.environ["TZ"], flush=True)
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def any(self):
        n = int(self.headers.get("Content-Length") or 0); body = self.rfile.read(n).decode("latin-1")
        open(data + "/asked", "a").write(self.command + " " + self.path + "\\n")
        kind, code, more, b = "application/json", 200, {}, json.dumps({"method": self.command, "path": self.path, "body": body[:99], "size": n, "head": {k.lower(): v for k, v in self.headers.items()}}).encode()
        if self.path == "/": kind, b = "text/html; charset=utf-8", PAGE
        if self.path.startswith("/to/"): code, more = 302, {"Location": {"root": "/list?a=1", "below": "below", "base": os.environ["BASE_PATH"] + "list", "full": "http://127.0.0.1:%s/list" % os.environ["PORT"], "out": "https://example.org/x", "box": "http://localhost:7300/api/state", "odd": "//example.org/x"}[self.path[4:]]}
        if self.path == "/paper": kind, b = "application/pdf", b"%PDF-1.4"
        if self.path == "/file": more = {"Set-Cookie": "den=evil", "ETag": '"5"', "Content-Security-Policy": "default-src *", "Access-Control-Allow-Origin": "*", "X-Odd": "1", "Content-Disposition": "attachment; filename=a.csv", "Refresh": "0; url=/"}
        if self.path == "/same" and self.headers.get("If-None-Match") == '"5"': code, b = 304, b""
        if self.path == "/slow": time.sleep(1.5)
        self.send_response(code)
        self.send_header("Content-Type", kind)
        for k, v in more.items(): self.send_header(k, v)
        if self.path == "/drip":
            self.send_header("Transfer-Encoding", "chunked"); self.end_headers()
            for i in range(3): self.wfile.write(b"5\\r\\ndrip%d\\r\\n" % i); self.wfile.flush(); time.sleep(0.7)
            self.wfile.write(b"0\\r\\n\\r\\n"); return
        self.send_header("Content-Length", str(len(b))); self.end_headers()
        if self.command != "HEAD": self.wfile.write(b)
    do_GET = do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = any
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(("127.0.0.1", int(os.environ["PORT"])), H).serve_forever()
'''
HTML = '<!DOCTYPE html>\n<html><head><title>The  list</title>%s</head><body><script>1</script>' + "x" * 3000 + "</body></html>"


def program(page=HTML % '<meta name="den-kind" content="game">'):
    return f"PAGE = {page.encode()!r}\n{PROGRAM}"


def mate(where, listed=True):
    d = beasts / where
    for sub in ("talk/inbox", "talk/outbox", "work"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    (d / "AGENTS.md").write_text("x")
    (d / "ROLE.md").write_text("# x\n\n## Job\n\nA job.\n")
    (d / "beast.toml").write_text('harness = "claude"\nloop = false\n')
    if listed and den.persons():
        den.set_mate(where, {})
    return d


def lay(where, folder, text=None, file="app.py"):
    (beasts / where / "work" / folder).mkdir(parents=True, exist_ok=True)
    (beasts / where / "work" / folder / file).write_text(program() if text is None else text)


def says(name, *words):
    """What bin/den-serve prints in a run of this Mate, and its code: by the Mates' door."""
    d = den.agent_dir(name)
    den.WORDS["w"] = {"mate": name, "who": (den.runner_of(d)[0] if d else ""), "uid": 5, "hops": 0, "asked": 0, "sent": 0}
    r = den.answered(json.dumps({"word": "w", "do": ["serve", *words]}).encode(), 5)
    return r.get("out") or r.get("err"), r.get("code") or 0


def until(what, secs=15):
    end = time.monotonic() + secs
    while time.monotonic() < end:
        if x := what():
            return x
        time.sleep(0.05)
    return what()


def box_starts_again():
    """It goes, with all that runs, and nothing of what it knew stays but its files."""
    with den.SERVING:
        for g in list(GOING):
            g.end()
        until(lambda: not GOING)
        den.SERVED.clear()


def looked_again():
    """The box has had its look at what should run, twice: what it would do by itself it has done."""
    for _ in range(2):
        den.SERVE_NOW.set()
        time.sleep(0.6)


state = lambda key: den.serve_state(key, den.kept(den.SERVE)[key])
runs = lambda key: until(lambda: den.SERVED.get(key) and den.SERVED[key].looked)
asked = lambda where: (beasts / where / "data/asked").read_text().splitlines() if (beasts / where / "data/asked").exists() else []

# the box's own server, asked over the net as a browser does
den.PORT = 0
page = den.Page(("127.0.0.1", 0), den.H)
PORT = page.server_address[1]
threading.Thread(target=page.serve_forever, daemon=True).start()
LOAD, FRAME, FETCH = {"Sec-Fetch-Dest": "document"}, {"Sec-Fetch-Dest": "iframe"}, {"Sec-Fetch-Dest": "empty", "Origin": "null"}


def web(path, method="GET", body=None, word="", head=None, host=None):
    """(code, headers, bytes)"""
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=30)
    post = method == "POST" and path.startswith("/api/")
    c.request(method, path, json.dumps(body).encode() if post else body, {"Host": host or f"localhost:{PORT}", **({"X-Den": "1", "Content-Type": "application/json"} if post else {}), **({"Cookie": f"den={word}"} if word else {}), **(head or {})})
    r = c.getresponse()
    b = r.read()
    c.close()
    return r.status, {k.lower(): v for k, v in r.headers.items()}, b


api = lambda path, body=None, word="": (lambda r: (r[0], json.loads(r[2])))(web(path, "GET" if body is None else "POST", body, word))
keyed = lambda path, word="", head=LOAD: web(path, word=word, head=head)[1].get("location", "")

# ---------- 1. a Mate adds one ----------
print("1. a Mate adds one, in a box with one person")
threading.Thread(target=den.serve_thread, daemon=True).start()
for m in ("spiele", "garten"):
    mate(m)
lay("spiele", "liste")
lay("spiele", "andere", program(HTML % ""))
S = "spiele/liste"
r = [says("spiele", *w) for w in ((), ("add", "liste"), ("add", "Liste", "x", "work/liste/app.py"), ("add", "liste", " ", "work/liste/app.py"), ("add", "liste", "x", "work/app.py"), ("add", "liste", "x", "work/../ROLE.py"),
     ("add", "liste", "x", "work/data/app.py"), ("add", "liste", "x", "work/liste/app.sh"), ("add", "liste", "x", "work/liste/none.py"), ("start", "liste"), ("log", "liste"), ("remove", "x"))]
ok([c for _, c in r] == [2] * 9 + [3] * 3 and not den.kept(den.SERVE) and not DONE, "what is no program is refused, each with a word why, and nothing begins", r)
r = says("spiele", "add", "liste", "What we  still need", f"{beasts}/spiele/work/liste/app.py")
ok(r[1] == 0 and "/s/spiele/liste/" in r[0] and "den-kind" not in r[0], "added: it says where the person opens it, once it answers", r)
x = den.kept(den.SERVE).get(S)
ok(x == {"what": "What we still need", "folder": "liste", "file": "app.py", "port": first, "on": True, "title": "The list", "kind": "game"}, "the list has it, with the title and the kind of its first page", x)
ok(GOING[0].req == {"who": "p1", "place": ".", "do": "serve", "open": True, "mate": "spiele", "folder": "liste", "file": "app.py", "port": first, "base": "/s/spiele/liste/", "tz": "Europe/Zurich"}, "the keeper is asked for it with the internet, which one person has", GOING[0].req)
ok(asked("spiele/work/liste") == ["GET /"], "the box has looked at its first page once", asked("spiele/work/liste"))
r = says("spiele", "add", "zweite", "x", "work/andere/app.py")
ok(r[1] == 0 and 'name="den-kind"' in r[0] and den.kept(den.SERVE)["spiele/zweite"]["port"] == first + 1, "one whose page does not say what it is runs, and the Mate is told how to say it", r)
r = says("spiele", "list")[0].splitlines()
ok(len(r) == 2 and r[0] == "liste: it runs, /s/spiele/liste/, work/liste/app.py: What we still need" and says("garten", "list")[0].startswith("You have no"), "the list, for its own Mate", r)
ok("begun at /s/spiele/liste/ Europe/Zurich" in says("spiele", "log", "liste")[0] and says("garten", "log", "liste")[1] == 3 and says("garten", "stop", "spiele/liste")[1] == 3, "what it printed; and nothing of another Mate's")
lay("spiele", "liste/innen")
ok("lies in that folder already" in says("spiele", "add", "innen", "x", "work/liste/innen/app.py")[0], "none in the folder of another")
lay("spiele", "drei")
lay("spiele", "vier")
r = says("spiele", "add", "drei", "x", "work/drei/app.py"), says("spiele", "add", "vier", "x", "work/vier/app.py")
ok(r[0][1] == 0 and r[1][1] == 3 and "3 small programs" in r[1][0], "three for a Mate and no more", r)
den.SERVE_ALL, was = 3, den.SERVE_ALL
lay("garten", "beet")
ok("the box runs 3" in says("garten", "add", "beet", "x", "work/beet/app.py")[0], "and so many in the box")
den.SERVE_ALL = was
n = len(DONE)
r = says("spiele", "stop", "drei"), state("spiele/drei"), len(GOING), says("spiele", "log", "drei")[0]
ok(r[0][1] == 0 and r[1] == "stopped" and r[2] == 2 and "begun at" in r[3], "stopped it is ended, and what it printed can still be read", r)
r = says("spiele", "start", "drei"), says("spiele", "start", "liste")
ok([c for _, c in r] == [0, 0] and [x[0] + x[3] for x in DONE[n:]] == ["enddrei", "begindrei", "endliste", "beginliste"], "started; and one that runs is begun anew", DONE[n:])
r = says("spiele", "remove", "drei")
ok(r[1] == 0 and "spiele/drei" not in den.kept(den.SERVE) and len(GOING) == 2 and (beasts / "spiele/work/drei/data").is_dir(), "taken away it ends, and its folder stays", r)
ok("not done: on this computer" in subprocess.run([str(app / "bin/den-serve"), "list"], capture_output=True, text=True).stderr, "where the box can keep nothing in, the command says so")

# ---------- 2. it falls ----------
print("\n2. it falls, and the box starts again")
den.SERVE_PAUSES = (0.3, 0.5, 0.7)
messages = lambda where: [p.read_text() for p in sorted((beasts / where / "talk/inbox").glob("*.md"))]
lay("garten", "beet", "import sys, time\nprint('LAST WORDS', file=sys.stderr)\ntime.sleep(0.4)\nsys.exit(3)\n")
n, r = len(DONE), says("garten", "add", "beet", "Beds", "work/beet/app.py")
ok(r[1] == 3 and "it ended" in r[0] and "LAST WORDS" in r[0], "one that ends at once: the Mate is told, with its last output", r)
ok(until(lambda: state("garten/beet") == "failed"), "it is begun again, and then stands as failed")
x = den.kept(den.SERVE)["garten/beet"]
ok([d[0] for d in DONE[n:]] == ["begin", "end"] * 4 and x["failed"] and "LAST WORDS" in x["said"] and x["on"], "after three more tries, with its last output in the list", (DONE[n:], x))
m = messages("garten")
ok(len(m) == 1 and m[0].startswith('From: box\n\nYour small program "beet" does not run any more') and "work/beet/app.py" in m[0] and "LAST WORDS" in m[0], "its Mate gets one message from the box", m)
ok([(x["from"], x.get("program")) for x in den.talk(den.agent_dir("garten"))] == [("box", "beet")], "which the page can say in its own words", den.talk(den.agent_dir("garten")))
says("garten", "start", "beet")
ok(until(lambda: state("garten/beet") == "failed") and len(messages("garten")) == 1, "begun by its Mate and fallen again: no further message, or it would work on it without end")
r = api("/api/agents/garten/program", {"name": "beet", "do": "start"})
ok(r[0] == 200 and r[1]["program"]["state"] in ("starts", "waits") and until(lambda: state("garten/beet") == "failed") and until(lambda: len(messages("garten")) == 2), "begun by the person it is told again", r)
box_starts_again()
looked_again()
ok(state("garten/beet") == "failed" and not [g for g in GOING if g.req["mate"] == "garten"], "failed it stays, also when the box starts again")
den.SERVE_STEADY = 0.6
lay("garten", "beet", program() + "\n")
r = says("garten", "start", "beet")
ok(r[1] == 0 and until(lambda: den.kept(den.SERVE)["garten/beet"].get("told") is False), "mended and steady for a while, what was before is forgotten", (r, den.kept(den.SERVE)["garten/beet"]))
den.SERVED["garten/beet"].falls = 3
until(lambda: den.SERVED["garten/beet"].falls == 0)
GOING[-1].end()
ok(until(lambda: den.SERVED.get("garten/beet") and den.SERVED["garten/beet"].falls == 1) and runs("garten/beet"), "a fall after that is a first one, and it is begun again")
den.SERVE_STEADY = 600
den.SERVE_WAIT, was = 2, den.SERVE_WAIT
lay("garten", "stumm", "import time\nprint('no port', flush=True)\ntime.sleep(99)\n")
r = says("garten", "add", "stumm", "x", "work/stumm/app.py")
ok(r[1] == 3 and 'os.environ["PORT"]' in r[0] and "no port" in r[0] and state("garten/stumm") == "starts", "one that runs and does not listen: the Mate is told what is missing", r)
den.SERVE_WAIT = was
says("garten", "remove", "stumm")
SHUT.append(1)
r = says("garten", "start", "beet")
SHUT.clear()
ok(r[1] == 3 and "keeps no access lists" in r[0] and runs("garten/beet"), "one that the keeper does not start says why, and is tried again", r)
says("spiele", "stop", "zweite")
box_starts_again()
ok(runs(S) and runs("garten/beet") and state("spiele/zweite") == "stopped" and len(GOING) == 2, "when the box starts again what ran runs, without anybody doing a thing, and what was stopped stays so")
says("garten", "remove", "beet")

# ---------- 3. its address ----------
print("\n3. its address")
r = web("/s/spiele/liste", head=LOAD)
ok(r[0] == 302 and re.fullmatch(r"/s/~[0-9a-f]{32}/spiele/liste/", r[1]["location"]), "without a key it leads to the one with a key, in its folder", r[:2])
A = r[1]["location"]
ok(keyed("/s/spiele/liste/b/c%20d?x=1&y=%2F") == A + "b/c%20d?x=1&y=%2F", "with what stands behind it", keyed("/s/spiele/liste/b/c%20d?x=1&y=%2F"))
r = web(A, head=LOAD)
ok(r[0] == 200 and r[2].startswith(b"<!DOCTYPE html><script>") and den.SERVE_AGAIN in r[2] and r[2].endswith(b"</body></html>") and int(r[1]["content-length"]) == len(r[2]), "its page comes, with the box's lines behind the first one, whole", r[2][:200])
rule = r[1]["content-security-policy"]
ok(f"connect-src localhost:{PORT}{A};" in rule and f"form-action localhost:{PORT}{A};" in rule and "'self'" not in rule.replace("frame-ancestors 'self'", "") and rule.endswith("sandbox allow-scripts allow-modals allow-popups allow-forms"), "it is shut in, and may ask its own address and no other", rule)
ok(r[1]["access-control-allow-origin"] == "null" and r[1]["referrer-policy"] == "no-referrer" and r[1]["x-content-type-options"] == "nosniff" and r[1]["cache-control"] == "no-cache", "and says to nobody where it came from", r[1])
r = web(A + "b/c%20d?x=1", head={**FETCH, "Cookie": "den=" + "a" * 64, "Authorization": "Basic eDp5", "Referer": "http://x/", "X-Den-Who": "p9", "x-den-admin": "0", "X-Den-Child": "1", "X-Odd": "1", "Accept-Language": "de", "If-None-Match": '"1"', "User-Agent": "UA", "X-Forwarded-For": "1.2.3.4"})
h = json.loads(r[2])
ok(h["path"] == "/b/c%20d?x=1" and h["head"].pop("host", "").startswith("127.0.0.1:"), "the program is asked by its own path", h)
ok(h["head"] == {"x-den-who": "p1", "x-den-name": "", "x-den-admin": "1", "x-den-child": "0", "accept-language": "de", "if-none-match": '"1"', "user-agent": "UA"}, "it gets who asks from the box, and no cookie, no password and nothing a browser made up", h["head"])
r = {m: web(A + "x", m, b"a=1", head={**FETCH, "Content-Type": "application/x-www-form-urlencoded"}) for m in ("POST", "PUT", "PATCH", "DELETE")}
ok(all(x[0] == 200 and (j := json.loads(x[2]))["method"] == m and j["body"] == "a=1" and j["head"]["content-type"].endswith("urlencoded") for m, x in r.items()), "every way of asking goes through, with what is sent", r)
r = web(A, "HEAD", head=FETCH)
ok(r[0] == 200 and r[2] == b"" and "content-length" not in r[1] and web(A + "file", "HEAD", head=FETCH)[1]["content-length"], "HEAD too: without a body, and no length that would not be right", r)
r = web(A + "x", "OPTIONS", head={"Origin": "null", "Access-Control-Request-Method": "PUT", "Access-Control-Request-Headers": "content-type"})
ok(r[0] == 204 and r[1]["access-control-allow-origin"] == "null" and "PUT" in r[1]["access-control-allow-methods"] and "content-type" in r[1]["access-control-allow-headers"], "what a browser asks before, the box answers itself", r)
r = web(A + "file", head=FETCH)[1]
ok(r["etag"] == '"5"' and r["content-disposition"].startswith("attachment") and not {"set-cookie", "x-odd", "refresh"} & set(r) and "sandbox" in r["content-security-policy"] and r["access-control-allow-origin"] == "null", "of its answer no cookie comes back, and no rule of its own", r)
r = {w: web(A + "to/" + w, head=FETCH)[1].get("location") for w in ("root", "below", "base", "full", "out", "box", "odd")}
ok(r == {"root": A + "list?a=1", "below": A + "to/below", "base": A + "list", "full": A + "list", "out": None, "box": None, "odd": None}, "it sends the browser on within its own address, and nowhere else", r)
ok(web(A + "same", head={**FETCH, "If-None-Match": '"5"'})[0] == 304 and "sandbox" not in web(A + "paper", head=LOAD)[1]["content-security-policy"], "304 goes through; a PDF has no sandbox, for no browser shows it in one")
c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=9)
t0 = time.monotonic()
c.request("GET", A + "drip", headers={"Host": f"localhost:{PORT}", **FETCH})
r_ = c.getresponse()
one = r_.read1(99), time.monotonic() - t0
ok(one[0] == b"drip0" and one[1] < 0.6 and r_.read() == b"drip1drip2", "what comes bit by bit is handed on bit by bit", one)
n = len(asked("spiele/work/liste"))
r = web(A + "x", "POST", b"", head={**FETCH, "Content-Length": "10000001"})[0], web(A + "x", "POST", iter([b"a"]), head={**FETCH, "Transfer-Encoding": "chunked"})[0], web(A + "x", "POST", b"", head={**FETCH, "Content-Length": "-1"})[0]
ok(r == (413, 411, 411) and len(asked("spiele/work/liste")) == n, "too much at once, and what does not say how much it is, never gets there", r)
ok(web(A + "x", "POST", b"y" * 9_000_000, head=FETCH)[0] == 200, "nine million bytes do")
den.SERVED[S].places = threading.BoundedSemaphore(2)
r = []
ts = [threading.Thread(target=lambda: r.append(web(A + "slow", head=FETCH)[0])) for _ in range(4)]
[t.start() for t in ts], [t.join() for t in ts]
ok(sorted(r) == [200, 200, 503, 503] and web(A + "x", head=FETCH)[0] == 200, "so many at once and no more, then it goes on", r)
wrong = "/s/~" + "0" * 32 + "/spiele/liste/"
r = web(wrong + "x", head=FETCH), web(wrong + "x", "POST", b"", head=FETCH), web("/s/spiele/liste/x", "POST", b"", head=FETCH), web("/s/spiele/liste/x", "DELETE")
ok([x[0] for x in r] == [401] * 4 and r[0][1]["x-den-again"] == "1" and "x-den-again" not in r[2][1] and r[0][1]["access-control-allow-origin"] == "null", "a key that is none: 401, with the sign by which the page loads itself anew", r)
with den.SERVING:       # so that the box has no look at them meanwhile, which would settle it
    den.SETTLED.clear()
    r = web(wrong + "x", head=FETCH), web(wrong.replace("liste", "keins") + "x", "POST", b"", head=FETCH), web(A + "x", head=FETCH)
ok([x[0] for x in r] == [503, 503, 200] and "x-den-again" not in r[0][1] and r[0][1]["retry-after"] == "1" and r[0][2] == r[1][2], "while the box has just begun such a page is told to ask again, whatever it asks for: loaded anew it would find nothing yet", r)
ok(until(den.SETTLED.is_set) and web(wrong + "x", head=FETCH)[0] == 401, "and as soon as what should run had its time to begin, it is sent to the new key")
ok(keyed(wrong + "b?c=1") == A + "b?c=1", "opened with an old key it gets a new one", keyed(wrong + "b?c=1"))
ok(web(A.replace("/liste/", "/zweite/") + "x", head=FETCH)[0] == 401, "a key opens the one program it was made for")
ok(web(A, head=LOAD, host="evil.example")[0] == 403 and web(A + "x", "OPTIONS", host="evil.example")[0] == 403, "and only at a name of the box")
ok({m: web("/api/state", m)[0] for m in ("PUT", "DELETE", "OPTIONS", "HEAD")} == dict(PUT=501, DELETE=501, OPTIONS=501, HEAD=501), "elsewhere the box takes GET and POST only, as before")
r = web("/s/spiele/zweite/", head=LOAD), web("/s/spiele/zweite/x", head=FETCH), web("/s/spiele/none/", head=LOAD), web("/s/none/x/", head=LOAD), web("/s/", head=LOAD), web("/s", head=LOAD)
ok(r[0][:1] == (302,) and r[0][1]["location"] == "/?view=gemacht" and [x[0] for x in r[1:]] == [503, 404, 404, 404, 404], "one that does not run: whoever opens it comes to the list of what there is; one that is not there: 404", [x[:2] for x in r])
s, n = den.SERVED[S], len(asked("spiele/work/liste"))
s.p.uid += 1          # as if another user's program stood at the port
r = web(A + "secret", head=FETCH)
s.p.uid -= 1
ok(r[0] == 503 and len(asked("spiele/work/liste")) == n and web(A + "x", head=FETCH)[0] == 200, "where somebody else listens not a word is said", r)
with socket.socket(socket.AF_INET6) as other:
    other.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
    other.bind(("::1", first))
    other.listen()
    ok(len(den.listening(first)) == 2 and web(A + "x", head=FETCH)[0] == 200, "who listens is read for both kinds of address", den.listening(first))
den.set_password("geheim")
r = web(A + "x", head=FETCH)[0], web("/s/spiele/liste/", head=LOAD)[0], web("/s/spiele/liste/", head={**LOAD, "Authorization": "Basic eDpnZWhlaW0="})
ok(r[:2] == (401, 401) and r[2][0] == 302 and web(r[2][1]["location"] + "x", head=FETCH)[0] == 200, "a new password for the page: the old key opens nothing; with it one gets a key, which then stands for it", r)
den.set_password("")

# ---------- 4. the page's list, and its folder ----------
print("\n4. what the page gets, and its folder")
r = api("/api/agents/spiele/pages")[1]
ok(r["pages"] == [] and r["programs"][0] == {"name": "liste", "what": "What we still need", "title": "The list", "url": "/s/spiele/liste/", "file": "/liste", "path": "work/liste/app.py", "state": "runs"} and r["programs"][1]["state"] == "stopped", "beside the pages of a Mate its programs", r)
(beasts / "spiele/work/liste/index.html").write_text("<title>inner</title>")
(beasts / "spiele/work/spiel").mkdir()
(beasts / "spiele/work/spiel/index.html").write_text("<title>Outer</title><script></script>")
(beasts / "spiele/work/liste/data/secret.json").write_text("{}")
r = [x["file"] for x in api("/api/agents/spiele/pages")[1]["pages"]], web("/m/spiele/liste/data/secret.json")[0], web("/m/spiele/liste/index.html")[0], web("/m/spiele/liste/data/")[0], web("/m/spiele/spiel/")[0]
ok(r == (["spiel/index.html"], 404, 200, 404, 200), "its folder is no page of the Mate, and what it keeps is served to nobody", r)
ok(den.picture(den.agent_dir("spiele"), "work/liste/data/asked")[0] is None and den.mate_file(den.agent_dir("spiele"), "liste/data") is None and den.mate_file(den.agent_dir("spiele"), "liste") is not None, "not as a picture either")
r = api("/api/made")[1]["made"]
ok([(x["mate"], [p["name"] for p in x["programs"]], [p["file"] for p in x["pages"]]) for x in r] == [("spiele", ["liste", "zweite"], ["spiel/index.html"])], "everything there is to open, by Mate", r)
r = api("/api/agents/spiele/program?name=liste")
ok(r[0] == 200 and "begun at" in r[1]["out"] and r[1]["state"] == "runs" and api("/api/agents/spiele/program?name=x")[0] == 404, "one of them with what it printed", r)
r = api("/api/agents/spiele/program", {"name": "liste", "do": "stop"}), state(S), api("/api/agents/spiele/program", {"name": "liste", "do": "start"}), api("/api/agents/spiele/program", {"name": "liste", "do": "x"}), api("/api/agents/spiele/program", {"name": "x", "do": "stop"}), api("/api/agents/none/program", {"name": "x", "do": "stop"})
ok(r[0][1]["program"]["state"] == "stopped" and r[1] == "stopped" and r[2][0] == 200 and [x[0] for x in r[3:]] == [400, 404, 404] and runs(S), "the person stops and starts it", r)

# ---------- 5. a Mate goes, and comes back ----------
print("\n5. a Mate rests, comes back, begins anew and goes")
n = len(DONE)
r = den.mate_away("retire", "spiele")
ok(r[1] == 200 and not GOING and S in den.kept(den.SERVE) and keyed("/s/spiele/liste/") == "", "retired: its program has ended before the folder moves", r)
looked_again()
ok(not GOING, "and is not begun")
r = den.mate_away("restore", "spiele")
ok(r[1] == 200 and runs(S) and state("spiele/zweite") == "stopped", "back: it runs again", r)
was = den.SERVED[S].p.pid
with den.GATE:
    den.MOVING["spiele"] = "anew"
looked_again()
ok(den.SERVED[S].p.pid == was, "a new conversation with the Mate does not touch it")
den.MOVING.clear()
lay("garten", "beet")
says("garten", "add", "beet", "x", "work/beet/app.py")
r = den.mate_away("delete", "garten", {"name": "garten", "where": "here"})
ok(r[1] == 200 and [k for k in den.kept(den.SERVE)] == [S, "spiele/zweite"] and len(GOING) == 1 and not (beasts / "garten").exists(), "deleted: ended, off the list, and gone", (r, den.kept(den.SERVE)))

# ---------- 6. a family ----------
print("\n6. it becomes a family")
mate("concierge")
mate("nutrition")
lay("nutrition", "einkauf", program(HTML % '<meta name="den-kind" content="other">'))
says("nutrition", "add", "einkauf", "Shopping", "work/einkauf/app.py")
c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=60)
c.request("POST", "/api/family/add", json.dumps({"name": "Mia", "kind": "child", "pin": "1357", "admin": {"name": "Paul", "pin": "2468"}}), {"Host": f"localhost:{PORT}", "X-Den": "1", "Content-Type": "application/json"})
r = c.getresponse()
r = r.status, json.loads(r.read()), dict(r.headers)
ok(r[0] == 200 and r[1]["left"] == [], "with programs running: they were ended first, else the keeper makes no person", r)
paul = re.match(r"den=([0-9a-f]{64})", r[2]["Set-Cookie"])[1]
mia, home = den.remember("p2", "", den.persons()["p2"]["pin"]), den.persons()["p0"]["place"]
ok(set(den.kept(den.SERVE)) == {"@Paul/spiele/liste", "@Paul/spiele/zweite", f"{home}/nutrition/einkauf"}, "each stands in the list by the new address of its Mate", list(den.kept(den.SERVE)))
S, N = "@Paul/spiele/liste", f"{home}/nutrition/einkauf"
ok(runs(S) and runs(N) and sorted((g.req["who"], g.req["place"], g.req["base"]) for g in GOING) == [("p0", home, f"/s/{den.quote(N)}/"), ("p1", "@Paul", "/s/%40Paul/spiele/liste/")], "and runs again, as its person's", [g.req for g in GOING])
ok(web(A + "x", head=FETCH)[0] == 401, "the key from before opens nothing")
with den.small(den.SERVE) as all_:       # as if the step had been cut off before the list was written
    all_["spiele/liste"] = all_.pop(S)
den.settle()
ok(S in den.kept(den.SERVE) and runs(S), "cut off there, the next start of the box brings it to its end")

mate("@Mia/schule")
lay("@Mia/schule", "quiz")
lay("@Mia/schule", "zettel", program(HTML % '<meta name="den-kind" content="other">'))
r = says("@Mia/schule", "add", "quiz", "A quiz", "work/quiz/app.py"), says("@Mia/schule", "add", "zettel", "Notes", "work/zettel/app.py")
ok([c for _, c in r] == [0, 0] and "/s/%40Mia/schule/quiz/" in r[0][0], "a child's Mate has its own", r)
r = {n_: (web("/s/@Mia/schule/zettel/", word=w, head=LOAD)[0::1][0], web("/s/@Mia/schule/zettel/", word=w, head=LOAD)[1].get("location", "")) for n_, w in (("mia", mia), ("paul", paul), ("nobody", ""))}
ok(r["mia"][1].startswith("/s/~") and r["paul"][1].startswith("/s/~") and r["mia"][1] != r["paul"][1] and r["nobody"][1] == "/?then=/s/%40Mia/schule/zettel/", "its person and the admin get in, each with a key of their own; who has not signed in is asked who it is", r)
Z, ZP = r["mia"][1], r["paul"][1]
h = json.loads(web(Z + "x", head=FETCH)[2])["head"], json.loads(web(ZP + "x", head=FETCH)[2])["head"]
ok([[x[k] for k in ("x-den-who", "x-den-name", "x-den-admin", "x-den-child")] for x in h] == [["p2", "Mia", "0", "1"], ["p1", "Paul", "1", "0"]], "the program is told who asks", h)
den.change_person("p2", {"name": "Mïa Ö"})
ok(json.loads(web(Z + "x", head=FETCH)[2])["head"]["x-den-name"] == "M%C3%AFa%20%C3%96", "a name with other letters is written as in an address")
r = web(f"/s/{den.quote(S)}/", word=mia, head=LOAD), web(f"/s/{den.quote(N)}/", word=mia, head=LOAD)
ok(r[0][0] == 404 and r[1][1]["location"].startswith("/s/~"), "of the admin's Mate she gets none, of the family's she does", [x[:2] for x in r])
F = r[1][1]["location"]
den.set_mate(f"{home}/nutrition", {"pages": "me"})
r = web(F + "x", head=FETCH)[0], web(F, head=LOAD)[0]
ok("only Paul can open it, nobody else" in den.serve_opens("@Paul/spiele") and "lets the whole family open it" in den.serve_opens("@Paul/spiele"), "its Mate is told that its person alone can open it, and where that is changed", den.serve_opens("@Paul/spiele"))
ok("The whole family" in den.serve_opens(f"{home}/nutrition"), "of the family's own Mate: the whole family", den.serve_opens(f"{home}/nutrition"))
den.set_mate(f"{home}/nutrition", {"pages": "family"})
ok(r == (404, 404) and web(F + "x", head=FETCH)[0] == 200, "closed to her, the key she has opens nothing any more", r)
den.set_mate("@Paul/spiele", {"pages": "family"})
ok(den.serve_opens("@Paul/spiele") == " The whole family can open it.", "and when that person has opened it, that too", den.serve_opens("@Paul/spiele"))
P = keyed(f"/s/{den.quote(S)}/x", mia, LOAD)
ok(P.startswith("/?play="), "opened to the family as its pages are, the game comes in the page that counts", P)
den.set_mate("@Mia/schule", {"pages": "me"})
r = api("/api/agents/@Mia/schule/program?name=quiz", None, mia)[0], api("/api/agents/@Paul/spiele/program?name=liste", None, mia)[0], api("/api/agents/@Paul/spiele/program", {"name": "liste", "do": "stop"}, mia)[0], api("/api/agents/@Paul/spiele/pages", None, mia)[0]
ok(r == (200, 404, 404, 200), "what it printed and the switch are for its own person, the list is for whoever may open it", r)
r = [(x["mate"], len(x["programs"])) for x in api("/api/made", None, mia)[1]["made"]]
ok(sorted(r) == sorted([("@Mia/schule", 2), (f"{home}/nutrition", 1), ("@Paul/spiele", 2)]), "all there is to open for her", r)

# ---------- 7. what it counts as ----------
print("\n7. what it counts as, and the time for playing")
r = web("/s/@Mia/schule/quiz/", word=mia, head=LOAD)
ok(r[0] == 302 and r[1]["location"] == "/?play=%2Fs%2F%2540Mia%2Fschule%2Fquiz%2F", "a game is opened inside the box's page", r[:2])
r = api("/api/play?page=/s/@Mia/schule/quiz/", None, mia)[1]
ok((r["mate"], r["file"], r["title"], r["kind"], r["each"], r["day"], r["left"], r["by"]) == ("@Mia/schule", "/quiz", "The list", "game", 3, 30, 180, "game") and r["src"].startswith("/s/~"), "there it has its time", r)
Q = r["src"]
ok(web(Q, head=FRAME)[0] == 200 and web(Q, head=LOAD)[1]["location"].startswith("/?play=") and web(Q + "x", head=FETCH)[0] == 200, "it answers in the frame, and not beside it")
r = api("/api/play", {"page": "/s/@Mia/schule/quiz/", "secs": 1}, mia)
ok(r[0] == 200 and 170 < r[1]["left"] < 180 and list(den.played("p2")["pages"]) == ["@Mia/schule/work//quiz"] and den.spent("p2")["pages"][0]["mate"] == "@Mia/schule", "what is played is counted, by its Mate", (r, den.played("p2")))
x = next(x for x in api("/api/agents/@Mia/schule/pages", None, mia)[1]["programs"] if x["name"] == "quiz")
ok(x["as"] == "game" and x["left"] < 180 and "marked" not in x, "the list says what is left", x)
mark = den.SERVED["@Mia/schule/quiz"].mark
(beasts / "@Mia/schule/work/quiz/data/stand.json").write_text('{"a": 1}')
says("@Mia/schule", "start", "quiz")
ok(den.SERVED["@Mia/schule/quiz"].mark == mark, "what it keeps makes no new game of it")
(beasts / "@Mia/schule/work/quiz/app.py").write_text(program() + "# better\n")
ok(den.SERVED["@Mia/schule/quiz"].mark == mark and says("@Mia/schule", "start", "quiz")[1] == 0 and den.SERVED["@Mia/schule/quiz"].mark != mark and api("/api/play?page=/s/@Mia/schule/quiz/", None, mia)[1]["left"] == 180, "a better version does, once it runs")
says("@Mia/schule", "stop", "quiz")
ok(api("/api/play?page=/s/@Mia/schule/quiz/", None, mia) == (409, {"error": "stopped"}), "one that does not run cannot be played")
says("@Mia/schule", "start", "quiz")
r = api("/api/agents/@Mia/schule/kind", {"file": "/quiz", "kind": "learn"}, paul)
x = next(x for x in r[1]["programs"] if x["name"] == "quiz")
ok(x["as"] == "learn" and x["marked"] == "game" and den.mates()["@Mia/schule"]["kinds"] == {"/quiz": "learn"} and api("/api/play?page=/s/@Mia/schule/quiz/", None, mia)[1]["left"] is None and api("/api/agents/@Mia/schule/kind", {"file": "/none", "kind": "learn"}, paul)[0] == 404
   and api("/api/agents/@Mia/schule/kind", {"file": "/quiz", "kind": "other"}, mia)[0] == 403, "the admin's word stands above it", r)
lay("@Mia/schule", "ohne", program(HTML % ""))
says("@Mia/schule", "add", "ohne", "x", "work/ohne/app.py")
ok(den.kind_program("@Mia/schule/ohne", den.kept(den.SERVE)["@Mia/schule/ohne"]) == "game", "one of a child's Mate that has a script and says nothing counts as a game")
says("@Mia/schule", "remove", "ohne")

# ---------- 8. the internet ----------
print("\n8. the internet for the small programs")
ok({w: (p["internet"], p["programs_internet"]) for w, p in den.persons().items() if w in ("p1", "p2")} == {"p1": (True, True), "p2": (False, True)} and all(g.req["open"] for g in GOING), "they have it, a child's too, whatever holds for its Mates")
n = len(DONE)
r = api("/api/family/p2/change", {"programs_internet": False}, paul)
ok(r[0] == 200 and until(lambda: [x[1:] for x in DONE[n:] if x[0] == "begin"].__len__() == 2) and runs("@Mia/schule/quiz") and runs("@Mia/schule/zettel"), "the admin takes it away", r)
ok([x[0] for x in DONE[n:]] == ["end", "end", "begin", "begin"] and {x[1] for x in DONE[n:]} == {"p2"} and [x[4] for x in DONE[n:]] == [True, True, False, False], "hers are all ended before the first begins anew without it, and nobody else's are touched", DONE[n:])
n = len(DONE)
api("/api/family/p2/change", {"internet": True, "messages": 7}, paul)
looked_again()
ok(len(DONE) == n, "what the Mates may reach changes nothing for them")
api("/api/family/p2/change", {"programs_internet": True, "internet": False}, paul)
ok(until(lambda: len(DONE) == n + 4) and all(g.req["open"] for g in GOING), "and given back", DONE[n:])
ok(api("/api/family/p2/change", {"programs_internet": "yes"}, paul)[1] == {"error": "frame", "which": "programs_internet"}, "it is on or off")

# ---------- 9. rooms, a Mate for all, a person who goes ----------
print("\n9. a room, a Mate that becomes the family's, a person who goes")
den.set_mate("@Mia/schule", {"lets": {"all": "write"}})
api("/api/family/add", {"name": "Tom", "kind": "adult", "pin": "8642"}, paul)
tom = den.remember("p3", "", den.persons()["p3"]["pin"])
room = "@Mia/schule~p3"
r = api(f"/api/agents/{room}/message", {"text": "hello"}, tom)
den.furnish(room)
d = den.agent_dir(room)
ok(r[0] == 200 and (d / "work/quiz/app.py").is_file() and not (d / "work/quiz/data").exists(), "into a room the program's file comes along, and what it keeps does not", r)
ok(says(room, "list")[1] == 3 and says(room, "add", "x", "x", "work/quiz/app.py")[1] == 3 and api(f"/api/agents/{room}/pages", None, tom)[1] == {"pages": [], "programs": []} and web(f"/s/{room}/quiz/", word=tom, head=LOAD)[0] == 404, "there none runs", says(room, "list"))
lay("@Paul/spiele", "liste/data", "x", "note.txt")
r = api("/api/agents/@Paul/spiele/give", {}, paul)
new = f"{home}/spiele/liste"
ok(r == (200, {"ok": True, "name": f"{home}/spiele"}) and new in den.kept(den.SERVE) and S not in den.kept(den.SERVE) and runs(new) and next(g.req["who"] for g in GOING if g.req["mate"] == "spiele") == "p0" and (beasts / home / "spiele/work/liste/data/note.txt").exists(),
   "the admin's Mate becomes the family's: its program goes along, with what it keeps, and runs as the family's", (r, list(den.kept(den.SERVE))))
r = api("/api/family/p2/remove", {}, paul)
ok(r[0] == 200 and until(lambda: not [g for g in GOING if g.req["who"] == "p2"]) and "@Mia/schule/quiz" in den.kept(den.SERVE) and web(Z + "x", head=FETCH)[0] == 401, "who is taken out: her programs rest, and her key is dead", r)
api("/api/family/add", {"name": "Mïa Ö", "kind": "child", "pin": "1357"}, paul)
ok(runs("@Mia/schule/quiz") and runs("@Mia/schule/zettel"), "added again they run again")
ok(not [x for x in den.LOG if "Traceback" in x], "no error in the box's log", [x for x in den.LOG if "Traceback" in x][:2])

for g in list(GOING):
    den.STILL.set()
    g.end()
print(f"\nchecks: {checks[0]}  problems: {len(bad)}", flush=True)
os._exit(1 if bad else 0)
