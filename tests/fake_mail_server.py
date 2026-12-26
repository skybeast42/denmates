#!/usr/bin/env python3
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""A made-up connection (MCP server on standard input and output) that only offers names of tools, for check_no_mail.py and
check_connections.py. It sends nothing and knows nobody: every call is answered with "made up", and written into the file that
the setting MADE_UP_LOG names. The names are its arguments."""
import json, os, sys

TOOLS = [{"name": n, "description": "made up, does nothing", "inputSchema": {"type": "object", "properties": {}, "additionalProperties": True}} for n in sys.argv[1:]]
for line in sys.stdin:
    try:
        m = json.loads(line)
    except ValueError:
        continue
    if "id" not in m:
        continue   # a notice, wants no answer
    how = m.get("method")
    if how == "initialize":
        r = {"protocolVersion": m["params"]["protocolVersion"], "capabilities": {"tools": {}}, "serverInfo": {"name": "made-up", "version": "1"}}
    elif how == "tools/list":
        r = {"tools": TOOLS}
    elif how == "tools/call":
        if os.environ.get("MADE_UP_LOG"):
            with open(os.environ["MADE_UP_LOG"], "a", encoding="utf-8") as f:
                f.write(json.dumps(m["params"]) + "\n")
        r = {"content": [{"type": "text", "text": "made up"}]}
    else:
        r = {}
    print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": r}), flush=True)
