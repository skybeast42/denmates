#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Run the page exercise once and print its result line. Run from apps/den.
# usage: bash tests/page_run.sh <folder for the copies> <name> wide|narrow <arguments of tests/page_stub.py after the output file>
#   bash tests/page_run.sh /tmp/pages de wide Deutsch off 4
#   bash tests/page_run.sh /tmp/pages en wide English https 4 --look=c
#   bash tests/page_run.sh /tmp/pages fr narrow Français off 4 --width=390
#   bash tests/page_run.sh /tmp/pages it narrow Italiano off 4 --width=390
#   bash tests/page_run.sh /tmp/pages es narrow Español plain 13 --look=c --width=390
# "wide" runs in a window of 1280x900; "narrow" is for a run made with --width=390, which needs no window size.
# Required at the end of the line: ERRORS:[]
out="$1"; name="$2"; mode="$3"
shift 3
mkdir -p "$out"
python3 tests/page_stub.py server/static/index.html "$out/$name.html" "$@" >/dev/null || { echo "$name: the stub failed"; exit 1; }
size=""
if [ "$mode" = "wide" ]; then size="--window-size=1280,900"; fi
line="$(google-chrome --headless=new --disable-gpu --no-sandbox --hide-scrollbars $size --virtual-time-budget=60000 --dump-dom "file://$out/$name.html" 2>/dev/null | grep -o 'CHECKS:[0-9]* ERRORS:\[[^]]*\]' | cut -c1-900)"
echo "$name $*: ${line:-NO RESULT LINE}"
