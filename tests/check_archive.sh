#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Look into an archive that pack.sh made: it holds exactly what a person needs, no code of the box, none of
# DEN's working records, and it names its image. An archive that carries its image (pack.sh --with-image) holds
# the image's file too, and that file is the one IMAGE names. The installers find the unpacked folder whole.
#   bash tests/check_archive.sh dist/den-<version>.tar.gz        or the .zip, or one that carries its image:
#   bash tests/check_archive.sh dist/den-<version>-linux-amd64.tar.gz
# Where Docker is, "docker compose config" is asked too; elsewhere compose.yml is read as text. The two shell
# installers are started for their look at the folder, in an empty home, with a stand-in "docker" that only
# says no: nothing is installed and the real Docker is not asked.
# Required at the end: "check_archive: 0 problems".
set -u
ours="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/private-words.txt"
archive="${1:-}"
if [ ! -f "$archive" ]; then echo "usage: bash tests/check_archive.sh dist/den-<version>.tar.gz"; exit 2; fi
p=0
ok()  { echo "ok: $*"; }
bad() { echo "PROBLEM: $*"; p=$((p + 1)); }
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
case "$archive" in
  *.zip) python3 -m zipfile -e "$archive" "$tmp" ;;
  *)     tar -C "$tmp" -xzf "$archive" ;;
esac
cd "$tmp" || exit 2

# exactly these, and nothing else
want="den/IMAGE den/LICENSE den/README.txt den/THIRD_PARTY.md den/VERSION den/compose.yml den/compose.mac.yml den/icon.svg
den/install den/install/install-windows.ps1 den/install/texts-windows.txt den/install/uninstall-windows.ps1
den/install-linux.sh den/install-macos.command den/install-windows.bat
den/uninstall-linux.sh den/uninstall-macos.command den/uninstall-windows.bat"
# an archive that carries its image holds, beside these, the image's file as IMAGE names it
carried=""
for key in AMD64 ARM64; do
  f="$(sed -n "s/^DEN_IMAGE_${key}_FILE=//p" den/IMAGE 2>/dev/null | tr -d '\r')"
  if [ -n "$f" ] && [ -f "den/$f" ]; then carried="$carried $key:$f"; fi
done
have="$(find den -mindepth 1 | sort)"
missing=""; extra=""
for f in $want; do echo "$have" | grep -q -x -F "$f" || missing="$missing $f"; done
for f in $have; do
  echo "$want" | tr ' ' '\n' | grep -q -x -F "$f" && continue
  case " $carried " in *":${f#den/} "*) continue ;; esac
  extra="$extra $f"
done
if [ -n "$missing" ]; then bad "missing in the archive:$missing"; fi
if [ -n "$extra" ]; then bad "in the archive and not on the list:$extra"; fi
if [ -z "$missing$extra" ]; then ok "the archive holds the $(echo "$want" | wc -w) files and folders of the list, and nothing else but an image file that IMAGE names"; fi
for f in Dockerfile server design template beasts bin image tests docs README.md DEVELOPING.md; do
  if [ -e "den/$f" ]; then bad "the archive carries $f"; fi
done
ok "no Dockerfile, no server/, no design/, no page for developers"

# nothing of DEN's own hosts, tailnet or repository
hits="$(grep -r -n -i -F -e ../../ $([ -f "$ours" ] && echo "-f $ours") den | cut -c1-160)"   # $ours: names of our own computers, one per line; not in the public source
if [ -n "$hits" ]; then bad "a name or a path of DEN's own is in the archive:"; echo "$hits" | sed 's/^/    /'
else ok "a search for ../../ and $([ -f "$ours" ] && wc -l < "$ours" || echo no) names of our own computers finds nothing"
fi

# one number: VERSION, the image's tag, compose.yml
version="$(tr -d '[:space:]' < den/VERSION 2>/dev/null)"
image="$(sed -n 's/^DEN_IMAGE=//p' den/IMAGE 2>/dev/null | tr -d '\r')"
case "$image" in
  *":$version") ok "VERSION is $version and IMAGE names $image" ;;
  *) bad "VERSION is \"$version\" and IMAGE names \"$image\": not one number" ;;
esac
kinds=0
for key in AMD64 ARM64; do
  f="$(sed -n "s/^DEN_IMAGE_${key}_FILE=//p" den/IMAGE)"
  [ -n "$f" ] || continue
  kinds=$((kinds + 1))
  if grep -q -E "^DEN_IMAGE_${key}_SHA256=[0-9a-f]{64}\$" den/IMAGE && grep -q -E "^DEN_IMAGE_${key}_DIGEST=sha256:[0-9a-f]{64}\$" den/IMAGE \
     && grep -q -E "^DEN_IMAGE_${key}_ID=sha256:[0-9a-f]{64}\$" den/IMAGE && grep -q -E "^DEN_IMAGE_${key}_BYTES=[0-9]+\$" den/IMAGE; then
    ok "IMAGE names for $key the file $f with its size, its checksum and the image's two digests"
  else
    bad "IMAGE names the file $f for $key, but not all of BYTES, SHA256, DIGEST and ID"
  fi
done
if [ "$kinds" = 0 ]; then bad "IMAGE names no image file"; fi
if [ "$kinds" = 1 ]; then ok "note: IMAGE names an image for one kind of computer only"; fi

# the image's file, when the archive carries it: the very file IMAGE names, by its size and its checksum
if [ -z "$carried" ]; then
  ok "note: the archive carries no image file. A person needs the image's file beside it, or the image by its name"
fi
for pair in $carried; do
  key="${pair%%:*}"; f="${pair#*:}"
  bytes="$(sed -n "s/^DEN_IMAGE_${key}_BYTES=//p" den/IMAGE | tr -d '\r')"
  sum="$(sed -n "s/^DEN_IMAGE_${key}_SHA256=//p" den/IMAGE | tr -d '\r')"
  if [ "$(stat -c %s "den/$f")" = "$bytes" ] && [ "$(sha256sum "den/$f" | cut -d' ' -f1)" = "$sum" ]; then
    ok "the archive carries the image's file $f ($(( bytes / 1000000 )) MB): its size and its checksum are those in IMAGE"
  else
    bad "the image's file $f in the archive is not the one IMAGE names: its size or its checksum differs"
  fi
done
case "$archive" in
  *-linux-*|*-macos-*|*-windows-*) if [ -z "$carried" ]; then bad "the archive's name says that it carries its image, and no image file that IMAGE names is in it"; fi ;;
esac
if [ "$(grep -c -E '^ *image: ' den/compose.yml)" = 1 ] && grep -q -x -F "    image: $image" den/compose.yml && ! grep -q -E '^ *build:' den/compose.yml; then
  ok "compose.yml names the image $image and builds nothing"
else
  bad "compose.yml does not name the image $image alone, or it has a build"
fi
if docker compose version >/dev/null 2>&1; then
  conf="$(cd den && docker compose -f compose.yml config 2>&1)"
  if echo "$conf" | grep -q -x -F "    image: $image" && ! echo "$conf" | grep -q -E '^ *build:'; then
    ok "docker compose config names the image $image and no build"
  else
    bad "docker compose config does not name the image $image alone:"; echo "$conf" | head -12 | sed 's/^/    /'
  fi
else
  ok "note: no Docker here, so docker compose config was not asked"
fi

# the texts for the person
if tr -d '\r' < den/LICENSE | sha256sum | grep -q "^0d96a4ff68ad6d4b"; then ok "LICENSE is the text of the AGPL, version 3, as gnu.org has it"; else bad "LICENSE is not the text of the AGPL as gnu.org has it"; fi
if grep -n -i "MIT licen\|MIT-Li\|licence MIT\|licencia MIT" den/README.txt | grep -q .; then bad "README.txt still names the MIT licence for Denmates"; else ok "README.txt names the AGPL ($(grep -c AGPL den/README.txt) times)"; fi
if [ -s den/THIRD_PARTY.md ]; then ok "THIRD_PARTY.md is there ($(wc -l < den/THIRD_PARTY.md) lines)"; else bad "THIRD_PARTY.md is empty"; fi
langs=0
for h in DEUTSCH FRANÇAIS ITALIANO ENGLISH ESPAÑOL; do if grep -q "^$h" den/README.txt; then langs=$((langs + 1)); fi; done
if [ "$langs" = 5 ]; then ok "README.txt speaks German, French, Italian, English and Spanish"; else bad "README.txt has $langs of the five languages"; fi
case "$archive" in
  *.zip)
    crlf=1
    for f in den/*.bat den/install/*.ps1 den/README.txt; do
      if [ "$(grep -c -v $'\r$' "$f")" != 0 ]; then crlf=0; bad "$f has lines without the Windows line end"; fi
    done
    if [ "$crlf" = 1 ]; then ok "the Windows scripts and README.txt have Windows line ends"; fi ;;
  *)
    run=1
    for f in den/*.sh den/*.command; do
      if [ ! -x "$f" ] || grep -q $'\r' "$f"; then run=0; bad "$f cannot be run, or has Windows line ends"; fi
    done
    if [ "$run" = 1 ]; then ok "the scripts for Linux and macOS may be run"; fi ;;
esac

# The installers' own look at the unpacked folder. Each of the two shell installers says "not complete" and
# stops when a file it needs is missing; here each is started in an empty home with a "docker" that only says
# no, and it must get as far as its first step. Without the file IMAGE it must stop at the folder.
tools="$tmp/tools"; mkdir -p "$tools" "$tmp/home"
for c in bash sh sed cat head tr dirname grep cut env; do ln -s "$(command -v "$c")" "$tools/$c"; done
for c in docker defaults sysctl; do printf '#!/bin/sh\nexit 1\n' > "$tools/$c"; chmod +x "$tools/$c"; done
for c in sleep open; do printf '#!/bin/sh\nexit 0\n' > "$tools/$c"; chmod +x "$tools/$c"; done
look() { env -i HOME="$tmp/home" USER=nobody LANG=C PATH="$tools" bash "$1" --yes --no-open 2>&1 < /dev/null; }
cp -r den "$tmp/den-part"; rm -f "${tmp:?}/den-part/IMAGE"
for f in install-linux.sh install-macos.command; do
  said="$(look "den/$f")"
  if echo "$said" | grep -q '1/6 ' && ! echo "$said" | grep -q 'not complete'; then
    ok "$f finds the unpacked folder whole and goes on to its first step"
  else
    bad "$f does not find the unpacked folder whole:"; echo "$said" | head -5 | sed 's/^/    /'
  fi
  said="$(look "$tmp/den-part/$f")"
  if echo "$said" | grep -q 'not complete: IMAGE' && ! echo "$said" | grep -q '1/6 '; then
    ok "$f stops at a folder without the file IMAGE"
  else
    bad "$f does not stop at a folder without the file IMAGE:"; echo "$said" | head -5 | sed 's/^/    /'
  fi
done
if [ -e "$tmp/home/.local" ] || [ -e "$tmp/home/DENMATES" ]; then bad "an installer wrote into the home folder before its first step"; fi
# The Windows installer cannot be started here. The files it looks for are read out of it: each must be there.
lost=""
for f in $(sed -n 's/^\$Ours = //p' den/install/install-windows.ps1 | tr -d '",\r') install/uninstall-windows.ps1 \
         $(sed -n 's/^if not exist "%~dp0\([^"]*\)".*/\1/p' den/install-windows.bat | tr '\\' '/' | tr -d '\r'); do
  [ -f "den/$f" ] || lost="$lost $f"
done
looked="$(sed -n 's/^\$Ours = //p' den/install/install-windows.ps1 | tr -d '",\r' | wc -w)"
if [ -z "$lost" ] && [ "$looked" -ge 6 ]; then
  ok "every file install-windows.bat and install-windows.ps1 look for is in the folder ($looked and the folder install)"
else
  bad "install-windows.bat or install-windows.ps1 looks for files that are not in the folder:$lost (read: $looked)"
fi

echo "check_archive: $p problems"
[ "$p" = 0 ]
