#!/usr/bin/env python3
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""The keeper: the one part of the box that stays root (ticket 29). Standard library only.

The box's server runs as the user den and cannot start a program as somebody else. It asks the keeper, which can do
nine things and nothing else:
  way      say how a run is kept to its Mate's folder on this computer ("" when no way holds: then no run starts)
  person   make a person's user, p0 to p99, with its home, its folder in DENMATES and the one for its Mates' door; and one more for
           each two persons of whom one lets the other write to a Mate (ticket 46): p1p3, for what the Mates of p1 do for p3
  move     give a Mate that lies right in DENMATES, or the archive there, to a person
  net      let that user reach the internet, or only this computer itself
  run      start one of the PROGRAMS as that user in the folder of one of its Mates, and end it with everything it started
  serve    start a small program that a Mate made and that keeps running, as one more user of its own for each person, shut in more narrowly
           than a run: it writes in its own folder `data`, has no sign-in, reaches nothing of the box, and only the server reaches its port (ticket 18)
  pass     lay a renewed sign-in into that user's home while such a run goes
  forget   take away the conversations that Claude Code and Grok keep there of a Mate that was deleted
  renew    get the newest version of Denmates, or let the box start again with it (server/renew.py; ticket 40)
usage: python3 -I keeper.py <DENMATES in the box>          (image/entrypoint.sh starts it)

It listens on a socket that only den may open, and asks the system who is calling. A request is one JSON object behind
its length in four bytes, the answer one JSON object per line. Every value is held against a pattern, nothing goes to a
shell, and nothing of a request is ever printed: it may hold a sign-in.

In a box with one person (ticket 17, row A5) the Mates lie right in DENMATES, and all of them run as the user ONE. That place
is written HERE, for that user alone, and only while no family is recorded in DENMATES; a family's folders and it are never
known side by side. What such a run is kept from is the box's own home, with every sign-in, key and setting: that holds by its
user alone. Where a way holds too, it writes in its own Mate's folder only, and reads the other Mates' as before.
"""
import ctypes, errno, fcntl, json, os, pwd, re, resource, select, shutil, signal, socket, sqlite3, stat, struct, subprocess, sys, time, urllib.parse

SOCKET = "/run/den/keeper.sock"
DOOR = "/run/den/door"   # in it a folder for each person, where the server lays the door for that person's Mates (server/den.py)
FIRST_UID = 52000        # the user p7 has the number 52007: far from those a computer gives its people
SERVES = 62200           # the user of p7's small programs has the number 62207. It is no run's: when a person's last run ends, all of that user ends, and in its home a sign-in lies
PORTS = range(7400, 7500)     # those programs' ports, inside the box only
NEAR = {"127.0.0.1": ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16", "100.64.0.0/10", "224.0.0.0/4"), "::1": ("fc00::/7", "fe80::/10", "ff00::/8")}     # the computer the box runs on, the home network, a tailnet: no address of the internet
OWNER = "/home/den"      # the home of the box's own user; of it a person's run reaches the programs only
HOMES = f"{OWNER}/.homes"      # the persons' homes: in the box's volume, so that an update leaves them (entrypoint.sh keeps them theirs)
PROGRAMS = {"claude": f"{OWNER}/.local/bin/claude", "vibe": f"{OWNER}/.local/bin/vibe", "grok": f"{OWNER}/.local/bin/grok",
            "antigravity": f"{OWNER}/.local/bin/agy", "opencode": f"{OWNER}/.opencode/bin/opencode"}
READS = ["/usr", "/bin", "/sbin", "/lib", "/lib32", "/lib64", "/etc", "/opt", "/proc", "/sys",
         os.path.dirname(os.path.dirname(os.path.abspath(__file__))),      # the box's own code and commands
         *(f"{OWNER}/{p}" for p in (".local/bin", ".local/share/claude", ".local/share/uv", ".local/share/den-programs", ".opencode/bin"))]
DEVICES = [f"/dev/{d}" for d in ("null", "zero", "full", "random", "urandom", "tty", "ptmx", "pts")]
SHARED = ("_household", "_shared")    # what Mates know together, in DENMATES the whole family's, in a person's folder that person's Mates': a run may read both
MATE = r"[a-z][a-z0-9]{1,30}"
HERE, ONE = ".", "p1"    # DENMATES itself as a place, and the one user whose place it can be
ROOMS = "_rooms"         # in DENMATES: the rooms of the Mates that somebody opened to others, a folder for each two persons (server/den.py)
WHO = r"p(0|[1-9][0-9]?)(?:p(0|[1-9][0-9]?))?"
RECORD = "_family/persons.json"      # in DENMATES: a family lives here
ARCHIVE = "_archive"
# The only files the server may lay down for a run: those a program reads its sign-in from.
SIGN_IN = {"claude": (".claude/.credentials.json", ".claude.json"), "vibe": (".vibe/oidc_tokens.json", ".vibe/auth_mechanism.json"), "grok": (".grok/auth.json",),
           "antigravity": tuple(f".gemini/antigravity-cli/antigravity-oauth-token{x}" for x in ("", "-unified", "-unified-session")), "opencode": (".den-connection.json",)}
CONNECTION, KEPT_BY = SIGN_IN["opencode"][0], ".local/share/opencode/opencode.db"     # OpenCode takes a connection by a command of its own, and keeps it in this file (connect)
BOUNDS = {resource.RLIMIT_AS: 768 << 20, resource.RLIMIT_NPROC: 120, resource.RLIMIT_NOFILE: 256, resource.RLIMIT_FSIZE: 100 << 20, resource.RLIMIT_CORE: 0}     # what one small program gets (the processes: all of a person's together)
GRACE = 6                # seconds a run's programs get to end by themselves
ROOT, DEN = "", None     # DENMATES; the box's own user
FOUND = {}               # what trying showed on this computer (look): the way, why there is none, whether another user gets to work in DENMATES at all, whether rights are kept
COMPUTER = None          # where a container finds the computer it runs on (computer); None: not looked yet
PLACES = {}              # which folder belongs to which user, as `person` said it: no other pair is taken
WHY = {"closed": "nobody but its owner can enter the folder DENMATES", "none": "on this computer the box has no way to keep the persons apart"}
LIBC = ctypes.CDLL(None, use_errno=True)


class Refused(Exception):
    """The keeper does not do that. The words go to the server."""


def system(result, what):
    if result < 0:
        raise OSError(ctypes.get_errno(), what)
    return result


def value(req, key, pattern):
    v = req.get(key)
    if not isinstance(v, str) or not re.fullmatch(pattern, v):
        raise Refused(f"not a valid value: {key}")
    return v


def number(who):
    """The number of a person's user. That of two persons lies above those of one, and above the strangers that `look` tries with."""
    one, guest = re.fullmatch(WHO, who).groups()
    return FIRST_UID + int(one) + (100 * (int(guest) + 2) if guest else 0)


def user(req):
    who = value(req, "who", WHO)
    uid = number(who)
    if uid == DEN.pw_uid:
        raise Refused(f"{who} would be the box's own user")
    return who, uid


def place(req):
    """A person's folder in DENMATES. It begins with @, which no Mate's name does: a capital alone would not tell Tom's
    folder from a Mate `tom` on the disks of Windows and of a Mac. Or HERE, for the one person who lives alone."""
    if req.get("place") == HERE:
        if req.get("who") != ONE or os.path.lexists(f"{ROOT}/{RECORD}"):
            raise Refused("that place is the one of a person who lives here alone")
        return HERE
    if re.fullmatch(WHO, str(req.get("who")))[2]:     # two persons have the one folder that is named after them
        return value(req, "place", f"{ROOMS}/{req['who']}")
    return value(req, "place", r"@[^\W_]([\w -]{0,38}\w)?")


def known(req):
    """The person of a request, and only in the folder that was named for this person before."""
    (who, uid), name = user(req), place(req)
    if PLACES.get(who) != name:
        raise Refused("that folder does not belong to that person")
    return who, uid, name


def lies(name, mate):
    """Where a Mate lies, by its path from DENMATES."""
    return mate if name == HERE else f"{name}/{mate}"


def alone_here(place):
    """Is this the folder of a Mate that lies right in DENMATES? In a family none does, and what trying makes (look) is no Mate's name."""
    return bool(re.fullmatch(MATE, place))


# ---------- the ways a run is kept to its Mate's folder ----------
# `place`: the only folder in DENMATES that the run may write in, by its path from there: @Tom/schule.

def beside(place):
    """What a run reads beside its own folder: what its person's Mates know together, and what the whole family's do. All of
    DENMATES where one person lives alone."""
    if alone_here(place):
        return [""]
    found = [os.path.join(top, each) for top in dict.fromkeys(("", os.path.dirname(place))) for each in SHARED]
    return [f for f in found if os.path.isdir(f"{ROOT}/{f}") and not os.path.islink(f"{ROOT}/{f}")]


def fence(places, scope, port=None, connects=False):
    """Linux's Landlock: from here on this program and all it starts open nothing but what is named here, whatever the
    rights on the files say. It needs no right. The numbers are the kernel's (linux/landlock.h). `places`: a path or an open folder, and whether
    all may be done there or only reading. `scope`: 2, it ends no program from outside this fence; 1, nor does it reach a socket without a
    file there. Since Linux 6.12. `port`: the only one it may take, and it connects to none but where `connects`. Since Linux 6.7."""
    abi = system(LIBC.syscall(444, None, 0, 1), "landlock")
    full = (1 << {1: 13, 2: 14, 3: 15, 4: 15}.get(abi, 16)) - 1
    read, one_file = 0b1101, 0b11 << 14 | 0b111     # execute, read a file, list a folder; what there is for a single file
    net = port is not None and abi >= 4
    rules = system(LIBC.syscall(444, struct.pack("QQQ", full, (0b01 if connects else 0b11) * net, scope), 24 if abi >= 6 else 16 if net else 8, 0), "landlock")
    for path, everything in places:
        fd = path if isinstance(path, int) else os.open(path, os.O_PATH)
        rule = struct.pack("=Qi", (full if everything else read) & full & (-1 if stat.S_ISDIR(os.fstat(fd).st_mode) else one_file), fd)
        system(LIBC.syscall(445, rules, 1, rule, 0), "landlock")
        if fd is not path:
            os.close(fd)
    if net:
        system(LIBC.syscall(445, rules, 2, struct.pack("QQ", 0b01, port), 0), "landlock")
    system(LIBC.syscall(446, rules, 0), "landlock")
    os.close(rules)


def shut_in(place, home):
    """The fence of a run: its Mate's folder and its person's home, and to read what lies beside it and the programs. It ends no program of
    another run, though that one has the same user."""
    fence([(path, everything) for paths, everything in (([f"{ROOT}/{place}", home, *DEVICES], True), ([f"{ROOT}/{f}" for f in beside(place)] + READS, False))
           for path in paths if os.path.exists(path) and not (path.startswith(ROOT) and os.path.islink(path))], 0b10)


def mount(source, target, flags, kind=None):
    system(LIBC.mount(source.encode(), target.encode(), kind, ctypes.c_ulong(flags), None), "mount")


def own_view(place, home):
    """A view of its own: in place of DENMATES this program and all it starts see a folder that holds only this Mate's and
    what it may read beside it, and in place of each folder everybody may write in, as /tmp, their own one for temporary
    files. It needs the right to mount."""
    bind, private, read_only, view = 0x1000, 0x44000, 0x1021, "/run/den/view"
    system(LIBC.unshare(0x20000), "unshare")
    mount("none", "/", private)
    if alone_here(place):            # DENMATES as it is, to read, and in it this Mate's folder to write in
        own = os.open(f"{ROOT}/{place}", os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW)
        mount(ROOT, ROOT, bind)
        mount("none", ROOT, read_only)
        mount(f"/proc/self/fd/{own}", f"{ROOT}/{place}", bind)
        os.close(own)
        return own_tmp(home)
    os.makedirs(view, exist_ok=True)
    mount("tmpfs", view, 0, b"tmpfs")
    os.chmod(view, 0o755)
    os.umask(0o022)      # the folders on the way to the Mate's are root's: it goes through them and lays nothing there
    if os.path.isdir(f"{ROOT}/{place}") and not os.path.islink(f"{ROOT}/{place}"):
        os.makedirs(f"{view}/{place}")
        mount(f"{ROOT}/{place}", f"{view}/{place}", bind)
    for each in beside(place):
        os.makedirs(f"{view}/{each}")
        mount(f"{ROOT}/{each}", f"{view}/{each}", bind)
        mount("none", f"{view}/{each}", read_only)
    mount(view, ROOT, bind | 0x4000)
    system(LIBC.umount2(view.encode(), 2), "umount")
    own_tmp(home)


def own_tmp(home):
    tmp = os.open(f"{home}/tmp", os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW)     # never a link: the person's programs could have laid one
    for path in filter(os.path.isdir, ("/tmp", "/var/tmp", "/dev/shm", "/run/lock")):
        mount(f"/proc/self/fd/{tmp}", path, 0x1000)
    os.close(tmp)


def as_user(uid, gid):
    os.setgroups([])
    os.setresgid(gid, gid, gid)
    os.setresuid(uid, uid, uid)


def become(uid, gid, way, place, home):
    """Turn this program into one of the person's: kept in, with the person's user, and without a road back."""
    if way == "mount":
        own_view(place, home)
    as_user(uid, gid)
    system(LIBC.prctl(38, ctypes.c_ulong(1), ctypes.c_ulong(0), ctypes.c_ulong(0), ctypes.c_ulong(0)), "prctl")   # no program gains a right by being started
    if way == "landlock":
        shut_in(place, home)
    os.umask(0o002)


def forked(work, *args):
    """Do `work` in a program of its own; its exit code."""
    pid = os.fork()
    if pid == 0:
        code = 99
        try:
            code = work(*args) or 0
        finally:
            os._exit(code)
    return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])


def tries(way, name, other):
    """As a stranger, kept in by `way`: 0 when the other file can be read, 1 when only the folder `name` can be used."""
    become(FIRST_UID + 100, FIRST_UID + 100, way, name, f"{ROOT}/{name}")
    open(f"{ROOT}/{name}/file").read()
    open(f"{ROOT}/{name}/new", "w").close()
    try:
        return 0 if open(f"{ROOT}/{other}").read() else 2
    except OSError:
        return 1


def look():
    """What holds on this computer, found by trying it in DENMATES itself: the way to keep a run in; why there is none
    ("closed": strangers cannot enter DENMATES at all; "none"); whether a stranger gets to work there (`enters`), which is all that
    a box with one person needs; and whether the folder keeps a file's owner and rights, which it does not on Windows and on a Mac."""
    one, two = names = [f".den-try-{os.getpid()}-{n}" for n in (1, 2)]
    found = {"way": "", "why": "closed", "enters": False, "rights": False}
    try:
        for n in names:
            os.makedirs(f"{ROOT}/{n}/tmp")
            with open(f"{ROOT}/{n}/file", "x") as f:
                f.write("tried")
            os.chmod(f"{ROOT}/{n}", 0o777)
            os.chmod(f"{ROOT}/{n}/file", 0o644)
        if forked(tries, "", one, f"{two}/file") == 0:       # first that the file can be read at all: else a refusal proves nothing
            found["enters"] = True
            found["way"] = next((way for way in ("landlock", "mount") if forked(tries, way, one, f"{two}/file") == 1), "")
            found["why"] = "" if found["way"] else "none"
        try:
            os.chown(f"{ROOT}/{two}/file", FIRST_UID + 101, DEN.pw_gid)
            os.chmod(f"{ROOT}/{two}/file", 0o600)
            st = os.stat(f"{ROOT}/{two}/file")
            found["rights"] = (st.st_uid, st.st_gid, st.st_mode & 0o777) == (FIRST_UID + 101, DEN.pw_gid, 0o600) \
                and forked(tries, "", one, f"{two}/file") == 1
        except OSError:
            pass
        return found
    finally:
        for n in names:
            shutil.rmtree(f"{ROOT}/{n}", ignore_errors=True)


# ---------- what the server may ask ----------

def ask_way(req):
    return FOUND


def folder(path, uid, mode, rights=True):
    """Make this folder where it is missing and set its owner and rights. Never through a link, and never one that is
    somebody else's. `rights`: False in DENMATES on a computer where they are not kept."""
    try:
        os.mkdir(path, 0o700)
    except FileExistsError:
        pass
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        if rights:
            if os.fstat(fd).st_uid not in (0, uid, DEN.pw_uid):
                raise Refused("that folder is another person's")
            os.fchown(fd, uid, DEN.pw_gid)
            os.fchmod(fd, mode)
        elif os.fstat(fd).st_mode & 0o777 != 0o777:
            os.fchmod(fd, 0o777)      # nothing keeps the persons apart there but the way their runs are started
    finally:
        os.close(fd)


def empty(path, uid):
    """Take away what lies in this folder of a person's home, as that person."""
    as_user(uid, uid)
    for name in os.listdir(path):
        try:
            os.unlink(f"{path}/{name}")
        except IsADirectoryError:
            shutil.rmtree(f"{path}/{name}", ignore_errors=True)
        except OSError:
            pass


def ask_person(req):
    """Make the user, its home and its folder where they are missing, and set their rights. The group of both is den's,
    who reads the answers, and to whom DENMATES belongs on the computer: so the person there can open and delete all."""
    (who, uid), name, home = user(req), place(req), f"{HOMES}/{req['who']}"
    if PLACES and (name == HERE) != (HERE in PLACES.values()):       # one person becomes a family, or that step was taken back
        if any(anyone(number(w)) or anyone(SERVES + number(w) - FIRST_UID) for w in PLACES):
            raise Refused("a run is still going")
        PLACES.clear()
    if PLACES.get(who, name) != name or any(w != who and n.casefold() == name.casefold() for w, n in PLACES.items()):
        raise Refused("that folder does not belong to that person")
    if not FOUND["way"] and not (name == HERE and FOUND["enters"]):
        raise Refused(WHY[FOUND["why"]])
    try:
        if pwd.getpwnam(who).pw_uid != uid:
            raise Refused(f"{who} is another user of this box")
    except KeyError:
        subprocess.run(["/usr/sbin/groupadd", "-f", "-g", str(uid), who], check=True, capture_output=True)
        subprocess.run(["/usr/sbin/useradd", "-u", str(uid), "-g", str(uid), "-d", home, "-M", "-s", "/bin/bash", who],
                       check=True, capture_output=True)
    folder(HOMES, 0, 0o711)
    folder(home, uid, 0o2770)
    folder(f"{home}/tmp", uid, 0o2770)
    if name.startswith(ROOMS + "/"):
        folder(f"{ROOT}/{ROOMS}", DEN.pw_uid, 0o711, FOUND["rights"])      # each finds the way to its own there, and no list of them
    if name != HERE:                 # DENMATES itself stays the box's own
        folder(f"{ROOT}/{name}", uid, 0o2770, FOUND["rights"])
    if who not in PLACES:            # the first time since the box started: its temporary files begin empty, as /tmp does
        forked(empty, f"{home}/tmp", uid)
        if name == HERE and FOUND["rights"]:      # what the Mates of a box from before are and made: theirs from now on, all at once, for one reads the other
            for f in mates_here():
                hand_over(f, uid)
                forked(put_right, uid, f)
    folder(DOOR, 0, 0o711)
    folder(f"{DOOR}/{who}", DEN.pw_uid, 0o700)
    os.chown(f"{DOOR}/{who}", -1, uid)     # this person's user gets through to the door there, and nobody else's: so nobody else can crowd it
    os.chmod(f"{DOOR}/{who}", 0o710)
    PLACES[who] = name
    return {"home": home, "uid": uid}


def mates_here():
    """The folders of the Mates that lie right in DENMATES, and of those that rest in the archive there."""
    found = []
    for top in (ROOT, f"{ROOT}/{ARCHIVE}"):
        try:
            found += [e.path for e in os.scandir(top) if alone_here(e.name) and e.is_dir(follow_symlinks=False) and os.path.isfile(f"{e.path}/AGENTS.md")]     # else it is a folder of the person's
        except OSError:
            pass
    return found if not os.path.islink(f"{ROOT}/{ARCHIVE}") else [f for f in found if os.path.dirname(f) == ROOT]


def hand_over(folder, uid, was=None):
    """What the box's own user (or `was`) laid into a Mate's folder, a message or the whole Mate, becomes the person's, who could only
    read it else. No link is followed, and a file that is neither's stays as it is. The system's own chown does it, going
    down folder by folder: no depth of folders that a Mate makes is too much for it, and what vanishes meanwhile is no error."""
    subprocess.run(["/usr/bin/chown", "-R", "-P", "-h", f"--from={DEN.pw_uid if was is None else was}", str(uid), folder],
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def ask_move(req):
    """The Mate's files become the person's, then its folder moves into the person's in one step. When this was cut off,
    asking again goes on where it stopped. The server sees to it that nothing runs in the folder."""
    (who, uid, name), mate = known(req), value(req, "mate", MATE + "|" + ARCHIVE)     # the archive: as a whole, with the retired Mates in it
    if name == HERE or os.path.islink(f"{ROOT}/{mate}") or not os.path.isdir(f"{ROOT}/{mate}") or os.path.lexists(f"{ROOT}/{name}/{mate}"):
        raise Refused("there is no such Mate, or the person has one of that name")
    if FOUND["rights"]:
        hand_over(f"{ROOT}/{mate}", uid)
        hand_over(f"{ROOT}/{mate}", uid, number(ONE))      # it ran while one person lived here alone, or was the admin's until now
        hand_over(f"{ROOT}/{mate}", uid, SERVES + number(ONE) - FIRST_UID)     # and what its small programs wrote then
    os.rename(f"{ROOT}/{mate}", f"{ROOT}/{name}/{mate}")
    if FOUND["rights"]:              # the server writes there before the Mate's first run has ended: its first message
        forked(put_right, uid, f"{ROOT}/{name}/{mate}")
    return {}


def tables():
    """iptables for each kind of address there is here, with this computer's own."""
    return [("/usr/sbin/iptables", "127.0.0.1"), ("/usr/sbin/ip6tables", "::1")][:2 if os.path.exists("/proc/net/if_inet6") else 1]


def rule(tool, how, *words):
    return subprocess.run([tool, "-w", how, *words], capture_output=True).returncode == 0


def den_alone():
    """The rule by which only the box's server opens a connection to a small program. It stands first, every other one below it: the
    one that lets a person without internet reach this computer would else let that person's runs through to these ports. Only the first
    packet is asked, for a connection that is being closed has no owner any more."""
    return ["OUTPUT", "-p", "tcp", "--dport", f"{PORTS[0]}:{PORTS[-1]}", "--syn", "-m", "owner", "!", "--uid-owner", str(DEN.pw_uid), "-j", "REJECT"]


def closed(itself, uid):
    """The two rules by which a user reaches this computer and nothing else."""
    return [["-m", "owner", "--uid-owner", str(uid), *rest] for rest in (["-j", "REJECT"], ["-o", "lo", "-d", itself, "-j", "ACCEPT"])]     # each goes above the one before: the second is asked first


def close_net(uid):
    """Lay those rules where they are missing. Did it go?"""
    return all(rule(tool, "-C", "OUTPUT", *words) or rule(tool, "-I", "OUTPUT", "2" if rule(tool, "-C", *den_alone()) else "1", *words)
               for tool, itself in tables() for words in closed(itself, uid))


def computer():
    """The addresses at which a container finds the computer it runs on: where its way out begins, and on Windows and a Mac the names Docker gives it."""
    global COMPUTER
    if COMPUTER is None:
        with open("/proc/net/route") as f:
            found = {socket.inet_ntoa(struct.pack("=I", int(x[2], 16))) for x in map(str.split, f) if x[1:2] == ["00000000"] and x[2] != "00000000"}
        try:
            r = subprocess.run(["/usr/bin/getent", "ahosts", "host.docker.internal", "gateway.docker.internal"], capture_output=True, text=True, timeout=3)
        except subprocess.TimeoutExpired:      # asked again with the next run
            return found
        COMPUTER = found | {line.split()[0] for line in r.stdout.splitlines() if line.strip()}
    return {ip for ip in COMPUTER if not ip.startswith("127.") and ip != "::1"}


def keep_from_computer(uid):
    """A run with internet does not reach the computer the box runs on, but for a names' server there: from there it would come back to the box's
    page, which refuses it from inside and could not tell it from the person then. The home network stays open to it. Where no rule can
    be laid the run goes all the same, as it did before there was this one."""
    for tool, itself in tables():
        for ip in sorted(ip for ip in computer() if (":" in ip) == (itself == "::1")):
            for rest in (["-j", "REJECT"], *(["-p", how, "--dport", "53", "-j", "ACCEPT"] for how in ("udp", "tcp"))):
                words = ["OUTPUT", "-d", ip, "-m", "owner", "--uid-owner", str(uid), *rest]
                if not rule(tool, "-C", *words):
                    rule(tool, "-I", words[0], "2" if rule(tool, "-C", *den_alone()) else "1", *words[1:])


def ask_net(req):
    """Closed, the user reaches 127.0.0.1 and ::1 and nothing else, not even the names' server. Set only when it is not. Open, everything but the computer the box runs on."""
    (who, uid), is_open = user(req), req.get("open")
    if not isinstance(is_open, bool):
        raise Refused("not a valid value: open")
    if is_open:
        for tool, itself in tables():
            for words in closed(itself, uid):
                while rule(tool, "-D", "OUTPUT", *words):
                    pass
                if rule(tool, "-C", "OUTPUT", *words):
                    raise Refused("the internet could not be opened for this person")
        keep_from_computer(uid)
    elif not close_net(uid):
        raise Refused("the internet could not be closed for this person")
    return {}


def of_programs(itself, uid, is_open):
    """The rules for the user of a person's small programs, the one that is asked last first. It answers the server. Closed, that is all.
    Open, it reaches the internet, and of the box nothing but the names' server that Docker puts there in a network of its own (over UDP: the box's page
    listens on every address, on that one too): neither the page nor a gate nor another program, by whatever address of the box. Nor what is near (NEAR), but
    for a names' server there: over the computer the box runs on, which on Windows and a Mac each container finds as host.docker.internal, it would come back
    to the box's page from outside, where nothing tells it from the person."""
    answers = ["-o", "lo", "-d", itself, "-p", "tcp", "!", "--syn", "-j", "ACCEPT"]
    names = [["-o", "lo", "-d", "127.0.0.11", "-p", "udp", "-j", "ACCEPT"]] if itself == "127.0.0.1" else []
    return [["-m", "owner", "--uid-owner", str(uid), *rest] for rest in ([*(["-d", near, "-j", "REJECT"] for near in NEAR[itself]), *(["!", "-o", "lo", "-p", how, "--dport", "53", "-j", "ACCEPT"] for how in ("udp", "tcp")), ["-o", "lo", "-j", "REJECT"], *names, answers] if is_open else [["-j", "REJECT"], answers])]


def close_ports(req):
    """Before a small program starts: nobody but the server reaches these ports, from outside the box nobody at all, and the program's user
    reaches the internet (`open`) or nothing. Where that has changed the other rules go first, so then none of that user may run."""
    outside, uid, is_open = ["INPUT", "!", "-i", "lo", "-p", "tcp", "--dport", f"{PORTS[0]}:{PORTS[-1]}", "-j", "REJECT"], server_user(req), req.get("open")
    if not isinstance(is_open, bool):
        raise Refused("not a valid value: open")
    for tool, _ in tables():
        for chain, *words in (den_alone(), outside):
            if not rule(tool, "-C", chain, *words) and not rule(tool, "-I", chain, "1", *words):
                raise Refused("the ports of the small programs could not be closed")
    lies_ = lambda tool, words: rule(tool, "-C", "OUTPUT", *words)
    for tool, itself in tables():
        now, other = of_programs(itself, uid, is_open), of_programs(itself, uid, not is_open)
        if all(lies_(tool, w) for w in now) and not any(lies_(tool, w) for w in other if w not in now):
            continue
        if anyone(uid):
            raise Refused("a small program of that person still runs with the other rules")
        for words in now + other:
            while rule(tool, "-D", "OUTPUT", *words):
                pass
        if not all([rule(tool, "-I", "OUTPUT", "2", *words) for words in now]):      # below den_alone; each goes above the one before
            raise Refused("the small programs could not be kept from the box")


# ---------- a run ----------

def started_by(pid):
    """Every program below this one that still lives."""
    kids = {}
    for p in filter(str.isdigit, os.listdir("/proc")):
        try:
            with open(f"/proc/{p}/stat") as f:
                state, parent, *more = f.read().rsplit(")", 1)[1].split()
        except OSError:
            continue
        if state != "Z" or int(more[15]) > 1:      # ended; but one whose first thread alone ended goes on
            kids.setdefault(int(parent), []).append(int(p))
    out, todo = [], [pid]
    while todo:
        below = kids.get(todo.pop(), [])
        out += below
        todo += below
    return out


def end_all():
    """Tell everything below this program to end, and stop what does not. A program that let go of its parent is still
    below: this one asked the system to be the parent of such programs (ask_run)."""
    t0, told = time.time(), set()
    while time.time() - t0 < GRACE + 10 and (left := started_by(os.getpid())):
        for pid in left:
            try:
                if time.time() - t0 > GRACE:
                    os.kill(pid, signal.SIGKILL)
                elif pid not in told:
                    told.add(pid)
                    os.kill(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        time.sleep(0.05)


def anyone(uid):
    """Does a program of this user still live?"""
    for p in filter(str.isdigit, os.listdir("/proc")):
        try:
            with open(f"/proc/{p}/status") as f:
                text = f.read()
        except OSError:
            continue
        if f"\nUid:\t{uid}\t" in text and not re.search(r"\nState:\tZ.*\nThreads:\t1\n", text, re.S):     # Z: ended, see started_by
            return True
    return False


def end_user(uid):
    """End every program of this user. Told as that user, who can tell nobody else's, and all in one call."""
    def tell_all(sig):
        as_user(uid, uid)
        os.kill(-1, sig)
    t0, sig = time.time(), signal.SIGTERM
    while anyone(uid) and time.time() - t0 < GRACE + 10:
        if sig:
            forked(tell_all, sig)
        sig = signal.SIGKILL if time.time() - t0 > GRACE else None
        time.sleep(0.05)


def alone(lock):
    """Every run holds its person's lock together with the others. Got alone, no other run is going, and none can begin."""
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def close_home():
    """In the home of the box's own user others get through to the programs and the persons' homes, and to nothing else.
    Set before every run: what the box or a program laid there since the last one is closed too. Done as that user."""
    as_user(DEN.pw_uid, DEN.pw_gid)
    lets = [p for p in READS if p.startswith(OWNER)] + [HOMES]
    ways = {OWNER, *(p.rsplit("/", n)[0] for p in lets for n in (1, 2) if p.rsplit("/", n)[0].startswith(OWNER))}
    for top in filter(os.path.isdir, ways):
        for e in os.scandir(top):
            try:
                if e.path not in lets and e.path not in ways and not e.is_symlink() and e.stat().st_mode & 0o007:
                    os.chmod(e.path, e.stat().st_mode & 0o7770)
            except FileNotFoundError:
                pass
        os.chmod(top, os.stat(top).st_mode & 0o7770 | 0o001)


def put_right(uid, folder):
    """What a run left with other rights than its folder's: the group of DENMATES may read and change it again. Done as
    the person's own user, which can change nothing but what is the person's. `folder`: the person's, for a run can shut the folders
    of that person's other Mates, though it gets into none of them (Landlock does not look at a change of rights)."""
    top = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    os.fchmod(top, os.fstat(top).st_mode & 0o7777 | 0o2770)      # by root: a shut folder nobody else opens from inside
    os.fchdir(top)                   # before the next line: DENMATES may be closed to that group, and is then to this user too
    as_user(uid, DEN.pw_gid)
    for top, dirs, files in os.walk("."):       # a folder is put right before the walk goes into it
        for path in [os.path.join(top, n) for n in ["."] * (top == ".") + dirs + files]:
            try:
                st = os.lstat(path)
                more = 0o2770 if stat.S_ISDIR(st.st_mode) else 0o070 if st.st_mode & 0o100 else 0o060 if st.st_mode & 0o700 else 0o660
                if st.st_uid != uid or os.path.islink(path) or (st.st_gid == DEN.pw_gid and st.st_mode & more == more):
                    continue
                os.chown(path, -1, DEN.pw_gid, follow_symlinks=False)
                os.chmod(path, st.st_mode & 0o7777 | more)
            except OSError:
                pass


def take_back(home, files):
    """Take away what an earlier run was given to sign in with; what cannot be taken away is an error, and no run starts
    beside it. Only by a program that is kept in: a link that lies in the home instead then leads nowhere else."""
    if CONNECTION in files:
        disconnect(f"{home}/{KEPT_BY}")
    for f in (os.path.join(home, f) for f in files):
        try:
            os.unlink(f)
        except (FileNotFoundError, NotADirectoryError):
            pass
        except OSError:              # the person's programs closed the folder around it, or laid a folder in its place
            os.chmod(os.path.dirname(f), 0o2770)
            shutil.rmtree(f) if os.path.isdir(f) else os.unlink(f)


def lay(home, files):
    """Lay these files into the home, each whole or not at all. Done as the person, kept in."""
    for f, text in files.items():
        f = os.path.join(home, f)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(os.open(f + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as new:
            new.write(text)
        os.replace(f + ".new", f)


def connect(home, path, env):
    """OpenCode takes what it is connected to (its own account, or what was connected there before) from its own database only, and a command of its own lays it
    there. The file it is read from goes at once; the database is cleared of it when the run has ended (take_back)."""
    f = os.path.join(home, CONNECTION)
    try:
        subprocess.run([path, "auth", "import", "--standalone", f], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=60)      # when it cannot, the run says itself that it is not signed in
    finally:
        os.unlink(f)


def disconnect(at):
    """Clear OpenCode's database of what it was connected to. Its conversations stay."""
    if not os.path.isfile(at):
        return
    db = sqlite3.connect(at, timeout=20)
    try:
        if db.execute("select 1 from sqlite_master where name = 'credential'").fetchone():
            db.execute("pragma secure_delete = on")
            db.execute("delete from credential")
            db.commit()
            db.execute("pragma wal_checkpoint(truncate)")
    except sqlite3.OperationalError:
        raise                        # it could not be written now: no run starts beside it
    except sqlite3.DatabaseError:    # it is no database any more: OpenCode could not use it either
        os.unlink(at)
    finally:
        db.close()


def program(fds, uid, place, home, path, args, env, files, away):
    """In the new program: become the person, lay down the sign-in files, and be the program that was asked for."""
    os.setsid()
    for i, fd in enumerate(fds):
        os.dup2(fd, i)
    os.closerange(3, 4096)
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)      # Python ignores it, and a started program would inherit that
    try:
        become(uid, uid, FOUND["way"], place, home)
        take_back(home, away)
        lay(home, files)
        os.chdir(f"{ROOT}/{place}")
        if CONNECTION in files:
            connect(home, path, env)
        os.execve(path, [os.path.basename(path), *args], env)
    except BaseException as e:
        os.write(2, f"the program could not be started: {type(e).__name__} {getattr(e, 'strerror', '') or ''}\n".encode())
        return 126


def ask_run(req, fds, conn):
    """Start a program and stay until it ends. The connection is the run: when the server closes its side, the run is
    ended. The program reads and writes the server's own pipes; its number and its exit code go over the connection.
    `files`: the sign-in to lay into the home for this run, by its name there. None: the person's own is there."""
    who, uid, name = known(req)
    place, kind, home = lies(name, value(req, "mate", MATE)), value(req, "program", "|".join(PROGRAMS)), f"{HOMES}/{who}"
    args, env, files = req.get("args"), req.get("env"), req.get("files")
    if len(fds) != 3 or not isinstance(args, list) or not isinstance(env, dict) or not isinstance(files, (dict, type(None))) \
            or not all(isinstance(x, str) for x in [*args, *env.values(), *(files or {}).values()]) \
            or not all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k) for k in env) or not set(files or {}) <= set(SIGN_IN[kind]):
        raise Refused("not a valid run")
    env.update(HOME=home, USER=who, LOGNAME=who, TMPDIR=f"{home}/tmp", CLAUDE_CODE_TMPDIR=f"{home}/tmp")     # /tmp itself is closed to a run that is shut in
    every, given, connected = [f for some in SIGN_IN.values() for f in some if f != CONNECTION], f"{home}.given", f"{home}.connected"      # the last two are there while files of the box's sign-in lie in the home, and while OpenCode's database there holds a connection of the box's
    lock, away = open(f"{os.path.dirname(SOCKET)}/{who}", "w"), []
    fcntl.flock(lock, fcntl.LOCK_SH)            # waits while the last run before is being cleared away
    if alone(lock):
        end_user(uid)                           # nothing, unless the box was cut off in the middle of a run
        away = (every if files is not None or os.path.exists(given) else []) + [CONNECTION] * os.path.exists(connected)
    elif files is not None and kind != "opencode":
        away = SIGN_IN[kind]
    fcntl.flock(lock, fcntl.LOCK_SH)
    if files:
        open(connected if CONNECTION in files else given, "w").close()
    if FOUND["rights"]:
        hand_over(f"{ROOT}/{place}", uid)
    if forked(close_home):
        raise Refused("the home of the box could not be closed")
    system(LIBC.prctl(36, ctypes.c_ulong(1), ctypes.c_ulong(0), ctypes.c_ulong(0), ctypes.c_ulong(0)), "prctl")   # programs of this run that lose their parent get this one
    pid = os.fork()
    if pid == 0:
        try:
            os._exit(program(fds, uid, place, home, PROGRAMS[kind], args, env, files or {}, away))
        finally:
            os._exit(126)
    while fds:
        os.close(fds.pop())
    tell(conn, {"ok": True, "pid": pid})
    ended, rest = os.pidfd_open(pid), []
    if ended not in select.select([conn, ended], [], [])[0]:
        end_all()
        rest = [f"{ROOT}/{place}/.git/index.lock"]      # a git that was stopped in the middle leaves it, and the next commit would fail on it
    code = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
    if alone(lock):                             # the last run of this person: what any of them left behind ends with it
        end_user(uid)
        rest += (every if os.path.exists(given) else []) + [CONNECTION] * os.path.exists(connected)
    if rest:
        def clear():
            become(uid, uid, FOUND["way"], place, home)
            take_back(home, rest)
        cleared = forked(clear) == 0
        if every[0] in rest:
            os.unlink(given)
        if CONNECTION in rest and cleared:      # else the next run tries again, and none starts before it is done
            os.unlink(connected)
    if FOUND["rights"]:
        for f in {f"{ROOT}/{place}", *(m for m in mates_here() if os.lstat(m).st_uid == uid)} if name == HERE else [f"{ROOT}/{name}"]:
            forked(put_right, uid, f)
    return {"code": code}


# ---------- a small program that keeps running ----------
# In a Mate's work/ a folder with a file of Python. It reads work/, and writes in `data` in that folder and nowhere else.

ACCESS, NEW = "system.posix_acl_access", "system.posix_acl_default"     # the access list of a file or folder, and the one that is given to what is made in a folder


def server_user(req):
    """The user of a person's small programs, by its number only: it has no name and no home. A room of two persons has none (call h of ticket 18)."""
    who, uid = user(req)
    if re.fullmatch(WHO, who)[2]:
        raise Refused("two persons have no small programs together")
    return SERVES + uid - FIRST_UID


def down(path, at=None):
    """Open a folder step by step, through no link: a run of the Mate can lay one there at any moment. `at`: from this open folder on, else from DENMATES."""
    fd = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY) if at is None else os.dup(at)
    for step in path.split("/"):
        was, fd = fd, None
        try:
            fd = os.open(step, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=was)
        finally:
            os.close(was)
    return fd


def let(fd, users, which=ACCESS):
    """Let these users (number: rights) into an open file or folder by its access list. What the list says of others stays, and nobody's rights are taken
    away: the data of a person's other programs is written by the same user."""
    try:
        old = os.getxattr(fd, which)
    except OSError:                  # none there yet: it begins as the rights say it
        old = b""
    nobody, st = 0xffffffff, os.fstat(fd)
    has = {(tag, who): may for tag, may, who in struct.iter_unpack("<HHI", old[4:])}
    if not has:
        own, group, other = st.st_mode >> 6 & 7, st.st_mode >> 3 & 7, st.st_mode & 7
        has = {(1, nobody): own, (4, nobody): group | own if st.st_gid == DEN.pw_gid else group, (32, nobody): other}      # den's group reads and changes all, as put_right has it
    for who, may in users.items():
        has[2, who] = has.get((2, who), 0) | may
    has[16, nobody] = 0
    for (tag, _), may in list(has.items()):
        has[16, nobody] |= may if tag in (2, 4, 8) else 0
    new = struct.pack("<I", 2) + b"".join(struct.pack("<HHI", tag, may, who) for (tag, who), may in sorted(has.items()))
    if new != old:
        os.setxattr(fd, which, new)


def let_all(fd, users, deep=40):
    """The same for all that lies in an open folder, and for what will be made there. Through no link, and to no file that has a second name:
    that one may be lying somewhere else."""
    let(fd, users)
    let(fd, users, NEW)
    for name in os.listdir(fd):
        try:
            f = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        except OSError:              # a link, a socket, or gone meanwhile
            continue
        try:
            st = os.fstat(f)
            if stat.S_ISDIR(st.st_mode) and deep:
                let_all(f, users, deep - 1)
            elif stat.S_ISREG(st.st_mode) and st.st_nlink == 1:
                let(f, {who: may if st.st_mode & 0o100 else may & 6 for who, may in users.items()})
        finally:
            os.close(f)


def open_folders(place, folder, uid, runs_as):
    """Make `data` where it is missing, and let the program's user get to what is its. Where rights are not kept everybody gets
    everywhere, and only the way it is kept in holds."""
    work = down(f"{place}/work")
    at = down(folder, work)
    try:
        os.mkdir("data", 0o770, dir_fd=at)
    except FileExistsError:
        pass
    data = down("data", at)
    os.close(at)
    if FOUND["rights"]:
        os.fchown(data, uid, DEN.pw_gid)
        os.fchmod(data, 0o2770)
    elif os.fstat(data).st_mode & 0o777 != 0o777:
        os.fchmod(data, 0o777)
    try:                             # what a program keeps is no part of the Mate's own record of its work
        with open(os.open(".gitignore", os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o664, dir_fd=data), "w") as f:
            f.write("*\n")
            if FOUND["rights"]:
                os.fchown(f.fileno(), uid, DEN.pw_gid)
    except FileExistsError:
        pass
    if FOUND["rights"]:
        try:
            for n in range(1, len(steps := place.split("/")) + 1):      # through the person's folder and the Mate's, and no more than through
                fd = down("/".join(steps[:n]))
                let(fd, {runs_as: 1})
                os.close(fd)
            let_all(work, {runs_as: 5})
            let_all(data, {runs_as: 7, uid: 7})
        except OSError as e:
            if e.errno == errno.EOPNOTSUPP:
                raise Refused("this disk keeps no access lists")
            raise
    return work, data


def program_view(place, folder):
    """As own_view, for a small program: in place of DENMATES the way to its Mate's work/, to read, and in it its `data`, which stands also in place of
    each folder everybody may write in. What others run, and with which words, it does not see: /proc is empty."""
    bind, private, read_only, view = 0x1000, 0x44000, 0x1021, "/run/den/view"
    system(LIBC.unshare(0x20000), "unshare")
    mount("none", "/", private)
    work = down(f"{place}/work")     # opened only now: a folder that was opened before belongs to the view that was left
    data = down(f"{folder}/data", work)
    os.makedirs(view, exist_ok=True)
    mount("tmpfs", view, 0, b"tmpfs")
    os.chmod(view, 0o755)
    os.umask(0o022)
    os.makedirs(at := f"{view}/{place}/work")
    mount(f"/proc/self/fd/{work}", at, bind)
    mount("none", at, read_only)
    there = os.open(at, os.O_RDONLY | os.O_DIRECTORY)
    mount(f"/proc/self/fd/{data}", f"/proc/self/fd/{down(f'{folder}/data', there)}", bind)
    mount(view, ROOT, bind | 0x4000)
    system(LIBC.umount2(view.encode(), 2), "umount")
    for path in filter(os.path.isdir, ("/tmp", "/var/tmp", "/dev/shm", "/run/lock")):
        mount(f"/proc/self/fd/{data}", path, bind)
    mount("tmpfs", "/proc", 1, b"tmpfs")      # last: the lines above go through it


def small_program(fds, runs_as, place, folder, file, port, env, is_open):
    """In the new program: be the one the Mate made, with that user, kept in."""
    os.setsid()
    for i, fd in enumerate(fds):
        os.dup2(fd, i)
    os.closerange(3, 4096)
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    try:
        if FOUND["way"] == "mount":
            program_view(place, folder)
        for what, much in BOUNDS.items():
            resource.setrlimit(what, (much, much))
        os.nice(10)
        work = down(f"{place}/work") if FOUND["way"] == "landlock" else None
        as_user(runs_as, runs_as)
        system(LIBC.prctl(38, ctypes.c_ulong(1), ctypes.c_ulong(0), ctypes.c_ulong(0), ctypes.c_ulong(0)), "prctl")
        if work is not None:
            fence([(down(f"{folder}/data", work), True), (work, False), *((p, True) for p in DEVICES[:5]), *((p, False) for p in READS[:7] if os.path.exists(p))], 0b11, port, is_open)      # open, the rules of close_ports say where it connects to
        os.umask(0o002)
        os.chdir(f"{ROOT}/{place}/work/{folder}")
        os.closerange(3, 4096)
        os.execve("/usr/bin/python3", ["python3", "-I", "-B", "-u", file], env)
    except BaseException as e:
        os.write(2, f"the program could not be started: {type(e).__name__} {getattr(e, 'strerror', '') or ''}\n".encode())
        return 126


def ask_serve(req, fds, conn):
    """Start a small program and stay until it ends. The connection is its life, as with a run (ask_run). `folder`: its folder below the
    Mate's work/, `file`: the file of Python there, `port`: where it has to listen, `base`: the path of its address, `tz`: the box's time zone, `open`: with the internet (close_ports)."""
    name = r"\w[\w .-]{0,60}"
    (who, uid, lives), runs_as, port = known(req), server_user(req), req.get("port")
    place, folder, file = lies(lives, value(req, "mate", MATE)), value(req, "folder", rf"{name}(/{name}){{0,3}}"), value(req, "file", rf"{name}\.py")
    base, tz = value(req, "base", r"/s/[\w@.~/%-]{1,300}/"), value(req, "tz", r"[A-Za-z0-9_+/-]{0,64}")
    if len(fds) != 3 or type(port) is not int or port not in PORTS or "data" in folder.split("/"):
        raise Refused("not a valid program")
    if not FOUND["way"]:
        raise Refused(WHY[FOUND["why"]])
    try:
        for fd in open_folders(place, folder, uid, runs_as):
            os.close(fd)
    except (FileNotFoundError, NotADirectoryError):
        raise Refused("there is no such folder")
    if forked(close_home):
        raise Refused("the home of the box could not be closed")
    at = f"{ROOT}/{place}/work/{folder}"
    env = {"PORT": str(port), "BASE_PATH": base, "DEN_DATA": f"{at}/data", "HOME": f"{at}/data", "TMPDIR": f"{at}/data", "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8",
           "MALLOC_ARENA_MAX": "2", **({"TZ": tz} if tz else {})}
    system(LIBC.prctl(36, ctypes.c_ulong(1), ctypes.c_ulong(0), ctypes.c_ulong(0), ctypes.c_ulong(0)), "prctl")
    pid = os.fork()
    if pid == 0:
        try:
            os._exit(small_program(fds, runs_as, place, folder, file, port, env, req["open"]))
        finally:
            os._exit(126)
    while fds:
        os.close(fds.pop())
    tell(conn, {"ok": True, "pid": pid, "uid": runs_as})
    ended = os.pidfd_open(pid)
    select.select([conn, ended], [], [])
    end_all()                        # always: a program it started would keep its port
    code = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
    try:                             # a file it made for itself alone: the Mate and the box read it from now on
        for fd in open_folders(place, folder, uid, runs_as):
            os.close(fd)
    except (OSError, Refused):       # the Mate, or its folder, went meanwhile
        pass
    return {"code": code}


def ask_pass(req):
    """The sign-in that a run was given ends before the run does, and the box has a new one: it takes the place of the old one,
    in the home of a person for whom such a run goes at this moment, and nowhere else."""
    (who, uid, name), mate, kind, files, home = known(req), value(req, "mate", MATE), value(req, "program", "vibe"), req.get("files"), f"{HOMES}/{req['who']}"
    if not isinstance(files, dict) or not files or not set(files) <= set(SIGN_IN[kind]) or not all(isinstance(x, str) for x in files.values()):
        raise Refused("not a valid sign-in")
    with open(f"{os.path.dirname(SOCKET)}/{who}", "w") as lock:
        if alone(lock) or not os.path.exists(f"{home}.given"):
            raise Refused("no run of that person goes")

    def work():
        become(uid, uid, FOUND["way"], lies(name, mate), home)
        lay(home, files)
    if forked(work):
        raise Refused("the sign-in could not be laid")
    return {}


def ask_forget(req):
    """Claude Code keeps each conversation in a folder named after the one it ran in, every sign that is no letter and no digit
    turned into "-"; Grok does so too, with that name as an address writes it (%2F). Of a Mate that was deleted these folders go, as
    the person's user, by whom they were made."""
    (who, uid, name), mate = known(req), value(req, "mate", MATE)
    ran = f"{ROOT}/{lies(name, mate)}"
    at = [f"{HOMES}/{who}/.claude/projects/" + re.sub(r"[^A-Za-z0-9]", "-", ran), f"{HOMES}/{who}/.grok/sessions/" + urllib.parse.quote(ran, safe="")]

    def work():
        as_user(uid, uid)
        for folder in at:
            shutil.rmtree(folder, ignore_errors=True)     # it goes through no link, and not when it is one
        return any(map(os.path.isdir, at))
    if forked(work):
        raise Refused("the conversations could not all be removed")
    return {}


def ask_renew(req, conn):
    """Bring the box up to date: `step` is fetch or switch. It takes a while, so a program of its own does it, and the keeper
    goes on with the runs meanwhile. Whoever asks says nothing of what is fetched, nor from where."""
    step = value(req, "step", "fetch|switch")
    if os.fork():
        return
    try:
        env = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", **({"DEN_RELEASES": os.environ["DEN_RELEASES"]} if os.environ.get("DEN_RELEASES") else {})}
        r = subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "renew.py"), step], env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=1200)
        tell(conn, json.loads(r.stdout.splitlines()[-1]))
    except Exception as e:
        tell(conn, {"error": type(e).__name__})
    finally:
        os._exit(0)


def tell(conn, said):
    try:
        conn.sendall(json.dumps(said).encode() + b"\n")
    except OSError:
        pass


def answer(conn):
    global FOUND
    fds = []
    try:
        conn.settimeout(10)
        if struct.unpack("3i", conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1] != DEN.pw_uid:
            raise Refused("only the box's server may ask")
        head, fds, _, _ = socket.recv_fds(conn, 4, 3)
        size, data = int.from_bytes(head, "big"), b""
        while len(data) < min(size, 1 << 20):
            part = conn.recv(size - len(data))
            if not part:
                break
            data += part
        req = json.loads(data)
        if req.get("do") == "renew":
            return ask_renew(req, conn)
        mode = os.stat(ROOT).st_mode & 0o7777
        if not mode & 0o001:         # the persons' users have to get through DENMATES to their own folder; that does not let them list it
            try:
                os.chmod(ROOT, mode | 0o001)
            except OSError:
                pass                 # then trying shows that nobody can enter
        if not FOUND.get("way") and not (FOUND.get("enters") and req.get("place") == HERE):
            FOUND = look()           # not before somebody asks. Where no way was found it is looked for again: something may have been opened meanwhile
        if req.get("do") not in ("run", "serve"):
            said = {"way": ask_way, "person": ask_person, "move": ask_move, "net": ask_net, "pass": ask_pass, "forget": ask_forget}[req.get("do")](req)
            return tell(conn, {"ok": True, **said})
        known(req)
        ask_net(req) if req["do"] == "run" else close_ports(req)      # with every start, for the rules are gone after a restart of the container; one request after the other
        if os.fork() == 0:           # a run has a program of its own that stays with it, and so has a small program
            conn.settimeout(None)
            try:
                tell(conn, (ask_run if req["do"] == "run" else ask_serve)(req, fds, conn))
            except Refused as e:
                tell(conn, {"error": str(e)})
            except Exception as e:
                tell(conn, {"error": type(e).__name__})
            finally:
                os._exit(0)
    except Refused as e:
        tell(conn, {"error": str(e)})
    except Exception as e:           # only its kind: its words could hold a piece of the request
        tell(conn, {"error": type(e).__name__})
    finally:
        for fd in fds:
            os.close(fd)


def main():
    global ROOT, DEN
    ROOT, DEN = os.path.realpath(sys.argv[1]), pwd.getpwnam("den")
    os.umask(0o077)
    os.makedirs(os.path.dirname(SOCKET), exist_ok=True)
    os.chmod(os.path.dirname(SOCKET), 0o755)
    if os.path.lexists(SOCKET):
        os.unlink(SOCKET)
    door = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    door.bind(SOCKET)                # nobody's but root's until the next line
    os.chown(SOCKET, DEN.pw_uid, DEN.pw_gid)
    os.chmod(SOCKET, 0o600)
    door.listen(16)
    while True:
        conn, _ = door.accept()
        with conn:
            answer(conn)
        try:
            while os.waitpid(-1, os.WNOHANG)[0]:      # runs that are over
                pass
        except ChildProcessError:
            pass


if __name__ == "__main__":
    main()
