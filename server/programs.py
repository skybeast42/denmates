#!/usr/bin/env python3
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""The three AI programs of the box: which version runs, and how another one comes in. Standard library only.

They lie in the home volume, not in the image. image/programs.txt names the version of each that Denmates was tried with.
The first start installs those. A newer one is laid beside the one that runs, by the maker's own installer, and tried
there (server/trial.py). Only when the box can work with it is the link turned that the box starts the program by. So the
one before stays where it is until then, whatever happens: a trial that fails, a download that breaks off, a box that is
stopped in the middle. A version that failed is held: it is not tried again by itself, a still newer one is.
usage: python3 programs.py <command>
  first            at the box's start (image/entrypoint.sh): install what is missing, or go back to one that works
  fetch [--again]  look for newer versions, lay them beside and try them; --again: also one that is held
  turn             let the box work with what passed; the server calls this while no Mate works
  newest           print the makers' newest versions
Every line that begins with a program's name says what came of it. "<program>: update failed" is what the server looks for
(update_failure in server/den.py). Ends with 75 when another one of these is at work.
"""
import contextlib, fcntl, json, os, re, shutil, signal, subprocess, sys, time
from pathlib import Path

HOME = Path.home()
CONF = Path(os.environ.get("DEN_CONF", HOME / ".config" / "den"))
LIST = Path(__file__).resolve().parent.parent / "image" / "programs.txt"
STATE = CONF / "programs.json"           # held: the version of a program that failed its trial; tried: the one that passed and waits for its turn
WORK = HOME / ".cache" / "den-programs"  # an installer's home while it works, in the same volume, so that what it brought is moved in one step
PROGRAM = {"claude": HOME / ".local/bin/claude", "vibe": HOME / ".local/bin/vibe", "opencode": HOME / ".opencode/bin/opencode"}
# Where the versions lie beside each other: inside the folders that a run of a family's person may read (READS in server/keeper.py).
# Claude Code's is the one its own installer uses.
ROOM = {"claude": HOME / ".local/share/claude/versions", "vibe": HOME / ".local/share/uv/den-vibe", "opencode": HOME / ".opencode/bin"}
WANTED = [h for h in (os.environ.get("DEN_HARNESSES") or " ".join(PROGRAM)).split() if h in PROGRAM]
# the makers' installers, and where they say which version is the newest (the first and the last are what the installers ask themselves)
INSTALLER = {"claude": "https://claude.ai/install.sh", "vibe": "https://mistral.ai/vibe/install.sh", "opencode": "https://opencode.ai/v2/install"}
NEWEST = {"claude": "https://downloads.claude.ai/claude-code-releases/latest", "vibe": "https://pypi.org/pypi/mistral-vibe/json",
          "opencode": "https://opencode.ai/update/api/latest/cli/npm"}
NUMBER = r"\d{1,6}\.\d{1,6}\.\d{1,6}"
BUSY = 75


def number(v):
    return tuple(int(x) for x in v.split(".")) if v and re.fullmatch(NUMBER, v) else (0, 0, 0)


def listed():
    """The versions Denmates was tried with."""
    rows = [ln.split() for ln in LIST.read_text().splitlines() if not ln.startswith("#")]
    return {r[0]: r[1] for r in rows if len(r) == 2 and re.fullmatch(NUMBER, r[1])}


def state():
    try:
        s = json.loads(STATE.read_text())
        return {k: {h: x for h, x in s[k].items() if h in PROGRAM} for k in ("held", "tried")}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {"held": {}, "tried": {}}


def note(what, h, value):
    """Keep one entry of the state, or take it out (None). The file is written whole or not at all."""
    s = state()
    s[what].pop(h, None)
    if value:
        s[what][h] = value
    CONF.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_name(".programs.json.tmp")
    tmp.write_text(json.dumps(s))
    os.replace(tmp, STATE)


def judged(h, v, why):
    """Keep what came of a trial. Bad (`why`): the version is held; the entry names the newest one held, and in `all` each of them.
    Good (""): what is held and not newer is forgotten."""
    held = state()["held"].get(h) or {"version": "", "all": []}
    if why:
        if number(v) >= number(held["version"]):
            held.update(version=v, at=time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime()), why=why)
        held["all"] = [x for x in held["all"] if x != v] + [v]
        note("held", h, held)
    elif number(held["version"]) <= number(v):
        note("held", h, None)


def run(cmd, secs, **kw):
    """Run a program to its end and return (exit code, output). One that takes too long is ended with all it started."""
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True,
                         env=dict(os.environ, **kw.pop("env", {})), **kw)
    try:
        return p, p.communicate(timeout=secs)[0].decode(errors="replace")
    except subprocess.TimeoutExpired:
        with contextlib.suppress(OSError):
            os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        return p, "it took too long"


def get(url):
    """What the maker's address says, fetched as the installers fetch it."""
    p = subprocess.run(["curl", "-fsSL", "--connect-timeout", "20", "--max-time", "120", url], capture_output=True, stdin=subprocess.DEVNULL)
    if p.returncode:
        raise OSError(f"{url} cannot be read (curl {p.returncode})")
    return p.stdout.decode(errors="replace")


def newest(h):
    """The newest version by its maker's word."""
    said = get(NEWEST[h]).strip()
    v = said if h == "claude" else json.loads(said)["info"]["version"] if h == "vibe" else json.loads(said)["version"]
    if not re.fullmatch(NUMBER, str(v)):
        raise ValueError("its maker names no version")
    return v


def version_of(path):
    """The version a program names itself; None when it does not start. In a home that is thrown away: a version that was not
    tried yet touches nothing of the person."""
    if not os.access(path, os.X_OK):
        return None
    WORK.mkdir(parents=True, exist_ok=True)
    try:
        p, said = run([str(path), "--version"], 120, env={"HOME": str(WORK)}, cwd=str(WORK))
    except OSError:
        return None
    found = re.search(NUMBER, said)
    return found[0] if p.returncode == 0 and found else None


def place(h, v):
    """The file of one version."""
    return ROOM[h] / (v if h == "claude" else f"opencode-{v}" if h == "opencode" else f"{v}/mistral-vibe/bin/vibe")


def there(h):
    """The versions that lie in the box, the newest first."""
    names = [p.name.removeprefix("opencode-") if h == "opencode" else p.name for p in (ROOM[h].iterdir() if ROOM[h].is_dir() else ())]
    return sorted((v for v in names if re.fullmatch(NUMBER, v)), key=number, reverse=True)


def remove(h, v):
    if h == "vibe":
        shutil.rmtree(ROOM[h] / v, ignore_errors=True)
    else:
        place(h, v).unlink(missing_ok=True)


def lay(h, v):
    """Lay a version beside the others, by its maker's own installer: ("there", ""), ("away", why) when it could not be fetched, or
    ("bad", why) when its maker's installer was content and the program does not start or is another version."""
    if version_of(place(h, v)) == v:
        return "there", ""
    remove(h, v)
    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir(parents=True)
    # Claude Code and OpenCode: the installer takes the version, and a home of its own to work in. What it brought is moved from there.
    env, args = {"HOME": str(WORK), "TMPDIR": str(WORK)}, [v] if h == "claude" else ["--version", v, "--no-modify-path"]
    brought = WORK / (f".local/share/claude/versions/{v}" if h == "claude" else ".opencode/bin/opencode")
    if h == "vibe":   # its installer takes no version: uv, which it works with, does. Vibe cannot be moved later, so it is laid where it stays
        (WORK / "version.txt").write_text(f"mistral-vibe=={v}\n")
        env, args, brought = {"UV_CONSTRAINT": str(WORK / "version.txt"), "UV_TOOL_DIR": str(ROOM[h] / v), "UV_TOOL_BIN_DIR": str(ROOM[h] / v / "bin"),
                              "UV_NO_MODIFY_PATH": "1", "PATH": f"{ROOM[h] / v / 'bin'}:{os.environ['PATH']}"}, [], None
    try:
        p, script = None, WORK / "install.sh"
        if h == "claude" and version_of(PROGRAM[h]):   # the one that runs can install another version too, and fetches less than half
            p, said = run([str(PROGRAM[h]), "install", v], 3600, env=env, cwd=str(WORK))
        if not p or p.returncode or not brought.is_file():
            script.write_text(get(INSTALLER[h]))
            p, said = run(["bash", str(script), *args], 3600, env=env, cwd=str(WORK))
        if brought and brought.is_file():
            place(h, v).parent.mkdir(parents=True, exist_ok=True)
            os.replace(brought, place(h, v))
    except OSError as e:
        p, said = None, str(e)
    done = p is not None and p.returncode == 0 and place(h, v).is_file()
    if done and version_of(place(h, v)) == v:
        os.sync()   # all of it is on the disk before anything leads to it
        return "there", ""
    remove(h, v)
    return ("bad", "it does not start") if done else ("away", " ".join(re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", said).split())[-600:])


def tried(h, path):
    """What a trial says is wrong with this file of the program; "" when the box can work with it."""
    p, said = run([sys.executable, str(Path(__file__).with_name("trial.py")), h, str(path)], 1500)
    last = (said.strip().splitlines() or ["nothing was said"])[-1]
    return "" if p.returncode == 0 else last.removeprefix(f"{h}: ")[:400]


def judge(h, v, have):
    """Try a version that was laid beside: ("good", "bad" or "unclear", why). One that fails is tried twice. Then the one that
    runs has to pass the same trial: when that fails too, the fault lies with the trial or this computer, not with the version."""
    why = tried(h, place(h, v)) and tried(h, place(h, v))
    if not why:
        return "good", ""
    return ("unclear" if have and tried(h, PROGRAM[h]) else "bad"), why


def point(link, target):
    """Turn a link in one step: at every moment it leads to the old place or to the new one."""
    new = link.with_name(f".{link.name}.new")
    new.unlink(missing_ok=True)
    new.symlink_to(target)
    os.replace(new, link)


def turn(h, v):
    """Let the box work with this version from the next run on. True when it does; else the one before is back."""
    link = PROGRAM[h]
    link.parent.mkdir(parents=True, exist_ok=True)
    if link.exists() and not link.is_symlink():   # the file itself lies there, as OpenCode's installer leaves it: it gets its version's name too
        kept = place(h, version_of(link) or "0.0.0")
        if not kept.exists():
            kept.parent.mkdir(parents=True, exist_ok=True)
            os.link(link, kept)
        point(link, kept)
    links = {link: place(h, v)}
    if h == "vibe":   # it brings two more commands
        links.update({link.with_name(p.name): place(h, v).with_name(p.name) for p in (ROOM[h] / v / "bin").glob("vibe-*")})
    before = {k: os.readlink(k) if k.is_symlink() else None for k in links}
    for k, target in links.items():
        point(k, target)
    if version_of(link) == v:
        return True
    for k, target in before.items():
        if target:
            point(k, target)
        else:
            k.unlink(missing_ok=True)
    return False


def sweep(h, keep):
    """Remove the versions the box works with no more. Not right after a turn but when the next look begins: until then the one
    before is there to go back to (first). `keep`: those this look is about, one of which may lie there from the last one."""
    now = os.path.realpath(PROGRAM[h])
    for v in there(h):
        if os.path.realpath(place(h, v)) != now and v not in keep:
            remove(h, v)
    alone = HOME / ".local/share/uv/tools/mistral-vibe"   # where Vibe lay before the box kept its versions side by side
    if h == "vibe" and alone.is_dir() and alone not in Path(now).parents:
        shutil.rmtree(alone, ignore_errors=True)


def first():
    for h in WANTED:
        if version_of(PROGRAM[h]):
            print(f"{h}: installed")
            continue
        old = next((v for v in there(h) if version_of(place(h, v)) == v and turn(h, v)), None)   # what was turned to does not start
        if old:
            print(f"{h}: version {old}, which is still there, runs again")
            continue
        v = listed()[h]
        print(f"{h}: installing version {v}")
        laid, why = lay(h, v)
        print(f"{h}: installed now" if laid == "there" and turn(h, v) else f"{h}: FAILED, the box tries again in about an hour. {why}")
    print("all done")


def fetch(again=False):
    for h in WANTED:
        have, known, failed = version_of(PROGRAM[h]), listed()[h], False
        if have:
            judged(h, have, "")
        held = state()["held"].get(h) or {}
        try:
            new = newest(h)
        except (OSError, ValueError, KeyError, TypeError) as e:
            new, failed = "", True
            print(f"{h}: the newest version is not known: {str(e)[:200]}")
        # the newest, unless one as new is held; then the one Denmates was tried with, for a box that has an older one
        ways = [new] if new and number(new) > number(have) and (again or number(new) > number(held.get("version"))) else []
        if number(known) > number(have) and known not in ways and (again or known not in held.get("all", [])):
            ways = ways + [known] if have else [known] + ways
        if have:
            sweep(h, ways)
        for v in ways:
            if state()["tried"].get(h) == v and version_of(place(h, v)) == v:
                break   # it passed and waits for its turn
            said, why = lay(h, v)
            if said == "there":
                said, why = ("good", "") if not have and v == known else judge(h, v, have)
            print(f"{h}: {v} is {said}{': ' * bool(why)}{why}")
            if said == "good":
                note("tried", h, v)
                judged(h, v, "")
                failed = False
                break
            if said == "bad":
                judged(h, v, why)
                remove(h, v)
            failed = failed or said in ("away", "unclear")
        if failed:
            print(f"{h}: update failed")
    say()


def turn_all():
    for h, v in state()["tried"].items():
        print(f"{h}: version {v} runs from now on" if turn(h, v) else f"{h}: update failed")
        note("tried", h, None)
    say()


def say():
    for h in WANTED:
        print(f"{h}: {version_of(PROGRAM[h]) or 'missing'}")


def main():
    os.umask(0o022)   # a family's persons read the programs, whatever the box was started with
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "newest":
        for h in PROGRAM:
            print(h, newest(h))
        return 0
    if what not in ("first", "fetch", "turn"):
        print(__doc__)
        return 2
    sys.stdout.reconfigure(line_buffering=True)
    WORK.parent.mkdir(parents=True, exist_ok=True)
    with open(WORK.with_name("den-programs.lock"), "w") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print("another one is at work")
            return BUSY
        try:
            first() if what == "first" else turn_all() if what == "turn" else fetch("--again" in sys.argv)
        finally:
            shutil.rmtree(WORK, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
