#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# A new version over an old one, tried whole: a box is started from the old image, used as a person uses it,
# stopped, and the new image is started on the same volume and the same folder, as the installer does it.
# Then everything the person had is compared, and the box is used once more.
#   usage: bash tests/check_update.sh <old image> <new image> [--keep] [--fault <name>]
#     --keep     leave the containers, the volume and the folder for a look (their names are printed)
#     --fault    plant one, to see that this check names it: volume (the new box gets an empty volume), folder
#                (an empty folder), setting (the daily limit is dropped from the settings), file (the file a Mate
#                changed is overwritten), message (an answer goes), mode (a sign-in file others may read)
#   It runs where Docker is, and nowhere is an installer or "docker compose" started: what the installer does with
#   the containers is written out here (box_run). Names: den-upd-<number>-...; no port is published; the boxes have
#   no network at all, so no made-up key ever leaves this computer. The folder lies in $TMPDIR (/tmp without it).
#
# The box in use: language, look, daily limit, a model per service, the limit for a fresh conversation, a page
# password, two made-up keys, a made-up sign-in file of each program, web search off where the version has the
# switch, three Mates beside the shipped two (garten, schule, reise) with work, a field, a skill of their own and a
# page, answered messages and a conversation in each, one Mate paused with an open message, one retired where the
# version can do that, one with a model of its own, one cut off in the middle of its run by the update, one that
# changed a file of the box, what all Mates know, what all share where the version has that, costs of today, and a
# file and a folder of the person's own beside the Mates.
# The AI programs are a stand-in (one file, laid under the three names before the first start, so the box fetches
# none): it answers each open message, knows its conversations by their ids, refuses an id it does not know, as the
# real ones do, and names a cost. The Mates' own words are therefore not tried here, nor a real sign-in.
#
# How it compares: every file of the volume and of the folder is listed (kind, owner, rights, checksum) after the
# old box stopped and after the new one has settled. Each difference must be one that is meant; those are printed
# by name under "changed on purpose". Any other is a failure. A Mate's files of the box must be today's version, or
# the Mate's own with the box's beside it.
# At the end the old image is started once more on what the new one left: that is what the installers do when the
# new page does not answer.
# Required at the end of the output: "check_update: <n> checks, 0 failed"
set -u
old=""; new=""; keep=0; fault=""
while [ $# -gt 0 ]; do
  case "$1" in
    --keep) keep=1; shift ;;
    --fault) fault="${2:-}"; shift 2 ;;
    -*) echo "unknown option: $1"; exit 2 ;;
    *) if [ -z "$old" ]; then old="$1"; else new="$1"; fi; shift ;;
  esac
done
[ -n "$old" ] && [ -n "$new" ] || { echo "usage: bash tests/check_update.sh <old image> <new image> [--keep] [--fault <name>]"; exit 2; }
case "$fault" in ""|volume|folder|setting|file|message|mode) ;; *) echo "no such fault: $fault"; exit 2 ;; esac
for i in "$old" "$new"; do docker image inspect "$i" >/dev/null 2>&1 || { echo "Docker has no image $i"; exit 2; }; done

name="den-upd-$$"; vol="$name-home"
run="$(mktemp -d "${TMPDIR:-/tmp}/den-upd.XXXXXX")" || exit 2
mkdir "$run/DENMATES" "$run/other"
clean() {
  if [ "$keep" = 1 ]; then echo "kept: containers $name-old, $name-new, volume $vol, folder $run"; return; fi
  docker rm -f "$name-old" "$name-new" >/dev/null 2>&1
  docker volume rm "$vol" "$vol-other" >/dev/null 2>&1
  rm -rf "$run"
}
trap clean EXIT
echo "from $old to $new, as $name in $run"

# ---- the stand-in for the AI programs
cat > "$run/standin" <<'PY'
#!/usr/bin/python3 -I
# a stand-in for Claude Code, Vibe and OpenCode: no service is asked
import json, os, subprocess, sys, time, uuid
from pathlib import Path
me, args, home = os.path.basename(sys.argv[0]), sys.argv[1:], Path("/home/den")
if me == "uv":
    print("mistral-vibe v9.9.9" if args[:2] == ["tool", "list"] else "nothing to upgrade"); sys.exit()
if args == ["--version"]:
    print("9.9.9 (stand-in)"); sys.exit()
if args[:1] in (["update"], ["upgrade"]):
    print("up to date"); sys.exit()
if args[:2] == ["auth", "status"]:
    print(json.dumps({"loggedIn": (home / ".claude/.credentials.json").exists()})); sys.exit()
if args[:2] == ["auth", "list"]:
    print("openai  made-up"); sys.exit()
if me == "opencode" and args[:1] == ["models"]:
    print("opencode/deepseek-v4.1-flash-free\nopenai/gpt-5.5\nopenai/gpt-5.5-mini"); sys.exit()
if me == "opencode" and args[:1] != ["run"]:
    sys.exit()
if "--input-format" in args:
    sys.stdin.read()
    models = [{"value": v, "displayName": v.title()} for v in ("sonnet", "opus", "haiku")]
    print(json.dumps({"type": "control_response", "response": {"response": {"models": models}}})); sys.exit()
after = lambda *names: next((args[i + 1] for i, a in enumerate(args[:-1]) if a in names), "")
sid, model, cwd = after("--resume", "-s"), after("--model", "-m"), Path(after("--dir") or os.getcwd())
prompt = "" if sys.stdin.isatty() else sys.stdin.read()
store = home / "standin"
store.mkdir(exist_ok=True)
talk, kept = {"runs": 0, "cost": 0.0, "mate": cwd.name}, store / f"{me}-{sid}.json"
if sid:
    if not kept.exists():
        print(f"No conversation found with session ID: {sid}", file=sys.stderr); sys.exit(1)
    talk = json.loads(kept.read_text())
new = not sid
sid = sid or str(uuid.uuid4())
talk["runs"] += 1
talk["cost"] = round(talk["cost"] + 0.25, 2)
inbox, outbox = cwd / "talk/inbox", cwd / "talk/outbox"
opened = [m for m in sorted(inbox.glob("*.md")) if not (outbox / m.name).exists()]
log = lambda what: open(store / "log.jsonl", "a").write(json.dumps({"mate": cwd.name, "program": me, "sid": sid, "fresh": new, "what": what,
                                                                   "model": model, "key": "ANTHROPIC_API_KEY" in os.environ}) + "\n")
log("begin")
if any("HOLD" in m.read_text() for m in opened) and (store / "hold").exists():
    time.sleep(600)          # a run that is going when the box is stopped
said = ""
for m in opened:
    words = m.read_text().strip().splitlines()[-1]
    said = f"Answer to: {words} ({me}, conversation {sid[:8]}, run {talk['runs']})"
    outbox.mkdir(parents=True, exist_ok=True)
    (outbox / m.name).write_text(said + "\n")
with open(cwd / "STATE.md", "a") as f:
    f.write(f"\nrun {talk['runs']} of {sid[:8]}\n")
git = ["git", "-C", str(cwd), "-c", f"user.name={cwd.name}", "-c", f"user.email={cwd.name}@den.local"]
subprocess.run([*git, "add", "-A"]); subprocess.run([*git, "commit", "-qm", "run"], stdout=subprocess.DEVNULL)
(store / f"{me}-{sid}.json").write_text(json.dumps(talk))
log("end")
if me == "claude":
    print(json.dumps({"type": "result", "result": said, "total_cost_usd": talk["cost"], "session_id": sid, "num_turns": 1,
                      "usage": {"input_tokens": 20000, "output_tokens": 500}, "modelUsage": {"made-up-" + (model or "one"): {"contextWindow": 1000000}}}))
elif me == "vibe":
    (Path(after("--output-dir")) / "export.json").write_text(json.dumps(
        {"cost_usd": 0.02, "session_id": sid, "steps": 1, "usage": {"input_tokens": 20000, "output_tokens": 500}, "config": {}}))
else:
    print(json.dumps({"type": "text", "sessionID": sid, "part": {"text": said}}))
    print(json.dumps({"type": "step_finish", "sessionID": sid, "part": {"cost": 0, "tokens": {"input": 20000, "output": 500}}}))
PY

# ---- asked inside a box, as the user den: the page's own requests
cat > "$run/page.py" <<'PY'
import base64, json, sys, time, urllib.error, urllib.request
def ask(path, body=None, word="Rosenkohl 7"):
    head = {"Host": "localhost:7300", "Authorization": "Basic " + base64.b64encode(f"den:{word}".encode()).decode()}
    if body is not None:
        head.update({"Content-Type": "application/json", "X-Den": "1", "Origin": "http://localhost:7300"})
    q = urllib.request.Request("http://127.0.0.1:7300" + path, None if body is None else json.dumps(body).encode(), head)
    try:
        with urllib.request.urlopen(q, timeout=60) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
    except OSError as e:
        return 0, str(e)
what, args = sys.argv[1], sys.argv[2:]
if what == "up":            # until the page answers
    for _ in range(120):
        if ask("/")[0] in (200, 401):
            sys.exit(0)
        time.sleep(1)
    sys.exit(1)
elif what == "post":        # post <path> <json>
    code, said = ask(args[0], json.loads(args[1]))
    print(said if code == 200 else f"{code} {said}")
    sys.exit(code != 200)
elif what == "code":        # code <path> <password>
    print(ask(args[0], word=args[1])[0])
elif what == "quiet":       # until no Mate works and no active Mate has an open message
    end = time.time() + int(args[0])
    still = 0
    while time.time() < end:
        s = json.loads(ask("/api/state")[1])
        busy = [a["name"] for a in s["agents"] if a["busy"] or (a["open"] and a["loop"])]
        still = 0 if busy else still + 1
        if still == 3:
            sys.exit(0)
        time.sleep(1)
    print("still at work:", busy); sys.exit(1)
elif what == "all":         # all that the page shows, as one JSON
    out = {"state": json.loads(ask("/api/state")[1]), "know": json.loads(ask("/api/know")[1]), "mates": {}, "pages": {}}
    for path in ("/api/shared", "/api/grapevine", "/api/report"):
        code, said = ask(path)
        out[path] = said if code == 200 else None
    for a in out["state"]["agents"]:
        m = out["mates"][a["name"]] = {}
        for kind in ("talk", "pages", "files", "skills"):
            code, said = ask(f"/api/agents/{a['name']}/{kind}")
            m[kind] = json.loads(said) if code == 200 else None
        for p in (m["pages"] or {}).get("pages", []) if isinstance(m["pages"], dict) else m["pages"] or []:
            code, said = ask(p["url"])
            out["pages"][p["url"]] = said if code == 200 else code
    print(json.dumps(out))
PY

# ---- a list of every file of the volume and the folder: kind, owner, rights, checksum
cat > "$run/files.py" <<'PY'
import hashlib, json, os, sys
out = {}
for top, at in (("home", "/v"), ("folder", "/f")):
    for root, dirs, names in os.walk(at):
        for n in dirs + names:
            p = os.path.join(root, n)
            s = os.lstat(p)
            rel = top + "/" + os.path.relpath(p, at)
            kind = "link" if os.path.islink(p) else "dir" if os.path.isdir(p) else "file" if os.path.isfile(p) else "other"
            data = os.readlink(p).encode() if kind == "link" else open(p, "rb").read() if kind == "file" else b""
            small = data.decode("utf-8", "replace") if kind == "file" and len(data) < 200000 and "/.git/" not in rel else None
            out[rel] = [kind, s.st_uid, s.st_gid, oct(s.st_mode & 0o7777), hashlib.sha256(data).hexdigest(), small]
json.dump(out, sys.stdout)
PY

box=""
ask()   { docker exec -i -u den -e HOME=/home/den "$box" python3 -I - "$@" < "$run/page.py"; }
as()    { local m="$1"; shift; docker exec -i -u den -e HOME=/home/den -e DEN_AGENT="$m" -w "/den/beasts/$m" "$box" "$@"; }   # as a Mate
files() { docker run --rm -i --network none --entrypoint /usr/bin/python3 -v "$1:/v:ro" -v "$2:/f:ro" "$new" -I - < "$run/files.py"; }
# the box as compose.yml starts it: what .env hands over, the volume, the folder. The language in .env is the one the
# installer asked for; the person chooses another on the page below.
box_run() {   # box_run <name> <image> <volume> <folder>
  docker run -d --name "$1" --network none --cap-add NET_ADMIN -e DEN_DEFAULT_HARNESS=opencode -e DEN_OPENCODE_MODEL= \
    -e DEN_LANGUAGE=English -e TZ=Europe/Zurich -e DEN_HOSTS= -v "$3:/home/den" -v "$4:/den/beasts" "$2" >/dev/null || return 1
  ask up
}

n=0; failed=0
check() {   # check "<what must hold>" <command ...>
  local text="$1" said; shift
  n=$((n + 1))
  if said="$("$@" 2>&1)"; then echo "ok    $text"; else failed=$((failed + 1)); echo "FAIL  $text"; [ -z "$said" ] || printf '%s\n' "$said" | head -20 | sed 's/^/      /'; fi
}
must() { "$@" || { echo "FAIL  the old box could not be put to use: $*"; echo "check_update: stopped"; exit 1; }; }
holds() { eval "$1"; }

echo "== the old box, in use"
docker volume create "$vol" >/dev/null
must docker run --rm -i --network none --entrypoint /bin/bash -v "$vol:/home/den" -v "$run:/r:ro" "$old" -s <<'IN'
set -e
cd /home/den
mkdir -p .local/bin .opencode/bin .claude .vibe .local/share/opencode .config/opencode standin
for p in .local/bin/claude .local/bin/vibe .local/bin/uv .opencode/bin/opencode; do install -m 755 /r/standin "$p"; done
echo '{"claudeAiOauth": {"accessToken": "made-up-1", "refreshToken": "made-up-2", "expiresAt": 4102444800000}}' > .claude/.credentials.json
echo '{"oauthAccount": {"emailAddress": "paul@example.org"}, "hasCompletedOnboarding": true}' > .claude.json
echo '{"access_token": "made-up-3"}' > .vibe/oidc_tokens.json
echo '{"models": [{"id": "mistral-medium-3.5", "max_context_length": 262144}, {"id": "devstral-2", "max_context_length": 262144}]}' > .vibe/model_catalog_cache.json
echo '{"openai": {"type": "oauth", "access": "made-up-4"}}' > .local/share/opencode/auth.json
echo '{"$schema": "https://opencode.ai/config.json", "theme": "the-persons-own"}' > .config/opencode/opencode.json
chmod 600 .claude/.credentials.json .claude.json .vibe/oidc_tokens.json .local/share/opencode/auth.json
IN
box="$name-old"     # the box that ask and as speak to
must box_run "$box" "$old" "$vol" "$run/DENMATES"
has_retire=0; has_search=0; has_shared=0
as concierge test -x /den/app/bin/den-away && has_retire=1
as concierge grep -q opencode_websearch /den/app/server/den.py && has_search=1
as concierge test -x /den/app/bin/den-skills && has_shared=1
printf 'Unser Fahrrad steht im Keller.\n' > "$run/DENMATES/Notiz von Paul.txt"
mkdir "$run/DENMATES/Fotos"; printf 'kein Bild\n' > "$run/DENMATES/Fotos/Mia.txt"
must ask post /api/password '{"password": "Rosenkohl 7"}' >/dev/null
must ask post /api/settings '{"language": "Deutsch", "look": "c", "daily_cap_usd": 7.5, "refresh_tokens": 150000, "claude_model": "opus", "vibe_model": "devstral-2", "opencode_model": "openai/gpt-5.5"}' >/dev/null
[ "$has_search" = 0 ] || must ask post /api/settings '{"opencode_websearch": false}' >/dev/null
must ask post /api/keys '{"ANTHROPIC_API_KEY": "made-up-key-1", "OPENROUTER_API_KEY": "made-up-key-2"}' >/dev/null
must as concierge den-spawn garten claude "Plant den Garten von Mia." >/dev/null
must as concierge den-spawn schule vibe "Hilft Tom bei den Hausaufgaben." >/dev/null
must as concierge den-spawn reise opencode "Plant die Reisen." >/dev/null
for m in garten schule reise; do
  must as "$m" bash -s "$m" <<'IN'
set -e
mkdir -p "work/2026-12-20_plan" "guidance/feld" ".agents/skills/eigen"
printf '<!doctype html><title>Plan von %s</title><p>Seite von %s</p>\n' "$1" "$1" > work/2026-12-20_plan/index.html
echo "Ergebnis von $1" > work/2026-12-20_plan/plan.md
echo "Was will Mia wissen?" > guidance/feld/README.md; echo "- eine Regel [1]" > guidance/feld/notes.md
echo "Mia mag Tomaten." >> guidance/person.md
printf -- '---\nname: eigen\ndescription: Etwas Eigenes. Wenn darum gebeten wird.\n---\n1. eigener Schritt\n' > .agents/skills/eigen/SKILL.md
echo "Plan von $1" >> MASTERPLAN.md; echo "- [ ] offen" >> TODOLIST.md; echo "| 1 | 2026-12-20 | entschieden |" >> DECISIONS.md
git add -A; git commit -qm "Arbeit"
IN
done
changed=".agents/skills/tick/SKILL.md"     # a file of the box that differs from 0.2.0, from 0.3.1 and from 0.5.2 to today
must as garten bash -c "echo '9. ein eigener Schritt von garten' >> $changed; git commit -qam 'mein Schritt'"
must as garten den-know "Mia isst keinen Fisch." >/dev/null
must ask post /api/know '{"add": "Tom hat im Mai Geburtstag."}' >/dev/null
[ "$has_shared" = 0 ] || must as garten den-skills share skill eigen >/dev/null
must ask post /api/agents/nutrition/harness '{"harness": "vibe"}' >/dev/null
must ask post /api/agents/garten/model '{"model": "haiku"}' >/dev/null
for m in concierge nutrition garten schule reise; do must ask post "/api/agents/$m/message" "{\"text\": \"Erste Frage an $m\"}" >/dev/null; done
must ask quiet 120
for m in garten schule reise; do must ask post "/api/agents/$m/message" "{\"text\": \"Zweite Frage an $m\"}" >/dev/null; done
must ask quiet 120
must ask post /api/agents/schule/stop '{}' >/dev/null
must ask post /api/agents/schule/message '{"text": "Offene Frage an schule"}' >/dev/null
[ "$has_retire" = 0 ] || must ask post /api/agents/reise/retire '{}' >/dev/null
must as garten touch /home/den/standin/hold
must ask post /api/agents/garten/message '{"text": "HOLD Frage an garten, vom Update unterbrochen"}' >/dev/null
must as garten bash -c "for _ in \$(seq 60); do tail -n 1 /home/den/standin/log.jsonl | grep -q '\"garten\".*\"begin\"' && exit; sleep 0.5; done; exit 1"   # the run has begun
must ask all > "$run/before.json"
as concierge cat /home/den/standin/log.jsonl > "$run/before.log"
version_old="$(as concierge cat /den/app/VERSION)"
echo "the old box is version $version_old: $(python3 -I -c "
import json, sys
s = json.load(open(sys.argv[1]))['state']
print(', '.join('%s on %s%s' % (a['name'], a['harness'], '' if a['loop'] else ' (paused, %d open)' % a['open']) for a in s['agents']), '| today', s['costs']['today_usd'], 'USD')" "$run/before.json")"

echo "== the update, as the installer does it: the old box is stopped and goes, the new image takes the same volume and folder"
docker stop -t 10 "$name-old" >/dev/null
docker run --rm --network none --entrypoint /bin/rm -v "$vol:/v" "$new" -f /v/standin/hold     # the stand-in holds no run any more
files "$vol" "$run/DENMATES" > "$run/files_before.json"
if [ "$keep" = 0 ]; then docker rm "$name-old" >/dev/null; fi
v="$vol"; d="$run/DENMATES"
# the faults, planted between the two boxes
case "$fault" in
  volume) v="$vol-other"; docker volume create "$v" >/dev/null ;;
  folder) d="$run/other" ;;
  setting) docker run --rm --network none --entrypoint /bin/sed -v "$vol:/v" "$new" -i '/daily_cap_usd/d' /v/.config/den/settings.json ;;
  message) rm "$(find "$d/garten/talk/outbox" -name '*.md' | sort | head -1)" ;;
esac
box="$name-new"
check "the new box starts and its page answers" box_run "$box" "$new" "$v" "$d"
ask quiet 120 > "$run/quiet" 2>&1 || true
case "$fault" in
  file) as garten cp "/den/app/template/$changed" "$changed" ;;
  mode) as garten chmod 644 /home/den/.claude/.credentials.json ;;
esac
check "it comes to rest: no active Mate has an open message" ask quiet 60
ask all > "$run/after.json"
as concierge cat /home/den/standin/log.jsonl > "$run/after.log" 2>/dev/null
docker exec "$box" tar -C /den/app -cf - template beasts | tar -C "$run/other" -xf - 2>/dev/null    # the new box's own files, to compare with
files "$v" "$d" > "$run/files_after.json"

# ---- the comparison
cat > "$run/compare.py" <<'PY'
import fnmatch, json, os, re, sys
run, changed, had_retire, had_search, had_shared, owner = sys.argv[1], sys.argv[2], *(x == "1" for x in sys.argv[3:6]), int(sys.argv[6])
load = lambda f: json.load(open(os.path.join(run, f)))
b, a, fb, fa = load("before.json"), load("after.json"), load("files_before.json"), load("files_after.json")
n = failed = 0
def check(text, ok, said=()):
    global n, failed
    n += 1
    failed += not ok
    print(("ok    " if ok else "FAIL  ") + text)
    if not ok:
        for x in list(said)[:20]:
            print("      ", x)
sb, sa = b["state"], a["state"]
mb, ma = ({x["name"]: x for x in s["agents"]} for s in (sb, sa))

print("== the settings and the sign-ins")
want = {"language": "Deutsch", "look": "c", "daily_cap_usd": 7.5, "refresh_tokens": 150000, "claude_model": "opus", "vibe_model": "devstral-2",
        "opencode_model": "openai/gpt-5.5", "password": True}
if had_search:
    want["opencode_websearch"] = False
for k, v in want.items():
    check(f"{k} is still {v}", sb["settings"].get(k) == v and sa["settings"].get(k) == v, [f"before {sb['settings'].get(k)!r}, now {sa['settings'].get(k)!r}"])
check("the keys: Anthropic and OpenRouter are there, no other", sa["keys"] == sb["keys"] and sorted(k for k, v in sa["keys"].items() if v) == ["ANTHROPIC_API_KEY", "OPENROUTER_API_KEY"], [sa["keys"]])
for h in sb["harnesses"]:
    x, y = sb["harnesses"][h], sa["harnesses"][h]
    check(f"{h}: installed and signed in as before ({x['signed_in']})", (x["installed"], x["signed_in"]) == (y["installed"], y["signed_in"]), [x, y])
spent = lambda f: [json.loads(ln) for ln in (f.get("home/.config/den/costs.jsonl") or ["", 0, 0, 0, 0, ""])[5].splitlines()]
check(f"today's costs: the {sb['costs']['today_usd']} USD of before count, and what came since is a run's own share",
      sb["costs"]["today_usd"] > 0 and abs(sa["costs"]["today_usd"] - sb["costs"]["today_usd"] - sum(r["usd"] for r in spent(fa)[len(spent(fb)):])) < 0.001
      and all(sa["costs"]["per_agent"].get(k, 0) >= v for k, v in sb["costs"]["per_agent"].items()), [sb["costs"], sa["costs"]])

print("== the Mates on the page")
check("every Mate is there, and none beside them", sorted(ma) == sorted(mb), [sorted(mb), sorted(ma)])
for m in sorted(mb):
    x, y = mb[m], ma.get(m) or {}
    same = [k for k in ("harness", "loop", "mine", "job") if x[k] != y.get(k)]
    check(f"{m}: its program ({x['harness']}), active or paused ({'active' if x['loop'] else 'paused'}), its own model ({(x['mine'] or {}).get('model')}) and its job", not same, [f"{k}: {x[k]!r} -> {y.get(k)!r}" for k in same])
    was, talk = b["mates"][m]["talk"]["talk"], {t["id"]: t for t in ((a["mates"].get(m) or {}).get("talk") or {}).get("talk", [])}
    gone = [t for t in was if any(v and talk.get(t["id"], {}).get(k) != v for k, v in t.items())]
    check(f"{m}: its {len(was)} messages with their answers", bool(was) and not gone, gone)
    lost = [u for u, page in b["pages"].items() if u.startswith(f"/m/{m}/") and a["pages"].get(u) != page]
    if m in ("garten", "schule", "reise"):
        check(f"{m}: its page opens as it was", any(u.startswith(f"/m/{m}/") for u in b["pages"]) and not lost, lost)
        own = json.dumps((a["mates"].get(m) or {}).get("skills"))
        check(f"{m}: the page shows its own skill and its field", '"eigen"' in own and '"feld"' in own, [own[:600]])
check("schule: its open message is still open, and it still rests", (ma.get("schule") or {}).get("open") == 1 and (ma.get("schule") or {}).get("loop") is False)
if had_retire:
    check("reise is in the list of retired Mates", [r["name"] for r in sa.get("retired", [])] == ["reise"], [sa.get("retired")])
else:
    print("note  the old version cannot retire a Mate: reise is an active Mate")
check("what all Mates know: both entries, word for word", [e["text"] for e in b["know"]["entries"]] == [e["text"] for e in a["know"]["entries"]] and len(a["know"]["entries"]) == 2, [a["know"].get("entries")])
if had_shared:
    check("what all Mates share: the skill eigen", '"eigen"' in (a["/api/shared"] or ""), [a["/api/shared"]])
check("the report for a helper is written and names no key", bool(a["/api/report"]) and "made-up-key" not in a["/api/report"])

print("== every file, one by one")
mates = [m for m in ("concierge", "nutrition", "garten", "schule", "reise")]
place = lambda p: (re.match(r"folder/(?:_archive/)?([a-z][a-z0-9]+)/(.+)", p) or [None, None, None])
def shipped(mate, rel):       # the new box's version of this file of a Mate, if it is one of the box's files
    for root in (f"beasts/{mate}", "template"):
        p = os.path.join(run, "other", root, rel)
        if os.path.isfile(p):
            return open(p).read()
    return None
kept_program = lambda text: re.sub(r"(?m)^Harness: .*$", "Harness: HARNESS", text or "")
meant, lost, wrong, mixed = {}, [], [], []
def on_purpose(what, p):
    meant.setdefault(what, []).append(p)
for p, x in sorted(fb.items()):
    y = fa.get(p)
    m = place(p)
    mate, rel = (m[1], m[2]) if m[1] in mates else ("", "")
    if "/.git/" in p:
        continue                      # the history is compared below, by its commits
    if y is None:
        if mate and rel.endswith(".den-tmp") or re.search(r"/\.[^/]*\.tmp$|\.lock$", p):
            continue
        lost.append(p); continue
    record = bool(mate) and rel in (".den_template", ".den_files")
    if x[:3] != y[:3] or x[3] != y[3] and not record:      # kind, owner, group, rights
        wrong.append(f"{p}: {x[:4]} -> {y[:4]}")
    if x[4] == y[4]:
        continue
    if p in ("home/.config/den/costs.jsonl", "home/.config/den/update.log", "home/standin/log.jsonl") or rel == "STATE.md" or p == "home/.config/den/delivered.txt":
        (on_purpose("goes on where it stood", p) if y[5].startswith(x[5]) else wrong.append(f"{p}: what stood in it is not its beginning any more"))
    elif record:
        on_purpose("the box's record in each Mate", p)
    elif mate and shipped(mate, rel) is not None:
        (on_purpose("a file of the box, now the new version's", p) if kept_program(y[5]) == kept_program(shipped(mate, rel)) else wrong.append(f"{p}: neither as it was nor the new version's"))
    elif re.fullmatch(r"home/\.config/den/(sessions/.*|speeds\.json|models_seen\.json|last_update|update_failed\.json|models_dev\.json|free_blocked\.json|know_seen.*|skills_seen.*|seen/.*)", p) or p.startswith("home/standin/"):
        on_purpose("what the box and the programs note at each run", p)
    elif p == "home/.gitconfig" and y[5].replace("\tdirectory = *\n", "") == x[5].replace("\tdirectory = *\n", ""):
        on_purpose("git's settings of the box: the same line once more at each start, as in every version", p)
    elif p == "home/.config/opencode/opencode.json":
        conf = json.loads(y[5])
        (on_purpose("OpenCode's settings: the key for web search is added, the rest stays", p) if conf.get("theme") == "the-persons-own" else wrong.append(p))
    else:
        wrong.append(f"{p}: its content changed")
new = [p for p in sorted(fa) if p not in fb and "/.git/" not in p and fa[p][0] != "dir"]
odd = []
for p in new:
    m = place(p)
    mate, rel = (m[1], m[2]) if m[1] in mates else ("", "")
    if mate and shipped(mate, rel) is not None:
        on_purpose("a file of the box that the old version did not have", p)
    elif p == f"folder/garten/{changed}.box" and fa[p][5] == shipped("garten", changed):
        on_purpose("the new version's file beside the one the Mate changed", p)
    elif re.fullmatch(r"talk/(inbox|outbox)/[^/]+\.md", rel):
        on_purpose("messages and answers since", p)
    elif p.startswith(("home/.config/den/", "home/standin/")):
        on_purpose("what the box and the programs note at each run", re.sub(r"runs/[^/]+", "runs/...", p))
    elif p == "home/.gitconfig" or re.match(r"folder/_(shared|archive|household)/|folder/_removed\.txt", p):
        on_purpose("a folder or file of the box's own", p)
    else:
        odd.append(p)
check(f"none of the {len(fb)} files and folders of before is lost", not lost, lost)
check("each keeps its content, its owner and its rights, or changed on purpose", not wrong, wrong)
check("nothing came that cannot be explained", not odd, odd)
check(f"every file belongs to the person (user {owner}), in the folder and in the volume", all(v[1] == owner for v in fa.values()), [f"{p}: {v[1]}:{v[2]}" for p, v in fa.items() if v[1] != owner])
for p in ("home/.claude/.credentials.json", "home/.claude.json", "home/.vibe/oidc_tokens.json", "home/.local/share/opencode/auth.json", "home/.config/den/keys.env"):
    y = fa.get(p) or ["", 0, 0, "", ""]
    check(f"{p[5:]}: the same, and readable by the box alone", p in fb and y[4] == fb[p][4] and y[3] == "0o600", [y[:4]])
for p in ("folder/Notiz von Paul.txt", "folder/Fotos/Mia.txt"):
    check(f"the person's own {p[7:]} lies untouched", p in fb and fa.get(p) == fb[p])
where = "folder/garten/" + changed
check("the file garten changed is still garten's, the box's lies beside it", "ein eigener Schritt von garten" in (fa.get(where) or [""] * 6)[5] and (fa.get(where + ".box") or [""] * 6)[5] == shipped("garten", changed))
said = [v[5] for p, v in fa.items() if p.startswith("folder/garten/talk/inbox/") and p not in fb]
check("and one message from the box, in the person's language, tells garten so", len(said) == 1 and said[0].startswith("From: box") and changed in said[0] and "Die Box wurde aktualisiert." in said[0], said)
others = [p for p in fa if p not in fb and "/talk/inbox/" in p and not p.startswith("folder/garten/")]
check("no other Mate gets a message", not others, others)
behind = [f"{m}/{r}" for m in mates for top in ("template", f"beasts/{m}") for root, _, names in os.walk(os.path.join(run, "other", top)) for r in [os.path.relpath(os.path.join(root, x), os.path.join(run, "other", top)) for x in names]
          if (r in ("AGENTS.md", "CLAUDE.md") or r.startswith(".agents/skills/")) and not (m == "reise" and had_retire) and (m, r) != ("garten", changed)
          and (fa.get(f"folder/{m}/{r}") or [""] * 6)[5] != shipped(m, r)]
check("every active Mate has the new version's rules and skills", not behind, behind)

print("== changed on purpose")
for what, ps in meant.items():
    short = sorted({re.sub(r"talk/(inbox|outbox)/[^/]+", r"talk/\1/...", re.sub(r"^folder/(?:_archive/)?(concierge|nutrition|garten|schule|reise)/", "<Mate>/", p)) for p in ps})
    print(f"      {what} ({len(ps)}): " + ", ".join(short[:14]) + (f" and {len(short) - 14} more" if len(short) > 14 else ""))
print("== what the page tells beside what it told before:", ", ".join(sorted(set(sa) - set(sb))) or "nothing new",
      "| settings:", ", ".join(f"{k}={sa['settings'][k]}" for k in sorted(set(sa["settings"]) - set(sb["settings"]))) or "none new",
      "| gone:", ", ".join(sorted((set(sb) - set(sa)) | (set(sb["settings"]) - set(sa["settings"])))) or "nothing")

print("== the run the update cut off")
runs = [json.loads(ln) for ln in open(os.path.join(run, "after.log"))]
old_runs = sum(1 for _ in open(os.path.join(run, "before.log")))
sid = [r["sid"] for r in runs[:old_runs] if r["mate"] == "garten" and not r["fresh"]][-1:]
later = [r for r in runs[old_runs:] if r["mate"] == "garten" and r["what"] == "end"]
talk = ((a["mates"].get("garten") or {}).get("talk") or {}).get("talk", [])
cut = [t for t in talk if "HOLD" in t["q"]]
check("garten: the message whose run was cut off is answered after the start, in the conversation of before", bool(cut) and "Answer to: HOLD" in (cut[0]["a"] or "") and bool(later) and [later[0]["sid"]] == sid, [cut, sid, later[:2]])
print(f"compare: {n} {failed}")
PY
owner="$(stat -c %u "$run/DENMATES")"
python3 -I "$run/compare.py" "$run" "$changed" "$has_retire" "$has_search" "$has_shared" "$owner" > "$run/said" 2>&1
grep -v '^compare: ' "$run/said"
read -r _ cn cf < <(grep '^compare: ' "$run/said") || { cn=1; cf=1; echo "FAIL  the comparison did not come to its end"; }
n=$((n + cn)); failed=$((failed + cf))

echo "== the page's door"
check "without the password, and with a wrong one, the page stays closed; with it, it opens" \
  holds '[ "$(ask code /api/state "")" = 401 ] && [ "$(ask code /api/state falsch)" = 401 ] && [ "$(ask code /api/state "Rosenkohl 7")" = 200 ]'

echo "== the Mates' history"
bad=""
for m in concierge nutrition garten schule reise; do
  at="$d/$m"; [ -d "$at" ] || at="$d/_archive/$m"
  heads="$(as concierge git -C "/den/beasts/${at#"$d/"}" log --format=%an 2>/dev/null)"
  as concierge git -C "/den/beasts/${at#"$d/"}" fsck >/dev/null 2>&1 && [ -n "$heads" ] && case "$heads" in *"$m"*) ;; *) false ;; esac || bad="$bad $m"
done
check "every Mate's history is whole${bad:+ (not:$bad)}" [ -z "$bad" ]

echo "== the conversations go on"
goes_on() {   # goes_on <Mate>: a new message is answered; in the conversation the Mate had before the update?
  ask post "/api/agents/$1/message" "{\"text\": \"Neue Frage an $1\"}" >/dev/null && ask quiet 60 || return 1
  as concierge cat /home/den/standin/log.jsonl > "$run/now.log"
  ask all > "$run/now.json"
  python3 -I - "$run" "$1" <<'PY'
import json, sys
run, mate = sys.argv[1:]
rows = lambda f: [r for r in map(json.loads, open(f"{run}/{f}")) if r["mate"] == mate and r["what"] == "end"]
last = [t for t in json.load(open(f"{run}/now.json"))["mates"][mate]["talk"]["talk"] if t["q"].strip() == f"Neue Frage an {mate}"]
before, now = rows("before.log"), rows("now.log")[-1]
print("answered:", last and last[0]["a"], "| conversation before:", before and before[-1]["sid"], "| now:", now["sid"], "| model:", now["model"])
sys.exit(not (last and f"Neue Frage an {mate}" in (last[0]["a"] or "") and before and now["sid"] == before[-1]["sid"] and not now["fresh"]))
PY
}
for m in concierge nutrition garten; do check "$m answers, in the conversation it had with the old version" goes_on "$m"; done
ask post /api/agents/schule/start '{}' >/dev/null
check "schule, taken up again, answers its open message and a new one, in its old conversation" goes_on schule
if [ "$has_retire" = 1 ]; then
  check "reise comes back from the archive" ask post /api/agents/reise/restore '{}'
  as reise test -f AGENTS.md
  check "with the new version's rules" as reise cmp AGENTS.md /den/app/template/AGENTS.md
fi
check "reise answers, in its old conversation" goes_on reise

echo "== a second start"
ask all > "$run/one.json"
docker stop -t 10 "$box" >/dev/null; files "$v" "$d" > "$run/files_one.json"
docker start "$box" >/dev/null
check "the box starts a second time" ask up
sleep 6; ask quiet 60 >/dev/null
ask all > "$run/two.json"; files "$v" "$d" > "$run/files_two.json"
check "a second start changes no file of the person, of a Mate or of the settings, and writes no message" python3 -I - "$run" <<'PY'
import json, re, sys
run = sys.argv[1]
one, two = (json.load(open(f"{run}/{f}")) for f in ("files_one.json", "files_two.json"))
quiet = re.compile(r"home/\.config/den/(last_update|update\.log|models_.*|tailscale.*|speeds\.json)|home/\.gitconfig")   # .gitconfig: one line more at each start, of every version
diff = [p for p in sorted(set(one) | set(two)) if one.get(p) != two.get(p) and not quiet.match(p) and not p.endswith((".lock",)) and "/.git/" not in p]
print("\n".join(diff))
s, t = (json.load(open(f"{run}/{f}"))["state"] for f in ("one.json", "two.json"))
if s["settings"] != t["settings"] or [a["name"] for a in s["agents"]] != [a["name"] for a in t["agents"]] or s["costs"] != t["costs"]:
    print("the page's state differs"); diff.append("state")
sys.exit(bool(diff))
PY

echo "== the box's log"
docker logs "$box" > "$run/log" 2>&1
bad="$(grep -n -i -E 'traceback|error|exception|not updated|not written|could not|cannot|denied|unreadable|no such' "$run/log" | head -20)"
check "no complaint in it" holds '[ -z "$bad" ] || { printf "%s\n" "$bad"; false; }'
grep -E 'updated|template|kept' "$run/log" | sed 's/^/      | /' | cut -c1-220
version_new="$(as concierge cat /den/app/VERSION)"

echo "== the way back: the old image on what the new one left, as the installer starts it when the new page does not answer"
docker stop -t 10 "$box" >/dev/null
docker rm "$name-old" >/dev/null 2>&1
box="$name-old"
check "the old box starts again and its page answers" box_run "$box" "$old" "$v" "$d"
ask quiet 60 >/dev/null
ask all > "$run/back.json"
check "with the same settings, keys and Mates" python3 -I - "$run" <<'PY'
import json, sys
b, z = (json.load(open(f"{sys.argv[1]}/{f}"))["state"] for f in ("before.json", "back.json"))
differ = [k for k, v in b["settings"].items() if z["settings"].get(k) != v]
names = [sorted(a["name"] for a in s["agents"]) for s in (b, z)]
print("settings that differ:", differ, "| Mates:", names, "| keys the same:", b["keys"] == z["keys"])
sys.exit(bool(differ or not set(names[0]) <= set(names[1]) or b["keys"] != z["keys"]))
PY
check "garten answers there, in its conversation" goes_on garten
bad="$(docker logs "$box" 2>&1 | grep -n -i -E 'traceback|error|exception|not updated|not written|could not|denied' | head -20)"
check "and its log has no complaint" holds '[ -z "$bad" ] || { printf "%s\n" "$bad"; false; }'
echo "check_update: $n checks, $failed failed   (from $version_old to $version_new${fault:+, with the fault $fault})"
[ "$failed" = 0 ]
