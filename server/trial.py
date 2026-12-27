#!/usr/bin/env python3
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try one version of an AI program before the box works with it (server/programs.py asks for this). Standard library only.

The box has it do what a Mate does, with the box's own command line (harness_cmd) and its own reader (run_harness): take a
task from its standard input, read the Mate's rules, use a tool, answer, and go on with the same conversation in a second run. The model is a
pretend one: a small service on this computer, inside this program, which speaks as the makers' services do. So a trial
costs nobody anything: no key, no sign-in and no allowance is used, and none is needed. It has a home of its own, empty and
thrown away: nothing of the person is read, and nothing a newer version writes can disturb the one that stays. Whatever
the program wants from elsewhere it does not get (a proxy that nobody listens at), so a trial says the same with and
without internet, and a refusal by a maker's service cannot be taken for a fault of the program.
usage: python3 trial.py <claude|vibe|grok|antigravity|opencode> <the program's file>
Ends with 0 when the box can work with it, else with 1, and says as its last line what was wrong."""
import contextlib, json, os, re, shutil, signal, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

WORD, FIRST, SECOND, RULE = "ready", "den-trial-one", "den-trial-two", "den-trial-rule"
TASKS = (f"Write the word {WORD} into the file ../answer.txt, then answer with the one word {WORD}. ({FIRST})",
         f"Answer with the one word {WORD}. ({SECOND})")
ASKED = []   # what the program sent to the pretend service: (path, the request's text)


def told(body):
    """What the pretend model says to a request: a tool to use (name, what it gets), or None for its last word. It takes any
    tool that runs a command, whatever a version calls it, and fills in what else that tool asks for. The command writes a file
    outside of the work folder: a Mate does that when it shares something, and a program that would ask first is found out."""
    turn = []   # what came since the model spoke last: a program may add messages of its own behind the task
    for m in body.get("messages") or body.get("contents") or []:   # Google's services call them contents, and the model "model"
        turn = [] if m.get("role") in ("assistant", "model") else turn + [m]
    if FIRST not in json.dumps(turn):   # the tool's result, or the second task
        return None
    for f in [f for t in body.get("tools") or [] for f in t.get("functionDeclarations") or [t.get("function") or t]]:
        form = f.get("input_schema") or f.get("parameters") or f.get("parametersJsonSchema") or {}
        props = form.get("properties") or {}
        for word in ("command", "CommandLine"):
            if str((props.get(word) or {}).get("type")).lower() == "string":
                fill = {"string": "a trial", "integer": 1, "number": 1, "boolean": False, "array": [], "object": {}}
                given = {k: fill.get(str((props.get(k) or {}).get("type")).lower(), "a trial") for k in form.get("required") or []}
                if "WaitMsBeforeAsync" in given:
                    given["WaitMsBeforeAsync"] = 5000   # how long Antigravity waits for a command before it lets it go on beside the talk
                return f["name"], dict(given, **{word: f"printf {WORD} > ../answer.txt"})
    return None


class Service(BaseHTTPRequestHandler):
    """The pretend service: Anthropic's messages, Google's contents, and the chat completions of everybody else."""
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def send(self, events, stream):
        if stream:
            data = "".join((f"event: {e['type']}\n" if "type" in e else "") + f"data: {json.dumps(e)}\n\n" for e in events[:-1])
            data += "" if "type" in events[-1] or "candidates" in events[-1] else "data: [DONE]\n\n"
        else:
            data = json.dumps(events[-1])
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream" if stream else "application/json")
        self.send_header("Content-Length", str(len(data.encode())))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data.encode())

    def do_GET(self):
        self.send([{"object": "list", "data": [{"id": "pretend", "object": "model", "created": 1, "owned_by": "den"}]}], False)
    do_HEAD = do_GET

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode(errors="replace")
        path = self.path.split("?")[0]
        ASKED.append((path, raw))
        try:
            body = json.loads(raw)
        except ValueError:
            body = {}
        tool = told(body)
        if path.endswith("/count_tokens"):
            self.send([{"input_tokens": 1000}], False)
        elif path.endswith("/messages"):
            self.send(self.anthropic(body, tool), body.get("stream") is True)
        elif path.endswith("/chat/completions"):
            self.send(self.others(body, tool), body.get("stream") is True)
        elif path.endswith("enerateContent"):
            self.send([self.google(body, tool)] * 2, path.endswith(":streamGenerateContent"))
        elif path.endswith(":countTokens"):
            self.send([{"totalTokens": 1000}], False)
        else:
            self.send_error(404)

    def anthropic(self, body, tool):
        use = {"input_tokens": 1000, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": 10}
        part = {"type": "tool_use", "id": "toolu_den1", "name": tool[0], "input": tool[1]} if tool else {"type": "text", "text": WORD}
        why = "tool_use" if tool else "end_turn"
        whole = {"id": f"msg_den{len(ASKED)}", "type": "message", "role": "assistant", "model": body.get("model") or "pretend",
                 "content": [part], "stop_reason": why, "stop_sequence": None, "usage": use}
        bit = {"type": "input_json_delta", "partial_json": json.dumps(tool[1])} if tool else {"type": "text_delta", "text": WORD}
        return [{"type": "message_start", "message": dict(whole, content=[], stop_reason=None, usage=dict(use, output_tokens=1))},
                {"type": "content_block_start", "index": 0, "content_block": dict(part, input={}) if tool else dict(part, text="")},
                {"type": "content_block_delta", "index": 0, "delta": bit},
                {"type": "content_block_stop", "index": 0},
                {"type": "message_delta", "delta": {"stop_reason": why, "stop_sequence": None}, "usage": use},
                {"type": "message_stop"}, whole]

    def google(self, body, tool):
        part = {"functionCall": {"name": tool[0], "args": tool[1]}} if tool else {"text": WORD}
        return {"candidates": [{"index": 0, "content": {"role": "model", "parts": [part]}, "finishReason": "STOP"}], "modelVersion": "pretend", "responseId": f"den{len(ASKED)}",
                "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 10, "totalTokenCount": 1010}}

    def others(self, body, tool):
        use = {"prompt_tokens": 1000, "completion_tokens": 10, "total_tokens": 1010}
        said = {"role": "assistant", "content": None if tool else WORD}
        if tool:
            said["tool_calls"] = [{"index": 0, "id": "call00001", "type": "function", "function": {"name": tool[0], "arguments": json.dumps(tool[1])}}]
        why, head = "tool_calls" if tool else "stop", {"id": f"den{len(ASKED)}", "created": int(time.time()), "model": body.get("model") or "pretend"}
        bit = dict(head, object="chat.completion.chunk")
        return [dict(bit, choices=[{"index": 0, "delta": said, "finish_reason": None}]),
                dict(bit, choices=[{"index": 0, "delta": {}, "finish_reason": why}], usage=use),
                dict(head, object="chat.completion", choices=[{"index": 0, "message": said, "finish_reason": why}], usage=use)]


def lead(harness, home, port):
    """Lead the program to the pretend service, the way its maker's documentation names for a service of one's own.
    Returns the model to ask."""
    if harness == "claude":
        os.environ.update(ANTHROPIC_BASE_URL=f"http://127.0.0.1:{port}", ANTHROPIC_API_KEY="den-trial",
                          CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1")
        return ""
    if harness == "vibe":
        (home / ".vibe").mkdir()
        (home / ".vibe" / "config.toml").write_text(
            'active_model = "pretend"\nenable_telemetry = false\n\n[[providers]]\nname = "den-trial"\n'
            f'api_base = "http://127.0.0.1:{port}/v1"\n\n[[models]]\nname = "pretend"\nprovider = "den-trial"\nalias = "pretend"\n'
            "input_price = 1.0\noutput_price = 1.0\n")
        return "pretend"
    if harness == "grok":
        (home / ".grok").mkdir()
        (home / ".grok" / "config.toml").write_text(
            f'[models]\ndefault = "pretend"\n\n[model.pretend]\nmodel = "pretend"\nbase_url = "http://127.0.0.1:{port}/v1"\napi_key = "den-trial"\ncontext_window = 200000\n')
        return "pretend"
    if harness == "antigravity":   # Google's program with a key in the place of a sign-in
        (home / ".gemini" / "antigravity-cli").mkdir(parents=True)
        (home / ".gemini" / "antigravity-cli" / "settings.json").write_text(json.dumps({"modelProvider": "gemini"}))
        os.environ.update(GEMINI_API_KEY="den-trial", GOOGLE_GEMINI_BASE_URL=f"http://127.0.0.1:{port}")
        return ""
    os.environ.update(OPENCODE_DISABLE_MODELS_FETCH="1", OPENCODE_CONFIG_CONTENT=json.dumps({"providers": {"den-trial": {
        "name": "A trial", "package": "@opencode/ai/providers/openai-compatible",
        "settings": {"baseURL": f"http://127.0.0.1:{port}/v1", "apiKey": "den-trial"},
        "models": {"pretend": {"name": "Pretend", "limit": {"context": 200000, "output": 8000}, "cost": {"input": 1, "output": 1}}}}}}))
    return "den-trial/pretend"


def trial(harness, program):
    """What is wrong with this version of the program: "" when the box can work with it."""
    home = Path(tempfile.mkdtemp(prefix="den-trial-"))
    keep = {k: os.environ[k] for k in ("LANG", "TZ", "TMPDIR", "VIBE_TOKEN_STORE") if k in os.environ}
    service = ThreadingHTTPServer(("127.0.0.1", 0), Service)
    threading.Thread(target=service.serve_forever, daemon=True).start()
    try:
        for d in ("bin", "conf", "mates/trial"):
            (home / d).mkdir(parents=True)
        nobody = "http://127.0.0.1:9"
        os.environ.clear()
        os.environ.update(keep, HOME=str(home), PATH=f"{home / 'bin'}:/usr/local/bin:/usr/bin:/bin", DEN_CONF=str(home / "conf"), DEN_BEASTS=str(home / "mates"),
                          DEN_RUN_TIMEOUT="300", HTTPS_PROXY=nobody, https_proxy=nobody, HTTP_PROXY=nobody, http_proxy=nobody,
                          NO_PROXY="127.0.0.1,localhost", no_proxy="127.0.0.1,localhost", DISABLE_AUTOUPDATER="1",
                          OPENCODE_DISABLE_AUTOUPDATE="1", VIBE_ENABLE_UPDATE_CHECKS="false", GROK_DISABLE_AUTOUPDATER="1", AGY_CLI_DISABLE_AUTO_UPDATE="true")
        model = lead(harness, home, service.server_port)
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import den
        (home / "bin" / den.HARNESSES[harness]["bin"]).symlink_to(program)
        den._MD.update(at=time.time(), data={})   # the public list of models is not asked for
        den.signed_in = lambda h: True            # nobody is: the pretend service asks for nothing (den.barred)
        work, session = home / "mates" / "trial", None
        (work / "AGENTS.md").write_text(f"The word of this Mate is {RULE}.\n")   # laid as in the template: Claude Code reads the other file, which names this one
        (work / "CLAUDE.md").write_text("@AGENTS.md\n")
        for n, task in enumerate(TASKS):
            del ASKED[:]
            r = den.run_harness(harness, task, work, agent="trial", session=session, model=model)
            print(json.dumps({k: r[k] for k in ("ok", "text", "secs", "session_id", "context_tokens", "usd")})[:700], flush=True)
            which = ("the first run", "the second run")[n]
            if not r["ok"] or r["text"].strip() != WORD:
                return f"{which} did not end as the box reads it: " + " ".join((r["text"] or "nothing was said").split())[:300]
            if not r["session_id"]:
                return f"{which} did not name its conversation"
            if not r["context_tokens"]:
                return f"{which} did not say how large its conversation is"
            if not r["usd"] and harness not in den.makers.FILES:   # these two name a cost seldom or never
                return f"{which} did not say what it cost"
            if n == 0 and harness != "vibe" and not any(RULE in raw for _, raw in ASKED):   # Vibe does so in a folder it trusts; its Mates read them since each task says so
                return "it did not read the Mate's rules (AGENTS.md)"
            if n == 0 and not (work.parent / "answer.txt").exists():
                return "it did not run a command without asking"
            if n and not any(FIRST in raw for _, raw in ASKED):
                return "it did not go on with its conversation"
            session = r["session_id"]
        return ""
    finally:
        service.shutdown()
        end(home)
        for top, _, _ in os.walk(home):   # Vibe keeps some folders shut for writing
            with contextlib.suppress(OSError):
                os.chmod(top, 0o700)
        shutil.rmtree(home, ignore_errors=True)


def end(home):
    """End what the trial left running (OpenCode starts a service of its own, in the trial's home): known by its home."""
    for sig in (signal.SIGTERM, signal.SIGKILL):
        there = False
        for p in Path("/proc").iterdir():
            with contextlib.suppress(OSError, ValueError):
                if int(p.name) != os.getpid() and f"HOME={home}".encode() in (p / "environ").read_bytes().split(b"\0"):
                    os.kill(int(p.name), sig)
                    there = True
        if not there:
            return
        time.sleep(1)


if __name__ == "__main__":
    wrong = trial(sys.argv[1], os.path.abspath(sys.argv[2]))
    print(f"{sys.argv[1]}: " + (wrong or "the box can work with it"))
    sys.exit(1 if wrong else 0)
