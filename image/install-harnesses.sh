#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Install each harness from its maker where missing, into the home volume. They update themselves there.
# The page reads /tmp/den-install.log.
for t in ${DEN_HARNESSES:-claude vibe opencode}; do
  case "$t" in
    claude)   bin="$HOME/.local/bin/claude";      cmd='curl -fsSL https://claude.ai/install.sh | bash' ;;
    vibe)     bin="$HOME/.local/bin/vibe";        cmd='curl -LsSf https://mistral.ai/vibe/install.sh | bash' ;;
    opencode) bin="$HOME/.opencode/bin/opencode"; cmd='curl -fsSL https://opencode.ai/v2/install | bash -s -- --no-modify-path' ;;
    *) echo "$t: unknown"; continue ;;
  esac
  if [ -x "$bin" ]; then echo "$t: installed"; continue; fi
  echo "$t: installing"
  if bash -c "$cmd" </dev/null; then echo "$t: installed now"; else echo "$t: FAILED, the next start tries again"; fi
done
echo "all done"
