#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# The installers and uninstallers, checked: every sentence they say exists in German, French, Italian, English and
# Spanish, they speak the language that was chosen, and they take the box's image in place of building it.
# Tried in a scratch folder: a pretend home, an unpacked folder from archives that pack.sh made there (with a
# pretend image file) and a stand-in "docker" first in PATH. Nothing in the repository, in the real home folder
# or in the real Docker is touched.
# usage: bash tests/check_installers.sh <scratch folder>      (from anywhere; the folder is made when missing)
#   DEN_BASH32=<a bash 3.2>   runs the two macOS files under that bash too (the one a Mac has)
# What it looks at:
#   1. the syntax of the four shell files (bash -n; shellcheck's remarks as notes when it is installed), and of
#      pack.sh, build-image.sh, tests/testbox_deploy.sh and tests/check_archive.sh
#   2. the text tables (inside each shell file, and install/texts-windows.txt): every key in en, de, fr and es,
#      once; the same {gaps} in the five; no "beast", no long dash; every key a file asks for exists, and every
#      text is asked for; nothing is said beside the tables; the helper lines are the same in the four shell
#      files; nothing in them that bash 3.2 lacks; a text with a quote, a % or a $ comes out as written;
#      the two .ps1 files give every text the gaps it has; the five names the installers write into .env
#      (Deutsch, Français, Italiano, English, Español) are the names the page knows, and the .ps1 files know one of the
#      five languages by the same spellings as the shell files
#   3. Windows: the .bat and .ps1 files plain ASCII, the texts valid UTF-8 in Latin-1 letters, each .bat's one
#      text in five blocks of the same length; pack.sh keeps the bytes (CRLF in the zip, for .bat and .ps1 only);
#      pack.sh --with-image makes the archives that carry their image, and tests/check_archive.sh finds each
#      archive right. The Windows files are read without their line ends, which a checkout may have as CRLF.
#   4. the Linux and macOS files run, in each language, also answered at a keyboard: every line they print is
#      a text of their table in that language with every gap filled, and what they write is right (.env, the
#      file that opens the page, the menu entry). The macOS files run with stand-ins for "defaults", "open"
#      and "sysctl". However one of the five languages is spelled (de, German, deutsch, an old .env), .env
#      ends with the page's name for it, as UTF-8; any other language stays as given.
#      A Mac without Docker Desktop, with stand-ins for "curl", "hdiutil", "spctl" and "sudo": on a yes the
#      file for the Mac's chip is asked for at Docker's server, opened, checked, installed by Docker's own
#      installer and closed, Docker Desktop is started, and the installer goes on when Docker answers; a
#      download that fails, a program that is not Docker's, a sudo that is refused, a Docker that never
#      answers, a no: said, Docker's page named, nothing left open and no temporary folder left.
#      An account at Docker: a run that starts Docker Desktop or tells the person to open it says right after
#      that, and once, that Docker Desktop's sign-in can be skipped and that Denmates needs no account at
#      Docker; a run that does neither never says it. Every run of the two installers is read for this.
#   5. the image, read from what the stand-in "docker" was asked to do: taken from Docker when it is there, else
#      from its file in the folder or in one of the two folders above (checked against its checksum), else by
#      its name; a damaged file, a full disk, no file and no fetch: said, and nothing changed; an ARM computer
#      with only the image for Intel and AMD (it is taken, and nothing is said of it); an update whose new
#      page answers (the images before go, .env keeps a person's own lines) and one whose page does not (the
#      version before runs again, with its .env and on its own port); the same version again changes
#      nothing, but for an icon that a run before did not make; a loaded image counts under its name,
#      whatever id this Docker gives it; nothing is built anywhere; the uninstallers remove every image of
#      the box and say what they leave, and where Docker does not answer, the box stays or the sign-ins
#      cannot be deleted, they say that and nothing else.
#   5a. keep what is there, or start anew: asked only where Mates are there and somebody sits at the keyboard; 1, Enter and
#      anything but 2 keep everything; 2 (and --new) puts the folder aside whole under today's date, then the volume goes; a
#      folder that cannot be renamed changes nothing. The Windows installer's lines for it are read, in their order.
#   5b. this version over the real old ones, 0.2.0-e33e8f2 and 0.3.1: their small archives from dist/ (or from the
#      folder DEN_OLD_ARCHIVES) and their own installers, then this version unpacked into the same folder; left out
#      with a line that says so when the archives are not there. What a person set and added stays; when the new
#      page does not answer, the program folder is the old one's again, file by file.
#   6. the wait for the page counts seconds, not tries (tried with the real "sleep", about ten seconds), and
#      so does the wait for a Docker Desktop that was just installed; the files that open the page wait for
#      the page too; what the Windows files and the macOS installer do where it cannot be tried here, read
#      from their lines (names that differ only in capitals among them; how the Windows installer fetches
#      Docker's installer, has Windows check it and starts it); no installer accepts Docker's terms for the
#      person; README.txt on the warnings of Windows and macOS and on Docker Desktop; the three installers
#      say of an account at Docker the same words, the Windows installer at its three places, and README.txt
#      and the download page (web/index.html) say them too, each language in its part. Its last notes name
#      the texts that no run printed.
# The Windows files are not run and not parsed here: that needs Windows.
# It needs bash, python3, awk, sed, iconv, tar, sha256sum and shasum; a few minutes.
# Required at the end of the output: "check_installers: <n> checks, 0 failed"
set -u
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
[ $# -eq 1 ] || { echo "usage: bash tests/check_installers.sh <scratch folder>"; exit 2; }
mkdir -p "$1" || exit 2
scratch="$(cd "$1" && pwd -P)"
repo="$(git -C "$here" rev-parse --show-toplevel 2>/dev/null || echo "$here")"
case "$scratch/" in
  "$repo"/*|"$HOME/DENMATES"/*|"$HOME/.local/share/den"/*)
    echo "the scratch folder must not lie in the repository, in ~/DENMATES or in ~/.local/share/den"; exit 2 ;;
esac
run="$(mktemp -d "$scratch/installers.XXXXXX")" || exit 2
echo "scratch: $run"
SHELLS="install-linux.sh uninstall-linux.sh install-macos.command uninstall-macos.command"
WINDOWS="install-windows.bat uninstall-windows.bat install/install-windows.ps1 install/uninstall-windows.ps1"
WTEXTS="install/texts-windows.txt"
problems="$run/problems"
# the Windows files as they are written, without the CR that a checkout puts at their line ends (.gitattributes)
win="$run/win"; mkdir -p "$win/install"
for f in $WINDOWS; do tr -d '\r' < "$here/$f" > "$win/$f"; done

n=0; failed=0
check() {   # check "<what must hold>" <command ...>
  local text="$1"; shift
  n=$((n + 1))
  if "$@" >/dev/null 2>&1; then echo "ok    $text"; else failed=$((failed + 1)); echo "FAIL  $text"; fi
}
none() {    # none "<what must hold>": it holds when the file $problems is empty; else its lines are shown
  n=$((n + 1))
  if [ ! -s "$problems" ]; then echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1"; sed 's/^/      | /' "$problems"; fi
}
holds() { eval "$1"; }                     # a condition written out, read in this shell
has()   { grep -q -F -- "$2" "$1"; }       # the file holds the text
line_is() { grep -q -x -F -- "$2" "$1"; }  # the file has exactly this line
table() {   # the text lines of a file: the table inside a shell file, or the whole Windows text file
  case "$1" in
    *.txt) cat "$1" ;;
    *) awk '/^DEN_TEXTS$/ { on = 0 } on { print } /<<.DEN_TEXTS.$/ { on = 1 }' "$1" ;;
  esac
}
code() {    # a shell or PowerShell file's lines outside its table, without comment lines
  awk '/^DEN_TEXTS$/ { on = 0; next } /<<.DEN_TEXTS.$/ { on = 1; next } !on && !/^[[:space:]]*#/ { print }' "$1"
}
text() {    # text <file> <key> <language>: that text as it is written
  table "$1" | LC_ALL=C awk -v k="$2|$3|" 'index($0, k) == 1 { print substr($0, length(k) + 1) }'
}
block() {   # block <file>: the lines on stdin must stand in the file one right after the other, in this order.
            # The file's comment lines do not count. What is not so goes to the file $problems.
  code "$1" > "$run/block.have"
  python3 -c 'import sys
have = open(sys.argv[1], "rb").read().split(b"\n")
want = sys.stdin.buffer.read().rstrip(b"\n").split(b"\n")
best = 0
for i in range(len(have)):
    n = 0
    while n < len(want) and i + n < len(have) and have[i + n] == want[n]:
        n += 1
    best = max(best, n)
if best < len(want):
    sys.stdout.buffer.write(b"line %d of %d is not there, or not right after the line before it: " % (best + 1, len(want)) + want[best] + b"\n")' "$run/block.have" > "$problems"
}
table_problems() {
  table "$1" | LC_ALL=C awk -F'|' '
    /^[[:space:]]*$/ || /^#/ { next }
    $0 !~ /^[a-z][a-z0-9_]*\|(en|de|fr|it|es)\|.*[^ ]$/ { print "not a text line (key|language|text): " $0; next }
    {
      key = $1; lang = $2; s = $0; sub(/^[^|]*\|[^|]*\|/, "", s)
      if ((key, lang) in seen) print "twice: " key " in " lang
      seen[key, lang] = 1; keys[key] = 1
      if (tolower(s) ~ /beast/) print "says beast: " key " in " lang
      if (s ~ /\342\200\224|\342\200\223/) print "a long dash: " key " in " lang
      while (match(s, /\{[a-z_]+\}/)) { g = substr(s, RSTART, RLENGTH); gap[key, lang, g] = 1; gaps[key SUBSEP g] = 1; s = substr(s, RSTART + RLENGTH) }
    }
    END {
      split("en de fr it es", L, " ")
      for (k in keys) for (i = 1; i <= 5; i++) if (!((k, L[i]) in seen)) print "the text " k " has no " L[i]
      for (kg in gaps) { split(kg, p, SUBSEP); for (i = 1; i <= 5; i++) if (((p[1], L[i]) in seen) && !((p[1], L[i], p[2]) in gap)) print "the text " p[1] " lacks the gap " p[2] " in " L[i] }
    }' | sort
}
defined() { table "$1" | LC_ALL=C awk -F'|' '/^[a-z][a-z0-9_]*\|/ { print $1 }' | sort -u; }
used_sh()  { code "$1" | grep -oE '(^|[ (;&|{])t [a-z][a-z0-9_]*' | sed 's/^.*t //' | sort -u; }
used_ps()  { for f in "$@"; do code "$f"; done | grep -oE '(^|[^A-Za-z0-9_$])T "[a-z0-9_]+"' | sed -e 's/^.*T "//' -e 's/"$//' | sort -u; }
helper() {  # the lines of a shell file between the two marks, without the table
  awk '/^# ---- what this file says/ { on = 1 }
       on && /^DEN_TEXTS$/ { tab = 0 }
       on && !tab { print }
       on && /<<.DEN_TEXTS.$/ { tab = 1 }
       /^# ---- end of what this file says/ { on = 0 }' "$1"
}
cat > "$run/sentences.py" <<'SENTENCES'
"""The lines of a file (on stdin) where a command that speaks to the person is given a sentence of its own:
a quoted text with two words in a row, once what the shell puts in ($name, ${...}, $(...)) is taken out.
A "$(command ... "$name")" is read as the shell reads it: the text ends where the inner quote begins.
sentences.py sh|ps"""
import re, sys

if sys.argv[1] == "sh":
    speaks = re.compile(r"(?:^|;|&&|\|\||\||\bthen|\belse|\bdo|\{|\(|!)\s*(?:echo|printf|read|say|ask|bye|item|zenity)(?![A-Za-z_-])")
else:
    speaks = re.compile(r"(?:Write-Host|Read-Host)(?![A-Za-z_-])")
quoted = re.compile(r'"((?:[^"\\]|\\.)*)"' + r"|'([^']*)'")
put_in = re.compile(r"\$\([^()]*\)|\$\([^()]*$|\$\{[^}]*\}|\$[A-Za-z_][A-Za-z0-9_]*|\$[0-9*@#?]")
two_words = re.compile(r"[A-Za-z]{3,} [A-Za-z]{2,}")
for i, line in enumerate(sys.stdin, 1):
    if not speaks.search(line):
        continue
    for a, b in quoted.findall(line):
        s = a or b
        if s.startswith("    "):      # a line to type, the same in every language
            continue
        if two_words.search(put_in.sub("", s)):
            print("%d: %s" % (i, line.rstrip()))
            break
SENTENCES
cat > "$run/gaps.py" <<'GAPS'
"""The gaps a PowerShell file fills, against the gaps its texts have: gaps.py <text file> <.ps1 file>
T "key" @{name = ...} must name the gaps of the text "key", no more and no fewer."""
import re, sys

texts = {}
for row in open(sys.argv[1], encoding="utf-8"):
    part = row.rstrip("\n").split("|", 2)
    if len(part) == 3 and part[1] == "en" and not row.startswith("#"):
        texts[part[0]] = set(re.findall(r"\{([a-z_]+)\}", part[2]))
for i, line in enumerate(open(sys.argv[2], encoding="ascii"), 1):
    if line.lstrip().startswith("#"):
        continue
    for key, given in re.findall(r'(?<![A-Za-z0-9_$])T "([a-z0-9_]+)"(?: @\{([^}]*)\})?', line):
        names = set(re.findall(r"([A-Za-z_]+) *=", given))
        if key in texts and names != texts[key]:
            print("%d: T \"%s\" is given %s, the text has %s" % (i, key, sorted(names) or "no gap", sorted(texts[key]) or "no gap"))
GAPS
# what bash 3.2 does not have
OLD='declare -[A-Za-z]*[Aglun]|local -[A-Za-z]*[An]|typeset -A'
OLD="$OLD"'|\$\{[A-Za-z_][A-Za-z0-9_]*(\[[^]]*\])?[,^]|\$\{[A-Za-z_][A-Za-z0-9_]*@[A-Za-z]\}|\$\{[A-Za-z_][A-Za-z0-9_]*:[0-9 ]+: *-'
OLD="$OLD"'|(^|[^A-Za-z_])(mapfile|readarray|coproc)([^A-Za-z_]|$)|&>>|\|&|;;&|;&|\[\[ -v |(^|[ ;])test -v |%\([^)]*\)T'
OLD="$OLD"'|read( -[A-Za-z]+)* -[A-Za-z]*[iN]|read( -[A-Za-z]+)* -t *[0-9]*\.[0-9]|wait -n|shopt -s (globstar|lastpipe)'
OLD="$OLD"'|exec \{[A-Za-z_]+\}|EPOCHSECONDS|EPOCHREALTIME|SRANDOM|BASHPID|BASH_ARGV0|\$.[^.]*\\[uU][0-9A-Fa-f]{4}'

echo "== 1. syntax"
for f in $SHELLS; do
  check "$f: bash -n" bash -n "$here/$f"
  if [ -n "${DEN_BASH32:-}" ]; then check "$f: bash 3.2 -n" "$DEN_BASH32" -n "$here/$f"; fi
done
for f in pack.sh build-image.sh tests/testbox_deploy.sh tests/check_archive.sh; do check "$f: bash -n" bash -n "$here/$f"; done
if command -v shellcheck >/dev/null 2>&1; then
  for f in $SHELLS; do shellcheck -S warning "$here/$f" 2>&1 | sed "s|^|note  shellcheck $f: |"; done
else
  echo "note  shellcheck is not installed: not run"
fi
if [ -n "${DEN_BASH32:-}" ]; then echo "note  bash 3.2: $("$DEN_BASH32" --version | head -1)"; else echo "note  DEN_BASH32 is not set: nothing runs under bash 3.2"; fi

echo "== 2. the texts"
for f in $SHELLS $WTEXTS; do
  table_problems "$here/$f" > "$problems"
  none "$f: every text in de, fr, it, en and es, once, with the same gaps, no beast, no long dash ($(defined "$here/$f" | wc -l) texts)"
done
for f in $SHELLS; do
  { comm -23 <(used_sh "$here/$f") <(defined "$here/$f") | sed 's/^/asked for, not in the table: /'
    comm -13 <(used_sh "$here/$f") <(defined "$here/$f") | sed 's/^/in the table, never asked for: /'; } > "$problems"
  none "$f: the texts it asks for and the texts of its table are the same"
  code "$here/$f" | python3 "$run/sentences.py" sh > "$problems"
  none "$f: no sentence beside the table"
  helper "$here/$f" > "$run/helper.$f"
  check "$f: the helper lines are those of install-linux.sh" holds '[ -s "$run/helper.$f" ] && cmp -s "$run/helper.$f" "$run/helper.install-linux.sh"'
  code "$here/$f" | grep -nE "$OLD" > "$problems"
  none "$f: nothing that bash 3.2 lacks"
done
# a text with a quote, a percent sign, a dollar sign: printed as written, and read back as written from a file
# the installer wrote (the files that open the page are written that way)
cat > "$run/probe.line" <<'PROBE'
probe|en|It's 100% "so" for $HOME, `id` and \n | {a} & {b}
PROBE
cat > "$run/probe.want" <<'PROBE'
It's 100% "so" for $HOME, `id` and \n | A&B & $1 %s
It's 100% "so" for $HOME, `id` and \n | A&B & $1 %s
PROBE
{ helper "$here/install-linux.sh" | sed "/<<.DEN_TEXTS.\$/r $run/probe.line"
  cat <<'PROBE'
t probe a 'A&B' b '$1 %s'
printf 'echo %s\n' "$(printf '%q' "$(t probe a 'A&B' b '$1 %s')")" > "$1"
"$BASH" "$1"
PROBE
} > "$run/probe.sh"
for sh in bash ${DEN_BASH32:-}; do
  "$sh" "$run/probe.sh" "$run/probe.written" > "$run/probe.got" 2>&1
  check "$("$sh" -c 'echo "bash ${BASH_VERSINFO[0]}.${BASH_VERSINFO[1]}"'): a text with a quote, %, \$ and a backslash comes out as written, also through a written file" cmp -s "$run/probe.got" "$run/probe.want"
done
{ comm -23 <(used_ps "$win/install/install-windows.ps1" "$win/install/uninstall-windows.ps1") <(defined "$here/$WTEXTS") | sed 's/^/asked for, not in the file: /'
  comm -13 <(used_ps "$win/install/install-windows.ps1" "$win/install/uninstall-windows.ps1") <(defined "$here/$WTEXTS") | sed 's/^/in the file, never asked for: /'; } > "$problems"
none "the two .ps1 files: the texts they ask for and the texts of $WTEXTS are the same"
for f in install/install-windows.ps1 install/uninstall-windows.ps1; do
  code "$win/$f" | python3 "$run/sentences.py" ps > "$problems"
  none "$f: no sentence beside the text file"
  python3 "$run/gaps.py" "$here/$WTEXTS" "$win/$f" > "$problems"
  none "$f: every text is given the gaps it has"
  for l in de fr it en es; do grep -cE "^ +$l = \"" "$win/$f"; done | tr '\n' ' ' > "$run/count"
  check "$f: the one sentence for a missing text file in the five languages" holds '[ "$(cat "$run/count")" = "1 1 1 1 1 " ]'
done
# the language's name in .env: the page shows German only for "Deutsch", and so on. What the installers write
# for one of the five is the page's own name; the .ps1 files know the five by the same spellings as the shell files
page="$here/server/static/index.html"
for pair in de:Deutsch fr:Français it:Italiano en:English es:Español; do
  c="${pair%%:*}"; name="${pair#*:}"
  check "the page knows $c as $name" grep -q -E "\\[\"$name\", *\"$c\"\\]" "$page"
  for f in install-linux.sh install-macos.command; do check "$f writes $name for $c" grep -q -F " $c) echo $name ;;" "$here/$f"; done
done
ps="$win/install/install-windows.ps1"
check "install-windows.ps1 writes the same five names (the two special letters by their numbers: E7 is c with cedilla, F1 is n with tilde)" holds \
  'has "$ps" "\$Fr = \"Fran\" + [char]0xE7 + \"ais\"; \$Es = \"Espa\" + [char]0xF1 + \"ol\"" && has "$ps" "if (\$c -eq \"de\") { return \"Deutsch\" }" && has "$ps" "if (\$c -eq \"en\") { return \"English\" }" && has "$ps" "if (\$c -eq \"fr\") { return \$Fr }" && has "$ps" "if (\$c -eq \"it\") { return \"Italiano\" }" && has "$ps" "if (\$c -eq \"es\") { return \$Es }"'
check "install-windows.ps1 puts the name right before it writes .env, and writes .env as UTF-8 without a byte order mark" holds \
  '[ "$(grep -n -F "\$Language = LangName \$Language" "$ps" | cut -d: -f1)" -lt "$(grep -n -F "WriteAllText(\$EnvFile, " "$ps" | cut -d: -f1)" ] && grep -F "WriteAllText(\$EnvFile, " "$ps" | grep -q -F ", \$Utf8)" && has "$ps" "\$EnvFile  = Join-Path \$AppDir \".env\"" && has "$ps" "\$Utf8   = New-Object System.Text.UTF8Encoding \$false"'
sed -n 's/^    \(.*\)) echo \([a-z][a-z]\) ;;$/\2 \1/p' "$here/install-linux.sh" > "$run/names.sh"
for f in install/install-windows.ps1 install/uninstall-windows.ps1; do
  sed -n "s/^    if (\$n -match '^(\(.*\))\$') { return \"\([a-z][a-z]\)\" }\$/\2 \1/p" "$win/$f" | sed 's/\.\*/*/g' > "$run/names.ps"
  check "$f knows the five languages by the same spellings as the shell files" holds '[ "$(wc -l < "$run/names.sh")" = 5 ] && cmp -s "$run/names.sh" "$run/names.ps"'
done

anew="$(grep -n -F '$Anew = [bool]$New' "$ps" | cut -d: -f1)"
line_of() { grep -n -F -- "$1" "$ps" | head -1 | cut -d: -f1; }
check "install-windows.ps1 asks keep or anew as the shell files do: only without -Yes and where the folder holds something; only 2 starts anew" holds \
  '[ -n "$anew" ] && has "$ps" "if ((-not \$Anew) -and (-not \$Yes) -and (@(Get-ChildItem -LiteralPath \$have -Force -ErrorAction SilentlyContinue).Count -gt 0)) {" && has "$ps" "if (\"\$a\".Trim() -eq \"2\") { \$Anew = \$true }"'
check "install-windows.ps1 starts anew in the same order: the box stops, the folder is renamed, then the box and its volume go, then the new start" holds \
  '[ "$(line_of "docker stop den-box >nul")" -lt "$(line_of "Rename-Item -LiteralPath \$whole")" ] && [ "$(line_of "Rename-Item -LiteralPath \$whole")" -lt "$(line_of "docker rm -f den-box")" ] && [ "$(line_of "docker rm -f den-box")" -lt "$(line_of "docker volume rm den-box-home")" ] && [ "$(line_of "docker volume rm den-box-home")" -lt "$(line_of "docker compose -p den-box up -d")" ]'

echo "== 3. Windows: the bytes"
for f in $WINDOWS; do
  check "$f: plain ASCII, no byte order mark" holds '[ "$(LC_ALL=C tr -d "\000-\177" < "$here/$f" | wc -c)" = 0 ]'
done
check "$WTEXTS: valid UTF-8" iconv -f UTF-8 -t UTF-8 "$here/$WTEXTS"
check "$WTEXTS: only Latin-1 letters (every console font has them)" iconv -f UTF-8 -t ISO-8859-1 "$here/$WTEXTS"
check "$WTEXTS: no byte order mark, no carriage return" holds '[ "$(head -c 3 "$here/$WTEXTS" | od -An -tx1 | tr -d " ")" != efbbbf ] && ! grep -q "$(printf "\r")" "$here/$WTEXTS"'
for f in install-windows.bat uninstall-windows.bat; do
  awk '/^:say_(en|de|fr|it|es)$/ { cur = substr($0, 6); has[cur] = 1; next }
       /^goto :eof$/ { cur = ""; next }
       /^echo +[^ ]/ { if (cur == "") print "a sentence outside the five blocks: " $0; else cnt[cur]++
                       if ($0 ~ /[%&|<>^!]/) print "a sign that cmd does not print as written: " $0 }
       END { split("en de fr it es", L, " ")
             for (i = 1; i <= 5; i++) if (!cnt[L[i]]) print "no sentence in the block say_" L[i]; else if (cnt[L[i]] != cnt["en"]) print "the block say_" L[i] " has " cnt[L[i]] " lines, say_en has " cnt["en"] }' "$win/$f" > "$problems"
  none "$f: its one text in five blocks of the same length, no other sentence, no sign cmd reads as its own"
done
# pack.sh in a scratch copy of this folder, with a pretend image: a small file that the stand-in "docker" below
# knows how to "load", named in dist/den-box-<version>.image as build-image.sh would name a real one
packed="$run/packed"; mkdir -p "$packed"
( cd "$here" && tar -cf - --exclude=./dist --exclude=__pycache__ . ) | ( cd "$packed" && tar -xf - )
v="$(tr -d '[:space:]' < "$here/VERSION")"
d_amd="sha256:$(printf '%064d' 1)"; i_amd="sha256:$(printf '%064d' 2)"   # the image's two ids, as IMAGE names them
d_arm="sha256:$(printf '%064d' 3)"; i_arm="sha256:$(printf '%064d' 4)"
file="den-box-$v-linux-amd64.tar.gz"; armfile="den-box-$v-linux-arm64.tar.gz"
image_lines() {   # image_lines <AMD64|ARM64> <file> <digest> <id>: the lines of the name file for one kind of computer
  printf 'DEN_IMAGE_%s_FILE=%s\nDEN_IMAGE_%s_BYTES=%s\nDEN_IMAGE_%s_SHA256=%s\nDEN_IMAGE_%s_DIGEST=%s\nDEN_IMAGE_%s_ID=%s\n' \
    "$1" "${2##*/}" "$1" "$(wc -c < "$2" | tr -d ' ')" "$1" "$(sha256sum "$2" | cut -d' ' -f1)" "$1" "$3" "$1" "$4"
}
mkdir -p "$packed/dist"
echo "den-standin-image den-box:$v $d_amd $i_amd" > "$packed/dist/$file"
{ echo "# a pretend image for tests/check_installers.sh"; echo "DEN_IMAGE=den-box:$v"; image_lines AMD64 "$packed/dist/$file" "$d_amd" "$i_amd"; echo "# not built"; } > "$packed/dist/den-box-$v.image"
if ( cd "$packed" && bash pack.sh --with-image ) > "$run/pack.out" 2>&1; then
  mkdir -p "$run/zip" "$run/tar" "$run/unpacked/with-image" "$run/zipimage"
  python3 -m zipfile -e "$packed/dist/den-$v.zip" "$run/zip" >/dev/null 2>&1
  tar -xzf "$packed/dist/den-$v.tar.gz" -C "$run/tar"
  tar -xzf "$packed/dist/den-$v-linux-amd64.tar.gz" -C "$run/unpacked/with-image"
  python3 -m zipfile -e "$packed/dist/den-$v-windows-amd64.zip" "$run/zipimage" >/dev/null 2>&1
  check "the zip: $WTEXTS byte for byte" cmp -s "$run/zip/den/$WTEXTS" "$here/$WTEXTS"
  for f in $WINDOWS; do
    check "the zip: $f is the file with CRLF at every line end, still ASCII" holds \
      'tr -d "\r" < "$run/zip/den/$f" | cmp -s - "$win/$f" && [ "$(grep -c "$(printf "\r")\$" "$run/zip/den/$f")" = "$(wc -l < "$win/$f")" ] && [ "$(LC_ALL=C tr -d "\000-\177" < "$run/zip/den/$f" | wc -c)" = 0 ]'
  done
  for f in $SHELLS $WTEXTS; do check "the tar.gz: $f byte for byte" cmp -s "$run/tar/den/$f" "$here/$f"; done
  for f in $SHELLS; do check "the tar.gz: $f may be run" test -x "$run/tar/den/$f"; done
  check "pack.sh --with-image: the archive for Linux carries the image's file, byte for byte" cmp -s "$run/unpacked/with-image/den/$file" "$packed/dist/$file"
  check "pack.sh --with-image: the archive for macOS holds the same as the one for Linux" cmp -s "$packed/dist/den-$v-macos-amd64.tar.gz" "$packed/dist/den-$v-linux-amd64.tar.gz"
  check "pack.sh --with-image: the zip for Windows carries the image's file, byte for byte, and its scripts with CRLF" holds \
    'cmp -s "$run/zipimage/den/$file" "$packed/dist/$file" && cmp -s "$run/zipimage/den/install-windows.bat" "$run/zip/den/install-windows.bat" && cmp -s "$run/zipimage/den/IMAGE" "$packed/dist/den-box-$v.image"'
  check "pack.sh --with-image: no archive for ARM computers when this version has no image for them" holds '! ls "$packed/dist" | grep -q arm64'
  check "pack.sh without the option makes the two small archives only" holds \
    'rm -f "${packed:?}"/dist/den-"${v:?}"*.zip "${packed:?}"/dist/den-"${v:?}"*.tar.gz && ( cd "$packed" && bash pack.sh ) >/dev/null 2>&1 && [ "$(ls "$packed/dist" | grep -c -E "^den-$v")" = 2 ] && ( cd "$packed" && bash pack.sh --with-image ) >/dev/null 2>&1'
  echo x >> "$packed/dist/$file"
  check "pack.sh --with-image refuses an image file that is not the one the name file names" holds '! ( cd "$packed" && bash pack.sh --with-image ) > "$run/pack.refused" 2>&1 && grep -q "checksum differs" "$run/pack.refused"'
  echo "den-standin-image den-box:$v $d_amd $i_amd" > "$packed/dist/$file"
  for a in "den-$v.tar.gz" "den-$v.zip" "den-$v-linux-amd64.tar.gz" "den-$v-macos-amd64.tar.gz" "den-$v-windows-amd64.zip"; do
    n=$((n + 1))
    if bash "$here/tests/check_archive.sh" "$packed/dist/$a" > "$run/archive.out" 2>&1; then echo "ok    tests/check_archive.sh $a: $(tail -n 1 "$run/archive.out")"
    else failed=$((failed + 1)); echo "FAIL  tests/check_archive.sh $a"; grep -v '^ok' "$run/archive.out" | sed 's/^/      | /'; fi
  done
else
  n=$((n + 1)); failed=$((failed + 1)); echo "FAIL  pack.sh --with-image in a scratch copy"; sed 's/^/      | /' "$run/pack.out"
  echo "check_installers: $n checks, $failed failed (stopped: without the packed folder no installer can be tried)"
  exit 1
fi

echo "== 4. the files run"
py="$(command -v python3)"; realsleep="$(command -v sleep)"
tools="$run/tools"; mactools="$run/mactools"; standin="$run/standin"; nodocker="$run/nodocker"; apt="$run/apt"
installs="$run/installs"; nomv="$run/nomv"; nozone="$run/nozone"; counted="$run/counted"; getdocker="$run/getdocker"
tmpd="$run/tmp"   # the temporary folder of every run: what an installer leaves there is seen
mkdir -p "$tools" "$mactools" "$standin" "$nodocker" "$apt" "$installs" "$nomv" "$nozone" "$counted" "$getdocker" "$tmpd"
for c in bash sh sed cat cp rm mkdir chmod head seq dirname readlink grep mv ls tr env cut sort uname mktemp rmdir date; do
  ln -s "$(command -v "$c")" "$tools/$c"; ln -s "$(command -v "$c")" "$mactools/$c"
done
# a file's checksum: sha256sum on Linux; a Mac has shasum only
ln -s "$(command -v sha256sum)" "$tools/sha256sum"
if command -v shasum >/dev/null 2>&1; then ln -s "$(command -v shasum)" "$mactools/shasum"
else ln -s "$(command -v sha256sum)" "$mactools/sha256sum"; echo "note  shasum is not on this computer: the macOS files take the checksum with sha256sum here"; fi
printf '#!/bin/sh\nexit 0\n' > "$tools/sleep"; cp "$tools/sleep" "$mactools/sleep"     # nobody waits here
printf '#!/bin/sh\necho "$1" >> "$STANDIN_STATE/slept"\nexit 0\n' > "$counted/sleep"   # nor here, but each wait is counted
cat > "$standin/docker" <<'STANDIN'
#!/bin/bash
# A stand-in for docker. It starts no container and holds no image: it plays the answers the installers ask
# for from a few files in $STANDIN_STATE, and for "up" it listens on the port the installer chose, so that the
# page "answers" over HTTP.
#   images   one line per image it "holds": <name:tag> <id>
#   box      the image the container den-box was made from; not there when there is no container
#   volume   there when the volume den-box-home is
# An image file it can "load" is one line: den-standin-image <name:tag> <digest> <id>
# STANDIN_MODE: ok, stopped, denied, later (runs at the fourth question), nocompose, nostart (the start fails),
#   silent (no page), stuck, loadfull (docker load: the disk is full), loadfail, pullok (docker pull works),
#   loadlost (docker load says that it worked and leaves no image under the name), keepvolume (the volume
#   den-box-home cannot be removed)
# STANDIN_ARCH: the computer's kind as "docker info" names it (x86_64, aarch64); "none" = it says nothing
# STANDIN_STORE=old: a loaded image shows its ID, as in a Docker that keeps its images the older way
# STANDIN_STORE=other: a loaded image shows an id that the file IMAGE does not name, as another Docker may
# STANDIN_MUTE: the image of a version that does not start: its box opens the port and answers nothing
# STANDIN_PULL: the id of the image that "docker pull" brings in the mode pullok
# STANDIN_NOINSPECT=1: "docker image inspect" describes no image (as for one of another kind of computer, should
#   a Docker do so); "docker image ls" still lists it
state="$STANDIN_STATE"; mode="${STANDIN_MODE:-ok}"
asked="$*"; last="${asked##* }"   # what it is asked, and the last word of it: mostly an image's name
echo "docker $asked" >> "$state/calls"
echo "docker $asked" >> "$STANDIN_ALL"
image_id() {    # image_id <name>: the id of the image under that name; fails when there is none
  local n i
  [ -f "$state/images" ] || return 1
  while read -r n i; do if [ "$n" = "$1" ]; then echo "$i"; return 0; fi; done < "$state/images"
  return 1
}
image_drop() {  # image_drop <name>: the image under that name goes; fails when there was none
  local n i found=1
  [ -f "$state/images" ] || return 1
  : > "$state/images.new"
  while read -r n i; do if [ "$n" = "$1" ]; then found=0; else echo "$n $i" >> "$state/images.new"; fi; done < "$state/images"
  mv "$state/images.new" "$state/images"
  return "$found"
}
image_put() { image_drop "$1"; echo "$1 $2" >> "$state/images"; }
listens() { (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null; }
stop_box() {    # what listens for the box stops, and its port is free again
  local p i=0 port
  if [ -f "$state/pids" ]; then while read -r p; do kill "$p" 2>/dev/null; done < "$state/pids"; rm -f "$state/pids"; fi
  port="$(cat "$state/port" 2>/dev/null)"
  if [ -n "$port" ]; then while [ "$i" -lt 100 ] && listens "$port"; do "$STANDIN_SLEEP" 0.05; i=$((i + 1)); done; fi
}
case "$asked" in
  info)
    case "$mode" in
      stopped) echo "Cannot connect to the Docker daemon. Is the docker daemon running?" >&2; exit 1 ;;
      denied)  echo "permission denied while trying to connect to the Docker daemon socket" >&2; exit 1 ;;
      later)   i="$(cat "$state/asked" 2>/dev/null)"; i=$((${i:-0} + 1)); echo "$i" > "$state/asked"; [ "$i" -gt 3 ] || exit 1 ;;
    esac ;;
  "info --format {{.Architecture}}") [ "${STANDIN_ARCH:-}" = none ] || echo "${STANDIN_ARCH:-x86_64}" ;;
  "compose version") [ "$mode" = nocompose ] && exit 1 ;;
  "version --format"*) echo "27.0.0" ;;
  "port den-box 7300") exit 1 ;;
  "image inspect --format {{.Id}} "*) [ -z "${STANDIN_NOINSPECT:-}" ] && image_id "$last" || { echo; exit 1; } ;;
  "image ls --no-trunc --format {{.ID}} "*) image_id "$last" || true ;;
  "image ls --format {{.Repository}}:{{.Tag}} "*)
    if [ -f "$state/images" ]; then while read -r n i; do if [ "${n%:*}" = "$last" ]; then echo "$n"; fi; done < "$state/images"; fi ;;
  "image rm "*) image_drop "$last" || exit 1 ;;
  "load -i "*)
    case "$mode" in
      loadfull) echo "[stand-in] write /var/lib/docker/tmp/layer.tar: no space left on device"; exit 1 ;;
      loadfail) echo "[stand-in] the file cannot be read as an image"; exit 1 ;;
    esac
    read -r mark name digest id < "${asked#load -i }" || true
    if [ "$mark" != den-standin-image ]; then echo "[stand-in] not an image file"; exit 1; fi
    if [ "$mode" = loadlost ]; then echo "[stand-in] Loaded image: elsewhere:1"; exit 0; fi
    case "${STANDIN_STORE:-}" in
      old)   image_put "$name" "$id" ;;
      other) image_put "$name" "sha256:elsewhere" ;;
      *)     image_put "$name" "$digest" ;;
    esac
    echo "[stand-in] Loaded image: $name" ;;
  "pull "*)
    if [ "$mode" != pullok ]; then echo "[stand-in] pull access denied for $last"; exit 1; fi
    image_put "$last" "$STANDIN_PULL"
    echo "[stand-in] pulled $last" ;;
  "inspect --format {{.Config.Image}} den-box") [ -f "$state/box" ] || exit 1; cat "$state/box" ;;
  "inspect --format {{.State.Running}} {{.Config.Image}} den-box") [ -f "$state/box" ] || exit 1; echo "true $(cat "$state/box")" ;;
  "logs --tail 100 den-box") echo "[stand-in] the last lines of the box" ;;
  "compose -p den-box up -d"|"compose -p den-box up -d --no-build")
    if [ "$mode" = nostart ]; then echo "[stand-in] the start fails"; exit 1; fi
    # the image that compose.yml names must be in "Docker": nothing is built and nothing is fetched at the start
    image="$(sed -n 's/^ *image: *//p' compose.yml | head -1)"
    if ! image_id "$image" >/dev/null; then echo "[stand-in] no such image: $image"; exit 1; fi
    echo "[stand-in] compose up"
    : > "$state/volume"
    port="$(sed -n 's/^DEN_PORT=//p' .env)"
    if [ "$(cat "$state/box" 2>/dev/null)" != "$image" ] || ! listens "$port"; then
      stop_box
      echo "$image" > "$state/box"; echo "$port" > "$state/port"
      [ "$mode" = silent ] && exit 0
      mkdir -p "$state/www"
      if [ "$image" = "${STANDIN_MUTE:-}" ]; then
        "$STANDIN_PY" -c 'import socket, sys
s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1", int(sys.argv[1]))); s.listen(64)
while True:
    c, _ = s.accept(); c.close()' "$port" >/dev/null 2>&1 &
      else
        "$STANDIN_PY" -m http.server "$port" --bind 127.0.0.1 --directory "$state/www" >/dev/null 2>&1 &
      fi
      echo $! >> "$state/pids"
      i=0; while [ "$i" -lt 100 ] && ! listens "$port"; do "$STANDIN_SLEEP" 0.1; i=$((i + 1)); done
    fi ;;
  "compose -p den-box down")
    echo "[stand-in] compose down"
    stop_box; rm -f "$state/box" ;;
  "rm -f den-box"|"stop den-box") stop_box; [ "$1" = stop ] || rm -f "$state/box" ;;
  "volume rm den-box-home") [ "$mode" != keepvolume ] || exit 1; [ -e "$state/volume" ] || exit 1; rm -f "$state/volume"; echo den-box-home ;;
  "volume inspect den-box-home") [ -e "$state/volume" ] || exit 1 ;;
  "container inspect den-box") [ "$mode" = stuck ] || exit 1 ;;
esac
exit 0
STANDIN
cat > "$standin/id" <<'STANDIN'
#!/bin/bash
# "id": the tester, in the groups $STANDIN_GROUPS
case "$1" in -nG) echo "tester ${STANDIN_GROUPS:-}" ;; *) echo tester ;; esac
STANDIN
cat > "$standin/defaults" <<'STANDIN'
#!/bin/bash
# a Mac's "defaults read -g AppleLanguages": the first language is $STANDIN_APPLE
[ -n "${STANDIN_APPLE:-}" ] || exit 1
printf '(\n    "%s",\n    "en-US"\n)\n' "$STANDIN_APPLE"
STANDIN
cat > "$standin/sysctl" <<'STANDIN'
#!/bin/bash
echo "${STANDIN_CHIP:-1}"
STANDIN
cat > "$standin/open" <<'STANDIN'
#!/bin/bash
# a Mac's "open". STANDIN_OPEN: nopage = it opens no page; noapp = it finds no program to start; fail = neither
echo "open $*" >> "$STANDIN_STATE/calls"
case "${STANDIN_OPEN:-}:$1" in fail:*|noapp:-a|nopage:http*) exit 1 ;; esac
exit 0
STANDIN
cat > "$standin/xdg-user-dir" <<'STANDIN'
#!/bin/bash
echo "$HOME/Desktop"
STANDIN
cat > "$standin/zenity" <<'STANDIN'
#!/bin/bash
# the language window: what it was asked is kept, and it answers $STANDIN_PICK
printf '%s\n' "$@" > "$STANDIN_STATE/zenity"
echo "${STANDIN_PICK:-}"
STANDIN
# A Mac without Docker Desktop, where it can be fetched: no "docker" until the stand-in "sudo" has "run" Docker's
# own installer. Each of the four notes what it was asked in the file "calls", as the stand-in docker does.
# STANDIN_GET says what goes wrong: nonet (the download breaks off), noattach (the file cannot be opened),
# rejected (signed by Docker, and macOS does not accept it), notdocker (accepted, signed by another maker),
# nosudo (this user may not use sudo), installfails (Docker's installer ends with an error); empty: nothing
# goes wrong.
cat > "$getdocker/curl" <<'STANDIN'
#!/bin/bash
# a Mac's "curl": it "fetches" a pretend file to where -o says; a download that breaks off leaves a part of it
echo "curl $*" >> "$STANDIN_STATE/calls"
to=""
while [ $# -gt 0 ]; do case "$1" in -o) to="$2"; shift ;; esac; shift; done
[ -n "$to" ] || exit 2
if [ "${STANDIN_GET:-}" = nonet ]; then echo "a part" > "$to"; exit 18; fi
echo "den-standin-dmg" > "$to"
STANDIN
cat > "$getdocker/hdiutil" <<'STANDIN'
#!/bin/bash
# a Mac's "hdiutil". "attach" puts a pretend Docker.app at the mount point and notes the point in the file
# "attached"; "detach" takes both away again. Like the real one it prints a line about the disk, which the
# installer must not show.
echo "hdiutil $*" >> "$STANDIN_STATE/calls"
verb="$1"; shift
case "$verb" in
  attach)
    [ "${STANDIN_GET:-}" != noattach ] || exit 1
    file=""; point=""
    while [ $# -gt 0 ]; do case "$1" in -mountpoint) point="$2"; shift ;; *) file="$1" ;; esac; shift; done
    [ "$(cat "$file" 2>/dev/null)" = den-standin-dmg ] && [ -d "$point" ] || exit 1
    mkdir -p "$point/Docker.app/Contents/MacOS" && echo x > "$point/Docker.app/Contents/MacOS/install"
    echo "$point" >> "$STANDIN_STATE/attached"
    echo "/dev/disk9s1 Apple_HFS $point" ;;
  detach)
    grep -q -x -F -- "$1" "$STANDIN_STATE/attached" 2>/dev/null || exit 1
    grep -v -x -F -- "$1" "$STANDIN_STATE/attached" > "$STANDIN_STATE/attached.new"
    mv "$STANDIN_STATE/attached.new" "$STANDIN_STATE/attached"
    rm -rf "${1:?}/Docker.app" ;;
esac
exit 0
STANDIN
cat > "$getdocker/spctl" <<'STANDIN'
#!/bin/bash
# a Mac's "spctl", asked whether a program is accepted and who signed it. It answers on the error output, as
# the real one does.
echo "spctl $*" >> "$STANDIN_STATE/calls"
for app in "$@"; do :; done
[ -f "$app/Contents/MacOS/install" ] || { echo "$app: No such file or directory" >&2; exit 1; }
case "${STANDIN_GET:-}" in
  rejected)  printf '%s: rejected\nsource=Notarized Developer ID\norigin=Developer ID Application: Docker Inc (9BNSXJN65R)\n' "$app" >&2; exit 3 ;;
  notdocker) printf '%s: accepted\nsource=Notarized Developer ID\norigin=Developer ID Application: Another Maker Inc (ABCDE12345)\n' "$app" >&2 ;;
  *)         printf '%s: accepted\nsource=Notarized Developer ID\norigin=Developer ID Application: Docker Inc (9BNSXJN65R)\n' "$app" >&2 ;;
esac
exit 0
STANDIN
cat > "$getdocker/sudo" <<'STANDIN'
#!/bin/bash
# a Mac's "sudo", given Docker's own installer. It asks for no password. When the installer "runs", this Mac has
# a docker afterwards: the stand-in, in ~/.docker/bin, one of the places where the macOS files look for it.
echo "sudo $*" >> "$STANDIN_STATE/calls"
if [ "${STANDIN_GET:-}" = nosudo ]; then echo "[stand-in] tester is not in the sudoers file" >&2; exit 1; fi
[ -f "$1" ] || exit 127   # Docker's installer must be there: its file is still open
if [ "${STANDIN_GET:-}" = installfails ]; then echo "[stand-in] the installer fails"; exit 1; fi
mkdir -p "$HOME/.docker/bin" && cp "$STANDIN_DOCKER" "$HOME/.docker/bin/docker"
STANDIN
printf '#!/bin/sh\nexit 1\n' > "$nodocker/curl"           # Docker's own script is never fetched here
printf '#!/bin/sh\n[ "$2" = docker-compose-plugin ]\n' > "$apt/apt-cache"
chmod +x "$standin"/* "$tools/sleep" "$mactools/sleep" "$nodocker/curl" "$apt/apt-cache" "$getdocker"/*
cp "$standin/defaults" "$standin/sysctl" "$standin/open" "$standin/xdg-user-dir" "$nodocker/"
cp "$standin/defaults" "$standin/sysctl" "$standin/open" "$getdocker/"
# a computer where "Docker's own script" works: curl fetches nothing and sudo runs nothing, both only say yes
printf '#!/bin/sh\nexit 0\n' > "$installs/curl"; cp "$installs/curl" "$installs/sudo"
# a folder DEN that cannot get its new name; everything else is moved as always
printf '#!/bin/sh\ncase "$1" in */DEN) exit 1 ;; esac\nexec %s "$@"\n' "$(command -v mv)" > "$nomv/mv"
printf '#!/bin/sh\nexit 1\n' > "$nozone/readlink"          # a computer that does not tell its time zone
printf '#!/bin/sh\n[ "$1" = /etc/timezone ] && exit 1\nexec %s "$@"\n' "$(command -v cat)" > "$nozone/cat"
chmod +x "$installs"/* "$nomv/mv" "$nozone"/* "$counted/sleep"
cat > "$run/typist.py" <<'TYPIST'
"""Run a program at a keyboard that is none: typist.py "<line>|<line>|..." <program> [argument ...]
Each time the program has printed a question (its output does not end with a line end and it is quiet), the
next line is typed. What a person would see on the screen is printed, and the program's end is passed on."""
import os, pty, select, sys, time

lines = sys.argv[1].split("|") if sys.argv[1] else []
pid, fd = pty.fork()
if pid == 0:
    os.execvp(sys.argv[2], sys.argv[2:])
seen = b""
quiet = 0.0
while True:
    ready, _, _ = select.select([fd], [], [], 0.2)
    if ready:
        try:
            data = os.read(fd, 4096)
        except OSError:
            break
        if not data:
            break
        seen += data
        quiet = 0.0
        continue
    quiet += 0.2
    if seen and not seen.endswith(b"\n") and lines:
        os.write(fd, (lines.pop(0) + "\n").encode())
        quiet = 0.0
    elif quiet > 20:
        os.kill(pid, 9)
        break
_, status = os.waitpid(pid, 0)
sys.stdout.buffer.write(seen.replace(b"\r\n", b"\n"))
sys.exit(os.waitstatus_to_exitcode(status) if hasattr(os, "waitstatus_to_exitcode") else status >> 8)
TYPIST
# The unpacked folders a run starts from. All of them come from what pack.sh packed above.
u="$run/unpacked"
folder="$u/with-image/den"      # the archive that carries its image: the image's file lies in the folder
bare="$u/two-files/den"         # the small archive, and the image's file in the folder above (a second download)
deep="$u/deep/den-$v/den"       # the same two folders above, as Windows' "Extract All" leaves it
alone="$u/alone/den"            # the small archive, and no image file anywhere
part="$u/part/den"              # a folder that is not whole: the file IMAGE is missing
broken="$u/broken/den"          # the image's file is there and damaged
arm="$u/arm/den"                # a version that has an image for ARM computers too
armonly="$u/armonly/den"        # a version that has an image for ARM computers only
mkdir -p "$u/two-files" "$u/deep/den-$v" "$u/alone" "$u/part" "$u/broken" "$u/arm" "$u/armonly"
for d in "$bare" "$deep" "$alone"; do cp -r "$run/tar/den" "$d"; done
cp "$folder/$file" "$u/two-files/"; cp "$folder/$file" "$u/deep/"
cp -r "$folder" "$part"; rm -f "${part:?}/IMAGE"
cp -r "$folder" "$broken"; echo "a byte too many" >> "$broken/$file"
cp -r "$folder" "$arm"; echo "den-standin-image den-box:$v $d_arm $i_arm" > "$arm/$armfile"
{ grep -v '^# not built' "$folder/IMAGE"; image_lines ARM64 "$arm/$armfile" "$d_arm" "$i_arm"; } > "$arm/IMAGE"
cp -r "$arm" "$armonly"; rm -f "${armonly:?}/${file:?}"; grep -v '^DEN_IMAGE_AMD64_' "$arm/IMAGE" > "$armonly/IMAGE"
# the version after this one, made by hand from this one's archive: another number, another image
nextv="$v-next"; next="$u/next/den"; nextfile="den-box-$nextv-linux-amd64.tar.gz"
d_next="sha256:$(printf '%064d' 5)"; i_next="sha256:$(printf '%064d' 6)"
mkdir -p "$u/next"; cp -r "$folder" "$next"; rm -f "${next:?}/${file:?}"
echo "den-standin-image den-box:$nextv $d_next $i_next" > "$next/$nextfile"
echo "$nextv" > "$next/VERSION"
{ echo "DEN_IMAGE=den-box:$nextv"; image_lines AMD64 "$next/$nextfile" "$d_next" "$i_next"; } > "$next/IMAGE"
sed -i "s|^\( *image: \).*|\1den-box:$nextv|" "$next/compose.yml"
# a computer whose Docker does not tell its kind, and which says of itself that it is an ARM computer
armself="$run/armself"; mkdir -p "$armself"; printf '#!/bin/sh\necho aarch64\n' > "$armself/uname"; chmod +x "$armself/uname"
calls="$run/all-calls"; : > "$calls"   # everything any run asked the stand-in docker to do
port="$("$py" -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')"
# a second free port, for an update that is given another port
port2="$("$py" -c 'import socket, sys
while True:
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close()
    if str(p) != sys.argv[1]:
        print(p); break' "$port")"
stop_all() {
  local f p
  for f in "$run"/home.*/.standin/pids; do [ -f "$f" ] || continue; while read -r p; do kill "$p" 2>/dev/null; done < "$f"; rm -f "$f"; done
  p=0; while [ "$p" -lt 100 ] && (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; do sleep 0.05; p=$((p + 1)); done   # the port is free again
}
trap stop_all EXIT
# the world of one run: set these, then play
shell=bash; path="$standin:$tools"; computer=C; mode=ok; apple=""; chip=1; display=""; pick=""; opens=""; from="$folder"
arch=""; store=""; mute=""; pull=""; groups=""; noinspect=""; get=""
new_home() {   # a new pretend home, and the temporary folder empty again
  stop_all; home="$(mktemp -d "$run/home.XXXXXX")"; state="$home/.standin"; mkdir -p "$state" "$home/Desktop"; app="$home/.local/share/den"
  rm -rf "${tmpd:?}"; mkdir -p "$tmpd"
}
world() {   # world <command ...>: the command in the pretend home, with nothing of this computer's own settings
  env -i HOME="$home" USER=tester PATH="$path" LANG="$computer" DISPLAY="$display" STANDIN_MODE="$mode" STANDIN_STATE="$state" \
    STANDIN_PY="$py" STANDIN_SLEEP="$realsleep" STANDIN_APPLE="$apple" STANDIN_CHIP="$chip" STANDIN_PICK="$pick" STANDIN_OPEN="$opens" \
    STANDIN_ALL="$calls" STANDIN_ARCH="$arch" STANDIN_STORE="$store" STANDIN_MUTE="$mute" STANDIN_PULL="$pull" STANDIN_GROUPS="$groups" STANDIN_NOINSPECT="$noinspect" \
    STANDIN_GET="$get" STANDIN_DOCKER="$standin/docker" TMPDIR="$tmpd" "$@"
}
out="$run/out.txt"; code=0
play()  {   # play <file> [option ...]: one run without a keyboard; its lines are in $out, its end in $code
  local f="$1"; shift
  world "$shell" "$from/$f" "$@" > "$out" 2>&1 < /dev/null; code=$?
}
typed() {   # typed "<line>|<line>|..." <file> [option ...]: one run at a keyboard where those lines are typed
  local lines="$1" f="$2"; shift 2
  world "$py" "$run/typist.py" "$lines" "$shell" "$from/$f" "$@" > "$out" 2>&1 < /dev/null; code=$?
}
patterns() { # patterns <file> <language>: each text of the table as a pattern for one whole line
  table "$1" | LC_ALL=C awk -F'|' -v l="$2" '$2 == l { s = $0; sub(/^[^|]*\|[^|]*\|/, "", s); print s }' \
    | LC_ALL=C sed -e 's/[][\\.^$*+?(){}|]/\\&/g' -e 's/\\{[a-z_]*\\}/.*/g' \
        -e 's/^.*$/^(== |  - )?&( \\(Deutsch, Français, Italiano, English, Español, \\.\\.\\.\\))?( \\[[^]]*\\] .*)?$/'
  # a line without a sentence: empty, a line to type, the stand-in's own, the name docker prints for a volume
  printf '%s\n' '^$' '^    .+$' '^\[stand-in\] .*$' '^den-box-home$'
}
# An account at Docker. These are the texts with which an installer starts Docker Desktop or tells the person
# to open it; a table has those of them that its file needs. Docker Desktop's own windows may ask the person
# to sign in or to make an account, and Denmates needs none. So right after the first of these texts in a run
# (a line to type may stand between) the installer says so, with the text docker_no_account, and once in the
# run; a run without any of them never says it.
TO_DESKTOP="docker_setup docker_opens docker_starting docker_not_started docker_not_ready docker_not_running"
account() {  # account <file> <language> <lines>: where the lines of a run break this rule, one line for each place
  local k rule="$run/account.$1.$2"
  if [ ! -e "$rule.told" ]; then   # read from the table once for a file and a language
    text "$here/$1" docker_no_account "$2" > "$rule.told"
    for k in $TO_DESKTOP; do text "$here/$1" "$k" "$2"; done > "$rule.sends"
  fi
  [ -s "$rule.told" ] || return 0  # a table without that text: an uninstaller, which sends nobody to a first start
  LC_ALL=C awk -v told="$rule.told" -v sends="$rule.sends" '
    BEGIN { getline say < told; while ((getline s < sends) > 0) if (s != "") to[s] = 1 }
    $0 == say { if (due) due = 0; else print "no account at Docker: said where it is not due, after no text that sends the person to Docker Desktop or a second time (line " NR ")"; next }
    due && /^    / { next }
    due { print "no account at Docker: not said right after \"" sent "\""; due = 0 }
    ($0 in to) && !seen { seen = 1; due = 1; sent = $0 }
    END { if (due) print "no account at Docker: not said after \"" sent "\"" }' "$3"
}
speaks() {  # speaks <file> <language> "<what>" [<lines>]: every line of the run is a text of that file in that language,
            # with every gap filled; and what it says of an account at Docker stands where it is due (account)
  patterns "$here/$1" "$2" > "$run/patterns"
  { LC_ALL=C grep -a -v -E -f "$run/patterns" "${4:-$out}"; LC_ALL=C grep -a -E '\{[a-z_]+\}' "${4:-$out}" | sed 's/^/a gap left open: /'
    account "$1" "$2" "${4:-$out}"; } > "$problems"
  none "$3"
  cat "${4:-$out}" >> "$run/said.$1.$2"
}
ends() { check "$2 (ends with $1)" holds "[ \"\$code\" = $1 ]"; }
told() {    # told <file> <language>: the run says that no account at Docker is needed, on a line of its own, once
  local s; s="$(text "$here/$1" docker_no_account "$2")"
  [ -n "$s" ] && [ "$(grep -c -x -F -- "$s" "$out")" = 1 ] && [ "$(grep -c -F -- "$s" "$out")" = 1 ]
}
untold() {  # untold <file> <language>: the run does not say it (and the file has that text to say)
  local s; s="$(text "$here/$1" docker_no_account "$2")"
  [ -n "$s" ] && ! grep -q -F -- "$s" "$out"
}

linux_runs() {   # linux_runs <code> <language's name> <the computer's setting> <yes in that language>
  local c="$1" name="$2" locale="$3" yes="$4" I=install-linux.sh U=uninstall-linux.sh
  echo "-- Linux, $name"
  shell=bash; path="$standin:$tools"; mode=ok; display=""; from="$folder"
  new_home; computer=C
  play $I --yes --no-open --language "$name" --port "$port"
  ends 0 "$c: install --language $name on a computer in another language"
  speaks $I "$c" "$c: every line of it is $name"
  check "$c: Docker runs, so nobody is sent to Docker Desktop, and nothing is said of an account at Docker" untold $I "$c"
  check "$c: .env keeps the language as given" has "$app/.env" "DEN_LANGUAGE=$name"
  check "$c: the menu entry's line is $name" has "$home/.local/share/applications/den.desktop" "Comment=$(text "$here/$I" icon_comment "$c")"
  world bash "$app/den-open.sh" > "$run/opener.txt" 2>&1
  { cat "$run/opener.txt"; sed -n 's/^Comment=//p' "$home/.local/share/applications/den.desktop"; } >> "$run/said.$I.$c"
  check "$c: the file that opens the page says its sentence in $name" holds '[ "$(cat "$run/opener.txt")" = "$(text "$here/$I" open_in_browser "$c" | sed "s|{url}|http://localhost:$port|")" ]'
  play $I --yes --no-open
  ends 0 "$c: install again, nothing given"
  speaks $I "$c" "$c: it speaks the earlier install's $name from the first line on"
  play $U
  speaks $U "$c" "$c: the uninstaller speaks the install's $name"
  check "$c: the program is gone, the Mates' folder is kept" holds '[ ! -e "$app" ] && [ -d "$home/DENMATES" ]'
  new_home; computer="$locale"
  play $I --yes --no-open --port "$port"
  ends 0 "$c: install on a computer in $name, nothing given"
  speaks $I "$c" "$c: every line of it is $name"
  check "$c: .env has the computer's language" has "$app/.env" "DEN_LANGUAGE=$name"
  play $U --all
  speaks $U "$c" "$c: the uninstaller with --all speaks $name"
  check "$c: it says that the sign-ins are deleted" has "$out" "$(text "$here/$U" keys_deleted "$c")"
  new_home
  typed "|" $I --no-open --port "$port"
  ends 0 "$c: install at a keyboard, Enter for the language the computer has"
  speaks $I "$c" "$c: the question, the answer and the last line are $name"
  check "$c: the question was asked, with $name to take" has "$out" "$(text "$here/$I" language_ask "$c") (Deutsch, Français, Italiano, English, Español, ...) [$name]"
  check "$c: Enter closes" has "$out" "$(text "$here/$I" press_enter "$c")"
  new_home; computer=nl_NL.UTF-8
  typed "$name|" $I --no-open --port "$port"
  ends 0 "$c: install at a keyboard on a computer in a language outside the five, $name typed"
  sed -n "/^$(text "$here/$I" language_ask en)/q;p" "$out" > "$run/before.txt"; sed "1,$(wc -l < "$run/before.txt")d" "$out" | sed 1d > "$run/after.txt"
  speaks $I en "$c: before the answer it speaks English" "$run/before.txt"
  speaks $I "$c" "$c: after the answer it speaks $name" "$run/after.txt"
  check "$c: both parts are there" holds '[ -s "$run/before.txt" ] && [ -s "$run/after.txt" ]'
  new_home; computer="$locale"; display=":99"; pick=Deutsch
  play $I --no-open --port "$port"
  ends 0 "$c: install with the language window, Deutsch picked there"
  check "$c: the window asks in $name" holds 'has "$state/zenity" "$(text "$here/$I" language_ask "$c")" && has "$state/zenity" "$(text "$here/$I" language_word "$c")"'
  cat "$state/zenity" >> "$run/said.$I.$c"
  check "$c: after the pick it speaks German" has "$out" "$(text "$here/$I" language_is de | sed 's/{language}/Deutsch/')"
  display=""; pick=""
  # what can go wrong, said in the computer's language
  new_home; path="$nodocker:$tools"
  play $I --yes;                    ends 1 "$c: no Docker";                         speaks $I "$c" "$c: no Docker, said in $name"
  typed "$yes|" $I;                 ends 1 "$c: no Docker, yes typed as $yes, Docker's script fails"; speaks $I "$c" "$c: the question and the answer are $name"
  check "$c: the question shows $yes as the answer to take" has "$out" "[$yes] $yes"
  echo "$yes" >> "$run/said.$I.$c"
  check "$c: it says that Docker could not be installed" has "$out" "$(text "$here/$I" docker_install_failed "$c")"
  path="$installs:$tools"
  typed "$yes|" $I;                 ends 0 "$c: no Docker, yes typed as $yes, Docker's script works"; speaks $I "$c" "$c: the question and the answer are $name"
  check "$c: it says to log out and in" has "$out" "$(text "$here/$I" docker_relogin "$c")"
  path="$nodocker:$tools"
  typed "n|" $I;                    ends 1 "$c: no Docker, n typed";                 speaks $I "$c" "$c: it says what to do, in $name"
  check "$c: it says to install Docker first" has "$out" "$(text "$here/$I" docker_install_first "$c")"
  path="$standin:$tools"
  mode=stopped;   play $I --yes;    ends 1 "$c: Docker does not run";               speaks $I "$c" "$c: Docker does not run, said in $name"
  check "$c: it gives the line that starts Docker and names Docker Desktop; then it says, once, that Docker Desktop's sign-in can be skipped and no account at Docker is needed" holds \
    'told $I "$c" && in_order "$out" "$(text "$here/$I" docker_not_running "$c")" "    sudo systemctl start docker" "$(text "$here/$I" docker_no_account "$c")" "$(text "$here/$I" again "$c")"'
  mode=denied;    play $I --yes;    ends 1 "$c: Docker not allowed";                speaks $I "$c" "$c: Docker not allowed, said in $name"
  check "$c: it names no Docker Desktop there, and says nothing of an account at Docker" untold $I "$c"
  mode=nocompose; play $I --yes;    ends 1 "$c: no Docker Compose";                 speaks $I "$c" "$c: no Docker Compose, said in $name"
  path="$standin:$apt:$tools"
  play $I --yes;                    ends 1 "$c: no Docker Compose, apt has it";      speaks $I "$c" "$c: the line for apt, said in $name"
  check "$c: the line to type names the package" has "$out" "    sudo apt install docker-compose-plugin"
  path="$standin:$tools"
  mode=nostart;   play $I --yes --no-open --port "$port"; ends 1 "$c: the start fails";            speaks $I "$c" "$c: the start fails, said in $name"
  check "$c: it says that Denmates could not be started" has "$out" "$(text "$here/$I" start_failed "$c")"
  new_home
  mode=silent;    play $I --yes --no-open --port "$port"; ends 1 "$c: the page does not answer";   speaks $I "$c" "$c: the page does not answer, said in $name"
  check "$c: it says so, with the line to type" holds 'has "$out" "$(text "$here/$I" page_silent "$c")" && has "$out" "    docker logs den-box"'
  mode=ok;        play $I --nonsense; ends 2 "$c: an option it does not know";       speaks $I "$c" "$c: the unknown option, said in $name"
  from="$part";   play $I --yes;    ends 1 "$c: a folder that is not complete";      speaks $I "$c" "$c: the folder is not complete, said in $name"
  check "$c: it names the file that is missing" has "$out" "$(text "$here/$I" folder_incomplete "$c" | sed 's/{name}/IMAGE/')"
  from="$folder"
  # an earlier install in ~/DEN: the folder gets its new name
  new_home; computer=C; mkdir -p "$home/DEN/one" "$app"; printf 'DEN_FOLDER=%s\nDEN_PORT=%s\nDEN_LANGUAGE=%s\nDEN_TZ=\n' "$home/DEN" "$port" "$name" > "$app/.env"
  play $I --yes --no-open
  ends 0 "$c: an earlier install in ~/DEN";  speaks $I "$c" "$c: the new name of the folder, said in $name"
  check "$c: the folder is DENMATES now, with what was in it" holds '[ -d "$home/DENMATES/one" ] && [ ! -e "$home/DEN" ]'
  new_home; mkdir -p "$home/DEN" "$home/DENMATES" "$app"; printf 'DEN_FOLDER=%s\nDEN_PORT=%s\nDEN_LANGUAGE=%s\nDEN_TZ=\n' "$home/DEN" "$port" "$name" > "$app/.env"
  play $I --yes --no-open
  ends 0 "$c: ~/DEN and ~/DENMATES both there";  speaks $I "$c" "$c: nothing is moved, said in $name"
  check "$c: it names both folders" has "$out" "$(text "$here/$I" both_folders "$c" | sed -e "s|{old}|$home/DEN|g" -e "s|{new}|$home/DENMATES|g")"
  new_home; mkdir -p "$home/DEN" "$app"; printf 'DEN_FOLDER=%s\nDEN_PORT=%s\nDEN_LANGUAGE=%s\nDEN_TZ=\n' "$home/DEN" "$port" "$name" > "$app/.env"
  path="$nomv:$standin:$tools"
  play $I --yes --no-open
  ends 0 "$c: ~/DEN cannot get its new name";  speaks $I "$c" "$c: the folder keeps its name, said in $name"
  check "$c: it says so, and the Mates stay in ~/DEN" holds 'has "$out" "$(text "$here/$I" folder_not_renamed "$c" | sed "s|{old}|$home/DEN|")" && has "$app/.env" "DEN_FOLDER=$home/DEN"'
  new_home; path="$nozone:$standin:$tools"
  play $I --yes --no-open --language "$name" --port "$port"
  ends 0 "$c: a computer that does not tell its time zone";  speaks $I "$c" "$c: the time zone is not known, said in $name"
  check "$c: it says so" has "$out" "$(text "$here/$I" zone_unknown "$c")"
}

mac_runs() {     # mac_runs <bash> <code> <language's name> <the Mac's setting> <yes in that language>
  local sh="$1" c="$2" name="$3" setting="$4" yes="$5" I=install-macos.command U=uninstall-macos.command w
  w="$("$sh" -c 'echo "bash ${BASH_VERSINFO[0]}.${BASH_VERSINFO[1]}"')"
  echo "-- macOS under $w, $name"
  shell="$sh"; path="$standin:$mactools"; mode=ok; display=""; from="$folder"; opens=""
  new_home; computer=C; apple=""
  play $I --yes --no-open --language "$name" --port "$port"
  ends 0 "$w $c: install --language $name on a Mac in another language"
  speaks $I "$c" "$w $c: every line of it is $name"
  check "$w $c: Docker runs, so nobody is sent to Docker Desktop, and nothing is said of an account at Docker" untold $I "$c"
  check "$w $c: .env keeps the language as given" has "$app/.env" "DEN_LANGUAGE=$name"
  check "$w $c: the file on the desktop is there and may be run" test -x "$home/Desktop/Denmates.command"
  mode=later; opens=nopage; world "$sh" "$app/den-open.command" > "$run/opener.txt" 2>&1; mode=ok; opens=""
  { text "$here/$I" opener_starting "$c"; text "$here/$I" open_in_browser "$c" | sed "s|{url}|http://localhost:$port|"; text "$here/$I" opener_done "$c"; } > "$run/opener.want"
  check "$w $c: the file that opens the page says its three sentences in $name" cmp -s "$run/opener.txt" "$run/opener.want"
  cat "$run/opener.txt" >> "$run/said.$I.$c"
  rm -f "$state/asked"; mode=later; opens=fail; world "$sh" "$app/den-open.command" > "$run/opener.txt" 2>&1; mode=ok; opens=""
  sed 1d "$run/opener.want" > "$run/opener.want2"
  check "$w $c: where the Mac finds no Docker Desktop to start, that file does not say that it is starting" cmp -s "$run/opener.txt" "$run/opener.want2"
  play $I --yes --no-open
  ends 0 "$w $c: install again, nothing given"
  speaks $I "$c" "$w $c: it speaks the earlier install's $name from the first line on"
  play $U --yes
  ends 0 "$w $c: uninstall"
  speaks $U "$c" "$w $c: the uninstaller speaks the install's $name"
  check "$w $c: it names the sign-ins it keeps" has "$out" "$(text "$here/$U" left_keys "$c")"
  check "$w $c: the program and the desktop file are gone, the Mates' folder is kept" holds '[ ! -e "$app" ] && [ ! -e "$home/Desktop/Denmates.command" ] && [ -d "$home/DENMATES" ]'
  new_home; apple="$setting"
  play $I --yes --no-open --port "$port"
  ends 0 "$w $c: install on a Mac in $name, nothing given"
  speaks $I "$c" "$w $c: every line of it is $name"
  check "$w $c: .env has the Mac's language" has "$app/.env" "DEN_LANGUAGE=$name"
  typed "$yes|$yes|" $U
  ends 0 "$w $c: uninstall at a keyboard, $yes typed twice"
  speaks $U "$c" "$w $c: the two questions and the rest are $name"
  check "$w $c: both questions were asked" holds 'has "$out" "$(text "$here/$U" ask_remove "$c") [n] $yes" && has "$out" "$(text "$here/$U" ask_keys "$c") [n] $yes"'
  check "$w $c: the sign-ins are deleted and not named as kept" holds '[ ! -e "$state/volume" ] && ! has "$out" "$(text "$here/$U" left_keys "$c")"'
  new_home
  typed "|" $I --no-open --port "$port"
  ends 0 "$w $c: install at a keyboard, Enter for the language the Mac has"
  speaks $I "$c" "$w $c: the question, the answer and the last line are $name"
  check "$w $c: the question was asked, with $name to take" has "$out" "$(text "$here/$I" language_ask "$c") (Deutsch, Français, Italiano, English, Español, ...) [$name]"
  typed "n|" $U
  ends 0 "$w $c: uninstall at a keyboard, n typed"
  speaks $U "$c" "$w $c: nothing is removed, said in $name"
  check "$w $c: the program is still there" test -d "$app"
  new_home; rm -rf "$home/Desktop"
  play $I --yes --no-open --port "$port"
  ends 0 "$w $c: install with no desktop folder";  speaks $I "$c" "$w $c: it names the file to open, in $name"
  check "$w $c: it names the file" has "$out" "$app/den-open.command"
  # what can go wrong, said in the Mac's language
  new_home
  if [ -e /usr/local/bin/docker ] || [ -e /opt/homebrew/bin/docker ] || [ -e /Applications/Docker.app/Contents/Resources/bin/docker ]; then
    echo "note  a real docker lies where the macOS files look for it: the runs without Docker are left out"
  else
    path="$nodocker:$mactools"
    chip=1; play $I --yes;          ends 1 "$w $c: no Docker, a chip from Apple";  speaks $I "$c" "$w $c: no Docker, said in $name"
    check "$w $c: it names the chip from Apple" has "$out" "$(text "$here/$I" chip_apple "$c")"
    check "$w $c: after the way to set up Docker Desktop by hand it says, once, that its sign-in can be skipped and no account at Docker is needed" holds \
      'told $I "$c" && in_order "$out" "$(text "$here/$I" docker_setup "$c")" "$(text "$here/$I" docker_no_account "$c")" "$(text "$here/$I" again "$c")"'
    chip=0; play $I --yes;          ends 1 "$w $c: no Docker, a chip from Intel";  speaks $I "$c" "$w $c: no Docker, said in $name"
    check "$w $c: it names the chip from Intel" has "$out" "$(text "$here/$I" chip_intel "$c")"
    chip=1; play $U --yes;          ends 0 "$w $c: uninstall without Docker";      speaks $U "$c" "$w $c: uninstall without Docker, said in $name"
    path="$standin:$mactools"
  fi
  mode=stopped;   play $I --yes;    ends 1 "$w $c: Docker does not start";          speaks $I "$c" "$w $c: Docker does not start, said in $name"
  check "$w $c: it said that Docker Desktop is starting, then that Docker did not start" holds 'has "$out" "$(text "$here/$I" docker_starting "$c")" && has "$out" "$(text "$here/$I" docker_not_started "$c")"'
  check "$w $c: between the two it says, once, that Docker Desktop's sign-in can be skipped and no account at Docker is needed" holds \
    'told $I "$c" && in_order "$out" "$(text "$here/$I" docker_starting "$c")" "$(text "$here/$I" docker_no_account "$c")" "$(text "$here/$I" docker_not_started "$c")" "$(text "$here/$I" again "$c")"'
  mode=stopped;   play $U --yes;    ends 1 "$w $c: uninstall, Docker does not start"; speaks $U "$c" "$w $c: uninstall, Docker does not start, said in $name"
  opens=noapp
  mode=stopped;   play $I --yes;    ends 1 "$w $c: Docker does not run, and the Mac finds no Docker Desktop to start"; speaks $I "$c" "$w $c: no Docker Desktop to start, said in $name"
  check "$w $c: it does not say that Docker Desktop is starting; it says that Docker did not start" holds '! has "$out" "$(text "$here/$I" docker_starting "$c")" && has "$out" "$(text "$here/$I" docker_not_started "$c")"'
  check "$w $c: it says to open Docker Desktop, and then, once, that its sign-in can be skipped and no account at Docker is needed" holds \
    'told $I "$c" && in_order "$out" "$(text "$here/$I" docker_not_started "$c")" "$(text "$here/$I" docker_no_account "$c")" "$(text "$here/$I" again "$c")"'
  mode=stopped;   play $U --yes;    ends 1 "$w $c: uninstall, no Docker Desktop to start"; speaks $U "$c" "$w $c: uninstall, no Docker Desktop to start, said in $name"
  check "$w $c: the uninstaller does not say that Docker Desktop is starting either" holds '! has "$out" "$(text "$here/$U" docker_starting "$c")" && has "$out" "$(text "$here/$U" docker_not_started "$c")"'
  opens=""
  mode=later;     play $I --yes --no-open --port "$port"; ends 0 "$w $c: Docker starts while it waits"; speaks $I "$c" "$w $c: Docker starts while it waits, said in $name"
  check "$w $c: it said that Docker Desktop is starting" has "$out" "$(text "$here/$I" docker_starting "$c")"
  check "$w $c: and after that, once, that Docker Desktop's sign-in can be skipped and no account at Docker is needed" holds \
    'told $I "$c" && in_order "$out" "$(text "$here/$I" docker_starting "$c")" "$(text "$here/$I" docker_no_account "$c")" "$(text "$here/$I" step_language "$c")"'
  mode=stuck;     play $U --yes;    ends 1 "$w $c: uninstall, the box stays in Docker"; speaks $U "$c" "$w $c: the box stays in Docker, said in $name"
  check "$w $c: it says so, and how to go on" holds 'has "$out" "$(text "$here/$U" box_not_removed "$c")" && has "$out" "$(text "$here/$U" docker_open_again "$c")"'
  new_home
  mode=nocompose; play $I --yes;    ends 1 "$w $c: no Docker Compose";              speaks $I "$c" "$w $c: no Docker Compose, said in $name"
  mode=nostart;   play $I --yes --no-open --port "$port"; ends 1 "$w $c: the start fails";          speaks $I "$c" "$w $c: the start fails, said in $name"
  new_home
  mode=silent;    play $I --yes --no-open --port "$port"; ends 1 "$w $c: the page does not answer"; speaks $I "$c" "$w $c: the page does not answer, said in $name"
  new_home; mode=ok; path="$nozone:$standin:$mactools"
  play $I --yes --no-open --port "$port"
  ends 0 "$w $c: a Mac that does not tell its time zone";  speaks $I "$c" "$w $c: the time zone is not known, said in $name"
  check "$w $c: it says so" has "$out" "$(text "$here/$I" zone_unknown "$c")"
  path="$standin:$mactools"
  mode=ok;        play $I --nonsense; ends 2 "$w $c: an option the installer does not know";   speaks $I "$c" "$w $c: the unknown option, said in $name"
  play $U --nonsense;               ends 2 "$w $c: an option the uninstaller does not know";   speaks $U "$c" "$w $c: the unknown option, said in $name"
  from="$part";   play $I --yes;    ends 1 "$w $c: a folder that is not complete";  speaks $I "$c" "$w $c: the folder is not complete, said in $name"
  from="$folder"
}

name_runs() {    # name_runs <bash> <installer>: however one of the five languages is spelled, .env gets the page's name
  local sh="$1" I="$2" w given want c
  w="$("$sh" -c 'echo "bash ${BASH_VERSINFO[0]}.${BASH_VERSINFO[1]}"') $I"
  echo "-- the language's name in .env, $w"
  shell="$sh"; path="$standin:$tools"; mode=ok; computer=C; apple=""; display=""; from="$folder"
  case "$I" in *macos*) path="$standin:$mactools" ;; esac
  new_home
  while read -r given want c; do
    play "$I" --yes --no-open --language "$given" --port "$port"
    check "$w --language $given: .env says $want" holds '[ "$code" = 0 ] && line_is "$app/.env" "DEN_LANGUAGE=$want"'
    speaks "$I" "$c" "$w --language $given: it speaks $c and names the language $want"
    check "$w --language $given: it names the language $want" has "$out" "$(text "$here/$I" language_is "$c" | sed "s/{language}/$want/")"
  done <<'NAMES'
de Deutsch de
German Deutsch de
deutsch Deutsch de
fr Français fr
french Français fr
it Italiano it
Italiano Italiano it
italienisch Italiano it
es Español es
Spanish Español es
en English en
Nederlands Nederlands en
Esperanto Esperanto en
NAMES
  check "$w: .env is UTF-8 and starts with its first name, no byte order mark" holds 'iconv -f UTF-8 -t UTF-8 "$app/.env" >/dev/null && [ "$(head -c 11 "$app/.env")" = "DEN_FOLDER=" ]'
  # an earlier install whose .env holds another spelling is put right at the next run
  while read -r given want c; do
    new_home; mkdir -p "$app"
    printf 'DEN_FOLDER=%s\nDEN_PORT=%s\nDEN_LANGUAGE=%s\nDEN_TZ=\n' "$home/DENMATES" "$port" "$given" > "$app/.env"
    play "$I" --yes --no-open
    check "$w, an old .env with $given: .env says $want now" holds '[ "$code" = 0 ] && line_is "$app/.env" "DEN_LANGUAGE=$want"'
    speaks "$I" "$c" "$w, an old .env with $given: it speaks $c from the first line on"
  done <<'NAMES'
de Deutsch de
German Deutsch de
FRENCH Français fr
espanol Español es
italian Italiano it
Nederlands Nederlands en
NAMES
  # typed at the question, on a computer in a language outside the five
  new_home; computer=nl_NL.UTF-8
  typed "german|" "$I" --no-open --port "$port"
  check "$w, german typed at the question: .env says Deutsch" holds '[ "$code" = 0 ] && line_is "$app/.env" "DEN_LANGUAGE=Deutsch"'
  check "$w, german typed at the question: it goes on in German" has "$out" "$(text "$here/$I" language_is de | sed 's/{language}/Deutsch/')"
  computer=C
}

# A Mac without Docker Desktop. What the stand-ins for curl, hdiutil, spctl, sudo and open were asked stands in
# the file "calls" of the run, in its order.
steps()   { grep -E '^(curl|hdiutil|spctl|sudo|open -a) ' "$state/calls"; }   # the fetch and the install, step by step
fetched() { sed -n 's|^curl -fL --progress-bar -o \(.*\)/Docker\.dmg https://.*$|\1|p' "$state/calls" | head -1; }   # the temporary folder of the fetch
tidy()    { [ ! -s "$state/attached" ] && [ -z "$(ls -A "$tmpd")" ]; }       # nothing is left open, no temporary folder is left
in_order() {  # in_order <file> <text>...: the file holds each text, each on a line after the one before
  local f="$1" last=0 at s; shift
  for s in "$@"; do
    at="$(grep -n -F -- "$s" "$f" | cut -d: -f1 | awk -v last="$last" '$1 > last { print; exit }')"
    [ -n "$at" ] || return 1
    last="$at"
  done
}
want_steps() {  # want_steps <chip> <step>...: the steps a run must have taken, as lines in the file steps.want
  local tmp chip="$1" step; tmp="$(fetched)"; shift
  for step in "$@"; do
    case "$step" in
      curl)   echo "curl -fL --progress-bar -o $tmp/Docker.dmg https://desktop.docker.com/mac/main/$chip/Docker.dmg" ;;
      attach) echo "hdiutil attach -nobrowse -readonly -mountpoint $tmp/volume $tmp/Docker.dmg" ;;
      spctl)  echo "spctl -a -t exec -vv $tmp/volume/Docker.app" ;;
      sudo)   echo "sudo $tmp/volume/Docker.app/Contents/MacOS/install --user=tester" ;;
      detach) echo "hdiutil detach $tmp/volume" ;;
      force)  echo "hdiutil detach $tmp/volume -force" ;;
      start)  echo "open -a /Applications/Docker.app" ;;
    esac
  done > "$run/steps.want"
  steps > "$run/steps.got"
}
docker_runs() {  # docker_runs <bash> <code> <language's name> <the Mac's setting> <yes in that language>
  local sh="$1" c="$2" name="$3" setting="$4" yes="$5" I=install-macos.command w tp="$getdocker:$mactools" g page
  w="no Docker Desktop, $("$sh" -c 'echo "bash ${BASH_VERSINFO[0]}.${BASH_VERSINFO[1]}"') $c"
  echo "-- macOS without Docker Desktop: ${w#*, }, $name"
  shell="$sh"; path="$tp"; mode=ok; computer=C; apple="$setting"; display=""; from="$folder"; opens=""; chip=1; get=""
  page="$(text "$here/$I" docker_get "$c")"   # the sentence that names Docker's page

  # a yes at the keyboard, on a Mac with a chip from Apple; Docker answers when it is asked the fourth time
  new_home; mode=later
  typed "$yes||" $I --no-open --port "$port"
  ends 0 "$w: $yes typed at the question, and the installer goes on to its end";  speaks $I "$c" "$w: every line of that run is $name"
  check "$w: before the question it says whose program Docker Desktop is, who may use it free of charge and who needs a paid plan; $yes is the answer to take" holds \
    'in_order "$out" "$(text "$here/$I" docker_missing "$c")" "$(text "$here/$I" docker_terms "$c")" "$(text "$here/$I" docker_free "$c")" "$(text "$here/$I" docker_paid "$c")" "$(text "$here/$I" docker_install_ask "$c") [$yes] $yes"'
  echo "$yes" >> "$run/said.$I.$c"
  want_steps arm64 curl attach spctl sudo detach start
  check "$w: the file for a chip from Apple is asked for at Docker's server, opened, checked, installed with --user by Docker's own installer and closed; then Docker Desktop is started" holds \
    '[ -n "$(fetched)" ] && cmp -s "$run/steps.got" "$run/steps.want"'
  check "$w: the fetch has a temporary folder of its own; nothing is left open and no temporary folder is left" holds \
    'case "$(fetched)" in "$tmpd"/denmates-docker.??????) true ;; *) false ;; esac && tidy'
  check "$w: Docker's terms are not accepted for the person, and nothing but --user is given to Docker's installer" holds \
    '! grep -q -E -e "(^| )--accept" "$state/calls" && [ "$(grep -c "^sudo " "$state/calls")" = 1 ]'   # the option as a word of its own: the scratch folder may have "accept" in its name
  check "$w: Docker is asked only after Docker Desktop is started, until it answers; then the installer goes on with its next steps" holds \
    '[ "$(grep -n -x -F "open -a /Applications/Docker.app" "$state/calls" | cut -d: -f1)" -lt "$(grep -n "^docker " "$state/calls" | head -1 | cut -d: -f1)" ] && [ "$(cat "$state/asked")" -ge 4 ] && asked "compose -p den-box up -d" && [ -f "$app/.env" ] && [ -f "$home/Desktop/Denmates.command" ]'
  check "$w: it says that it fetches, that the Mac asks for the password, and that Docker Desktop opens and its terms are accepted in its window; then that Docker is ready" holds \
    'in_order "$out" "$(text "$here/$I" docker_fetching "$c")" "$(text "$here/$I" docker_password "$c")" "$(text "$here/$I" docker_opens "$c")" "$(filled "$here/$I" docker_ready "$c" version 27.0.0)" && ! has "$out" "$page"'
  check "$w: where Docker Desktop opens it says, once, that its sign-in can be skipped and no account at Docker is needed, before it says that Docker is ready" holds \
    'told $I "$c" && in_order "$out" "$(text "$here/$I" docker_opens "$c")" "$(text "$here/$I" docker_no_account "$c")" "$(filled "$here/$I" docker_ready "$c" version 27.0.0)"'

  # --yes is a yes, on a Mac with a chip from Intel
  new_home; mode=ok; chip=0
  play $I --yes --no-open --port "$port"
  ends 0 "$w: --yes, a chip from Intel";  speaks $I "$c" "$w: --yes, said in $name"
  want_steps amd64 curl attach spctl sudo detach start
  check "$w: --yes is a yes: no question, the file for a chip from Intel is asked for, and the same steps follow" holds \
    '! has "$out" "$(text "$here/$I" docker_install_ask "$c")" && has "$out" "$(text "$here/$I" docker_paid "$c")" && [ -n "$(fetched)" ] && cmp -s "$run/steps.got" "$run/steps.want" && tidy'
  chip=1

  # what can go wrong: Docker's page, as before; nothing is left open, no temporary folder is left, nothing is written
  for g in nonet:curl notdocker:curl,attach,spctl,detach nosudo:curl,attach,spctl,sudo,detach \
           noattach:curl,attach,detach,force rejected:curl,attach,spctl,detach installfails:curl,attach,spctl,sudo,detach; do
    get="${g%%:*}"
    case "$get" in noattach|rejected|installfails) [ "$c" = en ] || continue ;; esac   # said as the three before: once is enough
    new_home
    play $I --yes --no-open --port "$port"
    ends 1 "$w: $get";  speaks $I "$c" "$w: $get, said in $name"
    want_steps arm64 $(echo "${g#*:}" | tr ',' ' ')
    check "$w: $get: the steps up to there and no further (${g#*:}); nothing is left open and no temporary folder is left" holds 'cmp -s "$run/steps.got" "$run/steps.want" && tidy'
    check "$w: $get: it says that this way did not work, names Docker's page and the chip, and says to start the installer again" holds \
      'in_order "$out" "$(text "$here/$I" docker_auto_failed "$c")" "$page" "$(text "$here/$I" chip_apple "$c")" "$(text "$here/$I" docker_setup "$c")" "$(text "$here/$I" again "$c")"'
    check "$w: $get: after the way to set up Docker Desktop by hand it says, once, that its sign-in can be skipped and no account at Docker is needed" holds \
      'told $I "$c" && in_order "$out" "$(text "$here/$I" docker_setup "$c")" "$(text "$here/$I" docker_no_account "$c")" "$(text "$here/$I" again "$c")"'
    check "$w: $get: no Docker is asked, Docker Desktop is not started, and nothing is written" holds '! grep -q -E "^(docker|open) " "$state/calls" && [ ! -e "$app" ] && [ ! -e "$home/DENMATES" ]'
  done
  get=""

  # Docker Desktop is installed and Docker never answers: ten minutes, counted here by the waits (two seconds each)
  new_home; mode=stopped; path="$counted:$tp"
  play $I --yes --no-open --port "$port"
  ends 1 "$w: Docker Desktop is installed, and Docker never answers";  speaks $I "$c" "$w: Docker never answers, said in $name"
  check "$w: it waits ten minutes for Docker, asked 300 times two seconds apart, and no longer" holds '[ "$(grep -c -x 2 "$state/slept")" = 300 ] && [ "$(grep -c -x -F "docker info" "$state/calls")" = 300 ]'
  check "$w: then it says that Docker Desktop is installed but not ready, and to start the installer again; it does not name Docker's page" holds \
    'in_order "$out" "$(text "$here/$I" docker_opens "$c")" "$(text "$here/$I" docker_not_ready "$c")" "$(text "$here/$I" again "$c")" && ! has "$out" "$page" && ! has "$out" "$(text "$here/$I" docker_auto_failed "$c")"'
  check "$w: that no account at Docker is needed was said where Docker Desktop opened, and is not said a second time after the wait" holds \
    'told $I "$c" && in_order "$out" "$(text "$here/$I" docker_opens "$c")" "$(text "$here/$I" docker_no_account "$c")" "$(text "$here/$I" docker_not_ready "$c")"'
  check "$w: nothing of the fetch is left, and nothing is written" holds 'tidy && [ ! -e "$app" ] && [ ! -e "$home/DENMATES" ]'
  path="$tp"; mode=ok

  # a no: as before
  new_home
  typed "n|" $I
  ends 1 "$w: n typed at the question";  speaks $I "$c" "$w: n typed, said in $name"
  check "$w: nothing is fetched and nothing is installed; Docker's page is named and opened" holds \
    '[ -z "$(steps)" ] && tidy && in_order "$out" "$page" "$(text "$here/$I" chip_apple "$c")" "$(text "$here/$I" docker_setup "$c")" "$(text "$here/$I" again "$c")" && ! has "$out" "$(text "$here/$I" docker_auto_failed "$c")" && grep -q -x -F "open https://www.docker.com/products/docker-desktop/" "$state/calls"'
  check "$w: for the person who sets up Docker Desktop by hand it says, once, that its sign-in can be skipped and no account at Docker is needed" holds \
    'told $I "$c" && in_order "$out" "$(text "$here/$I" docker_setup "$c")" "$(text "$here/$I" docker_no_account "$c")" "$(text "$here/$I" again "$c")"'
  if [ "$c" = en ]; then
    new_home
    play $I --no-open --port "$port"
    ends 1 "$w: no keyboard and no --yes";  speaks $I "$c" "$w: no keyboard and no --yes, said in $name"
    check "$w: nobody said yes: nothing is fetched, and Docker's page is named" holds '[ -z "$(steps)" ] && tidy && has "$out" "$page"'
    new_home; opens=noapp
    play $I --yes --no-open --port "$port"
    ends 1 "$w: Docker Desktop is installed, and the Mac finds no Docker Desktop to start";  speaks $I "$c" "$w: no Docker Desktop to start, said in $name"
    check "$w: it does not say that Docker Desktop opens, and does not wait; it says that Docker did not start" holds \
      '! has "$out" "$(text "$here/$I" docker_opens "$c")" && has "$out" "$(text "$here/$I" docker_not_started "$c")" && ! grep -q "^docker " "$state/calls" && tidy'
    check "$w: it says to open Docker Desktop, and then, once, that its sign-in can be skipped and no account at Docker is needed" holds \
      'told $I "$c" && in_order "$out" "$(text "$here/$I" docker_not_started "$c")" "$(text "$here/$I" docker_no_account "$c")" "$(text "$here/$I" again "$c")"'
    opens=""
  fi
}

linux_runs en English  en_US.UTF-8 y
linux_runs de Deutsch  de_DE.UTF-8 j
linux_runs fr Français fr_FR.UTF-8 o
linux_runs it Italiano it_IT.UTF-8 s
linux_runs es Español  es_ES.UTF-8 s
echo "-- Linux, a language outside the five"
new_home; computer=de_DE.UTF-8; path="$standin:$tools"; mode=ok
play install-linux.sh --yes --no-open --language Nederlands --port "$port"
ends 0 "install --language Nederlands on a computer in German"
speaks install-linux.sh en "every line of it is English"
check ".env keeps Nederlands for the box" line_is "$app/.env" "DEN_LANGUAGE=Nederlands"
play uninstall-linux.sh
speaks uninstall-linux.sh en "the uninstaller speaks English too"
for sh in bash ${DEN_BASH32:-}; do
  mac_runs "$sh" en English  en-US y
  mac_runs "$sh" de Deutsch  de-CH j
  mac_runs "$sh" fr Français fr-FR o
  mac_runs "$sh" it Italiano it-CH s
  mac_runs "$sh" es Español  es-ES s
done
name_runs bash install-linux.sh
for sh in bash ${DEN_BASH32:-}; do name_runs "$sh" install-macos.command; done

# ---------- 5. the image
filled() {  # filled <file> <key> <language> [<gap> <value>]...: that text with its gaps filled
  local t; t="$(text "$1" "$2" "$3")"; shift 3
  while [ $# -ge 2 ]; do t="${t//\{$1\}/$2}"; shift 2; done
  printf '%s\n' "$t"
}
asked()  { grep -q -x -F -- "docker $1" "$state/calls"; }        # the stand-in docker was asked exactly this
never()  { ! grep -q -E -- "^docker ($1)" "$state/calls"; }      # it was asked nothing that begins with one of these
before() {  # before "<asked>" "<asked>": both were asked, the first one first
  local a b
  a="$(grep -n -x -F -- "docker $1" "$state/calls" | head -1 | cut -d: -f1)"; b="$(grep -n -x -F -- "docker $2" "$state/calls" | head -1 | cut -d: -f1)"
  [ -n "$a" ] && [ -n "$b" ] && [ "$a" -lt "$b" ]
}
said_at() { local at; at="$(grep -n -x -F -- "$(filled "$here/$I" "$1" "$c" "${@:2}")" "$out" | head -1 | cut -d: -f1)"; echo "${at:-0}"; }   # the line of the run that is this text ($I, $c); 0 when it is not said
answers() { "$py" -c 'import sys, urllib.request; urllib.request.urlopen("http://127.0.0.1:%s/" % sys.argv[1], timeout=5)' "$port" 2>/dev/null; }
old_install() {   # old_install <version> <language>: in the pretend home that version is installed and its box runs,
  # as an installer before 0.2.0 left it: the folders it built from (a folder "image" among them), the file that
  # opens the page, a compose.yml with a build, the image den-box:dev beside the version's own, and an .env with
  # three lines that the person wrote
  local f
  mkdir -p "$app/server" "$app/image" "$home/DENMATES/concierge"
  echo x > "$app/server/x"; echo x > "$app/image/entrypoint.sh"; echo x > "$app/Dockerfile"; echo x > "$app/.dockerignore"
  for f in den-open.sh den-open.command; do echo "# the opener of $1" > "$app/$f"; done
  echo "my own" > "$home/DENMATES/concierge/memory.md"
  printf 'services:\n  den:\n    build: .\n    image: den-box:%s\n' "$1" > "$app/compose.yml"
  echo "$1" > "$app/VERSION"
  for f in $SHELLS; do echo "# the file of $1" > "$app/$f"; done
  printf 'DEN_FOLDER=%s\nDEN_PORT=%s\nDEN_LANGUAGE=%s\nDEN_TZ=\nDEN_HOSTS=den.home.example\n# a line of my own\nMY_OWN=two words\n' "$home/DENMATES" "$port" "$2" > "$app/.env"
  printf 'den-box:%s sha256:before\nden-box:dev sha256:dev\n' "$1" > "$state/images"
  ( cd "$app" && world docker compose -p den-box up -d ) >/dev/null 2>&1
  : > "$state/calls"
}
image_runs() {   # image_runs <bash> <linux|macos> <code> <language's name>
  local sh="$1" sys="$2" c="$3" name="$4" I=install-linux.sh U=uninstall-linux.sh tp="$standin:$tools" un="" w first
  # the icon, the file it starts, and the uninstaller's text for a Docker that does not answer
  local ic=.local/share/applications/den.desktop opener=den-open.sh silent=docker_silent
  if [ "$sys" = macos ]; then I=install-macos.command; U=uninstall-macos.command; tp="$standin:$mactools"; un="--yes"; fi
  if [ "$sys" = macos ]; then ic=Desktop/Denmates.command; opener=den-open.command; silent=docker_not_started; fi
  w="$sys, $("$sh" -c 'echo "bash ${BASH_VERSINFO[0]}.${BASH_VERSINFO[1]}"'), $c"
  echo "-- the image: $w"
  shell="$sh"; path="$tp"; mode=ok; computer=C; apple=""; chip=1; display=""; opens=""
  arch=""; store=""; mute=""; pull=""; groups=""; noinspect=""
  first="--yes --no-open --language $name --port $port"   # a first install, said in that language

  # it is in Docker already
  new_home; from="$alone"; echo "den-box:$v $d_amd" > "$state/images"
  play $I $first
  ends 0 "$w: the image is in Docker already";  speaks $I "$c" "$w: the image is in Docker already, said in $name"
  check "$w: it says so, loads nothing, fetches nothing, and starts the box" holds \
    'has "$out" "$(filled "$here/$I" image_there "$c" version "$v")" && never "load|pull" && asked "compose -p den-box up -d"'
  new_home; echo "den-box:$v $i_amd" > "$state/images"
  play $I $first
  ends 0 "$w: the image is in a Docker that keeps its images the older way, under its other id"
  check "$w: nothing is loaded and nothing is fetched" never "load|pull"
  new_home; echo "den-box:$v sha256:another" > "$state/images"
  play $I $first
  ends 1 "$w: another image under this version's name is not taken"
  check "$w: this version's image is asked for by its name, and nothing is started" holds 'asked "pull den-box:$v" && never "compose -p"'

  # its file lies in the folder; then the same version again
  new_home; from="$folder"
  play $I $first
  ends 0 "$w: the image's file lies in the folder";  speaks $I "$c" "$w: the image's file lies in the folder, said in $name"
  check "$w: it is loaded from there before the box is started, and nothing is fetched" holds \
    'before "load -i $folder/$file" "compose -p den-box up -d" && never "pull" && has "$out" "$(filled "$here/$I" image_loading "$c" file "$file")"'
  check "$w: the program folder holds what starts the box, nothing to build it from, and not the image's file" holds \
    'for f in compose.yml VERSION IMAGE README.txt LICENSE THIRD_PARTY.md $I $U; do [ -f "$app/$f" ] || return 1; done; [ ! -e "$app/Dockerfile" ] && [ ! -e "$app/server" ] && [ ! -e "$app/$file" ]'
  check "$w: .env has the installer's five lines, and names no other kind of computer" holds '[ "$(wc -l < "$app/.env")" = 5 ] && line_is "$app/.env" "DEN_PLATFORM="'
  if [ "$sys" = macos ]; then
    check "$w: what the box needs on a Mac beside compose.yml is where Docker reads it" cmp -s "$app/compose.override.yml" "$folder/compose.mac.yml"
  else
    check "$w: what only a Mac needs is not there" holds '[ ! -e "$app/compose.override.yml" ] && [ ! -e "$app/compose.mac.yml" ]'
  fi
  if [ "$sys" = linux ]; then
    check "$w: the menu entry's picture comes from the archive" holds 'line_is "$home/.local/share/applications/den.desktop" "Icon=$app/icon.svg" && cmp -s "$app/icon.svg" "$folder/icon.svg"'
  fi
  cp "$app/.env" "$run/env.was"; : > "$state/calls"
  play $I --yes --no-open
  ends 0 "$w: the same version again";  speaks $I "$c" "$w: the same version again, said in $name"
  check "$w: it says that Denmates is up to date and running" has "$out" "$(filled "$here/$I" up_to_date "$c" version "$v" url "http://localhost:$port")"
  check "$w: nothing is loaded, fetched, started, stopped or removed, and .env is as it was" holds 'never "load|pull|compose -p|rm|stop|image rm|volume" && cmp -s "$app/.env" "$run/env.was"'
  stop_all; : > "$state/calls"
  play $I --yes --no-open
  ends 0 "$w: the same version again, its page silent"
  check "$w: the box is started again and nothing is loaded" holds 'asked "compose -p den-box up -d" && never "load|pull" && has "$out" "$(filled "$here/$I" running "$c" url "http://localhost:$port")"'

  # A first run whose page did not answer made no icon. The file that opens the page waits for the page, not
  # for the port. When the page answers later, the next run is no "same version again": it makes the icon.
  mute="den-box:$v"; new_home
  play $I $first
  ends 1 "$w: a first run whose box opens its port and says nothing";  speaks $I "$c" "$w: the page does not answer, said in $name"
  check "$w: it says that the page does not answer yet, and no icon is made" holds 'has "$out" "$(text "$here/$I" page_silent "$c")" && [ ! -e "$home/$ic" ] && [ -f "$app/$opener" ]'
  rm -f "$state/slept"; path="$counted:$tp"; opens=nopage
  world "$sh" "$app/$opener" > "$run/opener.txt" 2>&1
  path="$tp"; opens=""
  check "$w: the file that opens the page asks the page 120 times, a second apart, though the port is open; then it opens the page all the same" holds \
    '[ "$(grep -c -x 1 "$state/slept")" = 120 ] && has "$run/opener.txt" "$(filled "$here/$I" open_in_browser "$c" url "http://localhost:$port")"'
  mute=""; stop_all; ( cd "$app" && world docker compose -p den-box up -d ) >/dev/null 2>&1; : > "$state/calls"   # later the page answers
  play $I --yes --no-open
  ends 0 "$w: the same version again after that first run, its page answers now";  speaks $I "$c" "$w: the run that makes the icon, said in $name"
  check "$w: it does not say up to date: it goes on as an install and makes the icon" holds \
    '! has "$out" "$(filled "$here/$I" up_to_date "$c" version "$v" url "http://localhost:$port")" && has "$out" "$(filled "$here/$I" running "$c" url "http://localhost:$port")" && [ -f "$home/$ic" ] && never "load|pull"'
  : > "$state/calls"
  play $I --yes --no-open
  check "$w: once more, with the icon there: now it is up to date and nothing is started" holds \
    '[ "$code" = 0 ] && has "$out" "$(filled "$here/$I" up_to_date "$c" version "$v" url "http://localhost:$port")" && never "compose -p"'

  store=old; new_home
  play $I $first
  ends 0 "$w: the image's file lies in the folder, and Docker keeps its images the older way"
  check "$w: the file is loaded, and the image is known by its other id" holds 'before "load -i $folder/$file" "compose -p den-box up -d" && [ "$(cat "$state/images")" = "den-box:$v $i_amd" ]'
  # another Docker may give the loaded image an id that IMAGE does not name: the file's checksum was right and
  # the load worked, so the image under the name is taken
  store=other; new_home
  play $I $first
  ends 0 "$w: the image's file is loaded, and this Docker knows the image by an id that IMAGE does not name"
  check "$w: the image is taken and the box is started from it" holds 'before "load -i $folder/$file" "compose -p den-box up -d" && [ "$(cat "$state/images")" = "den-box:$v sha256:elsewhere" ] && answers'
  store=""; mode=loadlost; new_home
  play $I $first
  ends 1 "$w: Docker says that the file is loaded, and holds no image under the name";  speaks $I "$c" "$w: no image under the name after the load, said in $name"
  check "$w: it says that Denmates could not be loaded, and nothing is started or written" holds 'has "$out" "$(text "$here/$I" image_not_loaded "$c")" && never "compose -p" && [ ! -e "$app" ]'
  mode=ok; store=""

  # its file lies in the folder above, or two above
  new_home; from="$bare"
  play $I $first
  ends 0 "$w: the image's file lies in the folder above"
  check "$w: it is loaded from there" asked "load -i $u/two-files/$file"
  new_home; from="$deep"
  play $I $first
  ends 0 "$w: the image's file lies two folders above"
  check "$w: it is loaded from there" asked "load -i $u/deep/$file"

  # its file is damaged; there is no file and nothing to fetch; the disk is full; Docker cannot read the file
  new_home; from="$broken"
  play $I $first
  ends 1 "$w: the image's file is damaged";  speaks $I "$c" "$w: the image's file is damaged, said in $name"
  check "$w: it says so and names the file" has "$out" "$(filled "$here/$I" image_damaged "$c" file "$broken/$file")"
  check "$w: nothing is loaded, fetched or started, and nothing is written" holds 'never "load|pull|compose -p" && [ ! -e "$app" ] && [ ! -e "$home/DENMATES" ]'
  new_home; from="$alone"
  play $I $first
  ends 1 "$w: no image file, and the image cannot be fetched";  speaks $I "$c" "$w: no image file and no fetch, said in $name"
  check "$w: the image was asked for by its name" asked "pull den-box:$v"
  check "$w: it says which file is missing and where to put it" holds \
    'has "$out" "$(filled "$here/$I" image_missing "$c" file "$file" folder "$alone")" && has "$out" "$(text "$here/$I" again "$c")"'
  check "$w: nothing is started and nothing is written" holds 'never "compose -p" && [ ! -e "$app" ] && [ ! -e "$home/DENMATES" ]'
  mode=pullok; pull="$d_amd"; new_home
  play $I $first
  ends 0 "$w: no image file, the image is fetched by its name"
  check "$w: it is fetched, then the box is started" before "pull den-box:$v" "compose -p den-box up -d"
  pull="sha256:another"; new_home
  play $I $first
  ends 1 "$w: what is fetched under the name is another image"
  check "$w: it is not started" never "compose -p"
  mode=loadfull; pull=""; new_home; from="$folder"
  play $I $first
  ends 1 "$w: the disk is full";  speaks $I "$c" "$w: the disk is full, said in $name"
  check "$w: it says so, and nothing is written" holds 'has "$out" "$(text "$here/$I" disk_full "$c")" && never "compose -p" && [ ! -e "$app" ]'
  mode=loadfail; new_home
  play $I $first
  ends 1 "$w: Docker cannot read the image's file";  speaks $I "$c" "$w: Docker cannot read the file, said in $name"
  check "$w: it says so, under Docker's own line" holds 'has "$out" "$(text "$here/$I" image_not_loaded "$c")" && has "$out" "[stand-in] the file cannot be read as an image" && [ ! -e "$app" ]'
  mode=ok

  # the kind of computer
  arch=aarch64; new_home; from="$folder"
  play $I $first
  ends 0 "$w: an ARM computer, and a version with the image for Intel and AMD only";  speaks $I "$c" "$w: an ARM computer with the Intel image: every line is a text of the table in $name, and none speaks of the chip"
  check "$w: the image for Intel and AMD is loaded, and .env has Docker start it as linux/amd64" holds \
    'asked "load -i $folder/$file" && line_is "$app/.env" "DEN_PLATFORM=linux/amd64" && grep -q "^ *platform: \${DEN_PLATFORM:-}" "$app/compose.yml"'
  from="$arm"
  play $I --yes --no-open
  ends 0 "$w: the same ARM computer, then a version with an image for it"
  check "$w: the ARM image is loaded, and .env names no other kind any more" holds 'asked "load -i $arm/$armfile" && line_is "$app/.env" "DEN_PLATFORM=" && [ "$(grep -c "^DEN_PLATFORM=" "$app/.env")" = 1 ]'
  noinspect=1; new_home; from="$folder"
  play $I $first
  ends 0 "$w: an ARM computer whose Docker lists the image for Intel and AMD, and does not describe it"
  check "$w: the image is loaded and taken, and the box is started" holds 'before "load -i $folder/$file" "compose -p den-box up -d" && asked "image ls --no-trunc --format {{.ID}} den-box:$v"'
  noinspect=""; new_home; from="$alone"
  play $I $first
  ends 1 "$w: an ARM computer, no image file"
  check "$w: the image for Intel and AMD is asked for by its name and its kind" asked "pull --platform linux/amd64 den-box:$v"
  new_home; from="$arm"
  play $I $first
  ends 0 "$w: an ARM computer, and a version with an image for it"
  check "$w: the ARM image is loaded, and .env names no other kind" holds 'asked "load -i $arm/$armfile" && line_is "$app/.env" "DEN_PLATFORM="'
  arch=""; new_home
  play $I $first
  ends 0 "$w: an Intel or AMD computer, and a version with both images"
  check "$w: the image for Intel and AMD is loaded" asked "load -i $arm/$file"
  new_home; from="$armonly"
  play $I $first
  ends 1 "$w: an Intel or AMD computer, and a version with an image for ARM only";  speaks $I "$c" "$w: nothing for this chip, said in $name"
  check "$w: it says that this version has nothing for this chip, and nothing is loaded, fetched or started" holds \
    'has "$out" "$(filled "$here/$I" not_for_chip "$c" chip amd64)" && never "load|pull|compose -p"'
  arch=none; from="$folder"
  if [ "$sys" = macos ]; then
    chip=1; new_home
    play $I $first
    ends 0 "$w: Docker does not tell the kind, the Mac says a chip from Apple"
    check "$w: it is taken for an ARM computer" holds 'asked "load -i $folder/$file" && line_is "$app/.env" "DEN_PLATFORM=linux/amd64"'
    chip=0; new_home
    play $I $first
    ends 0 "$w: Docker does not tell the kind, the Mac says a chip from Intel"
    check "$w: it is taken for an Intel computer" holds 'asked "load -i $folder/$file" && line_is "$app/.env" "DEN_PLATFORM="'
    chip=1
  else
    path="$armself:$tp"; new_home
    play $I $first
    ends 0 "$w: Docker does not tell the kind, the computer says aarch64"
    check "$w: it is taken for an ARM computer" holds 'asked "load -i $folder/$file" && line_is "$app/.env" "DEN_PLATFORM=linux/amd64"'
    path="$tp"
  fi
  arch=""

  # an update from a version before 0.2.0, whose new page answers
  new_home; from="$folder"; old_install 0.1.9 "$name"; echo "# my own" > "$app/compose.override.yml"
  play $I --yes --no-open
  ends 0 "$w: an update from a version before";  speaks $I "$c" "$w: an update, said in $name"
  check "$w: it says that Mates and settings stay before it loads anything, and at the end that they are there, in place of the words about a first start" holds \
    '[ "$(said_at update_keeps)" -gt 0 ] && [ "$(said_at update_keeps)" -lt "$(said_at image_loading file "$file")" ] && [ "$(said_at update_done version "$v")" -gt "$(said_at running url "http://localhost:$port")" ] && [ "$(said_at first_start)" = 0 ]'
  check "$w: the new image is loaded, then the box is started from it" holds 'before "load -i $folder/$file" "compose -p den-box up -d" && [ "$(cat "$state/box")" = "den-box:$v" ]'
  check "$w: the images before are removed, and only after the start" holds \
    'before "compose -p den-box up -d" "image rm den-box:0.1.9" && before "compose -p den-box up -d" "image rm den-box:dev" && [ "$(cat "$state/images")" = "den-box:$v $d_amd" ]'
  check "$w: the program folder is the new version's; what the version before built from is gone, and nothing is kept for going back" holds \
    '[ "$(cat "$app/VERSION")" = "$v" ] && cmp -s "$app/compose.yml" "$folder/compose.yml" && cmp -s "$app/$I" "$folder/$I" && [ ! -e "$app/server" ] && [ ! -e "$app/image" ] && [ ! -e "$app/Dockerfile" ] && [ ! -e "$app/.dockerignore" ] && [ ! -e "$app/before" ]'
  check "$w: the file IMAGE is in the program folder, and the file that opens the page is the new one, which waits for the page" holds \
    'cmp -s "$app/IMAGE" "$folder/IMAGE" && line_is "$app/$opener" "waits $port 120" && grep -q "^page_answers ()" "$app/$opener"'
  check "$w: the volume and the Mates' folder stay" holds 'never "volume rm" && [ -e "$state/volume" ] && [ "$(cat "$home/DENMATES/concierge/memory.md")" = "my own" ]'
  check "$w: a compose.override.yml of the person's own stays as it was" line_is "$app/compose.override.yml" "# my own"
  check "$w: .env keeps the three lines the person wrote, as they were" holds \
    'line_is "$app/.env" "DEN_HOSTS=den.home.example" && line_is "$app/.env" "# a line of my own" && line_is "$app/.env" "MY_OWN=two words"'
  check "$w: .env has each of the installer's five lines once, and nothing else" holds \
    '[ "$(wc -l < "$app/.env")" = 8 ] && for k in DEN_FOLDER DEN_PORT DEN_LANGUAGE DEN_TZ DEN_PLATFORM; do [ "$(grep -c "^$k=" "$app/.env")" = 1 ] || return 1; done'

  new_home; old_install 0.1.9 "$name"
  sed -i 's|image: den-box:0.1.9|image: elsewhere.example/den:0.1.9|' "$app/compose.yml"
  printf 'elsewhere.example/den:0.1.9 sha256:before\nden-box:dev sha256:dev\n' > "$state/images"; echo "elsewhere.example/den:0.1.9" > "$state/box"
  play $I --yes --no-open
  ends 0 "$w: an update from a version whose image had another name"
  check "$w: that image is removed too, after the start" holds 'before "compose -p den-box up -d" "image rm elsewhere.example/den:0.1.9" && [ "$(cat "$state/images")" = "den-box:$v $d_amd" ]'

  # an update whose new page does not answer: the version before runs again
  mute="den-box:$v"; new_home; old_install 0.1.9 "$name"; cp "$app/.env" "$run/env.before"
  play $I --yes --no-open
  ends 1 "$w: an update whose new page does not answer";  speaks $I "$c" "$w: the version before runs again, said in $name"
  check "$w: it says that the version before runs again, and where the reason is written" holds \
    'has "$out" "$(filled "$here/$I" update_back "$c" url "http://localhost:$port")" && has "$out" "$(filled "$here/$I" update_why "$c" file "$app/update-failed.txt")"'
  check "$w: the new box was started, then the one before, and nothing was built" holds 'before "compose -p den-box up -d" "compose -p den-box up -d --no-build" && never "build|compose.* --build"'
  check "$w: the box runs from the image before, which was not removed, and its page answers" holds '[ "$(cat "$state/box")" = "den-box:0.1.9" ] && never "image rm den-box:(0.1.9|dev)" && answers'
  check "$w: the new image went as it came" holds 'asked "image rm den-box:$v" && [ "$(cat "$state/images")" = "$(printf "den-box:0.1.9 sha256:before\nden-box:dev sha256:dev")" ]'
  check "$w: the program folder is the version before's again" holds \
    '[ "$(cat "$app/VERSION")" = 0.1.9 ] && grep -q "image: den-box:0.1.9" "$app/compose.yml" && [ "$(cat "$app/$I")" = "# the file of 0.1.9" ] && [ -d "$app/server" ] && [ ! -e "$app/IMAGE" ] && [ ! -e "$app/before" ]'
  check "$w: the box's last lines are in the file it names" has "$app/update-failed.txt" "[stand-in] the last lines of the box"
  check "$w: .env keeps the lines the person wrote" holds 'line_is "$app/.env" "DEN_HOSTS=den.home.example" && line_is "$app/.env" "# a line of my own" && line_is "$app/.env" "MY_OWN=two words"'
  check "$w: .env and the file that opens the page are the version before's again, byte for byte" holds 'cmp -s "$app/.env" "$run/env.before" && [ "$(cat "$app/$opener")" = "# the opener of 0.1.9" ]'
  if [ "$sys" = macos ]; then
    check "$w: what the version before did not have beside its compose.yml is gone again" holds '[ ! -e "$app/compose.override.yml" ] && [ ! -e "$app/compose.mac.yml" ]'
    check "$w: the folder image went before the new files were copied (on a Mac its name is the name of the file IMAGE), and the version before runs without it" holds '[ ! -e "$app/image" ] && [ -d "$app/server" ]'
  else
    check "$w: the folder image of the version before is still there" test -f "$app/image/entrypoint.sh"
  fi
  # the same, with the update given another port: the version before answers on its own port again
  new_home; old_install 0.1.9 "$name"; cp "$app/.env" "$run/env.before"
  play $I --yes --no-open --port "$port2"
  ends 1 "$w: an update given another port, whose new page does not answer";  speaks $I "$c" "$w: the version before runs again on its port, said in $name"
  check "$w: .env is the version before's again, that version answers on its own port, and that address is named" holds \
    'cmp -s "$app/.env" "$run/env.before" && answers && has "$out" "$(filled "$here/$I" update_back "$c" url "http://localhost:$port")" && ! has "$out" "localhost:$port2"'
  if [ "$sys" = linux ]; then
    # an update that gives ~/DEN its new name, and whose new page does not answer: the name stays, and .env says so
    new_home; old_install 0.1.9 "$name"
    mv "$home/DENMATES" "$home/DEN"; sed -i "s|^DEN_FOLDER=.*|DEN_FOLDER=$home/DEN|" "$app/.env"
    play $I --yes --no-open
    ends 1 "$w: an update that renames ~/DEN, whose new page does not answer";  speaks $I "$c" "$w: the folder's new name and the version before, said in $name"
    check "$w: the version before runs again with the Mates' folder under its new name, and .env is as before but for that line" holds \
      'answers && line_is "$app/.env" "DEN_FOLDER=$home/DENMATES" && [ "$(grep -c "^DEN_FOLDER=" "$app/.env")" = 1 ] && [ "$(wc -l < "$app/.env")" = 7 ] && ! grep -q "^DEN_PLATFORM=" "$app/.env" && [ "$(cat "$home/DENMATES/concierge/memory.md")" = "my own" ] && [ ! -e "$home/DEN" ]'
  fi
  mute=""
  play $I --yes --no-open
  ends 0 "$w: the same update again, with a new version that starts"
  check "$w: now the images before are removed, and the file with the reason too" holds '[ "$(cat "$state/images")" = "den-box:$v $d_amd" ] && [ ! -e "$app/update-failed.txt" ]'

  # the version after this one over this one, both with an image built once
  new_home; from="$folder"
  play $I $first
  from="$next"; : > "$state/calls"
  play $I --yes --no-open
  ends 0 "$w: the next version over this one"
  check "$w: its image is loaded, the box is started from it, then this version's image is removed" holds \
    'before "load -i $next/$nextfile" "compose -p den-box up -d" && before "compose -p den-box up -d" "image rm den-box:$v" && [ "$(cat "$state/images")" = "den-box:$nextv $d_next" ] && [ "$(cat "$app/VERSION")" = "$nextv" ]'
  new_home; from="$folder"
  play $I $first
  from="$next"; mute="den-box:$nextv"; : > "$state/calls"
  play $I --yes --no-open
  ends 1 "$w: the next version over this one, and its page does not answer"
  check "$w: this version runs again, with its own files, and its image is the only one left" holds \
    '[ "$(cat "$state/box")" = "den-box:$v" ] && answers && cmp -s "$app/IMAGE" "$folder/IMAGE" && cmp -s "$app/compose.yml" "$folder/compose.yml" && [ "$(cat "$app/VERSION")" = "$v" ] && [ "$(cat "$state/images")" = "den-box:$v $d_amd" ]'
  check "$w: it says so" has "$out" "$(filled "$here/$I" update_back "$c" url "http://localhost:$port")"
  mute=""

  # the uninstaller: every image of the box goes, and it says what it leaves
  new_home; from="$folder"
  play $I $first
  printf 'den-box:0.1.9 sha256:before\nden-box:dev sha256:dev\n' >> "$state/images"; : > "$state/calls"
  groups="docker"
  play $U $un
  ends 0 "$w: uninstall";  speaks $U "$c" "$w: uninstall, said in $name"
  check "$w: every image of the box is removed: this version's, the one before, and den-box:dev" holds \
    'asked "image rm den-box:$v" && asked "image rm den-box:0.1.9" && asked "image rm den-box:dev" && [ ! -s "$state/images" ]'
  check "$w: it says what it leaves: the Mates' folder, the sign-ins, Docker, the unpacked folder, the device in Tailscale's list" holds \
    'has "$out" "  - $(filled "$here/$U" left_mates "$c" folder "$home/DENMATES")" && has "$out" "  - $(text "$here/$U" left_keys "$c")" && has "$out" "  - $(text "$here/$U" left_docker "$c")" && has "$out" "  - $(text "$here/$U" left_folder "$c")" && has "$out" "$(text "$here/$U" tailscale_note "$c")"'
  check "$w: the program folder is gone, the Mates' folder is kept" holds '[ ! -e "$app" ] && [ -d "$home/DENMATES" ]'
  if [ "$sys" = linux ]; then
    check "$w: it names the group docker, and the line that takes the user out of it" has "$out" "  - $(filled "$here/$U" left_group "$c" user tester)"
    groups=""; new_home
    play $I $first
    play $U
    check "$w: a user outside the group docker is told nothing about it" holds '[ "$code" = 0 ] && ! grep -q "gpasswd" "$out"'
  fi
  # where Docker does not answer, where the box stays in Docker, where the sign-ins cannot be deleted: the
  # uninstaller says so, and says nothing that is not true
  groups=""; new_home
  play $I $first
  mode=stopped; : > "$state/calls"
  play $U $un
  ends 1 "$w: uninstall, Docker does not answer";  speaks $U "$c" "$w: uninstall, Docker does not answer, said in $name"
  check "$w: it says so, does not say that Denmates is removed, and removes nothing: no box, no image, no sign-in, not the program, not the icon" holds \
    'has "$out" "$(text "$here/$U" "$silent" "$c")" && ! has "$out" "$(text "$here/$U" removed "$c")" && never "rm |compose|image rm|volume rm" && [ -f "$app/compose.yml" ] && [ -f "$home/$ic" ] && [ -e "$state/volume" ]'
  mode=stuck; : > "$state/calls"
  play $U $un
  ends 1 "$w: uninstall, the box stays in Docker";  speaks $U "$c" "$w: uninstall, the box stays in Docker, said in $name"
  check "$w: it says so, does not say that Denmates is removed, and removes nothing more: no image, no sign-in, not the program, not the icon" holds \
    'has "$out" "$(text "$here/$U" box_not_removed "$c")" && ! has "$out" "$(text "$here/$U" removed "$c")" && never "image rm|volume rm" && [ -f "$app/compose.yml" ] && [ -f "$home/$ic" ] && [ -e "$state/volume" ]'
  mode=keepvolume; : > "$state/calls"
  play $U --all $un
  ends 0 "$w: uninstall with --all, the sign-ins cannot be deleted";  speaks $U "$c" "$w: the sign-ins cannot be deleted, said in $name"
  check "$w: it was asked to delete them, and names them as not deleted, not as kept for a new install" holds \
    'asked "volume rm den-box-home" && [ -e "$state/volume" ] && has "$out" "  - $(text "$here/$U" left_keys_failed "$c")" && ! has "$out" "$(text "$here/$U" left_keys "$c")" && ! has "$out" "$(text "$here/uninstall-linux.sh" keys_deleted "$c")"'
  mode=ok; new_home
  play $I $first
  echo "DEN_IMAGE=registry.example:5000/den/den-box:9.9" > "$app/IMAGE"
  printf 'registry.example:5000/den/den-box:9.9 sha256:r1\nregistry.example:5000/den/den-box:9.8 sha256:r2\nden-box-of-another:1 sha256:x\n' >> "$state/images"
  play $U $un
  check "$w: uninstall where the image has a registry's name: every version under that name goes, another's image stays" holds \
    '[ "$code" = 0 ] && [ "$(cat "$state/images")" = "den-box-of-another:1 sha256:x" ]'
}

# The real old archives, as people have them, and this version over them. The old installer runs with its own
# file IMAGE; its image is "in Docker already", so that no large file is needed.
old_archives="${DEN_OLD_ARCHIVES:-$here/dist}"
if [ ! -d "$old_archives" ]; then   # in a git worktree dist/ lies in the first checkout
  old_archives="$(dirname "$(git -C "$here" rev-parse --path-format=absolute --git-common-dir 2>/dev/null || echo /-/-)")/apps/den/dist"
fi
anew_runs() {   # anew_runs <bash> <linux|macos> <code> <language's name>: keep what is there, or start anew
  local sh="$1" sys="$2" c="$3" name="$4" I=install-linux.sh tp="$standin:$tools" w a
  if [ "$sys" = macos ]; then I=install-macos.command; tp="$standin:$mactools"; fi
  w="$sys, $("$sh" -c 'echo "bash ${BASH_VERSINFO[0]}.${BASH_VERSINFO[1]}"'), $c, keep or anew"
  echo "-- $w"
  shell="$sh"; path="$tp"; mode=ok; computer=C; apple=""; chip=1; display=""; opens=""; from="$folder"
  arch=""; store=""; mute=""; pull=""; groups=""; noinspect=""
  mine() { [ "$(cat "$1/concierge/memory.md" 2>/dev/null)" = "my own" ]; }
  is_kept() { mine "$home/DENMATES" && [ -z "$(ls -d "$home"/DENMATES-* 2>/dev/null)" ] && [ -e "$state/volume" ] && never "volume rm|rm -f"; }

  # nothing is there yet: nothing is asked about it
  new_home; typed "$name||" $I --no-open --port "$port"
  ends 0 "$w: a first install";  check "$w: a first install asks nothing about Mates" holds '! has "$out" "$(filled "$here/$I" choice_keep "$c")"'
  # 1, Enter and anything but 2 keep what is there; so does a run without a keyboard, which is not asked
  for a in 1 "" x; do
    new_home; old_install 0.2.0 "$name"; typed "$a||" $I --no-open
    ends 0 "$w: \"$a\" typed";  speaks $I "$c" "$w: the question, and \"$a\" typed, said in $name"
    check "$w: \"$a\" typed: it was asked, everything is kept, and it says so" holds \
      'has "$out" "$(filled "$here/$I" there_already "$c" folder "$home/DENMATES")" && is_kept && has "$out" "$(filled "$here/$I" update_done "$c" version "$v")" && line_is "$app/.env" "MY_OWN=two words"'
  done
  new_home; old_install 0.2.0 "$name"; play $I --yes --no-open
  ends 0 "$w: --yes";  check "$w: --yes is not asked and keeps everything" holds '! has "$out" "$(filled "$here/$I" choice_ask "$c")" && is_kept'
  # 2 starts anew: the folder is put aside whole, the volume goes after the folder and before the start
  new_home; old_install 0.2.0 "$name"; typed "2|||" $I --no-open
  ends 0 "$w: 2 typed";  speaks $I "$c" "$w: 2 typed, said in $name"
  check "$w: 2 typed: the old folder lies whole beside the new one, and the new one is empty" holds \
    'mine "$home/DENMATES-$(date +%Y-%m-%d)" && [ -d "$home/DENMATES" ] && [ -z "$(ls -A "$home/DENMATES")" ] && has "$out" "$(filled "$here/$I" put_aside "$c" folder "$home/DENMATES-$(date +%Y-%m-%d)")"'
  check "$w: 2 typed: the box and its volume went before the new start" holds 'before "stop den-box" "rm -f den-box" && before "rm -f den-box" "volume rm den-box-home" && before "volume rm den-box-home" "compose -p den-box up -d"'
  check "$w: 2 typed: it says that it starts anew, and nowhere that something stays" holds \
    'has "$out" "$(filled "$here/$I" starts_anew "$c")" && has "$out" "$(filled "$here/$I" first_start "$c")" && ! has "$out" "$(filled "$here/$I" update_keeps "$c")" && ! has "$out" "$(filled "$here/$I" update_done "$c" version "$v")"'
  check "$w: 2 typed: the language was asked again and Enter kept it; the port and the person's own lines are as before" holds \
    'has "$out" "$(filled "$here/$I" language_ask "$c")" && line_is "$app/.env" "DEN_LANGUAGE=$name" && line_is "$app/.env" "DEN_PORT=$port" && line_is "$app/.env" "MY_OWN=two words" && line_is "$app/.env" "DEN_FOLDER=$home/DENMATES"'
  # the same version runs already: 2 starts anew too, a second time on one day under a name of its own
  mkdir -p "$home/DENMATES/concierge"; echo "my own" > "$home/DENMATES/concierge/memory.md"; : > "$state/calls"
  play $I --yes --new --no-open
  ends 0 "$w: --yes --new over the same version"
  check "$w: --yes --new: a second folder is put aside beside the first" holds \
    'mine "$home/DENMATES-$(date +%Y-%m-%d)" && mine "$home/DENMATES-$(date +%Y-%m-%d)-2" && [ -z "$(ls -A "$home/DENMATES")" ] && asked "volume rm den-box-home"'
  # the folder cannot be renamed: nothing is changed, and the box is started again
  new_home; old_install 0.2.0 "$name"; cp -p "$app/.env" "$run/env.was"; chmod a-w "$home"
  play $I --yes --new --no-open; chmod u+w "$home"
  ends 1 "$w: a folder that cannot be renamed";  speaks $I "$c" "$w: a folder that cannot be renamed, said in $name"
  check "$w: a folder that cannot be renamed: all is as it was, and the box is started again" holds \
    'is_kept && cmp -s "$app/.env" "$run/env.was" && [ "$(cat "$app/VERSION")" = 0.2.0 ] && asked "start den-box" && has "$out" "$(filled "$here/$I" not_aside "$c" folder "$home/DENMATES")"'
  # the volume cannot be deleted: it says so, with the line to type
  new_home; old_install 0.2.0 "$name"; mode=keepvolume; play $I --yes --new --no-open; mode=ok
  ends 0 "$w: a volume that stays";  speaks $I "$c" "$w: a volume that stays, said in $name"
  check "$w: a volume that stays: it says so" has "$out" "$(filled "$here/$I" signins_stay "$c")"
  if [ "$sys" = linux ]; then   # Mates that still live in ~/DEN
    new_home; old_install 0.2.0 "$name"; mv "$home/DENMATES" "$home/DEN"; sed -i "s|^DEN_FOLDER=.*|DEN_FOLDER=$home/DEN|" "$app/.env"
    play $I --yes --new --no-open
    ends 0 "$w: anew from ~/DEN"
    check "$w: anew from ~/DEN: that folder is put aside, and the new one is DENMATES" holds 'mine "$home/DEN-$(date +%Y-%m-%d)" && [ ! -e "$home/DEN" ] && line_is "$app/.env" "DEN_FOLDER=$home/DENMATES"'
  fi
}
over_old() {   # over_old <bash> <linux|macos> <old version>
  local sh="$1" sys="$2" was="$3" I=install-linux.sh c=de w down new d_was mates override opener=den-open.sh ic=.local/share/applications/den.desktop
  shell="$sh"; path="$standin:$tools"; mode=ok; computer=C; apple="en-US"; chip=1; display=""; opens=""; arch=""; store=""; mute=""; pull=""; noinspect=""
  if [ "$sys" = macos ]; then I=install-macos.command; path="$standin:$mactools"; opener=den-open.command; ic=Desktop/Denmates.command; fi
  w="$sys, $("$sh" -c 'echo "bash ${BASH_VERSINFO[0]}.${BASH_VERSINFO[1]}"'), $was"
  echo "-- this version over the real $was: $sys"
  the_old() {   # the old version installed from its own archive in ~/Downloads, in use, with what a person adds
    new_home; down="$home/Downloads"; mkdir -p "$down"; tar -xzf "$old_archives/den-$was.tar.gz" -C "$down"
    d_was="$(sed -n 's/^DEN_IMAGE_AMD64_DIGEST=//p' "$down/den/IMAGE")"; echo "den-box:$was $d_was" > "$state/images"
    mates="$home/Meine Mates"; from="$down/den"
    play $I --yes --no-open --language Deutsch --port "$port" --folder "$mates"
    ends 0 "$w: the old installer, from its own archive"
    mkdir -p "$mates/concierge"; echo "my own" > "$mates/concierge/memory.md"
    printf 'DEN_HOSTS=den.home.example\n# a line of my own\n' >> "$app/.env"
    if [ -n "$override" ]; then printf '%s\n' "$override" > "$app/compose.override.yml"; fi
    rm -rf "$run/app.was"; cp -a "$app" "$run/app.was"; cp "$home/$ic" "$run/icon.was"; : > "$state/calls"
    # The new archive is unpacked where the old one was. tar lays it over the folder "den" that is there; a Mac's
    # double click makes a folder "den 2" beside it.
    cp "$packed/dist/den-$v-linux-amd64.tar.gz" "$down/denmates-$sys.tar.gz"; new="$down/den"
    if [ "$sys" = macos ]; then new="$down/den 2"; mkdir "$new"; tar -xzf "$down/denmates-$sys.tar.gz" -C "$new" --strip-components=1
    else tar -xzf "$down/denmates-$sys.tar.gz" -C "$down"; fi
    from="$new"
  }
  override=""; the_old
  play $I --yes --no-open
  ends 0 "$w: this version over it";  speaks $I $c "$w: this version over it, said in the language of before"
  check "$w: Mates and settings stay: said before the image is loaded, and again at the end" holds \
    '[ "$(said_at update_keeps)" -gt 0 ] && [ "$(said_at update_keeps)" -lt "$(said_at image_loading file "$file")" ] && [ "$(said_at update_done version "$v")" -gt 0 ] && [ "$(said_at first_start)" = 0 ]'
  check "$w: .env is as it was: the folder, the port, the language, the time zone and the person's own lines" holds 'cmp -s <(sort "$app/.env") <(sort "$run/app.was/.env") && line_is "$app/.env" "DEN_FOLDER=$home/Meine Mates" && line_is "$app/.env" "DEN_HOSTS=den.home.example"'
  check "$w: the box runs from the new image, its page answers on the port of before, and the volume stays" holds '[ "$(cat "$state/box")" = "den-box:$v" ] && answers && never "volume rm" && [ -e "$state/volume" ]'
  check "$w: the old image goes, and only after the start" holds 'before "compose -p den-box up -d" "image rm den-box:$was" && [ "$(cat "$state/images")" = "den-box:$v $d_amd" ]'
  check "$w: the Mates' folder is where it was, with what is in it, and no other is made" holds '[ "$(cat "$mates/concierge/memory.md")" = "my own" ] && [ ! -e "$home/DENMATES" ]'
  check "$w: the program folder has this version's files and none kept for going back" holds 'for f in compose.yml VERSION IMAGE README.txt "$I"; do cmp -s "$app/$f" "$folder/$f" || return 1; done; [ ! -e "$app/before" ]'
  check "$w: the icon is there and opens the page at the port of before" holds '[ -f "$home/$ic" ] && line_is "$app/$opener" "waits $port 120"'
  if [ "$sys" = macos ]; then
    check "$w: what a Mac needs beside compose.yml is there now, where there was none" holds '[ ! -e "$run/app.was/compose.override.yml" ] && cmp -s "$app/compose.override.yml" "$folder/compose.mac.yml"'
    override="# my own"; the_old
    play $I --yes --no-open
    check "$w: a compose.override.yml of the person's own stays as it was" holds '[ "$code" = 0 ] && [ "$(cat "$app/compose.override.yml")" = "# my own" ]'
    override=""
  fi
  the_old; mute="den-box:$v"
  play $I --yes --no-open
  ends 1 "$w: this version over it, and the new page does not answer";  speaks $I $c "$w: the version before runs again, said in the language of before"
  check "$w: every file of the program folder is the old one's again, .env and compose.yml among them, and so is the icon" holds \
    'rm "$app/update-failed.txt" && diff -r "$app" "$run/app.was" && cmp -s "$home/$ic" "$run/icon.was"'
  check "$w: the old version runs from its own image and answers, and the new image is gone" holds '[ "$(cat "$state/box")" = "den-box:$was" ] && answers && [ "$(cat "$state/images")" = "den-box:$was $d_was" ]'
  mute=""
}

# a Mac without Docker Desktop (the runs of part 4 that need the helpers above)
if [ -e /usr/local/bin/docker ] || [ -e /opt/homebrew/bin/docker ] || [ -e /Applications/Docker.app/Contents/Resources/bin/docker ]; then
  echo "note  a real docker lies where the macOS files look for it: the runs that fetch Docker Desktop are left out"
else
  for sh in bash ${DEN_BASH32:-}; do
    docker_runs "$sh" en English  en-US y
    docker_runs "$sh" de Deutsch  de-CH j
    docker_runs "$sh" fr Français fr-FR o
    docker_runs "$sh" it Italiano it-CH s
    docker_runs "$sh" es Español  es-ES s
  done
fi

echo "== 5. the image"
for l in "en English" "de Deutsch" "fr Français" "it Italiano" "es Español"; do
  image_runs bash linux ${l% *} "${l#* }"
  anew_runs bash linux ${l% *} "${l#* }"
done
for sh in bash ${DEN_BASH32:-}; do
  for l in "en English" "de Deutsch" "fr Français" "it Italiano" "es Español"; do
    image_runs "$sh" macos ${l% *} "${l#* }"
    anew_runs "$sh" macos ${l% *} "${l#* }"
  done
done
# compose.override.yml on a Mac, from this version to the next: ours follows, also on the way back; one that the
# person changed is the person's
shell=bash; path="$standin:$mactools"; mode=ok; computer=C; apple="en-US"; chip=1; arch=""; store=""; mute=""
echo "# the next version's" >> "$next/compose.mac.yml"
for what in ours changed back; do
  new_home; from="$folder"
  play install-macos.command --yes --no-open --language English --port "$port"
  if [ "$what" = changed ]; then echo "# a line of my own" >> "$app/compose.override.yml"; fi
  cp "$app/compose.override.yml" "$run/override.was"
  if [ "$what" = back ]; then mute="den-box:$nextv"; fi
  from="$next"; play install-macos.command --yes --no-open
  case "$what" in
    ours)    check "macos, the next version: our compose.override.yml is the next version's" holds '[ "$code" = 0 ] && cmp -s "$app/compose.override.yml" "$next/compose.mac.yml"' ;;
    changed) check "macos, the next version: a compose.override.yml that the person changed stays as it was" holds '[ "$code" = 0 ] && cmp -s "$app/compose.override.yml" "$run/override.was"' ;;
    back)    check "macos, the next version does not answer: our compose.override.yml is this version's again" holds '[ "$code" = 1 ] && cmp -s "$app/compose.override.yml" "$run/override.was" && cmp -s "$app/compose.override.yml" "$app/compose.mac.yml"' ;;
  esac
  mute=""
done

echo "== 5b. over the real old versions"
for was in 0.2.0-e33e8f2 0.3.1; do
  if [ ! -f "$old_archives/den-$was.tar.gz" ]; then echo "note  $old_archives/den-$was.tar.gz is not here: this version over the real $was is not tried"; continue; fi
  over_old bash linux "$was"
  for sh in bash ${DEN_BASH32:-}; do over_old "$sh" macos "$was"; done
done
stop_all
# a word of its own, not a part of a path: the scratch folder may have "build" in its name
check "no run asked Docker to build anything ($(wc -l < "$calls") things were asked of it)" holds '! grep -v -e " --no-build\$" "$calls" | grep -q -E "(^| )(build|buildx|builder|bake|--build)( |\$)" && grep -q -e " --no-build\$" "$calls"'
for f in install-linux.sh install-macos.command; do
  check "$f builds nothing and needs no Dockerfile" holds '! code "$here/$f" | grep -v -e "--no-build" -e "rm -rf .*Dockerfile" | grep -q -E -e "--build|docker build|buildx|Dockerfile"'
done
for f in install-windows.bat install/install-windows.ps1; do
  check "$f builds nothing and needs no Dockerfile" holds '! grep -v -e "^ *#" -e "^rem " -e "--no-build" -e "foreach (\$f in \"Dockerfile\"" "$win/$f" | grep -q -E -e "--build|docker build|buildx|Dockerfile"'
done
for f in $SHELLS $WTEXTS; do
  check "$f: no text speaks of building, of a base image or of a build cache" holds '! table "$here/$f" | grep -q -i -E "build|bauen|gebaut|constru|costrui|compil|base image|cache"'
done
# the three installers do the same with the image, under the same names for what they say
for k in step_image not_for_chip image_there image_loading image_fetching image_damaged image_missing image_not_loaded disk_full up_to_date update_keeps update_done update_back update_why; do
  check "the three installers have the text $k" holds 'defined "$here/install-linux.sh" | grep -q -x "$k" && defined "$here/install-macos.command" | grep -q -x "$k" && defined "$here/$WTEXTS" | grep -q -x "$k"'
done
own='^(DEN_FOLDER|DEN_PORT|DEN_LANGUAGE|DEN_TZ|DEN_PLATFORM)='
check "the three installers write the same five lines of their own into .env, and keep every other line" holds \
  'grep -q -F "grep -v -E '"'"'$own'"'"' \"\$OLDENV\"" "$here/install-linux.sh" && grep -q -F "grep -v -E '"'"'$own'"'"' \"\$OLDENV\"" "$here/install-macos.command" && grep -q -F "\$EnvOwn   = \"DEN_FOLDER\", \"DEN_PORT\", \"DEN_LANGUAGE\", \"DEN_TZ\", \"DEN_PLATFORM\"" "$win/install/install-windows.ps1" && grep -q -F "if (\$EnvOwn -notcontains \$l.Split(\"=\")[0]) { \$EnvLines += \$l }" "$win/install/install-windows.ps1"'
stop_all

echo "== 6. the wait, the files that open the page, and what is read from the lines"
# The wait counts seconds, not tries. A port that accepts and never answers holds one try for five seconds:
# "waits <port> 3" must end after that one try, about six seconds, and not after three tries, eighteen. On a
# closed port a try takes a second: "waits <port> 2" ends after two. Tried with the real "sleep" and each
# installer's own two functions, all at the same time.
cat > "$run/waits.sh" <<'WAITS'
# waits.sh <installer> <port> <seconds>: prints "yes" or "no", and the seconds it took
eval "$(sed -n '/^page_answers() {/,/^}/p; /^waits() {/,/^}/p' "$1")"
SECONDS=0
if waits "$2" "$3"; then echo "yes $SECONDS"; else echo "no $SECONDS"; fi
WAITS
"$py" -c 'import socket, sys
s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen(64)
open(sys.argv[1], "w").write("%d\n" % s.getsockname()[1])
held = []
while True:
    held.append(s.accept()[0])' "$run/mute.port" >/dev/null 2>&1 &
mutepid=$!
i=0; while [ "$i" -lt 100 ] && [ ! -s "$run/mute.port" ]; do sleep 0.05; i=$((i + 1)); done
tried="bash:install-linux.sh bash:install-macos.command"
if [ -n "${DEN_BASH32:-}" ]; then tried="$tried $DEN_BASH32:install-macos.command"; fi
i=0; waiting=""
for pair in $tried; do
  i=$((i + 1))
  "${pair%%:*}" "$run/waits.sh" "$here/${pair#*:}" "$(cat "$run/mute.port")" 3 > "$run/waits.mute.$i" 2>&1 & waiting="$waiting $!"
  "${pair%%:*}" "$run/waits.sh" "$here/${pair#*:}" "$port2" 2 > "$run/waits.closed.$i" 2>&1 & waiting="$waiting $!"
done
wait $waiting
kill "$mutepid" 2>/dev/null
took() {    # took <file> <answer> <least> <most>: the file says that answer, after that many seconds
  local a="" s=""
  read -r a s < "$1"
  case "$s" in ""|*[!0-9]*) return 1 ;; esac
  [ "$a" = "$2" ] && [ "$s" -ge "$3" ] && [ "$s" -le "$4" ]
}
i=0
for pair in $tried; do
  i=$((i + 1)); w="${pair#*:} under $("${pair%%:*}" -c 'echo "bash ${BASH_VERSINFO[0]}.${BASH_VERSINFO[1]}"')"
  check "$w: three seconds for a page that takes the question and never answers are over after one try, not after three ($(cat "$run/waits.mute.$i"))" took "$run/waits.mute.$i" no 3 12
  check "$w: two seconds for a closed port are two seconds ($(cat "$run/waits.closed.$i"))" took "$run/waits.closed.$i" no 2 4
done
# The wait for a Docker Desktop that was just installed counts seconds too. "docker_waits 4" against a Docker
# that says no at once ends after four seconds; against one that takes three seconds to say no it ends after
# the first try and its wait, about five seconds, and not after two tries, ten; and it ends at once when
# Docker answers. Tried with the real "sleep", all at the same time.
cat > "$run/dwaits.sh" <<'WAITS'
# dwaits.sh <installer> <seconds>: prints "yes" or "no", and the seconds it took
eval "$(sed -n '/^docker_ok() {/p; /^docker_waits() {/,/^}/p' "$1")"
SECONDS=0
if docker_waits "$2"; then echo "yes $SECONDS"; else echo "no $SECONDS"; fi
WAITS
mkdir -p "$run/dno" "$run/dslow" "$run/dsoon"
printf '#!/bin/sh\nexit 1\n' > "$run/dno/docker"
printf '#!/bin/sh\n%s 3\nexit 1\n' "$realsleep" > "$run/dslow/docker"
printf '#!/bin/sh\n[ -e "$0.asked" ] && exit 0\n: > "$0.asked"\nexit 1\n' > "$run/dsoon/docker"
chmod +x "$run/dno/docker" "$run/dslow/docker" "$run/dsoon/docker"
i=0; waiting=""
for sh in bash ${DEN_BASH32:-}; do
  i=$((i + 1))
  for d in dno dslow dsoon; do
    if [ "$d" = dsoon ]; then cp -r "$run/dsoon" "$run/dsoon.$i"; d="dsoon.$i"; fi
    PATH="$run/$d:$PATH" "$sh" "$run/dwaits.sh" "$here/install-macos.command" 4 > "$run/dwaits.${d%.*}.$i" 2>&1 & waiting="$waiting $!"
  done
done
wait $waiting
i=0
for sh in bash ${DEN_BASH32:-}; do
  i=$((i + 1)); w="install-macos.command under $("$sh" -c 'echo "bash ${BASH_VERSINFO[0]}.${BASH_VERSINFO[1]}"')"
  check "$w: four seconds for a Docker that says no at once are four seconds ($(cat "$run/dwaits.dno.$i"))" took "$run/dwaits.dno.$i" no 4 6
  check "$w: four seconds for a Docker that takes three seconds to say no are over after one try, not after two ($(cat "$run/dwaits.dslow.$i"))" took "$run/dwaits.dslow.$i" no 4 8
  check "$w: the wait ends as soon as Docker answers ($(cat "$run/dwaits.dsoon.$i"))" took "$run/dwaits.dsoon.$i" yes 1 3
done
mac="$here/install-macos.command"
check "install-macos.command waits ten minutes for a Docker Desktop that it installed, and for no other" holds \
  '[ "$(code "$mac" | grep -c "docker_waits [0-9]")" = 1 ] && line_is "$mac" "  if ! docker_waits 600; then"'
block "$mac" <<'LINES'
    trap docker_tidy EXIT; trap 'exit 130' INT TERM HUP
    if docker_install; then FRESH=1; fi
    docker_tidy
    trap - EXIT INT TERM HUP
LINES
none "install-macos.command closes Docker's file and removes the temporary folder after the install, however it ended, also when the window is closed in the middle"
block "$mac" <<'LINES'
docker_tidy() {   # nothing of the fetch stays: Docker's file is closed again, and the temporary folder goes
  if [ -n "$DD_MOUNT" ]; then
    hdiutil detach "$DD_MOUNT" >/dev/null 2>&1 || hdiutil detach "$DD_MOUNT" -force >/dev/null 2>&1
    DD_MOUNT=""
  fi
  if [ -n "$DD_TMP" ]; then
    rm -f "$DD_TMP/Docker.dmg"
    rmdir "$DD_TMP/volume" "$DD_TMP" 2>/dev/null
    DD_TMP=""
  fi
}
LINES
none "install-macos.command removes of the fetch the one file by its name and two empty folders: it deletes no folder with what is in it"
check "install-macos.command asks the Mac itself for its chip before Docker is there, not the Terminal (which says x86_64 under Rosetta)" holds \
  'line_is "$mac" "  if [ \"\$(sysctl -n hw.optional.arm64 2>/dev/null)\" = 1 ]; then echo arm64; else echo amd64; fi" && ! code "$mac" | grep -q "uname"'
for f in install-linux.sh install-macos.command; do
  check "$f waits 120 seconds for the page, after the start and after the way back, and gives the file that opens the page the same wait" holds \
    '[ "$(code "$here/$f" | grep -c -F "waits \"\$PORT\" 120; then")" = 2 ] && [ "$(grep -c -x -F "waits \$PORT 120" "$here/$f")" = 1 ] && line_is "$here/$f" "  declare -f page_answers waits"'
done
ps="$win/install/install-windows.ps1"; unps="$win/install/uninstall-windows.ps1"
check "install-windows.ps1 waits 120 seconds for the page, after the start and after the way back" holds \
  'line_is "$ps" "if (\$Started) { \$Up = Waits \$Port 120 }" && line_is "$ps" "    if (Waits \$Port 120) {"'
# the file that the shortcut starts, as install-windows.ps1 writes it: the lines between $open = @' and '@
awk '/^\$open = @\047$/ { on = 1; next } /^\047@$/ { on = 0 } on { print }' "$ps" > "$run/den-open.ps1"
check "install-windows.ps1 writes the shortcut's file as it stands there, as ASCII, with the port alone put in" holds \
  '[ "$(wc -l < "$run/den-open.ps1")" -ge 10 ] && has "$ps" "\$open.Replace(\"DEN_PORT\", \"\$Port\"), [Text.Encoding]::ASCII)" && [ "$(grep -c -F "DEN_PORT" "$run/den-open.ps1")" = 2 ]'
# $env:LOCALAPPDATA stands in it once: the folder for one user of Docker Desktop, asked of Windows when the file
# runs. Nothing of this computer is written into the file by that.
check "the shortcut's file finds its folder by itself and names no folder with the person's name in it" holds \
  'line_is "$run/den-open.ps1" "Set-Location -LiteralPath \$PSScriptRoot" && ! grep -q -i -E "\\\$(AppDir|Folder|Here|Url|HOME|env:(USERPROFILE|APPDATA|HOMEPATH|USERNAME|TEMP))" "$run/den-open.ps1" && ! grep -q -i -E "[A-Z]:\\\\|Users" "$run/den-open.ps1" && [ "$(grep -c -F "\$env:LOCALAPPDATA" "$run/den-open.ps1")" = 1 ]'
check "the shortcut's file asks the page over HTTP, for 120 seconds at most, before it opens it" holds \
  'has "$run/den-open.ps1" "\$until = (Get-Date).AddSeconds(120)" && [ "$(grep -n -F "Invoke-WebRequest -UseBasicParsing \"http://127.0.0.1:DEN_PORT/\"" "$run/den-open.ps1" | cut -d: -f1)" -lt "$(grep -n -x -F "Start-Process \"http://localhost:DEN_PORT\"" "$run/den-open.ps1" | cut -d: -f1)" ]'
# what cannot be tried here, read from the lines of the two .ps1 files
check "install-windows.ps1 takes a loaded image under its name, and compares the id of one that was there or was fetched" holds \
  'line_is "$ps" "        \$ok = (\$code -eq 0) -and [bool]\$held" && line_is "$ps" "        \$ok = (\$code -eq 0) -and (ImageFits)" && line_is "$ps" "    if (-not \$ok) {" && line_is "$ps" "if (ImageFits) {"'
check "install-windows.ps1 says up to date only when the shortcut is there" holds \
  'grep -F "(\$installed -eq \$Version)" "$ps" | grep -q -F " -and \$LinkFile -and (Test-Path -LiteralPath \$LinkFile)) {"'
check "install-windows.ps1 keeps .env and the shortcut's file with the files of the version before, and puts them back" holds \
  'line_is "$ps" "\$Saved  = \$Ours + \".env\" + \"den-open.ps1\"" && [ "$(grep -c -x -F "    foreach (\$f in \$Saved) {" "$ps")" = 2 ] && line_is "$ps" "    if (\$p) { \$Port = [int]\$p; \$Url = \"http://localhost:\$Port\" }"'
# Docker Desktop, when it is missing: what the Windows installer does cannot be tried here. Its lines are read.
# Each block below must stand in the file line for line, one line right after the other (comment lines do not
# count). The blocks reach into each other by a line or two, so that nothing can stand between them either.
block "$ps" <<'LINES'
Say (T "step_docker")
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { DockerPath }
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host (T "docker_missing")
    Write-Host (T "docker_terms")
    Write-Host (T "docker_free")
    Write-Host (T "docker_paid")
    if ($Yes) { $answer = "y" } else { $answer = Read-Host (T "docker_install_ask") }
    if (IsYes $answer) {
        GetWsl
        GetDocker
        if (-not $DockerNew) { Write-Host (T "docker_auto_failed") }
    }
    if (-not $DockerNew) {
        Start-Process "https://www.docker.com/products/docker-desktop/"
        Write-Host (T "docker_from_page")
        Write-Host (T "docker_no_account")
        Write-Host (T "again")
        exit 0
    }
    DockerPath
}
if (-not (DockerOk)) {
LINES
none "install-windows.ps1 says who may use Docker Desktop free of charge before it asks; fetches only on a yes (-Yes is one); on a no or a failure opens Docker's page, says that no account at Docker is needed, and ends as before; after an install it adds Docker's own folders to the PATH of the run before it asks Docker"
check "install-windows.ps1 fetches and installs Docker Desktop in one place only" holds '[ "$(grep -c -x "        GetDocker" "$ps")" = 1 ] && [ "$(grep -c "GetDocker" "$ps")" = 2 ] && [ "$(grep -c -F "Start-Process -FilePath \$exe" "$ps")" = 1 ]'
# WSL, which Docker Desktop runs in (ticket 35): looked for after the yes to Docker and before Docker is fetched
check "install-windows.ps1 looks for WSL in the registry and in its folder, and wants version 2.1.5 as Docker does" holds \
  'has "$ps" "SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Lxss\\MSI" && has "$ps" "return ([version]\$v -ge [version]\"2.1.5\")" && has "$ps" "\"WSL\\wsl.exe\") -PathType Leaf"'
check "install-windows.ps1 installs WSL in one place only, by Microsoft's command and without a Linux of its own" holds \
  '[ "$(code "$ps" | grep -c -F "wsl --install")" = 2 ] && line_is "$ps" "    \$line = \"wsl --install --no-distribution || wsl --update || (pause & exit 1)\"" && [ "$(code "$ps" | grep -c -F "ArgumentList \"/c\", \$line -Verb RunAs -Wait -PassThru")" = 1 ] && [ "$(code "$ps" | grep -c "GetWsl")" = 2 ]'
block "$ps" <<'LINES'
function GetWsl {
    if (WslOk) { return }
    Write-Host (T "wsl_missing")
    if ($Yes) { $answer = "y" } else { $answer = Read-Host (T "wsl_ask") }
    if (-not (IsYes $answer)) { return }
    Write-Host (T "wsl_starts")
LINES
none "install-windows.ps1 asks before it installs WSL (-Yes is a yes), and after a no goes on without it"
block "$ps" <<'LINES'
    } catch { $done = $false }
    if ($done) {
        Write-Host (T "wsl_restart")
        exit 0
    }
    Write-Host (T "wsl_failed")
    Write-Host "    wsl --install --no-distribution"
    Write-Host (T "wsl_failed_then")
    exit 1
}
LINES
none "install-windows.ps1 asks for a restart of Windows when WSL is there, and after a fault names the line to type"
block "$ps" <<'LINES'
    DockerPath
}
if (-not (DockerOk)) {
    $dd = DockerDesktop
    if (-not $dd) {
        Write-Host (T "docker_not_running")
        Write-Host (T "docker_no_account")
        Write-Host (T "again")
        exit 1
    }
    if ($DockerNew) { Write-Host (T "docker_opens") } else { Write-Host (T "docker_starting") }
    Write-Host (T "docker_no_account")
    Start-Process $dd
    if ($DockerNew) {
        if (-not (WaitsDocker 600)) {
            Write-Host (T "docker_not_ready")
            Write-Host (T "again")
            exit 1
        }
    } else {
        for ($i = 0; $i -lt 90 -and -not (DockerOk); $i++) { Start-Sleep -Seconds 2 }
        if (-not (DockerOk)) {
            Write-Host (T "docker_not_started")
            Write-Host (T "again")
            exit 1
        }
    }
}
Write-Host (T "docker_ready")
LINES
none "install-windows.ps1 starts a Docker Desktop that it installed, says that its terms are accepted in its window, waits ten minutes at most and goes on; else it says that Docker Desktop is not ready and ends with 1; before it starts Docker Desktop, and where it tells the person to open it, it says that no account at Docker is needed, and not again after the wait"
# The Windows installer is not run here, so the places where it says that no account at Docker is needed are
# counted: the three that the two blocks above hold (Docker's page for an install by hand; Docker Desktop's
# program not found; right before Docker Desktop is started), and no other.
check "install-windows.ps1 says in three places that no account at Docker is needed, and in no other" holds \
  '[ "$(grep -c -x -E " +Write-Host \(T \"docker_no_account\"\)" "$ps")" = 3 ] && [ "$(code "$ps" | grep -c -F "docker_no_account")" = 3 ] && ! code "$win/install/uninstall-windows.ps1" | grep -q -F "docker_no_account"'
block "$ps" <<'LINES'
function WaitsDocker($seconds) {
    $until = (Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $until) {
        if (DockerOk) { return $true }
        Start-Sleep -Seconds 2
    }
    return $false
}
function DockerPlaces {
LINES
none "install-windows.ps1 counts that wait by the clock"
block "$ps" <<'LINES'
function DockerPlaces {
    return @((Join-Path $env:ProgramFiles "Docker\Docker"), (Join-Path $env:LOCALAPPDATA "Programs\DockerDesktop"))
}
function DockerDesktop {
    foreach ($d in (DockerPlaces)) {
        $f = Join-Path $d "Docker Desktop.exe"
        if (Test-Path -LiteralPath $f -PathType Leaf) { return $f }
    }
    return ""
}
function DockerPath {
    foreach ($d in (DockerPlaces)) {
        $bin = Join-Path $d "resources\bin"
        if ((Test-Path -LiteralPath $bin) -and (($env:Path -split ";") -notcontains $bin)) { $env:Path = $env:Path + ";" + $bin }
    }
}
$DockerNew = $false   # true when this run installed Docker Desktop
function GetDocker {
LINES
none "install-windows.ps1 looks for Docker Desktop's program in both folders Docker installs itself to, and takes Docker's own folders for the PATH from the same two"
block "$ps" <<'LINES'
function GetDocker {
    $arch = $env:PROCESSOR_ARCHITEW6432   # the computer's own kind, also when this PowerShell is a 32-bit one
    if (-not $arch) { $arch = $env:PROCESSOR_ARCHITECTURE }
    $url = "https://desktop.docker.com/win/main/amd64/Docker%20Desktop%20Installer.exe"
    if ($arch -eq "ARM64") { $url = "https://desktop.docker.com/win/main/arm64/Docker%20Desktop%20Installer.exe" }
    $dir = Join-Path $env:TEMP "denmates-docker"
    $exe = Join-Path $dir "Docker Desktop Installer.exe"
    try {
        if (Test-Path -LiteralPath $dir) { Remove-Item -LiteralPath $dir -Recurse -Force -ErrorAction Stop }
        New-Item -ItemType Directory -Force -Path $dir -ErrorAction Stop | Out-Null
        Write-Host (T "docker_fetching")
        $got = $false
        if (Get-Command curl.exe -ErrorAction SilentlyContinue) {
            curl.exe -fL --progress-bar -o $exe $url
            $got = ($LASTEXITCODE -eq 0)
        } else {
            [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
            $ProgressPreference = 'SilentlyContinue'
            Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $exe -ErrorAction Stop
            $got = $true
        }
        if ($got -and (Test-Path -LiteralPath $exe -PathType Leaf)) {
LINES
none "install-windows.ps1 fetches Docker's installer for the computer's kind from Docker's own server into a folder of its own, with curl.exe or else with Invoke-WebRequest (TLS 1.2, no progress display)"
check "install-windows.ps1 fetches from Docker's own server and from nowhere else" holds \
  '[ "$(grep -c "desktop\.docker\.com/win/main/" "$ps")" = 2 ] && [ "$(grep -o "https\?://[A-Za-z0-9.-]*" "$ps" | LC_ALL=C sort -u | tr "\n" " ")" = "http://127.0.0.1 http://localhost https://desktop.docker.com https://www.docker.com " ]'
block "$ps" <<'LINES'
            $got = $true
        }
        if ($got -and (Test-Path -LiteralPath $exe -PathType Leaf)) {
            $sig = Get-AuthenticodeSignature -LiteralPath $exe -ErrorAction Stop
            if (($sig.Status -eq "Valid") -and ("$($sig.SignerCertificate.Subject)" -match 'CN="?Docker Inc\.?"?(,|$)')) {
                Write-Host (T "docker_installer_starts")
                Write-Host (T "docker_installer_follow")
                $p = Start-Process -FilePath $exe -ArgumentList "install" -Verb RunAs -Wait -PassThru -ErrorAction Stop
                if (DockerDesktop) { $script:DockerNew = $true }
            }
        }
    } catch {
        $script:DockerNew = $false
    } finally {
        if (Test-Path -LiteralPath $dir) { Remove-Item -LiteralPath $dir -Recurse -Force -ErrorAction SilentlyContinue }
    }
}
LINES
none "install-windows.ps1 has Windows check the fetched file before it starts it (a valid signature, from Docker Inc), says that Windows will ask, starts it with the right to change the computer and the one word install, takes it as done only when it ended with 0 and Docker Desktop's program is there, and removes the fetched file however it ended"
block "$run/den-open.ps1" <<'LINES'
cmd /c "docker info >nul 2>&1"
if ($LASTEXITCODE -ne 0) {
    foreach ($d in (Join-Path $env:ProgramFiles "Docker\Docker"), (Join-Path $env:LOCALAPPDATA "Programs\DockerDesktop")) {
        $dd = Join-Path $d "Docker Desktop.exe"
        if (Test-Path -LiteralPath $dd) { Start-Process $dd; break }
    }
    for ($i = 0; $i -lt 90; $i++) { Start-Sleep -Seconds 2; cmd /c "docker info >nul 2>&1"; if ($LASTEXITCODE -eq 0) { break } }
}
LINES
none "the shortcut's file looks for Docker Desktop's program in the same two folders"
block "$unps" <<'LINES'
        $dd = Join-Path $env:ProgramFiles "Docker\Docker\Docker Desktop.exe"
        if (-not (Test-Path -LiteralPath $dd)) { $dd = Join-Path $env:LOCALAPPDATA "Programs\DockerDesktop\Docker Desktop.exe" }
        $tried = Test-Path -LiteralPath $dd
LINES
none "uninstall-windows.ps1 looks for Docker Desktop's program in the same two folders"
# Docker's terms are the person's to accept, in Docker Desktop's own window. No installer has the option that
# accepts them, and none calls winget, which gives that option to Docker's installer. The two words are in no
# installer, no uninstaller and no text table, not in a comment either.
for f in $SHELLS $WINDOWS $WTEXTS; do
  check "$f: neither --accept-license nor winget, and no slow_chip" holds '! grep -q -i -e "accept-license" -e "winget" -e "slow_chip" "$here/$f"'
done
check "nothing in a file for the person speaks of a slower run on an ARM computer" holds '! grep -q -i -E "slower|langsamer|plus lent|più lent|más lento" "$here/install-linux.sh" "$here/install-macos.command" "$here/$WTEXTS" "$here/README.txt"'
# the two installers that fetch Docker Desktop say the same about it, and README.txt says it in the same words
for k in docker_missing docker_terms docker_free docker_paid docker_install_ask docker_fetching docker_opens docker_no_account docker_not_ready docker_auto_failed; do
  check "the installers for macOS and Windows have the text $k" holds 'defined "$mac" | grep -q -x "$k" && defined "$here/$WTEXTS" | grep -q -x "$k"'
done
tr '\n' ' ' < "$here/README.txt" | sed 's/  */ /g' > "$run/readme.flat"
# the download page, one line for each language's part: what stands between <section id="de" and its </section>
tr '\n' ' ' < "$here/web/index.html" | awk '{ n = split($0, part, "<section id=\""); for (i = 2; i <= n; i++) { s = part[i]; sub(/<\/section>.*$/, "", s); print s } }' > "$run/web.parts"
for l in en de fr it es; do
  for k in docker_terms docker_free docker_paid docker_install_ask docker_no_account; do
    check "$k in $l: the same words on macOS and on Windows" holds '[ -n "$(text "$mac" "$k" "$l")" ] && [ "$(text "$mac" "$k" "$l")" = "$(text "$here/$WTEXTS" "$k" "$l")" ]'
  done
  for k in docker_terms docker_free docker_paid; do
    check "README.txt, $l: $k in the installers' words" has "$run/readme.flat" "$(text "$mac" "$k" "$l")"
  done
  # An account at Docker: Denmates needs none, and Docker Desktop's sign-in can be skipped. The installer for
  # Linux says it in the same words (it names Docker Desktop too), and so do README.txt and the download page,
  # the page in the part of that language and in no other.
  words="$(text "$mac" docker_no_account "$l")"
  check "docker_no_account in $l: the same words on Linux" holds '[ -n "$words" ] && [ "$words" = "$(text "$here/install-linux.sh" docker_no_account "$l")" ]'
  check "README.txt, $l: docker_no_account in the installers' words, once" holds '[ -n "$words" ] && [ "$(grep -o -F -- "$words" "$run/readme.flat" | wc -l)" = 1 ]'
  check "web/index.html, $l: docker_no_account in the installers' words, as a paragraph of its part and of no other part" holds \
    '[ -n "$words" ] && [ "$(grep -c -F -- "<p class=\"docker\">$words</p>" "$run/web.parts")" = 1 ] && grep -F -- "<p class=\"docker\">$words</p>" "$run/web.parts" | grep -q "^$l\" lang=\"$l\">"'
done
check "what the installers say of Docker's terms: free for personal use and small companies, a paid plan for larger companies and government bodies, with Docker's page; no schools, no open source" holds \
  '[ "$(table "$mac" | grep -c "^docker_paid|.*https://docs\.docker\.com/subscription/desktop-license/\$")" = 5 ] && [ "$(table "$mac" | grep "^docker_free|" | grep -c "250.*10 ")" = 5 ] && ! table "$mac" | grep "^docker_\(terms\|free\|paid\)|" | grep -q -i -E "school|schul|écol|scuol|istruzion|escuel|educa|bildung|open source|quelloffen|código abierto"'
check "install-windows.ps1 names the shortcut only when it was saved" holds \
  'line_is "$ps" "        \$made = Test-Path -LiteralPath \$LinkFile" && line_is "$ps" "if (\$made) { Write-Host (T \"shortcut_added\") } else { Write-Host (T \"shortcut_none\" @{url = \$Url}) }"'
check "install-windows.ps1 says that Docker Desktop is starting only when it found its program" holds \
  '[ "$(grep -n -F "Write-Host (T \"docker_not_running\")" "$ps" | cut -d: -f1)" -lt "$(grep -n -F "Write-Host (T \"docker_starting\")" "$ps" | cut -d: -f1)" ] && [ "$(grep -n -F "Write-Host (T \"docker_starting\")" "$ps" | cut -d: -f1)" -lt "$(grep -n -x -F "    Start-Process \$dd" "$ps" | cut -d: -f1)" ]'
check "uninstall-windows.ps1 stops where the box stays in Docker, before it removes an image or says that Denmates is removed" holds \
  '[ "$(grep -c -F "T \"box_not_removed\"" "$unps")" = 1 ] && grep -A 2 -F "T \"box_not_removed\"" "$unps" | grep -q -x -F "        Bye 1" && [ "$(grep -n -F "T \"box_not_removed\"" "$unps" | cut -d: -f1)" -lt "$(grep -n -F "docker image rm \$i" "$unps" | cut -d: -f1)" ]'
check "uninstall-windows.ps1 names sign-ins that it was asked to delete as not deleted, not as kept" holds \
  'line_is "$unps" "    if (\$All) { Write-Host (\"  - \" + (T \"left_keys_failed\")) } else { Write-Host (\"  - \" + (T \"left_keys\")) }"'
check "the Windows files name the unpacked folder as it is written (a [ in its name is no pattern)" holds \
  '[ "$(grep -h -E "(Test-Path|Copy-Item) " "$ps" "$unps" | grep -c -E "\\\$(Here|TextFile)")" = 5 ] && ! grep -h -E "(Test-Path|Copy-Item) " "$ps" "$unps" | grep -E "\\\$(Here|TextFile)" | grep -v -q -F -e "-LiteralPath"'
# A Mac's disk and Windows do not tell capitals apart: a folder "image" from before 0.2.0 and the file IMAGE are
# one name there. The folder goes before the copy, and nothing that is removed at the end has the name of a
# file that stays. (This computer's disk tells them apart: read from the lines, not tried.)
clash() {   # clash "<names>" "<names>": the names of the first list that are in the second but for capitals
  local a b
  for a in $1; do for b in $2; do if [ "$(printf '%s' "$a" | tr 'A-Z' 'a-z')" = "$(printf '%s' "$b" | tr 'A-Z' 'a-z')" ]; then echo "$a"; fi; done; done
}
mac="$here/install-macos.command"
gone="$(sed -n 's/^for d in \(.*\); do rm -rf "\${APPDIR:?}\/\$d"; done$/\1/p' "$mac")"; ours="$(sed -n 's/^OURS="\(.*\)"$/\1/p' "$mac")"
check "install-macos.command removes at its end no name that is a file of its own but for capitals ($(echo $gone | wc -w) names against $(echo $ours | wc -w) files)" holds \
  '[ "$(echo $gone | wc -w)" -ge 4 ] && [ "$(echo $ours | wc -w)" -ge 6 ] && [ -z "$(clash "$gone" "$ours")" ]'
check "install-macos.command removes the folder image before it keeps or copies a file" holds \
  '[ "$(grep -n -x -F "if [ \"\$HERE\" != \"\$APPDIR\" ] && [ -d \"\$APPDIR/image\" ]; then rm -rf \"\${APPDIR:?}/image\"; fi" "$mac" | cut -d: -f1)" -lt "$(grep -n -x -F "BEFORE=\"\"; KEPT=\"\$OURS .env den-open.command\"" "$mac" | cut -d: -f1)" ]'
gone="$(sed -n 's/^foreach (\$d in \(".*\)) {$/\1/p' "$ps" | tr -d '",')"; ours="$(sed -n 's/^\$Ours = //p' "$ps" | tr -d '",')"
check "install-windows.ps1 removes at its end no name that is a file of its own but for capitals ($(echo $gone | wc -w) names against $(echo $ours | wc -w) files)" holds \
  '[ "$(echo $gone | wc -w)" -ge 4 ] && [ "$(echo $ours | wc -w)" -ge 6 ] && [ -z "$(clash "$gone" "$ours")" ]'
check "install-windows.ps1 removes the folder image before it keeps or copies a file" holds \
  '[ "$(grep -n -x -F "    \$built = Join-Path \$AppDir \"image\"" "$ps" | cut -d: -f1)" -lt "$(grep -n -x -F "\$Before = \"\"" "$ps" | cut -d: -f1)" ] && has "$ps" "    if (Test-Path -LiteralPath \$built -PathType Container) { Remove-Item -LiteralPath \$built -Recurse -Force"'
# README.txt: what Windows and macOS show a person who opens a file from the internet, in the five languages
readme="$here/README.txt"
while IFS='|' read -r l window more anyway trash same; do
  check "README.txt, $l: Windows' blue window and its two buttons ($anyway)" holds 'has "$readme" "$window" && has "$readme" "$more" && has "$readme" "$anyway"'
  check "README.txt, $l: on macOS the file is not put into the trash, and the uninstaller is opened as the installer is" holds 'has "$readme" "$trash" && has "$readme" "$same"'
done <<'README'
de|Der Computer wurde durch|„Weitere Informationen“|„Trotzdem ausführen“|Lege sie nicht in den Papierkorb|öffne sie so wie den Installer
en|"Windows protected your PC"|"More info"|"Run anyway"|Do not move it to the Trash|open it the same way as the installer
fr|« Windows a protégé votre|« Informations complémentaires »|« Exécuter quand même »|Ne le mettez pas à la corbeille|ouvrez-le comme l'installateur
it|una finestra blu|«Ulteriori informazioni»|«Esegui comunque»|Non spostarlo nel Cestino|aprilo come il programma di installazione
es|«Windows protegió su PC»|«Más información»|«Ejecutar de todas formas»|No lo muevas a la papelera|ábrelo igual que el instalador
README
while IFS='|' read -r l fetches linux; do
  check "README.txt, $l: on a yes the installer fetches Docker Desktop from Docker and installs it; on Linux it installs Docker with Docker's own script" holds 'has "$run/readme.flat" "$fetches" && has "$run/readme.flat" "$linux"'
done <<'README'
de|Sagst du Ja, holt er unter Windows und macOS Docker Desktop von Docker und installiert es|Unter Linux installiert er dann Docker mit Dockers eigenem Skript
en|If you say yes, on Windows and macOS it fetches Docker Desktop from Docker and installs it|On Linux it then installs Docker with Docker's own script
fr|Si vous dites oui, sous Windows et macOS, il télécharge Docker Desktop chez Docker et l'installe|Sous Linux, il installe alors Docker avec le script de Docker
it|su Windows e macOS scarica Docker Desktop da Docker e lo installa|Su Linux installa Docker con lo script di Docker
es|Si dices que sí, en Windows y macOS descarga Docker Desktop de Docker y lo instala|En Linux instala entonces Docker con el script de Docker
README
for f in $SHELLS; do
  patterns "$here/$f" de | sed '$d' | sed '$d' | sed '$d' | sed '$d' > "$run/patterns"
  never="$(table "$here/$f" | LC_ALL=C awk -F'|' '$2 == "de" { print $1 }' | paste -d' ' - "$run/patterns" | while read -r k p; do
    LC_ALL=C grep -a -q -E -- "$p" "$run/said.$f.de" 2>/dev/null || printf '%s ' "$k"; done)"
  echo "note  $f: texts no run printed: ${never:-none}"
done
echo "note  the Windows files are not run here; the macOS files ran on Linux with stand-ins for defaults, open, sysctl, curl, hdiutil, spctl and sudo"
echo "check_installers: $n checks, $failed failed"
[ "$failed" = 0 ]
