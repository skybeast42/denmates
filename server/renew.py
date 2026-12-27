#!/usr/bin/env python3
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""renew: bring the box itself up to date from inside (ticket 40). Root's part; the keeper runs it. Standard library only.

A container cannot exchange its image without a door into Docker, and whoever has that has the whole computer. So the box
exchanges only what Denmates itself is, /den/app: the server, the page, the commands, the template. That is a link to a folder;
the new version is laid beside the old one and the link is turned. What else is in the image (Ubuntu, the PDF tool, Tailscale)
stays as it is: a version that needs another image says so by its number `base`, and is installed with the installer.

  python3 -I renew.py fetch      get the newest version, check it, lay it into /den/new-<version>
  python3 -I renew.py switch     let /den/app lead there and start the box again (/den/start.sh goes back when it does not come up)

Nobody hands it an address, a file or a version: it takes the newest release of Denmates from the one place written here. So
whoever may ask for an update can bring in nothing else. DEN_RELEASES, set by whoever starts the container, names another place, for trials.
It prints one JSON object: {"ok": true, "version": ...} or {"error": none|image|net|sum|broken|disk}.
"""
import hashlib, hmac, io, json, os, re, shutil, signal, subprocess, sys, tarfile, urllib.error, urllib.request

PLACE = "https://github.com/skybeast42/denmates/releases"
DEN = "/den"
APP, START, TRYING = f"{DEN}/app", f"{DEN}/start.sh", f"{DEN}/trying"
NUMBER = re.compile(r"(\d{1,4})\.(\d{1,4})\.(\d{1,4})")
ABOUT_MAX, APP_MAX, LAID_MAX, FILES_MAX = 300_000, 60_000_000, 300_000_000, 20_000     # bytes of the note and of the file, bytes and files once unpacked
NEEDS = ("server/den.py", "server/keeper.py", "server/renew.py", "server/static/index.html", "image/entrypoint.sh", "template/AGENTS.md", "bin/den-spawn")


class Refused(Exception):
    """Nothing is exchanged; the word says why."""


def number(version):
    """0.6.1 as three numbers; of a build between two versions (0.6.1-1a2b3c4) the number it began from."""
    m = NUMBER.match(version)
    return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)


def get(url, most):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "denmates-box"}), timeout=60) as r:
            data = r.read(most + 1)
    except (OSError, ValueError, urllib.error.URLError):
        raise Refused("net")
    if len(data) > most:
        raise Refused("broken")
    return data


def newest(place=""):
    """What the newest release says of itself (denmates-app.json): version, base, sha256."""
    place = place or os.environ.get("DEN_RELEASES") or PLACE
    try:
        about = json.loads(get(f"{place}/latest/download/denmates-app.json", ABOUT_MAX))
        if not (NUMBER.fullmatch(about["version"]) and type(about["base"]) is int and re.fullmatch(r"[0-9a-f]{64}", about["sha256"])):
            raise ValueError
    except (ValueError, KeyError, TypeError):
        raise Refused("broken")
    return place, about


def here():
    with open(f"{APP}/VERSION") as f:
        return f.read().strip()


def base():
    """The number of the image this box runs from; 0 where it cannot exchange itself."""
    try:
        with open(f"{DEN}/BASE") as f:
            return int(f.read()) if os.path.islink(APP) and os.path.isfile(START) else 0
    except (OSError, ValueError):
        return 0


def fetch():
    place, about = newest()
    version = about["version"]
    if number(version) <= number(here()):
        raise Refused("none")
    if about["base"] > base():
        raise Refused("image")
    data = get(f"{place}/download/v{version}/denmates-app.tar.gz", APP_MAX)
    if not hmac.compare_digest(hashlib.sha256(data).hexdigest(), about["sha256"]):
        raise Refused("sum")
    to, part = f"{DEN}/new-{version}", f"{DEN}/part"
    shutil.rmtree(part, ignore_errors=True)
    try:
        os.mkdir(part, 0o755)
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as t:
            size = 0
            for n, m in enumerate(t, 1):
                size += m.size
                if n > FILES_MAX or size > LAID_MAX or not (m.isfile() or m.isdir() or m.issym()):
                    raise Refused("broken")
                m.uid = m.gid = 0
                m.uname = m.gname = "root"
                t.extract(m, part, filter="data")     # nothing outside of the folder, no link that leads out of it
        if not all(os.path.isfile(f"{part}/{f}") for f in NEEDS) or open(f"{part}/VERSION").read().strip() != version:
            raise Refused("broken")
        for f in ("server/den.py", "server/keeper.py", "server/renew.py"):
            with open(f"{part}/{f}", "rb") as src:
                compile(src.read(), f, "exec")
        if subprocess.run(["bash", "-n", f"{part}/image/entrypoint.sh"], capture_output=True).returncode:
            raise Refused("broken")
        if os.path.realpath(APP) == to:
            raise Refused("none")
        shutil.rmtree(to, ignore_errors=True)
        os.rename(part, to)
    except (tarfile.TarError, SyntaxError, ValueError, EOFError):
        raise Refused("broken")
    except OSError:
        raise Refused("disk")
    finally:
        shutil.rmtree(part, ignore_errors=True)
    return version


def switch():
    """Turn the link to the newest version that lies beside, and end the box: Docker starts it again."""
    laid = sorted((d for d in os.listdir(DEN) if NUMBER.fullmatch(d[4:]) and d.startswith("new-")), key=lambda d: number(d[4:]))
    if not base() or not laid or number(laid[-1][4:]) <= number(here()):
        raise Refused("none")
    old, new = os.path.realpath(APP), f"{DEN}/{laid[-1]}"
    try:
        with open(TRYING + ".new", "w") as f:
            f.write(f"{old}\n{new}\n")
        os.replace(TRYING + ".new", TRYING)
        if os.path.lexists(f"{APP}.new"):
            os.unlink(f"{APP}.new")
        os.symlink(new, f"{APP}.new")
        os.replace(f"{APP}.new", APP)
    except OSError:
        raise Refused("disk")
    return laid[-1][4:]


if __name__ == "__main__":
    os.umask(0o022)
    try:
        said = {"ok": True, "version": {"fetch": fetch, "switch": switch}[sys.argv[1]]()}
    except Refused as e:
        said = {"error": str(e)}
    print(json.dumps(said), flush=True)
    if sys.argv[1] == "switch" and "ok" in said:
        os.kill(1, signal.SIGTERM)
