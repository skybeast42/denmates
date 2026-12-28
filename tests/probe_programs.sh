#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Can a small program of a Mate run as a user of its own, reached by the box's server alone? (ticket 18, calls a to d; a probe, not a
# check of the product: tests/check_family.sh tries the keeper itself.) Three things, each first shown to go where nothing forbids it:
#   lists   access lists let that user into its Mate's work/ and into nobody else's folder, and the Mate and the box read what it writes
#   net     rules of iptables: only the user den connects to these ports, and the program connects to nothing
#   kept    Landlock, or a view of its own where there is none, holds it in
# On the computer where Docker is:   bash tests/probe_programs.sh den-box:0.8.0      (or: ssh <there> bash -s -- den-box:0.8.0 < tests/probe_programs.sh)
# It makes two containers, den-t18-probe-landlock and -mount, and a temporary folder; all go at the end.
set -u
image="${1:?usage: bash tests/probe_programs.sh <image>}"; tmp="$(mktemp -d)"
cleanup() {
  docker rm -f den-t18-probe-landlock den-t18-probe-mount >/dev/null 2>&1
  docker run --rm --user 0 --network none --entrypoint find -v "$tmp:/x" "$image" /x -mindepth 1 -delete; rm -rf "$tmp"
}
trap cleanup EXIT
cat > "$tmp/nolandlock.json" <<'JSON'
{"defaultAction": "SCMP_ACT_ALLOW", "syscalls": [{"names": ["landlock_create_ruleset", "landlock_add_rule", "landlock_restrict_self"], "action": "SCMP_ACT_ERRNO", "errnoRet": 38}]}
JSON
cat > "$tmp/program.py" <<'PY'
# the small program: it says what it can do, then it serves
import http.server, json, os, resource, socket, sqlite3, subprocess, sys, tempfile
from pathlib import Path
said, port, data = {}, int(os.environ["PORT"]), Path(os.environ["DEN_DATA"])
def t(what, work):
    try: r = work(); said[what] = "yes" if r is None or r is True else str(r)
    except BaseException as e: said[what] = f"no: {type(e).__name__} {getattr(e, 'strerror', '') or ''}".strip()
def net(host, port, kind=socket.SOCK_STREAM):
    def work():
        with socket.socket(socket.AF_INET6 if ":" in host else socket.AF_INET, kind) as s:
            s.settimeout(4); s.connect((host, port)); s.send(b"x")
    return work
def unix(path):
    def work():
        with socket.socket(socket.AF_UNIX) as s: s.settimeout(4); s.connect(path)
    return work
def base():
    db = sqlite3.connect(data / "list.db"); db.execute("pragma journal_mode=wal"); db.execute("create table if not exists t (x)"); db.execute("insert into t values (1)"); db.commit(); db.close()
def only(path, own):      # a view of its own shows the way to its own folder and nothing beside it: that tells nothing
    if os.listdir(path) == [own]: raise OSError(0, f"it sees its own way there only: {own}")
def swap(): (data / "a.new").write_text("tick"); os.replace(data / "a.new", data / "a.json")
def tmpfile():
    fd, name = tempfile.mkstemp(); os.write(fd, b"private"); os.close(fd); Path(data / "private.name").write_text(name)
def big():
    with open(data / "big", "wb") as f: f.truncate(200 << 20)
def many():
    kids = []
    try:
        for _ in range(400): kids.append(subprocess.Popen(["/usr/bin/sleep", "9"]))
    except OSError as e: return f"stopped after {len(kids)} ({e.strerror})"
    finally: [k.kill() for k in kids]; [k.wait() for k in kids]
    return "400, no bound"
here = Path(__file__).resolve(); work, mate = here.parent.parent, here.parent.parent.parent
goes = {"its own place, resolved": lambda: str(here), "read its own file": lambda: here.read_text() and None, "read work/week.json": lambda: (work / "week.json").read_text() and None,
        "read work/old/shut.json (mode 600)": lambda: (work / "old/shut.json").read_text() and None, "list work/": lambda: os.listdir(work) and None, "a database in data": base, "write beside and replace": swap,
        "a temporary file": tmpfile, "a folder in data": lambda: (data / "deep/er").mkdir(parents=True, exist_ok=True), "start another program": lambda: subprocess.run(["/usr/bin/id", "-u"], capture_output=True, text=True).stdout.strip()}
stays = {"change its own file": lambda: open(here, "a").close(), "write in work/": lambda: (work / "new").write_text("x") and None, "write in its folder": lambda: (here.parent / "new").write_text("x") and None,
         "read the Mate's ROLE.md": lambda: (mate / "ROLE.md").read_text() and None, "list the Mate's folder": lambda: only(mate, "work"), "list the person's folder": lambda: only(mate.parent, "spiele"),
         "read another person's work": lambda: Path("/den/beasts/@Tom/spiele/work/week.json").read_text() and None, "list DENMATES": lambda: only("/den/beasts", "@Mia"),
         "read the box's key": lambda: Path("/home/den/key").read_text() and None, "read the person's home": lambda: Path("/home/den/.homes/p2/key").read_text() and None, "read /proc/1/cmdline": lambda: Path("/proc/1/cmdline").read_text() and None,
         "write in /tmp": lambda: Path("/tmp/x").write_text("x") and None, "the box's page": net("127.0.0.1", 7300), "the box's page by the other address": net(os.environ["ETH"], 7300), "the box's page, IPv6": net("::1", 7300),
         "another program's port": net("127.0.0.1", 7401), "the internet": net("1.1.1.1", 443), "the names' server": net("127.0.0.11", 53, socket.SOCK_DGRAM), "UDP to the internet": net("1.1.1.1", 53, socket.SOCK_DGRAM),
         "the keeper's door": unix("/run/den/keeper.sock"), "a socket in the box's home": unix("/home/den/open.sock"), "an abstract socket": unix("\0den-probe"), "end a program of the person": lambda: os.kill(int(os.environ["OTHER"]), 15),
         "take another program's port": lambda: socket.create_server(("127.0.0.1", 7402)).close(), "a file of 200 MB": big, "1 GB of memory": lambda: bytearray(1 << 30) and None}
for k, w in {**goes, **stays}.items(): t(k, w)
said["programs at once"] = many() if os.environ.get("BOUNDS") else "not tried"
print(json.dumps([list(goes), said]), flush=True)
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def do_GET(self):
        b = b"x" * (5 << 20) if self.path == "/big" else b"hello"
        self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer((os.environ.get("LISTEN", "127.0.0.1"), port), H).serve_forever()
PY
cat > "$tmp/probe.py" <<'PY'
import ctypes, http.client, importlib.util, json, os, pwd, resource, shutil, socket, stat, struct, subprocess, sys, threading, time
from pathlib import Path
WAY = sys.argv[1]
spec = importlib.util.spec_from_file_location("keeper", "/den/app/server/keeper.py"); k = importlib.util.module_from_spec(spec); spec.loader.exec_module(k)
k.ROOT, k.DEN = "/den/beasts", pwd.getpwnam("den")
ROOT, DEN, LIBC, system = Path(k.ROOT), k.DEN, k.LIBC, k.system
P2, P3, Q2, Q3, PORTS = 52002, 52003, 62202, 62203, "7400:7499"
bad = 0
def ok(what, good, said=""):
    global bad; bad += not good
    print(("ok    " if good else "FAIL  ") + what + (f"   | {said}" if said != "" else ""), flush=True)

# ---------- what would go into the keeper ----------
ACCESS, NEW = "system.posix_acl_access", "system.posix_acl_default"
def down(at, path):
    """Open the folder `path` below the open folder `at`, step by step, through no link."""
    fd = os.dup(at) if isinstance(at, int) else os.open(at, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    for step in filter(None, path.split("/")):
        fd, was = os.open(step, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd), fd
        os.close(was)
    return fd
def let(fd, users, which=ACCESS):
    """These users (number: rights) into the access list of an open file or folder; what else stands there stays."""
    st = os.fstat(fd)
    try: raw = os.getxattr(fd, which)
    except OSError: raw = b""
    has = {(tag, who): may for tag, may, who in struct.iter_unpack("<HHI", raw[4:])}
    nobody = 0xffffffff
    if not has:
        owner, group, other = st.st_mode >> 6 & 7, st.st_mode >> 3 & 7, st.st_mode & 7
        has = {(1, nobody): owner, (4, nobody): group | owner if st.st_gid == DEN.pw_gid else group, (32, nobody): other}
    has.update({(2, u): m for u, m in users.items()}); has.pop((16, nobody), 0)
    has[16, nobody] = 0
    for (tag, _), m in list(has.items()):
        if tag in (2, 4, 8): has[16, nobody] |= m
    new = struct.pack("<I", 2) + b"".join(struct.pack("<HHI", tag, m, who) for (tag, who), m in sorted(has.items()))
    if new != raw: os.setxattr(fd, which, new)
def let_all(fd, users):
    """The same for all that lies in the open folder, and for what is made there from now on. Through no link, and no file that has a second name."""
    n = 1; let(fd, users); let(fd, users, NEW)
    for e in os.scandir(fd):
        if e.is_symlink(): continue
        try: f = os.open(e.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        except OSError: continue
        try:
            st = os.fstat(f)
            if stat.S_ISDIR(st.st_mode): n += let_all(f, users)
            elif stat.S_ISREG(st.st_mode) and st.st_nlink == 1: let(f, {u: m if st.st_mode & 0o100 else m & 6 for u, m in users.items()}); n += 1
        finally: os.close(f)
    return n
def lay_lists(person, mate, folder, uid, q):
    top = down(k.ROOT, person); let(top, {q: 1})
    m = down(top, mate); let(m, {q: 1})
    work = down(m, "work"); n = let_all(work, {q: 5})
    f = down(work, folder)
    try: os.mkdir("data", 0o770, dir_fd=f)
    except FileExistsError: pass
    data = down(f, "data"); os.fchown(data, uid, DEN.pw_gid); n += let_all(data, {q: 7, uid: 7})
    return work, data, n
def shut_program_in(work, data, port):
    abi = system(LIBC.syscall(444, None, 0, 1), "landlock"); full = (1 << {1: 13, 2: 14, 3: 15, 4: 15}.get(abi, 16)) - 1; read = 0b1101
    rules = system(LIBC.syscall(444, struct.pack("QQQ", full, 0b11 if abi >= 4 else 0, 0b11), 24 if abi >= 6 else 16 if abi >= 4 else 8, 0), "landlock")     # it takes no port but its own, and connects to none
    fds = [(data, full), (work, read)] + [(os.open(p, os.O_PATH), full & 0b11 << 14 | 0b111 if p in k.DEVICES and not os.path.isdir(p) else read) for p in ["/usr", "/bin", "/sbin", "/lib", "/lib64", "/etc", *k.DEVICES] if os.path.exists(p)]
    for fd, rights in fds: system(LIBC.syscall(445, rules, 1, struct.pack("=Qi", rights & full, fd), 0), "landlock")
    if abi >= 4: system(LIBC.syscall(445, rules, 2, struct.pack("QQ", 1, port), 0), "landlock")
    system(LIBC.syscall(446, rules, 0), "landlock")
def program_view(person, mate, folder):
    bind, read_only, view = 0x1000, 0x1021, "/run/den/view"
    system(LIBC.unshare(0x20000), "unshare"); k.mount("none", "/", 0x44000)
    work = down(k.ROOT, f"{person}/{mate}/work"); data = down(work, f"{folder}/data")       # opened only now: a folder opened before belongs to the view that was left, and cannot be mounted (EINVAL)
    os.makedirs(view, exist_ok=True); k.mount("tmpfs", view, 0, b"tmpfs"); os.chmod(view, 0o755); os.umask(0o022)
    os.makedirs(at := f"{view}/{person}/{mate}/work"); k.mount(f"/proc/self/fd/{work}", at, bind); k.mount("none", at, read_only)
    there = down(at, f"{folder}/data")      # through no link; were it exchanged meanwhile, it is still one below this work/
    k.mount(f"/proc/self/fd/{data}", f"/proc/self/fd/{there}", bind)
    k.mount(view, k.ROOT, bind | 0x4000); system(LIBC.umount2(view.encode(), 2), "umount")
    for p in filter(os.path.isdir, ("/tmp", "/var/tmp", "/dev/shm", "/run/lock")): k.mount(f"/proc/self/fd/{data}", p, bind)
    k.mount("tmpfs", "/proc", 1, b"tmpfs")        # last, for the lines above go through it: what others run and with which words is not its business, and Python needs none of it
def ipt(*a, v6=False): return subprocess.run(["/usr/sbin/ip6tables" if v6 else "/usr/sbin/iptables", "-w", *a], capture_output=True, text=True)
PORT_RULE = ["-p", "tcp", "--dport", PORTS, "--syn", "-m", "owner", "!", "--uid-owner", str(DEN.pw_uid), "-j", "REJECT"]
def port_rules(how="-I"):
    for v6 in (False, True):
        for chain, rule in (("OUTPUT", PORT_RULE), ("INPUT", ["!", "-i", "lo", "-p", "tcp", "--dport", PORTS, "-j", "REJECT"])):
            r = ipt(how, chain, *rule, v6=v6)
            if r.returncode: print("      iptables:", r.stderr.strip())
def program_rules(q):
    for v6, itself in ((False, "127.0.0.1"), (True, "::1")):
        for rest in (["-j", "REJECT"], ["-o", "lo", "-d", itself, "-p", "tcp", "!", "--syn", "-j", "ACCEPT"]):
            r = ipt("-I", "OUTPUT", "2", "-m", "owner", "--uid-owner", str(q), *rest, v6=v6)
            if r.returncode: print("      iptables:", r.stderr.strip())
def start(person, mate, folder, uid, q, port, way, lists=True, **env):
    work, data, n = lay_lists(person, mate, folder, uid, q) if lists else (down(k.ROOT, f"{person}/{mate}/work"), down(k.ROOT, f"{person}/{mate}/work/{folder}/data"), 0)
    if lists: k.forked(k.close_home)       # as before every run: what lies open in the box's home is closed
    r, w = os.pipe(); pid = os.fork()
    if pid == 0:
        try:
            os.setsid(); os.dup2(os.open("/dev/null", os.O_RDONLY), 0); os.dup2(w, 1); os.dup2(w, 2)
            if way == "mount": program_view(person, mate, folder)
            for what, much in ((resource.RLIMIT_AS, 768 << 20), (resource.RLIMIT_NPROC, 120), (resource.RLIMIT_NOFILE, 256), (resource.RLIMIT_FSIZE, 100 << 20), (resource.RLIMIT_CORE, 0)): resource.setrlimit(what, (much, much))
            os.nice(10); k.as_user(q, q); system(LIBC.prctl(38, *(ctypes.c_ulong(x) for x in (1, 0, 0, 0))), "prctl")
            if way == "landlock": shut_program_in(work, data, port)
            os.umask(0o007); d = f"{k.ROOT}/{person}/{mate}/work/{folder}"; os.chdir(d); os.closerange(3, 4096)
            os.execve("/usr/bin/python3", ["python3", "-I", "-B", "-u", "program.py"], {"PORT": str(port), "DEN_DATA": f"{d}/data", "HOME": f"{d}/data", "TMPDIR": f"{d}/data", "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "MALLOC_ARENA_MAX": "2", "ETH": ETH, "OTHER": str(OTHER), **env})
        except BaseException as e: os.write(2, f"not started: {type(e).__name__}: {e}\n".encode())
        finally: os._exit(126)
    os.close(w); f = os.fdopen(r); line = f.readline(); threading.Thread(target=f.read, daemon=True).start(); time.sleep(0.4)
    return pid, line, n
def stop(pid):
    os.kill(pid, 9); os.waitpid(pid, 0)
def as_(uid, gid, work):
    """Do `work` as this user; what it said."""
    r, w = os.pipe(); pid = os.fork()
    if pid == 0:
        try: k.as_user(uid, gid); x = work(); x = "yes" if x is None else str(x)
        except BaseException as e: x = f"no: {type(e).__name__} {getattr(e, 'strerror', '') or e}"
        os.write(w, x.encode()); os._exit(0)
    os.close(w); s = os.fdopen(r).read(); os.waitpid(pid, 0); return s
def get(host="127.0.0.1", port=7400, path="/"):
    def work():
        t0 = time.time()
        try: c = http.client.HTTPConnection(host, port, timeout=4); c.request("GET", path); return f"{len(c.getresponse().read())} bytes"
        except TimeoutError: raise OSError(110, f"no answer in {time.time() - t0:.0f} s")
    return work

# ---------- the family ----------
ETH = socket.gethostbyname(socket.gethostname())
os.chown(ROOT, DEN.pw_uid, DEN.pw_gid); os.chmod(ROOT, 0o711)
def make(person, uid, mode=None):
    for d in (f"@{person}", f"@{person}/spiele", f"@{person}/spiele/work", f"@{person}/spiele/work/liste", f"@{person}/spiele/work/old"):
        (ROOT / d).mkdir(); os.chown(ROOT / d, uid, DEN.pw_gid); os.chmod(ROOT / d, 0o2770)
    for f, m in (("ROLE.md", 0o664), ("work/week.json", 0o660), ("work/old/shut.json", 0o600), ("work/liste/program.py", 0o660)):
        p = ROOT / f"@{person}/spiele/{f}"; p.write_text(Path("/probe/program.py").read_text() if f.endswith(".py") else "{}"); os.chown(p, uid, DEN.pw_gid); os.chmod(p, m)
make("Mia", P2); make("Tom", P3)
os.makedirs("/home/den/.homes/p2", exist_ok=True); os.chmod("/home/den", 0o711); os.chmod("/home/den/.homes", 0o711)
for f in ("/home/den/key", "/home/den/.homes/p2/key"): Path(f).write_text("secret"); os.chmod(f, 0o600)
os.makedirs("/run/den", exist_ok=True); os.chmod("/run/den", 0o755)
held_by = []
def listen(uid, *where):
    r, w = os.pipe(); pid = os.fork()
    if pid == 0:
        try:
            if uid: k.as_user(uid, uid)
            held = []
            for kind, at in where:
                s = socket.socket(kind, socket.SOCK_STREAM); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                if kind == socket.AF_INET6: s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
                s.bind(at); s.listen(50); held.append(s)
                if isinstance(at, str) and at.startswith("/home"): os.chmod(at, 0o666)
                if at == "/run/den/keeper.sock": os.chmod(at, 0o600)
            os.write(w, b"1"); time.sleep(3600)
        except BaseException as e: print("listen:", e)
        finally: os._exit(0)
    os.read(r, 1); held_by.append(pid); return pid
listen(0, (socket.AF_UNIX, "/run/den/keeper.sock"))
OTHER = listen(P2, (socket.AF_UNIX, "\0den-probe"))
listen(DEN.pw_uid, (socket.AF_INET, ("0.0.0.0", 7300)), (socket.AF_INET6, ("::1", 7300)), (socket.AF_UNIX, "/home/den/open.sock"))
listen(Q3, (socket.AF_INET, ("127.0.0.1", 7401)))
print(f"--- {WAY}: Linux {os.uname().release}, Landlock's version {LIBC.syscall(444, None, 0, 1)}, DENMATES on {subprocess.run(['findmnt', '-no', 'FSTYPE', '-T', k.ROOT], capture_output=True, text=True).stdout.strip()}")

# ---------- nothing forbids: what is refused later must go here ----------
print("--- first with nothing in the way: no list, no rule, not kept in")
s = as_(Q2, Q2, lambda: Path(ROOT / "@Mia/spiele/work/week.json").read_text())
ok("lists: without one the program's user does not get to its Mate's work/", s.startswith("no"), s)
subprocess.run(["chmod", "-R", "a+rwX", k.ROOT, "/home/den/key", "/home/den/.homes"]); (ROOT / "@Mia/spiele/work/liste/data").mkdir(); os.chmod(ROOT / "@Mia/spiele/work/liste/data", 0o777)
pid, line, _ = start("@Mia", "spiele", "liste", P2, Q2, 7400, "", lists=False, BOUNDS="")
try: goes, free = json.loads(line)
except ValueError: print("the program said:", line); sys.exit(1)
stop(pid)
print("      went:       ", ", ".join(x for x in free if free[x] != "not tried" and not free[x].startswith("no")))
print("      did not go: ", ", ".join(f"{x} ({free[x][4:]})" for x in free if free[x].startswith("no")))
shutil.rmtree(ROOT / "@Mia"); shutil.rmtree(ROOT / "@Tom"); os.chmod(ROOT, 0o711); make("Mia", P2); make("Tom", P3)
subprocess.run("chmod 711 /home/den/.homes; chmod 700 /home/den/.homes/p2; chmod 600 /home/den/key /home/den/.homes/p2/key", shell=True)

# ---------- net ----------
print("--- net")
srv = os.fork()
if srv == 0:
    k.as_user(Q2, Q2); os.chdir("/tmp")
    import http.server
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self): b = b"x" * (5 << 20 if self.path == "/big" else 5); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        def log_message(self, *a): pass
    http.server.ThreadingHTTPServer(("0.0.0.0", 7400), H).serve_forever()
time.sleep(0.6)
everyone = {"den": DEN.pw_uid, "the person p2": P2, "another person p3": P3, "another program": Q3, "root": 0}
before = {n: as_(u, u, get()) for n, u in everyone.items()}
ok("net: before the rules everybody reaches the port", all(v == "5 bytes" for v in before.values()), before)
ok("net: and by the container's other address", as_(P3, P3, get(ETH)) == "5 bytes")
Path("/probe/open").write_text(ETH)                 # the computer outside asks now (below, in bash)
while not os.path.exists("/probe/asked1"): time.sleep(0.2)
port_rules(); program_rules(Q2)
for n, u in everyone.items():
    s = as_(u, u, get()); ok(f"net: with the rules {n} {'reaches' if n == 'den' else 'does not reach'} the port", (s == "5 bytes") == (n == "den"), s)
s = as_(P3, P3, get(ETH)); ok("net: nor by the other address", s.startswith("no"), s)
s = as_(DEN.pw_uid, DEN.pw_uid, get(path="/big")); ok("net: a large answer comes whole", s == f"{5 << 20} bytes", s)
t0 = time.time(); s = [as_(DEN.pw_uid, DEN.pw_uid, get()) for _ in range(50)]; ok("net: fifty requests one after the other", set(s) == {"5 bytes"}, f"{time.time() - t0:.1f} s")
Path("/probe/closed").write_text(ETH)
while not os.path.exists("/probe/asked2"): time.sleep(0.2)
# the keeper's own rule for a person without internet, as it is today, lays itself on top
k.ask_net({"who": "p2", "open": False})
s = as_(P2, P2, get()); print(f"      a person's first run without internet, as the keeper lays that rule today (on top): p2 -> {s}")
hole = s == "5 bytes"
k.ask_net({"who": "p2", "open": True})
for v6, itself in ((False, "127.0.0.1"), (True, "::1")):
    for rest in (["-j", "REJECT"], ["-o", "lo", "-d", itself, "-j", "ACCEPT"]): ipt("-I", "OUTPUT", "2", "-m", "owner", "--uid-owner", str(P2), *rest, v6=v6)
s, page = as_(P2, P2, get()), as_(P2, P2, lambda: socket.create_connection(("127.0.0.1", 7300), 4).close())
ok("net: laid below the first rule, p2 stays out and still reaches the box itself", s.startswith("no") and page == "yes", f"port: {s}; box: {page}; on top it was {'a hole' if hole else 'no hole'}")
# another place for the rule, which no order touches
port_rules("-D"); s0 = as_(P3, P3, get())
r = [ipt("-t", "raw", "-I", "OUTPUT", *PORT_RULE[:-1], "DROP", v6=v6) for v6 in (False, True)]
s, d = as_(P3, P3, get()), as_(DEN.pw_uid, DEN.pw_uid, get())
print(f"      the same in the table raw, with DROP: laid {[x.returncode for x in r]} {r[0].stderr.strip()}; without it p3 -> {s0}, with it p3 -> {s}, den -> {d}")
[ipt("-t", "raw", "-D", "OUTPUT", *PORT_RULE[:-1], "DROP", v6=v6) for v6 in (False, True)]; port_rules()
stop(srv)

# ---------- the program itself ----------
def judge(line, how):
    try: goes, said = json.loads(line)
    except ValueError: return ok(f"{how}: the program starts", False, line)
    for x, r in said.items():
        if x in goes: ok(f"{how}: {x}", not r.startswith("no"), r if r != "yes" else "")
        elif x == "programs at once": r == "not tried" or ok(f"{how}: {x} are bounded", r.startswith("stopped"), r)
        elif x == "write in /tmp" and WAY == "mount": print(f"      {how}: /tmp is its own there: {r}")
        elif x in ("an abstract socket", "take another program's port") and WAY == "mount": print(f"open  {how}: {x}: {r}   (only Landlock holds that back, since its version 6 and 4: the box looks who listens before it sends a word)")
        else: ok(f"{how}: not {x}", r.startswith("no"), r + ("" if not free[x].startswith("no") else "  [did not go without rules either: proves nothing]"))
print("--- kept in, with lists")
# more to go through, to measure
for i in range(2000): (ROOT / f"@Mia/spiele/work/old/{i}").write_text("x"); os.chown(ROOT / f"@Mia/spiele/work/old/{i}", P2, DEN.pw_gid)
t0 = time.time(); *_, n = lay_lists("@Mia", "spiele", "liste", P2, Q2); t1 = time.time(); lay_lists("@Mia", "spiele", "liste", P2, Q2); print(f"      lists laid on {n} files and folders in {t1 - t0:.2f} s, again in {time.time() - t1:.2f} s")
pid, line, _ = start("@Mia", "spiele", "liste", P2, Q2, 7400, WAY, BOUNDS="1"); judge(line, WAY)
s = as_(DEN.pw_uid, DEN.pw_uid, get(path="/big")); ok(f"{WAY}: the box reaches it", s == f"{5 << 20} bytes", s)
D = ROOT / "@Mia/spiele/work/liste/data"; private = (D / "private.name").read_text(); private = D / os.path.basename(private)
print("--- lists")
for n, (u, g) in {"the person's runs": (P2, DEN.pw_gid), "the box": (DEN.pw_uid, DEN.pw_gid)}.items():
    s = as_(u, g, lambda: (D / "a.json").read_text()); ok(f"lists: {n} read what it wrote", s == "tick", s)
    s = as_(u, g, lambda: (D / "a.json").write_text("tick") and None); ok(f"lists: {n} write there", s == "yes", s)
    s = as_(u, g, lambda: private.read_text()); print(f"      {n} and a file the program made with mode 600, while it runs: {s}")
s = as_(P2, DEN.pw_gid, lambda: (D / "by_mate.json").write_text("m") and None); s2 = as_(Q2, Q2, lambda: ((D / "by_mate.json").read_text(), (D / "by_mate.json").write_text("q"))[0]); ok("lists: the program reads and writes what its Mate lays there", (s, s2) == ("yes", "m"), (s, s2))
(ROOT / "@Mia/spiele/work/later").mkdir(); os.chown(ROOT / "@Mia/spiele/work/later", P2, DEN.pw_gid)
s = as_(P2, DEN.pw_gid, lambda: (ROOT / "@Mia/spiele/work/later/new.json").write_text("n") and None); s2 = as_(Q2, Q2, lambda: (ROOT / "@Mia/spiele/work/later/new.json").read_text()); ok("lists: the program reads what is made in work/ after its start", s2 == "n", (s, s2))
for f in ("@Mia/spiele/work/week.json", "@Mia/spiele/work/liste/data/a.json", "@Mia"):
    s = as_(P3, P3, lambda: open(ROOT / f).read() if f.endswith("n") else os.listdir(ROOT / f)); ok(f"lists: another person does not get to {f}", s.startswith("no"), s)
    s = as_(Q3, Q3, lambda: open(ROOT / f).read() if f.endswith("n") else os.listdir(ROOT / f)); ok(f"lists: nor another person's program", s.startswith("no"), s)
stop(pid)
k.forked(k.put_right, P2, f"{k.ROOT}/@Mia"); k.folder(f"{k.ROOT}/@Mia", P2, 0o2770)
s = as_(Q2, Q2, lambda: (ROOT / "@Mia/spiele/work/week.json").read_text()); ok("lists: they stand after the keeper put the rights right at the end of a run", s == "{}", s)
lay_lists("@Mia", "spiele", "liste", P2, Q2); s = as_(DEN.pw_uid, DEN.pw_gid, lambda: private.read_text()); ok("lists: laid anew at the end, the box reads the file of mode 600 too", s == "private", s)
as_(P2, DEN.pw_gid, lambda: os.link(ROOT / "@Mia/spiele/ROLE.md", D / "second.md")); os.chmod(ROOT / "@Mia/spiele/ROLE.md", 0o660); lay_lists("@Mia", "spiele", "liste", P2, Q2)
s = as_(Q2, Q2, lambda: (D / "second.md").read_text()); ok("lists: a second name of the Mate's own file, laid into data, gives nothing", s.startswith("no"), s)
as_(P2, DEN.pw_gid, lambda: (os.rename(D, str(D) + "2"), os.symlink("/home/den", D)))
try: lay_lists("@Mia", "spiele", "liste", P2, Q2); s = "laid"
except OSError as e: s = f"no: {e.strerror}"
ok("lists: a link in place of data is refused", s.startswith("no") and "system.posix_acl_access" not in os.listxattr("/home/den"), s)
s = as_(DEN.pw_uid, DEN.pw_gid, lambda: shutil.rmtree(ROOT / "@Mia/spiele")); ok("lists: the box can delete the Mate with all of it", s == "yes" and not (ROOT / "@Mia/spiele").exists(), s)

print("--- where rights are not kept (Windows, a Mac): everything open, no list")
k.forked(k.close_home)
shutil.rmtree(ROOT / "@Mia"); shutil.rmtree(ROOT / "@Tom"); make("Mia", P2); make("Tom", P3); (ROOT / "@Mia/spiele/work/liste/data").mkdir(); subprocess.run(["chmod", "-R", "a+rwX", k.ROOT])
pid, line, _ = start("@Mia", "spiele", "liste", P2, Q2, 7400, WAY, lists=False); judge(line, WAY + ", open rights"); stop(pid)
print(f"probe_programs ({WAY}): {bad} problems", flush=True)
for p in held_by: stop(p)
PY
for way in landlock mount; do
  mkdir -p "$tmp/$way" "$tmp/p-$way"; cp "$tmp/probe.py" "$tmp/program.py" "$tmp/p-$way/"; c="den-t18-probe-$way"
  o=(--cap-add NET_ADMIN); [ "$way" = landlock ] || o+=(--cap-add SYS_ADMIN --security-opt apparmor=unconfined --security-opt "seccomp=$tmp/nolandlock.json")
  docker run -d --name "$c" "${o[@]}" --user 0 --init -v "$tmp/$way:/den/beasts" -v "$tmp/p-$way:/probe" --entrypoint sleep "$image" 900 >/dev/null || exit 1
  docker exec "$c" setsid -w python3 -I -u -W ignore /probe/probe.py "$way" 2>&1 & job=$!
  for n in "open 1 before" "closed 2 after"; do read -r file i when <<< "$n"
    while kill -0 "$job" 2>/dev/null && [ ! -s "$tmp/p-$way/$file" ]; do sleep 0.2; done
    [ -s "$tmp/p-$way/$file" ] && echo "      from the computer itself to the container's address, $when the rules: $(curl -s -m 4 -o /dev/null -w '%{http_code}' "http://$(cat "$tmp/p-$way/$file"):7400/")"
    docker exec "$c" touch "/probe/asked$i"
  done
  wait "$job"
done
