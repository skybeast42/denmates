# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try how a newer version of an AI program comes into the box (server/programs.py, server/trial.py, run_update in server/den.py),
without a box, without a network and without a real program. The makers are pretend ones: a stand-in for curl hands out what
their addresses would, installers that take a version the way the real ones do, and one small program under the five names,
which speaks with the trial's pretend service as the real ones speak with theirs, and prints what they print.
A good version is taken; a bad one is held and said, and a still newer one tried; a refusal, no network or a trial that does not
work here leaves everything as it was and holds nothing; the trial sees nothing of the person; a stop at any moment leaves a
program that works; no Mate is interrupted.
usage: python3 tests/check_programs.py <apps/den folder> <empty scratch folder>
"""
import contextlib, hashlib, io, json, os, re, shutil, signal, subprocess, sys, tarfile, threading, time
from pathlib import Path

app, scratch = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
home, maker, conf = scratch / "home", scratch / "maker", scratch / "conf"
for d in (home, maker / "bin", conf, scratch / "beasts", scratch / "tmp"):
    d.mkdir(parents=True, exist_ok=True)
# a copy of the box's files, for the list of versions names the checksums of Antigravity's real files, and here come pretend ones
for d in ("server", "image", "bin", "template", "beasts"):
    shutil.copytree(app / d, scratch / "app" / d, symlinks=True)
for f in ("VERSION", "NEWS.json", "CHANGELOG.md"):
    shutil.copy(app / f, scratch / "app" / f)
app = scratch / "app"
for k in [k for k in os.environ if k.startswith("DEN_") or k.endswith("_API_KEY")]:
    del os.environ[k]
os.environ.update(HOME=str(home), DEN_CONF=str(conf), DEN_BEASTS=str(scratch / "beasts"), DEN_APP=str(app), TMPDIR=str(scratch / "tmp"),
                  PATH=f"{maker / 'bin'}:/usr/local/bin:/usr/bin:/bin", GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1")
sys.path.insert(0, str(app / "server"))
sys.dont_write_bytecode = True
import den, programs  # noqa: E402

bad = []


def ok(cond, what, said=""):
    print(("ok   " if cond else "FAIL ") + what + ("" if cond or said == "" else f"   | {str(said)[:600]}"), flush=True)
    if not cond:
        bad.append(what)


# ---------- the pretend makers ----------
PROGRAM = r'''#!/usr/bin/python3
import json, os, subprocess, sys, time, tomllib, urllib.request, uuid
from pathlib import Path
NAME, VERSION, KIND = "@NAME@", "@VERSION@", "@KIND@"
a, home = sys.argv[1:], Path.home()
after = lambda *n: next((a[i + 1] for i, x in enumerate(a[:-1]) if x in n), "")
if a == ["--version"]:
    if KIND == "dead":
        sys.exit("cannot start")
    print({"claude": f"{VERSION} (Claude Code)", "vibe": f"vibe {VERSION}", "grok": f"grok {VERSION} (d45bc0d81417)", "antigravity": VERSION, "opencode": f"opencode v{VERSION}"}[NAME]); sys.exit()
if a[:2] == ["run", "--help"]:
    print("--session --model --format --auto"); sys.exit()
if {"opencode": a[:1] != ["run"], "antigravity": "--input-format" not in a}.get(NAME, "-p" not in a):
    sys.exit()
with open("@SEEN@", "a") as f:
    f.write(json.dumps({"name": NAME, "version": VERSION, "home": sorted(p.name for p in home.iterdir()), "at": str(home),
                        "env": dict(os.environ), "args": a}) + "\n")
if KIND == "slow" and Path("@SEEN@.wait").exists():
    time.sleep(120)
if KIND == "option":
    sys.exit("error: unknown option " + a[1])
task, sid = sys.stdin.read(), after("--resume", "-s", "-r", "--conversation")
if NAME == "antigravity":
    task = json.loads(task)["message"]["content"]
if KIND == "forgets":
    sid = ""
kept = home / "talks" / f"{sid}.json"
talk = json.loads(kept.read_text()) if sid else []
if KIND != "rules" and NAME != "vibe" and not talk and Path("AGENTS.md").exists():   # the rules of the folder it runs in; Vibe reads them only in a folder it trusts
    talk.append({"role": "user", "content": Path("AGENTS.md").read_text()})
sid = sid or "s" + uuid.uuid4().hex[:12]
talk.append({"role": "user", "content": task})
if NAME == "claude":
    url, model = os.environ["ANTHROPIC_BASE_URL"] + "/v1/messages", "model-one"
    talk.append({"role": "user", "content": "a reminder of the program's own"})
elif NAME == "vibe":
    c = tomllib.loads((home / ".vibe/config.toml").read_text())
    url, model = c["providers"][0]["api_base"] + "/chat/completions", after("--model") or c["active_model"]
elif NAME == "grok":
    c = tomllib.loads((home / ".grok/config.toml").read_text())["model"][after("-m")]
    url, model = c["base_url"] + "/chat/completions", c["model"]
elif NAME == "antigravity":
    assert json.loads((home / ".gemini/antigravity-cli/settings.json").read_text())["modelProvider"] == "gemini"
    url, model = os.environ["GOOGLE_GEMINI_BASE_URL"] + "/v1beta/models/pretend", ""
else:
    who, model = after("-m").split("/")
    url = json.loads(os.environ["OPENCODE_CONFIG_CONTENT"])["providers"][who]["settings"]["baseURL"] + "/chat/completions"
form = {"type": "object", "properties": {"command": {"type": "string"}, "why": {"type": "string"}}, "required": ["command", "why"]}
tools = [{"name": "Look", "input_schema": {"type": "object", "properties": {"path": {"type": "string"}}}}, {"name": "Shell", "input_schema": form}] if NAME == "claude" else \
    [{"type": "function", "function": {"name": "shell", "parameters": form}}]
events, usage = [], {}
def google(turn):   # one question to a service that speaks as Google's
    many = turn % 2 == 0
    body = {"contents": [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]} for m in talk],
            "tools": [{"functionDeclarations": [{"name": "run_command", "parameters": {"type": "OBJECT", "properties": {"CommandLine": {"type": "STRING"}, "why": {"type": "STRING"}}, "required": ["CommandLine", "why"]}}]}]}
    req = urllib.request.Request(url + (":streamGenerateContent?alt=sse" if many else ":generateContent"), json.dumps(body).encode(), {"Content-Type": "application/json"})
    said = urllib.request.urlopen(req, timeout=20).read().decode()
    x = json.loads(said[6:] if many else said)     # a second line, as others end with, would break it here as it breaks the real one
    part, u = x["candidates"][0]["content"]["parts"][0], x["usageMetadata"]
    args = (part.get("functionCall") or {}).get("args")
    return {"prompt_tokens": u["promptTokenCount"], "completion_tokens": u["candidatesTokenCount"]}, args and dict(args, command=args["CommandLine"]), part.get("text", "")
for turn in range(4):
    if NAME == "antigravity":
        usage, call, text = google(turn)
        if not call:
            talk.append({"role": "assistant", "content": text})
            break
        assert call["why"], "a value the tool asks for is missing"
        if KIND != "asks":
            subprocess.run(call["command"], shell=True)
        talk += [{"role": "assistant", "content": "a tool"}, {"role": "tool", "content": "done"}]
        continue
    req = urllib.request.Request(url, json.dumps({"model": model, "messages": talk, "tools": tools, "stream": turn % 2 == 0}).encode(), {"Content-Type": "application/json"})
    said = urllib.request.urlopen(req, timeout=20).read().decode()
    rows = [json.loads(x[6:]) for x in said.splitlines() if x.startswith("data: {")] or [json.loads(said)]
    if NAME == "claude":
        whole = rows[-1] if "content" in rows[-1] else None
        part = whole["content"][0] if whole else dict(rows[1]["content_block"])
        if not whole:
            d = rows[2]["delta"]
            part.update({"input": json.loads(d["partial_json"])} if "partial_json" in d else {"text": d["text"]})
        usage, call, text = whole["usage"] if whole else rows[-2]["usage"], (part["input"] if part["type"] == "tool_use" else None), part.get("text", "")
    else:
        m = rows[0]["choices"][0].get("delta") or rows[0]["choices"][0]["message"]
        usage, call, text = rows[-1]["usage"], (json.loads(m["tool_calls"][0]["function"]["arguments"]) if m.get("tool_calls") else None), m.get("content") or ""
    if not call:
        talk.append({"role": "assistant", "content": text})
        break
    assert call["why"], "a value the tool asks for is missing"
    if KIND != "asks":
        subprocess.run(call["command"], shell=True)
    talk += [{"role": "assistant", "content": "a tool"}, {"role": "user" if NAME == "claude" else "tool", "content": "done"}]
kept.parent.mkdir(exist_ok=True)
(home / "talks" / f"{sid}.json").write_text(json.dumps(talk))
new = KIND == "words"      # the maker calls things by another name from this version on
if NAME == "claude":
    print(json.dumps({"type": "system", "session_id": sid}))
    print(json.dumps({"type": "outcome" if new else "result", "result": text, "is_error": False, "session_id": sid, "total_cost_usd": 0.01, "num_turns": 1, "usage": usage}))
elif NAME == "vibe":
    Path(after("--output-dir"), "session.json" if new else "export.json").write_text(json.dumps({"session_id": sid, "cost_usd": 0.01, "steps": 1,
        "usage": {"input_tokens": usage["prompt_tokens"], "output_tokens": usage["completion_tokens"]}, "config": {}}))
    print(text)
elif NAME == "grok":
    print(json.dumps({"type": "text", "data": text}))
    print(json.dumps({"type": "usage", "usage": {"input_tokens": usage["prompt_tokens"], "output_tokens": usage["completion_tokens"]}}))
    print(json.dumps({"type": "over" if new else "end", "stopReason": "end_turn", "sessionId": sid, "num_turns": 1, "modelUsage": {model: {}}}))
elif NAME == "antigravity":
    print(json.dumps({"event": "step_update", "step_update": {"step_type": "agent_response", "state": "DONE", "usage": {"input_tokens": usage["prompt_tokens"], "output_tokens": usage["completion_tokens"]}}}))
    print(json.dumps({"event": "outcome" if new else "result", "result": {"conversation_id": sid, "status": "SUCCESS", "response": text}}))
else:
    print(json.dumps({"type": "text", "sessionID": sid, "part": {"text": text}}))
    print(json.dumps({"type": "step-done" if new else "step_finish", "sessionID": sid, "part": {"cost": 0.01, "tokens": {"input": usage["prompt_tokens"], "output": 10}}}))
'''
SEEN = scratch / "seen.jsonl"
(maker / "program.py").write_text(PROGRAM.replace("@SEEN@", str(SEEN)))
MAKE = f'''make() {{   # <name> <version> <file>: what this version is like stands in a file of its name; else it is good
  kind=$(cat "{maker}/$1-$2" 2>/dev/null || echo good); [ "$kind" != refused ] || {{ echo "503 Service Unavailable" >&2; exit 22; }}
  mkdir -p "$(dirname "$3")"; [ "$kind" != half ] || [ ! -e "{SEEN}.wait" ] || {{ head -c 400 "{maker}/program.py" > "$3"; chmod 755 "$3"; echo here > "{scratch}/half"; sleep 120; }}
  sed -e "s|@NAME@|$1|; s|@VERSION@|$2|; s|@KIND@|$kind|" "{maker}/program.py" > "$3"; chmod 755 "$3"
}}
'''
(maker / "claude.sh").write_text(MAKE + 'make claude "$1" "$HOME/.local/share/claude/versions/$1"; mkdir -p "$HOME/.local/bin"; ln -sfn "$HOME/.local/share/claude/versions/$1" "$HOME/.local/bin/claude"\n')
(maker / "opencode.sh").write_text(MAKE + '[ "$1" = --version ] && [ "$3" = --no-modify-path ] || exit 2\nmake opencode "$2" "$HOME/.opencode/bin/opencode"\n')
(maker / "grok.sh").write_text(MAKE + '[ $# = 1 ] || exit 2\nmake grok "$1" "$HOME/.grok/bin/grok"\n')
(maker / "vibe.sh").write_text(MAKE + 'v=$(sed "s/mistral-vibe==//" "$UV_CONSTRAINT"); e="$UV_TOOL_DIR/mistral-vibe/bin"; make vibe "$v" "$e/vibe"; cp "$e/vibe" "$e/vibe-acp"\n'
                             'mkdir -p "$UV_TOOL_BIN_DIR"; for n in vibe vibe-acp; do ln -sfn "$e/$n" "$UV_TOOL_BIN_DIR/$n"; done\n')
(maker / "bin" / "curl").write_text(f'''#!/bin/bash
[ ! -e "{maker}/offline" ] || exit 6
case "${{@: -1}}" in
  https://claude.ai/install.sh) f=claude.sh ;; https://mistral.ai/vibe/install.sh) f=vibe.sh ;; https://opencode.ai/v2/install) f=opencode.sh ;;
  https://downloads.claude.ai/claude-code-releases/latest) f=claude.new ;; https://pypi.org/pypi/mistral-vibe/json) f=vibe.new ;;
  https://opencode.ai/update/api/latest/cli/npm) f=opencode.new ;; https://x.ai/cli/install.sh) f=grok.sh ;; https://x.ai/cli/stable) f=grok.new ;;
  https://antigravity-cli-auto-updater-*/manifests/linux_*.json) f=antigravity.new ;;
  https://storage.googleapis.com/antigravity-public/antigravity-cli/*)   # the file itself, by its version: refused, or cut off in the middle, as the installers above do it
    v="${{@: -1}}"; v="${{v#*antigravity-cli/}}"; v="${{v%%-*}}"; f="agy-$v.tar.gz"; kind="$(cat "{maker}/antigravity-$v" 2>/dev/null)"
    [ "$kind" != refused ] || exit 22
    [ "$kind" != half ] || [ ! -e "{SEEN}.wait" ] || {{ head -c 400 "{maker}/$f"; echo here > "{scratch}/half"; sleep 120; }} ;;
  *) exit 22 ;;
esac
cat "{maker}/$f"
''')
(maker / "bin" / "curl").chmod(0o755)

ALL = ("opencode", "claude", "vibe", "grok", "antigravity")
LISTED = programs.listed()
KNOWN = {h: LISTED[h] for h in ALL}
up = lambda v, n: ".".join([*v.split(".")[:2], str(int(v.split(".")[2]) + n)])   # n versions further on


def pack(v, kind="good"):
    """Antigravity's file of this version, as its maker has it: (address, checksum)."""
    text = (maker / "program.py").read_text().replace("@NAME@", "antigravity").replace("@VERSION@", v).replace("@KIND@", kind).encode()
    with tarfile.open(maker / f"agy-{v}.tar.gz", "w:gz") as t:
        about = tarfile.TarInfo("antigravity")
        about.size, about.mode = len(text), 0o755
        t.addfile(about, io.BytesIO(text))
    return programs.PARCEL.format(v, 1), hashlib.sha512((maker / f"agy-{v}.tar.gz").read_bytes()).hexdigest()


def release(h, v, kind="good"):
    """The maker brings out a version."""
    (maker / f"{h}-{v}").write_text(kind)
    if h == "antigravity":
        url, sum_ = pack(v, kind)
        (maker / "antigravity.new").write_text(json.dumps({"version": v, "url": url, "sha512": sum_}))
        return
    (maker / f"{h}.new").write_text(v if h in ("claude", "grok") else json.dumps({"info": {"version": v}} if h == "vibe" else {"version": v}))


def do(*what, wait=True):
    p = subprocess.Popen([sys.executable, str(app / "server" / "programs.py"), *what], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
    return p.communicate(timeout=300)[0] if wait else p


def runs(h):
    """The version a Mate's next run gets."""
    return programs.version_of(programs.PROGRAM[h])


seen = lambda: [json.loads(x) for x in SEEN.read_text().splitlines()] if SEEN.exists() else []
state = lambda: json.loads((conf / "programs.json").read_text()) if (conf / "programs.json").exists() else {"held": {}, "tried": {}}

programs.LIST.write_text("".join(f"antigravity {KNOWN['antigravity']} 1 {(sum_ := pack(KNOWN['antigravity'])[1])} {sum_}\n" if ln.startswith("antigravity ") else ln for ln in programs.LIST.read_text().splitlines(True)))

# ---------- 1. the first start ----------
print("\n1. the first start installs the versions of the list")
ok(sorted(LISTED) == sorted(den.HARNESSES) and programs.WANTED == list(ALL), "the list names a version of each of the five programs, a new box is to have all of them, and OpenCode comes first: a new box answers on its free model", (LISTED, programs.WANTED))
for h in ALL:
    release(h, up(KNOWN[h], 5))   # newer ones are out
(maker / "offline").touch()
out = do("first")
ok(all(f"{h}: FAILED" in out and runs(h) is None for h in ALL) and "all done" in out, "without a network nothing is installed, and it says so", out)
(maker / "offline").unlink()
out = do("first")
ok({h: runs(h) for h in ALL} == KNOWN, "each program is there in the version of the list, though its maker has a newer one", out)
ok(not seen(), "no program had to answer for that")
out = do("first")
ok(all(f"{h}: installed" in out for h in ALL) and "installing" not in out, "the next start leaves them alone")
ok(all((programs.PROGRAM[h].resolve().stat().st_mode & 0o755) == 0o755 for h in ALL) and not list((home / ".cache").glob("den-programs/*")),
   "a family's persons may run them, and nothing is left of the installers' work")

# ---------- 2. a good version ----------
print("\n2. a newer version that passes")
(home / ".claude").mkdir()
(home / ".claude" / ".credentials.json").write_text("the person's sign-in")
den.write_keys({"ANTHROPIC_API_KEY": "sk-ant-of-the-person", "MISTRAL_API_KEY": "mistral-of-the-person"})
costs = (conf / "costs.jsonl")
os.environ.update(den.read_keys())   # as the server hands its programs the keys (run_env)
out = do("fetch")
for k in den.KEY_NAMES:
    os.environ.pop(k, None)
ok(state()["tried"] == {h: up(KNOWN[h], 5) for h in ALL} and {h: runs(h) for h in ALL} == KNOWN, "the five newer versions are laid beside and passed; the old ones still run", out)
new = [x for x in seen() if x["version"] == up(KNOWN[x["name"]], 5)]
ok(len(new) == 10 and [bool({"-s", "--resume", "-r", "--conversation"} & set(x["args"])) for x in new] == [False, True] * 5, "each did two runs, the second in the conversation of the first")
ok(not any("of-the-person" in v for x in seen() for v in x["env"].values()) and not any(x["at"].startswith(str(home)) or ".claude" in x["home"] for x in seen()),
   "in a trial there is no key and no sign-in of the person, and another home")
ok(all(x["env"][k] == "http://127.0.0.1:9" for x in seen() for k in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY")), "and no way to a service that would count it")
ok(not costs.exists() and not (conf / "runs").exists() and not (conf / "models_seen.json").exists(), "the box books nothing for it: no cost, no run, no model")
ok(not list((scratch / "tmp").iterdir()), "the trial's home is gone", list((scratch / "tmp").iterdir()))
n = len(seen())
do("fetch")
ok(len(seen()) == n, "what passed and waits is not tried again")
out = do("turn")
ok({h: runs(h) for h in ALL} == {h: up(KNOWN[h], 5) for h in ALL} and state()["tried"] == {}, "then they are put in place", out)
ok(all(KNOWN[h] in programs.there(h) for h in ALL), "the ones before are still there")
do("fetch")
ok(all(programs.there(h) == [runs(h)] for h in ALL), "and gone after the next look: one version of each is kept", {h: programs.there(h) for h in ALL})

# ---------- 3. bad versions ----------
print("\n3. a newer version the box cannot work with")
base = {h: runs(h) for h in ALL}
for kind, said in (("words", "the first run"), ("option", "unknown option"), ("asks", "without asking"), ("forgets", "did not go on")):
    for h in ALL:
        release(h, up(base[h], 1), kind)
    SEEN.unlink()
    out = do("fetch", "--again")
    held = state()["held"]
    ok({h: runs(h) for h in ALL} == base and state()["tried"] == {} and {h: held.get(h, {}).get("version") for h in ALL} == {h: up(base[h], 1) for h in ALL}
       and all(said in x["why"] for x in held.values()), f"held, and the version before runs on: {kind} ({held.get('claude', {}).get('why', '')[:70]})", out)
READS = [h for h in ALL if h != "vibe"]
for h in READS:
    release(h, up(base[h], 1), "rules")
out = do("fetch", "--again")
ok(all(runs(h) == base[h] and "did not read the Mate's rules" in state()["held"][h]["why"] for h in READS),
   "held too: one that leaves out the rules of the Mate it runs for", out)
ok("update failed" not in out and all(programs.there(h) == [base[h]] for h in ALL), "that is no failed update, and the held version takes no room")
SEEN.unlink()
out = do("fetch")
ok(not seen() and {h: runs(h) for h in ALL} == base, "the next day it is not tried again", out)
release("claude", up(base["claude"], 2), "dead")
out = do("fetch")
ok("update failed" not in out and runs("claude") == base["claude"] and state()["held"]["claude"]["version"] == up(base["claude"], 2) and state()["held"]["claude"]["why"] == "it does not start",
   "a version that is installed and does not even start is held as well, and not fetched again every hour", out)
for h in ALL:
    release(h, up(base[h], 3))
out = do("fetch") + do("turn")
ok({h: runs(h) for h in ALL} == {h: up(base[h], 3) for h in ALL} and state() == {"held": {}, "tried": {}}, "a still newer one that is good is taken, and nothing is held any more", out)

# ---------- 4. what says nothing about the version ----------
print("\n4. a refusal, no network, a trial that does not work here")
base = {h: runs(h) for h in ALL}
(maker / "offline").touch()
out = do("fetch")
ok(all(f"{h}: update failed" in out for h in ALL) and {h: runs(h) for h in ALL} == base and state()["held"] == {}, "without a network: said, nothing held, the programs run on")
(maker / "offline").unlink()
for h in ALL:
    release(h, up(base[h], 1), "refused")
out = do("fetch")
ok(all(f"{h}: update failed" in out for h in ALL) and {h: runs(h) for h in ALL} == base and state()["held"] == {}, "the maker's server refuses the download: the same", out)
for h in ALL:
    release(h, up(base[h], 1))
own, programs.PROGRAM["claude"] = programs.PROGRAM["claude"], maker / "gone"
asked, programs.tried = [], lambda h, path: asked.append(str(path)) or "nothing works here"
ok(programs.judge("claude", "1.2.3", "1.2.2") == ("unclear", "nothing works here") and asked[2:] == [str(maker / "gone")] and len(asked) == 3,
   "a version that fails twice is held against the one that runs: when that fails too, nothing is said about the version")
programs.PROGRAM["claude"] = own
place = programs.place("claude", base["claude"])
good = place.read_text()
place.write_text(good.replace('"good"', '"words"'))   # the one that runs would fail the trial too
release("claude", up(base["claude"], 1), "words")
os.environ["DEN_HARNESSES"] = "claude"
out = do("fetch")
ok("unclear" in out and "claude: update failed" in out and state()["held"] == {} and runs("claude") == base["claude"], "so in the whole: not held, said as a failed update, tried again", out)
place.write_text(good)
del os.environ["DEN_HARNESSES"]

programs.LIST.write_text(re.sub(r"(?m)^(antigravity \S+ \S+) \S+ \S+$", r"\1 " + "0" * 128 + " " + "0" * 128, was := programs.LIST.read_text()))
programs.remove("antigravity", KNOWN["antigravity"])
ok(programs.lay("antigravity", KNOWN["antigravity"]) == ("away", "what came is not what its maker names: the checksum is another one") and KNOWN["antigravity"] not in programs.there("antigravity"),
   "a file of Antigravity with another checksum than the list names is not taken")
programs.LIST.write_text(was)

# ---------- 5. stopped in the middle ----------
print("\n5. the box is stopped in the middle")
do("fetch", "--again")
do("turn")
base = {h: runs(h) for h in ALL}


def stopped(h, kind, there):
    """Stop everything at once while a version of this kind comes in, as when the container is ended."""
    release(h, up(base[h], 7), kind)
    os.environ["DEN_HARNESSES"] = h
    SEEN.unlink(missing_ok=True)
    (scratch / "half").unlink(missing_ok=True)
    Path(f"{SEEN}.wait").touch()
    p = do("fetch", wait=False)
    for _ in range(300):
        if there():
            break
        time.sleep(0.05)
    for q in Path("/proc").iterdir():   # all that began here, in whatever group
        with contextlib.suppress(OSError, ValueError):
            if int(q.name) != os.getpid() and f"{scratch}/".encode() in (q / "environ").read_bytes():
                os.kill(int(q.name), signal.SIGKILL)
    Path(f"{SEEN}.wait").unlink()
    p.wait()
    p.stdout.close()
    now = runs(h)
    release(h, up(base[h], 7))
    out = do("first") + do("fetch") + do("turn")
    del os.environ["DEN_HARNESSES"]
    return now, runs(h), out


for h in ALL:
    now, after, out = stopped(h, "half", (scratch / "half").exists)
    ok(now == base[h] and after == up(base[h], 7), f"{h}, while it is fetched: the version before runs, and the next look brings the new one", (now, after, out))
    base[h] = after
    now, after, out = stopped(h, "slow", lambda: any(x["version"] == up(base[h], 7) for x in seen()))
    ok(now == base[h] and after == up(base[h], 7), f"{h}, in its trial: the same", (now, after, out))
    base[h] = after

steps, broken = 0, []
CHANGES = ("replace", "link", "unlink", "symlink", "rename")
for h in ALL:
    old, to = runs(h), up(base[h], 1)
    release(h, to)
    ok(programs.lay(h, to)[0] == "there", f"{h} {to} lies beside")
    if h == "opencode":       # as its own installer leaves it, and as every box before this version has it: the file itself
        file = programs.place(h, old)
        programs.PROGRAM[h].unlink()
        file.rename(programs.PROGRAM[h])
    if h == "vibe":           # as Vibe's own installer lays it, in uv's folder
        before = home / ".local/share/uv/tools/mistral-vibe/bin"
        before.mkdir(parents=True)
        (before / "vibe").write_text(programs.place(h, old).read_text())
        (before / "vibe").chmod(0o755)
        programs.point(programs.PROGRAM[h], before / "vibe")
        programs.remove(h, old)
    for at in range(1, 40):   # a child that ends at once before its nth change on the disk, as when the box is stopped there
        child = os.fork()
        if not child:
            count = [0]

            def stop_at(real):
                def step(*x, **kw):
                    count[0] += 1
                    if count[0] == at:
                        os._exit(9)
                    return real(*x, **kw)
                return step
            for n in CHANGES:
                setattr(os, n, stop_at(getattr(os, n)))
            os._exit(0 if programs.turn(h, to) else 1)
        code = os.waitstatus_to_exitcode(os.waitpid(child, 0)[1])
        steps += code == 9
        if runs(h) not in (old, to):
            broken.append((h, at, runs(h)))
        if code != 9:
            break
    ok(code == 0 and runs(h) == to, f"{h} is put in place in the end", (code, runs(h)))
    base[h] = to
ok(not broken and steps >= 8, f"stopped before each of the {steps} changes on the disk that put them in place: there is a program that works at every moment", broken)
do("fetch")
ok(not (home / ".local/share/uv/tools/mistral-vibe").exists() and programs.there("vibe") == [base["vibe"]] and programs.there("opencode") == [base["opencode"]],
   "what lay there before the box kept versions side by side is gone after the next look")

programs.lay("opencode", KNOWN["opencode"])
programs.place("opencode", base["opencode"]).write_text("broken")
out = do("first")
ok(runs("opencode") == KNOWN["opencode"] and "runs again" in out, "a program that does not start any more: the box goes back to one that is still there", out)
programs.place("opencode", KNOWN["opencode"]).write_text("broken")
programs.place("opencode", base["opencode"]).unlink()
programs.place("claude", base["claude"]).write_text("broken")
out = do("first")
ok((runs("opencode"), runs("claude")) == (KNOWN["opencode"], KNOWN["claude"]) and out.count("installed now") == 2, "and fetches the version of the list where none is", out)
v = up(base["vibe"], 1)
release("vibe", v)
ok(programs.lay("vibe", v)[0] == "there" and (programs.place("vibe", v).write_text("broken") or not programs.turn("vibe", v)) and runs("vibe") == base["vibe"],
   "a version that does not start from its place is not left there: the one before is back at once")
programs.remove("vibe", v)

# ---------- a box that is behind the list ----------
print("\na box with older programs than the list names")
os.environ["DEN_HARNESSES"] = "claude"
old, new = up(KNOWN["claude"], -1), up(KNOWN["claude"], 90)
(maker / f"claude-{old}").write_text("good")
programs.lay("claude", old)
programs.turn("claude", old)
release("claude", new, "words")
SEEN.unlink(missing_ok=True)
out = do("fetch") + do("turn")
ok(runs("claude") == KNOWN["claude"] and state()["held"]["claude"]["version"] == new, "the newest is bad: it is held, and the one of the list is taken", out)
SEEN.unlink()
out = do("fetch")
ok(not seen() and state()["held"]["claude"]["version"] == new and runs("claude") == KNOWN["claude"], "the next day the newest stays held", out)
programs.lay("claude", old)
programs.turn("claude", old)
(maker / f"claude-{KNOWN['claude']}").write_text("forgets")
programs.remove("claude", KNOWN["claude"])
do("fetch")
SEEN.unlink()
out = do("fetch")
ok(not seen() and runs("claude") == old and state()["held"]["claude"]["version"] == new and sorted(state()["held"]["claude"]["all"]) == sorted([KNOWN["claude"], new]),
   "both are bad: both are held, neither is fetched again every day, and the page names the newest", (out, state()))
(maker / f"claude-{KNOWN['claude']}").unlink()
release("claude", up(new, 1))
do("fetch")
do("turn")
ok(runs("claude") == up(new, 1) and state()["held"] == {}, "a still newer one that is good clears both")
del os.environ["DEN_HARNESSES"]

# ---------- 6. the server ----------
print("\n6. the server: no Mate is interrupted, and the page is told")
den.log = lambda *a: den.LOG.append(" ".join(str(x) for x in a))
sleep, waits = time.sleep, []
for h in ALL:
    release(h, up(runs(h), 10))
base = {h: runs(h) for h in ALL}
SEEN.unlink(missing_ok=True)
den.RUNS["cook"] = {"running": True}
den.time.sleep = lambda s: (waits.append((den.UPDATE["running"], den.UPDATE["looking"], den.HOLD.is_set(), runs("claude"))), sleep(0.05))
t = threading.Thread(target=den.run_update)
t.start()
while len([w for w in waits if state()["tried"]]) < 5 and t.is_alive():
    sleep(0.05)
ok(len(state()["tried"]) == 5 and {h: runs(h) for h in ALL} == base and den.UPDATE["looking"] and not den.UPDATE["running"] and not den.HOLD.is_set(),
   "while a Mate works, newer versions are fetched and tried and none is put in place; other Mates may begin", (state(), waits[-3:]))
den.run_update()
ok(t.is_alive(), "a second click changes nothing")
moments, ask = [], den.ask_programs
den.ask_programs = lambda *what: (moments.append((what[0], den.HOLD.is_set(), den.UPDATE["running"])), ask(*what))[1]
den.RUNS["cook"]["running"] = False
t.join(120)
den.time.sleep = sleep
ok(moments == [("turn", True, True)] and {h: runs(h) for h in ALL} == {h: up(base[h], 10) for h in ALL} and not den.HOLD.is_set() and not den.UPDATE["running"] and not den.UPDATE["looking"],
   "when it is done they are put in place, and only in that moment no run begins", (moments, state()))
ok(den.OC_SEARCH["stop"] is True, "OpenCode's background service, which is still the version before, is to be stopped before the next run")
den.OC_SEARCH["stop"] = False
ok(den.UPDATE["failed"] is None and den.UPDATE["last"] and den.UPDATE["held"] == {} and up(base["claude"], 10) in den.UPDATE["versions"]["claude"], "the page has the day and the versions", den.UPDATE)
base = {h: runs(h) for h in ALL}
release("vibe", up(base["vibe"], 1), "words")
den.run_update()
ok(den.OC_SEARCH["stop"] is False and den.UPDATE["failed"] is None and list(den.UPDATE["held"]) == ["vibe"] and den.UPDATE["held"]["vibe"]["version"] == up(base["vibe"], 1), "a held version is told to the page as held, not as a failed update", den.UPDATE)
line = next(x for x in den.report().splitlines() if x.startswith("held"))
ok(f"vibe {up(base['vibe'], 1)}" in line and "the first run" in line, "and the helper's report says which, and why: " + line)
SEEN.unlink(missing_ok=True)
den.run_update()
ok(not seen(), "the daily look does not try it again")
(maker / f"vibe-{up(base['vibe'], 1)}").write_text("good")   # it lay at something else, say a computer that was too busy
den.run_update(True)
ok(runs("vibe") == up(base["vibe"], 1) and den.UPDATE["held"] == {}, "the button on the page does", den.UPDATE)
r = den.run_harness("vibe", "x", scratch, model="")
ok(r["ok"] is False and runs("vibe") == up(base["vibe"], 1) and programs.state()["held"] == {}, "a run that fails later, as when a service refuses, changes no version")
with open(programs.WORK.with_name("den-programs.lock"), "w") as f:
    programs.fcntl.flock(f, programs.fcntl.LOCK_EX)
    last, den.UPDATE["last"] = den.UPDATE["last"], None
    den.run_update()
    ok(den.UPDATE["last"] is None and den.UPDATE["failed"] is None and not den.UPDATE["looking"], "while the first start still installs, a look waits and is no failure")
print(f"\nchecks: problems: {len(bad)}")
sys.exit(1 if bad else 0)
