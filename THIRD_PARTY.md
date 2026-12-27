# Parts of others in Denmates

Denmates itself is under the GNU Affero General Public License, version 3 or later (AGPL-3.0-or-later): see
`LICENSE`. The files a Mate starts from are under MIT-0: see `LICENSE-MATES`. This file names every part made by others that the
image of Denmates carries, and every part the box fetches after it has started. For each part it gives the
licence as its maker states it and the place where that was read. Where this file and a maker's own text
differ, the maker's text holds.

The source code of the parts in the image that are under the GPL or the LGPL, and of every other Ubuntu
package in it, lies beside the download of each version, in the file `den-box-<version>-sources.tar`. Its
`README.txt` says which parts it holds and which not, with the reason.

Everything here was read on 2026-12-25 and is true of Denmates 0.2.0. After a pin in the `Dockerfile` is
renewed, this file is brought up to date; `tests/check_image.sh` compares the Python packages of a built
image with section 1.3.

## 1. In the image

### 1.1 Ubuntu 24.04 and its packages

The image starts from `ubuntu:24.04` of Docker's official images, by its digest
`sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09`, and adds packages from Ubuntu's
archive as it stood at 20261225T000000Z (`snapshot.ubuntu.com`). The image for Intel and AMD computers holds
168 packages.

- Canonical states: "Ubuntu is an aggregate work of many works, each covered by their own licence(s)."
  Read at https://ubuntu.com/legal/intellectual-property-policy, which also holds Canonical's own terms for
  passing Ubuntu on.
- Every package carries its copyright and licence text inside the image, as
  `/usr/share/doc/<package>/copyright`. `dpkg-query -W` in the box lists all packages with their versions.
- The source of each package is in Ubuntu's archive: `https://launchpad.net/ubuntu/+source/<source package>`.

The packages the image asks for by name, and the libraries behind the PDFs. Each licence is the one the
package's copyright file in the image states for the work as a whole; the same file names further licences
for single files.

| Package | Version | What it is here | Licence, as its copyright file states it |
|---|---|---|---|
| tini | 0.19.0-1 | starts the box and ends it cleanly | Expat. Copyright (c) 2015 Thomas Orozco |
| git | 1:2.43.0-1ubuntu7.5 | each Mate's folder is a git repository | GPL-2. © 2005-2023, Linus Torvalds and others |
| curl | 8.5.0-2ubuntu10.17 | fetches the three programs | curl. 1997-2022, Daniel Stenberg et al. |
| ca-certificates | 20261130ubuntu0.24.04.1 | the certificates for https | MPL-2.0 (the certificates) and GPL-2+ |
| python3, python3.12 | 3.12.3-0ubuntu2.1, 3.12.3-1ubuntu0.19 | runs the box's server | the Python License, with the licences of the software it includes |
| python3-venv, python3-pip-whl | 3.12.3-0ubuntu2.1, 24.0+dfsg-1ubuntu1.3 | the Python environment of the PDF tool, and pip in it | as python3; pip: Expat, (c) 2008-present, The pip developers |
| tmux | 3.4-1ubuntu0.3 | the sign-in terminals | ISC |
| less | 590-2ubuntu2.1 | used by git and the programs | GPL-3+ or Less. (C) 1984-2021 Mark Nudelman |
| procps | 2:4.0.4-4ubuntu3.3 | used by the programs | LGPL-2.1+ (the library), GPL-2.0+ (the programs) |
| unzip | 6.0-28ubuntu4.1 | used by the programs' installers | the Info-ZIP license, version 2009-Jan-02 |
| xz-utils | 5.6.1+really5.4.5-1ubuntu0.4 | used by the programs' installers | PD (public domain); LGPL-2.1+ and GPL-2+ for some files |
| iptables, libxtables12, libip4tc2, libip6tc2 | 1.8.10-3ubuntu2 | keeps a person without internet to the box itself | GPL-2. 2000-2002, the netfilter coreteam |
| libnftnl11, libnfnetlink0, libnetfilter-conntrack3, libmnl0 | 1.2.6-2build1, 1.0.2-2build1, 1.0.9-6build1, 1.0.5-2build1 | used by iptables | GPL-2+; libmnl0: LGPL-2.1. 2008-2013 Pablo Neira Ayuso, and the Netfilter Core Team |
| tzdata | 2026f-0ubuntu0.24.04.1 | the time zones | public-domain. The Internet Assigned Numbers Authority (IANA) |
| libpango-1.0-0, libpangoft2-1.0-0 | 1.52.1+ds-1ubuntu0.24.04.1 | Pango: lays out the text of a PDF | LGPL-2+ and LGPL-2.1+. 1999-2019 Red Hat |
| libharfbuzz0b, libharfbuzz-subset0 | 8.3.0-2ubuntu0.1 | HarfBuzz: shapes the text of a PDF | MIT |
| libglib2.0-0t64 | 2.80.0-6ubuntu3.10 | GLib, used by Pango | LGPL-2.1+ |
| libfribidi0 | 1.0.13-3build1 | FriBidi, used by Pango | LGPL-2.1+ |
| libfreetype6 | 2.13.2+dfsg-1ubuntu0.2 | FreeType, reads the typefaces | FTL (the FreeType licence) |
| fontconfig, libfontconfig1 | 2.15.0-1.1ubuntu2 | finds the typefaces | its own text: Copyright © 2001,2003 Keith Packard, use and distribution without fee |
| fonts-dejavu-core | 2.37-8 | the DejaVu typefaces of the PDFs (Serif, Sans, Sans Mono) | bitstream-vera: Copyright (c) 2003 by Bitstream, Inc.; "DejaVu changes are in public domain" |

### 1.2 Tailscale

Tailscale 1.106.6, the programs `tailscale` and `tailscaled`, taken from Tailscale's own file
`https://pkgs.tailscale.com/stable/tailscale_1.106.6_<amd64|arm64>.tgz` and checked against its checksum.
Off until the person switches it on.

- Licence: BSD 3-Clause, read at https://github.com/tailscale/tailscale/blob/v1.106.6/LICENSE. The file
  carries no licence text of its own, so the text stands here in full, below.
- A grant of patent rights stands beside it: https://github.com/tailscale/tailscale/blob/v1.106.6/PATENTS.
- The two programs are built from 93 Go packages of others, under BSD-3-Clause (35), Apache-2.0 (29), MIT
  (24), BSD-2-Clause (2), ISC (1) and two that the list marks "Unknown". Tailscale's list, with a link to
  each licence text: https://github.com/tailscale/tailscale/blob/v1.106.6/licenses/tailscale.md.

```
BSD 3-Clause License

Copyright (c) 2020 Tailscale Inc & contributors.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its
   contributors may be used to endorse or promote products derived from
   this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```

### 1.3 WeasyPrint and what pip brings with it

The PDF tool (`bin/den-pdf`) is WeasyPrint in a Python environment of its own, `/opt/den-pdf`. pip installs
exactly the files that `image/pdf-requirements.txt` names by their checksums. The licence is given as the
maker states it at `https://pypi.org/project/<name>/<version>/`; where the maker names only "BSD License"
there, the heading of the licence file inside the package is added. Each package carries its licence text
in the image, in `/opt/den-pdf/lib/python3.12/site-packages/<name>-<version>.dist-info/`.

| Package | Version | Licence, as its maker states it | By |
|---|---|---|---|
| weasyprint | 70.0 | BSD License; its licence file: BSD 3-Clause License | Simon Sapin and contributors |
| brotli | 1.2.1 | MIT | The Brotli Authors |
| cffi | 2.1.1 | MIT-0 | Armin Rigo, Maciej Fijalkowski |
| cssselect2 | 0.10.1 | BSD License; its licence file: BSD 3-Clause License | Simon Sapin and contributors |
| fonttools | 4.69.1 | MIT | Just van Rossum |
| pillow | 13.0.0 | MIT-CMU | Jeffrey 'Alex' Clark and contributors |
| pycparser | 3.12 | BSD-3-Clause | Eli Bendersky |
| pydyf | 0.13.0 | BSD License; its licence file: BSD 3-Clause License | CourtBouillon |
| pyphen | 0.19.0 | GPL-2.0-or-later OR LGPL-2.1-or-later OR MPL-1.1 | Guillaume Ayoub |
| tinycss2 | 1.5.1 | BSD License; its licence file: BSD 3-Clause License | Simon Sapin and contributors |
| tinyhtml5 | 2.1.0 | MIT License | James Graham and other contributors |
| webencodings | 0.6.1 | BSD License; its licence file: BSD 3-Clause License | Simon Sapin |
| zopfli | 0.4.3 | Apache-2.0 | Adam DePrince |
| pip | 24.0 | MIT. From Ubuntu's package python3-pip-whl, see 1.1; read in the image | The pip developers |

The file of pillow carries compiled libraries of others in `pillow.libs/`. Its licence file names each with
its licence: AOM, Brotli, bzip2, dav1d, FreeType, HarfBuzz, Little CMS, libavif, libjpeg, liblzma, libpng,
libtiff, libwebp, libyuv, OpenJPEG, Raqm, libXau, libxcb, zlib, zstd.

### 1.4 The page's typefaces

Five families, cut down to the Latin letters the page needs, all under the SIL Open Font License 1.1. Each
licence text is in the image beside the font files, in `/den/app/server/static/fonts/`; the `README.md` there
says where each file came from and how it was cut. Read there.

| Family | Version | Copyright line of its licence text |
|---|---|---|
| Young Serif | 3.003 | Copyright 2023 The Young Serif Project Authors (https://github.com/noirblancrouge/YoungSerif) |
| Nunito Sans | 3.101 | Copyright 2016 The Nunito Sans Project Authors (https://github.com/Fonthausen/NunitoSans) |
| Gabarito | 1.000 | Copyright 2023 The Gabarito Project Authors (https://github.com/naipefoundry/gabarito) |
| Figtree | 2.002 | Copyright 2022 The Figtree Project Authors (https://github.com/erikdkennedy/figtree) |
| Caveat | 2.000 | Copyright 2014 The Caveat Project Authors (https://github.com/googlefonts/caveat) |

### 1.5 The planner's list of ingredients

The planner's `catalog.csv`: 70 foods with their values per 100 g, from USDA FoodData
Central, SR Legacy, April 2018. Each row names its USDA id. USDA states: "USDA FoodData Central data are in
the public domain and they are not copyrighted. They are published under CC0 1.0 Universal (CC0 1.0)." It
asks that FoodData Central be named as the source. Read at https://fdc.nal.usda.gov/api-guide.

## 2. Fetched by the box at its first start, not in the image

The image holds none of the five AI programs. At its first start the box runs each maker's own installer,
which fetches the program from the maker onto the person's computer, into the box's own storage. Each is
used under its maker's terms. Each brings parts of others in turn, under their own licences.

| Program | Fetched by | Licence or terms, as its maker states them | Read at |
|---|---|---|---|
| Claude Code (Anthropic) | `https://claude.ai/install.sh`, from `downloads.claude.ai` | "© Anthropic PBC. All rights reserved. Use is subject to Anthropic's Commercial Terms of Service." Its page adds: the Commercial Terms of Service "for Team, Enterprise, and Claude API users", the Consumer Terms of Service "for Free, Pro, Max, and Ultra users" | https://github.com/anthropics/claude-code/blob/main/LICENSE.md and https://code.claude.com/docs/en/legal-and-compliance |
| OpenCode | `https://opencode.ai/v2/install`, from `registry.npmjs.org` | MIT. "Copyright (c) 2025 opencode" | https://github.com/anomalyco/opencode/blob/dev/LICENSE; the npm package `@opencode/cli` names MIT too |
| Vibe (Mistral AI) | `https://mistral.ai/vibe/install.sh` | Apache-2.0. "Copyright 2025 Mistral AI" | https://github.com/mistralai/mistral-vibe/blob/main/LICENSE; `mistral-vibe` on pypi.org names Apache-2.0 too |
| Grok (xAI) | `https://x.ai/cli/install.sh` | the source: Apache-2.0. Its use: xAI's terms of service | https://github.com/xai-org/grok-build; https://x.ai/legal |
| Antigravity (Google) | the box itself, from `storage.googleapis.com`, held against the maker's checksum: its installer takes no version | no licence found on its pages. Its use: the Antigravity terms | https://antigravity.google/terms |
| uv (Astral), with a Python and the Python packages of Vibe | Vibe's installer fetches uv where it is missing, and uv fetches the rest | uv: MIT ("Copyright (c) 2025-2026 Astral Software Inc.", "Copyright (c) 2026 OpenAI") or Apache-2.0 | https://github.com/astral-sh/uv, the files `LICENSE-MIT` and `LICENSE-APACHE` |

The box takes the versions named in `image/programs.txt`. Once a day it asks each maker for the newest version
(`downloads.claude.ai`, `opencode.ai`, `pypi.org`, `x.ai`, and Google's address for Antigravity) and fetches it the same way.

## 3. Asked by the box while it runs

| What | From | Licence, as its maker states it | Read at |
|---|---|---|---|
| The list of models and how much each holds | `https://models.dev/api.json` | MIT. "Copyright (c) 2025 models.dev" | https://github.com/sst/models.dev/blob/dev/LICENSE |

## 4. Needed on the computer, not part of Denmates

Denmates runs inside Docker. Docker is not in the archive and not in the image. The person installs it, or
lets the installer fetch it from Docker, under Docker's own terms. Docker, Inc. has no part in Denmates.

- Docker Engine (Linux): "Apache License, Version 2.0". Read at https://docs.docker.com/engine/. On the
  person's yes the installer runs Docker's own script, `https://get.docker.com`.
- Docker Desktop (Windows, macOS): a program of Docker, Inc. It is not part of Denmates and is not handed out
  with it. On Windows and macOS the installer fetches it from Docker's own server, `desktop.docker.com`, on
  the person's yes, and starts Docker's own installer. The Docker Subscription Service Agreement applies.
  The person accepts it themselves, in Docker Desktop's own window; the installer never accepts it for them.
  Docker's page lists Docker Desktop as free for "Personal use", for "Education", for "Non-commercial open
  source projects" and for "Small businesses (fewer than 250 employees AND less than $10 million in annual
  revenue)", and as needing a paid subscription for "Professional use in larger organizations", "Government
  entities" and "Commercial use beyond the free tier limits". Read on 2026-12-25 at
  https://www.docker.com/legal/docker-subscription-service-agreement/ and
  https://docs.docker.com/subscription/desktop-license/.
