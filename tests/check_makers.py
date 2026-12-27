#!/usr/bin/env python3
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Grok and Antigravity in the box (server/makers.py, ticket 10): what their programs print is read right, a run gets the sign-in
without what renews it, and in a family the two are services as the others, without a rule of their own.
The lines are those that grok 1.0.116 and agy 1.6.4 printed in a run against the pretend service of server/trial.py, shortened.
usage: python3 tests/check_makers.py <apps/den> <scratch folder>      no program, no network, no sign-in"""
import json, os, sys, time
from pathlib import Path

app, scratch = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
os.environ.update(HOME=str(scratch / "home"), DEN_CONF=str(scratch / "conf"), DEN_BEASTS=str(scratch / "mates"), DEN_APP=str(app))
for d in ("home", "conf", "mates"):
    (scratch / d).mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(app / "server"))
import den, makers

n = bad = 0


def ok(good, what, seen=None):
    global n, bad
    n, bad = n + 1, bad + (not good)
    print(("ok   " if good else "FAIL ") + what + ("" if good or seen is None else f"   | {seen}"))


def lines(*events):
    return "".join(json.dumps(e) + "\n" for e in events)


USE = {"input_tokens": 1000, "output_tokens": 10, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "reasoning_tokens": 0}
GROK = lines({"type": "available_commands", "tools": ["run_terminal_command", "read_file"], "commands": ["compact"]},
             {"type": "text", "data": "I look first."}, {"type": "usage", "usage": USE},
             {"type": "tool_call", "toolCallId": "call00001", "title": "run_terminal_command", "kind": "execute", "status": "pending", "toolName": "run_terminal_command",
              "rawInput": {"command": "printf ready > ../answer.txt", "description": "a trial"}, "content": [], "locations": []},
             {"type": "tool_call_update", "toolCallId": "call00001", "status": "completed", "content": [], "rawOutput": {"type": "Bash", "exit_code": 0}, "locations": []},
             {"type": "text", "data": "rea"}, {"type": "text", "data": "dy"}, {"type": "usage", "usage": dict(USE, input_tokens=200, cache_read_input_tokens=1000)},
             {"type": "end", "stopReason": "end_turn", "sessionId": "01a2b840-8657-79a2-bd83-2be1602884c4", "usage": dict(USE, input_tokens=2200, output_tokens=20, total_tokens=2220),
              "num_turns": 2, "modelUsage": {"grok-4.6": {"inputTokens": 2200, "modelCalls": 2}}})
C = "4fd10423-3b56-4047-b2bd-dd2cc2c832c9"
step = lambda i, state, kind, **more: {"event": "step_update", "step_update": dict({"conversation_id": C, "step_index": i, "state": state, "step_type": kind}, **more)}
used = lambda i, c, o: {"input_tokens": i, "output_tokens": o, "thinking_tokens": 0, "cache_read_tokens": c, "total_tokens": i + c + o}
CMD = {"name": "run_command", "parameters": {"CommandLine": "printf ready > ../answer.txt"}}
AGY = lines({"event": "init", "conversation_id": C, "init": {"cwd": "/x", "tools": ["run_command"], "model": "gemini-4-neon"}}, step(0, "DONE", "user_input"),
            step(1, "DONE", "agent_response", usage=used(1000, 0, 10)), step(2, "ACTIVE", "tool", tool_name="run_command", tool_info=CMD),
            step(2, "DONE", "tool", tool_name="run_command", tool_info=dict(CMD, output="Command exited with code 0.")),
            step(3, "DONE", "agent_response", text_delta="ready\n", usage=used(200, 1000, 10)),
            {"event": "result", "result": {"conversation_id": C, "status": "SUCCESS", "response": "ready\n", "num_turns": 1, "usage": used(1200, 1000, 20)}})

print("what a run says")
g, a = makers.read("grok", GROK), makers.read("antigravity", AGY)
ok((g["ok"], g["text"], g["sid"], g["ctx"], g["model"], g["usd"]) == (True, "ready", "01a2b840-8657-79a2-bd83-2be1602884c4", 1210, "grok-4.6", 0), "Grok: the last words are the answer, the last call says how large the conversation is", g)
ok((a["ok"], a["text"].strip(), a["sid"], a["ctx"], a["model"]) == (True, "ready", C, 1210, "gemini-4-neon"), "Antigravity: the same, and what it read again from its store counts once", a)
seen = {h: [t for e in makers.events(out) for t in makers.tools(h, e)] for h, out in (("grok", GROK), ("antigravity", AGY))}
ok([len(x) for x in seen.values()] == [1, 1] and seen["grok"][0][0] == "run_terminal_command" and seen["antigravity"][0] == ("run_command", CMD["parameters"]), "each tool is told once", seen)
for h, out in (("grok", GROK), ("antigravity", AGY)):
    steps = [s for ln in out.splitlines() for s in den.program_steps(h, ln, scratch)]
    ok(len(steps) == 1 and "printf" not in json.dumps(steps[0].get("file") or ""), f"{h}: the page gets one step to show", steps)
r = makers.read("grok", '{"type":"error","message":"Not signed in. To authenticate without a browser, run:\\n  grok login --device-code"}\nError: Not signed in.\n')
ok(not r["ok"] and makers.SIGNED_OUT["grok"].search(r["error"]), "Grok without a sign-in: no answer, and known as that", r)
ok(not any(makers.read(h, x)["ok"] for h in makers.FILES for x in ("", "nothing\n", "{\n", "[1]\n", '{"type":"end"}\n', '{"event":"result","result":null}\n')), "half a line, none or another one is no answer and breaks nothing")
ok([bool(makers.USED[h].search(t)) for h, t in (("grok", "You have hit your weekly limit"), ("antigravity", "Quota exhausted. Resets in 2h 5m"), ("grok", "the speed limit on this road"))] == [True, True, False], "a used-up allowance is known by its words")
ok(abs(makers.until("Resets in 2h 5m") - time.time() - 7500) < 5 and makers.until("refreshes at 2026-12-28T04:00:00Z") == 1798430400 and makers.until("later") is None, "and until when, where the words say it")

print("\nhow a run starts")
ok(all("secret task" not in " ".join(makers.command(h, "s1", "m1")) and "secret task" in makers.task(h, "secret task") for h in makers.FILES), "the task is in no command line")
ok("--trust" in makers.command("grok"), "Grok is told to trust the Mate's folder: without that it leaves its rules and skills out and says nothing")
ok(all("s1" in makers.command(h, "s1") and "m1" in makers.command(h, None, "m1") and "m1" not in makers.command(h) for h in makers.FILES), "a conversation goes on, and a model is asked for only when one is set")

print("\nthe sign-in a run gets")
home, soon = scratch / "home", "2026-12-27T20:00:00Z"
ok(not any(makers.signed_in(h, home) for h in makers.FILES), "nobody has signed in")
(home / ".grok").mkdir(exist_ok=True); (home / ".gemini/antigravity-cli").mkdir(parents=True, exist_ok=True)
(home / ".grok/auth.json").write_text(json.dumps({"https://auth.x.ai::c1": {"key": "PASS", "refresh_token": "RENEWS", "expires_at": soon, "email": "x@example.org", "first_name": "Paula", "user_id": "u1"}}))
(home / ".gemini/antigravity-cli/antigravity-oauth-token").write_text(json.dumps({"token": {"access_token": "PASS", "refresh_token": "RENEWS", "expiry": soon}, "auth_method": "consumer", "id_token_email": "x@example.org"}))
for h in makers.FILES:
    env, files, ends = makers.sign_in(h, home)
    text = json.dumps(files)
    ok(makers.signed_in(h, home) and "PASS" in text and "RENEWS" not in text and "Paula" not in text and "@" not in text and ends == 1798401600, f"{h}: what runs out and never what renews it, nor whose it is, and when it ends", (text, ends))
(home / ".grok/auth.json").write_text('{"a": {"key": "PASS"}}')
try:
    makers.sign_in("grok", home); ok(False, "a file that does not say when it ends is not handed over")
except ValueError:
    ok(True, "a file that does not say when it ends is not handed over")

print("\nservices as the others")
den.installed = lambda h: True
person = lambda **k: dict({"admin": False, "signin": "box", "models": []}, **k)
den.signed_in = lambda h: True
ok(not any(den.barred(h, p) for h in den.HARNESSES for p in (None, person(), person(admin=True), person(kind="child"), person(signin="own"))), "somebody has signed in: every Mate of everybody runs on each of the five, a child's too")
den.signed_in = lambda h: False
ok([den.barred(h, person()) for h in den.HARNESSES] == [den.barred(h, None) for h in den.HARNESSES] == ["signin" if h in makers.FILES else "" for h in den.HARNESSES], "nobody has: the same word for everybody, whoever the Mate belongs to")
ok(all(set(t) == set(den.FAIL["en"]) and "{service}" in t["signin"] for t in den.FAIL.values()), "the sentence for it stands in all five languages")
ok(makers.renewal("antigravity", 9) == (makers.LIST["antigravity"], {}) and makers.renewal("grok", 9) == (makers.LIST["grok"], {"GROK_AUTH_EARLY_INVALIDATION_SECS": "9"}), "a sign-in is renewed by asking for the models: Google's program renews nothing when it is only asked whether it is signed in")

# Google's program as it was seen: it renews in the last five minutes and after the end, and not before
fake, at = scratch / "bin" / "agy", home / ".gemini/antigravity-cli/antigravity-oauth-token"
fake.parent.mkdir(exist_ok=True)
fake.write_text(f"""#!{sys.executable}
import json, os, sys, time, calendar
f = {str(at)!r}; j = json.load(open(f)); now = time.time()
end = calendar.timegm(time.strptime(j["token"]["expiry"], "%Y-%m-%dT%H:%M:%SZ"))
if sys.argv[1:] == ["models"] and end - now < 300 and not os.path.exists(f + ".offline"):
    j["token"].update(access_token="NEW", expiry=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now + 3600))); json.dump(j, open(f, "w"))
""")
fake.chmod(0o755)
os.environ["PATH"] = f"{fake.parent}:{os.environ['PATH']}"
den.HOME = home
def lasts(minutes):
    at.write_text(json.dumps({"token": {"access_token": "PASS", "refresh_token": "RENEWS", "expiry": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + minutes * 60))}, "auth_method": "consumer"}))
    den.ASKED.clear()
    return at.read_text()
for minutes in (29, 12, 3, -5):
    lasts(minutes)
    given = den.fresh_pass("antigravity", False)
    ok(given[2] == den.RUN_TIMEOUT and "NEW" in json.dumps(given[1]) and "RENEWS" not in json.dumps(given[1]) and json.loads(at.read_text())["token"]["refresh_token"] == "RENEWS", f"Google's sign-in lasts {minutes} minutes more: it is renewed first, and the run gets its whole time", given)
was = lasts(45)
ok(den.fresh_pass("antigravity", False)[2] == den.RUN_TIMEOUT and at.read_text() == was, "one that lasts longer than the longest run is left alone")
was = lasts(12)
Path(f"{at}.offline").touch()
given = den.fresh_pass("antigravity", False)
ok(at.read_text() == was and 600 < given[2] < 720 and at.stat().st_mode & 0o777 == 0o600, "without a network it stays as it was, and the run gets what is left of it", given)

print("\nits models")
ok(makers.models("grok", "Available models:\n  * grok-4.6 (default)\n  - grok-4.5\n") == ([{"value": m, "name": m} for m in ("grok-4.6", "grok-4.5")], "grok-4.6"), "Grok's list, and the one it takes by itself")
ok(makers.models("antigravity", "gemini-4-neon\tGemini 4 Neon\nclaude-opus-5\tClaude Opus 5\n")[0] == [{"value": "gemini-4-neon", "name": "Gemini 4 Neon"}, {"value": "claude-opus-5", "name": "Claude Opus 5"}], "Antigravity's list")
print(f"\nchecks: {n}  problems: {bad}")
sys.exit(1 if bad else 0)
