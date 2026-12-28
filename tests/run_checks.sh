#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Run the checks that need neither Docker nor a box, one after the other, and print one line for each.
#   bash tests/run_checks.sh <scratch folder> [names]      from apps/den; without names: the usual ones
# Names: server persons mates open limit programs makers renew retire anew earlier pictures serve routine skills grapevine planner connections know upgrade keys markdown fonts; also: size installers, and with a browser: family_page picture_page aloud_page play_page serve_page earlier_page turned
# Required: every line says "exit 0" and "FAIL 0".
out="${1:?usage: bash tests/run_checks.sh <scratch folder> [names]}"; shift; 
# every check's folder in it is removed first, and some have the names of our own folders (server): never in apps/den
if [ -e "$out/VERSION" ] || [ -e "$out/pack.sh" ]; then echo "$out is Denmates' own folder, not a scratch folder" >&2; exit 2; fi
mkdir -p "$out"
list=("$@"); [ $# -gt 0 ] || list=(server persons mates open limit programs makers renew retire anew earlier pictures serve routine skills grapevine planner connections know upgrade keys markdown fonts)
for c in "${list[@]}"; do
  d="$out/$c"; rm -rf "$d"; mkdir -p "$d"; t0=$(date +%s)
  case $c in
    server|persons|mates|open|limit|programs|makers|renew|retire|anew|earlier|pictures|serve|routine|skills|grapevine|planner|family_page|picture_page|aloud_page|play_page|serve_page|earlier_page) python3 "tests/check_$c.py" "$PWD" "$d" > "$out/$c.txt" 2>&1 ;;
    connections) python3 tests/check_connections.py "$d" > "$out/$c.txt" 2>&1 ;;
    size) python3 tests/fresh_start_size.py "$PWD" "$d" > "$out/$c.txt" 2>&1 ;;
    know|upgrade|installers) bash "tests/check_$c.sh" "$d" > "$out/$c.txt" 2>&1 ;;
    turned) node tests/check_turned.js "$d" > "$out/$c.txt" 2>&1 ;;
    keys|markdown|fonts) node "tests/check_$c.js" server/static/index.html > "$out/$c.txt" 2>&1 ;;
    *) echo "no check $c"; continue ;;
  esac
  code=$?
  echo "$c: exit $code after $(( $(date +%s)-t0 )) s; ok $(grep -c '^ok' "$out/$c.txt") FAIL $(grep -c '^FAIL' "$out/$c.txt"); last: $(tail -1 "$out/$c.txt" | cut -c1-160)"
done
