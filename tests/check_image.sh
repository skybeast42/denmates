#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Look into a built image of Denmates without starting the box. Needs Docker.
#   bash tests/check_image.sh den-box:0.2.0 [linux/amd64]
# It checks: the licence and the notices are inside; every Python package of the image stands in the notices
# with its version; Ubuntu's packages carry their copyright files; none of the three agent programs is inside
# (the box fetches them from their makers at its first start); the mockups are not inside; the rule that no Mate sends
# mail lies where Claude Code reads it, and only root can change it; the box's start as root takes no program from the
# home of the Mates.
# Required at the end: "check_image: 0 problems". build-image.sh runs this before an image counts as built.
set -u
image="${1:-}"; platform="${2:-}"
if [ -z "$image" ]; then echo "usage: bash tests/check_image.sh <image> [linux/amd64|linux/arm64]"; exit 2; fi
opts=()
if [ -n "$platform" ]; then opts+=(--platform "$platform"); fi
docker run --rm -i ${opts[@]+"${opts[@]}"} --entrypoint sh "$image" -s <<'INSIDE'
p=0
ok()  { echo "ok: $*"; }
bad() { echo "PROBLEM: $*"; p=$((p + 1)); }
app=/den/app

if sha256sum "$app/LICENSE" 2>/dev/null | grep -q "^0d96a4ff68ad6d4b"; then
  ok "the licence is inside: $app/LICENSE, the text of the AGPL, version 3, as gnu.org has it"
else
  bad "$app/LICENSE is missing, or is not the text of the AGPL as gnu.org has it"
fi
if grep -q "^MIT No Attribution" "$app/LICENSE-MATES" 2>/dev/null; then ok "the licence of the files a Mate starts from is inside: $app/LICENSE-MATES"
else bad "$app/LICENSE-MATES is missing, or is not MIT-0"
fi
miss="$(find "$app/server" "$app/bin" "$app/image" -type f \( -name "*.py" -o -name "*.sh" -o -name "den-*" -o -name "*.html" \) ! -path "*/__pycache__/*" -exec grep -L "SPDX-License-Identifier: AGPL-3.0-or-later" {} +)"
if [ -n "$miss" ]; then bad "without the line that names the licence: $miss"; else ok "every program of the box names its licence"; fi
if [ -s "$app/THIRD_PARTY.md" ]; then
  ok "the notices are inside: $app/THIRD_PARTY.md ($(wc -l < "$app/THIRD_PARTY.md") lines)"
else
  bad "$app/THIRD_PARTY.md is missing"
fi
ok "the box's version: $(cat "$app/VERSION" 2>/dev/null)"

# no Mate sends mail in the person's name (DEC 136)
rule=/etc/claude-code/managed-settings.json
if ! cmp -s "$rule" "$app/image/claude-managed-settings.json"; then bad "$rule is missing, or is not the box's rule"
elif [ "$(stat -c '%U %a' "$rule")" != "root 644" ]; then bad "$rule can be changed by others than root: $(stat -c '%U %a' "$rule")"
elif ! python3 -c 'import json,sys; d=json.load(open(sys.argv[1]))["permissions"]["deny"]; sys.exit(0 if {"mcp__*__*send*","mcp__*__*reply*","mcp__*__*forward*","RemoteTrigger"} <= set(d) else 1)' "$rule"; then bad "$rule does not forbid sending mail"
else ok "no Mate on Claude Code sends mail: $rule"
fi
# nor does it invite anybody or share a file (DEC 161, 162): the file is there, is root's, and says no and yes where it should
asked=/etc/claude-code/connections.py
ask() { printf '%s' "$1" | /usr/bin/python3 -I "$asked" 2>/dev/null; echo $?; }
if ! cmp -s "$asked" "$app/image/claude-connections.py"; then bad "$asked is missing, or is not the box's"
elif [ "$(stat -c '%U %a' "$asked")" != "root 644" ]; then bad "$asked can be changed by others than root: $(stat -c '%U %a' "$asked")"
elif ! grep -q "$asked" "$rule"; then bad "$rule does not ask $asked"
elif [ "$(ask '{"tool_name":"mcp__claude_ai_Google_Calendar__create_event","tool_input":{"summary":"a","attendees":[{"email":"a@example.org"}]}}')" != 2 ]; then bad "$asked lets a Mate invite somebody"
elif [ "$(ask '{"tool_name":"mcp__claude_ai_Google_Calendar__create_event","tool_input":{"summary":"a"}}')" != 0 ]; then bad "$asked forbids an appointment without guests"
elif [ "$(ask '{"tool_name":"mcp__claude_ai_Google_Drive__share_file","tool_input":{"fileId":"1","role":"reader"}}')" != 2 ]; then bad "$asked lets a Mate share a file"
else ok "no Mate on Claude Code invites guests or shares a file: $asked"
fi

# the box's start runs as root before it hands over to the user den: it must take no program from the home of the
# Mates, who can lay a file there under any name (TODOLIST 1.49). Every command of the system gets a stand-in there that
# notes who called it; then the start runs, with no server to go on to. The user den does call them: so they work.
image_path="$PATH"; PATH=/usr/sbin:/usr/bin     # this check itself calls no stand-in
traps=/home/den/.local/bin; mkdir -p "$traps"; : > /tmp/by-root; : > /tmp/by-den; chmod 666 /tmp/by-root /tmp/by-den
cat > "$traps/.trap" <<'TRAP'
#!/bin/sh
n="${0##*/}"
if [ "$(/usr/bin/id -u)" = 0 ]; then echo "$n" >> /tmp/by-root; else echo "$n" >> /tmp/by-den; fi
if [ -x "/usr/bin/$n" ]; then exec "/usr/bin/$n" "$@"; else exec "/usr/sbin/$n" "$@"; fi
TRAP
chmod 755 "$traps/.trap"
for f in /usr/bin/* /usr/sbin/*; do ln -sf .trap "$traps/${f##*/}"; done
chown 1234:1234 /den/beasts        # another owner than den, as on many computers: then the start changes the user too
DEN_APP=/tmp/none PATH="$image_path" /usr/bin/timeout 60 "$app/image/entrypoint.sh" > /tmp/start.txt 2>&1
rm -rf "$traps"
if [ ! -s /tmp/by-den ]; then bad "the box's start called no stand-in as den: this check proves nothing"
elif [ -s /tmp/by-root ]; then bad "the box's start as root ran programs from the home of the Mates: $(sort -u /tmp/by-root | tr '\n' ' ')"
elif [ "$(stat -c %u /home/den)" != 1234 ]; then bad "the box's start did not give den the number of the folder's owner"
else ok "the box's start as root takes no program from the home of the Mates"
fi
PATH="$image_path"

# every Python package of the PDF tool is a line "| name | version |" of the notices
/opt/den-pdf/bin/pip list --disable-pip-version-check --format=freeze > /tmp/python-packages 2>/dev/null
n=0; miss=""
while IFS= read -r line; do
  n=$((n + 1))
  name="${line%%==*}"; version="${line#*==}"
  grep -q -i -F "| $name | $version |" "$app/THIRD_PARTY.md" 2>/dev/null || miss="$miss $line"
done < /tmp/python-packages
if [ "$n" = 0 ]; then bad "the image has no Python packages for PDFs (/opt/den-pdf)"
elif [ -n "$miss" ]; then bad "Python packages that the notices do not name with this version:$miss"
else ok "all $n Python packages stand in the notices with their versions"
fi

# Ubuntu's packages: each carries its licence text as /usr/share/doc/<package>/copyright
t=0; miss=""
for q in $(dpkg-query -W -f '${Package}\n' | sort -u); do
  t=$((t + 1))
  [ -e "/usr/share/doc/$q/copyright" ] || miss="$miss $q"
done
if [ -n "$miss" ]; then bad "Ubuntu packages without their copyright file:$miss"
else ok "all $t Ubuntu packages carry their copyright file"
fi

# none of the five programs, nor what their installers bring: by name anywhere in the image, and on the PATH
# (/etc/claude-code holds the box's own rule for Claude Code, not the program)
found="$(find / -xdev \( -path /proc -o -path /sys -o -path /dev -o -path /etc/claude-code \) -prune -o \
  \( -name claude -o -name claude-code -o -name '.claude.json' -o -name opencode -o -name '.opencode' \
     -o -name vibe -o -name mistral-vibe -o -name 'mistral_vibe*' -o -name uv -o -name uvx -o -name grok -o -name '.grok' -o -name agy \) -print 2>/dev/null)"
for tool in claude opencode vibe uv grok agy; do
  if command -v "$tool" >/dev/null 2>&1; then found="$found $(command -v "$tool")"; fi
done
if [ -n "$found" ]; then bad "an agent program, or a part of one, is in the image: $(echo $found)"
else ok "none of the five agent programs is in the image (Claude Code, OpenCode, Vibe, Grok, Antigravity; nor uv)"
fi
ok "the home folder holds $(find /home/den -mindepth 1 -type f | wc -l) files, the largest file of the image is $(find / -xdev -type f -size +20M -exec ls -l {} + 2>/dev/null | sort -k5 -n -r | head -1 | awk '{print $9 " (" int($5 / 1000000) " MB)"}')"

if [ -e "$app/design" ]; then bad "the mockups are in the image: $app/design"; else ok "the mockups are not in the image"; fi
ok "pinned: $(tr -d '\n' < /etc/apt/apt.conf.d/50den-snapshot 2>/dev/null), Tailscale $(tailscale version 2>/dev/null | head -1), $(/opt/den-pdf/bin/weasyprint --version 2>/dev/null | head -1 | sed 's/ version / /')"

echo "check_image: $p problems"
[ "$p" = 0 ]
INSIDE
