#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Lay out what a release on GitHub gets: dist/release/ with the files of one version under names that stay the
# same for every version, so that no page that links to them has to change. Nothing is published by this script.
#   bash release.sh                    the version "bash pack.sh --version" names
#   bash release.sh --version 0.5.0    a version that is built already
# Five files of that version must lie in dist/ already: the three archives that carry their image
# (bash pack.sh --with-image), Denmates itself (build-image.sh) and the source code of the parts of others (bash build-sources.sh). They become:
#   denmates-windows.zip     den-<version>-windows-amd64.zip
#   denmates-macos.tar.gz    den-<version>-macos-amd64.tar.gz
#   denmates-linux.tar.gz    den-<version>-linux-amd64.tar.gz
#   denmates-sources.tar     den-box-<version>-sources.tar
#   denmates-app.tar.gz      den-box-<version>-app.tar.gz, Denmates itself, for boxes that bring themselves up to date
# Only the names change, not one byte in a file. Beside them lie:
#   denmates-app.json        what such a box asks for first: the version, the image it needs (image/BASE), the checksum of
#                            denmates-app.tar.gz, and what is new in five languages (NEWS.json)
#   THIRD_PARTY.md           the parts of others and their licences, taken out of the archive of this version
#   SHA256SUMS               the checksums of these seven
#   NOTES.md                 the text of the release: the version's part of CHANGELOG.md as it stands, then how to
#                            install and what denmates-sources.tar is. It is pasted, not attached.
# The lasting address of each: https://github.com/skybeast42/denmates/releases/latest/download/<name>
# A release carries a plain number, because its tag is v<number> and the line at the foot of the box's page
# leads to that tag. A version between two numbers (0.5.0-1a2b3c4) is refused.
# dist/release/ is made anew every time, and it is the only folder removed here.
# The last thing done is tests/check_release.sh on the folder. Required at the end: "check_release: 0 problems".
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

out="dist/release"
bound=2147483648   # GitHub takes a file of a release only when it is under 2 GiB
stop() { echo "release.sh: $*" >&2; exit 1; }

v=""
case "${1:-}" in
  "") if [ $# != 0 ]; then echo "release.sh: unknown option: an empty one" >&2; exit 2; fi ;;
  --version)
    if [ $# != 2 ] || [ -z "$2" ]; then echo "release.sh: --version needs the version, like 0.5.0, and nothing after it." >&2; exit 2; fi
    v="$2" ;;
  *) echo "release.sh: unknown option: $1" >&2; exit 2 ;;
esac
if [ -z "$v" ]; then
  if ! v="$(bash pack.sh --version)" || [ -z "$v" ]; then stop "pack.sh named no version, so nothing was made."; fi
fi
if ! printf '%s\n' "$v" | grep -q -x -E '[0-9]+\.[0-9]+\.[0-9]+'; then
  stop "the version is $v. A release carries a plain number like 0.5.0: its tag is v<number>. Nothing was made."
fi

# each file: the name it has in dist/, then the name it gets
files="den-$v-windows-amd64.zip denmates-windows.zip
den-$v-macos-amd64.tar.gz denmates-macos.tar.gz
den-$v-linux-amd64.tar.gz denmates-linux.tar.gz
den-box-$v-sources.tar denmates-sources.tar
den-box-$v-app.tar.gz denmates-app.tar.gz"
while read -r from to; do
  if [ ! -f "dist/$from" ]; then
    stop "dist/$from is not there (the archives: bash pack.sh --with-image; Denmates itself: bash build-image.sh; the source code: bash build-sources.sh). Nothing was made."
  fi
  if [ "$(stat -c %s "dist/$from")" -ge "$bound" ]; then
    stop "dist/$from has $(stat -c %s "dist/$from") bytes. GitHub takes a file only when it is under 2 GiB ($bound bytes). Nothing was made."
  fi
done <<LIST
$files
LIST

# the version's part of the changelog: from its line "## <version>" to the next one
part="$(awk -v v="$v" '/^## / { on = ($2 == v) } on' CHANGELOG.md)"
if [ -z "$part" ]; then stop "CHANGELOG.md has no entry for $v. Nothing was made."; fi

# what the page of an older box says is new: every language, for this version
python3 -I - "$v" <<'PY' || stop "NEWS.json has no entry for $v in five languages. Nothing was made."
import json, sys
new = json.load(open("NEWS.json", encoding="utf-8")).get(sys.argv[1]) or {}
sys.exit(0 if set(new) == {"de", "fr", "it", "en", "es"} and all(new.values()) and len({len(x) for x in new.values()}) == 1 else 1)
PY

rm -rf "$out"
mkdir -p "$out"
while read -r from to; do
  cp --reflink=auto "dist/$from" "$out/$to"   # a copy, never a link: pack.sh writes an archive anew in place
done <<LIST
$files
LIST
tar -xzOf "$out/denmates-linux.tar.gz" den/THIRD_PARTY.md > "$out/THIRD_PARTY.md"
python3 -I - "$v" "$out" <<'PY'
import hashlib, json, sys, tarfile
v, out = sys.argv[1:]
with open(f"{out}/denmates-app.tar.gz", "rb") as f:
    sha = hashlib.sha256(f.read()).hexdigest()
with tarfile.open(f"{out}/denmates-app.tar.gz") as t:      # the number and the news of this very version, not of the folder
    base, news = int(t.extractfile("./image/BASE").read()), json.load(t.extractfile("./NEWS.json"))
with open(f"{out}/denmates-app.json", "w", encoding="utf-8") as f:
    json.dump({"version": v, "base": base, "sha256": sha, "news": news}, f, ensure_ascii=False, indent=1)
    f.write("\n")
PY
( cd "$out" && sha256sum denmates-windows.zip denmates-macos.tar.gz denmates-linux.tar.gz denmates-sources.tar denmates-app.tar.gz denmates-app.json THIRD_PARTY.md > SHA256SUMS )
{
  printf '%s\n\n' "$part"
  # shellcheck disable=SC2016
  printf '%s\n' 'To install Denmates, fetch the file for your system (`denmates-windows.zip`, `denmates-macos.tar.gz` or `denmates-linux.tar.gz`), unpack it and start the installer in the folder "den": `install-windows.bat`, `install-macos.command` or, in a terminal, `bash install-linux.sh`. `denmates-app.tar.gz` and `denmates-app.json` are for a box that brings itself up to date, from its page. You do not need `denmates-sources.tar` either: it is the source code of the parts made by others in this version, which their licences ask us to offer beside it.'
} > "$out/NOTES.md"

echo "made $out for version $v:"
for f in "$out"/*; do echo "  $f  $(( $(stat -c %s "$f") / 1024 + 1 )) kB"; done

r=0
bash tests/check_release.sh "$out" "$v" || r=$?
if [ "$r" != 0 ]; then echo "release.sh: the check found something. Do not put $out on GitHub as it is." >&2; fi
exit "$r"
