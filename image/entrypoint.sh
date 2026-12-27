#!/bin/bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# DEN start, part 1 (root): give the user den the owner id of the agents' folder, so files the agents write
# in a host folder (~/DEN) belong to the person on the host. Start the keeper. Then drop to den for part 2.
set -u
# Root takes its programs from the system alone. The image's PATH begins in the home of the Mates, who can lay a file
# there under any name: so the first line names bash by its place, and den gets that PATH only when root is done.
den_path="$PATH"
[ "$EUID" = 0 ] && PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
# The time zone comes from the person's computer (TZ, compose.yml). A name this image does not know would run
# as world time without a word: say it once and use world time.
if [ -n "${TZ:-}" ] && [ ! -f "/usr/share/zoneinfo/$TZ" ]; then
  [ "$(id -u)" = 0 ] && echo "time zone $TZ is not known in this box: using UTC"
  export TZ=UTC
fi
if [ "$(id -u)" = 0 ]; then
  owner=$(stat -c %u /den/beasts)
  if [ "$owner" = 0 ]; then
    chown den:den /den/beasts                      # Docker made the folder: hand it to den
  elif [ "$owner" != "$(id -u den)" ]; then
    usermod -o -u "$owner" den && groupmod -o -g "$(stat -c %g /den/beasts)" den
  fi
  # den's home is den's, but for the homes of a family's persons in it: those are theirs (server/keeper.py)
  { chown den:den /home/den; find /home/den -mindepth 1 -maxdepth 1 ! -name .homes -exec chown -R den:den {} +; } 2>/dev/null
  # the rules for Claude Code, as this version has them: an update from inside exchanges the box's own files only (server/renew.py)
  install -D -o root -g root -m 644 "$DEN_APP/image/claude-managed-settings.json" /etc/claude-code/managed-settings.json 2>/dev/null
  install -D -o root -g root -m 644 "$DEN_APP/image/claude-connections.py" /etc/claude-code/connections.py 2>/dev/null
  # the one part that stays root. It does nothing before the server asks, and in a box with one person the server never does
  env -i PATH="$PATH" ${DEN_RELEASES:+DEN_RELEASES="$DEN_RELEASES"} python3 -I "$DEN_APP/server/keeper.py" /den/beasts &
  exec setpriv --reuid=den --regid=den --init-groups env HOME=/home/den PATH="$den_path" "$0" "$@"
fi
# part 2 (den): settings, harnesses, the first two agents, then the page.
mkdir -p "$HOME/.config/den" "$DEN_BEASTS"
git config --global user.name >/dev/null 2>&1 || git config --global user.name "DEN agent"
git config --global user.email >/dev/null 2>&1 || git config --global user.email "agent@den.local"
git config --global init.defaultBranch main
git config --global --add safe.directory '*'
# the AI programs change their version only through the box, which tries a newer one first (server/programs.py)
export DISABLE_AUTOUPDATER=1 OPENCODE_DISABLE_AUTOUPDATE=1 VIBE_ENABLE_UPDATE_CHECKS=false GROK_DISABLE_AUTOUPDATER=1 AGY_CLI_DISABLE_AUTO_UPDATE=true
python3 "$DEN_APP/server/programs.py" first > /tmp/den-install.log 2>&1 &
# the-first-mates: begin (tests/check_retire.py runs the lines down to "end" in a scratch folder)
h="${DEN_DEFAULT_HARNESS:-claude}"
if [ ! -e "$DEN_BEASTS/_family/persons.json" ]; then   # in a family the Mates lie in their persons' folders: the start makes none beside them
# The concierge is always there, so that the person can ask for a new Mate: one that lies in the archive (put
# there by hand, the page never does it) comes back, and a missing one is made.
[ -d "$DEN_BEASTS/concierge" ] || den-away --back concierge || den-spawn concierge "$h" "concierge"
# The planner ships with the box and is made when the box knows of none. Not when the person retired or deleted
# it: den-away reads that from the archive and from the record of what the person removed, and says "none" only
# when neither names it. On any other word, or on none at all, nothing is made anew.
[ -d "$DEN_BEASTS/nutrition" ] || [ "$(den-away nutrition 2>/dev/null)" != none ] || den-spawn nutrition "$h" "nutrition"
fi
den-away --sweep   # what a deletion left behind that was cut off
# the-first-mates: end
den-upgrade-beasts
exec python3 "$DEN_APP/server/den.py"
