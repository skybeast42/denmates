# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try the box's own update (ticket 40) without a box: root's part (server/renew.py) in a scratch folder in place of /den, with a pretend
place of releases on a free port of this computer; and the server's part, what the page is told and what a click does.

What is tried: the newest version fetched, checked and laid beside, the link turned, the box ended; what is refused, with nothing
exchanged: no newer one, one that needs another image, a wrong checksum, a file that is none, one that leads out of its folder, one
with a fault in it, no way to the place; that nobody who asks can name an address or a version. The start script (image/start.sh)
and the whole way in a real box: tests/check_renew.sh, where Docker is.

usage: python3 tests/check_renew.py <apps/den folder> <empty scratch folder>
Required at the end of the last line: "problems: 0"
"""
import hashlib, http.server, io, json, os, re, shutil, subprocess, sys, tarfile, threading, time
from pathlib import Path

app, scratch = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
if scratch.exists() and any(scratch.iterdir()):
    sys.exit("the scratch folder must be empty")
root, conf, beasts = scratch / "den", scratch / "conf", scratch / "beasts"
for d in (root, conf, beasts):
    d.mkdir(parents=True)
os.environ.update(DEN_CONF=str(conf), DEN_BEASTS=str(beasts), DEN_APP=str(app))
sys.dont_write_bytecode = True
sys.path.insert(0, str(app / "server"))
import den    # noqa: E402
import renew  # noqa: E402

bad, checks = [], [0]


def ok(cond, what, said=""):
    checks[0] += 1
    print(("ok   " if cond else "FAIL ") + what + ("" if cond or said == "" else "   | " + " ".join(str(said).split())[:400]), flush=True)
    if not cond:
        bad.append(what)


# ---------- a pretend place of releases ----------
FILES, asked = {}, []


class Place(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        asked.append((self.path, self.headers.get("User-Agent")))
        data = FILES.get(self.path)
        self.send_response(200 if data is not None else 404)
        self.end_headers()
        try:
            self.wfile.write(data or b"")
        except OSError:
            pass   # it had read enough


web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Place)
threading.Thread(target=web.serve_forever, daemon=True).start()
place = f"http://127.0.0.1:{web.server_address[1]}"


def pack(version, more=(), leave=(), change=None):
    """/den/app of a version as a release carries it."""
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as t:
        for part in ("server", "bin", "image", "template"):
            t.add(app / part, part, filter=lambda m: None if "__pycache__" in m.name or m.name in leave else m)
        for name, text in {"VERSION": version + "\n", "NEWS.json": "{}", **(change or {})}.items():
            m = tarfile.TarInfo(name)
            m.size = len(text.encode())
            t.addfile(m, io.BytesIO(text.encode()))
        for m in more:
            t.addfile(m)
    return out.getvalue()


def release(version, base=1, data=None, sha=None, **about):
    data = pack(version) if data is None else data
    FILES.clear()
    FILES["/latest/download/denmates-app.json"] = json.dumps({"version": version, "base": base, "sha256": sha or hashlib.sha256(data).hexdigest(), **about}).encode()
    FILES[f"/download/v{version}/denmates-app.tar.gz"] = data


# ---------- root's part ----------
print("root's part")
renew.DEN, renew.APP, renew.START, renew.TRYING = str(root), f"{root}/app", f"{root}/start.sh", f"{root}/trying"
os.environ["DEN_RELEASES"] = place
(root / "box/server").mkdir(parents=True)
(root / "box/VERSION").write_text("0.6.0\n")
(root / "app").symlink_to("box")
(root / "BASE").write_text("1\n")
(root / "start.sh").write_text("#!/bin/bash\n")


def why(what):
    try:
        return what()
    except renew.Refused as e:
        return f"refused: {e}"


seen = lambda: sorted(p.name for p in root.iterdir())
before = seen()
release("0.6.1")
ok(why(renew.fetch) == "0.6.1" and (root / "new-0.6.1/VERSION").read_text() == "0.6.1\n" and os.readlink(root / "app") == "box", "the newest version lies beside the old one, and the old one still runs", seen())
ok((root / "new-0.6.1/server/den.py").read_bytes() == (app / "server/den.py").read_bytes() and os.access(root / "new-0.6.1/bin/den-spawn", os.X_OK) and not (root / "part").exists(), "whole, with its commands ready to run")
ok(all("denmates-box" == a for _, a in asked) and [p for p, _ in asked] == ["/latest/download/denmates-app.json", "/download/v0.6.1/denmates-app.tar.gz"], "two questions, and nothing else is told", asked)
ok(why(renew.switch) == "0.6.1" and os.path.realpath(root / "app") == str(root / "new-0.6.1") and (root / "trying").read_text() == f"{root}/box\n{root}/new-0.6.1\n", "then the link leads there, and it is noted what ran before", (root / "trying").read_text())
ok(why(renew.fetch) == "refused: none" and why(renew.switch) == "refused: none", "once it runs there is nothing to fetch or to turn")
(root / "trying").unlink()
os.unlink(root / "app")
(root / "app").symlink_to("box")
shutil.rmtree(root / "new-0.6.1")


def refuses(what, reason):
    r = why(renew.fetch)
    ok(r == f"refused: {reason}" and seen() == before and os.readlink(root / "app") == "box", what, (r, seen()))


link = lambda name, to: (lambda m: (setattr(m, "type", tarfile.SYMTYPE), setattr(m, "linkname", to), m)[2])(tarfile.TarInfo(name))
release("0.6.0")
refuses("the same version", "none")
release("0.5.9")
refuses("an older one", "none")
release("0.7.0", base=2)
refuses("one that needs another image", "image")
release("0.6.1", sha="0" * 64)
refuses("a file that is not the one the release names", "sum")
release("0.6.1", data=b"no archive")
refuses("a file that is no archive", "broken")
release("0.6.1", data=pack("0.6.2"))
refuses("an archive of another version", "broken")
release("0.6.1", data=pack("0.6.1", leave=("server/keeper.py",)))
refuses("one with a part missing", "broken")
release("0.6.1", data=pack("0.6.1", leave=("server/den.py",), change={"server/den.py": "def broken(:\n"}))
refuses("one with a fault in the server", "broken")
release("0.6.1", data=pack("0.6.1", leave=("image/entrypoint.sh",), change={"image/entrypoint.sh": "if then\n"}))
refuses("one with a fault in the start", "broken")
for name, m in (("one that lays a file outside", tarfile.TarInfo("../outside")), ("one with a link that leads out", link("server/x", "/etc/passwd")), ("one with a device", (lambda m: (setattr(m, "type", tarfile.CHRTYPE), m)[1])(tarfile.TarInfo("null")))):
    release("0.6.1", data=pack("0.6.1", more=[m]))
    refuses(name, "broken")
ok(not (scratch / "outside").exists(), "and nothing of it lies outside")
FILES["/latest/download/denmates-app.json"] = b'{"version": "../../x", "base": 1, "sha256": "0"}'
refuses("a version that is none", "broken")
FILES.clear()
refuses("no release with such a file", "net")
release("0.6.1")
(root / "BASE").unlink()
r = why(renew.fetch)
ok(r == "refused: image", "a box that was not laid out for it exchanges nothing", r)
(root / "BASE").write_text("1\n")
renew.APP_MAX = 1000
refuses("a file that is far too large", "broken")
os.environ["DEN_RELEASES"] = ""
ok(renew.PLACE == den.RELEASES.replace(place, renew.PLACE) or renew.PLACE == "https://github.com/skybeast42/denmates/releases", "without a word from whoever starts the box it asks GitHub")
r = subprocess.run([sys.executable, "-I", str(app / "server/renew.py"), "anything"], capture_output=True, text=True)
ok(r.returncode != 0 and "ok" not in r.stdout, "it does two things and no third", r.stdout)
keeper = (app / "server/keeper.py").read_text()
part = keeper[keeper.index("def ask_renew"):].partition("\n\n\n")[0]
ok('value(req, "step", "fetch|switch")' in part and len(re.findall(r"\breq\b", part)) == 2, "the keeper takes from whoever asks only which of the two", part)

# ---------- the server's part ----------
print("\nthe server's part")
own = json.loads((app / "NEWS.json").read_text())
number = lambda v: den.version_number(v)
ok([number(v) for v in ("0.6.1", "0.10.0-1a2b3c4", "", None, "x")] == [(0, 6, 1), (0, 10, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)] and number("0.10.0") > number("0.9.9"), "versions are compared by their numbers")
ok(all(set(x) == {"de", "en", "fr", "it", "es"} and len({len(y) for y in x.values()}) == 1 for x in own.values()), "what is new stands in five languages, as many lines in each")
den.box_version = lambda: "0.6.0-1a2b3c4"
den.RELEASES, den.image_base = place, lambda: 1
v = den.box_view()
ok((v["newer"], v["way"], v["step"], v["news"]) == ("", "", "", []) and den.renew_box({})[1] == 409, "before it has looked it knows of none, and a click does nothing", v)
release("0.7.0", news={"0.7.0": {"de": ["Sieben"], "en": ["Seven"]}, "0.6.1": {"de": ["Eins"]}, "0.6.0": {"de": ["alt"]}, "bad": 7})
den.look_for_box()
v = den.box_view()
ok((v["newer"], v["way"]) == ("0.7.0", "button") and [x["version"] for x in v["news"]] == ["0.7.0", "0.6.1"] and v["looked"], "a newer one: what is new since one's own, the newest first", v)
den.image_base = lambda: 0
ok(den.box_view()["way"] == "installer" and den.renew_box({"now": True}) == ({"error": "none"}, 409), "where the box cannot exchange itself the installer is the way")
den.image_base = lambda: 1
FILES.clear()
kept = dict(den.BOX)
den.look_for_box()
v = den.box_view()
ok((v["newer"], v["problem"]) == ("", "") and v["looked"], "a latest release from before there was such a file is not newer than this box", v)
den.BOX.update(kept)
den.RELEASES = "http://127.0.0.1:9"
den.look_for_box()
den.RELEASES = place
v = den.box_view()
ok(v["problem"] == "look" and v["newer"] == "0.7.0" and v["step"] == "", "no way to the place: it says so and forgets nothing", v)
den.RUNS["garten"] = {"running": True}
ok(den.renew_box({}) == ({"error": "working", "names": ["garten"]}, 409) and den.renew_box({"now": "yes"})[1] == 409, "a Mate at work is named first")
steps, ended, real_sleep = [], [], time.sleep


class Conn:
    def close(self):
        pass


def pretend(req, fds=(), secs=60):
    steps.append((dict(req), den.HOLD.is_set(), den.BOX["step"]))
    if said:
        raise den.NotKept("the keeper: " + said)
    return {"version": "0.7.0"}, Conn(), None


def end_run(name, wait=None):
    ended.append(name)
    den.RUNS[name]["running"] = False
    return True


den.keeper, den.end_run, den.log = pretend, end_run, lambda *a: None
den.time.sleep = lambda s: real_sleep(0.01)
said = ""
r = den.renew_box({"now": True})
for _ in range(300):
    if not den.BOX["step"]:
        break
    real_sleep(0.02)
ok(r == ({"ok": True}, 200) and [x[0] for x in steps] == [{"do": "renew", "step": "fetch"}, {"do": "renew", "step": "switch"}] and [x[1:] for x in steps] == [(False, "fetch"), (True, "start")] and ended == ["garten"],
   "on the word it is fetched while the Mates go on; then no run begins, what goes is ended, and the box starts again", (r, steps, ended))
ok(den.BOX["problem"] == "start" and not den.HOLD.is_set(), "a box that did not end says so, and its Mates go on", den.BOX)
for said in ("sum", "net", "image", "FileNotFoundError"):
    den.renew_box({"now": True})
    for _ in range(300):
        if not den.BOX["step"]:
            break
        real_sleep(0.02)
    ok(den.BOX["problem"] == (said if said != "FileNotFoundError" else "start") and not den.HOLD.is_set(), f"refused by root's part: {said}", den.BOX)
print(f"\nchecks: {checks[0]}  problems: {len(bad)}")
sys.exit(1 if bad else 0)
