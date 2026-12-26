#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Make the two files a person downloads: dist/den-<version>.tar.gz (Linux and macOS) and dist/den-<version>.zip
# (Windows). Each unpacks to a folder "den" with the installers on top, compose.yml, VERSION, IMAGE (the name
# and the checksums of this version's image), the icon, README.txt for the person, LICENSE and THIRD_PARTY.md.
# The box itself is not in these two: it is the image, built once by build-image.sh, whose files lie beside
# the archives in dist/. A person then needs two files: the archive, and the image's file for their kind of
# computer, put beside the archive or into the unpacked folder. Nothing is published by this script.
#   bash pack.sh             pack. The image of this version must be built first: bash build-image.sh
#   bash pack.sh --with-image   also make the archives that carry their image: the same folder "den" with the
#                            image's file in it, so that a person downloads one file, unpacks it and starts the
#                            installer. One per system and kind of computer that has an image:
#                            den-<version>-windows-<amd64|arm64>.zip, den-<version>-macos-<amd64|arm64>.tar.gz,
#                            den-<version>-linux-<amd64|arm64>.tar.gz (the last two hold the same).
#   bash pack.sh --version   print the version and stop. It is the number in VERSION. Between two numbers the
#                            commit is added (0.2.0-1a2b3c4), and "-changed" when files are not committed.
#   bash pack.sh --shipped   write beasts/shipped.sha256 anew from git history, then stop. To run after every
#                            commit that changes template/ or beasts/ (bin/den-upgrade-beasts reads the list).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

# The version. A number needs an entry in CHANGELOG.md. The number belongs to the commit that wrote it into
# VERSION: packed from any later state of this folder, the archive lies between two numbers and says so.
version() {
  local n c mark=""
  n="$(tr -d '[:space:]' < VERSION)"
  case "$n" in
    ""|*[!0-9.]*) echo "pack.sh: VERSION must hold a number like 0.2.0. It holds: \"$n\"." >&2; return 1 ;;
  esac
  if ! grep -q -E "^## ${n//./\\.}( |\$)" CHANGELOG.md 2>/dev/null; then
    echo "pack.sh: CHANGELOG.md has no entry for version $n. Write there what changed, under a line \"## $n\"." >&2
    return 1
  fi
  if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    c="$(git log -1 --format=%h -- VERSION)"
    if [ -z "$c" ] || ! git diff --quiet "$c" HEAD -- .; then mark="-$(git rev-parse --short HEAD)"; fi
    if [ -n "$(git status --porcelain -- .)" ]; then mark="-$(git rev-parse --short HEAD)-changed"; fi
  else
    echo "pack.sh: no git here, so the version is the number in VERSION as it stands." >&2
  fi
  echo "$n$mark"
}

list="beasts/shipped.sha256"
with_image=0
case "${1:-}" in
  --shipped)
    if ! DEN_APP="$PWD" bin/den-upgrade-beasts --shipped > "$list.new" || ! grep -q -v '^#' "$list.new"; then
      rm -f "$list.new"
      echo "pack.sh: no version read from git history. $list is left as it is." >&2
      exit 1
    fi
    mv "$list.new" "$list"
    echo "$list: $(grep -c -v '^#' "$list") versions"
    exit 0 ;;
  --version) version; exit ;;
  --with-image) with_image=1 ;;
  "") ;;
  *) echo "pack.sh: unknown option: $1" >&2; exit 2 ;;
esac

# the list must hold every committed version of the box's files: say so when it does not
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  DEN_APP="$PWD" bin/den-upgrade-beasts --shipped 2>/dev/null | cmp -s - "$list" \
    || echo "pack.sh: $list is not current. Run: bash pack.sh --shipped" >&2
fi

if ! v="$(version)"; then echo "pack.sh: nothing was packed." >&2; exit 1; fi
out="dist"
# the image of this version: build-image.sh wrote its name and checksums into a small file
names="$out/den-box-$v.image"
if [ ! -f "$names" ]; then
  echo "pack.sh: the image of version $v is not built yet: $names is missing." >&2
  echo "Build it first (bash build-image.sh), or copy that file here from where it was built. Nothing was packed." >&2
  exit 1
fi
image="$(sed -n 's/^DEN_IMAGE=//p' "$names")"
case "$image" in
  *":$v") ;;
  *) echo "pack.sh: $names names the image \"$image\". That is not version $v. Nothing was packed." >&2; exit 1 ;;
esac
if ! grep -q -E '^DEN_IMAGE_(AMD64|ARM64)_FILE=.' "$names"; then
  echo "pack.sh: $names names no image file: the build of version $v did not end well. Nothing was packed." >&2
  exit 1
fi

stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
mkdir -p "$out" "$stage/den"
cp -r install "$stage/den/"
cp compose.yml compose.mac.yml README.txt LICENSE THIRD_PARTY.md \
   install-linux.sh uninstall-linux.sh install-macos.command uninstall-macos.command \
   install-windows.bat uninstall-windows.bat "$stage/den/"
cp server/static/icon.svg "$stage/den/icon.svg"
cp "$names" "$stage/den/IMAGE"
printf '%s\n' "$v" > "$stage/den/VERSION"
# compose.yml in the archive names this version's image, and builds nothing
sed -i "s|^\( *image: \).*|\1$image|" "$stage/den/compose.yml"
if [ "$(grep -c -F "image: $image" "$stage/den/compose.yml")" != 1 ] || grep -q -E '^ *build:' "$stage/den/compose.yml"; then
  echo "pack.sh: compose.yml could not be made to name the image $image and nothing else. Nothing was packed." >&2
  exit 1
fi
chmod +x "$stage"/den/*.sh "$stage"/den/*.command   # a Mac opens a .command file only when it may be run

# the image files of this version, for the archives that carry their image: "kind file" per line
images=""
if [ "$with_image" = 1 ]; then
  for kind in amd64 arm64; do
    key="$(echo "$kind" | tr '[:lower:]' '[:upper:]')"
    f="$(sed -n "s/^DEN_IMAGE_${key}_FILE=//p" "$names")"
    [ -n "$f" ] || continue
    if [ ! -f "$out/$f" ]; then
      echo "pack.sh: the image file $out/$f is not here. Copy it here from where it was built. Nothing was packed." >&2
      exit 1
    fi
    if [ "$(sha256sum "$out/$f" | cut -d' ' -f1)" != "$(sed -n "s/^DEN_IMAGE_${key}_SHA256=//p" "$names")" ]; then
      echo "pack.sh: $out/$f is not the file that $names names: its checksum differs. Nothing was packed." >&2
      exit 1
    fi
    images="$images$kind $f
"
  done
fi
made=""
# pack_with <system> <kind> <file> <tar|zip>: the folder as it stands in $stage, with the image's file in it
pack_with() {
  local to
  ln "$out/$3" "$stage/den/$3" 2>/dev/null || cp "$out/$3" "$stage/den/$3"
  if [ "$4" = zip ]; then
    to="$out/den-$v-$1-$2.zip"; rm -f "$to"
    ( cd "$stage" && python3 -m zipfile -c "$OLDPWD/$to" den )
  else
    # the image's file is packed already: the quickest gzip is enough for the folder around it
    to="$out/den-$v-$1-$2.tar.gz"
    tar -C "$stage" --owner=0 --group=0 --numeric-owner -cf - den | gzip -1 > "$to"
  fi
  rm -f "$stage/den/$3"
  made="$made $to"
}

# the files belong to nobody in particular: the name of whoever packs stays out of the archive
tar -C "$stage" --owner=0 --group=0 --numeric-owner -czf "$out/den-$v.tar.gz" den
made="$made $out/den-$v.tar.gz"
while read -r kind f; do
  [ -n "$kind" ] || continue
  pack_with linux "$kind" "$f" tar
  # a Mac unpacks a .tar.gz with a double click; what it holds is the same as for Linux
  cp "$out/den-$v-linux-$kind.tar.gz" "$out/den-$v-macos-$kind.tar.gz"
  made="$made $out/den-$v-macos-$kind.tar.gz"
done <<LIST
$images
LIST
# the zip is for Windows: CRLF for the Windows scripts and the README, as Notepad and cmd expect (exactly one
# CR per line, also when the checkout already had CRLF), and the mark at the README's start by which an older
# Notepad knows the letters with accents
sed -i 's/\r*$/\r/' "$stage"/den/*.bat "$stage"/den/install/*.ps1 "$stage/den/README.txt"
sed -i '1s/^\(\xef\xbb\xbf\)\?/\xef\xbb\xbf/' "$stage/den/README.txt"
rm -f "$out/den-$v.zip"
( cd "$stage" && python3 -m zipfile -c "$OLDPWD/$out/den-$v.zip" den )
made="$made $out/den-$v.zip"
while read -r kind f; do
  [ -n "$kind" ] || continue
  pack_with windows "$kind" "$f" zip
done <<LIST
$images
LIST

echo "packed version $v, for the image $image:"
for f in $made; do echo "  $f  $(( $(stat -c %s "$f") / 1024 + 1 )) kB"; done
for kind in "AMD64:Intel and AMD computers" "ARM64:ARM computers (a Mac with Apple's own chip)"; do
  f="$(sed -n "s/^DEN_IMAGE_${kind%%:*}_FILE=//p" "$names")"
  if [ -z "$f" ] && [ "${kind%%:*}" = ARM64 ] && grep -q '^DEN_IMAGE_AMD64_FILE=.' "$names"; then
    echo "  ${kind#*:}: this version has NO image for them. The installers give them the image for Intel and AMD, which Docker runs through its translation, more slowly."
  elif [ -z "$f" ]; then
    echo "  ${kind#*:}: this version has NO image for them. Nobody with such a computer can install it."
  elif [ -f "$out/$f" ]; then
    echo "  ${kind#*:}: the image file is $out/$f"
  else
    echo "  ${kind#*:}: the image file is $f. It is not in $out/ here."
  fi
done
if [ "$with_image" = 0 ]; then
  echo "  The two archives hold no image. A person needs the image's file too, beside the archive or in the unpacked folder."
  echo "  One file that holds both: bash pack.sh --with-image"
fi
