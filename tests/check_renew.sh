#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# The box's own update (ticket 40) the whole way, in a real box from a real image. Needs Docker.
#   bash tests/check_renew.sh <image>        from apps/den, where Docker is
# A pretend place of releases stands beside a throwaway box. It offers first a good version, 0.99.1, then one whose server
# ends at once, 0.99.2, then one that starts and never shows its page, 0.99.3. What must hold: the box comes up as 0.99.1 with the
# same Mates, settings and messages; it goes back to 0.99.1 from each of the two others and says which one failed; a restart keeps
# 0.99.1; a new container from the image begins with the image's version. No AI program runs, nothing is fetched from outside.
# DEN_RENEW_FROM names an older image that the box begins from: then it goes over to this one's version by the button, and what the Mates noted and made is compared.
# It makes the containers den-renew-box and den-renew-web, the network and the volume den-renew (DEN_RENEW_NAME: another name), a folder from mktemp, and takes them away.
# It takes about six minutes: a version that does not come up has three minutes. Required at the end: "check_renew: 0 problems".
set -u
image="${1:?usage: bash tests/check_renew.sh <image>}"
from="${DEN_RENEW_FROM:-$image}"; net="${DEN_RENEW_NAME:-den-renew}"; box="$net-box"; web="$net-web"; port="${DEN_RENEW_PORT:-7345}"
tmp="$(mktemp -d)"; p=0
ok()  { echo "ok: $*"; }
bad() { echo "PROBLEM: $*"; p=$((p + 1)); }
clear_all() {
  docker rm -f "$box" "$web" >/dev/null 2>&1
  docker volume rm "$net" >/dev/null 2>&1
  docker network rm "$net" >/dev/null 2>&1
}
finish() {
  clear_all
  docker run --rm --user 0 --network none --entrypoint find -v "$tmp:/x" "$image" /x -mindepth 1 -delete   # some of it is root's
  rmdir "$tmp"
}
clear_all
trap finish EXIT
mkdir -p "$tmp/web/latest/download" "$tmp/mates" "$tmp/app"
chmod 755 "$tmp" "$tmp/web"

# offer <version> <what is put before the server's last lines>: a release, made from the image's own files
offer() {
  local v="$1" fault="$2"
  docker run --rm --network none --user 0 --entrypoint bash -e V="$v" -e FAULT="$fault" -v "$tmp/web:/web" "$image" -c '
    set -e; cp -a /den/box /tmp/a; cd /tmp/a; echo "$V" > VERSION
    if [ -n "$FAULT" ]; then sed -i "s/^if __name__ == .__main__.:/$FAULT\n&/" server/den.py; fi
    mkdir -p "/web/download/v$V"; tar --sort=name --owner=0 --group=0 -czf "/web/download/v$V/denmates-app.tar.gz" .
    sum="$(sha256sum "/web/download/v$V/denmates-app.tar.gz" | cut -d" " -f1)"
    printf "{\"version\": \"%s\", \"base\": %s, \"sha256\": \"%s\", \"news\": {\"%s\": {\"en\": [\"New.\"]}}}\n" "$V" "$(cat image/BASE)" "$sum" "$V" > /web/latest/download/denmates-app.json
    chmod -R a+rX /web'
}
start_box() {
  docker run -d --name "$box" --network "$net" --restart unless-stopped --cap-add NET_ADMIN -p "127.0.0.1:$port:7300" \
    -e DEN_HARNESSES=none -e DEN_AUTO_UPDATE=0 -e DEN_LANGUAGE=English -e DEN_RELEASES="http://$web:8000" \
    -v "$net:/home/den" -v "$tmp/mates:/den/beasts" "$from" >/dev/null
}
ask()   { curl -s -m 20 "http://127.0.0.1:$port$1"; }
press() { curl -s -m 30 -H 'Content-Type: application/json' -H 'X-Den: 1' -d "$2" "http://127.0.0.1:$port$1"; }
field() { python3 -I -c 'import json, sys
try: b = json.load(sys.stdin)["box"]
except Exception: b = {}
print(b.get(sys.argv[1], ""))' "$1"; }
version() { ask /api/state | field version; }
# until_is <what> <value> <seconds>
until_is() { local t0=$SECONDS; while [ $((SECONDS - t0)) -lt "$3" ]; do [ "$(ask /api/state | field "$1")" = "$2" ] && return 0; sleep 2; done; return 1; }
what='.*'; [ "$from" = "$image" ] || what='\./[a-z]*/\(talk\|work\|guidance\|STATE.md\|DECISIONS.md\|TODOLIST.md\).*'     # the box's own files in a Mate are the new version's
kept() { docker exec -e WHAT="$what" "$box" bash -c 'cd /den/beasts && find . -type f ! -path "*/.git/*" -regex "$WHAT" -exec sha256sum {} + | sort -k2; cat /home/den/.config/den/settings.json' | sha256sum; }

docker network create "$net" >/dev/null
docker run -d --name "$web" --network "$net" --user 0 --entrypoint python3 -v "$tmp/web:/web:ro" "$image" -m http.server 8000 --directory /web >/dev/null
offer 0.99.1 ""
start_box
first=""
for _ in $(seq 60); do first="$(version)"; [ -n "$first" ] && break; sleep 2; done
if [ -n "$first" ]; then ok "the box is up as $first"; else bad "the box did not come up"; docker logs --tail 20 "$box"; echo "check_renew: $p problems"; exit 1; fi
press /api/settings '{"daily_cap_usd": 3.5}' >/dev/null
press /api/agents/concierge/stop '{}' >/dev/null
press /api/agents/concierge/message '{"text": "Keep this."}' >/dev/null
sleep 2; was="$(kept)"

echo "== a good version"
said="$(press /api/box/look '{}')"
if [ "$(echo "$said" | field newer) $(echo "$said" | field way)" = "0.99.1 button" ]; then ok "the box sees it, and can bring it in by itself"; else bad "it does not see it: $said"; fi
t0=$SECONDS; said="$(press /api/box/renew '{"now": true}')"
if until_is version 0.99.1 120; then ok "it runs as 0.99.1, $((SECONDS - t0)) s after the click"; else bad "it is $(version) after two minutes: $said $(ask /api/state | field problem)"; docker logs --tail 20 "$box"; fi
if [ "$(kept)" = "$was" ]; then ok "the Mates, the message and the settings are as they were"; else bad "something of the Mates or the settings changed"; fi
if [ "$(ask /api/state | python3 -I -c 'import json, sys; print(repr(json.load(sys.stdin).get("apart")))')" = "''" ]; then ok "its Mates are kept apart from the sign-ins and keys"; else bad "its Mates are not kept apart: $(docker logs --tail 5 "$box" 2>&1)"; fi
sleep 20
if docker exec "$box" test ! -e /den/trying && [ "$(ask /api/state | field failed)" = "" ]; then ok "it has shown itself, and nothing is being tried any more"; else bad "it still counts as tried"; fi
docker exec "$box" bash -c 'cmp /etc/claude-code/managed-settings.json /den/app/image/claude-managed-settings.json && [ "$(stat -c "%U %a" /den/app/server/den.py)" = "root 644" ] && [ "$(stat -c "%U" /den/app /den/new-0.99.1)" = "root
root" ]' && ok "its files are root's, and the rules for Claude Code are this version's" || bad "the files of the new version are not as they should be"
docker exec -u den "$box" bash -c 'touch /den/x || ln -s /tmp /den/app.x || rm -f /den/BASE || mv /den/app /den/y' >/dev/null 2>&1 && bad "the Mates' user can change something there" || ok "the Mates' user can change nothing there"

echo "== a version whose server ends at once"
offer 0.99.2 'raise SystemExit("a fault on purpose")'
press /api/box/look '{}' >/dev/null; press /api/box/renew '{"now": true}' >/dev/null
if until_is failed 0.99.2 260; then ok "it went back, and says that 0.99.2 did not start"; else bad "no word of 0.99.2: failed is \"$(ask /api/state | field failed)\""; docker logs --tail 20 "$box"; fi
if [ "$(version)" = 0.99.1 ] && [ "$(kept)" = "$was" ]; then ok "0.99.1 runs again, with everything as it was"; else bad "it runs as $(version)"; fi

echo "== a version that starts and never shows its page"
offer 0.99.3 'time.sleep(100000)'
press /api/box/look '{}' >/dev/null; press /api/box/renew '{"now": true}' >/dev/null
if until_is failed 0.99.3 420; then ok "it went back by itself after its three minutes"; else bad "it did not go back: $(docker logs --tail 5 "$box" 2>&1)"; fi
if [ "$(version)" = 0.99.1 ]; then ok "0.99.1 runs again"; else bad "it runs as $(version)"; fi

echo "== afterwards"
docker restart -t 5 "$box" >/dev/null
if until_is version 0.99.1 90; then ok "a restart keeps 0.99.1"; else bad "after a restart it is $(version)"; fi
docker rm -f "$box" >/dev/null; start_box
if until_is version "$first" 90; then ok "a new container begins with the image's version, $first"; else bad "a new container is $(version)"; fi
if [ "$(kept)" = "$was" ]; then ok "and the Mates, the message and the settings are as they were"; else bad "something changed on the way"; fi

echo "check_renew: $p problems"
[ "$p" = 0 ]
