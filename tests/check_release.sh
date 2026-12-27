#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Look at the folder of a release, as release.sh made it, before it goes to GitHub.
#   bash tests/check_release.sh dist/release 0.5.0        the folder, and the version it should be
# What must hold:
#   Exactly these files, none empty, each under GitHub's bound of 2 GiB: denmates-windows.zip,
#   denmates-macos.tar.gz, denmates-linux.tar.gz, denmates-sources.tar, denmates-app.tar.gz, denmates-app.json, THIRD_PARTY.md,
#   SHA256SUMS, NOTES.md. SHA256SUMS lists all but the last two, each once, and sha256sum -c passes.
#   Each archive passes tests/check_archive.sh, carries its image, and is of the version asked for.
#   denmates-app.tar.gz is Denmates of that version, and denmates-app.json names it, its checksum, its base and its news.
#   denmates-sources.tar holds one folder, the source code for the image of that version.
#   THIRD_PARTY.md is the one inside the archives.
#   NOTES.md begins with the version, holds its part of CHANGELOG.md word for word, and says what
#   denmates-sources.tar is.
#   No name of our own computers is in any of it (tests/private-words.txt, one per line; that list is not in the
#   public source, and without it this is not looked at).
# Nothing is fetched. Whether the source code is complete: tests/check_sources.sh, when it is built.
# Required at the end: "check_release: 0 problems".
set -u
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
dir="${1:-}"; v="${2:-}"
if [ ! -d "$dir" ] || [ -z "$v" ]; then echo "usage: bash tests/check_release.sh dist/release <version>"; exit 2; fi
dir="$(cd "$dir" && pwd)"
p=0
ok()   { echo "ok: $*"; }
bad()  { echo "PROBLEM: $*"; p=$((p + 1)); }
show() { cut -c1-170 | sed 's/^/    /'; }
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
listed="THIRD_PARTY.md denmates-app.json denmates-app.tar.gz denmates-linux.tar.gz denmates-macos.tar.gz denmates-sources.tar denmates-windows.zip"
bound=2147483648

# ---- exactly these files
files_ok=1
for f in $listed SHA256SUMS NOTES.md; do
  if [ -L "$dir/$f" ] || [ ! -f "$dir/$f" ]; then bad "$f is not there as a file"; files_ok=0
  elif [ ! -s "$dir/$f" ]; then bad "$f is empty"; files_ok=0
  elif [ "$(stat -c %s "$dir/$f")" -ge "$bound" ]; then bad "$f is not under 2 GiB, and GitHub does not take it"; files_ok=0
  fi
done
while IFS= read -r f; do
  case " $listed SHA256SUMS NOTES.md " in *" $f "*) ;; *) bad "$f does not belong in the folder"; files_ok=0 ;; esac
done < <(ls -A "$dir")
if [ "$files_ok" = 1 ]; then ok "the folder holds the nine files of a release and nothing else, each under 2 GiB"; fi

# ---- the checksums
sums="$dir/SHA256SUMS"
if [ -f "$sums" ]; then
  sums_ok=1
  if grep -q -v -E '^[0-9a-f]{64} [ *][^/]+$' "$sums"; then bad "SHA256SUMS holds a line that is not a checksum and a file's name"; sums_ok=0; fi
  names="$(sed -E 's/^[0-9a-f]{64} [ *]//' "$sums" | LC_ALL=C sort | tr '\n' ' ')"
  if [ "$names" != "$listed " ]; then bad "SHA256SUMS should list $listed, each once. It lists: $names"; sums_ok=0; fi
  if ! said="$(cd "$dir" && LC_ALL=C sha256sum -c SHA256SUMS 2>&1)"; then
    bad "sha256sum -c SHA256SUMS does not pass:"; printf '%s\n' "$said" | grep -v ': OK$' | show; sums_ok=0
  fi
  if [ "$sums_ok" = 1 ]; then ok "SHA256SUMS lists the seven files, and sha256sum -c passes for each"; fi
fi

# ---- the archives
for sys in windows:zip macos:tar.gz linux:tar.gz; do
  ext="${sys#*:}"; sys="${sys%%:*}"; f="denmates-$sys.$ext"
  [ -f "$dir/$f" ] || continue
  # check_archive.sh reads from the name den-<version>-<system>-<kind> that the archive must carry its image
  as="$tmp/den-$v-$sys-amd64.$ext"
  ln -s "$dir/$f" "$as"
  said="$(bash "$here/check_archive.sh" "$as" 2>&1)"; code=$?
  if [ "$code" = 0 ] && [ "$(printf '%s\n' "$said" | tail -n 1)" = "check_archive: 0 problems" ]; then
    ok "$f: $(printf '%s\n' "$said" | tail -n 1)"
  else
    bad "$f does not pass check_archive.sh:"; printf '%s\n' "$said" | grep -v '^ok: ' | show
  fi
  # out <file in the archive>
  if [ "$ext" = zip ]; then
    out() { python3 -I -c 'import sys, zipfile; sys.stdout.buffer.write(zipfile.ZipFile(sys.argv[1]).read(sys.argv[2]))' "$dir/$f" "$1" 2>/dev/null; }
  else
    out() { tar -xzOf "$dir/$f" "$1" 2>/dev/null; }
  fi
  has="$(out den/VERSION | tr -d '[:space:]')"
  if [ "$has" = "$v" ]; then ok "$f is version $v"; else bad "$f is version \"$has\" and not $v"; fi
  out den/THIRD_PARTY.md > "$tmp/third"
  if cmp -s "$tmp/third" "$dir/THIRD_PARTY.md"; then ok "THIRD_PARTY.md is the one in $f"; else bad "THIRD_PARTY.md is not the one in $f"; fi
done

# ---- what a box fetches when it brings itself up to date
if [ -f "$dir/denmates-app.tar.gz" ] && [ -f "$dir/denmates-app.json" ]; then
  if said="$(python3 -I - "$dir" "$v" 2>&1 <<'PY'
import hashlib, json, sys, tarfile
d, v = sys.argv[1:]
j = json.load(open(f"{d}/denmates-app.json", encoding="utf-8"))
t = tarfile.open(f"{d}/denmates-app.tar.gz")
read = lambda n: t.extractfile(f"./{n}").read()
names = set(t.getnames())
assert j["version"] == v and read("VERSION").decode().strip() == v, "not of this version"
assert j["sha256"] == hashlib.sha256(open(f"{d}/denmates-app.tar.gz", "rb").read()).hexdigest(), "another checksum"
assert j["base"] == int(read("image/BASE")) >= 1, "another base"
assert j["news"] == json.loads(read("NEWS.json")) and set(j["news"][v]) == {"de", "fr", "it", "en", "es"}, "no news for this version in five languages"
need = {"./server/den.py", "./server/keeper.py", "./server/renew.py", "./server/static/index.html", "./image/entrypoint.sh", "./template/AGENTS.md", "./bin/den-spawn", "./LICENSE", "./THIRD_PARTY.md"}
assert need <= names, f"without {need - names}"
assert not [m.name for m in t if not (m.isfile() or m.isdir() or m.issym()) or "__pycache__" in m.name or m.uid], "something in it that does not belong there"
print(f"{len(names)} entries, base {j['base']}")
PY
  )"; then ok "denmates-app.tar.gz is Denmates $v, and denmates-app.json says so: $said"
  else bad "denmates-app: $(printf '%s\n' "$said" | tail -n 1)"
  fi
fi

# ---- the source code of the parts of others
if [ -f "$dir/denmates-sources.tar" ]; then
  tops="$(tar -tf "$dir/denmates-sources.tar" 2>/dev/null | sed 's|/.*||' | sort -u | tr '\n' ' ')"
  if [ "$tops" = "den-box-$v-sources " ]; then ok "denmates-sources.tar holds the source code for the image of version $v"
  else bad "denmates-sources.tar should hold the one folder den-box-$v-sources/. It holds: ${tops:-nothing that tar can read}"
  fi
fi

# ---- the text of the release
notes="$dir/NOTES.md"
if [ -f "$notes" ]; then
  first="$(head -n 1 "$notes")"
  case "$first" in
    "## $v"|"## $v "*) ok "NOTES.md begins with the version: $first" ;;
    *) bad "NOTES.md should begin with \"## $v\". It begins with: $first" ;;
  esac
  part="$(awk -v v="$v" '/^## / { on = ($2 == v) } on' "$here/../CHANGELOG.md" 2>/dev/null)"
  if [ -z "$part" ]; then bad "CHANGELOG.md has no entry for $v"
  elif [ "$(head -n "$(printf '%s\n' "$part" | wc -l)" "$notes")" = "$part" ]; then ok "NOTES.md holds the version's part of CHANGELOG.md as it stands"
  else bad "NOTES.md does not hold the version's part of CHANGELOG.md as it stands"
  fi
  for f in denmates-windows.zip denmates-macos.tar.gz denmates-linux.tar.gz denmates-sources.tar denmates-app.tar.gz denmates-app.json; do
    grep -q -F "$f" "$notes" || bad "NOTES.md does not name $f"
  done
fi

# ---- names of our own; the archives' insides are looked through by check_archive.sh above
if [ -f "$here/private-words.txt" ]; then
  grep -v '^[[:space:]]*$' "$here/private-words.txt" > "$tmp/words"
  hits=""
  for f in $listed SHA256SUMS NOTES.md; do
    [ -f "$dir/$f" ] || continue
    if LC_ALL=C grep -q -a -i -F -f "$tmp/words" "$dir/$f"; then hits="$hits $f"; fi
  done
  if [ -n "$hits" ]; then bad "a name of our own computers is in:$hits"; else ok "a search for $(wc -l < "$tmp/words") names of our own computers finds nothing"; fi
else
  ok "note: no private-words.txt here, so names of our own were not looked for"
fi

echo "check_release: $p problems"
[ "$p" = 0 ]
