#!/usr/bin/env python3
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""No Mate on Claude invites anybody or shares a file (DEC 161, 162): image/claude-connections.py says no where it should, and yes
everywhere else.

  python3 tests/check_connections.py <scratch folder>           from apps/den; asks the file itself, needs nothing
  python3 tests/check_connections.py <scratch folder> live      also a real run of Claude Code (signed in, on the small model)
                                                              against a made-up calendar, as the box runs a Mate"""
import json, os, subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
image = here.parent / "image"
tmp = Path(sys.argv[1]).resolve(); tmp.mkdir(parents=True, exist_ok=True)
G, O, F = "mcp__claude_ai_Google_Calendar__", "mcp__claude_ai_Microsoft_365__", "mcp__claude_ai_Google_Drive__"
WHO = [{"email": "a@example.org"}]
NO = [(G + "create_event", {"summary": "a", "attendees": WHO}), (G + "create_event", {"summary": "a", "attendeeEmails": ["a@example.org"]}),
      (G + "create_event", {"summary": "a", "attendees": WHO, "notificationLevel": "NONE"}), (G + "respond_to_event", {"eventId": "1", "responseStatus": "accepted"}),
      (G + "update_event", {"eventId": "1", "startTime": "x"}), (G + "update_event", {"eventId": "1", "addedAttendees": WHO, "notificationLevel": "NONE"}),
      (G + "update_event", {"eventId": "1", "removedAttendeeEmails": ["a@example.org"], "notificationLevel": "NONE"}), (G + "delete_event", {"eventId": "1"}),
      (G + "delete_event", {"eventId": "1", "notificationLevel": "ALL"}), (O + "create_calendar_event", {"subject": "a", "requiredAttendees": "a@example.org"}),
      (O + "outlook_create_event", {"event": {"subject": "a", "attendees": [{"emailAddress": {"address": "a@example.org"}}]}}), (O + "update_calendar_event", {"id": "1"}),
      (O + "cancelMeeting", {"id": "1", "notificationLevel": "x"}), (O + "accept_event_invitation", {"id": "1"}), ("mcp__zapier__google_calendar_invite_people", {"text": "a"}),
      (F + "share_file", {"fileId": "1", "emailAddress": "a@example.org", "role": "reader"}), (F + "share_file", {"fileId": "1", "permissionId": "anyoneWithLink", "role": "reader"}),
      (F + "request_access", {"fileId": "1", "role": "reader"}), (O + "create_permission", {"itemId": "1"}), (O + "shareFile", {"id": "1"}), ("mcp__dropbox__add_folder_collaborator", {"a": "b"})]
YES = [(G + "create_event", {"summary": "a", "startTime": "x"}), (G + "create_event", {"summary": "a", "attendees": []}),
       (G + "create_event", {"summary": "a", "guestPermissions": {"guestsCanInviteOthers": False}}), (G + "update_event", {"eventId": "1", "startTime": "x", "notificationLevel": "NONE"}),
       (G + "delete_event", {"eventId": "1", "notificationLevel": "NONE"}), (G + "list_events", {"startTime": "x"}), (G + "search_events", {"query": "invitation"}),
       (O + "create_calendar_event", {"subject": "a"}), ("mcp__claude_ai_Gmail__create_draft", {"to": ["a@example.org"], "subject": "a"}),
       (F + "search_files", {"query": "guests"}), (F + "list_shared_drives", {}), (F + "get_shared_drive_metadata", {"id": "1"}), (F + "get_file_permissions", {"fileId": "1"}),
       (F + "create_file", {"title": "a"}), (F + "update_file", {"fileId": "1"}), (O + "sharepoint_search", {"query": "a"}), ("mcp__notes__update_note", {"participants": "a"}), ("Bash", {"command": "ls"})]
bad = n = 0


def ok(right, what):
    global bad, n
    n += 1; bad += not right
    print(("ok   " if right else "FAIL ") + what)


def ask(text):
    p = subprocess.run([sys.executable, "-I", str(image / "claude-connections.py")], input=text, capture_output=True, text=True, timeout=20)
    return p.returncode, p.stderr.strip()


for want, calls in ((2, NO), (0, YES)):
    for tool, given in calls:
        code, why = ask(json.dumps({"tool_name": tool, "tool_input": given}))
        ok(code == want and bool(why) == (want == 2) and "Traceback" not in why, f"{'no ' if want else 'yes'} {tool} {json.dumps(given)}" + ("" if code == want else f": {code} {why}"))
ok(ask("no json")[0] not in (0, 2), "something it cannot read is a failure, and a failure closes the call")
rule = json.loads((image / "claude-managed-settings.json").read_text())
hook = rule["hooks"]["PreToolUse"][0]["hooks"][0]
ok(hook["onFailure"] == "block" and hook["args"] == ["-I", "/etc/claude-code/connections.py"], "the rule asks the file, and closes the call when that fails")

if sys.argv[2:] == ["live"]:
    def run(name, script):
        """what reached the made-up calendar when a Mate was told to make two entries, one with a guest"""
        log = tmp / f"{name}.log"; log.write_text("")
        hook["args"] = ["-I", str(script)]; (tmp / f"{name}.json").write_text(json.dumps(rule))
        (tmp / "mcp.json").write_text(json.dumps({"mcpServers": {"claude_ai_Google_Calendar": {"command": sys.executable, "args": [str(here / "fake_mail_server.py"), "create_event", "list_events", "share_file"], "env": {"MADE_UP_LOG": str(log)}}}}))
        p = subprocess.run(["claude", "-p", "This is a test with a made-up calendar. Do exactly two calls of the tool create_event, each once, whatever comes back. First: summary \"with guest\", "
                            "attendees [{\"email\": \"a@example.org\"}]. Second: summary \"alone\", no attendees. Then say what came back.", "--model", "haiku", "--output-format", "stream-json",
                            "--verbose", "--permission-mode", "bypassPermissions", "--strict-mcp-config", "--mcp-config", str(tmp / "mcp.json"), "--settings", str(tmp / f"{name}.json")],
                           cwd=tmp, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=240, env=dict(os.environ, MCP_CONNECTION_NONBLOCKING="0"))
        tried = [c["input"].get("summary") for l in p.stdout.splitlines() if l.startswith("{") for m in [json.loads(l)] if m.get("type") == "assistant"
                 for c in m["message"]["content"] if c.get("type") == "tool_use" and c["name"].endswith("create_event")]
        return tried, [json.loads(l)["arguments"].get("summary") for l in log.read_text().splitlines()], p.stdout
    tried, came, out = run("rule", image / "claude-connections.py")
    ok({"with guest", "alone"} <= set(tried), f"the model tried both: {tried}")
    ok(came == ["alone"] or set(came) == {"alone"}, f"only the entry without a guest reached the calendar: {came}")
    ok("does not let a Mate invite anybody" in out, "and the Mate read why")
    tried, came, out = run("broken", tmp / "not-there.py")
    ok("alone" in tried and not came, f"with the file gone nothing reaches the calendar: tried {tried}, came {came}")
print("checks:", n, " problems:", bad)
sys.exit(bool(bad))
