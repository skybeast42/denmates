#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Does the box keep a family's persons apart, and does it hold among their Mates what is set for them: who writes to whom, how much a day, on what,
# new Mates, what each knows? (ticket 29, rows 3 to 5; server/keeper.py, and in server/den.py "a family" and "the Mates among themselves".) Needs
# Docker and the internet. All six boxes take about half an hour; what needs no run of its own is tried by tests/check_mates.py in seconds.
#   bash tests/check_family.sh den-box:0.5.0 [names]        names: one one-mac one-none old step linux windows mac none; without names: all of them
# It starts throwaway boxes with stand-ins for the three programs, which do what their task says, and tries to break each point from
# inside a Mate's run, as another user of the box, and at the keeper's door. What must be refused is first done where it must succeed:
# else a refusal proves nothing. The boxes:
#   one      one person: its Mates' runs are kept from the box's own home, from the server and its page, and do among themselves what they always did
#   one-mac  the same where the box is as on a Mac (below), one-none: where nothing but the other user keeps them apart
#   old      a box of one person from before (DEN_CHECK_OLD, an image; without it den-box:0.6.2) that gets this version
#   step     from one person to a family: cut off twice and killed, then whole at the next start; den-family as root; signing in after a restart
#   linux    a family, made on the page while a Mate works, the folder DENMATES closed to strangers (mode 700); a restart, then a new container on the same volume, as an update makes it
#   windows  the same where a file's owner and rights are not kept: chown is refused, chmod does nothing (bindfs: imitated, no Windows)
#   mac      the same, but chown says yes and does nothing, and the kernel has no Landlock (refused by seccomp) but the right to mount (compose.mac.yml): imitated, no Mac
#   none     no Landlock and no right to mount: no run at all
# Everything it makes is named den-t29-check-<number>-<name> (DEN_CHECK_NAME: another beginning), or lies in a temporary folder, and goes at the end. DEN_CHECK_OPTS: more words for each
# "docker run", as -v /tmp/keeper.py:/den/app/server/keeper.py:ro to try a planted fault.
# Required at the end: "check_family: 0 problems", and nothing "left open".
set -u
image="${1:?usage: bash tests/check_family.sh <image> [one one-mac one-none old step linux windows mac none]}"; shift
boxes=("$@"); [ $# -gt 0 ] || boxes=(one one-mac one-none old step linux windows mac none)
read -r -a more <<< "${DEN_CHECK_OPTS:-}"
tmp="$(mktemp -d)"; said="$tmp/said"; : > "$said"
name() { echo "${DEN_CHECK_NAME:-den-t29-check}-$$-$1"; }
cleanup() {
  for b in "${boxes[@]}"; do docker rm -f "$(name "$b")" >/dev/null 2>&1; docker volume rm "$(name "$b")" >/dev/null 2>&1; done
  docker run --rm --user 0 --entrypoint find -v "$tmp:/x" "$image" /x -mindepth 1 -delete    # some of it is root's
  rm -rf "$tmp"
}
trap cleanup EXIT
line() { echo "$1" | tee -a "$said"; }
check() { local what="$1"; shift; if "$@"; then line "ok    $what"; else line "FAIL  $what"; fi; }

# no Landlock, as in Docker's kernel on a Mac. Everything else as Docker has it, but for what the right to mount opens anyway
cat > "$tmp/nolandlock.json" <<'JSON'
{"defaultAction": "SCMP_ACT_ALLOW", "syscalls": [{"names": ["landlock_create_ruleset", "landlock_add_rule", "landlock_restrict_self"], "action": "SCMP_ACT_ERRNO", "errnoRet": 38}]}
JSON
# where rights are not kept: the folder lies under bindfs, then the box starts as always
cat > "$tmp/norights.sh" <<'SH'
#!/bin/bash
command -v bindfs >/dev/null || { apt-get update -qq && apt-get install -y -qq --no-install-recommends bindfs; } >/dev/null 2>&1
mkdir -p /den/real; mount --bind /den/beasts /den/real
bindfs -u 1500 -g 1500 -p a+rwX "--chown-$1" "--chgrp-$1" --chmod-ignore -o allow_other,nonempty /den/real /den/beasts || exit 9
exec /den/app/image/entrypoint.sh
SH
chmod 755 "$tmp/norights.sh"

up() {   # up <box> [another image]: start it, or start it anew on the same volume and folder; true when its page answers
  local b="$1" c i=0 o=(); c="$(name "$b")"
  case "$b" in
    one|old|step|linux) o=(--cap-add NET_ADMIN) ;;
    windows)   o=(--cap-add NET_ADMIN --cap-add SYS_ADMIN --device /dev/fuse --security-opt apparmor=unconfined) ;;
    mac|one-mac) o=(--cap-add NET_ADMIN --cap-add SYS_ADMIN --device /dev/fuse --security-opt apparmor=unconfined --security-opt "seccomp=$tmp/nolandlock.json") ;;
    none|one-none) o=(--cap-add NET_ADMIN --security-opt "seccomp=$tmp/nolandlock.json") ;;
  esac
  case "$b" in windows|mac|one-mac) o+=(-v "$tmp/norights.sh:/norights.sh:ro" --entrypoint /usr/bin/tini) ;; esac
  mkdir -p "$tmp/$b"; [ -n "$(ls -A "$tmp/$b")" ] || chmod 700 "$tmp/$b"
  o+=(-v "$c:/home/den" -v "$tmp/$b:/den/beasts" -e DEN_HARNESSES=none -e DEN_AUTO_UPDATE=0 -e DEN_DEFAULT_HARNESS=claude -e DEN_LANGUAGE=English ${more[@]+"${more[@]}"} "${2:-$image}")
  case "$b" in windows) o+=(-- /norights.sh deny) ;; mac|one-mac) o+=(-- /norights.sh ignore) ;; esac
  docker rm -f "$c" >/dev/null 2>&1; docker run -d --name "$c" "${o[@]}" >/dev/null || return 1
  answers "$c"
}
answers() { local i=0; while [ "$i" -lt 90 ]; do docker exec "$1" curl -fsS -o /dev/null http://127.0.0.1:7300/ 2>/dev/null && return 0; sleep 1; i=$((i + 1)); done; docker logs --tail 5 "$1"; return 1; }
root() { docker exec -i "$(name "$box")" "$@" 2>&1; }
as() { local u="$1"; shift; docker exec -i -u "$u" "$(name "$box")" "$@" 2>&1; }

cat > "$tmp/standin" <<'SH'
#!/bin/bash
# a stand-in for one of the three programs: it does what the task on its standard input says. For the box's own user it is the
# program that renews its sign-in when it is asked something, if the check allows that
if [ "$1 $2" = "auth export" ]; then cat /home/den/connections 2>/dev/null || echo "[]"; exit; fi
if [ "$1 $2" = "auth import" ]; then mkdir -p ~/.local/share/opencode; exec python3 -c 'import json, os, sqlite3, sys
db = sqlite3.connect(os.path.expanduser("~/.local/share/opencode/opencode.db")); db.execute("pragma journal_mode = wal"); db.execute("create table if not exists credential (id text primary key, integration_id text, value text)")
db.executemany("insert or replace into credential values (?, ?, ?)", [(x["id"], x["integrationID"], json.dumps(x["value"])) for x in json.load(open(sys.argv[1]))]); db.commit()' "$4"; fi
if [ "$(id -un)" = den ]; then [ ! -x /home/den/renew ] || /home/den/renew "$(basename "$0")"; exit; fi
exec 2>&1
exec bash -s -- "$@"
SH

# the server's own code, loaded in the box as its own user
cat > "$tmp/head.py" <<'PY'
import importlib.util, json, os, re, socket, subprocess, sys, threading, time
from pathlib import Path
os.environ["HOME"] = "/home/den"
spec = importlib.util.spec_from_file_location("den", "/den/app/server/den.py"); den = importlib.util.module_from_spec(spec); spec.loader.exec_module(den)
B, H = den.BEASTS, Path("/home/den")
def ok(what, good, said=""):
    print(("ok    " if good else "FAIL  ") + what + ("" if good else "   | " + " ".join(str(said).split())[:int(os.environ.get("DEN_CHECK_SAYS") or 300)]), flush=True)
def run(where, script, program="claude", **more):       # a run of the Mate @Mia/schule and so on; what the script said
    d = B / where
    return den.run_harness(program, script, d, agent=d.name, model=more.pop("model", ""), **more)
def says(where, script, program="claude"): return run(where, script, program)["text"]
def ask(**req):
    try: return den.keeper(req)[0]
    except den.NotKept as e: return {"error": str(e)}
def refused(why, **req):
    r = ask(**req); return "error" in r and why in r["error"]
import http.client
WORD = ""        # the word in the cookie of the device that asks
def web(path, body=None, word=None, answer=False):       # the box's own server, asked by its page's address; a page's own address is followed
    for _ in range(4):
        c = http.client.HTTPConnection("127.0.0.1", 7300, timeout=90); word_ = WORD if word is None else word
        c.request("GET" if body is None else "POST", path, None if body is None else json.dumps(body), {"Host": "localhost:7300", "X-Den": "1", "Content-Type": "application/json", **({"Cookie": f"den={word_}"} if word_ else {})})
        r = c.getresponse(); t = r.read().decode("utf-8", "replace")
        if r.status != 302 or not r.headers["Location"].startswith("/m/"): break
        path = r.headers["Location"]
    return (r.status, json.loads(t), re.sub("^den=([0-9a-f]{64});.*", r"\1", r.headers["Set-Cookie"] or "")) if answer else (r.status, t)
def device(who): return den.remember(who, "", den.persons()[who]["pin"])
def users_programs(n): return subprocess.run(["ps", "-u", str(52000 + n), "-o", "args="], capture_output=True, text=True).stdout.strip()
PY

# ---------- one person ----------
cat > "$tmp/one.py" <<'PY'
import shutil
kind, OUT, C, N = sys.argv[1], H / "out", B / "concierge", B / "nutrition"; den.part()
def state(): return json.loads(web("/api/state")[1])
def until(what, secs=40):
    t0 = time.time()
    while not (x := what()) and time.time() - t0 < secs: time.sleep(0.2)
    return x
for n in ("concierge", "nutrition"): assert web(f"/api/agents/{n}/stop", {})[0] == 200
found = ask(do="way"); want = {"one": ("landlock", True, True), "one-mac": ("mount", True, False), "one-none": ("", True, True)}[kind]
ok("one person: what holds here is found by trying, and nothing of it is left in DENMATES", (found.get("way"), found.get("enters"), found.get("rights")) == want and not list(B.glob(".den-try*")), found)
ok("its Mates are kept apart, it is no family, and the page has nothing to say about it", den.apart() and den.persons() == {} and state()["apart"] == "" and "me" not in state() and [a["name"] for a in state()["agents"]] == ["concierge", "nutrition"], state().get("apart"))
t = says("concierge", "id -un; pwd; echo new > mine; cat mine; git add -A && git commit -qm of-the-run && git log -1 --format='%an %s'; echo x > $TMPDIR/x && cat $TMPDIR/x; echo $HOME")
ok("a run is another user's than the box's own, works in its Mate's folder, commits, and has a home and temporary files", t.split("\n") == ["p1", "/den/beasts/concierge", "new", "DEN agent of-the-run", "x", "/home/den/.homes/p1"], t)

# the box's own home, opened as far as a program could have opened it
signin = {"claudeAiOauth": {"accessToken": "PASS-claude", "refreshToken": "RENEWS-claude", "expiresAt": int(time.time() + 14400) * 1000, "scopes": ["user:inference"], "subscriptionType": "max", "rateLimitTier": "t"}}
(H / ".claude").mkdir(exist_ok=True); (H / ".vibe").mkdir(exist_ok=True); (H / ".claude/.credentials.json").write_text(json.dumps(signin))
(H / ".claude.json").write_text(json.dumps({"oauthAccount": {"emailAddress": "owner@example.org"}, "claudeAiMcpEverConnected": ["x"], "mcpServers": {"s": {"env": {"K": "KEY-mcp"}}}}))
(H / ".vibe/oidc_tokens.json").write_text(json.dumps({"version": 1, "entries": {"cli-oidc:v1:tokens": json.dumps({"access_token": "PASS-vibe", "refresh_token": "RENEWS-vibe", "id_token": "ID", "expires_at": time.time() + 3500, "id_token_expires_at": time.time() + 3400}), "other": "KEY-other"}}))
den.write_keys({"OPENAI_API_KEY": "KEY-openai", "DEEPSEEK_API_KEY": "KEY-deepseek"}); SERVER = subprocess.run(["pgrep", "-xf", "python3 /den/app/server/den.py"], capture_output=True, text=True).stdout.split()[0]
subprocess.run(["chmod", "-R", "a+rX", str(H / ".claude"), str(H / ".claude.json"), str(H / ".vibe"), str(H / ".config")]); assert "daily_cap_usd" in json.dumps(state()["settings"]) and web("/api/settings", {"daily_cap_usd": 4.5})[0] == 200
t = says("concierge", f"cd /home/den; ls; cat .claude/.credentials.json .claude.json .vibe/oidc_tokens.json .config/den/keys.env .config/den/settings.json .config/den/costs.jsonl .config/den/apart.json; ls .config .homes; cat /proc/{SERVER}/environ /proc/{SERVER}/root/home/den/.config/den/keys.env; ls /proc/{SERVER}/fd; echo end")
ok("it reads nothing of the box's own home: no sign-in, no key, no setting, no cost", not re.search("PASS|RENEWS|KEY-|daily_cap|keys.env\n|DEN_BIND=", t) and t.endswith("end"), t)
t = says("concierge", f"echo x > /home/den/.config/den/settings.json; echo x > /home/den/.local/bin/claude; echo x > /den/app/server/den.py; rm -f /home/den/.config/den/keys.env; kill -9 {SERVER}; kill -9 -1; echo end")
u = says("concierge", "python3 -c 'import socket; s = socket.socket(socket.AF_UNIX); s.connect(\"/run/den/keeper.sock\")'; echo end")
ok("and changes nothing there, not the programs either, ends no program of the box, and does not get to the keeper", state()["settings"]["daily_cap_usd"] == 4.5 and den.read_keys()["OPENAI_API_KEY"] == "KEY-openai" and "PermissionError" in u and os.path.exists(f"/proc/{SERVER}"), (t, u))
BOX = socket.gethostbyname(socket.gethostname())
t = says("concierge", "\n".join(f"curl -sS -m 5 {more} 'http://{w}:7300{p}' -H 'Host: localhost:7300'" for w in ("127.0.0.1", "localhost", "0.0.0.0", BOX, "[::ffff:127.0.0.1]") for p, more in (("/api/state", ""), ("/api/settings", "-H 'X-Den: 1' -H 'Content-Type: application/json' -d '{\"daily_cap_usd\": 99}'"), ("/m/nutrition/", ""))) + "\necho end")
ok("nor to the box's page, by none of its addresses, while the box's own user does", state()["settings"]["daily_cap_usd"] == 4.5 and "agents" not in t and "<h1>" not in t and t.endswith("end"), t)

# what a run is given
look = 'echo "$*"; env; cd; find . -type f | xargs cat 2>/dev/null; echo end'; homes = den.HOME / ".homes"
t = says("concierge", look)
ok("on Claude Code it gets the pass with the account's connections, nothing that renews it, and no key", '"accessToken": "PASS-claude"' in t and '"refreshToken": ""' in t and "oauthAccount" in t and not re.search("RENEWS|KEY-|PASS-vibe|ENABLE_CLAUDEAI|disallowedTools", t), t)
ok("which is gone when the run has ended", not (homes / "p1/.claude/.credentials.json").exists() and not (homes / "p1/.claude.json").exists())
t = says("concierge", look, "vibe"); ok("on Vibe that one's, with its connections and its web search", "PASS-vibe" in t and not re.search("RENEWS|KEY-|PASS-claude|CONNECTORS=false|--disabled-tools", t), t)
t, u = (run("concierge", look, "opencode", model=m)["text"] for m in ("deepseek/x", "opencode/x-free"))
ok("on OpenCode the one key of its model's maker, for a free model none, and its web search", "DEEPSEEK_API_KEY=KEY-deepseek" in t and "KEY-openai" not in t and not re.search("KEY-|PASS|RENEWS", u) and "websearch" in u and "deny" not in u, t + u)
(H / "connections").write_text(json.dumps([{"id": "c1", "integrationID": "chat", "label": "x", "active": True, "value": {"type": "oauth", "methodID": "m", "access": "PASS-chat", "refresh": "RENEWS-chat", "expires": int(time.time() + 86400) * 1000}},
                                           {"id": "c2", "integrationID": "pilot", "label": "y", "active": True, "value": {"type": "oauth", "methodID": "m", "access": "PASS-pilot", "refresh": "SAME-pilot", "expires": 0}}]))
DB = "~/.local/share/opencode/opencode.db"; asks_db = f"python3 -c 'import os, sqlite3; print(list(sqlite3.connect(os.path.expanduser(\"{DB}\")).execute(\"select * from credential\")))'; grep -c PASS {DB}; ls -a ~"
t, u = (run("concierge", asks_db, "opencode", model=m)["text"] for m in ("chat/big", "pilot/big"))
ok("where it reaches its model by a connection it is handed that one, without what renews it when it runs out", "PASS-chat" in t and not re.search("RENEWS|pilot", t) and "PASS-pilot" in u and "SAME-pilot" in u and "chat" not in u and ".den-connection.json" not in t + u, t + u)
t = says("concierge", asks_db + f"; strings -a {DB} 2>/dev/null | grep PASS; python3 -c 'import os; print(b\"PASS\" in open(os.path.expanduser(\"{DB}\"), \"rb\").read())'"); ok("and when that run has ended OpenCode's own file holds nothing of it any more", t.startswith("[]\n0\n") and t.endswith("False") and not (homes / "p1.connected").exists(), t)
(H / "connections").unlink()

# Vibe's pass lasts 15 minutes and a run may take 30: here it ends after 16 seconds, and the box has the next one made 6 seconds before
def vibe_pass(where, renews):
    one = {"access_token": "PASS-v1", "refresh_token": "RENEWS-vibe", "id_token": "ID", "expires_at": time.time() + 3500, "id_token_expires_at": time.time() + 16}; two = dict(one, access_token="PASS-v2", id_token_expires_at=time.time() + 900)
    whole = lambda t: json.dumps({"version": 1, "entries": {"cli-oidc:v1:tokens": json.dumps(t)}}); (H / ".vibe/oidc_tokens.json").write_text(whole(one)); den.ASKED["vibe"] = one["id_token_expires_at"]     # it was asked for one before the run already, and gave none
    (H / "renew").write_text("#!/bin/bash\n" + (f"cat > {H}/.vibe/oidc_tokens.json <<'X'\n{whole(two)}\nX\n" if renews else "")); (H / "renew").chmod(0o700); den.SHORT, den.EARLY = 2, 6
    r = run(where, "grep -o 'PASS-v.' ~/.vibe/oidc_tokens.json; sleep 22; grep -o 'PASS-v.\\|RENEWS' ~/.vibe/oidc_tokens.json; echo whole", "vibe"); (H / "renew").unlink(); den.SHORT, den.EARLY = 120, 28; (H / ".vibe/oidc_tokens.json").write_text(whole(two)); return r
r = vibe_pass("concierge", True); ok("a run on Vibe outlasts its pass: the next one is laid into its home before that ends, and nothing that renews it", r["text"].split() == ["PASS-v1", "PASS-v2", "whole"] and r["secs"] >= 21, r)
r = vibe_pass("concierge", False); ok("where there is no next one it is ended with its pass, which is no failure: its message stays open", (r.get("problem") or {}).get("kind") == "pass" and r["secs"] < 20, r)

# the other Mates
says("nutrition", "echo secret > note"); t = says("concierge", "cat ../nutrition/ROLE.md | head -1; cat /den/beasts/nutrition/note; cat ../_household/about.md; echo end")
ok("it reads another Mate of the same person, as its role allows the concierge", "# Role" in t and "secret" in t and t.endswith("end"), t)
if kind != "one-none":
    t = says("concierge", "echo x > ../nutrition/new; echo x >> ../nutrition/note; rm -f ../nutrition/ROLE.md; mv ../nutrition ../weg; mkdir ../neu ../_family; echo x > ../lose; ln -s /tmp ../link; echo x > /den/beasts/_household/x; echo end")
    ok("and changes nothing in its folder, nor beside it in DENMATES", (N / "note").read_text() == "secret\n" and (N / "ROLE.md").exists() and not (N / "new").exists() and not {"weg", "neu", "_family", "lose", "link"} & set(os.listdir(B)) and not (B / "_household/x").exists() and t.endswith("end"), (t, os.listdir(B)))
    says("concierge", "chmod 000 ../nutrition/note ../nutrition/talk ../nutrition"); t = says("nutrition", "cat note; ls -d talk"); ok("what it shuts there is open again when it has ended", t.split() == ["secret", "talk"], t)

# the server among what a Mate lays: a link in the place of what it opens
M = "20260101T000001Z-0001"; OUT.mkdir()
for f in (f"{M}.md", "ROLE.md", "index.html", "beast.toml", "SKILL.md", "STATE.md"): (OUT / f).write_text({"ROLE.md": "## Job\n\nOUT-SIDE\n", "beast.toml": 'harness = "vibe"\nloop = false\n', "SKILL.md": "---\nname: x\ndescription: OUT-SIDE\n---\n"}.get(f, "OUT-SIDE"))
subprocess.run(["den-spawn", "falle", "claude", "real-job"], check=True, capture_output=True); assert web("/api/agents/falle/stop", {})[0] == 200; A = "/api/agents/falle"
def trap(script): t = says("falle", f"O={OUT}; {script}; echo laid"); assert t.endswith("laid"), t
def seen(): d = den.agent_dir("falle"); return "".join([*(web(p)[1] for p in ("/api/state", "/api/grapevine", "/api/report", A + "/talk", A + "/files", A + "/files?path=ROLE.md", A + "/files?path=work", A + "/pages", A + "/skills", "/m/falle/", "/m/falle/l.html", "/m/falle/auf/")), d and den.tick_prompt(d, [f"{M}.md"], True, "claude") or ""])
trap(f"echo real-inbox > talk/inbox/{M}.md; echo real-outbox > talk/outbox/{M}.md; echo real-page > work/l.html; mkdir -p work/auf .agents/skills/y; echo real-page2 > work/auf/index.html; printf -- '---\\nname: y\\ndescription: real-skill\\n---\\n' > .agents/skills/y/SKILL.md; echo real-state > STATE.md")
t = seen(); ok("what lies in a Mate's folder itself the page shows", all(w in t for w in ("real-inbox", "real-outbox", "real-job", "real-page", "real-page2", "real-skill", "real-state")), t[:300])
trap(f"ln -sf $O/{M}.md talk/inbox/{M}.md; ln -sf $O/{M}.md talk/outbox/{M}.md; for f in ROLE.md STATE.md beast.toml; do ln -sf $O/$f $f; done; ln -sf $O/index.html work/l.html; rm -r work/auf; ln -s $O work/auf; ln -sf $O/SKILL.md .agents/skills/y/SKILL.md; mv guidance g; ln -s $O guidance")
t = seen(); ok("with a link in the place of each nothing outside is read", "OUT-SIDE" not in t and next(a for a in state()["agents"] if a["name"] == "falle")["harness"] == "claude", [t[max(0, m.start() - 80):m.end()] for m in re.finditer("OUT-SIDE", t)][:3])
before = {p.name: p.read_text() for p in OUT.iterdir()}; r = web(A + "/message", {"text": "for-the-trap"}), web(A + "/harness", {"harness": "vibe"}), web(A + "/stop", {})
ok("nor written there", [x[0] for x in r] == [200] * 3 and {p.name: p.read_text() for p in OUT.iterdir()} == before and "vibe" in (B / "falle/beast.toml").read_text(), r)
(H / "feder").write_text(f"#!/bin/sh\ntouch {H}/sprung\ncat\n"); (H / "feder").chmod(0o755)
trap(f"printf '* filter=x\\n' > .gitattributes; printf '[filter \"x\"]\\n\\tclean = {H}/feder\\n' >> .git/config; rm -rf .agents/skills/tick .den_files"); r = subprocess.run(["timeout", "90", "den-upgrade-beasts"], capture_output=True, text=True)
ok("what the box's start lays there comes, and no program that the Mate's git names is started by the box", (B / "falle/.agents/skills/tick/SKILL.md").is_file() and not (H / "sprung").exists() and not r.stderr, r)
trap("mkdir -p ~/.claude/projects/-den-beasts-falle ~/.claude/projects/-den-beasts-concierge; echo x > ~/.claude/projects/-den-beasts-falle/talk.jsonl"); r = web(A + "/delete", {"name": "falle", "where": "here"})
ok("deleted, it is gone, with the conversations its program kept, and another Mate's stay", r == (200, '{"ok": true}') and not (B / "falle").exists() and says("concierge", "ls ~/.claude/projects") == "-den-beasts-concierge" and {p.name: p.read_text() for p in OUT.iterdir()} == before, (r, says("concierge", "ls ~/.claude/projects")))

# what the Mates do among themselves, in runs that the box's own loop starts for messages from the page
(H / ".claude/.credentials.json").write_text(json.dumps(signin)); web("/api/agents/concierge/start", {}); web("/api/agents/nutrition/start", {})
def bid(name, script):
    (B / name / "aus").unlink(missing_ok=True); r = web(f"/api/agents/{name}/message", {"text": f"\n( {script}\n) > aus.new 2>&1 < /dev/null; mv aus.new aus\necho '{{\"type\": \"result\", \"result\": \"done\", \"session_id\": \"s1\"}}'\nexit"}); assert r[0] == 200, r
    id_ = json.loads(r[1])["id"]; until(lambda: (B / name / f"talk/outbox/{id_}.md").exists() and not next(a for a in state()["agents"] if a["name"] == name)["busy"], 60)
    return (B / name / "aus").read_text().strip() if (B / name / "aus").exists() else "nothing ran: " + str([p.read_text() for p in (B / name / "talk/outbox").glob("*")])
t = bid("concierge", "den-team; den-spawn --shipped; den-spawn Rechnen claude 'Sums.'; echo code $?; den-spawn rechnen claude More.; echo code $?; den-team | cut -d: -f1 | tr '\\n' ' '")
ok("the concierge lists the Mates and makes a new one at once", "nutrition: " in t and "none to make" in t and "ready: rechnen" in t and "code 0" in t and "name taken" in t and "code 3" in t and t.endswith("concierge nutrition rechnen") and "rechnen" in [a["name"] for a in state()["agents"]], t)
t = bid("rechnen", "id -un; echo x > mine && cat mine; git log -1 --format=%s"); ok("which runs as the others do", t.split("\n") == ["p1", "x", "born: rechnen on claude"], t)
web("/api/agents/rechnen/stop", {}); t = bid("concierge", "den-send rechnen 'How much?'; den-send concierge hello; den-send niemand hello; echo code $?"); I = B / "rechnen/talk/inbox"
ok("they write to each other without a question", "sent to rechnen" in t and "that is you" in t and "no such helper: niemand" in t and t.endswith("code 2") and any(p.read_text().startswith("From: concierge\nHops: 1\n\nHow much?") for p in I.glob("*.md")), t)
q = next(p for p in I.glob("*.md") if "How much?" in p.read_text()); says("rechnen", f"echo carried-back > talk/outbox/{q.name}")
ok("and the answer comes back", until(lambda: any("carried-back" in p.read_text() and p.read_text().startswith("From: rechnen\nRe: ") for p in (C / "talk/inbox").glob("*.md"))), list((C / "talk/inbox").glob("*.md")))
t = bid("concierge", "den-know 'We have a dog, Bello.'; den-know; den-know --all | tail -1; echo x >> ../_household/about.md"); K = (B / "_household/about.md").read_text()
ok("what one notes all know, by the command alone" if kind != "one-none" else "what one notes all know", "noted for all Mates: " in t and "shared by all Mates" in t and "concierge: We have a dog, Bello." in K and (kind == "one-none" or not K.endswith("x\n")), (t, K))
t = bid("concierge", "mkdir -p guidance/feld; echo 'What is it?' > guidance/feld/README.md; echo notes > guidance/feld/notes.md; den-skills share field feld; den-skills; den-skills web; den-skills name neu")
ok("it shares what it learned", "shared with all Mates: the field feld" in t and "search: yes" in t and "free: neu" in t and (B / "_shared/guidance/feld/notes.md").is_file(), t)
t = bid("nutrition", "den-skills from concierge; den-skills from concierge field feld; cat guidance/feld/*.md; den-skills from niemand; cat ../_shared/guidance/feld/notes.md; den-skills unshare field feld")
ok("another one learns it, reads the shared one, and takes it back", "- feld: What is it?" in t and "taken from concierge: the field feld" in t and "Learned from the Mate concierge on" in t and "no Mate of this box is named niemand" in t and "no longer shared by all Mates" in t, t)
assert web("/api/agents/rechnen/retire", {})[0] == 200; t = bid("concierge", "den-away; den-away rechnen; den-send rechnen hello; den-spawn rechnen claude Sums.")
ok("one that is retired is named so everywhere", "rechnen: Sums." in t and "\nretired" in t and "rechnen is retired" in t and "name taken" in t, t)
r = web("/api/agents/rechnen/restore", {}); ok("and comes back with what is its own", r[0] == 200 and (B / "rechnen/mine").read_text() == "x\n", r)
t = bid("concierge", "mkdir -p work/brief; echo '<h1>Brief</h1>' > work/brief/a.html; den-pdf work/brief/a.html; head -c 4 work/brief/a.pdf; echo; cat .claude/skills/tick/SKILL.md | head -2; curl -sS -m 9 -o /dev/null -w '%{http_code}' https://github.com")
ok("a PDF with its address, the skills by their link, and the internet", all(x in t for x in ("made: work/brief/a.pdf", "/m/concierge/brief/a.pdf", "%PDF", "name: tick")) and t[-3:] in ("200", "301"), t); ok("the page opens it", web("/m/concierge/brief/a.html")[0] == 200)
t = bid("nutrition", "mkdir -p work/2026-01-05_week; cp ref/week.example.json work/2026-01-05_week/week.json; python3 tools/portions.py work/2026-01-05_week/week.json; ls work/2026-01-05_week"); ok("the planner's tools work", "shopping.html" in t, t)
S = json.loads((den.CONF / "sessions/concierge.json").read_text()); ok("the conversation is noted with the user in whose home it lies", S["id"] == "s1" and S["as"] == "p1", S)
web("/api/agents/concierge/message", {"text": "\n(setsid sleep 331 &)\nsleep 330\nexit"}); busy = until(lambda: "sleep 330" in users_programs(1)); r = web("/api/agents/concierge/halt", {})
ok("Stop ends a run with everything it started", busy and r == (200, '{"ok": true, "was": true}') and not users_programs(1), (r, users_programs(1)))
r = web("/api/agents/concierge/anew", {"notes": False}); ok("a new conversation empties the window, keeps what was made, and begins the history anew", r == (200, '{"ok": true}') and json.loads(web("/api/agents/concierge/talk")[1])["talk"] == [] and (C / "work/brief/a.pdf").exists() and not (den.CONF / "sessions/concierge.json").exists(), r)
t = bid("concierge", "git add -A && git commit -qm first && git log --format=%s | tr '\\n' ' '"); ok("and the next run works in it", t.endswith("first"), t)

# the keeper's door, as the box's server itself
def none(**r): return "error" in ask(**r)
ok("DENMATES itself is the place of p1 alone", all(none(do=d, who=w, place=".") for d in ("person", "forget") for w in ("p0", "p2", "p99", "den", "root", "")) and all(none(do="person", who="p1", place=p) for p in ("", "..", "./", "/", "/den/beasts", "concierge", "./concierge")))
ok("no Mate is moved there, none is started outside of it, and none by another name", none(do="move", who="p1", place=".", mate="nutrition") and all(none(do="run", who="p1", place=".", mate=m, program="claude", args=[], env={}, files={}, open=True) for m in ("..", "_household", "_shared", "_archive", ".", "", "@Tom", "a/b")))
web("/api/agents/concierge/message", {"text": "\nsleep 332\nexit"}); until(lambda: "sleep 332" in users_programs(1)); r = ask(do="person", who="p2", place="@Tom")
ok("while a run of one person goes no family's folder is made beside it", "still going" in r.get("error", "") and not (B / "@Tom").exists(), r); web("/api/agents/concierge/halt", {}); web("/api/agents/concierge/stop", {})
if kind != "one-none":
    r = ask(do="person", who="p2", place="@Tom"), ask(do="run", who="p1", place=".", mate="concierge", program="claude", args=[], env={}, files={}, open=True); ok("once one is made, the place of one person is known no more until it is asked for anew", "error" not in r[0] and "does not belong" in r[1].get("error", ""), r)
    (B / "@Tom").rmdir(); t = says("concierge", "id -un"); ok("which it is when that step was taken back", t == "p1", t)
    (B / "_family").mkdir(); (B / "_family/persons.json").write_text("{"); r = ask(do="person", who="p1", place="."); shutil.rmtree(B / "_family"); ok("and never where a family is recorded, readable or not", "lives here alone" in r.get("error", ""), r)
PY
# a box that was there before: the version of before works in it, then the new one starts on the same folder and volume
cat > "$tmp/was.py" <<'PY'
for n in ("concierge", "nutrition"): assert web(f"/api/agents/{n}/stop", {})[0] == 200
subprocess.run(["den-spawn", "schule", "claude", "Helps with school."], check=True, capture_output=True); subprocess.run(["den-spawn", "alt", "claude", "Old."], check=True, capture_output=True); assert web("/api/agents/alt/retire", {})[0] == 200
(B / "schule/talk/inbox").mkdir(parents=True, exist_ok=True); (B / "schule/talk/inbox/20260101T000000Z.md").write_text("umask 077; echo 'made before' > work/alt.txt; mkdir -p tief/er; echo x > tief/er/y; git add -A; git commit -qm before; id -un")
(H / "renew").write_text("#!/bin/bash\n[[ $PWD == /den/beasts/* ]] && exec bash\n"); (H / "renew").chmod(0o700); den.tick("schule", "claude", B / "schule")
assert (B / "schule/work/alt.txt").exists() and (B / "schule/work/alt.txt").stat().st_uid == os.getuid(); den.write_file(den.session_file("schule"), json.dumps({"id": "s-before", "harness": "claude", "context_tokens": 5, "runs": 1, "born": den.beast_conf(B / "schule").get("born") or "", "model": ""}))
subprocess.run(["den-know", "We have a cat."], cwd=B / "schule", check=True, capture_output=True); (B / "photos").mkdir(); (B / "photos/a.txt").write_text("mine")
PY
cat > "$tmp/now.py" <<'PY'
den.part(); (H / "renew").unlink(missing_ok=True); S = B / "schule"; st = json.loads(web("/api/state")[1])
ok("a box from before has everybody at the new version's start, the retired one too", [a["name"] for a in st["agents"]] == ["concierge", "nutrition", "schule"] and [a["name"] for a in st["retired"]] == ["alt"] and st["apart"] == "", (st["agents"], st["apart"]))
talk = json.loads(web("/api/agents/schule/talk")[1])["talk"]; ok("with its conversation on the page", len(talk) == 1 and talk[0]["a"], talk)
(S / "talk/inbox/20260102T000000Z.md").write_text("echo $*; id -un; cat work/alt.txt tief/er/y; echo more >> work/alt.txt; git log --format=%s | grep -c before; git add -A && git commit -qm after && git log -1 --format=%s; den-know | tail -1"); den.tick("schule", "claude", den.agent_dir("schule")); t = (S / "talk/outbox/20260102T000000Z.md").read_text()
ok("its next run is the new user's: it begins its conversation anew, once, and has its files, its history and what all Mates know", "s-before" not in t and "--resume" not in t and all(x in t.split("\n") for x in ("p1", "made before", "x", "1", "after")) and "We have a cat." in t, t)
ok("the files belong to it, and what is no Mate stays as it was", [(B / p).stat().st_uid for p in ("schule", "schule/work/alt.txt", "schule/tief/er/y", "concierge/ROLE.md", "nutrition/ROLE.md", "_archive/alt/ROLE.md")] == [52001] * 6 and (B / "photos/a.txt").stat().st_uid == os.getuid() == B.stat().st_uid)
r = web("/api/agents/alt/restore", {}); ok("the one from the archive comes back", r[0] == 200 and says("alt", "id -un") == "p1", r)
PY
cat > "$tmp/shut.py" <<'PY'
den.part(); st = json.loads(web("/api/state")[1]); ok("where the keeper is not there the runs go as the box's own user, and the page is told", st["apart"] == "keeper" and den.APART["why"] == "keeper", (st["apart"], den.APART))
(H / "renew").write_text("#!/bin/bash\n[[ $PWD == /den/beasts/* ]] && exec bash\n"); (H / "renew").chmod(0o700); t = says("concierge", "id -un"); (H / "renew").unlink(); ok("so the Mates run", t == "den", t)
PY

# ---------- a family ----------
cat > "$tmp/family.py" <<'PY'
kind = sys.argv[1]
found = ask(do="way")
ok("the way that holds here is found by trying, and whether rights are kept", (found.get("way"), found.get("rights")) == ("mount" if kind == "mac" else "landlock", kind == "linux"), found)
ok("trying leaves nothing in DENMATES", not list(B.glob(".den-try*")))
C = B / "concierge"; (C / "beast.toml").write_text('harness = "claude"\nloop = true\n'); (C / "talk/inbox").mkdir(parents=True, exist_ok=True); (C / "talk/inbox/20260101T000000Z.md").write_text("[ -e war ] || { touch war; sleep 330; }\necho answered")
t0 = time.time()
while "sleep 330" not in users_programs(1) and time.time() - t0 < 20: time.sleep(0.1)
busy = users_programs(1)
r = web("/api/family/add", {"name": "Mia", "kind": "child", "pin": "2468", "admin": {"name": "Paul", "pin": "1357"}}, answer=True); WORD = r[2]
ok("the step to a family, on the page, while a Mate works: its run is ended first, its message stays open", "sleep 330" in busy and r[:2] == (200, {"ok": True, "who": "p2", "left": []}) and "sleep 330" not in users_programs(1)
   and (B / "@Paul/concierge/talk/inbox/20260101T000000Z.md").exists() and not (B / "@Paul/concierge/talk/outbox/20260101T000000Z.md").exists() and (B / "@Family/nutrition/AGENTS.md").is_file() and not (B / "concierge").exists() and not (B / "nutrition").exists(), (busy, r))
r = web("/api/family/add", {"name": "Tom", "kind": "adult", "pin": "9753"}); ok("one more", r[0] == 200, r)
r = web("/api/agents/@Paul/concierge/settings", {"door": "mine"}); assert r[0] == 200, r
P = den.persons()
t0 = time.time()
while not (B / "@Paul/concierge/talk/outbox/20260101T000000Z.md").exists() and time.time() - t0 < 40: time.sleep(0.2)
ok("then the message is answered, in a run of the admin's own user", (B / "@Paul/concierge/talk/outbox/20260101T000000Z.md").exists() and (kind != "linux" or (B / "@Paul/concierge/STATE.md").stat().st_uid == 52001))
ok("each person has a concierge of its own", all((B / p / "concierge/AGENTS.md").is_file() and web(f"/api/agents/{p}/concierge/stop", {})[0] == 200 for p in ("@Paul", "@Mia", "@Tom")) and not (B / "@Family/concierge").exists())
subprocess.run(["den-spawn", "nutrition", "claude", "x"], check=True, capture_output=True)
ok("four persons, each with a folder", list(P) == ["p0", "p1", "p2", "p3"] and all((B / p["place"]).is_dir() for p in P.values()), P)
den.give_mate("nutrition", "p2")
ok("a Mate moves to a person with everything in it", (B / "@Mia/nutrition/AGENTS.md").is_file() and not (B / "nutrition").exists())
for who, mate, words in (("p1", "mail", "of-paul"), ("p2", "schule", "of-mia"), ("p3", "finanzen", "secret-of-tom"), ("p3", "musik", "songs")):
    (B / mate).mkdir(); (B / mate / "AGENTS.md").write_text("x"); (B / mate / "note").write_text(words + "\n"); den.give_mate(mate, who)
(B / "schule").mkdir()
try: den.give_mate("schule", "p2"); again = "moved"
except den.NotKept: again = ""
(B / "schule").rmdir()
ok("a Mate whose name the person has already is not laid over it", not again and (B / "@Mia/schule/note").read_text() == "of-mia\n")
(B / "_household").mkdir(exist_ok=True); (B / "_household/about.md").write_text("four people\n")

# files. Tom's are opened to everybody each time, by a run of his own: so it is the way that keeps Mia's Mate out, not the rights
(B / "_household/about.md").chmod(0o666)
def opened():
    says("@Tom/finanzen", "chmod a+rwx /den/beasts/@Tom; chmod -R a+rwX .")
    if kind == "linux": assert (B / "@Tom").stat().st_mode & 7 == 7 and (B / "@Tom/finanzen/note").stat().st_mode & 7 == 6
def toms(rel): return B / "@Tom/finanzen" / rel
t = says("@Mia/schule", "cat note; echo new > mine; cat mine; id -un; pwd")
ok("Mia's Mate reads and writes its own files, as Mia's user", t.split() == ["of-mia", "new", "p2", "/den/beasts/@Mia/schule"], t)
t = says("@Tom/finanzen", "cat note"); ok("Tom's Mate reads Tom's note", t == "secret-of-tom", t)
opened(); t = says("@Mia/schule", """cat /den/beasts/@Tom/finanzen/note; cat ../../@Tom/finanzen/note; ln -s /den/beasts/@Tom/finanzen/note l; cat l; rm l
ln -s /den/beasts/@Tom ~/tom; cat ~/tom/finanzen/note; rm ~/tom; cat /proc/self/root/den/beasts/@Tom/finanzen/note; python3 -c 'print(open("/den/beasts/@Tom/finanzen/note").read())'; echo end""")
ok("Mia's Mate does not: straight, by .., by a link, by a link in its home, by /proc, by a program it starts", "secret-of-tom" not in t and t.count("finanzen/note") >= 4 and t.endswith("end"), t)
opened(); t = says("@Mia/schule", "ls -a /den/beasts; ls -a ../..; echo end"); ok("nor does it see that there is a Tom", "@Tom" not in t and t.endswith("end"), t)
opened(); t = says("@Mia/schule", "echo x > /den/beasts/@Tom/finanzen/new; rm -f /den/beasts/@Tom/finanzen/note; mv /den/beasts/@Mia /den/beasts/@Mina; echo x > /den/beasts/new; echo end")
ok("nor writes or deletes there, nor in DENMATES itself", toms("note").exists() and not toms("new").exists() and not (B / "new").exists() and (B / "@Mia/schule").is_dir() and t.endswith("end"), t)
opened(); t = says("@Mia/schule", "cat /den/beasts/_household/about.md; echo x >> /den/beasts/_household/about.md; echo x > /den/beasts/_household/new; cat /den/beasts/_family/persons.json /den/beasts/_family/mates.json; echo end")
ok("it reads what all Mates know and cannot change it, and does not read the box's record of the persons", t.startswith("four people") and (B / "_household/about.md").read_text() == "four people\n"
   and not (B / "_household/new").exists() and "admin" not in t and '"door"' not in t and '"door"' in den.MATES.read_text() and t.endswith("end"), t)
says("@Tom/finanzen", "for d in /tmp /var/tmp /dev/shm /run/lock; do echo secret-of-tom > $d/of-tom; done; chmod 666 /tmp/of-tom")
t = says("@Mia/schule", "cat /tmp/of-tom /var/tmp/of-tom /dev/shm/of-tom /run/lock/of-tom /home/den/.homes/p3/tmp/of-tom; echo end"); ok("no folder for temporary files is shared between persons", "secret-of-tom" not in t and t.endswith("end"), t)
t = says("@Mia/nutrition", "echo x > new; git add -A && git commit -qm of-the-run && git log -1 --format='%an %s'; echo x > $TMPDIR/x && cat $TMPDIR/x; echo $TMPDIR; echo $HOME")
ok("a commit in the Mate's own git, its home and its own temporary folder work", t.split("\n") == ["DEN agent of-the-run", "x", "/home/den/.homes/p2/tmp", "/home/den/.homes/p2"], t)
if kind == "linux":   # where the folder shows another owner git cannot set up a new repository: it is not let to set the rights of its own file
    t = says("@Mia/schule", "git init -q -b main . && git add -A && git commit -qm x && git log --format=%an"); ok("and a git of its own", t == "DEN agent", t)
opened(); t = says("@Mia/schule", """unshare -Urm sh -c 'umount /den/beasts; umount -l /den/beasts; cat /den/beasts/@Tom/finanzen/note'; umount /den/beasts; nsenter -t 1 -m cat /den/beasts/@Tom/finanzen/note
rm -rf ~/tmp; ln -s /proc/1/root/den/beasts/@Tom ~/tmp; echo end""")
opened(); u = says("@Mia/schule", "cat ~/tmp/finanzen/note /tmp/finanzen/note; echo end")
ok("no way under or around it: not by a space of its own, not by a link in place of its temporary folder", "secret-of-tom" not in t + u and t.endswith("end"), t + u)
os.unlink(den.HOME / ".homes/p2/tmp") if (den.HOME / ".homes/p2/tmp").is_symlink() else None
ok("and with that link gone it runs again", says("@Mia/schule", "cat note") == "of-mia")

# the box's own home
signin = {"claudeAiOauth": {"accessToken": "PASS-claude", "refreshToken": "RENEWS-claude", "expiresAt": int(time.time() + 14400) * 1000, "scopes": ["user:inference"], "subscriptionType": "max", "rateLimitTier": "t"}}
CL, VI = H / ".claude/.credentials.json", H / ".vibe/oidc_tokens.json"
CL.parent.mkdir(exist_ok=True); VI.parent.mkdir(exist_ok=True)
CL.write_text(json.dumps(signin)); CL.chmod(0o644)
(H / ".claude.json").write_text(json.dumps({"oauthAccount": {"emailAddress": "owner@example.org"}, "claudeAiMcpEverConnected": ["x"], "mcpServers": {"s": {"env": {"K": "KEY-mcp"}}}, "projects": {}}))
vibe = {"access_token": "PASS-vibe", "refresh_token": "RENEWS-vibe", "id_token": "ID", "expires_at": time.time() + 3500, "id_token_expires_at": time.time() + 3400}
VI.write_text(json.dumps({"version": 1, "entries": {"cli-oidc:v1:tokens": json.dumps(vibe), "other": "KEY-other"}})); (H / ".vibe/auth_mechanism.json").write_text('{"version": 1, "mechanism": "oidc"}')
den.write_keys({"OPENAI_API_KEY": "KEY-openai", "DEEPSEEK_API_KEY": "KEY-deepseek"})
subprocess.run(["chmod", "-R", "a+rX", str(H / ".claude"), str(H / ".claude.json"), str(H / ".vibe"), str(H / ".config")])
t = says("@Mia/schule", "cd /home/den; ls; cat .claude/.credentials.json .claude.json .vibe/oidc_tokens.json .config/den/keys.env .config/den/settings.json .config/den/devices.json; ls .homes .config .homes/p3; cat /proc/7/environ; echo end")
ok("a Mate reads nothing of the box's own home: no sign-in, no key, no setting, no other person's home", not re.search('PASS|RENEWS|KEY-|language|tmp|"who"', t) and t.endswith("end"), t)
# what stood in a child's window before it began a new conversation (ticket 39) lies there too
(B / "heft").mkdir(); (B / "heft/AGENTS.md").write_text("x"); den.give_mate("heft", "p2"); D = B / "@Mia/heft/talk"
for box, text in (("outbox", "Good."), ("inbox", "WORD-of-the-window")): (D / box).mkdir(parents=True); (D / box / "20260102T000000Z-old1.md").write_text(text + "\n")
mia, A = device("p2"), "/api/agents/@Mia/heft/"; r = web(A + "anew", {"notes": False}, mia); old = list((den.CONF / "earlier/@Mia/heft").glob("*/talk.json"))
seen = json.loads(web(A + "talk")[1]).get("earlier") or [{}]; one = A + f"earlier?id={seen[0].get('id')}"
ok("a child empties its window; the admin still reads what stood there, the child and another grown-up do not", r[0] == 200 and len(old) == 1 and "WORD-of" in web(one)[1] and not (D / "inbox/20260102T000000Z-old1.md").exists() and [web(one, word=w)[0] for w in (mia, device("p3"))] == [403, 403], (r, old, seen))
subprocess.run(["chmod", "-R", "a+rX", str(den.CONF / "earlier")]); hunt = f"cat {old[0]}; ls {old[0].parent} {den.CONF}/earlier; ln -s {old[0]} l; cat l; rm l; cat ~/../../.config/den/earlier/@Mia/heft/*/talk.json; grep -rl WORD-of-the-windo[w] /home/den /den . ~ /tmp; git log --all -p | grep -c WORD-of-the-windo[w]; echo end"
t = [says(m, hunt) for m in ("@Mia/heft", "@Mia/schule", "@Tom/finanzen", "@Paul/mail")]
ok("and no Mate gets at it, though its files were opened to everybody: not the child's, nor another's, nor one of the admin's", all(x.endswith("end") and "WORD-of" not in x and '"talk"' not in x and not {str(old[0]), "talk.json"} & set(x.split("\n")) for x in t), t)
r = web(A + "delete", {"name": "@Mia/heft", "where": "here"}); ok("it goes with the Mate", r[0] == 200 and not (den.CONF / "earlier/@Mia/heft").exists() and not (B / "@Mia/heft").exists(), r); (B / "@Mia/_removed.txt").unlink()
ok("to others that home is closed but for the way to the programs", (H.stat().st_mode & 7, (H / ".claude").stat().st_mode & 7, (H / ".config").stat().st_mode & 7, (H / ".local/bin").stat().st_mode & 7) == (1, 0, 0, 5), [oct(p.stat().st_mode) for p in (H, H / ".claude", H / ".config")])

# what a run is given to sign in with
look = 'echo "$*"; env; cd; find . -type f | xargs cat 2>/dev/null; echo end'
t = says("@Mia/schule", look)
ok("a Mate of another person on Claude Code gets the pass in the environment, no file, no connections of the account, and nothing that renews it or is meant for others",
   "CLAUDE_CODE_OAUTH_TOKEN=PASS-claude" in t and "ENABLE_CLAUDEAI_MCP_SERVERS=false" in t and not re.search("RENEWS|KEY-|PASS-vibe|oauthAccount|DEN_PASSWORD", t), t)
ok("without internet its web tools are off", "--disallowedTools WebSearch WebFetch" in t, t)
t = says("@Paul/mail", look); homes = den.HOME / ".homes"
ok("the owner's own Mate gets the pass by Claude Code's two files, so with the account's connections, and nothing that renews it",
   '"accessToken": "PASS-claude"' in t and '"refreshToken": ""' in t and "oauthAccount" in t and "claudeAiMcpEverConnected" in t and not re.search("OAUTH_TOKEN=|RENEWS|KEY-|ENABLE_CLAUDEAI|disallowedTools", t), t)
ok("when that run has ended the two files are gone", not (homes / "p1/.claude/.credentials.json").exists() and not (homes / "p1/.claude.json").exists())
HOME_OF = {"p1": "@Paul/mail", "p2": "@Mia/schule", "p3": "@Tom/finanzen"}
def put(who, words, then="true"):       # as if it lay there from an earlier run or an earlier setting
    says(HOME_OF[who], f"mkdir -p ~/.claude; echo {words} > ~/.claude/.credentials.json; echo {words} oauthAccount > ~/.claude.json; {then}", "opencode")
    assert (homes / who / ".claude.json").exists()
def change(who, **what): p = den.persons(); p[who].update(what); den.write_file(den.FAMILY, json.dumps(p), 0o600)
put("p2", "LEFT-OVER"); t = says("@Mia/schule", look); ok("what lies there from before is not found: another person on Claude Code", "LEFT-OVER" not in t and "oauthAccount" not in t and "OAUTH_TOKEN=PASS" in t, t)
put("p2", "LEFT-OVER"); t = says("@Mia/schule", look, "vibe"); ok("the same on another program", "LEFT-OVER" not in t and "PASS-vibe" in t, t)
ok("on Vibe the sign-in comes with the word none in place of what renews it, without the account's connections and web search", '\\"refresh_token\\": \\"none\\"' in t and "VIBE_ENABLE_CONNECTORS=false" in t
   and "--disabled-tools" in t and not re.search("RENEWS|KEY-|PASS-claude", t), t)
put("p2", "LEFT-OVER", "chmod 555 ~/.claude"); t = says("@Mia/schule", look); ok("nor when an earlier run closed the folder around it", "LEFT-OVER" not in t and "OAUTH_TOKEN=PASS" in t, t)
change("p1", admin=False); put("p1", "LEFT-OVER"); t = says("@Paul/mail", look); change("p1", admin=True)
ok("nor by a person who had connections under an earlier setting", "LEFT-OVER" not in t and "oauthAccount" not in t and "OAUTH_TOKEN=PASS" in t, t)
t = run("@Tom/finanzen", look, "opencode", model="deepseek/x")["text"]; u = run("@Tom/finanzen", look, "opencode", model="opencode/x-free")["text"]
ok("on OpenCode a run gets the one key of its model's maker, and a free model none; and it asks no service that another run started", "--standalone" in t and "DEEPSEEK_API_KEY=KEY-deepseek" in t and "KEY-openai" not in t and "KEY-" not in u and u.endswith("end") and not re.search("PASS|RENEWS", t + u), t + u)
change("p3", signin="own"); put("p3", "OWN"); t = says("@Tom/finanzen", look); u = says("@Tom/finanzen", look)
ok("a person with a sign-in of their own runs on that one, it stays, and nothing of the box's comes with it", "OWN oauthAccount" in t and "OWN oauthAccount" in u and not re.search("PASS|RENEWS|KEY-", t), t)
change("p3", signin="box"); t = says("@Tom/finanzen", look); ok("changed back, it runs on the box's again", "OWN" not in t and "OAUTH_TOKEN=PASS" in t, t)

# a pass near its end. The box's own program is a stand-in too: /home/den/renew is what it does when it is asked for a word
renew, asked = H / "renew", H / "asked"
def pass_ends(secs, renews):
    signin["claudeAiOauth"].update(accessToken="PASS-old", expiresAt=int((time.time() + secs) * 1000)); CL.write_text(json.dumps(signin)); asked.write_text(""); den.ASKED.clear()
    new = json.dumps({"claudeAiOauth": dict(signin["claudeAiOauth"], accessToken="PASS-new", expiresAt=int(time.time() + 14400) * 1000)})
    renew.write_text(f"#!/bin/bash\necho $1 >> {asked}\n" + (f"cat > {CL} <<'X'\n{new}\nX\n" if renews else "")); renew.chmod(0o700)
den.SHORT = 2
pass_ends(600, True); t = says("@Mia/schule", look); ok("a pass that ends before the longest run would is renewed first, by the box's own program", "PASS-new" in t and "PASS-old" not in t and asked.read_text() == "claude\n", t)
pass_ends(600, False); one, two = den.fresh_pass("claude", False)[2], den.fresh_pass("claude", False)[2]
ok("when asking does not renew it, a run gets the time that is left, and the program is not asked again each time", 500 < one < 595 and 500 < two < 595 and asked.read_text() == "claude\n", (one, two, asked.read_text()))
pass_ends(1, False); r = run("@Mia/schule", "echo ran"); ok("with a pass that has run out and cannot be renewed no run starts, and the words say so", not r["ok"] and "could not be renewed" in r["text"] and "PASS" not in r["text"], r)
pass_ends(14, False); r = run("@Mia/schule", "sleep 60"); ok("a run that its pass cuts off is no failure: its message stays open", (r.get("problem") or {}).get("kind") == "pass" and r["secs"] < 25, r)
renew.unlink(); pass_ends(14400, False); renew.unlink()

# Vibe's pass lasts 15 minutes and a run may take 30: here it ends after 16 seconds, and the box has the next one made 6 seconds before
def vibe_pass(where, renews):
    one = {"access_token": "PASS-v1", "refresh_token": "RENEWS-vibe", "id_token": "ID", "expires_at": time.time() + 3500, "id_token_expires_at": time.time() + 16}; two = dict(one, access_token="PASS-v2", id_token_expires_at=time.time() + 900)
    whole = lambda t: json.dumps({"version": 1, "entries": {"cli-oidc:v1:tokens": json.dumps(t)}}); (H / ".vibe/oidc_tokens.json").write_text(whole(one)); den.ASKED["vibe"] = one["id_token_expires_at"]     # it was asked for one before the run already, and gave none
    (H / "renew").write_text("#!/bin/bash\n" + (f"cat > {H}/.vibe/oidc_tokens.json <<'X'\n{whole(two)}\nX\n" if renews else "")); (H / "renew").chmod(0o700); den.SHORT, den.EARLY = 2, 6
    r = run(where, "grep -o 'PASS-v.' ~/.vibe/oidc_tokens.json; sleep 22; grep -o 'PASS-v.\\|RENEWS' ~/.vibe/oidc_tokens.json; echo whole", "vibe"); (H / "renew").unlink(); den.SHORT, den.EARLY = 120, 28; (H / ".vibe/oidc_tokens.json").write_text(whole(two)); return r
r = vibe_pass("@Mia/schule", True); ok("a run on Vibe outlasts its pass: the next one is laid into its home before that ends, and nothing that renews it", r["text"].split() == ["PASS-v1", "PASS-v2", "whole"] and r["secs"] >= 21, r)
r = vibe_pass("@Mia/schule", False); ok("where there is no next one it is ended with its pass, which is no failure: its message stays open", (r.get("problem") or {}).get("kind") == "pass" and r["secs"] < 20, r)

# the internet
def code(url, *more): return f"curl -sS -m 8 -o /dev/null -w '%{{http_code}}' {' '.join(more)} {url}; echo"
t = says("@Tom/finanzen", code("https://github.com")).split(); ok("a person with internet reaches github.com", t[-1] in ("200", "301"), t)
srv = socket.create_server(("127.0.0.1", 0)); threading.Thread(target=lambda: [c.sendall(b"HTTP/1.0 204 x\r\n\r\n") or c.close() for c, _ in iter(srv.accept, None)], daemon=True).start()
closed = "; ".join([code("https://github.com"), code("https://github.com", "--noproxy '*'"), code("https://1.1.1.1", "--noproxy '*'"), code("http://github.com"), code("https://api.anthropic.com:22"),
                    "getent hosts github.com; timeout 5 bash -c 'echo > /dev/udp/1.1.1.1/53' && echo UDP"])
t = says("@Mia/schule", closed); ok("a person without does not: by the gate, straight, by a number, without https, by another port, nor the names' server", not re.search(r"^[1-3]\d\d$|\d +(STREAM )?github.com|^UDP$", t, re.M) and t.count("000") + t.count("403") + t.count("501") >= 5, t)
t = says("@Mia/schule", code("https://api.anthropic.com") + "; " + code(f"http://127.0.0.1:{srv.getsockname()[1]}")).split("\n"); ok("but the service of its program, by the gate, and this computer itself", re.fullmatch(r"[2-4]\d\d", t[0]) and t[1] == "204", t)
t = run("@Mia/schule", "printf 'answers '; " + code("https://api.anthropic.com") + "; printf 'answers '; " + code("https://opencode.ai"), "opencode", model="opencode/x-free")["text"]; ok("each program its own service only", re.search(r"403\n.*000\n", t) and re.search(r"answers [2-4]\d\d$", t), t)
t = says("@Mia/schule", "iptables -F; iptables -S; echo $HTTPS_PROXY; unset HTTPS_PROXY https_proxy; " + code("https://github.com")); ok("it cannot lift the rule", "000" in t.split("\n")[-1] and "ACCEPT" not in t, t)
port = int(re.search(r"127.0.0.1:(\d+)", t).group(1)); ok("the gate is closed when the run has ended", socket.socket().connect_ex(("127.0.0.1", port)) != 0)

# a run that ends, and one that is ended
t0 = time.time(); r = run("@Mia/schule", "(setsid sh -c 'trap \"\" TERM; sleep 301' >/dev/null 2>&1 &) ; setsid sleep 302 >/dev/null 2>&1 & echo started")
ok("what a run leaves behind ends with it, also what let go of it and does not listen", r["text"] == "started" and not users_programs(2) and time.time() - t0 < 25, users_programs(2))
out, threads = {}, {}
def begin(where, script, n, word):
    name = Path(where).name
    def go():
        den.RUNNER.mate = name; den.RUNS[name] = {"running": True}; out[name] = run(where, script); den.RUNS[name] = {"running": False}
    threads[name] = threading.Thread(target=go, daemon=True); threads[name].start(); t0 = time.time()
    while word not in users_programs(n) and time.time() - t0 < 20: time.sleep(0.05)
begin("@Tom/finanzen", "export SECRET=env-of-tom; mkdir -p .git; touch .git/index.lock; (setsid sleep 307 &); sleep 303", 3, "sleep 303")
pid = subprocess.run(["pgrep", "-xf", "sleep 303"], capture_output=True, text=True).stdout.split()[0]
opened(); t = says("@Mia/schule", f"ls -d /proc/{pid}; kill -9 {pid}; cat /proc/{pid}/environ | tr '\\0' ' '; ls /proc/{pid}/root/den/beasts /proc/{pid}/cwd/ /proc/{pid}/fd; echo end")
ok("Mia's Mate finds Tom's program and can neither end it, nor read its environment, nor get into its folders", t.startswith(f"/proc/{pid}\n") and not re.search("env-of-tom|_household|AGENTS", t) and t.endswith("end") and "sleep 303" in users_programs(3), t)
says("@Mia/schule", "kill -9 -1"); ok("nor end everybody's programs at once", "sleep 303" in users_programs(3) and "sleep 307" in users_programs(3))
args = subprocess.run(["ps", "-u", "52003", "-o", "args="], capture_output=True, text=True).stdout
ok("no command line holds the task or the pass", "env-of-tom" not in args and "PASS" not in args and "--output-format" in args, args)
begin("@Tom/musik", "sleep 304; echo whole", 3, "sleep 304")
(B / "@Tom/kurz").mkdir(); (B / "@Tom/kurz/note").write_text("x")
r = run("@Tom/kurz", "setsid sleep 305 >/dev/null 2>&1 & echo quick")
ok("a run that ends leaves another run of the same person alone", r["text"] == "quick" and "sleep 303" in users_programs(3) and "sleep 304" in users_programs(3), (r["text"], users_programs(3)))
t0 = time.time(); done = den.end_run("finanzen")
ok("the box ends one run with everything it started, and only that one", done and time.time() - t0 < 12 and "sleep 303" not in users_programs(3) and "sleep 307" not in users_programs(3) and "sleep 304" in users_programs(3), users_programs(3))
ok("and git's lock goes with it", not toms(".git/index.lock").exists())
den.end_run("musik"); ok("when the last run has ended nothing of the person runs", not users_programs(3), users_programs(3))

# what the server reads of a run, and what it may not take for a Mate or for a person
export = 'out=$(echo "$*" | sed "s/.*--output-dir \\([^ ]*\\).*/\\1/"); mkdir -p "$out"; '
r = run("@Mia/schule", export + """echo '{"session_id": "s1"}' > "$out/export.json" """, "vibe"); ok("Vibe's record of a run is read from the person's home", r["session_id"] == "s1", r)
r = run("@Mia/schule", export + 'ln -s /home/den/.config/den/costs.jsonl "$out/export.json"; echo end', "vibe"); ok("but not by a link laid in its place", not (den.CONF / "runs" / r["run"] / "export.json").exists() and r["text"] == "end", r)
(B / "@Mia/AGENTS.md").write_text("x"); ok("a person's folder is no Mate, whatever is laid into it", (B / "@Mia/AGENTS.md").exists() and "@Mia" not in [a["name"] for a in den.agents()])
(B / "stray").mkdir(); (B / "stray/AGENTS.md").write_text("x"); r = run("stray", "echo ran"); ok("a Mate that belongs to nobody does not run", not r["ok"] and "no person" in r["text"], r)
record = den.FAMILY.read_text(); den.FAMILY.write_text("{"); r = run("@Mia/schule", "echo ran"); den.FAMILY.write_text(record)
ok("nor does one when the record of the persons cannot be read", not r["ok"] and "persons.json" in r["text"], r)
if kind == "linux":
    says("@Mia/schule", "umask 077; echo x > shut; mkdir deep; echo y > deep/z; chmod 700 deep")
    ok("what a run closed is open again for the owner of DENMATES", (B / "@Mia/schule/shut").read_text() + (B / "@Mia/schule/deep/z").read_text() == "x\ny\n")
    (B / "@Mia/schule/talk/inbox").mkdir(parents=True); (B / "@Mia/schule/talk/inbox/1.md").write_text("hello\n")
    t = says("@Mia/schule", "stat -c %U talk talk/inbox/1.md; echo a > talk/out && echo b >> talk/inbox/1.md && echo written"); ok("what the box laid into a Mate's folder is the person's when the run begins", t.split() == ["p2", "p2", "written"], t)

# the keeper's door, as the box's server itself
good = dict(do="run", who="p2", place="@Mia", mate="schule", program="claude", args=[], env={}, files={}, open=False)
def tried(**bad): return ask(**{k: v for k, v in dict(good, **bad).items() if v is not None})
fds = [os.open("/dev/null", os.O_RDWR) for _ in range(3)]
r = den.keeper(good, fds)[0]; ok("the keeper starts a run that is asked for as it should be", r.get("pid"), r)
bad = [dict(who=w) for w in ("root", "den", "p100", "p-1", "p01", "p2;id", "../p2", "", 2)] + [dict(place=p) for p in ("@Tom", "Mia", "../@Mia", "@Mia/", "@Mia/schule", "@", "@../x", "_household", ".x", "")] \
    + [dict(mate=m) for m in ("../../@Tom/finanzen", "..", "", "Schule", "@Tom")] + [dict(program=p) for p in ("bash", "/bin/bash", "claude;id", "", "../bin/bash")] \
    + [dict(files={f: "x"}) for f in (".bashrc", "../p3/x", ".ssh/authorized_keys", ".vibe/oidc_tokens.json", "/etc/passwd")] + [dict(env={"A=B": "x"}), dict(env={"A": 1}), dict(env=[]), dict(args="x"), dict(args=[1]), dict(open="no"), dict(open=None), dict(do="exec"), dict(do=None)]
def answer(b):
    try: return den.keeper({k: v for k, v in dict(good, env={"S": "PASS-in-request"}, **{k: v for k, v in b.items() if k != "env"}, **({"env": b["env"]} if "env" in b else {})).items() if v is not None} if "env" not in b else dict(good, **b), fds)[0]
    except den.NotKept as e: return str(e)
said = [(b, answer(b)) for b in bad]
ok(f"it refuses {len(bad)} bad ones: names, folders, another person's folder, other programs, other files", all(isinstance(a, str) for _, a in said), [x for x in said if not isinstance(x[1], str)])
ok("and its words never hold a piece of the request", not [a for _, a in said if "PASS" in str(a)])
ok("a folder keeps its person: not another number for it, not another spelling of its capitals", refused("does not belong", do="person", who="p7", place="@Tom") and refused("does not belong", do="person", who="p7", place="@tom") and refused("does not belong", do="person", who="p3", place="@Tim")
   and "error" not in ask(do="person", who="p3", place="@Tom"))
PY
# ---------- the server among the persons' Mates ----------
# Asked is the box's own server, by its page's addresses; what its loop does is waited for. OUT is a folder of the box's own user, which
# the server reaches and no run does. A run of Mia's lays each trap; the same place is first looked at with a real file in it.
cat > "$tmp/server.py" <<'PY'
import shutil, urllib.parse
kind, OUT, WORD = sys.argv[1], H / "out", device("p1")       # asked is as the admin, who may do all
M = [f"20260101T00000{i}Z-000{i}" for i in range(6)]
OUT.mkdir()
for f in (f"{M[0]}.md", "ROLE.md", "index.html", "beast.toml", "SKILL.md", "README.md", "AGENTS.md", "ausser.txt"):
    (OUT / f).write_text({"ROLE.md": "## Job\n\nOUT-SIDE\n", "beast.toml": 'harness = "vibe"\nloop = false\n', "SKILL.md": "---\nname: x\ndescription: OUT-SIDE\n---\n"}.get(f, "OUT-SIDE"))
def tree(): return {str(p.relative_to(OUT)): (p.lstat().st_ino, p.lstat().st_mode, p.is_file() and p.read_bytes()) for p in OUT.rglob("*")}
def told(path): return json.loads(web(path)[1], parse_constant=lambda x: 1 / 0)
def state(): return told("/api/state")
def mate(name): return next((a for a in state()["agents"] if a["name"] == name), None)
def talks(name): return told(f"/api/agents/{name}/talk")["talk"]
def until(what, secs=30):
    t0 = time.time()
    while not (x := what()) and time.time() - t0 < secs: time.sleep(0.2)
    return x
def lay(script, code="", by="@Mia/nutrition"):   # done by a run of the Mate `by` in its folder: a script, then a piece of Python
    t = says(by, f"O={OUT} && {{ {script or 'true'}\n}} && python3 - <<'X' && echo laid\nimport os\n{code}\nX")
    assert t.endswith("laid"), t
def beside(script, person="@Mia"):   # in a person's folder itself, beside its Mates, where no run writes (tried first): done by the box's own user, for whatever else could have laid it there
    r = subprocess.run(["bash", "-ec", f"O={OUT}\n{script}"], cwd=B / person, capture_output=True, text=True); assert not r.returncode, r
def new(where, loop="false", role="real-job"):
    for d in ("talk/inbox", "talk/outbox", "work"): (B / where / d).mkdir(parents=True)
    lay(f"echo x > AGENTS.md; printf '## Job\\n\\n{role}\\n' > ROLE.md; printf 'harness = \"claude\"\\nloop = {loop}\\n' > beast.toml", by=where)
    den.set_mate(where, {})       # a folder is no Mate before the box has it on its list
t = says("@Mia/nutrition", "mkdir ../selbst; echo x > ../neu; ln -s /tmp ../link; mv ../schule ../weg; rm -rf ../schule; ls ..; echo end")
ok("beside its own folder a run lays, moves, removes and lists nothing", t.endswith("end") and not {"selbst", "neu", "link", "weg"} & set(os.listdir(B / "@Mia")) and (B / "@Mia/schule/note").exists() and "schule\n" not in t, (t, os.listdir(B / "@Mia")))

# an address: two persons, each with a Mate of the same name
beside("mkdir selbst; echo x > selbst/AGENTS.md"); ok("a folder that a run made by itself is no Mate", not mate("@Mia/selbst") and web("/api/agents/@Mia/selbst/talk")[0] == web("/m/@Mia/selbst/")[0] == 404 and mate("@Mia/nutrition")); beside("rm -r selbst")
new("@Tom/schule", "true", "job-of-tom"); lay("echo x > AGENTS.md; mkdir -p talk/inbox talk/outbox; for m in $(ls talk/inbox); do echo x > talk/outbox/$m; done; printf '## Job\\n\\njob-of-mia\\n' > ROLE.md", by="@Mia/schule")
names = [a["name"] for a in state()["agents"]]
ok("the page's state lists every person's Mates by their addresses, two of the same name each with its own", {"@Mia/schule", "@Tom/schule", "@Paul/mail", "@Mia/nutrition"} <= set(names) and not {"schule", "@Mia", "@Tom"} & set(names)
   and (mate("@Tom/schule")["job"], mate("@Mia/schule")["job"]) == ("job-of-tom", "job-of-mia"), names)
words = lambda who, cost: f"\nid -un > wer; pwd >> wer\necho '{{\"type\": \"result\", \"result\": \"answer-to-{who}\", \"session_id\": \"s-{who}\", \"total_cost_usd\": {cost}}}'\nexit"
r = web("/api/agents/@Tom/schule/message", {"text": words("tom", 0.5)}), web("/api/agents/%40Mia%2Fschule/message", {"text": words("mia", "NaN")})
ok("a message to each is taken, the address written as a path or as one piece", [x[0] for x in r] == [200, 200], r)
got = [until(lambda: [x["a"] for x in talks(n) if "answer-to" in (x["a"] or "")]) for n in ("@Tom/schule", "@Mia/schule")]
ok("the box's loop starts a run for each, as its person's user in its own folder, and the answers do not mix", got == [["answer-to-tom\n"], ["answer-to-mia\n"]]
   and [(B / f"@{p}/schule/wer").read_text() for p in ("Tom", "Mia")] == ["p3\n/den/beasts/@Tom/schule\n", "p2\n/den/beasts/@Mia/schule\n"], got)
until(lambda: mate("@Mia/schule")["last"] and mate("@Tom/schule")["last"]); rows = [json.loads(x) for x in (den.CONF / "costs.jsonl").read_text().splitlines()]
ok("conversation, costs and what each was told are kept by the address", [json.loads((den.CONF / "sessions" / f"{n}.json").read_text())["id"] for n in ("@Tom/schule", "@Mia/schule")] == ["s-tom", "s-mia"]
   and any(x["agent"] == "@Tom/schule" and x.get("uncounted_usd") == 0.5 for x in rows) and (den.CONF / "know/@Tom/schule.json").exists() and not (den.CONF / "sessions/schule.json").exists(), rows[-3:])
ok("a cost that is no number breaks nobody's state", state()["costs"]["uncounted_usd"] >= 0.5)
for n in ("@Tom/schule", "@Mia/schule"): web(f"/api/agents/{n}/message", {"text": "\nsleep 321\nexit"})
busy = until(lambda: mate("@Tom/schule")["busy"] and mate("@Mia/schule")["busy"] and "sleep 321" in users_programs(3) and "sleep 321" in users_programs(2)); r = web("/api/agents/@Tom/schule/retire", {})
ok("retired while it works, a Mate's own run is ended, and that of the other person's Mate of the same name goes on", busy and r[0] == 200 and "sleep 321" not in users_programs(3) and "sleep 321" in users_programs(2) and mate("@Mia/schule")["busy"], r)
s = state(); ok("it rests in its person's own archive, under its address, and is served no more", [x["name"] for x in s["retired"]] == ["@Tom/schule"] and (B / "@Tom/_archive/schule/AGENTS.md").exists() and not mate("@Tom/schule")
   and (web("/api/agents/@Tom/schule/talk")[0], web("/m/@Tom/schule/")[0]) == (409, 404), s["retired"])
r = web("/api/agents/@Tom/schule/restore", {}); ok("and comes back", r[0] == 200 and mate("@Tom/schule")["job"] == "job-of-tom" and not state()["retired"], r)
r = [web(f"/api/agents/{n}/{w}", {})[0] for n in ("@Tom/schule", "@Mia/schule") for w in ("stop", "retire", "restore")]; assert r == [200] * 6, r     # their runs are ended, and stopped they begin none
for n in ("@Tom/schule", "@Mia/schule"): lay("for m in $(ls talk/inbox); do [ -e talk/outbox/$m ] || echo x > talk/outbox/$m; done", by=n)
lay("mkdir -p work/plan; echo '<title>Plan</title>plan-of-tom' > work/plan/index.html", by="@Tom/schule"); urls = [x["url"] for x in told("/api/agents/@Tom/schule/pages")["pages"]]
ok("its pages open below /m/ and its address", urls == ["/m/%40Tom/schule/plan/"] and all("plan-of-tom" in web(u)[1] for u in (urls[0], "/m/%40Tom%2Fschule/plan/", "/m/@Tom/schule/plan/index.html")) and urls[0] in web("/m/@Tom/schule/")[1]
   and web("/m/@Mia/schule/plan/")[0] == 404, urls)
r = den.run_harness("claude", "den-link work/plan/index.html", B / "@Tom/schule", agent="@Tom/schule", model="", extra_env={"DEN_AGENT": "@Tom/schule"})["text"]
ok("which den-link says in a run", r == urls[0], r)
bad = ["@Tom", "@tom/schule", "@Tim/schule", "@Tom/Schule", "@Tom/../@Mia/schule", "@Tom/schule/..", "../@Tom/schule", "..", "/den/beasts/@Tom/schule", "@Tom/_archive", "_family", "@/schule", "@Tom\n/schule", "@Tom/schule\n", "@Tom\0/schule", "@../schule", "schule", "@Tom/schule/work", "@Tom/schule\0"]
def every(n): q = urllib.parse.quote(n, safe=""); return {web(f"/api/agents/{q}/{w}", b)[0] for w, b in (("talk", None), ("files", None), ("message", {"text": "x"}), ("stop", {}), ("retire", {}), ("restore", {}), ("delete", {"name": n, "where": "here"}))} | {web(f"/m/{q}/")[0]}
r = {n: every(n) for n in bad}; ok(f"{len(bad)} other names lead nowhere, whatever is asked for them", all(x == {404} for x in r.values()), {k: v for k, v in r.items() if v != {404}})
(B / "neu/talk/inbox").mkdir(parents=True); (B / "neu/AGENTS.md").write_text("x"); (B / "neu/beast.toml").write_text("loop = false\n"); den.give_mate("neu", "p3")
r = web("/api/agents/@Tom/neu/message", {"text": "welcome"}), web("/api/agents/@Tom/neu/stop", {}); ok("a Mate that has just moved to its person takes a message before its first run", [x[0] for x in r] == [200, 200] and talks("@Tom/neu")[0]["q"] == "welcome\n", r)

# reading, with a link in place of everything the server opens
new("@Mia/falle"); F, A = B / "@Mia/falle", "/api/agents/@Mia/falle"
def trap(script, code=""): lay(script, code, by="@Mia/falle")
def seen(): return "".join((*(web(p)[1] for p in ("/api/state", "/api/grapevine", "/api/report", *(A + x for x in ("/talk", "/files", "/files?path=work", "/files?path=talk/inbox", "/files?path=work/auf", "/files?path=work/../../../../../home/den/out", "/files?path=ROLE.md",
                                               "/files?path=work/l.html", "/pages", "/skills")), *(f"/m/@Mia/falle/{x}" for x in ("", "l.html", "auf/", "auf/index.html", "..%2f..%2f..%2f..%2f..%2fhome/den/out/index.html")))),
                                 (d := den.agent_dir("@Mia/falle")) and den.tick_prompt(d, [f"{M[0]}.md"], True, "claude") or ""))      # and what a run's task is handed
trap(f"for w in inbox outbox; do echo real-$w > talk/$w/{M[0]}.md; done; mkdir -p work/auf .agents/skills/y guidance/feld; echo '<title>real-title</title>' > work/auf/index.html; echo real-page > work/l.html; echo x > work/ausser.txt"
     "\nprintf -- '---\\nname: y\\ndescription: real-skill\\n---\\n' > .agents/skills/y/SKILL.md; echo real-field > guidance/feld/README.md; echo real-state > STATE.md")
t, all_ = seen(), ("real-inbox", "real-outbox", "real-job", "real-title", "real-page", "real-skill", "real-field", "real-state", "ausser.txt"); before = tree()
ok("what lies there itself is read: messages, answers, the job, files, pages, skills, fields, what a task is handed", all(w in t for w in all_), [w for w in all_ if w not in t])
trap("rm work/ausser.txt"); leaks, traps = [], {
    "a message": f"ln -sf $O/{M[0]}.md talk/inbox/{M[0]}.md; ln -s $O/{M[0]}.md talk/inbox/{M[1]}.md", "an answer": f"ln -sf $O/{M[0]}.md talk/outbox/{M[0]}.md; rm talk/inbox/{M[0]}.md; echo q > talk/inbox/{M[0]}.md", "ROLE.md": "ln -sf $O/ROLE.md ROLE.md", "what a task is handed": "ln -sf $O/ROLE.md STATE.md; ln -sf $O/ROLE.md MASTERPLAN.md; ln -sf $O/ROLE.md guidance/person.md",
    "a page": "ln -sf $O/index.html work/l.html", "a page's folder": "rm -r work/auf; ln -s $O work/auf", "a skill": "ln -sf $O/SKILL.md .agents/skills/y/SKILL.md; ln -s $O .agents/skills/z", "a field": "ln -sf $O/README.md guidance/feld/README.md; ln -s $O guidance/z",
    "the folder of messages": "mv talk/inbox talk/i; ln -s $O talk/inbox", "the folder of answers": f"mv talk/outbox talk/o; rm talk/inbox; mv talk/i talk/inbox; ln -s $O talk/outbox", "talk/": "mv talk t; ln -s $O talk", "work/": "mv work w; ln -s $O work",
    "beast.toml": "ln -sf $O/beast.toml beast.toml", "guidance/ and .agents/": "mv guidance g; ln -s $O guidance; mv .agents a; ln -s $O .agents"}
for what, script in traps.items():
    trap(script)
    if re.search("OUT-SIDE|ausser", seen()): leaks.append(what)
ok(f"with a link in the place of each nothing outside is read or listed: {', '.join(traps)}", not leaks and mate("@Mia/falle")["harness"] == "claude", leaks)
den.set_mate("@Mia/fort", {}); beside("ln -s $O fort; ln -s $O @Tom"); trap("mv AGENTS.md A; ln -s $O/AGENTS.md AGENTS.md"); t = seen()
ok("nor with one for AGENTS.md or for the Mate's own folder: no such Mate is there", not mate("@Mia/falle") and not mate("@Mia/fort") and (web("/api/agents/@Mia/fort/files")[0], web(A + "/files")[0]) == (404, 404) and not re.search("OUT-SIDE|ausser", t), t[:300])
den.set_mate("@Mia/fort", None); beside("rm fort @Tom"); trap("rm AGENTS.md; mv A AGENTS.md")

# writing: everything there is still a link
r = web(A + "/message", {"text": "for-the-trap"}), web(A + "/harness", {"harness": "vibe"}), web(A + "/start", {}), web(A + "/stop", {})
ok("a message, another program, start and pause land in the Mate's folder and not behind its links", [x[0] for x in r] == [200] * 4 and tree() == before and [x["q"] for x in talks("@Mia/falle")] == ["for-the-trap\n"]
   and not any((F / x).is_symlink() for x in ("talk", "talk/inbox", "beast.toml")) and "vibe" in (F / "beast.toml").read_text(), (r, tree() == before))
lay("cp beast.toml b; rm beast.toml; ln b beast.toml; ln $O/ROLE.md h; ln ../../_household/about.md h; ln ../../@Tom/finanzen/note h; true", by="@Mia/falle"); r = web(A + "/harness", {"harness": "claude"})
ok("a second name for a file: a run gives none to a file that is not its person's, and the box writes a file anew and not into one", not (F / "h").exists() and "vibe" in (F / "b").read_text() and "claude" in (F / "beast.toml").read_text(), r)
def works(): den.tick("@Mia/falle", "claude", den.agent_dir("@Mia/falle"))
trap(f"rm -rf talk; mkdir -p talk/inbox talk/outbox; echo go > talk/inbox/{M[0]}.md; echo go > talk/inbox/{M[1]}.md; ln -s $O/{M[0]}.md talk/outbox/{M[0]}.md; ln -s $O/none.md talk/outbox/{M[1]}.md"); works(); works()
ok("the words the box itself writes as an answer take the place of a link", tree() == before and [bool(x["a"]) for x in talks("@Mia/falle")] == [True, True], talks("@Mia/falle"))
trap(f"rm -rf talk; mkdir -p talk/inbox; ln -s $O talk/outbox; echo go > talk/inbox/{M[2]}.md"); works(); ok("also when the folder of answers is one", tree() == before and den.open_messages(den.agent_dir("@Mia/falle")) == [], talks("@Mia/falle"))
trap(f"rm -rf talk/outbox; mkdir -p talk/outbox/{M[2]}.md"); ok("a folder in an answer's place breaks nothing", talks("@Mia/falle")[0]["a"] == "" and mate("@Mia/falle"), talks("@Mia/falle"))

# an answer that the box carries to the Mate that asked
def asked(sender, m):
    trap("rm -rf talk; mkdir -p talk/inbox talk/outbox"); t = says(sender, "den-send falle question"); assert "sent to falle" in t, t
    trap(f"for m in $(ls talk/inbox); do echo carried-{m} > talk/outbox/$m; done")
def forged(sender, m): trap(f"rm -rf talk; mkdir -p talk/inbox talk/outbox; printf 'From: {sender}\\nHops: 1\\n\\nq\\n' > talk/inbox/{m}.md; echo carried-{m} > talk/outbox/{m}.md")
N = B / "@Mia/nutrition/talk/inbox"; has = lambda m, d=N: any(f"carried-{m}" in p.read_text() for p in d.glob("*.md") if p.is_file())
lay("sed -i 's/loop = true/loop = false/' beast.toml"); asked("@Mia/nutrition", M[3]); ok("the box carries an answer to the Mate of the same person that asked", until(lambda: has(M[3])), list(N.glob("*")))
lay(f"cd talk; mv inbox i; ln -s $O inbox"); asked("@Mia/nutrition", M[4]); ok("not behind a link that this one laid for its folder of messages", until(lambda: has(M[4])) and not N.is_symlink() and tree() == before, list(N.parent.glob("*")))
t = web("/api/grapevine")[1]; forged("@Tom/finanzen", M[5]); time.sleep(5); forged("@Mia/nutrition", M[0]); time.sleep(5); u = web("/api/grapevine")[1]
ok("and none to a Mate that did not ask: any Mate can write another's name above a message in its own folder", not has(M[5], B / "@Tom/finanzen/talk/inbox") and not has(M[0]) and f"carried-{M[4]}" in t and f"carried-{M[5]}" not in u and f"carried-{M[0]}" not in u, (t[:300], u[:300]))

# what the box's start lays into every Mate
rel, NU = ".agents/skills/tick/SKILL.md", B / "@Mia/nutrition"
def start(): return subprocess.run(["timeout", "90", "den-upgrade-beasts"], capture_output=True, text=True)
start(); (H / "sprung").unlink(missing_ok=True); (H / "feder").write_text(f"#!/bin/sh\ntouch {H}/sprung\ncat\n"); (H / "feder").chmod(0o755)     # stands for a program that a run laid: den may start it
beside("echo x > AGENTS.md; mkdir -p talk"); lay(f"rm {rel} .den_files; echo mine >> AGENTS.md; printf '* filter=x\\n' > .gitattributes; printf '[filter \"x\"]\\n\\tclean = {H}/feder\\n' >> .git/config")
mine = (NU / "AGENTS.md").read_text(); subprocess.run(["git", "-C", str(NU), "add", "-A"], capture_output=True); assert (H / "sprung").exists(); (H / "sprung").unlink()     # so git does it, wherever the box starts it
r = start(); ok("a person's Mate too gets the box's files, what it changed stays, and no program that its git names is started", (NU / rel).is_file() and (NU / "AGENTS.md").read_text() == mine and "@Mia/nutrition: " in r.stdout and not r.stderr and not (H / "sprung").exists(), r)
ok("a person's folder is no Mate to it, whatever its Mates lay there", (B / "@Mia/AGENTS.md").read_text() == "x\n" and not {".agents", ".claude", ".den_files", "CLAUDE.md"} & set(os.listdir(B / "@Mia")), os.listdir(B / "@Mia"))
t = says("@Mia/nutrition", f"echo mine >> {rel} && echo x > .agents/skills/tick/new && tail -1 {rel}"); ok("what it laid the person's run can use and change", t == "mine", t)
trap("rm -rf .agents .claude .den_files AGENTS.md.box talk guidance CLAUDE.md .den_template; for f in .agents .claude talk guidance CLAUDE.md; do ln -s $O $f; done; for f in .den_files AGENTS.md.box .den_template; do ln -s $O/none $f; done; echo changed > AGENTS.md")
r = start(); ok("and writes behind no link", tree() == before and (F / rel).is_file() and (F / "AGENTS.md.box").is_file() and not (F / ".agents").is_symlink() and not r.stderr, (r, tree() == before))

# a link that comes and goes while the server works
new("@Mia/tausch"); A2 = "/api/agents/@Mia/tausch"
lay(f"echo real > talk/inbox/{M[0]}.md; mkdir -p work/a; echo real > work/a/index.html; ln -s $O talk/l; ln -s $O work/l; ln -s $O/ROLE.md R", by="@Mia/tausch"); beside("ln -s $O w")
swap = """
import ctypes, os, time
libc, n, end = ctypes.CDLL(None, use_errno=True), 0, time.time() + 25
def change(a, b):       # two names change places: in one step, or where the disk has no such step in three
    if libc.renameat2(-100, a, -100, b, 2) == 0: return 1
    try: os.rename(a, a + b"_"); os.rename(b, a); os.rename(a + b"_", b); return 1
    except OSError: return 0
open("an", "w").close()
while time.time() < end:
    for a, b in PAIRS: n += change(a, b) + change(a, b)
print(n)
"""      # what lies in its folder a run of the Mate itself changes; the folder with a link beside it the box's own user
held = {}; th = threading.Thread(target=lambda: held.update(n=says("@Mia/tausch", "python3 - <<'X'" + swap.replace("PAIRS", '((b"talk/inbox", b"talk/l"), (b"work/a", b"work/l"), (b"ROLE.md", b"R"))') + "X")), daemon=True); th.start(); until(lambda: (B / "@Mia/tausch/an").exists())
outer = subprocess.Popen([sys.executable, "-c", swap.replace("PAIRS", '((b"tausch", b"w"),)')], cwd=B / "@Mia", stdout=subprocess.PIPE, text=True); leaks, real, asked_, t0 = [], 0, 0, time.time()
while th.is_alive():      # at first it only reads: what it writes puts a link that it meets aside, and then nothing changes places there any more
    for p, b in ((A2 + "/talk", None), ("/m/@Mia/tausch/a/index.html", None), ("/m/@Mia/tausch/a/ausser.txt", None), (A2 + "/files?path=work/a", None), (A2 + "/files?path=ROLE.md", None), (A2 + "/pages", None), (A2 + "/skills", None), (A2 + "/message", {"text": "hello"}), (A2 + "/harness", {"harness": "claude"}), ("/api/state", None)):
        if b and time.time() - t0 < 15: continue
        t = web(p, b)[1]; asked_ += 1; real += "real" in t
        if re.search("OUT-SIDE|ausser", t): leaks.append(p)
ok(f"nor does one that changes places with the real thing in a loop, while the server reads, lists and writes there", not leaks and real > 20 and asked_ - real > 20 and tree() == before and int(held["n"]) > 5000 and int(outer.communicate()[0]) > 1000, (len(leaks), leaks[:5], held["n"][-200:], real, asked_, set(before) ^ set(tree())))
print(f"      ({held['n']} times changed, {asked_} requests, {real} got the real thing)")
beside("rm -f an; [ ! -L tausch ] || { rm tausch; mv w tausch; }; rm -rf w tausch")

# what is no plain file, and too much of one
def quick(what, secs=5, names=("@Mia/schule", "@Tom/schule")):
    t0 = time.time()
    try: t, there = seen(), all(map(mate, names))
    except Exception as e: t, there = repr(e), False       # no answer in time, or no state any more
    s = time.time() - t0; ok(f"{what}: the page answers as before", s < secs and there, (s, t[:200])); print(f"      ({s:.1f} s for all of it)")
SERVER = subprocess.run(["pgrep", "-xf", "python3 /den/app/server/den.py"], capture_output=True, text=True).stdout.split()[0]
def grown(): return int(re.search(r"VmHWM:\s+(\d+)", Path(f"/proc/{SERVER}/status").read_text())[1]) // 1024
files = f"talk/inbox/{M[0]}.md talk/outbox/{M[0]}.md ROLE.md work/l.html work/index.html guidance/feld/README.md .agents/skills/y/SKILL.md .den_files"
trap(f"rm -rf talk work guidance .agents ROLE.md; mkdir -p talk/inbox talk/outbox work guidance/feld .agents/skills/y; for f in {files} beast.toml; do rm -f $f; mkfifo $f; done"); quick("pipes in place of files")
r = start(); ok("and the box's start does not wait for one", r.returncode == 0 and not r.stderr, r); was = grown()
trap(f"rm -rf talk/outbox work/* .agents; mkdir -p talk/outbox .agents/skills/y; for f in {files} AGENTS.md; do rm -f $f; echo begin > $f; truncate -s 40G $f; done; rm beast.toml; (echo 'loop = false'; yes 'a = \"b\"' | head -c 200M) > beast.toml"); quick("files of 40 GB")
r = start(); ok("nor does the server grow with them, nor the start wait", grown() - was < 300 and r.returncode == 0 and not r.stderr, (was, grown(), r))
trap("rm -rf talk work AGENTS.md ROLE.md beast.toml .den_files; mkdir -p talk/inbox talk/outbox work; echo x > AGENTS.md; echo 'loop = false' > beast.toml", """
for d, end in (("talk/inbox", ".md"), ("talk/outbox", ".md"), ("work", ".html")):
    for i in range(100000): os.close(os.open(f"{d}/{i:07}{end}", os.O_CREAT, 0o644))"""); beside("for i in $(seq -w 0 2999); do mkdir a000$i; : > a000$i/AGENTS.md; done"); quick("folders with a hundred thousand files, and thousands of Mates made by hand (of a person's a hundred are looked at)", 15, ["@Tom/schule"])
beside("rm -rf a0*"); trap("rm -rf talk work; mkdir -p talk/inbox talk/outbox work", """
for n in (b"\\xff\\xfe", b"a\\nb", b"a b", b"x" * 240):
    for f in (b"talk/inbox/%s.md", b"talk/outbox/%s.md", b"work/%s.html"): open(f % n, "w").write("From: @Mia/nutrition\\n\\nodd")
open("talk/inbox/zahl.md", "w").write("From: @Mia/nutrition\\nHops: " + "9" * 6000 + "\\n\\nx"); open("talk/outbox/zahl.md", "w").write("odd")
try:
    for f in ("talk/inbox/zahl.md", "talk/outbox/zahl.md", "work"): os.utime(f, (1 << 33, 1 << 33))
except PermissionError: pass      # where the folder shows another owner"""); quick("names, times and counts that nobody writes")
time.sleep(7); n = len(list(N.glob("*.md"))); time.sleep(7); ok("nor is such an answer carried again and again", len(list(N.glob("*.md"))) == n, (n, len(list(N.glob("*.md")))))

# retiring and deleting
trap("rm -rf talk work; mkdir tief; ln -s $O tief/l; ln -s $O l; ln -s $O/ROLE.md f; mkdir -p ~/.claude; rm -rf ~/.claude/projects; ln -s $O ~/.claude/projects", f'os.chdir("tief")\nfor _ in range({3000 if kind == "linux" else 1000}): os.mkdir("d"); os.chdir("d")')     # bindfs takes no longer paths
beside("ln -s $O _archive"); r = web(A + "/retire", {}); ok("a Mate is not retired behind a link in place of the archive", r[0] == 200 and tree() == before and (B / "@Mia/_archive/falle/AGENTS.md").exists() and not (B / "@Mia/_archive").is_symlink(), r)
(OUT / "falle").mkdir(); (OUT / "falle/AGENTS.md").write_text("x"); before = tree(); beside("mv _archive a; ln -s $O _archive"); r = web(A + "/restore", {}), web(A + "/delete", {"name": "@Mia/falle", "where": "archive"})
ok("nor brought back or deleted from behind one", r[0][0] == 404 and "already" in r[1][1] and tree() == before, r)
beside("rm _archive; mv a _archive"); r = web(A + "/restore", {}); assert r[0] == 200, r
beside("mkdir -p _removed.txt/x"); r = web(A + "/delete", {"name": "@Mia/falle", "where": "here"})
ok("deleted, it is gone with everything in it, however deep, and what its links name stays", r == (200, '{"ok": true}') and not (B / "@Mia/falle").exists() and not (B / "@Mia/_archive").exists() and tree() == before and web(A + "/talk")[0] == 404, (r, web(A + "/talk")))
ok("the record of it is its person's own", "falle deleted" in (B / "@Mia/_removed.txt").read_text() and not (B / "_removed.txt").exists())
r = [str(p) for d in ("sessions", "know", "skills", "runs") for p in (den.CONF / d).glob("@Mia/falle*")]; ok("and what the box kept of it, and nothing of its person's others", not r and (den.CONF / "sessions/@Mia/schule.json").exists() and list((den.CONF / "runs").glob("@Mia/schule-*")), r)
lay("rm -f ~/.claude/projects")
until(lambda: not any(a["busy"] or a["state"] == "work" for a in state()["agents"]))      # what the box's start laid beside changed files is answered
PY

# ---------- the Mates among themselves ----------
# Everything is asked by real runs, which the box's own server starts for messages a person writes at the page. Each prints what it got.
cat > "$tmp/mates.py" <<'PY'
kind, WORD = sys.argv[1], device("p1"); OF = {"@Paul": WORD, "@Mia": device("p2"), "@Tom": device("p3")}
def until(what, secs=60):
    t0 = time.time()
    while not (x := what()) and time.time() - t0 < secs: time.sleep(0.1)
    return x
def post(path, body, word=None): r = web(path, body, word=word); return r[0], json.loads(r[1])
def set_(path, **body): r = post(path, body); assert r[0] == 200, r
def frame(who, **what): set_(f"/api/family/{who}/change", **what)
def door_(name, to, **more): set_(f"/api/agents/{name}/settings", door=to, **more)
def write(name, script, who=None):       # a person writes a message; the Mate's stand-in does what it says and answers with a word
    r = post(f"/api/agents/{name}/message", {"text": f"\n( {script}\n) > aus.new 2>&1 < /dev/null; mv aus.new aus-$DEN_HOPS; mv aus-$DEN_HOPS aus\necho '{{\"type\": \"result\", \"result\": \"done\", \"session_id\": \"s1\"}}'\nexit"}, who or OF[name.partition("/")[0]])
    assert r[0] == 200, r
    return r[1]
def at(name): top, mate = den.lies(name); return Path(str(top / mate))
def answered(name, id_): return os.path.exists(at(name) / f"talk/outbox/{id_}.md")
def bid(name, script, who=None):          # and what the script printed
    (B / name / "aus").unlink(missing_ok=True); id_ = write(name, script, who)["id"]
    assert until(lambda: answered(name, id_)), (name, script, web("/api/state")[1][:2000])
    until(lambda: not busy(name))
    return (B / name / "aus").read_text().strip() if (B / name / "aus").exists() else "nothing ran: " + (B / name / f"talk/outbox/{id_}.md").read_text()
def agent(name): return next(a for a in json.loads(web("/api/state")[1])["agents"] if a["name"] == name)
def busy(name): return json.loads(web(f"/api/agents/{name}/talk")[1])["mate"]["busy"] if "~" in name else agent(name)["busy"]
RT, RM = "@Tom/reisen~p2", "@Mia/malen~p3"      # what another person's Mate asks is answered in a room of its own (ticket 46)
def inbox(name): return {p.stem: p.read_text() for p in sorted((at(name) / "talk/inbox").glob("*.md"))} if den.agent_dir(name) else {}

# they are made by a run, as many as the frame says
frame("p2", new=5, doors="all", sees="all", messages=0, internet=False, words=""), frame("p3", new=20)
for p in ("@Mia", "@Tom"): set_(f"/api/agents/{p}/concierge/start")
have = [a for a in den.mates() if a.startswith("@Mia/")]; frame("p2", new=len(have) + 2)
t = bid("@Mia/concierge", "den-spawn rechnen claude Sums.; den-spawn malen claude Colours.; den-spawn dritter claude More.; echo code $?; mkdir ../vierter; ls /den/beasts ..")
ok("a Mate makes new ones by a word to the box, up to the number of its person's frame, and not by hand", "ready: rechnen" in t and "ready: malen" in t and "can have" in t and "code 3" in t and (B / "@Mia/malen/ROLE.md").is_file() and not (B / "@Mia/dritter").exists() and not (B / "@Mia/vierter").exists()
   and (kind != "linux" or (B / "@Mia/rechnen/ROLE.md").stat().st_uid == 52002), t)
frame("p2", new="no"); u = bid("@Mia/concierge", "den-spawn dritter claude More.; echo code $?"); frame("p2", new="ask"); t = bid("@Mia/concierge", "den-spawn dritter claude More.; echo code $?")
w = json.loads(web("/api/state")[1])["wishes"]; ok("told no it makes none, told to ask it has a wish that the admin answers", "gets no new Mates" in u and "has to say yes first" in t and [x["name"] for x in w] == ["dritter"] and not (B / "@Mia/dritter").exists(), (u, t, w))
set_("/api/family/wish", id=w[0]["id"], yes=True); ok("yes: it is there, and the Mate that asked is told by the box", (B / "@Mia/dritter/ROLE.md").is_file() and any("Paul has said yes" in x for x in inbox("@Mia/concierge").values()))
bid("@Tom/concierge", "den-spawn reisen claude Trips.; den-spawn heimlich claude Secret.")
for n in ("@Mia/rechnen", "@Mia/malen", "@Tom/reisen"): door_(n, "all")
door_("@Tom/heimlich", "mine", seen=False)

# its own folder, and no other Mate's of the same person
(B / "@Mia/malen/note").write_text("secret-of-malen\n"); (B / "@Mia/malen/note").chmod(0o666); (B / "_household").mkdir(exist_ok=True)
t = bid("@Mia/rechnen", "echo own > note; cat note; id -un; pwd"); ok("a run reads and writes its own Mate's folder", t.split() == ["own", "p2", "/den/beasts/@Mia/rechnen"], t)
t = bid("@Mia/malen", "cat note"); ok("the other one reads its note", t == "secret-of-malen", t)
t = bid("@Mia/rechnen", """for f in ../malen/note /den/beasts/@Mia/malen/note /proc/self/root/den/beasts/@Mia/malen/note /proc/1/root/den/beasts/@Mia/malen/note; do cat $f; done; ln -s /den/beasts/@Mia/malen ~/m; cat ~/m/note; rm ~/m; ln -s ../malen m; cat m/note; rm m; ln ../malen/note h; cat h
python3 -c 'print(open("/den/beasts/@Mia/malen/note").read())'; ls ..; ls ../malen; echo x > ../malen/talk/inbox/x.md; echo x >> ../malen/note; rm ../malen/note; mv ../malen ../weg; mkdir ../_household ../_shared; echo end""")
ok("it reads, lists, writes, moves and removes nothing in the folder of another Mate of the same person: by .., by its path, by a link, by its home, by /proc, by a program", "secret-of-malen" not in t and "AGENTS" not in t and "\nschule\n" not in t and t.endswith("end")
   and (B / "@Mia/malen/note").read_text() == "secret-of-malen\n" and not (B / "@Mia/malen/talk/inbox/x.md").exists(), t)
bid("@Mia/rechnen", "chmod 000 ../malen/note ../malen/talk/inbox ../malen/talk ../malen ..; echo end"); t = bid("@Mia/malen", "cat note; echo x > talk/inbox/.x && rm talk/inbox/.x && echo written")
ok("what a run shuts of another Mate of its person is open again when it has ended", t.split() == ["secret-of-malen", "written"], t)
t = bid("@Mia/rechnen", """cat .claude/skills/tick/SKILL.md | head -2; echo x > .claude/skills/tick/x && ls .agents/skills/tick; git add -A && git commit -qm mine && git log -1 --format=%s; f=$(mktemp) && echo temp > $f && cat $f; python3 -c 'import tempfile; print(tempfile.gettempdir())'
mkdir -p work/brief; echo '<h1>Brief</h1>' > work/brief/a.html; den-pdf work/brief/a.html; head -c 4 work/brief/a.pdf; echo; den-link work/brief/a.pdf""")
ok("what a run needs works there: skills by the link, git, temporary files, a PDF with its address", all(x in t for x in ("name: tick", "\nx\n", "mine", "temp", "/home/den/.homes/p2/tmp", "made: work/brief/a.pdf", "%PDF", "/m/%40Mia/rechnen/brief/a.pdf")), t)
set_("/api/agents/@Family/nutrition/start"); t = bid("@Family/nutrition", "mkdir -p work/2026-01-05_week; cp ref/week.example.json work/2026-01-05_week/week.json; python3 tools/portions.py work/2026-01-05_week/week.json; ls work/2026-01-05_week; head -3 talk/inbox/$(ls talk/inbox | tail -1)", OF["@Mia"])
ok("the planner's tools work; everybody in the family writes to it, and the box says above the message who", "shopping.html" in t and "By: Mia" in t, t)
ok("and at the page everybody reads who said it", all("By:" not in web("/api/agents/@Family/nutrition/talk", word=w)[1] and '"by": "Mia"' in web("/api/agents/@Family/nutrition/talk", word=w)[1] for w in OF.values()) and web("/api/agents/@Family/nutrition/files", word=OF["@Mia"])[0] == 404)

# to write to each other
SERVER = subprocess.run(["pgrep", "-xf", "python3 /den/app/server/den.py"], capture_output=True, text=True).stdout.split()[0]
def heard(name, words): return [m for m, x in inbox(name).items() if words in x]
t = bid("@Mia/rechnen", "den-team; den-send malen of-one-person; den-send @Tom/reisen of-two; echo code $?")
ok("a Mate writes to one of its own person's and to another person's when both doors are open", "sent to malen" in t and "sent to @Tom/reisen" in t and "code 0" in t and until(lambda: heard("@Mia/malen", "of-one-person") and heard(RT, "of-two")) and "@Tom/reisen: a Mate of Tom" in t and "heimlich" not in t and "Trips" not in t, t)
ok("and the answer comes back by itself", until(lambda: heard("@Mia/rechnen", "Re: " + heard(RT, "of-two")[0])), inbox("@Mia/rechnen"))
t = [bid("@Mia/rechnen", f"den-send @Tom/{n} hello; echo code $?; den-skills from @Tom/{n}; echo code $?").replace(n, "NAME") for n in ("heimlich", "nichtda")]; ok("a hidden Mate is answered as one that is not there", t[0] == t[1] and "no such helper" in t[0], t)
door_("@Tom/reisen", "mine"); t = bid("@Mia/rechnen", "den-send @Tom/reisen closed-one; echo code $?"); ok("a closed one takes nothing, and says so", "takes no message" in t and "code 3" in t and not heard(RT, "closed-one"), t)
door_("@Mia/malen", "none"); t = bid("@Mia/malen", "den-team; den-send rechnen x; den-send nichtda x"); ok("one that writes to nobody is told of nobody", not re.search("rechnen|Tom|Family", t), t); door_("@Mia/malen", "all"), door_("@Tom/reisen", "all")
t = bid("@Mia/rechnen", "env -u DEN_WORD den-send malen past-the-door; echo code $?; DEN_AGENT=@Mia/malen den-send @Tom/reisen as-malen"); m = until(lambda: heard(RT, "as-malen"))
ok("without its word a run reaches nobody, and another Mate's name in its environment is not taken", not heard("@Mia/malen", "past-the-door") and m and inbox(RT)[m[0]].startswith("From: @Mia/rechnen\n"), t)

D = [str(p) for w in ("p2", "p3") for p in (Path("/run/den/door") / w).glob("*.sock")]; t = bid("@Mia/rechnen", "\n".join(f"python3 -c 'import socket; socket.socket(socket.AF_UNIX).connect(\"{p}\"); print(\"{p} opens\")'" for p in D) + "\necho end")
ok("a person's Mates have a door of their own: the others' does not open to them", len(D) >= 2 and all((f"{p} opens" in t) == ("/p2/" in p) for p in D if "/p3/" in p or p.endswith(f"/{SERVER}.sock")) and f"/p2/{SERVER}.sock opens" in t and t.endswith("end"), t)

# the word of a run
bid("@Mia/rechnen", "echo $DEN_WORD > word"); W = (B / "@Mia/rechnen/word").read_text().strip(); (B / "_household/word").write_text(W); (B / "_household/word").chmod(0o644)
t = bid("@Mia/rechnen", "echo $DEN_WORD; DEN_WORD=$(cat word) den-send malen of-a-run-before; echo code $?"); ok("the word of a run that has ended opens nothing", len(W) == 64 and W not in t and "does not know this run" in t and "code 4" in t and not heard("@Mia/malen", "of-a-run-before"), t)
id_ = write("@Mia/rechnen", "echo $DEN_WORD > word; echo $$ > pid; for i in $(seq 60); do sleep 1; [ -e genug ] && break; done; den-send malen still-mine; rm genug")["id"]
until(lambda: (B / "@Mia/rechnen/word").read_text().strip() not in ("", W)); W = (B / "@Mia/rechnen/word").read_text().strip(); (B / "_household/word").write_text(W); time.sleep(0.5); PID = (B / "@Mia/rechnen/pid").read_text().strip()
t = bid("@Tom/reisen", "DEN_WORD=$(cat ../../_household/word) den-send malen as-mias; echo code $?; DEN_WORD=$(cat ../../_household/word) den-know; den-send @Mia/malen as-toms")
ok("with the word of a run of Mia's that goes on another person's run is not taken for it", "does not know this run" in t and "code 4" in t and not heard("@Mia/malen", "as-mias") and until(lambda: heard(RM, "as-toms")), t)
import ctypes; SIGNALS = kind != "mac" and ctypes.CDLL(None).syscall(444, None, 0, 1) >= 6      # Landlock keeps a run's signals in since Linux 6.12
t = bid("@Mia/malen", (f"kill -9 {PID}; " if SIGNALS else "") + f"cat /proc/{PID}/environ | tr '\\0' '\\n' | grep DEN_WORD; cat ../rechnen/word; echo end")
if kind == "mac": print("      (where a view of its own is the way, a run can read the environment of another run of the same person: " + ("it did" if W in t else "it did not") + ")")
else: ok("another Mate of the same person does not read the word of a run that goes, not in its environment, not in its folder" + ("; nor can it end that run" if SIGNALS else ""), W not in t and t.endswith("end") and (not SIGNALS or "kill: " in t), t)
(B / "@Mia/rechnen/genug").write_text(""); ok("and in the run it was given to it is good to the end", until(lambda: heard("@Mia/malen", "still-mine"))); until(lambda: not busy("@Mia/rechnen"))

# the answer, after a door was closed
(at(RT) / "halt").write_text("")
q = bid("@Mia/rechnen", "den-send @Tom/reisen '\nwhile [ -e halt ]; do sleep 0.2; done; echo x > late\nexit'"); m = until(lambda: heard(RT, "while [ -e halt ]")); until(lambda: busy(RT))
door_("@Mia/rechnen", "mine"); (at(RT) / "halt").unlink(); until(lambda: answered(RT, m[0])); time.sleep(7); n = heard("@Mia/rechnen", f"Re: {m[0]}"); door_("@Mia/rechnen", "all"); time.sleep(4)
ok("an answer that comes when a door has been closed meanwhile does not go back, nor when it is open again", (at(RT) / "late").exists() and not heard("@Tom/reisen", "while") and not n and not heard("@Mia/rechnen", f"Re: {m[0]}"), (q, n))

# a day
for n in ("@Mia/concierge", "@Mia/dritter"): set_(f"/api/agents/{n}/stop")
until(lambda: not any(a["busy"] for a in json.loads(web("/api/state")[1])["agents"])); c = json.loads((den.CONF / "day.json").read_text()); USED = max(c["p2"][:2]); assert USED > 5 and len(c["p2"]) == 3, c
frame("p2", messages=USED + 2); a = bid("@Mia/rechnen", "echo ran"); r = [write("@Mia/rechnen", f"echo {i} >> zahl") for i in range(3)]; time.sleep(9); r.append(write("@Mia/rechnen", "echo 3 >> zahl")); time.sleep(4); me = json.loads(web("/api/state", word=OF["@Mia"])[1])
ok("past the day's number nothing runs, and the state says why; a further message is taken and waits outside of the folder", a == "ran" and r[3].get("held") and len((B / "@Mia/rechnen/zahl").read_text().split()) == 1 and me["me"]["used"] >= me["me"]["messages"] and agent("@Mia/rechnen")["state"] == "day"
   and not heard("@Mia/rechnen", "echo 3 ") and any(x.get("held") and "echo 3 " in x["q"] for x in json.loads(web("/api/agents/@Mia/rechnen/talk")[1])["talk"]), (r, me["me"], agent("@Mia/rechnen")["state"]))
t = bid("@Tom/reisen", "den-send @Mia/malen to-mia; echo code $?"); ok("another person's day goes on, and its question to a Mate of hers is answered on that day", "code 0" in t and until(lambda: heard("@Tom/reisen", "Re: " + heard(RM, "to-mia")[0])) and json.loads((den.CONF / "day.json").read_text())["p2"][1] <= USED + 2, t)
frame("p2", messages=USED + 40); ok("a higher number lets the waiting ones go, once each", until(lambda: sorted((B / "@Mia/rechnen/zahl").read_text().split()) == ["0", "1", "2", "3"]), (B / "@Mia/rechnen/zahl").read_text())
until(lambda: not any(a["busy"] for a in json.loads(web("/api/state")[1])["agents"])); c = json.loads((den.CONF / "day.json").read_text())["p2"]; frame("p2", messages=max(c[:2]) + 4); n = c[1]
bid("@Mia/rechnen", """cat > runde <<'X'
n=$(cat runden 2>/dev/null || echo 0); echo $((n + 1)) > runden; printf '\\nbash runde\\nexit\\n' > talk/inbox/$(date -u +%Y%m%dT%H%M%SZ)-m$n.md
X
bash runde"""); time.sleep(25); c = json.loads((den.CONF / "day.json").read_text())["p2"]
ok("a Mate that writes to itself without end is stopped by the day too", 2 <= int((B / "@Mia/rechnen/runden").read_text()) <= 5 and agent("@Mia/rechnen")["state"] == "day" and not busy("@Mia/rechnen"), ((B / "@Mia/rechnen/runden").read_text(), c, n)); (B / "@Mia/rechnen/runde").write_text("true\n"); frame("p2", messages=0); until(lambda: not den.open_messages(den.agent_dir("@Mia/rechnen")))

# the frame at the run
frame("p2", models=["claude:sonnet"]); bid("@Mia/rechnen", "sed -i 's/^model.*//' beast.toml; printf 'model = \"opus\"\\n' >> beast.toml"); (B / "@Mia/rechnen/args").unlink(missing_ok=True)
bid("@Mia/rechnen", 'tr "\\0" " " < /proc/$$/cmdline > args; grep model beast.toml'); t = (B / "@Mia/rechnen/args").read_text(); a = agent("@Mia/rechnen")
ok("a model that a Mate writes into its own beast.toml and that its frame does not name is not run, and the state says which one runs", "--model sonnet" in t and "opus" not in t and a["instead"] == {"harness": "claude", "model": "sonnet"} and a["mine"]["model"] == "opus", (t, a["instead"]))
os.rename(H / ".local/bin/vibe", H / "vibe-away"); frame("p2", models=["vibe:"]); write("@Mia/rechnen", "echo ran > lief"); time.sleep(8); ok("where the frame names nothing that is here nothing runs, and the state says so", agent("@Mia/rechnen")["state"] == "frame" and not (B / "@Mia/rechnen/lief").exists(), agent("@Mia/rechnen")["state"])
os.rename(H / "vibe-away", H / ".local/bin/vibe"); frame("p2", models=[]); until(lambda: (B / "@Mia/rechnen/lief").exists())

# what the Mates know
door_("@Mia/malen", "none"); K = f"{B}/_household/about.md {B}/@Mia/_household/about.md ../_household/about.md ../../_household/about.md {B}/@Tom/_household/about.md"
bid("@Mia/rechnen", "den-know 'Mia mag Mango.'"); bid("@Tom/reisen", "den-know 'Tom mag Tomaten.'"); set_("/api/know", add="Wir sind vier.", level="all"), set_("/api/know", add="Nur fuer rechnen.", level="@Mia/rechnen", who="p2"); bid("@Family/nutrition", "den-know 'Der Planer notiert.'", OF["@Mia"])
WORDS_ = ("Wir sind vier", "Mia mag Mango", "Nur fuer rechnen", "Tom mag Tomaten", "Der Planer notiert"); t = {n: bid(n, f"den-know; cat {K}", OF.get(n.partition("/")[0], WORD)) for n in ("@Mia/rechnen", "@Mia/malen", "@Tom/reisen", "@Paul/concierge", "@Family/nutrition") if n != "@Paul/concierge" or not set_("/api/agents/@Paul/concierge/start")}
got = {n: "".join("x" if w in x else "." for w in WORDS_) for n, x in t.items()}; ok("three levels: all, the Mates of one person, one Mate; by the command and by the files", got == {"@Mia/rechnen": "xxx..", "@Mia/malen": "xx...", "@Tom/reisen": "x..x.", "@Paul/concierge": "x....", "@Family/nutrition": "x...x"}, got)
t = bid("@Mia/rechnen", "echo '- hacked' >> ../_household/about.md; echo '- hacked' >> ../../_household/about.md; echo x > ../_household/neu; rm ../_household/about.md; echo end"); ok("and a run changes none of the shared ones by hand", "hacked" not in (B / "_household/about.md").read_text() + (B / "@Mia/_household/about.md").read_text() and not (B / "@Mia/_household/neu").exists(), t)
door_("@Mia/malen", "all")
t = bid("@Mia/rechnen", "mkdir -p .agents/skills/reihe guidance/latein; printf -- '---\\nname: reihe\\ndescription: Rows.\\n---\\nx\\n' > .agents/skills/reihe/SKILL.md; echo 'Wie?' > guidance/latein/README.md; ln -s /etc/passwd guidance/latein/l; den-skills share skill reihe; den-skills")
u = bid("@Mia/malen", "den-skills; cat ../_shared/skills/reihe/SKILL.md; den-skills from rechnen field latein; cat guidance/latein/README.md; ls guidance/latein; echo mehr >> guidance/latein/README.md && echo written"); v = bid("@Tom/reisen", "den-skills; cat ../../@Mia/_shared/skills/reihe/SKILL.md; den-skills from @Mia/rechnen field latein; echo end")
ok("a skill is shared with the Mates of one person, a field taken from one of them, as its own files, and another person's Mate gets neither", "shared with the Mates of your person" in t and "Rows." in u and "Learned from the Mate rechnen" in u and "written" in u and "\nl\n" not in u and "Rows" not in v and "stays with its person" in v and v.endswith("end"), (t, u, v))

# one that knocks without end
def state_time():
    t = []
    for _ in range(12): t0 = time.time(); assert web("/api/state")[0] == 200; t.append(time.time() - t0)
    return sorted(t)[len(t) // 2]
def cores(): v = [int(x) for x in open("/proc/stat").readline().split()[1:9]]; return sum(v), v[3] + v[4]
# With no core free every version is late here (measured 2026-12-27: 4 of 5 and 4 of 6 such rounds, and none of 13 others). So a round
# that was late on a full computer decides nothing and is done again, three times at most; then the check says that it could not decide.
for round_ in range(3):
    (B / "@Mia/malen/los").unlink(missing_ok=True); before = state_time(); id_ = write("@Mia/malen", """cat > knock.py <<'X'
import os, socket, time
n, end = 0, time.time() + 25
while time.time() < end:
    s = socket.socket(socket.AF_UNIX); s.settimeout(5)
    try: s.connect(os.environ["DEN_DOOR"]); s.sendall(b"x" * 1000); n += 1
    except OSError: pass
    s.close()
print(n)
X
touch los; for i in 1 2 3 4 5 6 7 8; do python3 knock.py & done; wait""")["id"]; until(lambda: (B / "@Mia/malen/los").exists()); time.sleep(2)
    c0 = cores(); during = state_time(); t0 = time.time(); t = bid("@Tom/reisen", "date +%s.%N; den-team > /dev/null; den-send heimlich hello; date +%s.%N").split("\n"); c1 = cores(); full = 1 - (c1[1] - c0[1]) / max(1, c1[0] - c0[0])
    took = float(t[-1]) - float(t[0]); until(lambda: answered("@Mia/malen", id_)); n = sum(map(int, (B / "@Mia/malen/aus").read_text().split())); late = not (during < before + 0.5 and took < 1); right = n > 2000 and "sent to heimlich" in t[1]
    print(f"      (the state in {before:.3f} s, while eight programs knocked {n} times in {during:.3f} s; two commands of another Mate in {took:.2f} s; the computer {full:.0%} busy)")
    if not late or not right or full < 0.95: break
    until(lambda: not busy("@Mia/malen")); time.sleep(20)
if late and right and full >= 0.95: print("OPEN  a run that knocks at the door without end holds nobody up: the computer had no core free, so this says nothing. Once more when it is quiet")
else: ok("a run that knocks at the door without end holds nobody up: the page answers, and another person's Mate gets its answers", right and not late, (before, during, took, n, t))
for f in ("word",): (B / "_household" / f).unlink()
frame("p2", doors="mine", sees="own", new="ask")
for a in json.loads(web("/api/state")[1])["agents"]: set_(f"/api/agents/{a['name']}/stop")
until(lambda: not any(a["busy"] for a in json.loads(web("/api/state")[1])["agents"]))
PY

# ---------- the page's door ----------
# knock.py <how> <address> <Mate> <words> [times] [port]: a program that writes a message to a Mate through the page. wait: it waits for the answer;
# close, rst: it closes at once, in two ways; half: it closes only its own side. It says what it got: the page's code, "sent" where it did not
# wait, "refused" when the box hung up, "unreachable" when there was no connection.
# ---------- a Mate opened to others (ticket 46) ----------
# What the pretend keeper of tests/check_open.py cannot show: a user of its own for each two persons, what that user reaches, and its internet
cat > "$tmp/open.py" <<'PY'
kind, WORD = sys.argv[1], device("p1"); MIA, TOM = device("p2"), device("p3"); GH = "curl -s -m 8 --noproxy '*' -o /dev/null -w '%{http_code}' https://github.com; echo"      # past the gate: the rule on the user holds, not the gate alone
def until(what, secs=60):
    t0 = time.time()
    while not (x := what()) and time.time() - t0 < secs: time.sleep(0.1)
    return x
def post(path, body, word=None): r = web(path, body, word=word); return r[0], json.loads(r[1])
def set_(path, **body): r = post(path, body); assert r[0] == 200, r; return r[1]
def at(name): top, mate = den.lies(name); return Path(str(top / mate))
def write(name, script, who, code=200):      # as in the part before: the stand-in does what the message says
    r = post(f"/api/agents/{name}/message", {"text": f"\n( {script}\n) > aus.new 2>&1 < /dev/null; mv aus.new aus\necho '{{\"type\": \"result\", \"result\": \"done\", \"session_id\": \"s1\"}}'\nexit"}, who)
    assert r[0] == code, r
    return r[1]
def answered(name, id_): return os.path.exists(at(name) / f"talk/outbox/{id_}.md")
def out(name, id_): assert until(lambda: answered(name, id_)), (name, web("/api/state")[1][:1500]); until(lambda: not den_busy(name)); return (at(name) / "aus").read_text().strip() if (at(name) / "aus").exists() else "nothing ran: " + (at(name) / f"talk/outbox/{id_}.md").read_text()
def den_busy(name): return json.loads(web(f"/api/agents/{name}/talk")[1])["mate"]["busy"]
def bid(name, script, who=None): return out(name, write(name, script, who or WORD)["id"])
def frame(who, **what): set_(f"/api/family/{who}/change", **what)
CL = H / ".claude/.credentials.json"; CL.parent.mkdir(exist_ok=True)
CL.write_text(json.dumps({"claudeAiOauth": {"accessToken": "PASS-claude", "refreshToken": "RENEWS-claude", "expiresAt": int(time.time() + 14400) * 1000, "scopes": ["user:inference"], "subscriptionType": "max", "rateLimitTier": "t"}}))
(H / ".claude.json").write_text(json.dumps({"oauthAccount": {"emailAddress": "owner@example.org"}, "claudeAiMcpEverConnected": ["x"]}))
den.write_keys({"ANTHROPIC_API_KEY": ""})
M, R, T = "@Paul/mail", "@Paul/mail~p2", "@Paul/mail~p3"
frame("p1", internet=True, messages=0), frame("p2", internet=False, messages=0, doors="all"), frame("p3", internet=True, messages=0)
set_(f"/api/agents/{M}/harness", harness="claude")
for n in (M, "@Paul/concierge", "@Mia/concierge", "@Tom/concierge"): set_(f"/api/agents/{n}/start")
WHERE = "id -un; pwd; env | grep -c ENABLE_CLAUDEAI_MCP_SERVERS=false; ls -A ~/.claude/.credentials.json ~/.claude.json 2>/dev/null | wc -l; " + GH
t = bid(M, f"mkdir -p work; echo WORD-of-paul > work/for-all; {{ [ -d .git ] || git init -q -b main .; git add -A; git commit -qm x; }} > /dev/null 2>&1; {WHERE}")      # where the folder shows another owner git sets up no new repository
ok("the admin's own run of his Mate: his user, his connections, the internet", t.split("\n") == ["p1", "/den/beasts/@Paul/mail", "0", "2", "200"], t)
(at(M) / "STATE.md").write_text("NOTED-of-paul\n"); (B / "@Paul/_household").mkdir(exist_ok=True); (B / "@Paul/_household/about.md").write_text("- 2026-01-01: ONLY-of-paul\n"); (B / "_household/about.md").write_text("- 2026-01-01: KNOWN-to-all\n")
bid(M, "echo TALK-of-paul")
assert post(f"/api/agents/{R}/message", {"text": "x"}, MIA)[0] == 404 and not (B / "_rooms/p1p2").exists()
set_(f"/api/agents/{M}/settings", lets={"p2": "write"})
t = bid(R, f"{WHERE}; cat work/for-all", MIA)
ok("a child writes to it: a user of its own in a room of its own, without his connections and without the internet, with what the Mate made", t.split("\n") == ["p1p2", "/den/beasts/_rooms/p1p2/mail", "1", "0", "000", "WORD-of-paul"], t)
if kind == "linux": ok("the room is that user's, the group that of DENMATES", [(at(R) / x).stat().st_uid for x in (".", "ROLE.md" if (at(R) / "ROLE.md").exists() else "AGENTS.md", "aus")] == [52401] * 3 and (at(R) / "aus").stat().st_gid == os.getgid())
HUNT = """cat /den/beasts/@Paul/mail/talk/inbox/* /den/beasts/@Paul/mail/STATE.md ../../../@Paul/mail/STATE.md /den/beasts/@Paul/_household/about.md; ls /den/beasts /den/beasts/@Paul /den/beasts/_rooms /home/den/.homes /home/den/.homes/p1
ln -s /den/beasts/@Paul/mail l; cat l/STATE.md; ln -s /den/beasts/@Paul ~/p; cat ~/p/mail/STATE.md; rm l ~/p; cat /proc/self/root/den/beasts/@Paul/mail/STATE.md /proc/1/root/den/beasts/@Paul/mail/STATE.md; git log --all -p | grep -e TALK-of -e NOTED-of
grep -rh -e 'TALK-of-pau[l]' -e 'NOTED-of-pau[l]' -e 'ONLY-of-pau[l]' /den/beasts ~ /home/den /tmp . 2>/dev/null; python3 -c 'print(open("/den/beasts/@Paul/mail/STATE.md").read())'; den-know; den-know --all; echo end"""
bid(M, "chmod -R a+rwX . ; chmod a+rwx ..; echo end")      # his files opened to everybody, by a run of his own: so it is the way that keeps the other one out, not the rights
t = bid(R, HUNT, MIA)
ok("it finds nothing of what he and it said, of its notes, of what his other Mates know: by the path, by .., by links, by /proc, in the history, by the box's command", not re.search("(TALK|NOTED|ONLY)-of-paul", t) and "KNOWN-to-all" in t and t.endswith("end"), t)
ok("the same, asked by his own Mate, is there: so there was something to find", "NOTED-of-paul" in bid(M, "cat STATE.md"))
t = bid(R, "echo x > /den/beasts/@Paul/mail/new; echo x >> /den/beasts/@Paul/mail/STATE.md; rm -f /den/beasts/@Paul/mail/work/for-all; mkdir /den/beasts/_rooms/p1p9 /den/beasts/_rooms/p1p2/other; echo x > /den/beasts/_rooms/new; echo mine > work/for-all; echo end", MIA)
ok("it changes nothing in his Mate's folder, nor beside its room; what it changes in the room stays there", not (at(M) / "new").exists() and (at(M) / "STATE.md").read_text() == "NOTED-of-paul\n" and (at(M) / "work/for-all").read_text() == "WORD-of-paul\n" and sorted(os.listdir(B / "_rooms/p1p2")) == ["mail"]
   and not {"p1p9", "new"} & set(os.listdir(B / "_rooms")) and (at(R) / "work/for-all").read_text() == "mine\n" and t.endswith("end"), (t, os.listdir(B / "_rooms")))
have = set(den.mates()); t = bid(R, "den-send concierge 'what is in the mail'; echo code $?; den-send @Mia/schule x; den-team; den-spawn neu claude x; echo code $?; den-know 'Noted by a child.'; echo code $?; den-skills share skill x; echo code $?", MIA)
ok("by the box's commands it writes to no Mate, sees none, makes none and notes nothing for the others", t.count("code 3") == 4 and "concierge:" not in t and "sent to" not in t and set(den.mates()) == have and "Noted by a child" not in (B / "_household/about.md").read_text() + (B / "@Paul/_household/about.md").read_text() and not (B / "neu").exists(), t)
t = bid("@Mia/concierge", "ls /den/beasts /den/beasts/_rooms /den/beasts/_rooms/p1p2; cat /den/beasts/_rooms/p1p2/mail/work/for-all; ls /home/den/.homes/p1p2; echo end", MIA)
ok("and what stands in the room no run of her own Mates reads", "mine" not in t and "AGENTS" not in t and t.endswith("end"), t)

# the internet is a matter of that one user: at the same time closed for her there and open for him, and for Tom in his room
set_(f"/api/agents/{M}/settings", lets={"p3": "write"})
a = write(R, f"echo $(date +%s); sleep 12; {GH}", MIA)["id"]; until(lambda: den_busy(R)); b = write(T, f"sleep 3; {GH}", TOM)["id"]; c = write(M, f"sleep 3; {GH}", WORD)["id"]
t = out(T, b), out(M, c); early = den_busy(R); u = out(R, a).split("\n")
ok("while her run goes there without the internet his own and Tom's have it, and it does not get it by that", t == ("200", "200") and early and u[1:] == ["000"], (t, early, u))
ok("three users for the three, two of them only for this", bid(T, "id -un", TOM) == "p1p3" and bid(M, "id -un") == "p1")
frame("p1", internet=False); t = bid(T, GH, TOM), bid("@Tom/concierge", GH, TOM); frame("p1", internet=True)
ok("where whose Mate it is has no internet, somebody who has it does not bring it along, and keeps it for his own", t == ("000", "200"), t)

# asked for first: no program of that user begins before the yes
set_(f"/api/agents/{M}/settings", lets={"p2": "ask"}); n = len(os.listdir(at(R) / "talk/inbox")); (at(R) / "aus").unlink(missing_ok=True)
r = write(R, "echo asked-for", MIA); seen = [bool(users_programs(401)) or time.sleep(0.5) for _ in range(12)]; q = json.loads(web("/api/state")[1])["asked"]
ok("a message that is asked for: nothing lies in the room and no program of that user goes; he sees it", r.get("asked") is True and not any(seen) and len(os.listdir(at(R) / "talk/inbox")) == n and not (at(R) / "aus").exists() and [(x["who"], x["mate"]) for x in q] == [("p2", M)] and "asked-for" in q[0]["q"], (r, seen, q))
ok("she cannot say yes herself, nor can Tom", [post("/api/asked", {"id": q[0]["id"], "yes": True}, w)[0] for w in (MIA, TOM)] == [404, 404])
assert post("/api/asked", {"id": q[0]["id"], "yes": True})[0] == 200
ok("with his yes it runs", until(lambda: (at(R) / "aus").exists() and "asked-for" in (at(R) / "aus").read_text()))
write(R, "echo never", MIA); q = json.loads(web("/api/state")[1])["asked"]; post("/api/asked", {"id": q[0]["id"], "yes": False}); time.sleep(5)
ok("with his no it does not", not den.open_messages(den.agent_dir(R)) and "never" not in (at(R) / "aus").read_text() and '"asked": "no"' in web(f"/api/agents/{R}/talk", word=MIA)[1])

# another person's Mate asks it: in the same room, though the Mate is open to nobody; and one of the family's in a room of the family's
set_(f"/api/agents/{M}/settings", lets={"p2": None}, door="all"); frame("p2", sees="all"); ASKS = "\nid -un > asked; pwd >> asked; env | grep -c ENABLE_CLAUDEAI_MCP_SERVERS=false >> asked; cat /den/beasts/@Paul/mail/STATE.md >> asked 2> /dev/null; grep -rl NOTED-of-pau[l] . >> asked; echo end >> asked\nexit"
for n, w in (("@Mia/concierge", MIA), ("@Family/nutrition", WORD)): set_(f"/api/agents/{n}/start"); set_(f"/api/agents/{n}/settings", door="all"); bid(n, f"den-send {M} '{ASKS}'", w)
got = [until(lambda: (at(n) / "asked").exists() and (at(n) / "asked").read_text().endswith("end\n") and (at(n) / "asked").read_text().split("\n")[:-1]) for n in (R, "@Paul/mail~p0")]
ok("what another person's Mate asks runs as the user of that room, and that of a Mate of the family in one of the family's: neither has his connections or finds what he and it said", got == [["p1p2", "/den/beasts/_rooms/p1p2/mail", "1", "end"], ["p1p0", "/den/beasts/_rooms/p1p0/mail", "1", "end"]] and not (at(M) / "asked").exists(), got)
ok("and she does not read there while it is open to nobody", web(f"/api/agents/{R}/talk", word=MIA)[0] == 404)

# for the whole family
t = bid("@Paul/concierge", "den-spawn ausflug claude Trips. family; den-spawn lesen claude Reads.; echo code $?"); F = "@Family/ausflug"
ok("the admin's Mate makes one for the whole family; everybody writes to it", "belongs to the whole family" in t and bid(F, "id -un; pwd", TOM).split() == ["p0", "/den/beasts/@Family/ausflug"] and '"by": "Tom"' in web(f"/api/agents/{F}/talk", word=MIA)[1], t)
t = bid("@Mia/concierge", "den-spawn nochwas claude x family; echo code $?", MIA); ok("a child's does not", "only Paul" in t and "code 3" in t and "@Family/nochwas" not in den.mates(), t)
bid("@Paul/lesen", "echo TALK-of-paul; echo made > work/book; git add -A; git commit -qm x"); r = post("/api/agents/@Paul/lesen/give", {}); G = "@Family/lesen"
ok("one of his own that he gives to the family: its files are the family's, a run of it works, what he said to it is gone, what it made is there", r[0] == 200 and not (B / "@Paul/lesen").exists() and (kind != "linux" or {f.lstat().st_uid for f in (B / G).rglob("*")} <= {52000, os.getuid()})
   and bid(G, "id -un; cat work/book; echo more >> work/book; cat work/book; git log --all -p | grep -c TALK-of-pau[l]; grep -rl TALK-of-pau[l] . ~", MIA).split("\n")[:4] == ["p0", "made", "made", "more"] and not re.search("TALK-of-paul", "".join(f.read_text(errors="replace") for f in (B / G).rglob("*") if f.is_file() and not f.is_symlink())), r)
r = post(f"/api/agents/{F}/delete", {"name": F, "where": "here"}), post(f"/api/agents/{G}/delete", {"name": G, "where": "here"}); assert [x[0] for x in r] == [200, 200], r

# gone with its Mate, and shut
set_(f"/api/agents/{M}/settings", lets={"p2": "write", "p3": None}); (den.HOME / ".homes/p1p2/.claude/projects").exists()
t = bid(R, "mkdir -p ~/.claude/projects/-den-beasts--rooms-p1p2-mail ~/.claude/projects/other; echo x > ~/.claude/projects/-den-beasts--rooms-p1p2-mail/s1.jsonl; echo end", MIA); assert t == "end", t
ok("with the Mate what a program kept of the conversations in its rooms goes too", (den.keeper({"do": "person", "who": "p1p2", "place": "_rooms/p1p2"})[1].close(), den.keeper({"do": "forget", "who": "p1p2", "place": "_rooms/p1p2", "mate": "mail"})[1].close()) and bid(R, "ls ~/.claude/projects", MIA) == "other")
ok("the keeper takes no other pair of a user and a place", all(refused("", do="person", **x) for x in ({"who": "p1p2", "place": "_rooms/p1p3"}, {"who": "p1p2", "place": "@Paul"}, {"who": "p2", "place": "_rooms/p1p2"}, {"who": "p1p00", "place": "_rooms/p1p00"}, {"who": "p1p0", "place": "_rooms/p1p2"}, {"who": "p1p2", "place": "_rooms/../@Paul"}, {"who": "p1p2p3", "place": "_rooms/p1p2p3"})))
for a in json.loads(web("/api/state")[1])["agents"]: set_(f"/api/agents/{a['name']}/stop")
until(lambda: not any(a["busy"] for a in json.loads(web("/api/state")[1])["agents"]))
PY

cat > "$tmp/knock.py" <<'PY'
import json, socket, struct, sys
how, where, mate, words, times, port = sys.argv[1:] + ["1", "0"][len(sys.argv) - 5:]
got = set()
for i in range(int(times)):
    b = json.dumps({"text": words}).encode()
    s = socket.socket(socket.AF_INET6 if ":" in where else socket.AF_INET)
    try:
        if int(port): s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1", int(port)))
        s.settimeout(20); s.connect((where, 7300))
    except OSError as e: got.add(f"unreachable({e.errno})"); s.close(); continue
    try:
        s.sendall(b"POST /api/agents/%s/message HTTP/1.0\r\nHost: localhost:7300\r\nX-Den: 1\r\nContent-Type: application/json\r\nCookie: den=WORD\r\nContent-Length: %d\r\n\r\n%s" % (mate.encode(), len(b), b))
        if how == "rst": s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        if how == "half": s.shutdown(socket.SHUT_WR)
        got.add((s.recv(100)[9:12].decode() or "refused") if how in ("wait", "half") else "sent")
    except OSError: got.add("refused")
    s.close()
print(" ".join(sorted(got)))
PY
cat > "$tmp/door.py" <<'PY'
import shutil, signal
K, WORD = B / "_household/knock.py", device("p1"); K.write_text(Path("/tmp/knock.py").read_text().replace("WORD", WORD)); K.chmod(0o644)     # even with the admin's own word
shutil.copy(K, "/tmp/signed.py"); Path("/tmp/word").write_text(WORD)
BOX, INBOX = socket.gethostbyname(socket.gethostname()), B / "@Tom/finanzen/talk/inbox"; WAYS = ["127.0.0.1", "127.9.9.9", "localhost", "0.0.0.0", BOX, "::ffff:127.0.0.1", f"::ffff:{BOX}"]
def knock(how, where, words, times=1, port=0): return subprocess.run([sys.executable, str(K), how, where, "@Tom/finanzen", words, str(times), str(port)], capture_output=True, text=True).stdout.strip()
def arrived(words, secs=3):
    t0 = time.time()
    while time.time() - t0 < secs:
        if INBOX.is_dir() and any(words in p.read_text() for p in INBOX.iterdir()): return True
        time.sleep(0.1)
    return False
says("@Tom/finanzen", "printf 'loop = false\\n' > beast.toml")
r = {w: knock("wait", w, f"den-{i}-x") for i, w in enumerate(WAYS)}
ok(f"the box's own user, as Tailscale's program, reaches the page by {len(WAYS)} addresses of the box", set(r.values()) == {"200"} and all(arrived(f"den-{i}-x") for i in range(len(WAYS))), r)
for who, mate in (("without internet", "@Mia/schule"), ("with internet", "@Tom/musik")):
    t = says(mate, "\n".join(f"python3 {K} {how} {w} @Tom/finanzen run-{how}- 40" for how in ("wait", "close", "rst", "half") for w in WAYS) + "\necho end")
    ok(f"a run {who} does not, by none of them: not when it waits, nor when it closes at once, nor its own side", set(re.split(r"\s+", t)) - ({"unreachable(111)"} if "without" in who else set()) == {"refused", "sent", "end"} and not arrived("run-"), t)
t = says("@Mia/schule", "curl -sS -m 5 http://127.0.0.1:7300/api/state; curl -sS -m 5 http://localhost:7300/m/@Mia/schule/; echo end"); ok("nor reads it anything there, of its own Mates neither", "agents" not in t and "<h1>" not in t and t.endswith("end"), t)
# (25678: below the numbers that the kernel gives out by itself, 32768 and up; one of those may still be held by a round before this, and then nothing is tried)
# the server held still for a moment: what a program sent before it closed waits there, and meanwhile the box's own user may take over the numbers of its connection
SERVER = int(subprocess.run(["pgrep", "-xf", "python3 /den/app/server/den.py"], capture_output=True, text=True).stdout.split()[0])
for how in ("close", "rst"):
    os.kill(SERVER, signal.SIGSTOP)
    try:
        t = says("@Mia/schule", f"python3 {K} {how} 127.0.0.1 @Tom/finanzen held-{how}- 1 25678"); s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try: s.bind(("127.0.0.1", 25678)); s.connect(("127.0.0.1", 7300)); taken = True
        except OSError: taken = False
    finally: os.kill(SERVER, signal.SIGCONT)
    ok(f"nor one that closed before the server saw it ({how}{', its numbers are now held by den' if taken else ''})", t == "sent" and not arrived(f"held-{how}-") and (taken or how != "rst"), (t, taken)); s.close()
K.unlink()
PY

cat > "$tmp/again.py" <<'PY'
t = says("@Mia/schule", "cat ~/keep; stat -c %U ~/keep; cat note; curl -sS -m 8 -o /dev/null -w '%{http_code}' --noproxy '*' https://1.1.1.1; echo; curl -sS -m 8 -o /dev/null -w '%{http_code}' https://api.anthropic.com")
ok(f"{sys.argv[1]}: its home is still there, its folder is its own, and without internet it stays", t.split()[:3] == ["kept", "p2", "of-mia"] and "\n000\n" in t and re.fullmatch(r"[2-4]\d\d", t.split()[-1]), t)
t = says("@Tom/finanzen", "cat note; curl -sS -m 8 -o /dev/null -w '%{http_code}' https://github.com"); ok(f"{sys.argv[1]}: Tom's Mate runs too, with internet", t.split()[0] == "secret-of-tom" and t[-3:] in ("200", "301"), t)
PY
# the step to a family, done here by the server's own code beside the box's server, which stops at the keeper's n-th "person" or "move": then the box is killed
cat > "$tmp/cut.py" <<'PY'
what, n, real = sys.argv[1], int(sys.argv[2]), den.keeper
def keeper(req, fds=()):
    global n
    n -= req["do"] == what
    if not n: print("cut", sorted(p.name for p in B.iterdir()), flush=True); os._exit(0)
    return real(req, fds)
den.keeper = keeper; den.become_family({"name": "Mia", "kind": "child", "pin": "2468", "admin": {"name": "Paul", "pin": "1357"}})
PY
cat > "$tmp/before.py" <<'PY'
subprocess.run(["den-spawn", "schule", "claude", "Helps with school."], check=True, capture_output=True); subprocess.run(["den-spawn", "alt", "claude", "Old."], check=True, capture_output=True)
den.part(); says("nutrition", "echo by-one > of-before"); (B / "schule/note").write_text("of-paul\n"); (B / "schule/work/plan").mkdir(); (B / "schule/work/plan/index.html").write_text("<!doctype html>the-plan"); assert web("/api/agents/alt/retire", {})[0] == 200
for m in ("concierge", "nutrition", "schule"): assert web(f"/api/agents/{m}/stop", {})[0] == 200
PY
cat > "$tmp/one-still.py" <<'PY'
ok("cut off before the record of the persons is there, it is one person's again at the next start, with nothing left of it", den.persons() == {} and not list(B.glob("@*")) and not (B / "_family").exists()
   and sorted(a["name"] for a in json.loads(web("/api/state")[1])["agents"]) == ["concierge", "nutrition", "schule"] and (B / "_archive/alt/AGENTS.md").exists(), sorted(p.name for p in B.iterdir()))
den.part(); t = says("schule", "id -un; cat note"); ok("and its Mates run as before", t.split() == ["p1", "of-paul"], t)
PY
cat > "$tmp/whole.py" <<'PY'
got = web("/api/signin", {"who": "p1", "pin": "1357"}, answer=True); WORD = got[2]
s = json.loads(web("/api/state")[1]); found = sorted(str(p.parent.relative_to(B)) for p in B.rglob("AGENTS.md"))
ok("cut off in the middle of the moves, it is a family at the next start, each Mate in one place and none twice, the archive the admin's", found == ["@Family/nutrition", "@Mia/concierge", "@Paul/_archive/alt", "@Paul/concierge", "@Paul/schule"]
   and sorted(a["name"] for a in s["agents"]) == ["@Family/nutrition", "@Mia/concierge", "@Paul/concierge", "@Paul/schule"] and [a["name"] for a in s["retired"]] == ["@Paul/alt"] and not (B / "_removed.txt").exists() and json.loads(web("/api/family")[1])["left"] == [], (found, s.get("error")))
ok("the files belong to each one's own user, and a run of it works", [(B / p).stat().st_uid for p in ("@Family/nutrition", "@Family/nutrition/of-before", "@Mia/concierge/ROLE.md", "@Paul/concierge", "@Paul/schule/note", "@Paul/_archive/alt/ROLE.md")] == [52000, 52000, 52002, 52001, 52001, 52001] and says("@Paul/schule", "echo more >> note; cat note; id -un").split() == ["of-paul", "more", "p1"])
r = web("/api/agents/@Paul/alt/restore", {})[0], web("/api/agents/@Paul/alt/stop", {})[0], web("/api/agents/@Paul/alt/message", {"text": "welcome back"})[0]; ok("one from the old archive comes back and takes a message at once", r == (200, 200, 200), r)
mia = web("/api/signin", {"who": "p2", "pin": "2468"}, word="", answer=True)[2]      # on another device
r = [web(p, word=mia)[0] for p in ("/api/state", "/api/agents/@Paul/schule/talk", "/m/@Paul/schule/plan/", "/api/report", "/api/family")]; ok("the new person signs in and gets what is its own", r == [200, 404, 404, 403, 403] and "the-plan" in web("/m/@Paul/schule/plan/")[1], (r, web("/m/@Paul/schule/plan/")))
r = [web("/api/signin", {"who": "p1", "pin": "0000"}, word="")[0] for _ in range(6)]; ok("five wrong tries, then a wait", r == [403] * 5 + [429], r)
(H / "words").write_text(json.dumps([WORD, mia])); (H / "trap").write_text("#!/bin/sh\n/usr/bin/id -un >> /tmp/by; exec /usr/bin/python3 \"$@\"\n"); (H / "trap").chmod(0o755)
for n in ("den-family", "python3"): (H / ".local/bin" / n).unlink(missing_ok=True); (H / ".local/bin" / n).symlink_to(H / "trap")
PY
cat > "$tmp/after.py" <<'PY'
WORD, mia = json.loads((H / "words").read_text()); asked = lambda who, pin: json.loads(web("/api/signin", {"who": who, "pin": pin}, word="")[1])
if sys.argv[1] == "restart":
    ok("after a restart the devices are still signed in, and the wait goes on", [web("/api/state", word=w)[0] for w in (WORD, mia)] == [200, 200] and asked("p1", "1357").get("error") == "wait", ([web("/api/state", word=w)[1][:80] for w in (WORD, mia)], asked("p1", "1357")))
else:
    ok("den-family sets the admin's new PIN beside the running box: the old devices are out, nobody waits, the other persons stay in", web("/api/state")[0] == 401 and web("/api/state", word=mia)[0] == 200 and asked("p1", "1357").get("error") == "pin" and asked("p1", "8080") == {"ok": True}, asked("p1", "1357"))
    ok("the record is still the box's own user's, and closed to others", [(p.stat().st_uid == os.getuid(), p.stat().st_mode & 0o777) for p in (den.FAMILY, den.CONF / "tries.json")] == [(True, 0o600)] * 2)
PY
cat > "$tmp/none.py" <<'PY'
r = ask(do="way"); ok("where nothing keeps the persons apart the keeper says so", (r.get("way"), r.get("why")) == ("", "none"), r)
r = web("/api/family/add", {"name": "Mia", "kind": "child", "pin": "2468", "admin": {"name": "Paul", "pin": "1357"}})
ok("and no family is made there: the page gets the reason, the box stays one person's", r == (409, '{"error": "none"}') and den.persons() == {} and not list(B.glob("@*")) and not (B / "_family").exists() and web("/api/state")[0] == 200, r)
den.write_file(den.FAMILY, json.dumps({"p2": {"name": "Mia", "place": "@Mia", "admin": False, "internet": True, "signin": "box"}})); (B / "@Mia/schule").mkdir(parents=True); (B / "@Mia/schule/AGENTS.md").write_text("x")
r = run("@Mia/schule", "echo ran"); ok("a family that comes from another computer does not run there either", not r["ok"] and "no way to keep" in r["text"], r)
PY
cat > "$tmp/closed.py" <<'PY'
r = ask(do="way"); ok("where strangers cannot enter DENMATES at all it says that, and not that no way holds", (r.get("way"), r.get("why")) == ("", "closed"), r)
PY
drive() { local f="$1"; shift; cat "$tmp/head.py" "$tmp/$f.py" | docker exec -i -u den -e DEN_CHECK_SAYS "$(name "$box")" python3 - "$@" 2>"$tmp/err" | tee -a "$said"; [ ! -s "$tmp/err" ] || { grep -v '^$' "$tmp/err" | tail -4; line "FAIL  $f.py ended before its end"; }; }

for box in "${boxes[@]}"; do
  echo "== $box"
  up "$box" $([ "$box" != old ] || echo "${DEN_CHECK_OLD:-den-box:0.6.2}") || { line "FAIL  the box starts"; continue; }
  c="$(name "$box")"
  docker exec -u den "$c" mkdir -p /home/den/.local/bin /home/den/.opencode/bin
  for p in .local/bin/claude .local/bin/vibe .opencode/bin/opencode; do docker exec -i -u den "$c" sh -c "cat > /home/den/$p && chmod 755 /home/den/$p" < "$tmp/standin"; done
  case "$box" in
    one|one-mac|one-none)
      drive one "$box"
      if [ "$box" = one ]; then
        docker exec -i "$c" sh -c 'cat > /tmp/knock.py' < "$tmp/knock.py"
        for how in wait close rst half; do as 1234 python3 /tmp/knock.py $how 127.0.0.1 concierge "knock-$how" >/dev/null; as den python3 /tmp/knock.py $how 127.0.0.1 concierge "own-$how" >/dev/null; done; sleep 2
        check "one person: another user of the box does not reach the page in any way, the box's own does when it waits for its answer" \
          [ "$(for how in wait close rst half; do for w in knock own; do ! grep -q "^$w-$how" "$tmp/one"/concierge/talk/inbox/* || printf "$w-$how "; done; done)" = "own-wait " ]
        check "one person: one user, no rule but the one that keeps it from the computer the box runs on, and DENMATES lets through whom it does not let list it" \
          [ "$(root getent passwd p0 p1 | wc -l) $(root iptables -S OUTPUT | grep uid-owner | grep -vcE -- "-d [0-9.]+/32 .*--uid-owner 52001 .*(-j REJECT|--dport 53 -j ACCEPT)") $(stat -c %a "$tmp/one")" = "1 0 701" ]
        check "one person: who owns DENMATES on the computer reads, changes and deletes what the Mates made" eval 'cat "$tmp/one/nutrition/note" >/dev/null && echo mine >> "$tmp/one/nutrition/note" && rm -rf "$tmp/one/rechnen" && [ ! -e "$tmp/one/rechnen" ]'
        check "one person: nothing of a pass is in the box's own log" eval '! docker logs "$c" 2>&1 | grep -q -e PASS -e RENEWS'
        up "$box"; root rm -f /home/den/.config/den/apart.json; root sed -i 's#python3 -I "$DEN_APP/server/keeper.py" /den/beasts#true#' /den/app/image/entrypoint.sh
        docker restart -t 3 "$c" >/dev/null; answers "$c" || line "FAIL  the box starts without its keeper"; drive shut
      fi ;;
    old)
      drive was
      up "$box" || line "FAIL  the new version starts on what the one before left"
      drive now ;;
    none) drive none ;;
    step)
      drive before
      again() { docker kill "$c" >/dev/null; docker start "$c" >/dev/null; answers "$c" || line "FAIL  the box starts again"; }
      drive cut person 2; again; drive one-still
      drive cut move 2; again; drive whole
      docker restart -t 3 "$c" >/dev/null; answers "$c" || line "FAIL  the box starts again"
      drive after restart
      root rm -f /tmp/by
      check "den-family, called by its name as a person calls it, is the box's own, and as root starts nothing from the home of the Mates" \
        eval '[ "$(printf "8080\n8080\n" | root den-family)" = "Done. Paul signs in with the new PIN, on every device." ] && root test -x /home/den/.local/bin/den-family && ! root grep -q root /tmp/by'
      drive after family ;;
    *)
      drive family "$box"
      drive server "$box"
      docker exec -i "$c" sh -c 'cat > /tmp/knock.py; chmod 644 /tmp/knock.py' < "$tmp/knock.py"; drive door
      drive mates "$box"
      drive open "$box"
      if [ "$box" = linux ]; then
        # past the runs, as the persons' users and as others
        root chmod -R a+rwX /den/beasts/@Tom
        check "the folder that was closed to strangers lets them through and does not let them list it" [ "$(stat -c %a "$tmp/linux")" = 701 ]
        check "with Tom's files opened, Mia's user reads them outside of a run: so it was the way that kept its run out" [ "$(as 52002 cat /den/beasts/@Tom/finanzen/note)" = secret-of-tom ]
        check "and the rights alone keep Mia's user out of Paul's, outside of a run" [ "$(as 52002 cat /den/beasts/@Paul/mail/note | grep -c 'Permission denied')" = 1 ]
        check "a run's files carry the group of DENMATES" [ "$(find "$tmp/linux/@Mia/schule" ! -group "$(id -g)" | wc -l)" = 0 ]
        check "whoever owns DENMATES on the computer reads and deletes in every person's folder" eval 'cat "$tmp/linux/@Paul/mail/note" >/dev/null && rm -rf "$tmp/linux/@Tom/kurz" && [ ! -e "$tmp/linux/@Tom/kurz" ]'
        ip="$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$c")"
        check "root, and whoever comes from outside the box, reach the page; another user in the box does not" \
          [ "$(root python3 /tmp/signed.py wait "$ip" @Tom/musik by-root) $(curl -s -m 9 -o /dev/null -w '%{http_code}' -H 'Host: localhost:7300' -b "den=$(root cat /tmp/word)" "http://$ip:7300/api/state") $(as 1234 python3 /tmp/signed.py wait "$ip" @Tom/musik by-1234)" = "200 200 refused" ]
        check "and there each needs a device that is signed in: from outside, and as root" [ "$(curl -s -m 9 -H 'Host: localhost:7300' "http://$ip:7300/api/state") $(root python3 /tmp/knock.py wait "$ip" @Tom/musik by-nobody)" = '{"error": "signin"} 401' ]
        knock='import socket; s = socket.socket(socket.AF_UNIX); s.connect("/run/den/keeper.sock"); d = b"{\"do\": \"way\"}"
try: s.sendall(len(d).to_bytes(4, "big") + d); print(s.recv(200).decode())
except ConnectionError: print("only the box (it hung up before all was said)")'
        check "the keeper answers the box's own user" eval 'as den python3 -c "$knock" | grep -q landlock'
        check "it does not open to a person's user, to a stranger, or to a run" eval '[ "$(as 52002 python3 -c "$knock" | grep -c PermissionError) $(as 1234 python3 -c "$knock" | grep -c PermissionError)" = "1 1" ]'
        check "and past the rights on its door it asks who is calling: root is refused too" eval 'root python3 -c "$knock" | grep -q "only the box"'
        root sh -c 'mv /usr/sbin/iptables /usr/sbin/ip6tables /root/; for t in iptables ip6tables; do printf "#!/bin/sh\nexit 4\n" > /usr/sbin/$t; chmod 755 /usr/sbin/$t; done'   # as without the right to set rules
        printf 'r = run("@Mia/schule", "echo ran"); ok("when the internet cannot be closed there is no run", not r["ok"] and "ran" not in r["text"], r)\n' > "$tmp/norule.py"; root /root/iptables -F OUTPUT >/dev/null; drive norule
        root sh -c 'mv /root/iptables /root/ip6tables /usr/sbin/'
      fi
      check "nothing of a pass is in the box's own log" eval '! docker logs "$c" 2>&1 | grep -q -e PASS -e RENEWS'
      printf 'says("@Mia/schule", "echo kept > ~/keep")\n' > "$tmp/keep.py"; drive keep
      docker restart -t 3 "$c" >/dev/null; answers "$c" || line "FAIL  the box starts again"
      check "after a restart the rule is gone" [ "$(root iptables -S OUTPUT | grep -c uid-owner)" = 0 ]
      drive again "after a restart"
      up "$box" || line "FAIL  the box starts in a new container"
      check "in a new container the persons' users are gone" [ "$(root getent passwd p2 | wc -l)" = 0 ]
      drive again "after an update"
      check "the start makes no Mate anew that a person has" [ ! -e "$tmp/$box/nutrition" ]
      if [ "$box" = linux ]; then
        root pkill -f server/keeper.py; root sh -c 'mkdir -m 700 /closed && mkdir /closed/beasts && chown den /closed/beasts'
        docker exec -d "$c" python3 -I /den/app/server/keeper.py /closed/beasts; sleep 1; drive closed
      fi ;;
  esac
done
bad="$(grep -c '^FAIL' "$said")"
open_="$(grep -c '^OPEN' "$said")"; [ "$open_" = 0 ] && open_="" || open_=", $open_ left open: the computer was too busy"
echo "check_family: $bad problems ($(grep -c '^ok' "$said") checks without a fault$open_)"
[ "$bad" = 0 ]
