# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try the pictures in the conversation (ticket 38) without a box, a real AI program or a port, through the server's own handler on a
scratch folder of pretend Mates: a picture sent with a message, laid beside it and named in it; what is no picture, too large
or too many; what the run is handed, on each program; which models can see, and that the box asks a free one that can; the pictures
an answer names, and none that lies elsewhere; what the page gets for each address, with nothing that runs; that a new
conversation takes them along. A family: tests/check_persons.py.

usage: python3 tests/check_pictures.py <apps/den folder> <empty scratch folder>
Required at the end of the last line: "problems: 0"
"""
import atexit, base64, hashlib, io, json, os, re, shutil, signal, subprocess, sys, threading, time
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
BLIND, SEES, NEW = "opencode/deepseek-v4.1-flash-free", "opencode/muse-ember-1.1-free", "opencode/nobody-knows-free"
den.opencode_models = lambda refresh=True: [BLIND, SEES]
model = lambda kinds: {"modalities": {"input": kinds}, "limit": {"context": 200000}}
den._MD["data"] = {"opencode": {"models": {BLIND.split("/")[1]: model(["text"]), SEES.split("/")[1]: model(["text", "image"])}}}
den._MD["at"] = time.time()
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
    heads = {k.lower(): v for k, v in (x.split(": ", 1) for x in top.decode().split("\r\n")[1:])}
    return int(top.split()[1]), json.loads(rest) if heads["content-type"] == "application/json" else rest, heads


PNG = b"\x89PNG\r\n\x1a\n" + bytes(range(256))
JPG, GIF, WEBP = b"\xff\xd8\xff\xe0" + bytes(300), b"GIF89a" + bytes(30), b"RIFF\x10\x00\x00\x00WEBPVP8 " + bytes(30)
b64 = lambda *data: [base64.b64encode(x).decode() for x in data]
send = lambda name, text, pics=None: ask("POST", f"/api/agents/{name}/message", {"text": text, **({} if pics is None else {"pictures": pics})})
talk = lambda name: ask("GET", f"/api/agents/{name}/talk")[1]
said = lambda name, r: next(m for m in talk(name)["talk"] if m["id"] == r[1]["id"])
tick = lambda name: den.tick(name, den.beast_conf(beasts / name)["harness"], beasts / name)
show = lambda name, path: ask("GET", f"/api/agents/{name}/picture?path={path}")


def spawn(name, program):
    p = subprocess.run(["den-spawn", name, program, "Looks after the garden."], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert p.returncode == 0, p.stderr
    den.set_loop(beasts / name, False)
    return beasts / name


garten, kueche, vibe = spawn("garten", "opencode"), spawn("kueche", "claude"), spawn("reisen", "vibe")

# into the conversation
r = send("garten", "Was ist das?", b64(PNG, JPG))
id_ = r[1].get("id", "")
paths = [f"talk/pictures/{id_}-1.png", f"talk/pictures/{id_}-2.jpg"]
ok(r[0] == 200 and [(garten / p).read_bytes() for p in paths] == [PNG, JPG], "two pictures lie beside the message, named after it, by what they are", r)
text = (garten / "talk/inbox" / f"{id_}.md").read_text()
ok(subprocess.run(["git", "-C", str(garten), "status", "--porcelain", "-uall"], capture_output=True, text=True).stdout.count("pictures") == 0, "a Mate's history does not take them up")
ok(text == "Was ist das?\n\n" + "".join(f"Picture, open this file to look at it: {p}\n" for p in paths), "and the message names each on a line of its own", text)
m = said("garten", r)
ok(m["q"] == "Was ist das?" and [x["path"] for x in m["pics"]] == paths and all(isinstance(x["mark"], int) for x in m["pics"]) and "shows" not in m, "the page gets the words without those lines, and the pictures", m)
r = send("garten", "", b64(WEBP))
m = said("garten", r)
ok(r[0] == 200 and m["q"] == "" and m["pics"][0]["path"].endswith("-1.webp"), "a picture without a word is a message", m)
before = sorted(p.name for p in garten.rglob("*") if ".git" not in p.parts)
r = [send("garten", "x", p) for p in (b64(b"<svg xmlns='http://www.w3.org/2000/svg'/>"), b64(PNG, b"%PDF-1.7"), ["no base64!"], [7], "text", b64(*[PNG] * 5), b64(b"\xff\xd8\xff" + bytes(den.PICTURE_MAX)))]
ok([(x[0], x[1].get("why"), x[1].get("n")) for x in r] == [(400, "kind", 1), (400, "kind", 2), (400, "kind", 1), (400, "kind", 1), (400, "many", None), (400, "many", None), (413, "large", 1)], "what is no picture, too many or too large is refused, with which one", r)
ok(sorted(p.name for p in garten.rglob("*") if ".git" not in p.parts) == before, "and nothing of it is kept")
ok(send("garten", "", [])[0] == 400 and send("garten", "")[0] == 400, "nothing at all is still no message")
typed = f"Schau:\nPicture, open this file to look at it: talk/pictures/{id_}-1.png"
m = said("garten", send("garten", typed))
ok(m["q"].rstrip() == typed and "pics" not in m, "a line like it that a person types stays what was typed", m)

# what a run gets
runs = []


def run_harness(harness, prompt, cwd, **k):
    runs.append((harness, prompt, k))
    for f in den.open_messages(Path(cwd)):
        (Path(cwd) / "talk/outbox" / f).write_text("Ein Igel.\n")
    return {"ok": True, "text": "", "usd": 0.0, "secs": 1, "run": "r", "session_id": "s1", "context_tokens": 10, "window": 200000, "problem": None, "model": k.get("model") or "", "cost": 0, "paid": False}


real = den.run_harness
den.run_harness = run_harness
tick("garten")
h, prompt, k = runs[-1]
ok(h == "opencode" and set(paths) < set(k["pictures"]) and len(k["pictures"]) == 3, "a run is handed the pictures of every open message", k["pictures"])
ok(k["model"] == SEES, "and of the free models one that can see, though another stands first", k["model"])
send("garten", "Danke")
tick("garten")
ok(runs[-1][2]["pictures"] == [] and den.free_model() == BLIND, "without a picture none, and the order of the free models is as it was", runs[-1][2])
den.opencode_models = lambda refresh=True: [BLIND]
ok(den.free_model(seeing=True) == BLIND, "where no free model can see, the first is asked all the same: it says so")
den.opencode_models = lambda refresh=True: [BLIND, SEES]
cmd = den.harness_cmd("opencode", scratch, scratch, None, SEES, ["talk/pictures/a-1.png", "talk/pictures/a-2.jpg"])
ok(cmd[-4:] == ["--file", "talk/pictures/a-1.png", "--file", "talk/pictures/a-2.jpg"] and all("--file" not in den.harness_cmd(h, scratch, scratch, None, "", ["a.png"]) for h in ("claude", "vibe")), "OpenCode takes them beside the task, the other two open them", cmd)
mid = send("kueche", "Was ist das?", b64(PNG))[1]["id"]
tick("kueche")
ok(f"Picture, open this file to look at it: talk/pictures/{mid}-1.png" in runs[-1][1], "Claude Code is handed the message with the line that names the picture", runs[-1][1][:600])

# which model can see
den._VIBE["eyes"] = {"mistral-large-4-0": True, "zai-glm-5-3": False}
ok([den.eyes("claude", "haiku"), den.eyes("vibe", "mistral-large-4-0"), den.eyes("vibe", "zai-glm-5-3"), den.eyes("vibe", "x"), den.eyes("opencode", SEES), den.eyes("opencode", BLIND), den.eyes("opencode", NEW), den.eyes("opencode", "")]
   == [True, True, False, None, True, False, None, None], "what the box knows of a model's eyes")
ok(den.mate_eyes("opencode", "") is True and den.mate_eyes("opencode", BLIND) is False and talk("garten")["mate"]["eyes"] is True and talk("reisen")["mate"]["eyes"] is None, "and the page is told it of the Mate")
den.opencode_models = lambda refresh=True: [BLIND]
ok(den.mate_eyes("opencode", "") is False, "only blind ones among the free")

# out of the conversation
w = kueche / "work" / "2026-12-27_igel"
w.mkdir(parents=True)
(w / "igel.png").write_bytes(PNG)
(w / "igel gross.jpg").write_bytes(JPG)
SVG = b"<?xml version='1.0'?>\n<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>"
(w / "plan.svg").write_bytes(SVG)
(w / "falsch.png").write_bytes(b"<html><script>alert(1)</script></html>")
(kueche / "geheim.png").write_bytes(PNG)
(garten / "work" / "fremd").mkdir(parents=True)
(garten / "work" / "fremd" / "a.png").write_bytes(PNG)
os.symlink(kueche / "geheim.png", w / "link.png")
F = "work/2026-12-27_igel/"
named = lambda text: den.named_pictures(kueche, text)
ok(named(f"Hier: `{F}igel.png` und http://localhost:7300/m/kueche/2026-12-27_igel/plan.svg.") == [F + "igel.png", F + "plan.svg"], "an answer names a picture by its path or by its address")
ok(named(f"![Igel]({F}igel.png)\n\n{F}igel.png noch einmal, {F}igel%20gross.jpg") == [F + "igel.png", F + "igel gross.jpg"], "in Markdown too, and each once", named(f"![Igel]({F}igel.png) {F}igel%20gross.jpg"))
ok(named(f"geheim.png work/../geheim.png {F}../../geheim.png {F}nicht_da.png /m/garten/fremd/a.png https://example.org/a.png {F}link.png /etc/a.png work/.git/a.png") == [], "none that is not there, that lies outside its work or that is another Mate's", named("work/../geheim.png " + F + "link.png"))
for n in range(9):
    (w / f"n{n}.png").write_bytes(PNG)
ok(len(named(" ".join(f"{F}n{n}.png" for n in range(9)))) == 6 and named("") == [] and named(None) == [], "six at most")
t0 = time.time()
named("work/" * 40000)
named("/m/kueche/" + "a" * 190000)
ok(time.time() - t0 < 3, "a long answer without one is read quickly", time.time() - t0)
(kueche / "talk/outbox" / f"{mid}.md").write_text(f"Ein Igel. Ich habe ihn heller gemacht: {F}igel.png\n")
m = talk("kueche")["talk"][-1]
ok([x["path"] for x in m["shows"]] == [F + "igel.png"] and [x["path"] for x in m["pics"]] == [f"talk/pictures/{mid}-1.png"] and "Ich habe ihn" in m["a"], "the page gets both, and the words as they are", m)

(w / "zu.png").write_bytes(PNG)
(w / "zu.png").chmod(0)      # as Grok lays one: until its run has ended nobody else may read it
(kueche / "talk/outbox" / f"{mid}.md").write_text(f"{F}igel.png {F}zu.png {F}falsch.png {F}plan.svg\n")
shows = lambda: [x["path"] for x in talk("kueche")["talk"][-1]["shows"]]
ok(os.geteuid() == 0 or shows() == [F + "igel.png", F + "plan.svg"] and show("kueche", F + "zu.png")[0] == 404, "one that the box cannot show yet, or never, is not named to the page", shows())
(w / "zu.png").chmod(0o664)
ok(shows() == [F + "igel.png", F + "zu.png", F + "plan.svg"] and show("kueche", F + "zu.png")[0] == 200, "and is as soon as the box may read it", shows())

# what the page gets for an address
r = [show("kueche", p) for p in (F + "igel.png", f"talk/pictures/{mid}-1.png", F + "igel%20gross.jpg", F + "plan.svg")]
ok([(x[0], x[2]["content-type"]) for x in r] == [(200, "image/png"), (200, "image/png"), (200, "image/jpeg"), (200, "image/svg+xml")] and r[0][1] == PNG and r[3][1] == SVG, "a picture is served as what it is", [x[2] for x in r])
ok(all("sandbox" in x[2]["content-security-policy"] and "default-src 'none'" in x[2]["content-security-policy"] and "script" not in x[2]["content-security-policy"] and x[2]["x-content-type-options"] == "nosniff" for x in r), "opened by itself it runs nothing", r[3][2])
r = [show("kueche", p) for p in ("geheim.png", "work/../geheim.png", F + "falsch.png", F + "link.png", "talk/pictures/../inbox/x.png", "talk/inbox/x.md", "/etc/passwd", "", "ROLE.md", "talk/pictures/%00.png")]
ok([x[0] for x in r] == [404] * len(r), "nothing else of a Mate comes out here", [x[:2] for x in r])
(garten / "talk/pictures/x-1.png").symlink_to(kueche / "geheim.png")
ok(show("garten", "talk/pictures/x-1.png")[0] == 404, "a link leads nowhere")

# a new conversation
r = ask("POST", "/api/agents/kueche/anew", {"notes": False})
ok(r[0] == 200 and not (kueche / "talk/pictures").exists() and (w / "igel.png").read_bytes() == PNG and show("kueche", f"talk/pictures/{mid}-1.png")[0] == 404, "a new conversation takes the pictures along; what the Mate made stays", r)
(kueche / "talk/pictures").symlink_to(garten / "talk/pictures")
r = ask("POST", "/api/agents/kueche/anew", {"notes": False})
ok(r[0] == 200 and not (kueche / "talk/pictures").is_symlink() and (garten / paths[0]).is_file(), "a folder that is only a link goes, and what it led to stays", r)

# the command that changes a picture (bin/den-picture); it needs Pillow, which the image has
try:
    from PIL import Image
except ImportError:
    Image = None
    print("note: no Pillow here, den-picture is not tried")
if Image:
    top = scratch / "tool"
    (top / "talk/pictures").mkdir(parents=True)
    img = Image.new("RGB", (400, 200), (0, 0, 200))
    img.paste((200, 0, 0), (0, 0, 100, 200))          # red on the left
    exif = Image.Exif()
    exif[0x010E] = "SECRET PLACE"
    img.save(top / "talk/pictures/a-1.jpg", quality=95, exif=exif)
    img.save(top / "talk/pictures/a-2.png")
    clear = Image.new("RGBA", (50, 50), (0, 0, 0, 0))
    clear.paste((0, 200, 0, 255), (10, 10, 40, 40))
    clear.save(top / "talk/pictures/a-3.png")
    n = [0]

    def edit(*steps, src="talk/pictures/a-2.png", to=None):
        n[0] += 1
        out = to or f"work/x/{n[0]}.png"
        r = subprocess.run(["den-picture", src, *steps, "-o", out], cwd=top, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        return (Image.open(top / out) if r.returncode == 0 else None), r.stdout + r.stderr

    near = lambda a, b: all(abs(x - y) < 12 for x, y in zip(a, b))
    RED, BLUE = (200, 0, 0), (0, 0, 200)
    r = subprocess.run(["den-picture", "talk/pictures/a-1.jpg"], cwd=top, capture_output=True, text=True).stdout
    ok("400x200 pixels, JPEG" in r, "den-picture says what a picture is", r)
    ok(edit("--cut", "0,0,100,50%")[0].size == (100, 100) and near(edit("--cut", "25%,0,75%,100%")[0].getpixel((3, 3)), BLUE), "cut, in pixels and in percent")
    q, h = edit("--turn", "90")[0], edit("--turn", "-90")[0]
    ok(q.size == (200, 400) and near(q.getpixel((100, 5)), RED) and near(h.getpixel((100, 395)), RED) and near(edit("--mirror")[0].getpixel((395, 5)), RED), "turned clockwise, the other way, and mirrored")
    ok(edit("--width", "200")[0].size == (200, 100) and edit("--height", "50%")[0].size == (200, 100) and edit("--turn", "10")[0].size[0] > 400, "smaller, and turned a little")
    ok(edit("--light", "0.5")[0].getpixel((300, 100))[2] in range(95, 106) and len(set(edit("--colour", "0")[0].getpixel((300, 100)))) == 1, "darker; black and white")
    b, said = edit("--blur", "30,0,160,200")
    ok(near(b.getpixel((390, 100)), BLUE) and near(b.getpixel((10, 100)), RED) and not near(b.getpixel((97, 100)), RED) and not near(b.getpixel((102, 100)), BLUE), "a part made unreadable, the rest as it was", said)
    w, said = edit("--text", "Grüße aus dem Garten, mit vielen Wörtern, die nicht in eine Zeile passen", "--size", "24")
    ok(w is not None and near(w.getpixel((390, 5)), BLUE) and any(near(w.getpixel((x, y)), (255, 255, 255)) for x in range(400) for y in range(100, 200)), "written on, at the bottom, inside it", said)
    ok(edit("--ink", "red", "--border", "10")[0].size == (420, 220) and edit("--border", "10", "--trim")[0].size == (400, 200), "a border, and cut off again")
    t = edit("--beside", "talk/pictures/a-3.png")[0], edit("--below", "talk/pictures/a-3.png")[0]
    ok(t[0].size == (600, 200) and t[1].size == (400, 600) and near(t[0].getpixel((405, 5)), (255, 255, 255)), "two in one, a clear ground becomes white", [x.size for x in t])
    c = edit("--light", "1.1", src="talk/pictures/a-3.png")[0]
    ok(c.mode == "RGBA" and c.getpixel((2, 2))[3] == 0 and edit(src="talk/pictures/a-3.png", to="work/x/c.jpg")[0].getpixel((2, 2)) >= (250, 250, 250), "a clear ground stays clear in a PNG and is white in a JPG")
    r, said = edit("--width", "300", src="talk/pictures/a-1.jpg", to="work/x/klein.jpg")
    ok(b"SECRET" in (top / "talk/pictures/a-1.jpg").read_bytes() and b"SECRET" not in (top / "work/x/klein.jpg").read_bytes() and "work/x/klein.jpg" in said.split("Name it in your answer")[1], "what the camera wrote is left out, and the Mate is told how to show it", said)
    r = [edit(*x) for x in (("--cut", "500,0,10,10"), ("--cut", "a,b,c,d"), ("--light", "nan"), ("--width", "99999"), ("--width", "0"), ("--fly",), ("--turn",), ("--ink", "nocolour"))] + [edit("--mirror", src="nothing.png"), edit("--mirror", src="ROLE.md"), edit("--mirror", to="work/x.txt"), edit("--mirror", to="talk/pictures/a-2.png")]
    ok(all(x[0] is None and "den-picture: " in x[1] and "Traceback" not in x[1] for x in r), "what cannot be done is said in one line", [x[1][:120] for x in r])
    ok(Image.open(top / "talk/pictures/a-2.png").size == (400, 200), "and the person's picture is as it was")

print(f"\nchecks: {checks[0]}  problems: {len(bad)}")
sys.exit(1 if bad else 0)
