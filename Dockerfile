# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Denmates, the box: one container in which the Mates live. Slim: no desktop. The three agent programs are
# not in the image: the box fetches them from their makers at its first start (image/install-harnesses.sh).
#
# The image is built once per version by build-image.sh and shipped; compose.dev.yml builds it from this folder
# for work on the box. Every part is pinned, so that a version is built from the same parts each time.
# The pins, and how each is renewed:
#   1. Ubuntu, by the digest of its list for all kinds of computers (the FROM line):
#        docker buildx imagetools inspect ubuntu:24.04        the line "Digest:"
#   2. Ubuntu's packages, as its archive held them at one moment (APT_SNAPSHOT, snapshot.ubuntu.com).
#      Never older than pin 1: take the day on which pin 1 is renewed.
#   3. Tailscale, by its version and the checksum of its file for each kind of computer:
#        https://pkgs.tailscale.com/stable/     tailscale_<version>_<amd64|arm64>.tgz, the checksum under the
#                                               same address with .sha256 at its end
#   4. WeasyPrint and what it brings, every file by its checksum (image/pdf-requirements.txt):
#        bash build-image.sh --pdf-list [<version>] > image/pdf-requirements.txt
# After a renewed pin: bash build-image.sh, read the package list it writes beside the image file, and bring
# THIRD_PARTY.md up to date (tests/check_image.sh names what is missing there).
FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09
ARG APT_SNAPSHOT=20261225T000000Z
ARG TAILSCALE_VERSION=1.106.6
ARG TAILSCALE_SHA256_AMD64=c5913f5e0ffe507759df6bdc318c6668b808dd798dd48ccdb085403c3b702eb7
ARG TAILSCALE_SHA256_ARM64=76acc25127c51ea02241030e996e986144d8b9e1097140bba84bd37853ed0c28
ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8
# From here on apt takes every package from the snapshot. It checks each by Ubuntu's signature, as it does
# over the plain http of Ubuntu's own addresses. The https certificate of the snapshot's server can be checked
# only once ca-certificates is installed, so that one check is off in this step and on in every later one.
# tzdata: time zones, so that the box can keep the person's own time (TZ, set in compose.yml).
# iptables: in a family, a person without internet reaches only this box itself (server/keeper.py).
RUN printf 'APT::Snapshot "%s";\n' "$APT_SNAPSHOT" > /etc/apt/apt.conf.d/50den-snapshot \
 && apt-get -o Acquire::https::snapshot.ubuntu.com::Verify-Peer=false update \
 && apt-get -o Acquire::https::snapshot.ubuntu.com::Verify-Peer=false install -y --no-install-recommends \
      ca-certificates curl git tini python3 tmux less procps unzip xz-utils tzdata iptables \
 && rm -rf /var/lib/apt/lists/* \
 && { userdel -r ubuntu 2>/dev/null || true; }
# Tailscale, for people who use it: off until switched on on the page; runs in userspace mode as the user den.
# Its two programs come from Tailscale's own file for this kind of computer, checked against the pin.
RUN arch="$(dpkg --print-architecture)" \
 && case "$arch" in \
      amd64) sum="$TAILSCALE_SHA256_AMD64" ;; \
      arm64) sum="$TAILSCALE_SHA256_ARM64" ;; \
      *) echo "the Dockerfile has no Tailscale checksum for $arch" >&2; exit 1 ;; \
    esac \
 && f="tailscale_${TAILSCALE_VERSION}_${arch}" \
 && curl -fsSL -o /tmp/tailscale.tgz "https://pkgs.tailscale.com/stable/$f.tgz" \
 && echo "$sum  /tmp/tailscale.tgz" | sha256sum -c - \
 && tar -xzf /tmp/tailscale.tgz -C /tmp \
 && install -m 755 "/tmp/$f/tailscale" /usr/bin/tailscale \
 && install -m 755 "/tmp/$f/tailscaled" /usr/sbin/tailscaled \
 && rm -rf /tmp/tailscale.tgz "/tmp/$f"
# PDFs (bin/den-pdf): WeasyPrint in a Python environment of its own, with the DejaVu typefaces. About 110 MB.
# pip takes only the files the list names, checks each against its checksum and builds nothing itself.
COPY image/pdf-requirements.txt /tmp/pdf-requirements.txt
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3-venv libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/* \
 && python3 -m venv /opt/den-pdf \
 && /opt/den-pdf/bin/pip install --no-cache-dir --disable-pip-version-check --require-hashes --only-binary=:all: \
      -r /tmp/pdf-requirements.txt \
 && rm /tmp/pdf-requirements.txt
RUN useradd -m -u 1000 -s /bin/bash den \
 && mkdir -p /den/beasts /home/den/.config/den \
 && chown -R den:den /den/beasts /home/den
# Denmates itself lies in /den/box, and /den/app is a link to it: the box can lay a newer version beside it and turn the link
# (server/renew.py). What it cannot exchange that way is everything above, and start.sh. /den/BASE is the number of that rest,
# from image/BASE: raise it when a version needs a rest of the image that older boxes do not have.
COPY --chown=root:root server /den/box/server
COPY --chown=root:root template /den/box/template
COPY --chown=root:root beasts /den/box/beasts
COPY --chown=root:root bin /den/box/bin
COPY --chown=root:root image /den/box/image
# No Mate sends mail in the person's name: it writes a draft, the person sends it (DEC 136). Claude Code reads this
# file before every other setting, for every run in the box, and only root can change it. The second file it asks before
# each call of a connection: no appointment with guests, no answer to an invitation, no file shared (DEC 161, 162).
RUN install -D -o root -g root -m 644 /den/box/image/claude-managed-settings.json /etc/claude-code/managed-settings.json \
 && install -o root -g root -m 644 /den/box/image/claude-connections.py /etc/claude-code/connections.py
# the licence of Denmates, and the notices for every part of others that this image carries or the box fetches
COPY --chown=root:root LICENSE LICENSE-MATES THIRD_PARTY.md NEWS.json /den/box/
# the box's version, named in the report for whoever helps the person. build-image.sh hands over the version
# it builds (between two numbers that is the number with the commit); without it the number in VERSION stands.
COPY --chown=root:root VERSION /den/box/VERSION
ARG DEN_VERSION=""
# a checkout on Windows may carry CRLF line ends: strip them, or the scripts do not start
RUN sed -i 's/\r$//' /den/box/bin/* /den/box/image/*.sh /den/box/template/*.md /den/box/template/.gitignore \
 && find /den/box/template /den/box/beasts \( -name '*.md' -o -name '*.py' -o -name '*.json' -o -name '*.csv' -o -name '.den_template' \) -exec sed -i 's/\r$//' {} + \
 && chmod 755 /den/box/bin/* /den/box/image/*.sh \
 && if [ -n "$DEN_VERSION" ]; then printf '%s\n' "$DEN_VERSION" > /den/box/VERSION; fi \
 && ln -s box /den/app && cp /den/box/image/BASE /den/BASE && install -o root -g root -m 755 /den/box/image/start.sh /den/start.sh
WORKDIR /home/den
# The box's own commands stand first in the PATH: the person calls den-family by its name as root (docker exec), and a
# Mate could lay a file of that name into the home, which comes after them.
ENV HOME=/home/den DEN_AUTO_UPDATE=1 DEN_APP=/den/app DEN_BEASTS=/den/beasts DEN_PORT=7300 DEN_BIND=0.0.0.0 \
    PATH=/den/app/bin:/home/den/.local/bin:/home/den/.opencode/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
    VIBE_TOKEN_STORE=file
EXPOSE 7300
VOLUME ["/home/den", "/den/beasts"]
# start.sh looks after a version that is tried for the first time, then image/entrypoint.sh starts as root to match the agents'
# folder owner and to start the keeper, and drops to the user den
ENTRYPOINT ["/usr/bin/tini", "--", "/den/start.sh"]
