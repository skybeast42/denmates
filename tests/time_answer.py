#!/usr/bin/env python3
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""time_answer.py: how long does a Mate take to answer a simple message? Real runs, through the box's own code
(den.tick: the same prompt, the same call, the same reading of the result), without a port.

    python3 tests/time_answer.py <apps/den folder> <scratch folder> <program>[:<model>] [--say TEXT ...]
                                 [--name concierge] [--lang Deutsch] [--next-model MODEL] [--timeout 300]

    program      opencode, claude or vibe; model as that program calls it, empty for the box's own choice
    --say TEXT   a message to send (default: hallo). Given more than once, each is sent after the answer to the
                 one before: the first run starts fresh, the later ones continue the conversation.
    --next-model the model for the second and later messages: does the program continue a conversation on
                 another model? (the box's choice of model is set through DEN_<PROGRAM>_MODEL, as the bench does)
    --timeout    seconds after which the box stops a run (default 300; a box waits 1800). OpenCode 1.x does not
                 end by itself when a free model is at its limit: it waits and prints nothing.

Every run costs: a free model's allowance or a subscription's. It makes one Mate with bin/den-spawn in the scratch
folder (DEN_CONF, DEN_BEASTS there), writes the message into its inbox and calls den.tick. A watcher of its own
looks for the answer file every 50 ms, so the figure does not depend on what the server itself notes: the same
script measures a server from before ticket 13 (give that folder as <apps/den folder>) and the one after.
For each message one line: fresh or continued, seconds to the answer file, seconds to the end of the run, the
program's rounds (model calls) before the answer and in all where its output tells, the tokens the conversation
holds, and whether the answer holds a question for the person (the mark of ticket 15, as the box reads it; the
answer's last line is shown as the Mate typed it). The lines are also kept in <scratch folder>/results.jsonl.
"""
import json, os, subprocess, sys, threading, time
from pathlib import Path

args = [a for a in sys.argv[1:]]
if len(args) < 3:
    sys.exit(__doc__)
app, scratch, spec = Path(args[0]).resolve(), Path(args[1]).resolve(), args[2]
says, name, lang, next_model, timeout = [], "concierge", "Deutsch", None, 300
rest = args[3:]
while rest:
    k = rest.pop(0)
    if k == "--say":
        says.append(rest.pop(0))
    elif k == "--name":
        name = rest.pop(0)
    elif k == "--lang":
        lang = rest.pop(0)
    elif k == "--next-model":
        next_model = rest.pop(0)
    elif k == "--timeout":
        timeout = int(rest.pop(0))
    else:
        sys.exit("unknown argument: " + k)
says = says or ["hallo"]
program, _, model = spec.partition(":")
if program not in ("opencode", "claude", "vibe"):
    sys.exit("program must be opencode, claude or vibe")

# The run must see what a box would hand it and nothing of the session this script is started from.
for k in list(os.environ):
    if k.startswith(("CLAUDE_CODE_", "CLAUDECODE", "CLAUDE_EFFORT", "CLAUDE_PID", "DEN_")):
        os.environ.pop(k)
scratch.mkdir(parents=True, exist_ok=True)
os.environ.update(DEN_CONF=str(scratch / "conf"), DEN_BEASTS=str(scratch / "beasts"), DEN_APP=str(app))
os.environ["PATH"] = str(app / "bin") + ":" + os.environ["PATH"]
MODEL_ENV = {"opencode": "DEN_OPENCODE_MODEL", "vibe": "DEN_VIBE_MODEL", "claude": "DEN_CLAUDE_MODEL"}[program]
sys.path.insert(0, str(app / "server"))
import den  # noqa: E402  (the server under test)

den.RUN_TIMEOUT = timeout

(scratch / "beasts").mkdir(parents=True, exist_ok=True)
d = scratch / "beasts" / name
if not d.exists():
    subprocess.run(["den-spawn", name, program, "Helps the family with everyday lists, letters and notes."],
                   check=True, capture_output=True, env=dict(os.environ))
den.save_settings({"language": lang})


def rounds(run, answered_at):
    """The program's model calls in this run, and how many of them ended before the answer file appeared."""
    try:
        out = (den.CONF / "runs" / run / "stdout.txt").read_text(errors="replace")
    except Exception:
        return None, None
    total, before, tools = 0, 0, 0
    for line in out.splitlines():
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if not isinstance(ev, dict):
            continue
        if ev.get("type") == "step_finish":            # OpenCode: one event per model call, stamped in milliseconds
            total += 1
            if answered_at and (ev.get("timestamp") or 0) / 1000 <= answered_at:
                before += 1
        elif ev.get("type") == "tool_use":
            tools += 1
        elif ev.get("type") == "result" or "num_turns" in ev:   # Claude Code: the result names its turns
            return int(ev.get("num_turns") or 0) or None, None
    return (total or None), (before if total and answered_at else None)


def one(text, i):
    use = next_model if (i and next_model is not None) else model
    if use:
        os.environ[MODEL_ENV] = use
    else:
        os.environ.pop(MODEL_ENV, None)
    git = lambda *a: subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True).stdout.strip()
    commits, state = int(git("rev-list", "--count", "HEAD") or 0), (d / "STATE.md").read_text(errors="replace")
    mid = den.post_message(d, text)
    answer, seen, stop = d / "talk" / "outbox" / f"{mid}.md", {}, threading.Event()

    def watch():
        while not stop.is_set():
            if "at" not in seen and answer.exists():
                seen["at"] = time.time()
            time.sleep(0.05)
    threading.Thread(target=watch, daemon=True).start()
    t0 = time.time()
    den.tick(name, program, d)
    t1 = time.time()
    time.sleep(0.12)
    stop.set()
    last = (den.RUNS.get(name) or {}).get("last") or {}
    ses = den.load_session(name) or {}
    # an answer the box itself wrote at the end (the run's last text, or the words for a failed run) is no time to the answer
    by_mate = "at" in seen and seen["at"] <= t1
    total, before = rounds(last.get("run") or "", seen.get("at"))
    row = {"program": program, "asked_model": use or "(the box's choice)", "model": last.get("model") or "", "message": text,
           "start": "continued" if last.get("continued") else "fresh", "ok": last.get("ok"),
           "answer_secs": round(seen["at"] - t0, 1) if by_mate else None,
           "run_secs": round(t1 - t0, 1), "rounds": total, "rounds_before_answer": before,
           "context_tokens": ses.get("context_tokens"), "run": last.get("run"),
           "server_says": {k: last.get(k) for k in ("answer_secs", "answer_wait", "secs") if k in last},
           # the records the run owes: a commit, nothing left uncommitted, STATE.md brought up to date
           "committed": int(git("rev-list", "--count", "HEAD") or 0) > commits, "clean_tree": git("status", "--porcelain") == "",
           "state_updated": (d / "STATE.md").read_text(errors="replace") != state,
           "answer_head": answer.read_text(errors="replace").strip()[:160] if answer.exists() else ""}
    typed = answer.read_text(errors="replace") if answer.exists() else ""
    row["question"] = den.split_answer(typed)[1] if hasattr(den, "split_answer") else None   # a server from before ticket 15 reads no mark
    row["last_line"] = (typed.strip().splitlines() or [""])[-1][:200]
    row["state"] = den.mate_now(d).get("state") if hasattr(den, "mate_now") else None
    with open(scratch / "results.jsonl", "a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{program} {row['model'] or use or '?'} | {row['start']} | ok {row['ok']} | answer after "
          f"{row['answer_secs'] if row['answer_secs'] is not None else 'none by the Mate'} s | run {row['run_secs']} s | rounds "
          f"{row['rounds'] if row['rounds'] is not None else '?'}"
          + (f" ({before} before the answer)" if before is not None else "")
          + f" | tokens {row['context_tokens']} | committed {row['committed']}, clean tree {row['clean_tree']}, STATE.md updated "
          f"{row['state_updated']} | {row['answer_head'][:90]!r}"
          + (f" | state {row['state']}, question {row['question']!r}" if row["question"] else f" | state {row['state']}, no question")
          + f" | last line {row['last_line']!r}", flush=True)
    return row


for i, text in enumerate(says):
    one(text, i)
print(f"kept in {scratch}/results.jsonl; the Mate and the runs' output are in {scratch}")
