#!/usr/bin/env python3
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""What no Mate on Claude does in the person's name through a connection of the Claude account (ticket 31): it invites nobody to an
appointment (DEC 161) and shares no file (DEC 162). It proposes, the person does it. Mail is closed in managed-settings.json.

Claude Code asks this file before every call of a connection's tool (managed-settings.json, PreToolUse) and hands it the call
as JSON on standard input. Exit 0: go on. Exit 2: the call does not happen, and the Mate reads the sentence on standard error.
If this file fails, the call does not happen either ("onFailure": "block").

A calendar writes to the guests by itself when an entry is made, changed or taken out. So:
- answering an invitation: never;
- making an entry: not with guests;
- changing or taking out an entry: the call does not say whether it has guests. Google's tool can be told to write to nobody
  ("notificationLevel": "NONE"): then it may go on. A tool that cannot be told is closed.
A shared file opens to others, and Google writes to them: sharing, giving a right to a file and asking somebody for access never
happen. Looking at files, also at those that others share, goes on."""
import json, re, sys

GUESTS = re.compile(r"attend|guest|invit|participant|recipient", re.I)


def words(v):
    """is there any text in it: an address, a name (the switches of guestPermissions are none)"""
    return bool(v.strip()) if isinstance(v, str) else any(map(words, v)) if isinstance(v, list) else any(map(words, v.values())) if isinstance(v, dict) else False


def guests(v):
    """does the call name somebody: a field for guests, at any depth, that holds text"""
    if isinstance(v, dict):
        return any(GUESTS.search(k) and words(x) or guests(x) for k, x in v.items())
    return isinstance(v, list) and any(map(guests, v))


def no(tool, given):
    """the sentence for the Mate when the call must not happen, else None"""
    parts = tool.split("__")
    if parts[0] != "mcp" or len(parts) < 3:
        return None
    server, name = "__".join(parts[1:-1]).lower(), re.sub(r"(?<=[a-z])(?=[A-Z])", "_", parts[-1]).lower()
    if re.search(r"(^|[_-])share([_-]|$)|request[_-]access|(create|add|insert|update|change|set|grant|give)[_-](\w+[_-])?(permission|access|collaborator)", name):
        return "The box does not let a Mate share a file or ask others for access. Tell the person which file you would share, and with whom; they do it themselves."
    if not re.search(r"event|calendar|meeting|appointment|invit|rsvp", name) and "calendar" not in server:
        return None
    if re.search(r"respond|rsvp|accept|decline|invit", name):
        return "The box does not let a Mate answer or send invitations. Tell the person what you would answer; they do it themselves."
    if guests(given):
        return "The box does not let a Mate invite anybody. Propose the appointment to the person, with the guests; they enter it themselves. Without guests you may enter it."
    if re.search(r"update|change|edit|modify|patch|move|resched|delete|remove|cancel", name) and str(given.get("notificationLevel", "")).upper() != "NONE":
        if "google" in server:
            return "Changing or taking out an entry can write to its guests. Look first whether it has guests. If it has, propose the change to the person. If it has none, call again with notificationLevel NONE."
        return "Changing or taking out an entry can write to its guests, and this calendar cannot be told not to. Propose the change to the person; they do it themselves."
    return None


if __name__ == "__main__":
    call = json.load(sys.stdin)
    why = no(call["tool_name"], call.get("tool_input") or {})
    if why:
        print(why, file=sys.stderr)
        sys.exit(2)
