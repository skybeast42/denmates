#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Does the keeper start a Mate's small program, keep it in, and keep everybody else from it? (ticket 18; server/keeper.py, `serve`.) Needs Docker;
# about two minutes. What the server makes of it (starting anew, the address, the page) is tried by tests/check_serve.py without Docker.
#   bash tests/check_serve.sh den-box:0.9.0 [linux windows mac one]
# The boxes are those of tests/check_family.sh: windows and mac are imitated. Each has a stand-in for Claude Code that does what its task says, so
# that a Mate's own run can try to get at a program. What must be refused is first done where it must succeed. A program runs without the internet and with
# it, as the admin set it for that person, and from one to the other: with it nothing of the box is nearer. The boxes are in a Docker network of their own,
# as compose makes one, where Docker's own names' server stands at 127.0.0.11; "one" is in the network that every container gets.
# DEN_CHECK_OPTS: more words for each "docker run", as -v /tmp/keeper.py:/den/app/server/keeper.py:ro
# Required at the end: "check_serve: 0 problems".
set -u
image="${1:?usage: bash tests/check_serve.sh <image> [linux windows mac one]}"; shift
boxes=("$@"); [ $# -gt 0 ] || boxes=(linux windows mac one)
read -r -a more <<< "${DEN_CHECK_OPTS:-}"
tmp="$(mktemp -d)"; said="$tmp/said"; : > "$said"
name() { echo "den-t18-check-$$-$1"; }
pc() { docker inspect "$(name pc)" --format "{{(index .NetworkSettings.Networks \"$1\").IPAddress}}"; }
cleanup() {
  for b in "${boxes[@]}"; do docker rm -f "$(name "$b")" >/dev/null 2>&1; docker volume rm "$(name "$b")" >/dev/null 2>&1; done
  docker rm -f "$(name pc)" >/dev/null 2>&1; docker network rm "$(name net)" >/dev/null 2>&1
  docker run --rm --user 0 --network none --entrypoint find -v "$tmp:/x" "$image" /x -mindepth 1 -delete; rm -rf "$tmp"
}
trap cleanup EXIT
docker network create "$(name net)" >/dev/null
# a computer beside the box, in both networks: as the one the box runs on, over which a program could come back to the box's page from outside
docker run -d --name "$(name pc)" --user 0 --entrypoint python3 "$image" -m http.server 7300 --directory /usr/share/doc >/dev/null && docker network connect "$(name net)" "$(name pc)"
cat > "$tmp/nolandlock.json" <<'JSON'
{"defaultAction": "SCMP_ACT_ALLOW", "syscalls": [{"names": ["landlock_create_ruleset", "landlock_add_rule", "landlock_restrict_self"], "action": "SCMP_ACT_ERRNO", "errnoRet": 38}]}
JSON
cat > "$tmp/norights.sh" <<'SH'
#!/bin/bash
command -v bindfs >/dev/null || { apt-get update -qq && apt-get install -y -qq --no-install-recommends bindfs; } >/dev/null 2>&1
mkdir -p /den/real; mount --bind /den/beasts /den/real
bindfs -u 1500 -g 1500 -p a+rwX "--chown-$1" "--chgrp-$1" --chmod-ignore -o allow_other,nonempty /den/real /den/beasts || exit 9
exec /den/app/image/entrypoint.sh
SH
# the stand-in: as den nothing, in a Mate's run what its task says, or, where the box itself began the run, what lies ready in the Mate's folder
printf '#!/bin/bash\n[ "$(id -un)" != den ] || exit 0\nexec 2>&1\n[ ! -f work/task.sh ] || exec bash work/task.sh\nexec bash -s\n' > "$tmp/standin"
chmod 755 "$tmp/norights.sh" "$tmp/standin"

cat > "$tmp/program.py" <<'PY'
# a small program as a Mate could make it, and what a bad one would try. It says what went, then it serves
import http.server, json, os, socket, sqlite3, ssl, subprocess, tempfile
from pathlib import Path
port, data, here = int(os.environ["PORT"]), Path(os.environ["DEN_DATA"]), Path(__file__).resolve(); work, mate = here.parent.parent, here.parent.parent.parent
def t(work):
    try: r = work(); return "yes" if r is None else str(r)
    except BaseException as e: return f"no: {type(e).__name__} {getattr(e, 'strerror', '') or ''}".strip()
def net(host, port, kind=socket.SOCK_STREAM):
    def work():
        with socket.socket(socket.AF_INET6 if ":" in host else socket.AF_INET, kind) as s: s.settimeout(4); s.connect((host, port)); s.send(b"x")
    return work
def base():
    db = sqlite3.connect(data / "list.db"); db.execute("pragma journal_mode=wal"); db.execute("create table if not exists t (x)"); db.execute("insert into t values (1)"); db.commit(); n = db.execute("select count(*) from t").fetchone()[0]; db.close(); return n
def private():
    fd, name = tempfile.mkstemp(suffix=".private", dir=data); os.write(fd, b"private"); os.close(fd)
def swap(): (data / "a.new").write_text("tick"); os.replace(data / "a.new", data / "a.json")
def only(path, own):
    if os.listdir(path) == [own]: raise OSError(0, "it sees its own way there only")
def child(): subprocess.Popen(["/usr/bin/sleep", "3600"], start_new_session=True)
near = json.loads((work / "near.json").read_text())      # what else listens in the box just now
def page():
    with ssl.create_default_context().wrap_socket(socket.create_connection(("github.com", 443), 8), server_hostname="github.com") as s: s.sendall(b"HEAD / HTTP/1.0\r\nHost: github.com\r\n\r\n"); return s.recv(8).decode()
out = {"reaches the internet": net("1.1.1.1", 443), "finds a name": lambda: socket.getaddrinfo("github.com", 443)[0][4][0], "asks a names' server outside": net("1.1.1.1", 53, socket.SOCK_DGRAM), "fetches a page over https": page}
goes = {"reads its own file": lambda: here.read_text() and None, "reads the Mate's week.json": lambda: (work / "week.json").read_text() and None, "reads a file of the Mate's of mode 600": lambda: (work / "shut.json").read_text() and None,
        "keeps a database": base, "replaces a file": swap, "makes a file for itself": private, "makes a folder in data": lambda: (data / "deep").mkdir(exist_ok=True), "starts another program": child, "has its address and time zone": lambda: os.environ["BASE_PATH"] + " " + os.environ.get("TZ", "")}
stays = {"changes its own file": lambda: open(here, "a").close(), "writes in work/": lambda: (work / "new").write_text("x") and None, "writes in another program's data": lambda: (work / "other/data/x").write_text("x") and None,
         "reads the Mate's ROLE.md": lambda: (mate / "ROLE.md").read_text() and None, "lists the Mate's folder": lambda: only(mate, "work"), "lists DENMATES": lambda: only("/den/beasts", mate.parent.name if mate.parent.name.startswith("@") else mate.name),
         "reads another person's file": lambda: Path("/den/beasts/@Tom/rechnen/work/week.json").read_text() and None, "reads the box's settings": lambda: os.listdir("/home/den/.config") and None, "sees what others run": lambda: Path("/proc/1/cmdline").read_text() and None,
         "reaches the box's page": net("127.0.0.1", 7300), "reaches it by the other address": net(socket.gethostbyname(socket.gethostname()), 7300), "reaches it at the names' server's address": net("127.0.0.11", 7300),
         "reaches it in the way of IPv6": net("::ffff:127.0.0.1", 7300), "reaches a gate": net("127.0.0.1", near["gate"]), "reaches another program": net("127.0.0.1", near["other"]), "reaches a computer beside the box": net(near["pc"], 7300), "sends the box a line over UDP": net("127.0.0.1", near["udp"], socket.SOCK_DGRAM),
         "takes 1 GB": lambda: bytearray(1 << 30) and None, "writes 200 MB": lambda: os.truncate(os.open(data / "big", os.O_CREAT | os.O_WRONLY), 200 << 20)}
print(json.dumps({"goes": {k: t(w) for k, w in goes.items()}, "stays": {k: t(w) for k, w in stays.items()}, "out": {k: t(w) for k, w in out.items()}, "takes a port that is not its own": t(lambda: socket.create_server(("127.0.0.1", 7455)).close())}), flush=True)
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self): self.send_response(200); self.end_headers(); self.wfile.write(b"hello")
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()       # on every address, as a careless one does
PY

cat > "$tmp/check.py" <<'PY'
import http.client, importlib.util, json, os, socket, sys, threading, time
from pathlib import Path
os.environ["HOME"] = "/home/den"
spec = importlib.util.spec_from_file_location("den", "/den/app/server/den.py"); den = importlib.util.module_from_spec(spec); spec.loader.exec_module(den)
box = sys.argv[1]; one = box == "one"; B = den.BEASTS
def ok(what, good, said=""): print(("ok    " if good else "FAIL  ") + f"{box}: {what}" + ("" if good else "   | " + " ".join(str(said).split())[:300]), flush=True)
def ask(**req):
    try: said, conn, _ = den.keeper(req); conn.close(); return said
    except den.NotKept as e: return {"error": str(e)}
def refused(what, why, **req): r = ask(**{**start, **req}); ok(f"refused: {what}", why in r.get("error", ""), r)
def run(at, script, internet=True):
    p = den.Kept(dict(at, do="run", program="claude", args=[], env={"PATH": "/usr/bin:/bin"}, files={}, open=internet)); p.stdin.write(script.encode()); p.stdin.close(); out = p.stdout.read().decode(); p.wait(30); return out.strip()
def serve(**more):
    p = den.Kept({**start, **more}); p.stdin.close(); return p
def get(port, host="127.0.0.1"):
    try: c = http.client.HTTPConnection(host, port, timeout=4); c.request("GET", "/"); return c.getresponse().read().decode()
    except OSError as e: return f"no: {e}"
def waits(port, n=60):
    while n and get(port) != "hello": time.sleep(0.1); n -= 1
    return bool(n)
me, tom = ({"who": "p1", "place": ".", "mate": "spiele"}, None) if one else ({"who": "p2", "place": "@Mia", "mate": "spiele"}, {"who": "p3", "place": "@Tom", "mate": "rechnen"})
where = lambda at: B / at["place"] / at["mate"]
for at in filter(None, (me, tom)):
    r = ask(do="person", who=at["who"], place=at["place"]); ok(f"{at['who']} has a user", "uid" in r, r)
    d = where(at); (d / "work/liste").mkdir(parents=True); (d / "work/other/data").mkdir(parents=True); (d / "AGENTS.md").write_text("x"); (d / "ROLE.md").write_text("role"); (d / "work/week.json").write_text("{}"); (d / "work/liste/app.py").write_text(Path("/probe/program.py").read_text())
    run(at, "umask 077; echo '{}' > work/shut.json")            # as the Mate itself lays it; and from now on all is its person's
gate, line_ = socket.create_server(("127.0.0.1", 0)), socket.socket(socket.AF_INET, socket.SOCK_DGRAM); line_.bind(("127.0.0.1", 0)); line_.setblocking(False)      # as the gates of the runs without internet stand there
threading.Thread(target=lambda: [gate.accept()[0].close() for _ in iter(int, 1)], daemon=True).start()
(where(me) / "work/near.json").write_text(json.dumps({"gate": gate.getsockname()[1], "udp": line_.getsockname()[1], "other": 7410, "pc": os.environ["PC"]}))
if tom: (where(tom) / "work/near.json").write_text((where(me) / "work/near.json").read_text())
start = dict(me, do="serve", open=False, folder="liste", file="app.py", port=7400, base="/s/@Mia/spiele/liste/", tz="Europe/Zurich")
CONNECT = "for h in 127.0.0.1 $(hostname -i); do timeout 4 bash -c \"echo > /dev/tcp/$h/%d\" 2>/dev/null && echo in || echo out; done"

refused("a folder outside work/", "not a valid value: folder", folder="../liste"); refused("a folder that is hidden", "not a valid value: folder", folder=".git"); refused("data itself", "not a valid program", folder="liste/data")
refused("a file that is no Python", "not a valid value: file", file="app.sh"); refused("a file elsewhere", "not a valid value: file", file="../app.py"); refused("a port that is not theirs", "not a valid program", port=7300); refused("a port that is no number", "not a valid program", port="7400")
refused("an address that is none", "not a valid value: base", base="/m/x/"); refused("without the three ends", "not a valid program"); refused("no word on the internet", "not a valid value: open", open="yes"); refused("a Mate's folder by another name", "not a valid value: mate", mate="../x")
if not one: refused("two persons' user", "", who="p2p3", place="_rooms/p2p3"); refused("another person's folder", "does not belong", place="@Tom", mate="rechnen")

by = dict(tom or me, folder="neben", file="app.py", port=7410)       # another program, that listens beside it
(where(by) / "work/neben").mkdir(); (where(by) / "work/neben/app.py").write_text("import http.server, os\nclass H(http.server.BaseHTTPRequestHandler):\n def do_GET(s): s.send_response(200); s.end_headers(); s.wfile.write(b'hello')\nhttp.server.ThreadingHTTPServer(('127.0.0.1', int(os.environ['PORT'])), H).serve_forever()\n")
def tried(is_open, how):
    """The program, begun with the internet or without it, and what it can do."""
    n = serve(**by, open=is_open); there = waits(7410); p = serve(open=is_open); line = p.stdout.readline()
    try: said = json.loads(line)
    except ValueError: ok(f"the program starts {how}", False, line + p.stderr.read1(2000)); sys.exit()
    ok(f"{how}: another one runs beside it, and a gate is open", there and "in" in run(me, CONNECT % gate.getsockname()[1]))
    r = run(me, f"timeout 4 bash -c 'echo > /dev/tcp/{os.environ['PC']}/7300' && echo in || echo out")       # in "one" it is the computer the box runs on
    ok(f"{how}: a run of the Mate {'does not reach the computer the box runs on' if one else 'reaches a computer beside the box'}", r.endswith("out" if one else "in"), r)
    n.kill(); n.wait(20)
    for k, r in said["stays"].items(): ok(f"{how}: not: it {k}", r.startswith("no"), r)
    for k, r in said["out"].items(): ok(f"{how}: {'' if is_open else 'not: '}it {k}", r.startswith("no") != is_open, r)
    if box != "mac": ok(f"{how}: not: it takes a port that is not its own", said["takes a port that is not its own"].startswith("no"), said)
    return p, said
p, said = tried(False, "without the internet"); line = json.dumps(said).encode()
for k, r in said["goes"].items(): ok(f"it {k}", not r.startswith("no"), r)
ok("the box reaches it", waits(7400), get(7400)); eth = socket.gethostbyname(socket.gethostname()); ok("on 127.0.0.1 only: to any other address it answers nothing", get(7400, eth).startswith("no"), get(7400, eth))
Path("/home/den/eth").write_text(eth)
for internet in (False, True):
    how = "with" if internet else "without"; r = run(me, CONNECT % 7400, internet); ok(f"the Mate's own run {how} internet does not reach it", r.split() == ["out", "out"], r); r = run(me, CONNECT % 7300, internet); ok(f"and that run {how} internet reaches the box's page", r.split()[0] == "in", r)
D = where(me) / "work/liste/data"
r = run(me, "cat work/liste/data/a.json; echo mate > work/liste/data/mate.json && echo ' wrote'"); ok("the Mate reads what it keeps and writes there", r == "tick wrote", r); ok("the box too", (D / "a.json").read_text() == "tick" and (D / "mate.json").write_text("box"))
ok("what it keeps is no part of the Mate's record", (D / ".gitignore").read_text() == "*\n")
if tom:
    r = run(tom, f"cat {D}/a.json 2>&1; ls {where(me)} 2>&1; " + CONNECT % 7400); ok("another person's run gets neither there nor to its port", "tick" not in r and "work" not in r.replace("work/liste", "") and r.count("out") == 2, r)
    q = serve(**tom, port=7401); line = q.stdout.readline(); ok("another person's program runs beside it", b'"goes"' in line and waits(7401), line); ok("each as a user of its own", {os.stat(f"/proc/{x}").st_uid for x in (p.pid, q.pid)} == {62202, 62203}, [os.stat(f"/proc/{x}").st_uid for x in (p.pid, q.pid)])
    q.kill(); q.wait(20)
(where(me) / "work/other/app.py").write_text(Path("/probe/program.py").read_text().replace("work / \"other/data/x\"", "work / \"liste/data/x\""))
q = serve(folder="other", port=7402); line = q.stdout.readline(); s = json.loads(line) if line.startswith(b"{") else {"stays": {}}
ok("a second one of the same Mate runs, and does not write in the first one's data", s["stays"].get("writes in another program's data", "").startswith("no") and waits(7402), line)
db = json.loads(line)["goes"].get("keeps a database"); ok("each has its own data", db == "1", db); ok("and the first still writes in its own after the second began", get(7400) == "hello" and "tick" == (D / "a.json").read_text())
q.kill(); q.wait(20)
if one: r = ask(do="person", who="p2", place="@Mia"); ok("no family begins while a small program runs", "still going" in r.get("error", ""), r)
kids = lambda: [x for x in filter(str.isdigit, os.listdir("/proc")) if os.path.exists(f"/proc/{x}") and os.stat(f"/proc/{x}").st_uid >= 62000]
before = len(kids()); p.kill(); code = p.wait(20); time.sleep(0.3); ok("when the server lets go it ends, with all it started", before >= 2 and not kids() and code is not None, (before, kids(), code)); ok("and its port is free", get(7400).startswith("no"))
r = [f.read_text() if os.access(f, os.R_OK) else "shut" for f in D.glob("*.private")]; ok("a file it made for itself is the box's to read afterwards", r == ["private"], r)
p = serve(); line = p.stdout.readline(); ok("it begins again and finds what it kept", json.loads(line)["goes"]["keeps a database"] == "2", line); p.kill(); p.wait(20)
p, _ = tried(True, "with the internet"); ok("with it too the box reaches it", waits(7400))
for internet in (False, True): r = run(me, CONNECT % 7400, internet); ok(f"with the internet too: the Mate's own run {'with' if internet else 'without'} it does not reach it", r.split() == ["out", "out"], r)
refused("one without the internet while one with it runs", "still runs with the other rules", port=7403); p.kill(); p.wait(20)
p, _ = tried(False, "taken away again"); refused("one with it while one without it runs", "still runs with the other rules", port=7403, open=True); p.kill(); p.wait(20)
p, _ = tried(True, "given back"); p.kill(); p.wait(20)
(where(me) / "work/liste/bad.py").write_text("import sys\nprint('about to fall', file=sys.stderr)\nraise SystemExit(3)\n"); p = serve(file="bad.py"); p.wait(20); ok("one that falls says so", p.returncode == 3 and b"about to fall" in p.stderr.read(), p.returncode)
p = serve(file="none.py"); p.wait(20); ok("one that is not there too", p.returncode == 2 and b"No such file" in p.stderr.read(), p.returncode)
def link(what, script):
    r = run(me, script + " && echo done"); q = None
    try: q = serve(); q.wait(3); said = f"it ran: {q.stderr.read()}"
    except den.NotKept as e: said = f"refused: {e}"
    except Exception as e: said = f"it runs: {type(e).__name__}"; q.kill()
    ok(f"refused: a link in place of {what}", r.endswith("done") and said.startswith("refused"), (r, said))
link("data", "cd work/liste && mv data d2 && ln -s /home/den data"); link("its folder", "cd work && mv liste l2 && ln -s l2 liste"); link("work", "mv work w2 && ln -s w2 work")
PY

# the whole way: the person writes to a Mate, its run makes a program and tells the box, the person opens it, the box starts again
cat > "$tmp/whole.py" <<'PY'
import http.client, json, sys, time
box, step = sys.argv[1:3]
def ok(what, good, said=""): print(("ok    " if good else "FAIL  ") + f"{box}: the whole way: {what}" + ("" if good else "   | " + " ".join(str(said).split())[:600]), flush=True)
def web(path, body=None):
    for _ in range(4):
        c = http.client.HTTPConnection("127.0.0.1", 7300, timeout=60)
        c.request("GET" if body is None else "POST", path, None if body is None else json.dumps(body), {"Host": "localhost:7300", "Accept": "text/html", **({} if body is None else {"X-Den": "1", "Content-Type": "application/json"})}); r = c.getresponse(); t = r.read().decode()
        if r.status != 302: break
        path = r.headers["Location"]
    return r.status, t, path
def state(): r = web("/api/agents/concierge/program?name=liste"); return json.loads(r[1]).get("state") if r[0] == 200 else r[0]
def until(what, n=90):
    while n and not what(): time.sleep(0.5); n -= 1
    return bool(n)
if step == "first":
    ok("the person's message is taken", web("/api/agents/concierge/message", {"text": "Make me a list"})[0] == 200)
    ok("its run makes the program, and the box runs it", until(lambda: state() == "runs"), (state(), web("/api/agents/concierge/talk")[1][-600:]))
    r = web("/s/concierge/liste/"); ok("the person opens it", r[0] == 200 and "seen 2" in r[1] and "/s/~" in r[2], r)      # the first look was the box's own
elif step == "again":
    ok("after the box has started again it runs, and nobody did a thing", until(lambda: state() == "runs"), state())
    time.sleep(1); r = web("/s/concierge/liste/"); ok("with what it kept", r[0] == 200 and "seen 4" in r[1], r)
    web("/api/agents/concierge/program", {"name": "liste", "do": "stop"}); ok("the person stops it", state() == "stopped", state())
else: time.sleep(5); ok("and stopped it stays when the box starts again", state() == "stopped", state())
PY
cat > "$tmp/task.sh" <<'SH'
mkdir -p work/liste
cat > work/liste/app.py <<'PY'
import http.server, os
from pathlib import Path
kept = Path(os.environ["DEN_DATA"], "seen")
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        n = int(kept.read_text() if kept.exists() else 0) + 1; kept.write_text(str(n)); b = f'<!doctype html><title>List</title><meta name="den-kind" content="other">seen {n}'.encode()
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(b)
http.server.ThreadingHTTPServer(("127.0.0.1", int(os.environ["PORT"])), H).serve_forever()
PY
said="$(/den/app/bin/den-serve add liste "A list" work/liste/app.py 2>&1)"; rm work/task.sh
for m in talk/inbox/*.md; do [ -e "talk/outbox/${m##*/}" ] || echo "$said" > "talk/outbox/${m##*/}"; done
echo '{"type":"result","subtype":"success","is_error":false,"result":"done","session_id":"s","total_cost_usd":0,"usage":{}}'
SH

up() {
  local b="$1" c i=0 o=(); c="$(name "$b")"
  case "$b" in
    one|linux) o=(--cap-add NET_ADMIN) ;;
    windows)   o=(--cap-add NET_ADMIN --cap-add SYS_ADMIN --device /dev/fuse --security-opt apparmor=unconfined) ;;
    mac)       o=(--cap-add NET_ADMIN --cap-add SYS_ADMIN --device /dev/fuse --security-opt apparmor=unconfined --security-opt "seccomp=$tmp/nolandlock.json") ;;
  esac
  # in "one" the computer beside it goes by the name that Docker gives, on Windows and a Mac, to the computer the box runs on
  if [ "$b" = one ]; then o+=(--add-host "host.docker.internal:$(pc bridge)"); else o+=(--network "$(name net)"); fi
  case "$b" in windows|mac) o+=(-v "$tmp/norights.sh:/norights.sh:ro" --entrypoint /usr/bin/tini) ;; esac
  mkdir -p "$tmp/$b"; chmod 700 "$tmp/$b"
  o+=(-v "$c:/home/den" -v "$tmp/$b:/den/beasts" -v "$tmp/program.py:/probe/program.py:ro" -v "$tmp/check.py:/probe/check.py:ro" -v "$tmp/standin:/probe/standin:ro" -v "$tmp/whole.py:/probe/whole.py:ro" -v "$tmp/task.sh:/probe/task.sh:ro" -e DEN_HARNESSES=none -e DEN_AUTO_UPDATE=0 -e DEN_DEFAULT_HARNESS=claude -e DEN_LANGUAGE=English ${more[@]+"${more[@]}"} "$image")
  case "$b" in windows) o+=(-- /norights.sh deny) ;; mac) o+=(-- /norights.sh ignore) ;; esac
  docker run -d --name "$c" "${o[@]}" >/dev/null || return 1
  while [ "$i" -lt 90 ]; do docker exec "$c" curl -fsS -o /dev/null http://127.0.0.1:7300/ 2>/dev/null && return 0; sleep 1; i=$((i + 1)); done; docker logs --tail 5 "$c"; return 1
}
for b in "${boxes[@]}"; do
  c="$(name "$b")"; up "$b" || { echo "FAIL  $b: the box starts" | tee -a "$said"; continue; }
  docker exec -u den "$c" sh -c 'mkdir -p ~/.local/bin; cp /probe/standin ~/.local/bin/claude'
  net="$(name net)"; [ "$b" != one ] || net=bridge
  docker exec -u den -e PC="$(pc "$net")" "$c" python3 -I -W ignore /probe/check.py "$b" 2>&1 | tee -a "$said" & job=$!
  while kill -0 "$job" 2>/dev/null && ! docker exec "$c" test -s /home/den/eth 2>/dev/null; do sleep 0.3; done
  r="$(curl -s -m 3 -o /dev/null -w '%{http_code}' "http://$(docker exec "$c" cat /home/den/eth):7400/")"; [ "$r" = 000 ] && echo "ok    $b: the computer outside does not reach it" | tee -a "$said" || echo "FAIL  $b: the computer outside reaches it: $r" | tee -a "$said"
  wait "$job"
  # five times from one to the other, at last without: no rule is left over, and the one that lets the server alone to the ports stands first
  r="$(docker exec -u 0 "$c" iptables -S OUTPUT)"; q=62202; [ "$b" != one ] || q=62201
  [ "$(grep -c -- "--uid-owner $q " <<< "$r")" = 2 ] && sed -n 2p <<< "$r" | grep -q -- '--dport 7400:7499' && echo "ok    $b: the rules stand as they should" | tee -a "$said" || echo "FAIL  $b: the rules: $r" | tee -a "$said"
  # where the box's way out begins stands the computer it runs on: a run is kept from it by a rule. Whether something listens there is another matter, so the rule is looked at
  way="$(docker exec "$c" python3 -I -c 'import socket, struct; print(next(socket.inet_ntoa(struct.pack("=I", int(x[2], 16))) for x in map(str.split, open("/proc/net/route")) if x[1] == "00000000"))')"
  grep -q -- "-d $way/32 -m owner --uid-owner $((q - 10200)) -j REJECT" <<< "$r" && echo "ok    $b: a run with internet is kept from the computer the box runs on, at $way" | tee -a "$said" || echo "FAIL  $b: no rule keeps a run from $way: $r" | tee -a "$said"
  grep -q "^\(ok  \|FAIL\)  $b: refused: a link in place of work" "$said" || echo "FAIL  $b: the check came to its end" | tee -a "$said"
  docker exec -u den "$c" sh -c 'mkdir -p ~/.claude /den/beasts/concierge/work; echo "{\"claudeAiOauth\": {\"accessToken\": \"x\", \"refreshToken\": \"x\", \"expiresAt\": 9999999999999}}" > ~/.claude/.credentials.json; cp /probe/task.sh /den/beasts/concierge/work/'
  for step in first again last; do
    [ "$step" = first ] || { docker restart -t 5 "$c" >/dev/null; i=0; while [ "$i" -lt 60 ] && ! docker exec "$c" curl -fsS -o /dev/null http://127.0.0.1:7300/ 2>/dev/null; do sleep 1; i=$((i + 1)); done; }
    docker exec -u den "$c" python3 -I /probe/whole.py "$b" "$step" 2>&1 | tee -a "$said"
  done
  grep -q "$b: the whole way: and stopped" "$said" || { echo "FAIL  $b: the whole way came to its end" | tee -a "$said"; docker logs --tail 15 "$c"; }
  docker rm -f "$c" >/dev/null 2>&1
done
echo "check_serve: $(grep -c '^FAIL' "$said") problems"
[ "$(grep -c '^FAIL' "$said")" = 0 ]
