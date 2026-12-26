#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Make the source bundle of one version of Denmates: the source code of the parts of others that its image
# holds, in one file that lies beside the downloads. The image holds programs under the GPL and the LGPL (git,
# procps, parts of less and xz-utils, Pango, GLib and others); those licences ask that the source be offered
# where the programs are. One bundle per version: dist/den-box-<version>-sources.tar.
#
#   bash build-sources.sh                          for this folder's version, as build-image.sh finds it
#   bash build-sources.sh --version 0.2.0-1a2b3c4  for that version (needs nothing of this folder but itself)
#
# It runs where Docker is, after build-image.sh, and needs the image den-box:<version> in that Docker. It
# builds nothing and loads nothing. What goes into the bundle is read from the image itself, in one container
# started from it (den-sources-<version>), which is thrown away at the end:
#   ubuntu/   the source package of every Ubuntu package in the image, whatever its licence, exactly in the
#             installed version (dpkg-query names the source package and its version). Fetched with apt from
#             the Ubuntu snapshot that the image's own apt settings name. A package that came with the Ubuntu
#             base image may have been replaced in the archive before that snapshot: it is then fetched from
#             the snapshot of the moment it was put into the base image. A source package that cannot be had in
#             the exact version ends the run with its name, and no bundle is written.
#   python/   the source distributions of the Python packages that pip put into the image, from pypi.org,
#             each checked against the checksum pypi.org publishes. The image's list (image/pdf-requirements.txt)
#             holds checksums of the wheels only: pypi.org's files of that version must include one of them.
#   go/       Tailscale's two programs name inside themselves every Go module they are built from, with its
#             version and checksum. The image's THIRD_PARTY.md gives Tailscale's own licence and points to
#             Tailscale's list of licences. A module that this list does not give MIT, BSD, Apache or ISC
#             ("Unknown", or not on the list at all) goes into the bundle, from proxy.golang.org, checked
#             against the checksum in the program. No licence is guessed.
# Not in the bundle, each named in its README.txt with the reason: Tailscale itself and the Go modules with a
# licence that asks for no source, the page's typefaces (each must have its SIL Open Font License text beside
# it in the image), the compiled libraries inside a wheel (pillow.libs). For those last ones the wheel's
# licence file must have been read, which this script cannot do: READ_LICENCES below holds the checksum of
# each file that was read and what was found, and a file with another checksum ends the run: read it for
# libraries under the GPL or the LGPL alone, then add its checksum.
#
# What was fetched is kept in dist/sources-cache/ (or the folder DEN_SOURCES_CACHE names), so that a later run
# fetches only what is new. Every file is checked again on every run, fetched now or kept from before.
# It needs Docker and tar. tests/check_sources.sh looks into the bundle afterwards, without Docker.
# Nothing is pushed or published by this script.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
die() { echo "build-sources.sh: $*" >&2; exit 1; }

name="${DEN_IMAGE_NAME:-den-box}"
version=""
while [ $# -gt 0 ]; do
  case "$1" in
    --version) [ $# -ge 2 ] || die "--version needs a value"; version="$2"; shift 2 ;;
    *) die "unknown option: $1" ;;
  esac
done
if [ -z "$version" ]; then
  # pack.sh knows the version, as for build-image.sh
  if ! said="$(bash pack.sh --version 2>&1)"; then echo "$said" >&2; die "no bundle was made."; fi
  version="$(echo "$said" | tail -n 1)"
  echo "$said" | sed '$d' >&2
fi
case "$version" in
  ""|.*|-*|*[!A-Za-z0-9_.-]*) die "the version \"$version\" cannot be an image's tag: letters, figures, dot, dash and underscore, and no dot or dash at its start." ;;
esac
for tool in docker tar; do
  command -v "$tool" >/dev/null 2>&1 || die "$tool is not on this computer. No bundle was made."
done
docker info >/dev/null 2>&1 || die "Docker does not answer here. Start it, or get the right to use it. No bundle was made."

image="$name:$version"; out="dist"; base="${name##*/}-$version"; top="$base-sources"; bundle="$out/$top.tar"
if ! id="$(docker image inspect --format '{{.Id}}' "$image" 2>/dev/null)" || [ -z "$id" ]; then
  die "the image $image is not in this computer's Docker, so no bundle was made: build it first (bash build-image.sh) or load its file (docker load -i)."
fi
platform="$(docker image inspect --format '{{.Os}}/{{.Architecture}}' "$image")"
# where build-image.sh left its name file, the image in Docker must be the one it names
names="$out/$base.image"
if [ -f "$names" ] && ! grep -q -x -E "DEN_IMAGE_(AMD64|ARM64)_(DIGEST|ID)=$id" "$names"; then
  die "Docker's image $image is $id. $names names another one. No bundle was made."
fi

cache="${DEN_SOURCES_CACHE:-$out/sources-cache}"
mkdir -p "$out" "$cache"
cache="$(cd "$cache" && pwd -P)"
made="$cache/made/$version"; stage="$made/$top"
c="den-sources-$version"
if docker ps -a --format '{{.Names}}' | grep -q -x -F "$c"; then
  die "a container $c is there already: another run for this version is going. Wait for it. No bundle was made."
fi
# until this run has ended well there is no bundle of this version: one of a run before goes
rm -f "$bundle"
# every folder is made here, so that it belongs to whoever runs this; the container only writes files into them
rm -rf "$made"
mkdir -p "$cache/ubuntu" "$cache/python" "$cache/go" "$cache/origin" "$stage"
started=1
cleanup() {
  if [ "$started" = 1 ]; then docker rm -f "$c" >/dev/null 2>&1 || true; fi
  rm -f "$bundle.new"
  rm -rf "$stage/ubuntu" "$stage/python" "$stage/go"
}
trap cleanup EXIT

echo "== $image ($platform, $id): reading what it holds and fetching the sources"
t0=$SECONDS
code=0
docker run --rm -i --name "$c" --platform "$platform" --entrypoint python3 -v "$cache:/work" \
  -e DEN_VERSION="$version" -e DEN_IMAGE="$image" -e DEN_IMAGE_ID="$id" -e DEN_PLATFORM="$platform" \
  -e DEN_TOP="$top" -e DEN_DAY="$(date -u +%Y-%m-%d)" -e DEBIAN_FRONTEND=noninteractive -e LC_ALL=C.UTF-8 \
  "$image" - <<'INSIDE' || code=$?
# Runs inside the throw-away container, as root, with the cache as /work. Folders are made outside; files
# written here are handed to the owner of /work, and apt's downloads run as that owner.
import base64, glob, hashlib, json, os, re, subprocess, sys, textwrap, time, urllib.error, urllib.request, zipfile

# The licence files of wheels that carry compiled libraries of others (a folder <name>.libs), as far as they
# have been read for libraries under the GPL or the LGPL alone. By the checksum of the file (sha256 over the
# wheel's licence files in the image, in the order of their names).
READ_LICENCES = {
    # pillow 13.0.0, read 2026-12-25: AOM, Brotli, bzip2, dav1d, FreeType (the choice of the FreeType License
    # or the GPL 2: the FreeType License is taken), HarfBuzz, Little CMS, libavif, libjpeg, liblzma (public
    # domain), libpng, libtiff, libwebp, libyuv, OpenJPEG, Raqm, libXau, libxcb, libXdmcp, zlib, zstd.
    "dda12a98c1979cf3d94df1cff45d27a4cb3f04a60c76f76902ac54cac03ec0ce":
        "none of them is under the GPL or the LGPL alone (FreeType is taken under the FreeType License)",
}
# The names by which Tailscale's list gives a licence that asks for no source beside the program.
PLAIN = ("MIT", "BSD-2-Clause", "BSD-3-Clause", "Apache-2.0", "ISC")

W = "/work"
E = os.environ
VERSION, IMAGE, IMAGE_ID, PLATFORM, TOP, DAY = (E[k] for k in (
    "DEN_VERSION", "DEN_IMAGE", "DEN_IMAGE_ID", "DEN_PLATFORM", "DEN_TOP", "DEN_DAY"))
MADE = "%s/made/%s" % (W, VERSION)
APP = "/den/app"
st = os.stat(W)
OWN = (st.st_uid, st.st_gid)
DROP = {} if OWN[0] == 0 else {"user": OWN[0], "group": OWN[1], "extra_groups": []}


def say(text):
    print(text, flush=True)


def stop(text):
    print("build-sources.sh: " + text, file=sys.stderr, flush=True)
    sys.exit(3)


def run(cmd, drop=False, **kw):
    env = dict(E, HOME="/tmp")
    return subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, env=env, **(DROP if drop else {}), **kw)


def put(path, data):
    """Write a file whole or not at all, and hand it to the owner of the cache."""
    if isinstance(data, str):
        data = data.encode()
    with open(path + ".part", "wb") as f:
        f.write(data)
    os.chown(path + ".part", *OWN)
    os.replace(path + ".part", path)


def fetch(url):
    last = None
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                raise
            last = e
        except Exception as e:      # the net: try again
            last = e
        time.sleep(3 * (i + 1))
    raise last


SUMS = {}


def sha256(rel):
    """The checksum of a file of the cache, read once per run."""
    if rel not in SUMS:
        h = hashlib.sha256()
        with open("%s/%s" % (W, rel), "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                h.update(block)
        SUMS[rel] = h.hexdigest()
    return SUMS[rel]


def origin(key, value=None):
    """Where a fetched thing came from: kept beside the cache, one small file each."""
    path = "%s/origin/%s" % (W, key.replace("/", "_"))
    if value is not None:
        put(path, value + "\n")
        return value
    try:
        return open(path, encoding="utf-8").read().strip()
    except OSError:
        return ""


# ---------- Ubuntu's packages ----------
def no_epoch(version):
    return re.sub(r"^\d+:", "", version)


def read_dsc(rel):
    """What a .dsc says: its source package, its version, and the files it names as {name: (bytes, sha256)}."""
    source = version = None
    files, inside = {}, False
    try:
        lines = open("%s/%s" % (W, rel), encoding="utf-8", errors="replace").read().split("\n")
    except OSError:
        return None, None, {}
    for line in lines:
        if line.startswith("-----BEGIN PGP SIGNATURE"):
            break
        if line.startswith("Source: ") and source is None:
            source = line.split()[1]
        elif line.startswith("Version: ") and version is None:
            version = line.split()[1]
        if line.startswith("Checksums-Sha256:"):
            inside = True
        elif inside and line.startswith(" ") and len(line.split()) == 3:
            h, size, name = line.split()
            files[name] = (int(size), h)
        else:
            inside = False
    return source, version, files


def whole(src, ver):
    """The files of a source package when the cache holds it whole and unharmed, else nothing."""
    dsc = "ubuntu/%s_%s.dsc" % (src, no_epoch(ver))
    source, version, files = read_dsc(dsc)
    if source != src or version != ver or not files:
        return None
    for name, (size, h) in files.items():
        rel = "ubuntu/" + name
        try:
            if os.path.getsize("%s/%s" % (W, rel)) != size:
                return None
        except OSError:
            return None
        if sha256(rel) != h:
            SUMS.pop(rel, None)
            return None
    return [dsc] + sorted("ubuntu/" + n for n in files)


def snapshot_world(snap, stanzas):
    """apt's options for a world that holds the source lists of one snapshot and nothing else. Set by the
    image's own settings alone, apt 2.8 would read the sources of today's archive beside the snapshot's."""
    path = "/tmp/den-sources-%s.sources" % snap
    text = ""
    for s in stanzas:
        text += "Types: deb-src\nURIs: https://snapshot.ubuntu.com/ubuntu/%s/\nSuites: %s\nComponents: %s\n" % (
            snap, s["Suites"], s["Components"])
        if s.get("Signed-By"):
            text += "Signed-By: %s\n" % s["Signed-By"]
        text += "Check-Valid-Until: no\nSnapshot: no\n\n"
    with open(path, "w") as f:
        f.write(text)
    return ["-o", "Dir::Etc::sourcelist=" + path, "-o", "Dir::Etc::sourceparts=-",
            "-o", "APT::Get::List-Cleanup=0"]


def fetch_from(snap, stanzas, want):
    """Fetch the wanted source packages that this snapshot holds. Returns how many it held."""
    world = snapshot_world(snap, stanzas)
    r = run(["apt-get", "-q", "-o", "APT::Update::Error-Mode=any"] + world + ["update"])
    if r.returncode != 0:
        say(r.stdout[-2000:])
        stop("apt could not read the lists of Ubuntu's snapshot %s. No bundle was made." % snap)
    r = run(["apt-cache"] + world + ["showsrc", "--only-source"] + sorted({s for s, v in want}), drop=True)
    held = {}
    for block in r.stdout.split("\n\n"):
        f = dict(re.findall(r"(?m)^(Package|Version|Directory): (\S+)", block))
        if "Package" in f and "Version" in f:
            held[(f["Package"], f["Version"])] = f.get("Directory", "")
    get = [x for x in want if x in held]
    if not get:
        return 0
    r = run(["apt-get", "-q"] + world + ["source", "--only-source", "--download-only"]
            + ["%s=%s" % x for x in get], drop=True, cwd=W + "/ubuntu")
    if r.returncode != 0:
        say(r.stdout[-3000:])
        stop("apt could not fetch all source packages from Ubuntu's snapshot %s. What it fetched is kept; "
             "run this again. No bundle was made." % snap)
    for src, ver in get:
        if not whole(src, ver):
            stop("the source package %s %s came from Ubuntu's snapshot %s, but its files are not the ones its "
                 ".dsc names. No bundle was made." % (src, ver, snap))
        origin("ubuntu_%s_%s" % (src, no_epoch(ver)),
               "https://snapshot.ubuntu.com/ubuntu/%s/%s/" % (snap, held[(src, ver)]))
    return len(get)


def ubuntu():
    r = run(["dpkg-query", "-W", "-f",
             "${Package}\t${Version}\t${source:Package}\t${source:Version}\t${db-fsys:Last-Modified}\n"])
    if r.returncode != 0:
        stop("dpkg-query did not answer in the image: " + r.stdout.strip()[-300:])
    installed = []
    for line in r.stdout.split("\n"):
        f = line.split("\t")
        if len(f) == 5 and f[1]:
            installed.append({"pkg": f[0], "ver": f[1], "src": f[2], "srcver": f[3],
                              "when": int(f[4]) if f[4].isdigit() else 0})
    if not installed:
        stop("the image names no installed Ubuntu package. No bundle was made.")
    m = re.search(r"'(.*)'", run(["apt-config", "shell", "S", "APT::Snapshot"]).stdout)
    snap = m.group(1) if m else ""
    if not re.fullmatch(r"\d{8}T\d{6}Z", snap):
        stop("the image's apt settings name no snapshot of Ubuntu's archive (APT::Snapshot), so there is no "
             "telling where its packages are from. No bundle was made.")
    stanzas = []
    for path in sorted(glob.glob("/etc/apt/sources.list.d/*.sources")):
        for block in re.split(r"\n\s*\n", open(path).read()):
            f = dict(re.findall(r"(?m)^([A-Za-z-]+):[ \t]*(.+?)[ \t]*$", block))
            if "deb" in f.get("Types", "").split() and f.get("Suites") and f.get("Components"):
                stanzas.append(f)
    if not stanzas:
        stop("the image's apt settings (/etc/apt/sources.list.d/*.sources) name no archive. No bundle was made.")

    need = sorted({(p["src"], p["srcver"]) for p in installed})
    say("%d Ubuntu packages from %d source packages, pinned to Ubuntu's snapshot %s"
        % (len(installed), len(need), snap))
    files = {}
    for x in need:
        got = whole(*x)
        if got and origin("ubuntu_%s_%s" % (x[0], no_epoch(x[1]))):
            files[x] = got
    want = [x for x in need if x not in files]
    say("the cache holds %d of them whole, %d to fetch" % (len(files), len(want)))
    tried = []
    if want:
        t = time.time()
        n = fetch_from(snap, stanzas, want)
        tried.append(snap)
        say("snapshot %s: %d fetched in %d s" % (snap, n, time.time() - t))
        want = [x for x in want if not whole(*x)]
    if want:
        say("not in that snapshot: %s. A package that came with the Ubuntu base image may have been replaced "
            "in the archive since: asking the snapshot of the moment it was installed"
            % ", ".join("%s %s" % x for x in want))
        # the moments at which their packages were put into the image, the earliest first
        moments = sorted({p["when"] for p in installed if (p["src"], p["srcver"]) in want and p["when"]})
        for when in moments[:4]:
            earlier = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(when))
            t = time.time()
            n = fetch_from(earlier, stanzas, want)
            tried.append(earlier)
            say("snapshot %s: %d fetched in %d s" % (earlier, n, time.time() - t))
            want = [x for x in want if not whole(*x)]
            if not want:
                break
    if want:
        stop("Ubuntu's snapshots %s do not hold in the installed version: %s. No bundle was made."
             % (", ".join(tried), ", ".join("the source package %s %s" % x for x in want)))
    for x in need:
        files[x] = whole(*x)
    lines = []
    for p in sorted(installed, key=lambda p: p["pkg"]):
        x = (p["src"], p["srcver"])
        lines.append(("ubuntu", p["pkg"], p["ver"], x[0], x[1], " ".join(files[x]),
                      origin("ubuntu_%s_%s" % (x[0], no_epoch(x[1])))))
    return lines, snap, installed, need


# ---------- the Python packages of the PDF tool ----------
def norm(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def python(ubuntu_lines):
    pip = "/opt/den-pdf/bin/pip"
    if not os.path.exists(pip):
        say("no Python environment for PDFs in the image (/opt/den-pdf): no Python packages")
        return [], []
    r = subprocess.run([pip, "list", "--disable-pip-version-check", "--no-cache-dir", "--format=freeze"],
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    have = [line.split("==", 1) for line in r.stdout.split("\n") if "==" in line]
    # the image's list for pip: the packages pip took from pypi.org, with the checksums of their wheels
    listed, cur = {}, None
    try:
        for line in open(APP + "/image/pdf-requirements.txt", encoding="utf-8"):
            m = re.match(r"([A-Za-z0-9_.-]+)==(\S+)", line)
            if m:
                cur = (norm(m.group(1)), m.group(2))
                listed[cur] = set()
            if cur and not line.startswith("#"):
                listed[cur].update(re.findall(r"--hash=sha256:([0-9a-f]{64})", line))
    except OSError:
        pass
    by_pkg = {l[1]: l for l in ubuntu_lines}
    lines, without, fetched = [], [], 0
    for name, ver in sorted(have):
        key = (norm(name), ver)
        if key not in listed:
            # not from pypi.org: Ubuntu's own wheel, put into the environment when it was made
            wheels = glob.glob("/usr/share/python-wheels/%s-%s-*.whl" % (name, ver))
            owner = run(["dpkg-query", "-S", wheels[0]]).stdout.split(":")[0] if wheels else ""
            if owner in by_pkg:
                u = by_pkg[owner]
                lines.append(("python", name, ver, u[3], u[4], u[5], u[6]))
                continue
        record = origin("python_%s_%s" % key)
        try:
            known = json.loads(record) if record else None
        except ValueError:
            known = None
        rel = "python/" + known["file"] if known else ""
        if not (known and os.path.exists("%s/%s" % (W, rel)) and sha256(rel) == known["sha256"]):
            address = "https://pypi.org/pypi/%s/%s/json" % key
            try:
                urls = json.loads(fetch(address))["urls"]
            except Exception as e:
                stop("pypi.org did not give the files of the Python package %s %s (%s: %s). No bundle was made."
                     % (name, ver, address, e))
            if listed.get(key) and not listed[key] & {u["digests"]["sha256"] for u in urls}:
                stop("pypi.org's files of %s %s do not include the wheel that the image's list names by its "
                     "checksum. No bundle was made." % (name, ver))
            sdists = sorted((u for u in urls if u["packagetype"] == "sdist"),
                            key=lambda u: not u["filename"].endswith(".tar.gz"))
            if not sdists:
                without.append("%s %s" % (name, ver))
                lines.append(("python", name, ver, name, ver,
                              "none: pypi.org offers no source distribution of this version", "-"))
                continue
            u = sdists[0]
            try:
                data = fetch(u["url"])
            except Exception as e:
                stop("the source distribution %s could not be fetched (%s: %s). No bundle was made."
                     % (u["filename"], u["url"], e))
            if hashlib.sha256(data).hexdigest() != u["digests"]["sha256"]:
                stop("the source distribution %s came from pypi.org with another checksum than pypi.org "
                     "publishes. No bundle was made." % u["filename"])
            rel = "python/" + u["filename"]
            put("%s/%s" % (W, rel), data)
            SUMS.pop(rel, None)
            known = {"file": u["filename"], "sha256": u["digests"]["sha256"], "url": u["url"]}
            origin("python_%s_%s" % key, json.dumps(known))
            fetched += 1
        lines.append(("python", name, ver, name, ver, rel, known["url"]))
    say("%d Python packages: %d source distributions fetched from pypi.org, %d from the cache, %d from "
        "Ubuntu's packages, %d without a source distribution"
        % (len(have), fetched, sum(1 for l in lines if l[5].startswith("python/")) - fetched,
           sum(1 for l in lines if l[5].startswith("ubuntu/")), len(without)))
    return lines, without


def wheel_libraries():
    """Compiled libraries of others inside a wheel (<name>.libs): the wheel's licence file must have been read."""
    found = []
    for folder in sorted(glob.glob("/opt/den-pdf/lib/python3*/site-packages/*.libs")):
        name = os.path.basename(folder)[:-5]
        site = os.path.dirname(folder)
        texts = sorted(p for p in glob.glob("%s/%s-*.dist-info/**" % (site, name), recursive=True)
                       if os.path.isfile(p) and re.match(r"(?i)(licen[cs]e|copying|notice)", os.path.basename(p)))
        h = hashlib.sha256()
        for p in texts:
            h.update(open(p, "rb").read())
        try:
            notices = open(APP + "/THIRD_PARTY.md", encoding="utf-8").read()
        except OSError:
            notices = ""
        if not texts or h.hexdigest() not in READ_LICENCES or (name + ".libs") not in notices:
            stop("the Python package %s carries compiled libraries of others (%s), and its licence file (%s, "
                 "checksum %s) is not one that was read, or THIRD_PARTY.md does not name %s.libs. Read the file "
                 "for libraries under the GPL or the LGPL alone, name them in THIRD_PARTY.md, then add the "
                 "checksum to READ_LICENCES in build-sources.sh. No bundle was made."
                 % (name, folder, ", ".join(texts) or "none found", h.hexdigest(), name))
        libs = sorted(re.sub(r"-[0-9a-f]{8}\.so.*$", "", f) for f in os.listdir(folder))
        found.append((name, folder, libs, texts, READ_LICENCES[h.hexdigest()]))
    return found


# ---------- Tailscale and the Go modules inside its programs ----------
def go_h1(path):
    """The checksum Go gives a module's zip (h1): over the names and the checksums of the files in it."""
    z = zipfile.ZipFile(path)
    text = "".join("%s  %s\n" % (hashlib.sha256(z.read(n)).hexdigest(), n) for n in sorted(z.namelist()))
    return "h1:" + base64.b64encode(hashlib.sha256(text.encode()).digest()).decode()


def go_escape(text):
    return re.sub(r"[A-Z]", lambda m: "!" + m.group(0).lower(), text)


def tailscale():
    programs = [p for p in ("/usr/bin/tailscale", "/usr/sbin/tailscaled") if os.path.exists(p)]
    if not programs:
        say("no Tailscale in the image")
        return [], None
    said = run(["tailscale", "version"]).stdout
    version = said.split("\n")[0].strip()
    m = re.search(r"go version: (\S+)", said)
    info = {"version": version, "go": m.group(1) if m else "", "in": [], "out": {}, "unknown": [], "unlisted": []}
    # what the programs name inside themselves: "dep <module> <version> <checksum>", and "=>" for a module
    # that was replaced by another
    modules, own, last = {}, {}, None
    for p in programs:
        for m in re.finditer(rb"(?m)^(mod|dep|=>)\t([!-~]+)\t([!-~]*)(?:\t([!-~]*))?$", open(p, "rb").read()):
            kind, path, ver, h = (x.decode() if x else "" for x in m.groups())
            if kind == "mod":
                own[path] = (path, ver, h)
            elif kind == "dep":
                modules[path] = (path, ver, h)
                last = path
            elif last:
                modules[last] = (path, ver, h)
    if not modules:
        stop("Tailscale's programs in the image name no Go modules inside themselves, so there is no telling "
             "what they are built from. No bundle was made.")
    # Tailscale's own licence, and the address of its list of licences: both from the image's THIRD_PARTY.md
    try:
        notices = open(APP + "/THIRD_PARTY.md", encoding="utf-8").read()
    except OSError:
        notices = ""
    m = re.search(r"(?ms)^#+ [^\n]*Tailscale[^\n]*\n(.*?)(?=^#+ |\Z)", notices)
    section = m.group(1) if m else ""
    m = re.search(r"Licence: ([^,.\n]+)", section)
    info["licence"] = m.group(1).strip() if m else ""
    own_plain = bool(re.match(r"(MIT|BSD|Apache|ISC)\b", info["licence"])) and "GPL" not in info["licence"]
    m = re.search(r"https://github\.com/tailscale/tailscale/blob/(v[0-9.]+)/licenses/tailscale\.md", section)
    listed = {}
    if m and m.group(1) == "v" + version:
        address = "https://raw.githubusercontent.com/tailscale/tailscale/%s/licenses/tailscale.md" % m.group(1)
        text = origin("tailscale_%s_licences" % version)
        if not text:
            try:
                text = origin("tailscale_%s_licences" % version, fetch(address).decode("utf-8"))
            except Exception as e:
                stop("Tailscale's list of licences could not be read (%s: %s). No bundle was made." % (address, e))
        info["list"] = "https://github.com/tailscale/tailscale/blob/%s/licenses/tailscale.md" % m.group(1)
        for package, licence in re.findall(r"(?m)^ *- \[([^\]]+)\]\([^)]*\) \(\[([^\]]+)\]\(", text):
            best = max((mod for mod in modules if package == mod or package.startswith(mod + "/")),
                       key=len, default=None)
            if best:
                listed.setdefault(best, set()).add(licence)
    else:
        info["list"] = ""
        say("THIRD_PARTY.md in the image names no list of licences for Tailscale %s: every Go module goes in" % version)
    lines, fetched = [], 0
    wanted = dict(modules)
    if own_plain:
        lines.append(("tailscale", "tailscale", version, "tailscale.com", "v" + version,
                      "none: %s (THIRD_PARTY.md)" % info["licence"], "-"))
    else:
        wanted.update(own)
    for module in sorted(wanted):
        path, ver, h = wanted[module]
        licences = sorted(listed.get(module, ()))
        if module in modules and licences and all(l in PLAIN for l in licences):
            info["out"][" and ".join(licences)] = info["out"].get(" and ".join(licences), 0) + 1
            lines.append(("go", module, ver, path, ver, "none: %s (Tailscale's list)" % ", ".join(licences), "-"))
            continue
        if module in modules and licences:
            info["unknown"].append("%s: \"%s\"" % (module, ", ".join(licences)))
        elif module in modules:
            info["unlisted"].append(module)
        if not h.startswith("h1:"):
            stop("the Go module %s %s must go into the bundle, but the program names no checksum for it. "
                 "No bundle was made." % (path, ver))
        rel = "go/%s@%s.zip" % (path.replace("/", "_"), ver)
        address = "https://proxy.golang.org/%s/@v/%s.zip" % (go_escape(path), go_escape(ver))
        full = "%s/%s" % (W, rel)
        if not (os.path.exists(full) and go_h1(full) == h):
            try:
                put(full, fetch(address))
            except Exception as e:
                stop("the Go module %s %s could not be fetched (%s: %s). No bundle was made." % (path, ver, address, e))
            SUMS.pop(rel, None)
            if go_h1(full) != h:
                stop("the Go module %s %s came from proxy.golang.org with another checksum than the program "
                     "names. No bundle was made." % (path, ver))
            fetched += 1
        info["in"].append(module)
        if module in own:
            lines.append(("tailscale", "tailscale", version, path, ver, rel, address))
        else:
            lines.append(("go", module, ver, path, ver, rel, address))
    say("Tailscale %s: %s by THIRD_PARTY.md; of the %d Go modules in its programs %d go into the bundle "
        "(%d fetched now): %d that Tailscale's list gives no licence of %s, %d that are not on the list"
        % (version, info["licence"] or "no licence named", len(modules), len(info["in"]), fetched,
           len(info["unknown"]), ", ".join(PLAIN), len(info["unlisted"])))
    info["modules"] = len(modules)
    return lines, info


def typefaces():
    """The page's typefaces: each family must have its SIL Open Font License text beside it."""
    folder = APP + "/server/static/fonts"
    families = sorted({os.path.basename(p).split("-")[0] for ext in ("woff2", "woff", "ttf", "otf")
                       for p in glob.glob("%s/*.%s" % (folder, ext))})
    for family in families:
        try:
            text = open("%s/%s-OFL.txt" % (folder, family), encoding="utf-8", errors="replace").read()
        except OSError:
            text = ""
        if "SIL OPEN FONT LICENSE" not in text.upper():
            stop("the typeface %s in the image (%s) has no text of the SIL Open Font License beside it, so "
                 "its licence is not settled. No bundle was made." % (family, folder))
    return families


# ---------- the run ----------
u_lines, snap, installed, need = ubuntu()
p_lines, without = python(u_lines)
libraries = wheel_libraries()
t_lines, ts = tailscale()
fonts = typefaces()
lines = u_lines + p_lines + t_lines

files = sorted({f for l in lines if not l[5].startswith("none:") for f in l[5].split()})
empty = [f for f in files if os.path.getsize("%s/%s" % (W, f)) == 0]
if empty:
    stop("empty files in the cache: %s. Remove them and run this again. No bundle was made." % ", ".join(empty))
total = sum(os.path.getsize("%s/%s" % (W, f)) for f in files)

manifest = [
    "# Denmates %s, image %s (%s): what is in it, and the source of each part in this bundle." % (VERSION, IMAGE, PLATFORM),
    "# One line per package, the fields separated by tabs:",
    "#   1 where the package is from: ubuntu, python, go (a Go module inside Tailscale's programs), tailscale",
    "#   2 the package   3 its version in the image   4 its source package   5 the source package's version",
    "#   6 the files of this bundle that are its source, separated by blanks; or \"none:\" and the reason",
    "#   7 the address they were fetched from (for ubuntu: the folder; add a file's name to it)",
] + ["\t".join(l) for l in lines]
put("%s/%s/MANIFEST.txt" % (MADE, TOP), "\n".join(manifest) + "\n")
put("%s/%s/SHA256SUMS" % (MADE, TOP), "".join("%s  %s\n" % (sha256(f), f) for f in files))
put("%s/files.list" % MADE, "".join(f + "\n" for f in files))


def para(text, indent=""):
    return textwrap.fill(" ".join(text.split()), width=100, initial_indent=indent, subsequent_indent=indent,
                         break_long_words=False, break_on_hyphens=False)


def item(head, text):
    return textwrap.fill(" ".join(text.split()), width=100, initial_indent="  %-13s " % head,
                         subsequent_indent=" " * 16, break_long_words=False, break_on_hyphens=False)


by_snapshot = {}
for l in u_lines:
    m = re.search(r"/ubuntu/(\d{8}T\d{6}Z)/", l[6])
    by_snapshot.setdefault(m.group(1) if m else "?", set()).add("%s %s" % (l[3], l[4]))
n_go = sum(1 for l in lines if l[0] in ("go", "tailscale") and l[5].startswith("go/"))
example = next((l for l in u_lines if l[1] == "git"), u_lines[0])

R = []
R.append("Denmates %s: the source code of the parts of others in its image" % VERSION)
R.append("")
R.append("WHAT THIS IS")
R.append("")
R.append(para("""The image of Denmates holds programs made by others. Some of them are under the GNU General
Public License (GPL) or the GNU Lesser General Public License (LGPL): git, procps, Pango, GLib and more. Those
licences ask that the source code be offered where the programs are offered. This bundle is that source code,
for this one version of the image. It lies beside the image's download. Nobody needs it to use Denmates."""))
R.append("")
R.append(item("Image", "%s (%s)" % (IMAGE, PLATFORM)))
R.append(item("Its id", IMAGE_ID))
R.append(item("Snapshot", """%s: the image's Ubuntu packages are from Ubuntu's archive as it stood at that moment,
https://snapshot.ubuntu.com/ubuntu/%s/""" % (snap, snap)))
R.append(item("Made on", "%s, by build-sources.sh of Denmates, which read from the image itself what it holds" % DAY))
R.append(item("Size", "%d files, %d MB" % (len(files), round(total / 1e6))))
R.append("")
R.append("WHAT IS IN IT")
R.append("")
R.append(item("MANIFEST.txt", """one line per package of the image: where it is from, the package, its version, its
source package, that source's version, the files here that are its source, and the address they were fetched
from. The first lines of the file explain the fields."""))
R.append(item("SHA256SUMS", """the checksum of every file in the folders below. To check them, in this folder:
sha256sum -c SHA256SUMS"""))
R.append(item("ubuntu/", """the source packages of all %d Ubuntu packages in the image, whatever their licence, so
that none under the GPL or the LGPL can be missing: %d source packages, each exactly in the version that is
installed. A source package is a .dsc file and the files it names. apt checked each file against Ubuntu's
signed lists, and each was checked against its .dsc.""" % (len(installed), len(need))))
for other in sorted(s for s in by_snapshot if s != snap):
    R.append(item("", """%d of them the snapshot %s does not hold any more: they came with the Ubuntu base image, and
Ubuntu has replaced them in its archive since. They are from the snapshot of the moment they were put into
the base image, %s: %s.""" % (len(by_snapshot[other]), snap, other, ", ".join(sorted(by_snapshot[other])))))
n_sdist = sum(1 for l in p_lines if l[5].startswith("python/"))
R.append(item("python/", """the source distributions of %d Python packages that pip put into the image for the PDFs
(WeasyPrint and what it brings), from pypi.org, each in the installed version and checked against the checksum
pypi.org publishes.%s""" % (n_sdist, " pip itself is from Ubuntu's package and its source is in ubuntu/."
                             if any(l[5].startswith("ubuntu/") for l in p_lines) else "")))
if without:
    R.append(item("", "pypi.org offers no source distribution of: %s. Nothing of them is here." % ", ".join(without)))
if ts and n_go:
    R.append(item("go/", """the source of %d Go modules that are compiled into Tailscale's programs, from
proxy.golang.org, each in the version and with the checksum that the programs name inside themselves. They
are here because their licence is not settled: %s. MANIFEST.txt names each."""
                  % (n_go, "; ".join(x for x in (
                      "Tailscale's list of licences gives %d of them none of %s (%s)" % (
                          len(ts["unknown"]), ", ".join(PLAIN), ", ".join(ts["unknown"])) if ts["unknown"] else "",
                      "%d are not on that list" % len(ts["unlisted"]) if ts["unlisted"] else "",
                      "Tailscale itself has no such licence in THIRD_PARTY.md" if "tailscale.com" in ts["in"] else "",
                  ) if x))))
R.append("")
R.append("WHAT IS NOT IN IT, AND WHY")
R.append("")
R.append(para("""THIRD_PARTY.md, which lies beside the download and in the image (/den/app/THIRD_PARTY.md), names
every part of others with its licence. The parts below are under licences that ask for their notice, not for
their source code."""))
R.append("")
if ts:
    if "tailscale.com" not in ts["in"]:
        R.append(para("""Tailscale %s itself: %s, as THIRD_PARTY.md states it. Its source is at
https://github.com/tailscale/tailscale, the tag v%s.""" % (ts["version"], ts["licence"], ts["version"]), "  "))
    if ts["out"]:
        R.append(para("""%d of the %d Go modules compiled into Tailscale's programs: Tailscale's own list gives each a
licence that asks for no source (%s). The list: %s. MANIFEST.txt names each module with that licence."""
                      % (sum(ts["out"].values()), ts["modules"],
                         "; ".join("%d under %s" % (n, l) for l, n in sorted(ts["out"].items())), ts["list"]), "  "))
    R.append(para("""Go's own library%s, which every Go program carries inside: BSD 3-Clause (the file LICENSE of
https://github.com/golang/go).""" % (" (%s)" % ts["go"] if ts["go"] else ""), "  "))
for name, folder, libs, texts, read in libraries:
    R.append(para("""The compiled libraries that the makers of %s built into their file (%s in the image: %s): %s,
as the licence file of %s in the image gives each one's licence (%s). pypi.org's source distribution of %s
does not hold them.""" % (name, folder, ", ".join(libs), read, name, ", ".join(texts), name), "  "))
if fonts:
    R.append(para("""The page's typefaces (%s): the SIL Open Font License 1.1, a typeface licence. Each licence text
lies beside the font files in the image, in %s/server/static/fonts/, and the README.md there says where each
source file is.""" % (", ".join(fonts), APP), "  "))
if os.path.exists(APP + "/beasts/nutrition/ref/catalog.csv"):
    R.append(para("""The planner's list of ingredients (catalog.csv): figures of USDA FoodData Central, in the public
domain. It is no program, and the file in the image is all there is.""", "  "))
R.append(para("""Denmates itself is under the AGPL, version 3 or later. Its own programs are in the image as they were written,
in %s.""" % APP, "  "))
R.append(para("""The three AI programs (Claude Code, OpenCode, Vibe) are not in the image: the box fetches them
from their makers at its first start. So nothing of them is here.""", "  "))
R.append("")
R.append("HOW TO FETCH ONE PACKAGE AGAIN BY HAND")
R.append("")
R.append(para("""An Ubuntu source package: field 7 of its line in MANIFEST.txt is the folder in Ubuntu's snapshot,
field 6 names the files. For example, %s %s:""" % (example[3], example[4]), "  "))
for f in example[5].split():
    R.append("      %s%s" % (example[6], os.path.basename(f)))
R.append(para("""To unpack one: dpkg-source -x <file>.dsc (Ubuntu's package dpkg-dev). Every source package that
Ubuntu ever published is also at https://launchpad.net/ubuntu/+source/<source package>/<version>.""", "  "))
R.append(para("""A Python package: field 7 is the file's address at pypi.org. Or:
pip download --no-deps --no-binary :all: <package>==<version>""", "  "))
if ts and n_go:
    R.append(para("""A Go module: https://proxy.golang.org/<module>/@v/<version>.zip (field 7 has the address;
a capital letter in a module's name is written there as "!" and the small letter).""", "  "))
put("%s/%s/README.txt" % (MADE, TOP), "\n".join(R) + "\n")
say("read and checked: %d files, %d MB, for %d Ubuntu source packages, %d Python source distributions, "
    "%d Go modules" % (len(files), round(total / 1e6), len(need), n_sdist, n_go))
INSIDE
started=0
if [ "$code" != 0 ]; then
  [ "$code" = 3 ] || echo "build-sources.sh: the container ended with $code. No bundle was made." >&2
  exit 1
fi
for f in README.txt MANIFEST.txt SHA256SUMS; do
  [ -s "$stage/$f" ] || die "the run left no $f. No bundle was made."
done
[ -s "$made/files.list" ] || die "the run named no source file. No bundle was made."

# the bundle: one top folder, the fetched files beside the three small ones. What is in it is packed already.
mkdir -p "$stage/ubuntu" "$stage/python"
while IFS= read -r f; do
  [ -n "$f" ] || continue
  mkdir -p "$stage/${f%/*}"
  ln "$cache/$f" "$stage/$f" 2>/dev/null || cp -p "$cache/$f" "$stage/$f"
done < "$made/files.list"
# the files belong to nobody in particular: the name of whoever packs stays out of the bundle
tar -C "$made" --sort=name --owner=0 --group=0 --numeric-owner -cf "$bundle.new" "$top"
mv "$bundle.new" "$bundle"
rm -rf "$stage/ubuntu" "$stage/python" "$stage/go"

# how many source packages: Ubuntu's by name and version, the others by their file
u="$(awk -F'\t' '$1 == "ubuntu" { print $4 " " $5 }' "$stage/MANIFEST.txt" | sort -u | wc -l)"
py="$(grep -c '^python/' "$made/files.list" || true)"
go="$(grep -c '^go/' "$made/files.list" || true)"
bytes="$(stat -c %s "$bundle")"
echo "BUNDLE MADE in $((SECONDS - t0)) s: $bundle, $((bytes / 1000000)) MB ($bytes bytes), $(wc -l < "$made/files.list") files."
echo "It holds $((u + py + go)) source packages: $u of Ubuntu, $py source distributions of Python packages, $go Go modules."
echo "Its README.txt and MANIFEST.txt are also in $stage/"
echo "Next: bash tests/check_sources.sh $bundle dist/$base-linux-<amd64|arm64>.packages.txt"
