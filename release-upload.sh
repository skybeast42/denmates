#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Put the folder of a release (dist/release/, made by release.sh) onto GitHub as a draft. A draft is seen only by
# those who may write to the repository. With --publish it is published too, as the latest release, once all eight
# files are there and whole; without it that is a person's click on the draft's page. What is out stays out.
#   bash release-upload.sh 0.5.0 --dry-run
#         look at the folder and say, request by request, what would be sent. It needs no token and asks nothing
#         of GitHub.
#   bash release-upload.sh 0.5.0 --yes --token-file <file>
#         do it. Without --yes nothing is sent. With --publish behind it: publish it at the end.
# The file holds the token in its first line, belongs to nobody but its owner (chmod 600) and lies outside this
# folder. The token needs one right: "Contents", read and write, for the one repository. It is handed to curl
# through a pipe: it stands on no command line, in no variable and in nothing this script writes.
# The tag v<version> must be on GitHub before: without it GitHub would make one from whatever stands there.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

api="https://api.github.com/repos/skybeast42/denmates"
uploads="https://uploads.github.com/repos/skybeast42/denmates"
dir="dist/release"
usage="usage: bash release-upload.sh <version> --dry-run
       bash release-upload.sh <version> --yes --token-file <file> [--publish]"
stop() { echo "release-upload.sh: $*" >&2; exit 1; }

v=""; yes=0; dry=0; publish=0; token_file=""
while [ $# -gt 0 ]; do
  case "$1" in
    --yes) yes=1 ;;
    --dry-run) dry=1 ;;
    --publish) publish=1 ;;
    --token-file) token_file="${2:-}"; if [ -z "$token_file" ]; then echo "$usage" >&2; exit 2; fi; shift ;;
    -*) echo "$usage" >&2; exit 2 ;;
    *) if [ -n "$v" ]; then echo "$usage" >&2; exit 2; fi; v="$1" ;;
  esac
  shift
done
if [ -z "$v" ] || [ "$((yes + dry))" != 1 ]; then
  echo "$usage" >&2
  echo "Nothing was sent. It sends only with --yes, and --dry-run says what that would be." >&2
  exit 2
fi
if [ "$dry" = 0 ]; then
  if [ -z "$token_file" ] || [ ! -f "$token_file" ]; then stop "the file with the token is missing: --token-file <file>. Nothing was sent."; fi
  case "$(stat -L -c %a "$token_file")" in *00) ;; *) stop "others may read $token_file. First: chmod 600 $token_file. Nothing was sent." ;; esac
  if ! head -n 1 "$token_file" | tr -d '\r' | grep -q -x -E '[A-Za-z0-9_]{20,}'; then stop "the first line of $token_file is not a token. Nothing was sent."; fi
fi

if ! said="$(bash tests/check_release.sh "$dir" "$v" 2>&1)"; then
  printf '%s\n' "$said" | grep -v '^ok: ' >&2 || true
  stop "$dir is not the release of $v as it should be. Nothing was sent."
fi
echo "$dir: $(printf '%s\n' "$said" | tail -n 1)"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
answer="$tmp/answer"
draft=""
# read_json <expression over the answer a>
read_json() { python3 -I -c 'import json, sys
a = json.load(open(sys.argv[1], encoding="utf-8"))
print(eval(sys.argv[2], {"a": a, "arg": sys.argv[3:]}))' "$answer" "$@"; }
header() { tr -d '\r' < "$token_file" | sed -n '1s/^/Authorization: Bearer /p'; }
# request <what it is for> <the code that is right> <method> <address> [more for curl]
request() {
  local what="$1" want="$2" method="$3" url="$4" code
  shift 4
  if [ "$dry" = 1 ]; then echo "would send: $method $url"; echo "            $what"; return 0; fi
  # -q: no settings of the person's own, which could write a log. No -L: the token goes to no other place
  code="$(curl -q -sS --proto '=https' --connect-timeout 30 --speed-limit 1000 --speed-time 120 -o "$answer" -w '%{http_code}' \
    -X "$method" -H @<(header) -H 'Accept: application/vnd.github+json' -H 'X-GitHub-Api-Version: 2026-03-10' \
    -H 'User-Agent: denmates-release' "$@" "$url")" || code="none"
  if [ "$code" != "$want" ]; then
    echo "release-upload.sh: $method $url: GitHub's answer was $code and not $want ($what)." >&2
    { head -c 600 "$answer" 2>/dev/null || true; echo; } >&2
    if [ -n "$draft" ]; then echo "The draft stays there with what came so far: $draft. Delete it on that page, then run this again." >&2; fi
    exit 1
  fi
}

request "the tag must be there: the source of $v is pushed before its files" 200 GET "$api/git/ref/tags/v$v"
request "no release and no draft of v$v may be there yet" 200 GET "$api/releases?per_page=100"
if [ "$dry" = 0 ]; then
  there="$(read_json '" ".join(r["html_url"] for r in a if r["tag_name"] == arg[0])' "v$v")"
  if [ -n "$there" ]; then stop "there is one already: $there. Delete it there first if it is an unfinished draft. Nothing was sent."; fi
fi

python3 -I -c 'import json, sys
notes = open(sys.argv[2], encoding="utf-8").read()
print(json.dumps({"tag_name": "v" + sys.argv[1], "name": "Denmates " + sys.argv[1], "draft": True, "prerelease": False, "body": notes}, ensure_ascii=False))' \
  "$v" "$dir/NOTES.md" > "$tmp/release.json"
request "the draft \"Denmates $v\" with the text of $dir/NOTES.md" 201 POST "$api/releases" \
  -H 'Content-Type: application/json' --data-binary "@$tmp/release.json"
if [ "$dry" = 1 ]; then
  sed 's/^/            /' "$tmp/release.json"
  to="$uploads/releases/<number of the draft>/assets"
else
  draft="$(read_json 'a["html_url"]')"
  number="$(read_json 'int(a["id"])')"
  echo "the draft is there: $draft"
  to="$uploads/releases/$number/assets"
fi

for f in denmates-windows.zip denmates-macos.tar.gz denmates-linux.tar.gz denmates-sources.tar denmates-app.tar.gz denmates-app.json THIRD_PARTY.md SHA256SUMS; do
  size="$(stat -c %s "$dir/$f")"; sum="$(sha256sum "$dir/$f" | cut -d' ' -f1)"
  # -T reads the file while it sends it; --data-binary would first take the whole file into memory
  request "the file $dir/$f, $size bytes, sha256 $sum" 201 POST "$to?name=$f" -H 'Content-Type: application/octet-stream' -H 'Expect:' -T "$dir/$f"
  if [ "$dry" = 1 ]; then continue; fi
  if [ "$(read_json 'a["name"] == arg[0] and a["state"] == "uploaded" and a["size"] == int(arg[1]) and (a.get("digest") or arg[2]) == arg[2]' "$f" "$size" "sha256:$sum")" != True ]; then
    stop "$f did not come through whole. The draft stays there: $draft. Delete it on that page, then run this again."
  fi
  echo "sent: $f, $size bytes"
done
if [ "$publish" = 1 ]; then
  if [ "$dry" = 1 ]; then number="<number of the draft>"; fi
  request "the draft becomes the latest release: from here on everybody sees it" 200 PATCH "$api/releases/$number" \
    -H 'Content-Type: application/json' --data-binary '{"draft": false, "make_latest": "true"}'
  if [ "$dry" = 1 ]; then echo "Nothing was sent."; exit 0; fi
  if [ "$(read_json 'a["draft"] is False and a["tag_name"] == arg[0]' "v$v")" != True ]; then stop "GitHub did not publish it. The draft stays there: $draft"; fi
  echo "published: $(read_json 'a["html_url"]')"
  exit 0
fi
if [ "$dry" = 1 ]; then echo "Nothing was sent. The release would be a draft until a person publishes it."; exit 0; fi

echo "All eight files are there. Nobody sees them yet. A person looks at the draft and clicks \"Publish release\":"
echo "  $draft"
