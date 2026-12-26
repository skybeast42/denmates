#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Update the harnesses in place (the server runs this daily while no agent works, and on the page's button).
# A running agent is never interrupted: every agent run is a new process, so the next run uses the new version.
echo "update $(date -u +%FT%TZ)"
command -v claude   >/dev/null && { claude update   </dev/null || echo "claude: update failed"; }
command -v opencode >/dev/null && { opencode upgrade </dev/null || echo "opencode: upgrade failed"; }
if command -v uv >/dev/null && uv tool list 2>/dev/null | grep -q mistral-vibe; then
  uv tool upgrade mistral-vibe </dev/null || echo "vibe: upgrade failed"
else
  curl -LsSf https://mistral.ai/vibe/install.sh | bash </dev/null || echo "vibe: reinstall failed"
fi
for t in claude vibe opencode; do printf '%s: ' "$t"; ("$t" --version 2>/dev/null || echo missing) | head -1; done
