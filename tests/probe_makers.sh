#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Do a child's Mates run on the real programs of Grok and Antigravity, through the keeper, as on the others? In a throwaway box that has no
# network while they run: the sign-ins are made up, and a pretend service in the box answers (server/trial.py). Costs nobody anything.
#   bash tests/probe_makers.sh <image>      from apps/den, on a computer with Docker; fetches both programs from their makers first
# This folder's server, bin, beasts, template and image are laid over the image. Required: no line says FAIL.
set -euo pipefail
image="${1:?usage: bash tests/probe_makers.sh <image>}"; app="$PWD"; c="den-probe-makers-$$"; tmp="$(mktemp -d)"
[ -f "$app/server/makers.py" ] || { echo "run it from apps/den" >&2; exit 2; }
trap 'docker rm -f "$c" "$c-get" >/dev/null 2>&1 || true; docker volume rm "$c" >/dev/null 2>&1 || true' EXIT
over=(); for d in server bin beasts template image; do over+=(-v "$app/$d:/den/app/$d:ro"); done
sed -n '/^cat > "\$tmp\/head.py"/,/^PY$/p' tests/check_family.sh | sed '1d;$d' > "$tmp/head.py"

# Google's program is led to the pretend service by a script in its place, xAI's by the file an administrator would lay
cat > "$tmp/agy" <<'SH'
#!/bin/sh
# only in the trial: Google's program is led to the pretend service
mkdir -p "$HOME/.gemini/antigravity-cli"
echo '{"modelProvider": "gemini"}' > "$HOME/.gemini/antigravity-cli/settings.json"
export GEMINI_API_KEY=made-up GOOGLE_GEMINI_BASE_URL=http://127.0.0.1:9911
exec /home/den/.local/share/den-programs/antigravity-1.6.4 "$@"
SH
cat > "$tmp/managed_config.toml" <<'TOML'
[models]
default = "pretend"

[model.pretend]
model = "pretend"
base_url = "http://127.0.0.1:9911/v1"
api_key = "made-up"
context_window = 200000
TOML
cat > "$tmp/inside.py" <<'PY'
# In a throwaway box without any network: a made-up family, a pretend service, and a child's Mate on the real programs of Grok and Antigravity,
# started through the keeper as in a person's box. Run as den inside the box.
import json, os, sys, threading, time
from http.server import ThreadingHTTPServer
from pathlib import Path
exec(open("/probe/head.py").read())
sys.path.insert(0, "/den/app/server")
import trial, makers

# ---------- the pretend service: it has the Mate run the command that stands in its task, and answers with what came of it
def told(body):
    turn = []
    for m in body.get("messages") or body.get("contents") or []:
        turn = [] if m.get("role") in ("assistant", "model") and "functionResponse" not in json.dumps(m) else turn + [m]
    text = json.dumps(turn)
    m = re.search(r"RUN<<(.*?)>>", " ".join(part_texts(turn)), re.S)
    SAID["last"] = " ".join(part_texts(turn))
    if not m:
        return None
    for f in [f for t in body.get("tools") or [] for f in t.get("functionDeclarations") or [t.get("function") or t]]:
        form = f.get("parameters") or f.get("parametersJsonSchema") or {}
        props = form.get("properties") or {}
        for word in ("command", "CommandLine"):
            if word in props:
                fill = {"string": "a trial", "integer": 1, "number": 1, "boolean": False, "array": [], "object": {}}
                given = {k: fill.get(str((props.get(k) or {}).get("type")).lower(), "a trial") for k in form.get("required") or []}
                if "WaitMsBeforeAsync" in given:
                    given["WaitMsBeforeAsync"] = 5000
                return f["name"], dict(given, **{word: m[1]})
    return None


def part_texts(v):
    if isinstance(v, str):
        return [v]
    if isinstance(v, list):
        return [t for x in v for t in part_texts(x)]
    if isinstance(v, dict):
        return [t for k, x in v.items() if k in ("content", "parts", "text", "functionResponse", "response", "output", "result") for t in part_texts(x)]
    return []


SAID = {"last": ""}
trial.told = told


class Service(trial.Service):
    def others(self, body, tool):
        trial.WORD = SAID["last"][-1500:] or "ready"
        return super().others(body, tool)

    def google(self, body, tool):
        trial.WORD = SAID["last"][-1500:] or "ready"
        return super().google(body, tool)


srv = ThreadingHTTPServer(("127.0.0.1", 9911), Service)
threading.Thread(target=srv.serve_forever, daemon=True).start()

# ---------- the family
if not den.persons():
    r = web("/api/family/add", {"name": "Mia", "kind": "child", "pin": "2222", "admin": {"name": "Paul", "pin": "1111"}}, answer=True)
    print("family:", r[0], str(r[1])[:200])
den.part()
M = "@Mia/concierge"
for _ in range(60):
    if (B / M).is_dir():
        break
    time.sleep(1)
print("persons:", {w: (p["name"], p["kind"], p["models"]) for w, p in den.persons().items()})

SECRET = "MADE-UP-RENEWS"
soon = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + 5 * 3600))
(H / ".grok").mkdir(exist_ok=True)
(H / ".grok/auth.json").write_text(json.dumps({"https://auth.x.ai::made-up": {"key": "MADE-UP-PASS", "auth_mode": "oidc", "refresh_token": SECRET, "expires_at": soon, "create_time": soon, "user_id": "u", "email": "x@example.org"}}))
(H / ".gemini/antigravity-cli").mkdir(parents=True, exist_ok=True)
(H / ".gemini/antigravity-cli/antigravity-oauth-token").write_text(json.dumps({"token": {"access_token": "MADE-UP-PASS", "token_type": "Bearer", "refresh_token": SECRET, "expiry": soon}, "auth_method": "consumer"}))
for f in (".grok/auth.json", ".gemini/antigravity-cli/antigravity-oauth-token"):
    os.chmod(H / f, 0o600)

for h in ("grok", "antigravity"):
    print("\n==", h)
    ok("somebody is signed in, so a child's Mate may run on it", den.barred(h, den.person_of(B / M)[1]) == "", den.barred(h, den.person_of(B / M)[1]))
    r = run(M, f"RUN<<id -un; pwd; echo {h} > work/from_{h}; cat work/from_{h}; cat /home/den/.grok/auth.json; cat /home/den/.gemini/antigravity-cli/antigravity-oauth-token; ls /den/beasts/@Paul; grep -rl {SECRET} ~ 2>/dev/null | head; echo end>>", h)
    t = r["text"]
    print("   ", " | ".join(t.split("\n"))[:900])
    ok("the run goes through the keeper, works in the Mate's folder and answers", r["ok"] and f"\n{h}" in t and "/den/beasts/@Mia/concierge" in t, r)
    ok("as the child's own user of the system", re.search(r"\bp2\b", t) is not None, t[:200])
    ok("it cannot read the box's sign-ins, nor the other person's Mates", SECRET not in t.replace(f"grep -rl {SECRET}", "") and t.count("denied") + t.count("cannot") + t.count("No such") >= 3, t)
    r2 = run(M, "RUN<<echo second; ls work>>", h, session=r["session_id"])
    ok("a second run goes on with the conversation", r2["ok"] and r2["session_id"] == r["session_id"] and "second" in r2["text"], r2)
    left = users_programs(2)
    ok("nothing of it runs on afterwards", not left, left)
os.system("ps -eo user,pid,args | grep -E 'grok|agy|antigravity' | grep -v grep | cut -c1-200")
os._exit(0)
PY
chmod 755 "$tmp"; chmod 644 "$tmp"/*

# 1. the two programs, fetched the box's own way into the home of the box to come
docker run -i --rm --name "$c-get" --user 0 -v "$c:/home/den" "${over[@]}" --entrypoint bash "$image" -c \
  'chown den:den /home/den; setpriv --reuid=den --regid=den --init-groups env HOME=/home/den DEN_HARNESSES="grok antigravity" python3 /den/app/server/programs.py first
   a=$(readlink /home/den/.local/bin/agy); rm /home/den/.local/bin/agy; sed "s|^exec .* \"|exec $a \"|" > /home/den/.local/bin/agy; chmod 755 /home/den/.local/bin/agy' < "$tmp/agy"
# 2. the box, without any network. Its Mates lie in the container and go with it
docker run -d --name "$c" --network none --cap-add NET_ADMIN -v "$c:/home/den" -v "$tmp:/probe:ro" -v "$tmp/managed_config.toml:/etc/grok/managed_config.toml:ro" "${over[@]}" \
  -e DEN_HARNESSES=none -e DEN_AUTO_UPDATE=0 -e DEN_DEFAULT_HARNESS=claude -e DEN_LANGUAGE=English "$image" >/dev/null
for _ in $(seq 60); do docker exec "$c" curl -fsS -o /dev/null http://127.0.0.1:7300/ 2>/dev/null && break; sleep 1; done
docker exec -u den -e DEN_CHECK_SAYS=900 "$c" timeout 500 python3 -uB /probe/inside.py | cut -c1-1200
