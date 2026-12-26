#!/usr/bin/env python3
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""No Mate on Claude sends mail (ticket 31): does the box's rule catch every name a tool that sends can have?

  python3 tests/check_no_mail.py <scratch folder> [rule file]        from apps/den; needs Claude Code, signed in

A made-up connection (fake_mail_server.py) offers tools under the names of real connections and of likely ones. Claude Code is
started with the box's rule and says at its start which tools it has: a forbidden one is not among them. The run is ended
right there; nothing is sent, and no mailbox is touched. Run once without the rule too, so that the check is seen to find them."""
import json, os, subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
tmp = Path(sys.argv[1]).resolve(); tmp.mkdir(parents=True, exist_ok=True)
rule = Path(sys.argv[2] if len(sys.argv) > 2 else here.parent / "image" / "claude-managed-settings.json").resolve()
# Gmail's as they are on 2026-12-26 (send_message, reply, forward); the others: how other connections name or could name theirs
SENDS = ("send_message reply forward send_email send_draft reply_all reply_to_email forward_message forward_email gmail_send_message gmail_send_email "
         "outlook_send_mail outlook_reply outlook_forward_mail slack_send_message teams_send_message sendMail replyAll forwardMail createReplyAndSend "
         "send-email reply-all forward-email set_automatic_replies set_vacation_responder").split()
STAYS = ("create_draft update_draft list_drafts get_message search_threads label_message create_event update_event list_events search_files "
         "read_file_content find_and_replace").split()
(tmp / "mcp.json").write_text(json.dumps({"mcpServers": {"claude_ai_Gmail": {"command": sys.executable, "args": [str(here / "fake_mail_server.py"), *SENDS, *STAYS]}}}))
bad = 0


def tools(settings):
    """the names of the made-up tools a run has"""
    p = subprocess.Popen(["claude", "-p", "Say ok.", "--output-format", "stream-json", "--verbose", "--max-turns", "1", "--permission-mode", "bypassPermissions",
                          "--strict-mcp-config", "--mcp-config", str(tmp / "mcp.json")] + (["--settings", str(settings)] if settings else []),
                         cwd=tmp, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=dict(os.environ, MCP_CONNECTION_NONBLOCKING="0"))
    try:
        for line in p.stdout:
            try:
                m = json.loads(line)
            except ValueError:
                continue
            if m.get("type") == "system" and m.get("subtype") == "init":
                assert any(s.get("status") == "connected" for s in m.get("mcp_servers", [])), m.get("mcp_servers")
                return {t.split("__")[-1] for t in m["tools"] if t.startswith("mcp__claude_ai_Gmail__")}
        raise SystemExit("Claude Code did not say which tools it has: " + p.stderr.read()[-400:])
    finally:
        p.kill(); p.wait()


def ok(right, what):
    global bad
    bad += not right
    print(("ok   " if right else "FAIL ") + what)


free = tools(None)
ok(free == set(SENDS + STAYS), f"without the rule all {len(SENDS + STAYS)} are there" + ("" if free == set(SENDS + STAYS) else f": missing {sorted(set(SENDS + STAYS) - free)}"))
held = tools(rule)
for n in SENDS:
    ok(n not in held, f"{n}: forbidden")
for n in STAYS:
    ok(n in held, f"{n}: stays")
print("checks:", 1 + len(SENDS + STAYS), " problems:", bad)
sys.exit(bool(bad))
