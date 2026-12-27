# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try the free-limit logic of den.py with a pretend OpenCode: the next free model, the wait, going on by itself; which
model a conversation asks and that it goes on there; that a refused model is not asked before its time; the order by
measured speed (ticket 13).
usage: python3 tests/check_limit.py <apps/den folder> <empty scratch folder>
"""
import json, os, subprocess, sys, time
from pathlib import Path

app, scratch = Path(sys.argv[1]), Path(sys.argv[2])
os.environ.update(DEN_CONF=str(scratch / "conf"), DEN_BEASTS=str(scratch / "beasts"), DEN_APP=str(app))
os.environ["PATH"] = str(app / "bin") + ":" + os.environ["PATH"]
for k in ("DEN_OPENCODE_MODEL", "DEN_CLAUDE_MODEL", "DEN_VIBE_MODEL"):
    os.environ.pop(k, None)
sys.path.insert(0, str(app / "server"))
import den  # noqa: E402

bad = []


def ok(cond, what):
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        bad.append(what)


den.opencode_models = lambda refresh=True: ["opencode/big-pickle", "opencode/deepseek-v4.1-flash-free", "opencode/flint-v1.1-free",
                                            "opencode/hy4-flash-free", "opencode/mimo-v2.6-flash-free", "opencode/nemotron-3.5-lightning-free"]
ok(den.free_candidates() == ["opencode/deepseek-v4.1-flash-free", "opencode/mimo-v2.6-flash-free", "opencode/hy4-flash-free",
                             "opencode/flint-v1.1-free", "opencode/nemotron-3.5-lightning-free"],
   "every free model, the tested ones first, those that do something with what is written last: " + ", ".join(den.free_candidates()))
ok((den.free_data("opencode/flint-v1.1-free"), den.free_data("opencode/nemotron-3.5-lightning-free"),
    den.free_data("opencode/deepseek-v4.1-flash-free")) == ("learns", "trial", ""),
   "the box knows what a free model does with what is written")
(scratch / "beasts").mkdir(parents=True, exist_ok=True)
subprocess.run(["den-spawn", "helper", "opencode", "Helps."], check=True, capture_output=True, env=dict(os.environ))
d = scratch / "beasts" / "helper"
mid = den.post_message(d, "Hallo")

refuse = {"opencode/deepseek-v4.1-flash-free": 3700}   # model -> the wait it names
calls, sessions = [], []   # the model each run asked, and the conversation it was told to continue (None: a fresh start)
early = []                 # a free model that was asked while the box held it as refused: must stay empty


def fake(harness, prompt, cwd, agent="test", session=None, extra_env=None, booked=0.0, model=None, on_step=None, done=None, pictures=()):
    if model is None:
        model = den.opencode_model(False) if harness == "opencode" else den.chosen_model(harness)
    calls.append(model)
    sessions.append(session)
    if not den.chosen_model("opencode") and model in den.free_blocked():
        early.append(model)
    if model in refuse:
        return {"ok": False, "text": "Free usage limit reached.", "usd": 0.0, "secs": 1, "run": "x", "session_id": None,
                "context_tokens": None, "window": None, "model": model,
                "problem": {"kind": "limit", "message": "Free usage limit reached.", "wait_secs": refuse[model], "free": True}}
    (Path(cwd) / "talk" / "outbox" / f"{den.open_messages(Path(cwd))[0]}").write_text(f"answer from {model}\n")
    return {"ok": True, "text": "done", "usd": 0.0, "secs": 2, "run": "y", "session_id": "s1", "context_tokens": 100,
            "window": 200000, "model": model, "problem": None}


den.run_harness = fake

# 1. DeepSeek refuses: the box takes MiMo and the person gets the answer
den.tick("helper", "opencode", d)
ok(calls == ["opencode/deepseek-v4.1-flash-free", "opencode/mimo-v2.6-flash-free"], "a refused model is followed by the next one: " + " -> ".join(calls))
ok((d / "talk" / "outbox" / f"{mid}.md").read_text().startswith("answer from opencode/mimo"), "the answer comes from the next free model")
ok(list(den.free_blocked()) == ["opencode/deepseek-v4.1-flash-free"] and den.free_wait_until() is None, "the refused model is remembered; nobody waits")
ok(den.RUNS["helper"]["last"]["ok"] is True and den.RUNS["helper"]["last"]["model"] == "opencode/mimo-v2.6-flash-free", "the Mate's last run names the model that answered")
left = den.free_blocked()["opencode/deepseek-v4.1-flash-free"] - time.time()
ok(3700 < left < 3800, f"it is not asked again before its time (in {round(left)} s)")
ok(json.loads((scratch / "conf" / "free_blocked.json").read_text()), "the time is kept in a file, so a restart does not ask early")

# 1b. the models that keep nothing refuse: a free model that does something with what is written answers (DEC 56)
refuse.update({"opencode/mimo-v2.6-flash-free": 600, "opencode/hy4-flash-free": 900})
calls.clear()
mid1b = den.post_message(d, "Zwischenfrage")
den.tick("helper", "opencode", d)
ok(calls == ["opencode/mimo-v2.6-flash-free", "opencode/hy4-flash-free", "opencode/flint-v1.1-free"],
   "no free model is left out: " + " -> ".join(calls))
ok((d / "talk" / "outbox" / f"{mid1b}.md").read_text().startswith("answer from opencode/flint")
   and den.RUNS["helper"]["last"]["model"] == "opencode/flint-v1.1-free", "it answers, and the Mate's last run names it")
ok(sessions[-3:] == ["s1", "s1", "s1"] and den.RUNS["helper"]["last"]["continued"] is True and den.load_session("helper")["model"] == "opencode/flint-v1.1-free",
   "each next model is asked with the same conversation: a change of the free model does not start it anew (ticket 13)")

# 2. every free model refuses: the message stays open, the Mate waits, the loop does not start it
refuse.update({"opencode/flint-v1.1-free": 1200, "opencode/nemotron-3.5-lightning-free": 1500})
calls.clear()
mid2 = den.post_message(d, "Noch eine Frage")
den.tick("helper", "opencode", d)
ok(calls == ["opencode/flint-v1.1-free", "opencode/nemotron-3.5-lightning-free"], "it tries the ones left, each once: " + " -> ".join(calls))
ok(den.open_messages(d) == [f"{mid2}.md"], "the message stays open: no failure is written as an answer")
w = den.free_wait_until()
ok(w is not None and 600 < w - time.time() < 700, f"the wait ends when the first model is due (in {round(w - time.time())} s)")
a = next(x for x in den.agents() if x["name"] == "helper")
ok(a["waits_free"] is True and a["open"] == 1 and den.RUNS["helper"]["last"]["ok"] is None and a["state"] == "wait",
   "the Mate is shown as waiting, not as failed")
calls.clear()
den.tick("helper", "opencode", d) if not a["waits_free"] else None
ok(calls == [], "while it waits, no run is started")
for _ in range(20):   # twenty looks of the loop, and a run that is started all the same
    for x in den.agents():
        if x["state"] == "work" and not x["busy"]:
            den.tick(x["name"], x["harness"], d)
den.tick("helper", "opencode", d)
ok(calls == [] and den.open_messages(d) == [f"{mid2}.md"] and den.RUNS["helper"]["last"]["ok"] is None and (den.load_session("helper") or {}).get("id") == "s1",
   "no refused model is asked again before its time, however often the loop looks; the Mate keeps its conversation for afterwards (ticket 13)")

# 2b. the box was just started and has not read the list of models yet: what was refused still is
listed = den.opencode_models
den.opencode_models = lambda refresh=True: []
ok(den.free_wait_until() is not None and next(x for x in den.agents() if x["name"] == "helper")["waits_free"] is True,
   "right after a start, before the list of models is read, the Mate still waits")
den.opencode_models = listed

# 3. the first wait is over: it goes on by itself with that model
den._FREE["blocked"]["opencode/mimo-v2.6-flash-free"] = time.time() - 1
refuse.pop("opencode/mimo-v2.6-flash-free")
a = next(x for x in den.agents() if x["name"] == "helper")
ok(a["waits_free"] is False and a["state"] == "work", "when the first model is due the Mate no longer waits: the next look of the loop starts it")
den.tick("helper", "opencode", d)
ok(den.open_messages(d) == [] and (d / "talk" / "outbox" / f"{mid2}.md").read_text().startswith("answer from opencode/mimo"), "and the open message is answered")
ok(sessions[-1] == "s1" and den.RUNS["helper"]["last"]["continued"] is True, "after the wait the conversation goes on where it was (before ticket 13 it started anew)")


# 3b. which free model a run asks (ticket 13): a conversation stays on its model while that answers and no model of a
# better kind can be asked; a refused model is never asked before its time
D, M, H, F, N = den.free_candidates()
den._FREE["blocked"].clear()
ok((den.free_model(), den.free_model(held=M), den.free_model(held=H), den.free_model(held=F)) == (D, M, D, D),
   "with every model free: a new conversation asks the first; one held on the second tested model stays there; one held on a model of a lesser kind goes back to the first")
den.block_free(D, 600)
den.block_free(M, 600)
ok((den.free_model(), den.free_model(held=F), den.free_model(held=D)) == (H, H, H), "the tested ones refused: the next kind is asked, also by a conversation held further down")
den.block_free(H, 600)
ok((den.free_model(held=F), den.free_model(held=N), den.free_model(held=D), den.free_model()) == (F, N, F, F),
   "only models that do something with what is written are left: a conversation stays on the one that holds it, no speed and no order moves it")
den.block_free(F, 600)
den.block_free(N, 600)
ok(den.free_model() is None and den.free_model(held=F) is None and den.opencode_model(False) == D, "all refused: a run has no model to ask (the page still names the first one as the model in use)")
den._FREE["blocked"].clear()
# a conversation goes on with the next model only if it fits there: the limit is half of that model's window
born = den.beast_conf(d).get("born") or ""
win = {H: 1048576, D: 200000}
keep = den.model_window
den.model_window = lambda m, fetch=True: win.get(m)
refused = dict(refuse)
refuse.clear()
for tokens, want in ((150000, None), (50000, "s7")):
    den.write_file(den.session_file("helper"), json.dumps({"id": "s7", "harness": "opencode", "context_tokens": tokens, "window": 1048576, "model": H, "born": born, "runs": 3}))
    den.post_message(d, f"Frage bei {tokens} Tokens")
    calls.clear()
    sessions.clear()
    den.tick("helper", "opencode", d)
    ok(calls == [D] and sessions == [want], f"a conversation of {tokens:,} tokens held on a model with a large window, now asked of one with 200,000: "
       + ("it starts fresh there (its limit is 100,000)" if want is None else "it goes on there"))
den.model_window = keep
ok(not early, "in the whole check no free model was asked while the box held it as refused" + (": " + ", ".join(early) if early else ""))

# 3c. the order by measured speed (ticket 13): inside each kind, the model with the shorter median time to the answer is
# asked first once three runs of each are known; no speed is written into the box
den._SPEED["data"] = {}
(scratch / "conf" / "speeds.json").unlink(missing_ok=True)
order = lambda: den.free_candidates()
ok(order() == [D, M, H, F, N] and den.speed_of(D) is None, "nothing measured: today's order")
for x in (30, 28, 34):
    den.note_speed(D, x)
for x in (10, 12):
    den.note_speed(M, x)
ok(order() == [D, M, H, F, N] and den.speed_of(D) == 30 and den.speed_of(M) is None, "three runs of the first and two of the second: still today's order, two runs say nothing")
den.note_speed(M, 11)
ok(order() == [M, D, H, F, N] and den.speed_of(M) == 11, "three runs of each: the faster of the two tested models is asked first (11 s against 30 s)")
for x in (3, 4, 5):
    den.note_speed(H, x)
    den.note_speed(N, x)
ok(order() == [M, D, H, F, N], "a model of another kind does not move up, however fast: the kinds keep their order, and a model not yet measured keeps its place")
for x in (60, 70, 80, 90):
    den.note_speed(F, x)
ok(order() == [M, D, H, N, F] and den.speed_of(F) == 75, "among the models that do something with what is written the faster one comes first too (median of four runs: 75 s)")
ok((den.slower(D), den.slower(M), den.slower(H), den.slower(F), den.slower("opencode/unknown-free")) == (30, None, None, 75, None),
   "a model is called slower only when the box has measured it and the model it asks first, and it took a quarter longer: " + json.dumps({m.split("/")[1]: den.slower(m) for m in order()}))
for x in range(1, 13):
    den.note_speed(M, 100 + x)
ok(den.speeds()[M] == [103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0, 110.0, 111.0, 112.0] and order()[:2] == [D, M],
   "the last ten runs count: a model that has become slow falls back behind the other")
den._SPEED["data"] = None
ok(den.speeds()[M][-1] == 112.0 and json.loads((scratch / "conf" / "speeds.json").read_text()) == den.speeds() and order()[:2] == [D, M],
   "the times are kept in a file, so a restart knows them")
calls.clear()
den.post_message(d, "Wer ist schneller?")
den.session_file("helper").unlink(missing_ok=True)
den.tick("helper", "opencode", d)
ok(calls == [D] and len(den.speeds()[D]) == 4, "a run asks the model that stands first now, and its own time to the answer is added: " + json.dumps(den.speeds()[D]))
den._SPEED["data"] = {}
(scratch / "conf" / "speeds.json").unlink(missing_ok=True)
den._FREE["blocked"].clear()
refuse.update(refused)

# 4. a model the person chose is never replaced; its failure is said in words
den.save_settings({"opencode_model": "opencode/deepseek-v4.1-flash-free"})
calls.clear()
mid3 = den.post_message(d, "Dritte Frage")
den.tick("helper", "opencode", d)
ok(calls == ["opencode/deepseek-v4.1-flash-free"] and den.free_wait_until() is None, "a model the person chose is not replaced")
ok("freie Modell" in (d / "talk" / "outbox" / f"{mid3}.md").read_text() or "free model" in (d / "talk" / "outbox" / f"{mid3}.md").read_text(), "its refusal is told in a plain sentence")

# 5. settings: a model per service; a strange value is not taken; another model forgets that service's conversations
den.save_settings({"opencode_model": ""})
(scratch / "conf" / "sessions").mkdir(exist_ok=True)
(scratch / "conf" / "sessions" / "a.json").write_text(json.dumps({"harness": "claude", "id": "1"}))
(scratch / "conf" / "sessions" / "b.json").write_text(json.dumps({"harness": "vibe", "id": "2"}))
st = den.save_settings({"claude_model": "sonnet", "vibe_model": "--help"})
ok(st["claude_model"] == "sonnet" and st["vibe_model"] == "", "a model per service is kept; a value that is no model name is not")
ok(not (scratch / "conf" / "sessions" / "a.json").exists() and (scratch / "conf" / "sessions" / "b.json").exists(), "another model starts that service's conversations fresh, the others stay")
ok(den.harness_cmd("claude", scratch, scratch)[-2:] == ["--model", "sonnet"], "Claude Code is started with the chosen model")
den.save_settings({"vibe_model": "mistral-5-0-nano"})
ok("--model" in den.harness_cmd("vibe", scratch, scratch) and "--model" not in den.harness_cmd("vibe", scratch, scratch, session="s"), "Vibe gets the model for a new conversation only")

# 6. a model whose context window is too small is not offered and not used (DEC 64); the smallest is 200,000 (DEC 70)
ok(den.MIN_WINDOW == 200000, "the smallest window a model may have is 200,000 tokens")
win = {"opencode/deepseek-v4.1-flash-free": 200000, "opencode/mimo-v2.6-flash-free": 200000}
keep = den.model_window
den.model_window = lambda m, fetch=True: win.get(m)
ok(den.free_candidates()[:2] == ["opencode/deepseek-v4.1-flash-free", "opencode/mimo-v2.6-flash-free"]
   and not den.too_small("opencode", "opencode/mimo-v2.6-flash-free"),
   "the two tested free models hold exactly 200,000 tokens and stay")
den.model_window = keep
win = {"opencode/deepseek-v4.1-flash-free": 131072, "opencode/mimo-v2.6-flash-free": 199999,
       "opencode/hy4-flash-free": 1048576, "opencode/flint-v1.1-free": 262144}
keep = den.model_window
den.model_window = lambda m, fetch=True: win.get(m)
den.save_settings({"opencode_model": ""})
ok(den.free_candidates() == ["opencode/hy4-flash-free", "opencode/flint-v1.1-free", "opencode/nemotron-3.5-lightning-free"],
   "free models under 200,000 tokens are left out, one whose window is unknown stays: " + ", ".join(den.free_candidates()))
den.save_settings({"opencode_model": "opencode/mimo-v2.6-flash-free"})
ok(den.chosen_model("opencode") == "opencode/mimo-v2.6-flash-free" and den.opencode_model(False) == "opencode/mimo-v2.6-flash-free"
   and den.too_small("opencode", den.chosen_model("opencode")),
   "a model the person chose is never replaced, also when it is under the minimum; the box knows it is small")
den.save_settings({"opencode_model": ""})
den.model_window = keep

# 7. starting fresh: 200,000 by default, up to 500,000, never above half the model's window (DEC 63)
fresh = scratch / "fresh"
fresh.mkdir(exist_ok=True)
conf, den.CONF = den.CONF, fresh
ok(den.settings()["refresh_tokens"] == 200000, "a new box starts fresh after 200,000 tokens")
ok(den.save_settings({"refresh_tokens": 900000})["refresh_tokens"] == 500000, "the setting reaches 500,000 and no further")
ok((den.refresh_limit(262144), den.refresh_limit(1000000), den.refresh_limit(None)) == (131072, 500000, 500000),
   "half the model's window stays the ceiling")
den.CONF = conf

# 8. Claude's models come from Claude Code's own answer, not from a list in the box (DEC 65)
answer = {"type": "control_response", "response": {"subtype": "success", "request_id": "den-models", "response": {"models": [
    {"value": "default", "displayName": "Default (recommended)"}, {"value": "opus", "displayName": "Opus 5.6"},
    {"value": "claude-fable-5-2", "displayName": "Fable 5.2"}, {"value": "haiku", "displayName": "Haiku 5.5"},
    {"value": "claude-opus-4-6", "displayName": "Opus 4.6", "overflow": True}, {"value": "--help", "displayName": "x"}]}}}
asked = []


class Done:
    stdout, stderr, returncode = "not json\n" + json.dumps(answer) + "\n", "", 0


run = den.subprocess.run
den.subprocess.run = lambda cmd, **kw: asked.append((cmd, kw.get("input"))) or Done()
den._CL_MODELS.update(at=0.0, list=[])
got = den.claude_models()
den.subprocess.run = run
ok([m["value"] for m in got] == ["opus", "claude-fable-5-2", "haiku"] and got[1]["name"] == "Fable 5.2",
   "Claude's list is what Claude Code answers, without its default, its older models and anything that is no model name")
ok(len(asked) == 1 and asked[0][0][:2] == ["claude", "-p"] and '"initialize"' in asked[0][1] and "user" not in asked[0][1],
   "it is asked once, by opening a session without a prompt")
den.seen_models({"claude_windows": {"claude-haiku-4-5": 128000}})
den._CL_MODELS["list"] = got + [{"value": "claude-haiku-4-5", "name": "Haiku 4.5"}]
ok("claude-haiku-4-5" not in [m["value"] for m in den.claude_models(False)], "a Claude model whose run reported a window that is too small is no longer offered")
den._CL_MODELS.update(at=0.0, list=[])
# 9. OpenCode lists a free model it does not have (the first list of a fresh box, 2026-12-25): the box asks the next
# one and reads the list again, and the person gets an answer and no failure
spec = {"missing": "opencode/subq-savant-1.4-free", "there": "opencode/flint-v1.1-free"}
import importlib.util  # noqa: E402
fresh = importlib.util.spec_from_file_location("den_fresh", app / "server" / "den.py")
os.environ["DEN_CONF"] = str(scratch / "conf9")
(scratch / "conf9").mkdir(exist_ok=True)
box = importlib.util.module_from_spec(fresh)
fresh.loader.exec_module(box)
lists, reads = [[spec["missing"], spec["there"]], [spec["there"]]], []


class Listed:
    stderr, returncode = "", 0

    def __init__(self, out):
        self.stdout = out


def listing(cmd, **kw):
    if cmd[:2] == ["opencode", "models"]:
        reads.append(1)
        return Listed("\n".join(lists[min(len(reads), 2) - 1]) + "\n")
    return subprocess_run(cmd, **kw)


subprocess_run = subprocess.run
asked9 = []


def program(cmd, cwd, env, timeout, on_line=None, task=""):
    m = cmd[cmd.index("-m") + 1]
    asked9.append(m)
    if m == spec["missing"]:
        return json.dumps({"type": "error", "sessionID": "s9", "error": {"type": "provider.no-route", "message": "Model unavailable: " + m}}) + "\n", "", 0
    for x in box.open_messages(Path(cwd)):
        (Path(cwd) / "talk" / "outbox" / x).write_text("answer from " + m + "\n")
    return json.dumps({"type": "text", "sessionID": "s9", "part": {"text": "done"}}) + "\n", "", 0


box.subprocess.run = listing
box.run_program = program
d9 = scratch / "beasts" / "helper"
mid9 = box.post_message(d9, "Hallo zum neunten")
box.tick("helper", "opencode", d9)
box.subprocess.run = subprocess_run
said9 = (d9 / "talk" / "outbox" / f"{mid9}.md").read_text() if (d9 / "talk" / "outbox" / f"{mid9}.md").exists() else "no answer"
ok(asked9 == [spec["missing"], spec["there"]], "a free model that is listed and not there is followed by the next one: " + " -> ".join(asked9))
ok(said9 == "answer from " + spec["there"] + "\n" and box.RUNS["helper"]["last"]["ok"] is True, "the person gets the answer and reads of no failure: " + said9.strip()[:80])
ok(len(reads) == 2 and box.opencode_models(False) == [spec["there"]] and spec["missing"] in box.free_blocked(), "the list is read again at once, and the missing model is not asked again for a while")
print("\nproblems:", len(bad))
sys.exit(1 if bad else 0)
