#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Make the folder that goes onto the download page's address: dist/webex/ with index.html, the three archives
# that carry their image (Windows, macOS, Linux), the source code of the parts of others in the image,
# THIRD_PARTY.md and SHA256SUMS. Nothing is published by this script: the folder is copied to the web server by
# whoever keeps it.
#   bash web/make.sh         from apps/den, or from anywhere
#   bash web/make.sh --version 0.2.0-e33e8f2
#                            the folder anew for a version that is built already. For when only the page
#                            changed: the box is the same, so its four files in dist/ stay as they are and keep
#                            their checksums, and only index.html is new.
# The version is the one "bash pack.sh --version" names, or the one named here. Four files of that version must
# lie in dist/ already:
# the three archives den-<version>-<system>-amd64 (bash pack.sh --with-image makes them) and
# den-box-<version>-sources.tar.
# The page is web/index.html with its gaps filled. A gap is a name between two pairs of at signs, so that it
# cannot be taken for text. The gaps are: VERSION, then FILE_WINDOWS, FILE_MACOS, FILE_LINUX, FILE_SOURCES (the
# files' names) and SIZE_WINDOWS, SIZE_MACOS, SIZE_LINUX, SIZE_SOURCES (their sizes in whole megabytes, a
# megabyte being a million bytes).
# dist/webex/ is made anew every time, and it is the only folder removed here. The four files in it are hard
# links to those in dist/ where the disk allows that, else copies. So run this again after every pack.sh: an
# archive that pack.sh writes anew can change under its link, and tests/check_web.sh then says that the
# checksums no longer fit.
# The last thing done is tests/check_web.sh on the folder. Required at the end: "check_web: 0 problems".
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

template="web/index.html"
out="dist/webex"
v=""
case "${1:-}" in
  "") if [ $# != 0 ]; then echo "web/make.sh: unknown option: an empty one" >&2; exit 2; fi ;;
  --version)
    if [ $# != 2 ] || [ -z "$2" ]; then echo "web/make.sh: --version needs the version, like 0.2.0-e33e8f2, and nothing after it." >&2; exit 2; fi
    v="$2" ;;
  *) echo "web/make.sh: unknown option: $1" >&2; exit 2 ;;
esac

if [ -z "$v" ]; then
  if ! v="$(bash pack.sh --version)" || [ -z "$v" ]; then
    echo "web/make.sh: pack.sh named no version, so nothing was made." >&2
    exit 1
  fi
fi
case "$v" in
  *[!0-9A-Za-z.-]*) echo "web/make.sh: the version \"$v\" holds a character that does not belong in a file name, so nothing was made." >&2; exit 1 ;;
esac

win="den-$v-windows-amd64.zip"
mac="den-$v-macos-amd64.tar.gz"
lin="den-$v-linux-amd64.tar.gz"
src="den-box-$v-sources.tar"
for f in "$win" "$mac" "$lin"; do
  if [ ! -f "dist/$f" ]; then
    echo "web/make.sh: the archive dist/$f is not there (bash pack.sh --with-image makes it), so nothing was made." >&2
    exit 1
  fi
done
if [ ! -f "dist/$src" ]; then
  echo "web/make.sh: the source code of the parts of others, dist/$src, is not there, so nothing was made." >&2
  exit 1
fi
for f in "$template" THIRD_PARTY.md; do
  if [ ! -f "$f" ]; then echo "web/make.sh: $f is not there, so nothing was made." >&2; exit 1; fi
done

# the size as the page names it: whole megabytes, and never 0
mb() {
  local b
  b="$(wc -c < "$1")"
  b=$(( (b + 500000) / 1000000 ))
  if [ "$b" -lt 1 ]; then b=1; fi
  echo "$b"
}

# the page first, beside the folder: a gap left open stops the work before anything is removed
page="$(mktemp)"
trap 'rm -f "$page"' EXIT
sed -e "s|@@VERSION@@|$v|g" \
    -e "s|@@FILE_WINDOWS@@|$win|g" -e "s|@@SIZE_WINDOWS@@|$(mb "dist/$win")|g" \
    -e "s|@@FILE_MACOS@@|$mac|g"   -e "s|@@SIZE_MACOS@@|$(mb "dist/$mac")|g" \
    -e "s|@@FILE_LINUX@@|$lin|g"   -e "s|@@SIZE_LINUX@@|$(mb "dist/$lin")|g" \
    -e "s|@@FILE_SOURCES@@|$src|g" -e "s|@@SIZE_SOURCES@@|$(mb "dist/$src")|g" \
    "$template" > "$page"
left="$(grep -o -E '@@[A-Za-z0-9_]*(@@)?' "$page" | sort -u | tr '\n' ' ' || true)"
if [ -n "$left" ]; then
  echo "web/make.sh: $template has a gap that this script does not fill: ${left% }. Nothing was made, and $out is as it was." >&2
  exit 1
fi

rm -rf "$out"
mkdir -p "$out"
for f in "$win" "$mac" "$lin" "$src"; do
  cp --reflink=auto "dist/$f" "$out/$f"   # a copy, never a link: pack.sh writes an archive anew in place
done
( cd "$out" && sha256sum "$win" "$mac" "$lin" "$src" > SHA256SUMS )
cp THIRD_PARTY.md "$out/THIRD_PARTY.md"
cat "$page" > "$out/index.html"

echo "made $out for version $v:"
for f in index.html "$win" "$mac" "$lin" "$src" THIRD_PARTY.md SHA256SUMS; do
  echo "  $out/$f  $(( $(wc -c < "$out/$f") / 1024 + 1 )) kB"
done

r=0
bash tests/check_web.sh "$out" || r=$?
if [ "$r" != 0 ]; then
  echo "web/make.sh: the check found something. Do not put $out on the server as it is." >&2
fi
exit "$r"
