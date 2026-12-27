#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Build the image of one version of Denmates, once, for the two kinds of computers: Intel and AMD
# (linux/amd64) and ARM (linux/arm64, as a Mac with Apple's own chip). The parts are pinned: see the first
# lines of the Dockerfile. Each image is written to a file in dist/ and packed. Then that very file is loaded,
# the box is started from it and asked for its page, its report and a PDF, and tests/check_image.sh looks into
# it. Only then the image counts as built, and dist/den-box-<version>.image names it: the name, the file, the
# checksums. pack.sh puts that small file into the archive. Nothing is pushed or published by this script.
#
#   bash build-image.sh                        both kinds, as far as this computer can build them
#   bash build-image.sh --platform amd64       one kind only: amd64 or arm64
#   bash build-image.sh --version 0.2.0-1a2b3c4   the version, when this folder is a copy without git
#   bash build-image.sh --pack zstd|gzip|layers   how the file is packed; docker load reads all three
#        gzip    the layers plain, the whole file packed with gzip: every Docker reads it. The default.
#        zstd    the same with zstd: the smallest file, but a Docker older than 23 cannot read it
#        layers  each layer packed with zstd inside a plain .tar: a little larger than zstd, but a Docker
#                that keeps its images with containerd then needs about a third less room for the image
#   bash build-image.sh --no-cache             build every step anew, with nothing kept from a build before
#   bash build-image.sh --port 7311            the port on this computer for the test start (7310, and the
#                                              next one for the second kind)
#   bash build-image.sh --pdf-list [version]   print image/pdf-requirements.txt anew, then stop
#
# It needs Docker with buildx and the containerd image store, curl, and zstd or gzip. It runs where Docker is.
# For a build on another computer: copy this folder there without dist/, run it there with
# --version "$(bash pack.sh --version)", and copy dist/den-box-<version>* back.
# What it leaves in Docker: the image den-box:<version>, of this computer's own kind when that was built. The
# test container and its volume (den-imgtest-1, den-imgtest-2) and the test folder are removed.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
die() { echo "build-image.sh: $*" >&2; exit 1; }

# ---------- the list for pip ----------
# WeasyPrint in the version asked for, and what it brings, as pip resolves it on the pinned Ubuntu. For each
# package every file that fits Python 3.12 on Linux, for both kinds of computers, by its checksum from pypi.org.
pdf_list() {
  local want="$1" base snap
  base="$(sed -n 's/^FROM //p' Dockerfile | head -1)"
  snap="$(sed -n 's/^ARG APT_SNAPSHOT=//p' Dockerfile)"
  if [ -z "$want" ]; then want="$(sed -n 's/^weasyprint==\([^ ]*\).*/\1/p' image/pdf-requirements.txt 2>/dev/null)"; fi
  [ -n "$want" ] || die "say which version of WeasyPrint: bash build-image.sh --pdf-list 70.0"
  docker run --rm -i --name den-imgtest-0 -e SNAP="$snap" -e WANT="$want" "$base" sh -s <<'INSIDE'
set -e
export DEBIAN_FRONTEND=noninteractive
printf 'APT::Snapshot "%s";\n' "$SNAP" > /etc/apt/apt.conf.d/50den-snapshot
apt-get -q -o Acquire::https::snapshot.ubuntu.com::Verify-Peer=false update >&2
apt-get -q -o Acquire::https::snapshot.ubuntu.com::Verify-Peer=false install -y --no-install-recommends ca-certificates python3-venv >&2
python3 -m venv /v
/v/bin/pip install --disable-pip-version-check --quiet --dry-run --ignore-installed --only-binary=:all: \
  --report /tmp/report.json "weasyprint==$WANT" >&2
/v/bin/python - <<'PY'
import datetime, json, os, re, sys, urllib.request

def fits(name):
    """A wheel that pip may take for Python 3.12 on Linux with glibc, on an Intel/AMD or an ARM computer."""
    if not name.endswith(".whl"):
        return ""
    py, abi, plat = name[:-4].split("-")[-3:]
    tags = py.split(".")
    python = "py3" in tags or "cp312" in tags or (
        abi == "abi3" and any(re.fullmatch(r"cp3\d+", t) and int(t[3:]) <= 12 for t in tags))
    if not python:
        return ""
    kinds = set()
    for p in plat.split("."):
        if p == "any":
            kinds |= {"amd64", "arm64"}
        elif p.startswith("manylinux") and p.endswith("_x86_64"):
            kinds.add("amd64")
        elif p.startswith("manylinux") and p.endswith("_aarch64"):
            kinds.add("arm64")
    return kinds

found = sorted((re.sub(r"[-_.]+", "-", i["metadata"]["name"]).lower(), i["metadata"]["version"])
               for i in json.load(open("/tmp/report.json"))["install"])
print("# WeasyPrint and what it brings, for the PDFs (bin/den-pdf). pip takes only these files, each checked")
print("# against its checksum: the wheels for Python 3.12 on Linux, for Intel/AMD and for ARM computers.")
print("# Written by: bash build-image.sh --pdf-list   Do not change it by hand. The Dockerfile's first lines")
print("# say how it is renewed.")
print("# Read from pypi.org on %s, resolved by pip on Ubuntu's packages of %s."
      % (datetime.date.today().isoformat(), os.environ["SNAP"]))
for name, version in found:
    with urllib.request.urlopen("https://pypi.org/pypi/%s/%s/json" % (name, version), timeout=60) as r:
        files = json.load(r)["urls"]
    sums, kinds = [], set()
    for f in files:
        k = fits(f["filename"])
        if k:
            sums.append(f["digests"]["sha256"])
            kinds |= k
    for k in ("amd64", "arm64"):
        if k not in kinds:
            print("%s %s: pypi.org has no file for %s computers" % (name, version, k), file=sys.stderr)
    print("%s==%s%s" % (name, version, "".join(" \\\n    --hash=sha256:" + s for s in sorted(sums))))
PY
INSIDE
}

# ---------- which kinds of computers can be built here ----------
native() { case "$(uname -m)" in x86_64|amd64) echo amd64 ;; aarch64|arm64) echo arm64 ;; *) uname -m ;; esac; }
# can_run <amd64|arm64>: can this computer run programs of that kind, also inside a container? Yes when it is
# of that kind itself, when its kernel has an emulation registered that works in a container (binfmt_misc with
# the flag F), or when Docker's builder lists the kind. Says nothing and returns 0, or says why not.
can_run() {
  local arch="$1" magic="" f half=""
  if [ "$arch" = "$(native)" ]; then return 0; fi
  case "$arch" in
    arm64) magic=7f454c460201010000000000000000000200b700 ;;
    amd64) magic=7f454c4602010100000000000000000002003e00 ;;
  esac
  for f in /proc/sys/fs/binfmt_misc/*; do
    case "$f" in */register|*/status) continue ;; esac
    [ -f "$f" ] || continue
    if [ "$(head -1 "$f")" = enabled ] && grep -q "^magic $magic" "$f"; then
      if grep -q '^flags:.*F' "$f"; then return 0; fi
      half="${f##*/}"
    fi
  done
  if docker buildx inspect 2>/dev/null | grep -E '^ *Platforms:' | grep -q "linux/$arch"; then return 0; fi
  if [ -n "$half" ]; then
    echo "its kernel has an emulation registered ($half), but without the flag F, so it does not work inside a container"
  else
    echo "its kernel has no emulation registered for them (/proc/sys/fs/binfmt_misc), and Docker's builder lists no linux/$arch"
  fi
  return 1
}

# ---------- the options ----------
name="${DEN_IMAGE_NAME:-den-box}"
version=""; platforms="all"; pack="gzip"; nocache=0; port=7310
while [ $# -gt 0 ]; do
  case "$1" in
    --version|--platform|--pack|--port) [ $# -ge 2 ] || die "$1 needs a value" ;;
  esac
  case "$1" in
    --version)  version="$2"; shift 2 ;;
    --platform) platforms="$2"; shift 2 ;;
    --pack)     pack="$2"; shift 2 ;;
    --port)     port="$2"; shift 2 ;;
    --no-cache) nocache=1; shift ;;
    --pdf-list) pdf_list "${2:-}"; exit 0 ;;
    *) die "unknown option: $1" ;;
  esac
done

number="$(tr -d '[:space:]' < VERSION)"
# pack.sh knows the version: the number needs its entry in CHANGELOG.md, and between two numbers the commit is added
if ! said="$(bash pack.sh --version 2>&1)"; then echo "$said" >&2; die "nothing was built."; fi
if [ -z "$version" ]; then
  version="$(echo "$said" | tail -n 1)"
  echo "$said" | sed '$d' >&2
fi
case "$version" in
  "$number"|"$number"-*) ;;
  *) die "the version $version does not begin with the number in VERSION ($number). Nothing was built." ;;
esac
case "$version" in *[!A-Za-z0-9_.-]*) die "the version $version cannot be an image's tag: only letters, figures, dot, dash and underscore." ;; esac
case "$pack" in
  zstd)   ext=.zst; layers="compression=uncompressed"; packer=zstd ;;
  gzip)   ext=.gz;  layers="compression=uncompressed"; packer=gzip ;;
  layers) ext="";   layers="compression=zstd,compression-level=19"; packer=tar ;;
  *) die "--pack takes zstd, gzip or layers" ;;
esac
case "$port" in ""|*[!0-9]*) die "--port takes a number" ;; esac
for tool in docker curl tar sha256sum "$packer"; do
  command -v "$tool" >/dev/null 2>&1 || die "$tool is not on this computer. Nothing was built."
done
docker info >/dev/null 2>&1 || die "Docker does not answer here. Start it, or get the right to use it. Nothing was built."
docker buildx version >/dev/null 2>&1 || die "this Docker has no buildx. Nothing was built."
docker info --format '{{.DriverStatus}}' | grep -q 'io.containerd.snapshotter' \
  || die "this Docker keeps its images the old way. The build needs the containerd image store (what a new install of Docker 29 has), which can write an image file with layers not yet packed. Nothing was built."
host="$(native)"; other=arm64
if [ "$host" = arm64 ]; then other=amd64; fi
case "$platforms" in
  all) want="$other $host"; [ "$host" = amd64 ] || [ "$host" = arm64 ] || want="arm64 amd64" ;;   # this computer's own kind last: its image stays in Docker
  amd64|arm64) want="$platforms" ;;
  *) die "--platform takes amd64, arm64 or all" ;;
esac

image="$name:$version"; out="dist"; base="${name##*/}-$version"; names="$out/$base.image"
mkdir -p "$out"

# ---------- one kind: build, pack, load, start, ask, look, note ----------
test_c=""; test_dir=""; half_file=""
cleanup() {
  if [ -n "$test_c" ]; then
    docker rm -f "$test_c" >/dev/null 2>&1 || true
    docker volume rm "$test_c" >/dev/null 2>&1 || true
  fi
  if [ -n "$test_dir" ]; then rm -rf "$test_dir"; fi
  if [ -n "$half_file" ]; then rm -f "$half_file"; fi
}
trap cleanup EXIT

# what the name file holds for one kind, taken from the file as it is (so that a build of one kind keeps the other)
kept() { if [ -f "$names" ] && grep -q -x "DEN_IMAGE=$image" "$names"; then grep "^DEN_IMAGE_$1_" "$names" || true; fi; }
write_names() {   # write_names <AMD64 lines> <ARM64 lines>
  {
    echo "# Denmates $version: the image this version starts. Written by build-image.sh; pack.sh puts it into"
    echo "# the archive as IMAGE. An installer takes the file of its kind of computer (docker load -i <FILE>;"
    echo "# SHA256 and BYTES are that file's) or the image by its name. After that,"
    echo "#   docker image inspect --format '{{.Id}}' <DEN_IMAGE>"
    echo "# must give DIGEST (a Docker that keeps its images with containerd, as new installs do) or ID (the"
    echo "# others). Anything else is not this version's image."
    echo "DEN_IMAGE=$image"
    echo "# Intel and AMD computers (linux/amd64)"
    if [ -n "$1" ]; then echo "$1"; else echo "# not built"; fi
    echo "# ARM computers, as a Mac with Apple's own chip (linux/arm64)"
    if [ -n "$2" ]; then echo "$2"; else echo "# not built"; fi
  } > "$names.new"
  mv "$names.new" "$names"
}

build_one() {
  local arch="$1" n=1 key tar file old p c dir config digest id was t0 t1 i ok list lines
  local opts=()
  if [ "$arch" = arm64 ]; then n=2; fi
  key="$(echo "$arch" | tr '[:lower:]' '[:upper:]')"
  p=$((port + n - 1)); c="den-imgtest-$n"; dir="$PWD/$out/imgtest-$n"
  tar="$out/$base-linux-$arch.tar"; file="$tar$ext"
  if [ "$nocache" = 1 ]; then opts+=(--no-cache); fi

  echo "== linux/$arch: building $image"
  # until this build has ended well, the name file names no image of this kind
  if [ "$key" = AMD64 ]; then write_names "" "$(kept ARM64)"; else write_names "$(kept AMD64)" ""; fi
  half_file="$tar"; t0=$SECONDS
  docker buildx build --platform "linux/$arch" ${opts[@]+"${opts[@]}"} --provenance=false --sbom=false \
    --build-arg "DEN_VERSION=$version" \
    --output "type=docker,dest=$tar,name=$image,$layers,force-compression=true" .
  echo "linux/$arch: built in $((SECONDS - t0)) s, the file is $(( $(stat -c %s "$tar") / 1000000 )) MB"
  config="sha256:$(tar -xOf "$tar" manifest.json | grep -o '"Config":"blobs/sha256/[0-9a-f]\{64\}"' | grep -o '[0-9a-f]\{64\}')"
  digest="$(tar -xOf "$tar" index.json | grep -o 'sha256:[0-9a-f]\{64\}' | head -1)"
  # one file per kind of computer: an older one of this version, packed another way, goes
  for old in "$tar.zst" "$tar.gz"; do rm -f "$old"; done
  t0=$SECONDS
  case "$pack" in
    zstd) zstd -q -19 -T0 "$tar"; rm -f "$tar" ;;
    gzip) gzip -9 "$tar" ;;
    layers) ;;
  esac
  half_file=""
  if [ "$pack" != layers ]; then
    echo "linux/$arch: packed with $pack in $((SECONDS - t0)) s: $file, $(( $(stat -c %s "$file") / 1000000 )) MB"
  fi

  # the file a person gets is the one that is tried: load it, and Docker must show the image it holds
  was="$(docker image inspect --format '{{.Id}}' "$image" 2>/dev/null || true)"
  t1=$SECONDS
  docker load -q -i "$file" >/dev/null
  id="$(docker image inspect --format '{{.Id}}' "$image")"
  if [ "$id" != "$digest" ] && [ "$id" != "$config" ]; then
    die "after docker load, $image is $id. The file holds $digest (its ID: $config). Not counted as built."
  fi
  echo "linux/$arch: loaded from the file in $((SECONDS - t1)) s"
  # an earlier build of this same version has lost its name to this one: it goes
  if [ -n "$was" ] && [ "$was" != "$id" ]; then docker image rm "$was" >/dev/null 2>&1 || true; fi

  test_c="$c"; test_dir="$dir"
  docker rm -f "$c" >/dev/null 2>&1 || true
  docker volume rm "$c" >/dev/null 2>&1 || true
  rm -rf "$dir"; mkdir -p "$dir/mates"
  # DEN_HARNESSES=none: the test start fetches none of the three programs, and so no model runs
  docker run -d --name "$c" --platform "linux/$arch" -p "127.0.0.1:$p:7300" \
    -e DEN_HARNESSES=none -e DEN_AUTO_UPDATE=0 -e DEN_DEFAULT_HARNESS=opencode -e DEN_LANGUAGE=English \
    -v "$c:/home/den" -v "$dir/mates:/den/beasts" "$image" >/dev/null
  ok=0; i=0
  while [ "$i" -lt 300 ]; do
    if curl -fsS -o "$dir/page.html" "http://127.0.0.1:$p/" 2>/dev/null; then ok=1; break; fi
    if [ "$(docker inspect --format '{{.State.Running}}' "$c" 2>/dev/null)" != true ]; then break; fi
    sleep 1; i=$((i + 1))
  done
  if [ "$ok" != 1 ]; then
    docker logs --tail 20 "$c" 2>&1 | sed 's/^/  box: /' >&2
    die "linux/$arch: the box was started and its page did not answer on port $p. Not counted as built."
  fi
  grep -q '<title>Denmates</title>' "$dir/page.html" || die "linux/$arch: port $p answered, but not with the page of Denmates. Not counted as built."
  echo "linux/$arch: the page answers, $((SECONDS - t1)) s after docker load began"
  curl -fsS "http://127.0.0.1:$p/api/report" | grep -q -F "box version $version" \
    || die "linux/$arch: the box's report does not name the version $version. Not counted as built."
  echo "linux/$arch: the report names the version $version"
  # a PDF as a Mate makes one: den-pdf on an HTML file in a Mate's work folder; then the page is asked for it
  mkdir -p "$dir/mates/concierge/work/imgtest"
  printf '%s\n' '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>A test</title></head>' \
    '<body><h1>Denmates</h1><p>This PDF was made by the image that is being built. Grüße, à bientôt, ¡hasta luego!</p></body></html>' \
    > "$dir/mates/concierge/work/imgtest/test.html"
  docker run --rm --platform "linux/$arch" --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$dir/mates:/den/beasts" \
    --entrypoint den-pdf "$image" /den/beasts/concierge/work/imgtest/test.html >/dev/null
  curl -fsS -o "$dir/test.pdf" "http://127.0.0.1:$p/m/concierge/imgtest/test.pdf"
  if [ "$(head -c 5 "$dir/test.pdf")" != "%PDF-" ] || [ "$(stat -c %s "$dir/test.pdf")" -lt 2000 ]; then
    die "linux/$arch: what the page gave for the PDF is not a PDF. Not counted as built."
  fi
  echo "linux/$arch: a PDF was made and the page hands it out, $(stat -c %s "$dir/test.pdf") bytes"
  docker rm -f "$c" >/dev/null; docker volume rm "$c" >/dev/null; rm -rf "$dir"
  test_c=""; test_dir=""

  # what is in it: the licence, the notices, none of the three programs, every Python package in the notices
  bash tests/check_image.sh "$image" "linux/$arch" || die "linux/$arch: tests/check_image.sh found problems. Not counted as built."
  # Denmates itself, as it lies in the image (/den/box): what a box fetches when it brings itself up to date (server/renew.py).
  # The same for every kind of computer; the names and the times in it are fixed, so the same version gives the same file.
  docker run --rm --platform "linux/$arch" --entrypoint tar "$image" -C /den/box --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -cf - . \
    | gzip -9 -n > "$out/$base-app.tar.gz.new"
  [ "$(tar -xzOf "$out/$base-app.tar.gz.new" ./VERSION)" = "$version" ] || die "linux/$arch: the file of Denmates itself does not hold version $version. Not counted as built."
  mv "$out/$base-app.tar.gz.new" "$out/$base-app.tar.gz"
  echo "linux/$arch: Denmates itself, $(stat -c %s "$out/$base-app.tar.gz") bytes: $out/$base-app.tar.gz"
  # the packages in it, to compare one build with another
  list="$out/$base-linux-$arch.packages.txt"
  # shellcheck disable=SC2016   # the dollars are for the shell inside the image
  docker run --rm --platform "linux/$arch" --entrypoint sh "$image" -c \
    'dpkg-query -W -f "ubuntu \${Package} \${Version}\n"; /opt/den-pdf/bin/pip list --disable-pip-version-check --no-cache-dir --format=freeze | sed "s/^/python /"; echo "tailscale $(tailscale version | head -1)"' \
    > "$list.new"
  if [ -f "$list" ]; then
    if cmp -s "$list" "$list.new"; then
      echo "linux/$arch: the same $(wc -l < "$list.new") packages in the same versions as the build before"
    else
      echo "linux/$arch: the packages DIFFER from the build before (< before, > now):"
      diff "$list" "$list.new" | grep '^[<>]' | sed 's/^/  /' || true
    fi
  fi
  mv "$list.new" "$list"

  lines="DEN_IMAGE_${key}_FILE=${file##*/}
DEN_IMAGE_${key}_BYTES=$(stat -c %s "$file")
DEN_IMAGE_${key}_SHA256=$(sha256sum "$file" | cut -d' ' -f1)
DEN_IMAGE_${key}_DIGEST=$digest
DEN_IMAGE_${key}_ID=$config"
  if [ "$key" = AMD64 ]; then write_names "$lines" "$(kept ARM64)"; else write_names "$(kept AMD64)" "$lines"; fi
  echo "linux/$arch: BUILT. $file ($(( $(stat -c %s "$file") / 1000000 )) MB), named in $names, packages in $list"
}

missing=""
for arch in $want; do
  if why="$(can_run "$arch")"; then
    build_one "$arch"
  else
    echo "== linux/$arch: NOT BUILT. This computer cannot run programs for $arch computers: $why."
    echo "   On Ubuntu the package qemu-user-static brings the emulation; whoever looks after this computer installs it."
    [ "$platforms" = all ] || exit 1
    missing="$missing $arch"
  fi
done
echo
echo "Version $version, image $image. Its name file: $names"
for arch in $missing; do
  echo "The image for $arch computers is MISSING: nobody with such a computer can install this version yet."
done
echo "Next: bash pack.sh"
