#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Look into a source bundle that build-sources.sh made, against the list of packages of the image it is for
# (dist/den-box-<version>-linux-<kind>.packages.txt, written by build-image.sh). Needs no Docker and no net.
#   bash tests/check_sources.sh dist/den-box-<version>-sources.tar dist/den-box-<version>-linux-amd64.packages.txt
# It checks: the bundle is one folder with README.txt, MANIFEST.txt, SHA256SUMS, ubuntu/ and python/, and its
# files belong to nobody in particular; every package of the list has its line in the manifest, in the
# installed version, and the manifest names no other; every file a line names is in the bundle, and the bundle
# holds no file that no line names; every Ubuntu package has its source: a .dsc of the source package and the
# version the line gives, and every file that .dsc names, with the size and the checksum the .dsc gives; every
# file has the checksum SHA256SUMS gives; no file is empty.
# It unpacks the bundle into a temporary folder (TMPDIR), which takes as much room as the bundle.
# Required at the end: "check_sources: 0 problems".
set -u
bundle="${1:-}"; list="${2:-}"
if [ ! -f "$bundle" ] || [ ! -f "$list" ]; then
  echo "usage: bash tests/check_sources.sh dist/den-box-<version>-sources.tar dist/den-box-<version>-linux-amd64.packages.txt"
  exit 2
fi
p=0
ok()  { echo "ok: $*"; }
bad() { echo "PROBLEM: $*"; p=$((p + 1)); }
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
want="$(basename "$bundle" .tar)"

# the files belong to nobody in particular, and all lie in the one folder
tar --numeric-owner -tvf "$bundle" > "$tmp/listing" 2>/dev/null || bad "tar cannot read $bundle"
n="$(awk '$2 != "0/0"' "$tmp/listing" | wc -l)"
if [ "$n" = 0 ]; then ok "all $(wc -l < "$tmp/listing") entries of the bundle belong to owner 0"
else bad "$n entries of the bundle name an owner other than 0, the first: $(awk '$2 != "0/0" { print $2 " " $NF; exit }' "$tmp/listing")"
fi
mkdir "$tmp/x"
tar -C "$tmp/x" -xf "$bundle" 2>/dev/null || bad "the bundle does not unpack"
tops="$(ls -A "$tmp/x" | tr '\n' ' ')"
if [ "$tops" = "$want " ] && [ -d "$tmp/x/$want" ]; then ok "one folder: $want/"
else bad "the bundle must unpack to the one folder $want/. It holds: $tops"
fi
top="$tmp/x/$want"
if [ ! -d "$top" ]; then echo "check_sources: $p problems"; exit 1; fi
for f in README.txt MANIFEST.txt SHA256SUMS; do
  [ -f "$top/$f" ] || bad "$f is missing"
done
for d in ubuntu python; do
  [ -d "$top/$d" ] || bad "the folder $d/ is missing"
done
other="$(cd "$top" && ls -A | grep -v -x -E 'README\.txt|MANIFEST\.txt|SHA256SUMS|ubuntu|python|go' | tr '\n' ' ')"
[ -z "$other" ] || bad "the bundle holds what does not belong in it: $other"
if [ ! -f "$top/MANIFEST.txt" ]; then echo "check_sources: $p problems"; exit 1; fi
if grep -q -F "$(echo "$want" | sed 's/^den-box-//; s/-sources$//')" "$top/README.txt" 2>/dev/null; then
  ok "README.txt names the version: $(head -1 "$top/README.txt")"
else
  bad "README.txt does not name the version of $want"
fi

# no file is empty
empty="$(cd "$top" && find . -type f -empty | sed 's|^\./||' | tr '\n' ' ')"
if [ -z "$empty" ]; then ok "no file is empty"; else bad "empty files: $empty"; fi

# every file of the bundle with its size and its checksum, and what each .dsc says
( cd "$top" && find ubuntu python go -type f 2>/dev/null | LC_ALL=C sort > "$tmp/files" )
( cd "$top" && while IFS= read -r f; do echo "$(stat -c %s "$f") $(sha256sum "$f" | cut -d' ' -f1) $f"; done < "$tmp/files" > "$tmp/have" )
: > "$tmp/dsc"
for d in "$top"/ubuntu/*.dsc; do
  [ -f "$d" ] || continue
  awk -v f="ubuntu/${d##*/}" '
    /^-----BEGIN PGP SIGNATURE/ { exit }
    /^Source: / && !s { s = 1; print f, "source", $2 }
    /^Version: / && !v { v = 1; print f, "version", $2 }
    /^Checksums-Sha256:/ { inside = 1; next }
    inside && /^ / && NF == 3 { print f, "file", $1, $2, $3; next }
    { inside = 0 }' "$d" >> "$tmp/dsc"
done
grep -v '^#' "$top/MANIFEST.txt" > "$tmp/manifest"

out="$(awk -F'\t' -v LIST="$list" -v HAVE="$tmp/have" -v DSC="$tmp/dsc" -v SUMS="$top/SHA256SUMS" '
  function bad(t) { print "PROBLEM: " t }
  function noepoch(v) { sub(/^[0-9]+:/, "", v); return v }
  BEGIN {
    while ((getline line < HAVE) > 0) { split(line, a, " "); size[a[3]] = a[1]; sum[a[3]] = a[2]; nfiles++ }
    while ((getline line < DSC) > 0) {
      split(line, a, " ")
      if (a[2] == "source") dsrc[a[1]] = a[3]
      else if (a[2] == "version") dver[a[1]] = a[3]
      else { dn[a[1]]++; dfile[a[1], dn[a[1]]] = a[5]; dsum[a[1], dn[a[1]]] = a[3]; dsize[a[1], dn[a[1]]] = a[4] }
    }
    # the list of the image: "ubuntu <package> <version>", "python <package>==<version>", "tailscale <version>"
    while ((getline line < LIST) > 0) {
      if (line == "") continue
      split(line, a, " ")
      if (a[1] == "ubuntu") { k = "ubuntu\t" a[2]; v = a[3] }
      else if (a[1] == "python") { split(a[2], b, "=="); k = "python\t" b[1]; v = b[2] }
      else if (a[1] == "tailscale") { k = "tailscale\ttailscale"; v = a[2] }
      else { bad("the list of packages has a line this check does not know: " line); continue }
      listed[k] = v; nlist++
    }
  }
  {
    if (NF != 7) { bad("a line of the manifest has " NF " fields, not 7: " $0); next }
    k = $1 "\t" $2
    if ($1 == "ubuntu" || $1 == "python" || $1 == "tailscale") {
      if (k in seen) bad("the manifest has two lines for " $1 " " $2)
      seen[k] = $3
      if (!(k in listed)) bad("the manifest names " $1 " " $2 " " $3 ", which is not in the image by its list")
      else if (listed[k] != $3) bad("the manifest gives " $1 " " $2 " in version " $3 ", the image holds " listed[k])
    }
    if ($6 ~ /^none:/) {
      if ($1 == "ubuntu") bad("the Ubuntu package " $2 " " $3 " has no source in the bundle: " $6)
      else { none++; if ($1 != "go") nonelist = nonelist "\n      " $1 " " $2 " " $3 ": " substr($6, 7) }
      next
    }
    n = split($6, f, " ")
    if (n == 0) { bad("the manifest names no file for " $1 " " $2); next }
    ndsc = 0
    delete inline
    for (i = 1; i <= n; i++) {
      named[f[i]] = 1; inline[f[i]] = 1
      if (!(f[i] in size)) { if (!(f[i] in told)) bad("the manifest names " f[i] " for " $1 " " $2 ", and the bundle does not hold it"); told[f[i]] = 1 }
      if (f[i] ~ /\.dsc$/) { ndsc++; d = f[i] }
    }
    if ($1 == "python" && $6 ~ /^python\// && index($6, "-" $3 ".") == 0) bad("the file of the Python package " $2 " " $3 " does not carry that version in its name: " $6)
    if ($6 !~ /^ubuntu\//) { others[$6] = 1; next }
    # a source package of Ubuntu: its .dsc is the one of that name and version, and names the other files
    src[$4 " " $5] = 1
    if (ndsc != 1) { bad($1 " " $2 ": its line names " ndsc " .dsc files, not one"); next }
    if (d != "ubuntu/" $4 "_" noepoch($5) ".dsc") bad($1 " " $2 ": its .dsc is " d ", not the one of " $4 " " $5)
    if (!(d in size)) next
    if (dsrc[d] != $4 || dver[d] != $5) bad(d " is the source package " dsrc[d] " " dver[d] ", the manifest says " $4 " " $5 " for " $2)
    if (dn[d] == 0) bad(d " names no files with checksums")
    if (d in checked) { if (checked[d] != $6) bad("the lines for the source package " $4 " name different files"); next }
    checked[d] = $6
    if (n != dn[d] + 1) bad("the line of " $2 " names " n - 1 " files beside " d ", the .dsc names " dn[d])
    for (i = 1; i <= dn[d]; i++) {
      x = "ubuntu/" dfile[d, i]
      if (!(x in inline)) bad(d " names " dfile[d, i] ", and the manifest does not")
      if (!(x in size)) { if (!(x in told)) bad(d " names " dfile[d, i] ", and the bundle does not hold it"); told[x] = 1; continue }
      if (size[x] != dsize[d, i]) bad(x " has " size[x] " bytes, " d " says " dsize[d, i])
      else if (sum[x] != dsum[d, i]) bad(x " is not the file " d " names: its checksum differs")
    }
  }
  END {
    for (k in listed) if (!(k in seen)) { split(k, a, "\t"); bad(a[1] " " a[2] " " listed[k] " is in the image and has no line in the manifest") }
    for (x in size) if (!(x in named)) bad("the bundle holds " x ", which no line of the manifest names")
    # SHA256SUMS: every file, with its checksum, and no other
    while ((getline line < SUMS) > 0) {
      x = substr(line, 67); nsums++
      if (!(x in size)) bad("SHA256SUMS names " x ", and the bundle does not hold it")
      else if (substr(line, 1, 64) != sum[x]) bad(x " has another checksum than SHA256SUMS gives: the file was changed")
      insums[x] = 1
    }
    for (x in size) if (!(x in insums)) bad("SHA256SUMS does not name " x)
    for (s in src) nsrc++
    for (o in others) nother++
    print "ok: read " nlist " packages of the image and " NR " lines of the manifest"
    print "ok: " nsrc " source packages of Ubuntu and " nother + 0 " other sources, " nfiles " files, " nsums " checksums in SHA256SUMS"
    if (none) print "ok: " none " lines name no source, each with its reason (Go modules by the licence on Tailscale'"'"'s list); the others:" nonelist
  }' "$tmp/manifest")"
echo "$out"
p=$((p + $(echo "$out" | grep -c '^PROBLEM: ')))

echo "check_sources: $p problems"
[ "$p" = 0 ]
