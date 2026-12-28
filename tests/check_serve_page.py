# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try a Mate's small programs (ticket 18) as people use them: a real browser with several windows, the box's real server in a program of its own that
is ended and started again, and the example of the Mates' skill `server`, copied by the skill's own line. One opens it from the view of all there
is to open, types a word and presses Enter; a second window sees it, and what is ticked there; what is typed stays text; its page reaches
nothing of the box; it is stopped, started, and its last lines read; a page that was left open over a start of the box goes on. Then a family:
a child's game in its frame with the time running, over a start of the box too; the way there for who has not signed in; the admin's switch.
And the example that ships: the weekly planner's shopping list, set up by its own tools, ticked by two, over a lost connection, a new week, and by the family.
The pretend keeper starts the programs as the user of this check and shuts nothing in: tests/check_serve.sh tries that. The server's answers one by
one: tests/check_serve.py. Every control of the page in both looks and five languages: tests/page_stub.py.
usage: python3 tests/check_serve_page.py <apps/den folder> <empty scratch folder> [language] [look: d or c]      needs google-chrome
It leaves pictures of the page in the scratch folder. Required at the end of the last line: "problems: 0"
"""
import base64, contextlib, datetime, http.server, json, os, shutil, signal, socket, struct, subprocess, sys, threading, time, urllib.request
from pathlib import Path

app, scratch, language, look = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), (sys.argv[3:] or ["Deutsch"])[0], (sys.argv[4:] or ["d"])[0]
beasts, conf = scratch / "beasts", scratch / "conf"
MATE, FOLDER = "einkauf", "2026-12-27_liste"


# ---------- the box: this file once more, with --box as its last word and its port before it ----------
def box(port):
    os.environ.update(DEN_CONF=str(conf), DEN_BEASTS=str(beasts), DEN_APP=str(app), HOME=str(scratch / "home"), GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", DEN_DEFAULT_HARNESS="claude", DEN_PORT=str(port))
    os.environ["PATH"] = str(app / "bin") + ":" + os.environ["PATH"]
    for k in ("DEN_OPENCODE_MODEL", "DEN_CLAUDE_MODEL", "DEN_VIBE_MODEL", "DEN_PASSWORD", "DEN_LANGUAGE", "DEN_AGENT", "DEN_WORD", "DEN_HOSTS"):
        os.environ.pop(k, None)
    sys.path.insert(0, str(app / "server"))
    import den

    class Going:
        """The connection behind which a program lives."""
        def __init__(self, req, fds):
            d = beasts / ("" if req["place"] == "." else req["place"]) / req["mate"] / "work" / req["folder"]
            (d / "data").mkdir(exist_ok=True)
            self.req, self.p = req, subprocess.Popen(["/usr/bin/python3", "-I", "-B", "-u", req["file"]], cwd=d, stdin=fds[0], stdout=fds[1], stderr=fds[2], start_new_session=True,
                                                     env={"PORT": str(req["port"]), "BASE_PATH": req["base"], "DEN_DATA": str(d / "data"), "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"})
            going.append(self)

        def close(self): pass

        def settimeout(self, secs): pass

        def shutdown(self, how=None):
            with contextlib.suppress(ProcessLookupError):
                os.killpg(self.p.pid, signal.SIGKILL)

        def readline(self):
            code = self.p.wait()
            with contextlib.suppress(ValueError):
                going.remove(self)
            return json.dumps({"code": code}).encode()

    class Conn:
        def close(self): pass

    going = []

    def keeper(req, fds=(), secs=60):
        if req["do"] == "way":
            return {"way": "landlock", "why": "", "rights": True, "enters": True}, Conn(), None
        if req["do"] == "person":
            os.makedirs(beasts / req["place"], exist_ok=True)
        elif req["do"] == "move":
            os.rename(beasts / req["mate"], beasts / req["place"] / req["mate"])
        elif req["do"] == "serve":
            g = Going(req, fds)
            return {"ok": True, "pid": g.p.pid, "uid": os.getuid()}, g, g
        return {"home": str(scratch / "home"), "uid": 52000}, Conn(), None

    def goes(*_):
        for g in list(going):
            g.shutdown()
        os._exit(0)
    signal.signal(signal.SIGTERM, goes)
    den.keeper = keeper
    den.installed = den.signed_in = lambda h: True
    den.opencode_models = lambda refresh=True: ["opencode/deepseek-v4.1-flash-free"]
    den.claude_models = lambda refresh=True: [{"value": "sonnet", "name": "Sonnet 5.6"}]
    den.vibe_models = lambda small=False: []
    den.ts_status = lambda: {"available": False, "state": "missing"}
    den.log = lambda *a: print(*a, file=sys.stderr, flush=True)
    den.tick = lambda *a: None
    first = 10_000 + port % 200 * 100
    den.SERVE_PORTS = range(first, first + 100)
    den.APART["why"] = ""        # one person whose Mates' runs go through the keeper
    if not den.settings().get("language"):
        den.save_settings({"language": language, "look": look})

    def asked():
        """What this check wants of the box beside its page: a line of JSON each."""
        for line in sys.stdin:
            q = json.loads(line)
            if q["do"] == "serve":          # as bin/den-serve in a run of that Mate, by the Mates' door
                den.WORDS["w"] = {"mate": q["mate"], "who": den.runner_of(den.agent_dir(q["mate"]))[0], "uid": 5, "hops": 0, "asked": 0, "sent": 0}
                r = den.answered(json.dumps({"word": "w", "do": ["serve", *q["words"]]}).encode(), 5)
                a = r.get("out") or r.get("err")
            elif q["do"] == "family":
                a = den.become_family({"admin": {"name": "Paul", "pin": "1111"}, "name": "Mia", "kind": "child", "pin": "2222"}) and None
                subprocess.run(["den-spawn", "schule", "claude", "Baut mit Mia."], check=True, capture_output=True, stdin=subprocess.DEVNULL)
                den.give_mate("schule", "p2")
                den.set_loop(beasts / "@Mia/schule", False)
                for w in ("p1", "p2"):
                    den.set_own(w, {"look": look})
            elif q["do"] == "open":         # who reaches the internet now, by what the keeper was asked for
                a = {g.req["mate"]: g.req["open"] for g in going}
            print(json.dumps(a), flush=True)
    threading.Thread(target=asked, daemon=True).start()
    threading.Thread(target=den.serve_thread, daemon=True).start()
    den.Page(("127.0.0.1", port), den.H).serve_forever()


if sys.argv[-1] == "--box":
    sys.dont_write_bytecode = True
    box(int(sys.argv[-2]))
    sys.exit()

if scratch.exists() and any(scratch.iterdir()):
    sys.exit("the scratch folder must be empty")
chrome = shutil.which("google-chrome") or shutil.which("chromium") or sys.exit("no browser: google-chrome is not here")
for d in (beasts, conf, scratch / "home"):
    d.mkdir(parents=True)
bad, checks = [], [0]


def ok(cond, what, said=""):
    checks[0] += 1
    print(("ok   " if cond else "FAIL ") + what + ("" if cond or said == "" else "   | " + " ".join(str(said).split())[:600]), flush=True)
    if not cond:
        bad.append(what)


with socket.create_server(("127.0.0.1", 0)) as free:
    PORT = free.getsockname()[1]
BASE = f"http://localhost:{PORT}"
BOX = None


def box_on():
    global BOX
    BOX = subprocess.Popen([sys.executable, __file__, *map(str, (app, scratch, language, look, PORT)), "--box"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(scratch / "box.txt", "a"), text=True)
    for _ in range(150):
        with contextlib.suppress(OSError):
            urllib.request.urlopen(BASE + "/icon.svg", timeout=2).close()
            return
        time.sleep(0.1)
    raise SystemExit("FAIL the box does not begin\n\nchecks: 1  problems: 1")


def box_off():
    BOX.terminate()
    BOX.wait(10)


def tell(**q):
    BOX.stdin.write(json.dumps(q) + "\n")
    BOX.stdin.flush()
    return json.loads(BOX.stdout.readline())


# ---------- the browser: Chrome's own protocol over a WebSocket ----------
class Tab:
    """One window or frame of the browser."""

    def __init__(self, at):
        self.id, self.n = at["id"], 0
        host, _, path = at["webSocketDebuggerUrl"].removeprefix("ws://").partition("/")
        self.s = socket.create_connection(("127.0.0.1", int(host.rpartition(":")[2])), 30)
        self.s.sendall(f"GET /{path} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
        self.r = self.s.makefile("rb")
        while self.r.readline().strip():
            pass

    def cmd(self, method, **params):
        self.n += 1
        b, mask = json.dumps({"id": self.n, "method": method, "params": params}).encode(), os.urandom(4)
        size = bytes([0x80 | len(b)]) if len(b) < 126 else b"\xfe" + struct.pack(">H", len(b)) if len(b) < 65536 else b"\xff" + struct.pack(">Q", len(b))
        self.s.sendall(b"\x81" + size + mask + bytes(x ^ mask[i % 4] for i, x in enumerate(b)))
        while True:
            said, last = b"", False
            while not last:
                a, n = self.r.read(2)
                n = struct.unpack(">H", self.r.read(2))[0] if n == 126 else struct.unpack(">Q", self.r.read(8))[0] if n == 127 else n
                said, last = said + self.r.read(n), a & 0x80
            d = json.loads(said or b"{}")
            if d.get("id") == self.n:
                return d.get("result") or {"error": d.get("error")}

    def js(self, what):
        """What this comes to in the page, a promise too. An error is said as one."""
        r = self.cmd("Runtime.evaluate", expression=what, returnByValue=True, awaitPromise=True, userGesture=True)
        return f"error: {r['exceptionDetails'].get('exception', {}).get('description')}" if "exceptionDetails" in r else r.get("result", {}).get("value")

    def until(self, what, secs=12):
        end, said = time.monotonic() + secs, None
        while time.monotonic() < end:
            with contextlib.suppress(OSError, ValueError):
                said = self.js(what)
                if said and not str(said).startswith("error:"):
                    return said
            time.sleep(0.1)
        return None

    def press(self, sel):
        """A press with the mouse in the middle of what this names, as a hand does it."""
        at = self.until(f"(() => {{ const e = document.querySelector({json.dumps(sel)}); if (!e) return null; e.scrollIntoView({{block: 'center'}}); const b = e.getBoundingClientRect(); return b.width ? [b.left + b.width / 2, b.top + b.height / 2] : null; }})()")
        if not at:
            return ok(False, f"there to press: {sel}")
        for kind in ("mousePressed", "mouseReleased"):
            self.cmd("Input.dispatchMouseEvent", type=kind, x=at[0], y=at[1], button="left", clickCount=1)

    def type(self, text, enter=True):
        self.cmd("Input.insertText", text=text)
        if enter:
            for kind in ("keyDown", "keyUp"):
                self.cmd("Input.dispatchKeyEvent", type=kind, key="Enter", code="Enter", windowsVirtualKeyCode=13, **({"text": "\r"} if kind == "keyDown" else {}))

    def go(self, path):
        self.cmd("Page.navigate", url=BASE + path)

    def front(self):
        self.cmd("Page.bringToFront")

    def size(self, w, h):
        self.cmd("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=w < 700)

    def picture(self, name):
        (scratch / f"{name}.png").write_bytes(base64.b64decode(self.cmd("Page.captureScreenshot", format="png").get("data") or ""))


def tabs(kind="page"):
    with urllib.request.urlopen(f"http://127.0.0.1:{DEBUG}/json", timeout=10) as r:
        return [x for x in json.load(r) if x["type"] == kind]


def found(part, kind="page", secs=12, but=()):
    """The window, or the frame, whose address holds this."""
    end = time.monotonic() + secs
    while time.monotonic() < end:
        for x in tabs(kind):
            if part in x["url"] and x["id"] not in but:
                return Tab(x)
        time.sleep(0.1)
    raise SystemExit(f"FAIL no {kind} with {part}: {[x['url'] for x in tabs(kind)]}\n\nchecks: {checks[0]}  problems: {len(bad) + 1}")


def window(path):
    with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{DEBUG}/json/new?{BASE}{path}", method="PUT"), timeout=10) as r:
        return Tab(json.load(r))


T = lambda key, **gaps: PAGE.js(f"t({json.dumps(key)}, {json.dumps(gaps)})")
WORDS = "[...document.querySelectorAll('#list span')].map(e => e.textContent + (e.className ? '+' : '')).join()"

BAR = "!!document.querySelector('#bar') && !!document.querySelector('#bar').textContent"
TICKED = "document.querySelectorAll('ul.shop input:checked').length"


# ---------- the planner, as its Mate runs its tools: den-serve asks the box here through this check ----------
class Bridge(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        mate, *words = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        with TALK:
            said = tell(do="serve", mate=mate, words=words)
        self.send_response(200), self.end_headers(), self.wfile.write(said.encode())

    def log_message(self, *a):
        pass


TALK, BRIDGE = threading.Lock(), http.server.ThreadingHTTPServer(("127.0.0.1", 0), Bridge)
threading.Thread(target=BRIDGE.serve_forever, daemon=True).start()
(scratch / "bin").mkdir()
(scratch / "bin/den-serve").write_text(f"""#!/usr/bin/python3
import json, os, sys, urllib.request
said = urllib.request.urlopen("http://127.0.0.1:{BRIDGE.server_port}", json.dumps([os.environ["DEN_AGENT"], *sys.argv[1:]]).encode()).read().decode()
print(said)
sys.exit(3 if said.startswith("not ") or "does not run" in said or "you have no" in said else 0)
""")
(scratch / "bin/den-serve").chmod(0o755)


def planner(mate):
    subprocess.run([str(app / "bin/den-spawn"), mate, "claude", "nutrition"], check=True, capture_output=True, stdin=subprocess.DEVNULL,
                   env={**os.environ, "DEN_APP": str(app), "DEN_BEASTS": str(beasts), "HOME": str(scratch / "home"), "PATH": f"{app / 'bin'}:{os.environ['PATH']}", "GIT_CONFIG_GLOBAL": "/dev/null"})


def tools(mate, *words):
    """What a tool of the planner prints."""
    r = subprocess.run([sys.executable, *words], cwd=beasts / mate, capture_output=True, text=True, env={**os.environ, "DEN_AGENT": mate, "PATH": f"{scratch / 'bin'}:{app / 'bin'}:{os.environ['PATH']}"})
    return r.stdout + r.stderr


def plan(mate, day):
    """The example week, from this day on."""
    week = json.loads((app / "beasts/nutrition/ref/week.example.json").read_text())
    week.update(week_of=day, language={"Deutsch": "de", "Français": "fr", "Italiano": "it", "Español": "es"}.get(language, "en"))
    for n, m in enumerate(week["meals"]):
        if "date" in m:
            m["date"] = (datetime.date.fromisoformat(day) + datetime.timedelta(days=n)).isoformat()
    d = beasts / mate / "work" / f"{day}_week"
    d.mkdir()
    (d / "week.json").write_text(json.dumps(week))
    return tools(mate, "tools/portions.py", f"work/{day}_week/week.json") + tools(mate, "tools/share.py", f"work/{day}_week")


def list_data(mate):
    return "".join(f.read_text() for f in (beasts / mate / "work/shopping-list/data").glob("*.json"))


# ---------- one person ----------
print("1. from the Mate to the program", flush=True)
subprocess.run([str(app / "bin/den-spawn"), MATE, "claude", "Kauft ein."], check=True, capture_output=True, stdin=subprocess.DEVNULL,
               env={**os.environ, "DEN_APP": str(app), "DEN_BEASTS": str(beasts), "HOME": str(scratch / "home"), "PATH": f"{app / 'bin'}:{os.environ['PATH']}", "GIT_CONFIG_GLOBAL": "/dev/null"})
home = beasts / MATE
skill = (home / ".agents/skills/server/SKILL.md").read_text()
line = next(x.strip().strip("`") for x in skill.splitlines() if x.strip().startswith("`sed -n"))
(home / "work" / FOLDER).mkdir()
r = subprocess.run(["bash", "-c", line.replace("<folder>", FOLDER)], cwd=home, capture_output=True, text=True)
ok(r.returncode == 0 and (home / f"work/{FOLDER}/app.py").read_text().startswith("import http.server"), "the skill's own line lays its example into the work folder", r)
box_on()
add = next(x.strip().strip("`") for x in skill.splitlines() if x.strip().startswith("`den-serve add"))
r = tell(do="serve", mate=MATE, words=["add", "shopping", "Our shopping list", f"work/{FOLDER}/app.py"])
ok('den-serve add shopping "Our shopping list" work/<folder>/app.py' == add and "ready: shopping" in r and f"/s/{MATE}/shopping/" in r and "den-kind" not in r, "told to the box as the skill says it, it runs, and the box says the address", r)

prof = scratch / "browser"
CHROME = subprocess.Popen([chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-first-run", "--password-store=basic", "--hide-scrollbars", "--window-size=1280,900", "--remote-debugging-port=0", f"--user-data-dir={prof}", "about:blank"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(200):
        if (prof / "DevToolsActivePort").exists() and (prof / "DevToolsActivePort").read_text().strip():
            break
        time.sleep(0.1)
    DEBUG = int((prof / "DevToolsActivePort").read_text().split()[0])
    PAGE = found("about:blank")
    PAGE.size(1280, 900)
    PAGE.go("/icon.svg")
    PAGE.until("document.readyState === 'complete'")
    PAGE.js("localStorage.setItem('den-look-asked', '1')")
    PAGE.go("/")
    ok(PAGE.until("!!S && !!document.querySelector('#hlist [data-go=gemacht]')") and PAGE.until(f"document.querySelector('#hlist [data-go=gemacht]').textContent.includes({json.dumps(T('made_1'))})"), "the start page says that there is one thing to open", PAGE.js("document.querySelector('#hlist').textContent"))
    ok(PAGE.js("document.querySelectorAll('.hmade').length") == 1, "and on whose card")
    PAGE.press("#hlist [data-go=gemacht]")
    ok(PAGE.until("view === 'gemacht' && !!document.querySelector('#made li.prog a')") and PAGE.js("document.querySelector('#made li.prog').textContent").count("Our shopping list") == 1, "the view of all there is to open has it, with what it is for", PAGE.js("document.querySelector('#made').textContent"))
    PAGE.picture("made")
    PAGE.press("#made li.prog a")
    A = found("/s/~")
    ok(A.until("document.title === 'Shopping list' && !!document.querySelector('#word')") and A.js("location.pathname").endswith(f"/{MATE}/shopping/"), "a press on its name opens it in a window of its own", A.js("location.href"))

    print("\n2. two windows", flush=True)
    A.size(390, 844)
    A.press("#word")
    A.type("Milch")
    ok(A.until(f"{WORDS} === 'Milch' && document.querySelector('#word').value === ''"), "a word and Enter: it stands in the list, and the field is empty", A.js(WORDS))
    B = window(f"/s/{MATE}/shopping/")
    B.size(390, 844)
    ok(B.until(f"{WORDS} === 'Milch'"), "a second window, opened by the address in the answer, shows it too", B.js(WORDS))
    B.front()
    B.press("#word")
    B.type("<b>Brot</b> & 'Öl'")
    ok(B.until(f"{WORDS} === \"Milch,<b>Brot</b> & 'Öl'\" && !document.querySelector('#list b')"), "what is typed is shown as it was typed, and is no part of the page", B.js(WORDS))
    A.front()
    ok(A.until(f"{WORDS}.split(',').length === 2", 8), "the first window sees it within seconds, without being loaded anew", A.js(WORDS))
    A.press("#list li:first-child input")
    ok(A.until(f"{WORDS}.startsWith('Milch+')"), "ticked", A.js(WORDS))
    B.front()
    ok(B.until(f"{WORDS}.startsWith('Milch+')", 8), "and ticked in the second window too", B.js(WORDS))
    A.picture("list")
    kept = json.loads((home / f"work/{FOLDER}/data/items.json").read_text())
    ok([(x["word"], x["done"]) for x in kept] == [("Milch", True), ("<b>Brot</b> & 'Öl'", False)] and not list((home / f"work/{FOLDER}/data").glob("*.new")), "it lies in the Mate's folder, whole", kept)
    r = A.js("Promise.all(['/api/state', '/', '/m/einkauf/', 'http://127.0.0.1:%d/api/state', 'https://example.org/'].map(u => fetch(u).then(() => 'in', () => 'out'))).then(x => x.join())" % PORT)
    ok(r == "out,out,out,out,out", "from its page a script reaches neither the box nor another address", r)
    ok(A.js("(() => { try { return document.cookie || 'none'; } catch (e) { return 'shut'; } })()") == "shut" and A.js("(() => { try { return String(window.opener); } catch (e) { return 'shut'; } })()") == "null", "nor a cookie, nor the window it was opened from")

    print("\n3. stopped, started, its last lines", flush=True)
    PAGE.front()
    PAGE.press('#made [data-prog="stop"]')
    ok(PAGE.until(f"document.querySelector('#made li.prog').textContent.includes({json.dumps(T('sv_stopped'))}) && !document.querySelector('#made li.prog a')"), "stopped from the view, and its name opens nothing now", PAGE.js("document.querySelector('#made').textContent"))
    A.front()
    ok(A.js("send({word: 'x'})") is False and A.js("document.querySelectorAll('#list li').length") == 2, "its page, still open, keeps what it shows; what is sent now does not get there")
    C = window(f"/s/{MATE}/shopping/")
    ok(C.until("location.search === '?view=gemacht' && view === 'gemacht' && !!document.querySelector('#made li.prog')"), "who opens its address now comes to that view", C.js("location.href"))
    C.press('#made [data-prog="start"]')
    ok(C.until("!!document.querySelector('#made li.prog a')"), "and starts it there", C.js("document.querySelector('#made').textContent"))
    A.front()
    A.press("#word")
    A.type("Käse")
    ok(A.until(f"{WORDS}.split(',').length === 3"), "the page that was open goes on, with what was there before", A.js(WORDS))
    (home / f"work/{FOLDER}/app.py").write_text("import sys\nprint('half a program')\nsys.exit('KeyError: <b>points</b>')\n")
    r = tell(do="serve", mate=MATE, words=["start", "shopping"])
    ok("does not run: it ended" in r and "KeyError: <b>points</b>" in r, "a Mate that broke it is told with its last lines", r)
    C.front()
    C.press('#made [data-prog="out"]')
    ok(C.until("document.querySelector('#made pre') && document.querySelector('#made pre').textContent.includes('KeyError: <b>points</b>')"), "the person reads the same lines, as text", C.js("document.querySelector('#made').textContent"))
    ok(C.js("document.querySelector('#made li.prog .state').textContent") in (T("sv_waits"), T("sv_starts")), "and that it is begun again", C.js("document.querySelector('#made li.prog .state').textContent"))
    C.picture("fell")
    subprocess.run(["bash", "-c", line.replace("<folder>", FOLDER)], cwd=home, check=True)
    r = tell(do="serve", mate=MATE, words=["start", "shopping"])
    ok("begun anew: shopping" in r and C.until("!!document.querySelector('#made li.prog a')"), "mended and begun anew it is there again", r)

    print("\n4. the box starts again while a page is open", flush=True)
    A.front()
    ok(A.until(f"{WORDS}.split(',').length === 3"), "the list is open")
    key = A.js("location.pathname")
    A.js("window.sameLoad = true")
    box_off()
    time.sleep(4)
    ok(A.js(f"{WORDS}.split(',').length") == 3 and A.js("window.sameLoad") is True, "while the box is away the page stays and shows what it had")
    box_on()
    ok(A.until("window.sameLoad === undefined && document.title === 'Shopping list' && document.querySelectorAll('#list li').length === 3", 25) and A.js("location.pathname") != key and A.js("location.pathname").endswith(f"/{MATE}/shopping/"),
       "when the box is back it loads itself anew, at its new address and nowhere else, and shows all three", (A.js("location.href"), A.js("document.body.textContent")[:200]))
    A.press("#word")
    A.type("Eier")
    ok(A.until(f"{WORDS}.endsWith(',Eier')"), "and one types on", A.js(WORDS))

    # ---------- the planner's shopping list ----------
    print("\n5. the planner's shopping list", flush=True)
    planner("nutrition")
    first = plan("nutrition", "2026-12-28")
    ok("The shopping list: /s/nutrition/shopping/\n" in first and "The week with its recipes: /s/nutrition/shopping/2026-12-28_week/\n" in first and "sees what the others have ticked" in first, "a week is planned, and the planner's own script has the box run the list", first)
    D, E = window("/s/nutrition/shopping/"), window("/s/nutrition/shopping/")
    ok(D.until(f"{BAR} && location.pathname.endsWith('/nutrition/shopping/2026-12-28_week/shopping.html')") and E.until(BAR), "its address opens the newest week's list", D.js("location.href"))
    stays = D.js("document.querySelector('#stay').textContent")
    D.size(390, 844), E.size(390, 844)
    D.front()
    D.press("ul.shop li:nth-child(2) label")
    E.front()
    ok(E.until(f"{TICKED} === 1", 8) and E.js("document.querySelector('#fill').style.getPropertyValue('--w')") != "0%", "ticked on one phone, it is ticked on the other", (D.js(TICKED), E.js(TICKED)))
    E.press("ul.shop li:nth-child(1) label")
    E.until("false", 0.5)
    D.front()          # a window that nobody sees does not ask, and asks at once when it is seen again
    ok(D.until(f"{TICKED} === 2", 8), "and the other way round", D.js(TICKED))
    D.picture("list_phone")
    ok(stays and stays != E.js("document.querySelector('#stay').dataset.open"), "below it stands that all see the same ticks", stays)
    tell(do="serve", mate="nutrition", words=["stop", "shopping"])
    D.front()
    D.press("ul.shop li:nth-child(3) label")
    ok(D.until(f"{TICKED} === 3") and D.until("[...document.querySelectorAll('.bar small')].some(e => getComputedStyle(e).display !== 'none')", 8) and D.js(TICKED) == 3, "without a connection the list says so, and the tick stays", D.js("document.querySelector('.bar').textContent"))
    D.picture("list_lost")
    time.sleep(1)
    ok(E.js(TICKED) == 2, "nobody else sees it yet")
    tell(do="serve", mate="nutrition", words=["start", "shopping"])
    ok(D.until("getComputedStyle(document.querySelector('.bar small')).display === 'none'", 15) and not E.front() and E.until(f"{TICKED} === 3", 8), "when it is back the tick goes out by itself", (D.js(TICKED), E.js(TICKED)))
    D.press("a.top")
    ok(D.until("document.querySelectorAll('a.day').length > 1"), "from the list one comes to the week", D.js("location.href"))
    D.press("a.day")
    ok(D.until("!!document.querySelector('ol.steps')") and D.js("document.querySelector('.end .go').getAttribute('href')") == "shopping.html", "and to a recipe")
    D.press(".end .go")
    ok(D.until(f"{BAR} && {TICKED} === 3"), "and back to the same ticks", D.js("location.href"))
    D.go("/m/nutrition/2026-12-28_week/shopping.html")
    ok(D.until(f"{BAR} && location.pathname.startsWith('/m/') && !document.querySelector('#shared').hidden") and D.js(TICKED) == 0, "the page itself keeps ticks of its own, and shows the way to the list of all", D.js("location.href"))
    D.picture("list_page")
    D.press("#shared")
    ok(D.until(f"location.pathname.startsWith('/s/~') && {TICKED} === 3"), "one press leads there", D.js("location.href"))
    r = tools("nutrition", "tools/share.py", "bought")
    ok(r.startswith("The list in work/2026-12-28_week: 3 of 10 ticked off") and r.count("\n- ") == 10 and "Not ticked off:" in r, "the planner reads what was ticked off", r)
    second = plan("nutrition", "2027-01-04")
    ok("The shopping list: /s/nutrition/shopping/\n" in second and tell(do="serve", mate="nutrition", words=["list"]).count("/s/") == 1, "the next week needs no other program", second)
    E.go("/s/nutrition/shopping/")
    ok(E.until(f"{BAR} && location.pathname.includes('2027-01-04_week') && {TICKED} === 0"), "the same address opens the new week's list, with no tick", E.js("location.href"))
    E.js("document.querySelector('a[href*=\"2026-12-28_week\"]').scrollIntoView({block: 'center'})")
    E.picture("list_next")
    E.press('a[href*="2026-12-28_week"]')
    ok(E.until(f"location.pathname.includes('2026-12-28_week') && {TICKED} === 3"), "and below it one comes to the week before, ticks and all", E.js("location.href"))
    PAGE.front()
    PAGE.go("/?view=helfer&h=nutrition")
    ok(PAGE.until("!!document.querySelector('#pages li.prog a')") and "2026" not in PAGE.js("document.querySelector('#pages li.prog').textContent"), "with the planner it stands by a name that holds for every week", PAGE.js("location.href + ' ' + view + ' ' + cur + ' ' + document.querySelector('#pages').innerHTML"))
    tell(do="serve", mate="nutrition", words=["stop", "shopping"])
    r = tools("nutrition", "tools/share.py", "work/2027-01-04_week")
    ok("The shopping list: /m/nutrition/2027-01-04_week/shopping.html" in r and "Each phone has its own ticks there." in r and "stopped" in tell(do="serve", mate="nutrition", words=["list"]), "stopped by the person it stays so, and the list is the page", r)
    D.go("/m/nutrition/2027-01-04_week/shopping.html")
    ok(D.until(BAR) and D.js("document.querySelector('#shared')") is None, "which then shows no way to what does not run")
    tell(do="serve", mate="nutrition", words=["start", "shopping"])
    r = tools("nutrition", "tools/share.py", "work/2027-01-04_week")
    ok("/s/nutrition/shopping/" in r, "started again, it is the list of all once more", r)

    # ---------- a family ----------
    print("\n6. a child's game, in its frame", flush=True)
    for t in (A, B, C, D, E):
        t.cmd("Page.close")
    tell(do="family")
    child = beasts / "@Mia/schule"
    (child / "work/punkte").mkdir()
    (child / "work/punkte/app.py").write_text((home if home.exists() else beasts / "@Paul" / MATE).joinpath(f"work/{FOLDER}/app.py").read_text().replace('content="other"', 'content="game"').replace("Shopping list", "Punkte"))
    r = tell(do="serve", mate="@Mia/schule", words=["add", "punkte", "Unsere Punkte", "work/punkte/app.py"])
    ok("ready: punkte" in r, "the child's Mate has a game with a program behind it", r)
    PAGE.front()
    PAGE.go("/s/@Mia/schule/punkte/")
    ok(PAGE.until("location.search.startsWith('?then=') && !document.querySelector('#who').hidden && document.querySelectorAll('#who .door').length > 1"), "who has not signed in is asked who it is first", PAGE.js("location.href"))
    PAGE.js("fetch('/api/signin', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-Den': '1'}, body: JSON.stringify({who: 'p2', pin: '2222'})}).then(() => refresh())")
    ok(PAGE.until("location.search.startsWith('?play=/s/') || location.search.startsWith('?play=%2Fs%2F')") and PAGE.until("!!document.querySelector('#pl-stage iframe') && /\\d:\\d\\d/.test(document.querySelector('#pl-time').textContent)"), "then it comes to the game, in the box's page, with the time running", PAGE.js("location.href + document.querySelector('#play').textContent"))
    F = found("/s/~", "iframe")
    F.until("!!document.querySelector('#word')")
    F.js("document.querySelector('#word').focus()")
    F.type("Sieben")
    ok(F.until(f"{WORDS} === 'Sieben'"), "typed and sent from inside the frame", F.js(WORDS))
    PAGE.picture("play")
    left, was = PAGE.js("PLAY.left"), PAGE.js("document.querySelector('#pl-stage iframe').src")
    box_off()
    time.sleep(2)
    box_on()
    new = PAGE.until(f"document.querySelector('#pl-stage iframe') && document.querySelector('#pl-stage iframe').src !== {json.dumps(was)} && document.querySelector('#pl-stage iframe').src", 30) or was
    F = found(new.partition(str(PORT))[2], "iframe")
    ok(F.until(f"{WORDS} === 'Sieben'", 25) and PAGE.js("PLAY.over") is False and 0 < PAGE.js("PLAY.left") < left, "over a start of the box the frame gets its new address, the game goes on, and so does the time", (PAGE.js("PLAY.left"), left, F.js(WORDS)))
    F.js("document.querySelector('#word').focus()")
    F.type("Acht")
    ok(F.until(f"{WORDS} === 'Sieben,Acht'"), "and one plays on", F.js(WORDS))
    tell(do="serve", mate="@Mia/schule", words=["stop", "punkte"])
    stands = T("pl_stopped")
    PAGE.go("/s/@Mia/schule/punkte/")
    ok(PAGE.until(f"!!document.querySelector('#pl-stage h2') && document.querySelector('#pl-stage h2').textContent === {json.dumps(stands)}"), "stopped, the page says that it does not run now", PAGE.js("document.querySelector('#play').textContent"))
    tell(do="serve", mate="@Mia/schule", words=["start", "punkte"])
    ok(PAGE.until("!!document.querySelector('#pl-stage iframe')", 15), "and opens it by itself as soon as it does")
    PAGE.press("#pl-back")
    ok(PAGE.until("view === 'helfer' && cur === '@Mia/schule' && !!document.querySelector('#pages li.prog a')") and PAGE.js("document.querySelectorAll('#pages [data-prog]').length") == 0 and "min" in PAGE.js("document.querySelector('#pages li.prog').textContent").lower(),
       "back at its Mate the child sees the game with the minutes that are left, and no button of the box", PAGE.js("document.querySelector('#pages').textContent"))
    PAGE.picture("child")
    r = PAGE.js("fetch('/api/made').then(r => r.json()).then(r => r.made.map(x => x.mate).join())")
    ok("@Mia/schule" in r and "@Paul" not in r, "what the child may open is its own and the family's, not the admin's", r)

    home_ = PAGE.js("famPlace()")
    r = PAGE.js(f"fetch('/api/made').then(r => r.json()).then(r => r.made.filter(x => x.mate === {json.dumps(home_ + '/nutrition')}).map(x => x.programs.map(p => p.url).join()).join())")
    ok(r.endswith("/nutrition/shopping/"), "the planner is the family's now, and so is its list", r)
    PAGE.go(f"/m/{home_}/nutrition/2026-12-28_week/shopping.html")
    ok(PAGE.until(f"{BAR} && !document.querySelector('#shared').hidden"), "the child opens the page of the week", PAGE.js("location.href"))
    PAGE.press("#shared")
    ok(PAGE.until(f"location.pathname.startsWith('/s/~') && {TICKED} === 3", 15), "and comes to the list of all, with the ticks from before", PAGE.js("location.href"))
    PAGE.press("ul.shop li:nth-child(1) label")
    end = time.monotonic() + 8
    while time.monotonic() < end and "2 of 10" not in tools(f"{home_}/nutrition", "tools/share.py", "bought", "work/2026-12-28_week"):
        time.sleep(0.2)
    PAGE.press("ul.shop li:nth-child(1) label")
    while time.monotonic() < end and "Mia" not in list_data(f"{home_}/nutrition"):
        time.sleep(0.2)
    ok("Mia" in list_data(f"{home_}/nutrition"), "what she ticks is kept with her name", list_data(f"{home_}/nutrition"))
    r = tools(f"{home_}/nutrition", "tools/share.py", "work/2027-01-04_week")
    ok("The whole family can open it." in r, "and the planner is told that the whole family can open it", r)
    PAGE.go("/")

    print("\n7. the admin's switch", flush=True)
    PAGE.js("fetch('/api/signin', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-Den': '1'}, body: JSON.stringify({who: 'p1', pin: '1111'})}).then(() => 1)")
    PAGE.go("/?view=familie")
    PAGE.until("!!document.querySelector('[data-person=p2]')")
    PAGE.press("[data-person=p2]")
    on, off = '#v-familie [data-fset="programs_internet"][data-v="true"]', '#v-familie [data-fset="programs_internet"][data-v="false"]'
    ok(PAGE.until(f"document.querySelector({json.dumps(on)}).getAttribute('aria-pressed') === 'true'") and tell(do="open").get("schule") is True, "a child's small programs have the internet from the start")
    PAGE.press(off)
    ok(PAGE.until(f"document.querySelector({json.dumps(off)}).getAttribute('aria-pressed') === 'true'"), "one press turns it off")
    PAGE.js(f"document.querySelector({json.dumps(off)}).closest('.rz').scrollIntoView({{block: 'center'}})")
    PAGE.picture("family")
    end = time.monotonic() + 15
    while time.monotonic() < end and tell(do="open").get("schule") is not False:
        time.sleep(0.2)
    r = tell(do="open")
    ok(r.get("schule") is False and all(v for k, v in r.items() if k != "schule"), "her program is begun anew without it, and nobody else's", r)
    PAGE.go("/?view=helfer&h=" + "%40Mia%2Fschule")
    ok(PAGE.until("!!document.querySelector('#pages .opens a[data-go=tuer]')") and "Mia" in PAGE.js("document.querySelector('#pages .opens b').textContent"), "below what a Mate made stands who opens it, with the way to change that", PAGE.js("document.querySelector('#pages').textContent"))
    ok(PAGE.until("!!document.querySelector('#pages li.prog a') && !!document.querySelector('#pages li.prog [data-prog=stop]') && !!document.querySelector('#pages li.prog select')"), "at the child's Mate the admin can stop it, and says what it counts as")
    PAGE.js("(() => { const s = document.querySelector('#pages li.prog select'); s.value = 'other'; s.dispatchEvent(new Event('change', {bubbles: true})); })()")
    ok(PAGE.until("fetch('/api/agents/%40Mia/schule/pages').then(r => r.json()).then(r => r.programs[0].as === 'other')"), "and the box keeps it")
    PAGE.go("/?view=hilfe")
    ok(PAGE.until("!!document.querySelector('#help-made')") and T("sh_f_fam", where=T("fm_nav")) in PAGE.js("document.querySelector('#help-made').textContent"), "the help tells the admin where the lock is")
    PAGE.js("document.querySelector('#help-made').scrollIntoView()")
    PAGE.picture("help")
finally:
    CHROME.terminate()
    BOX.terminate()
    with contextlib.suppress(subprocess.TimeoutExpired):
        CHROME.wait(10), BOX.wait(10)
    shutil.rmtree(prof, ignore_errors=True)
said = (scratch / "box.txt").read_text()
ok("Traceback" not in said, "the box met no error of its own", said[-1500:])
print(f"\nchecks: {checks[0]}  problems: {len(bad)}", flush=True)
sys.exit(1 if bad else 0)
