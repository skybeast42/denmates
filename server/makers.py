#!/usr/bin/env python3
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Grok (xAI's program `grok`) and Antigravity (Google's program `agy`): how the box starts a run, what the run is given to sign in
with, and how its output is read (ticket 10). Standard library only. server/den.py asks for each of these where it knows the other
programs by itself. Nothing here starts a program or writes a file.

Both run unchanged, by the ways their makers name for runs without a person, and each signs in with its own sign-in only.
What stands here of their output is from their makers' documentation and from runs against a pretend service (server/trial.py),
grok 1.0.116 and agy 1.6.4: docs.grok.com/build/cli/headless-scripting, antigravity.google/docs/cli/headless.
"""
import datetime, json, re, time
from pathlib import Path

NAME = {"grok": "Grok", "antigravity": "Google"}   # whose allowance and whose sign-in it is, as the person knows it
LIMIT = 1 << 20                                    # bytes of a sign-in file that are read


# ---------- a run ----------

def command(h, session=None, model=""):
    """One run without a person. The task comes on standard input (task), so it stands in no command line. Grok reads a folder's AGENTS.md
    and skills only when it is told to trust that folder; it says nothing when it leaves them out (its guide, 12-project-rules.md)."""
    if h == "grok":
        return ["grok", "-p", "--output-format", "streaming-json", "--always-approve", "--trust", "--no-plan"] + (["-m", model] if model else []) + (["-r", session] if session else [])
    return ["agy", "--input-format", "stream-json", "--output-format", "stream-json", "--disable-slash-commands", "--dangerously-skip-permissions"] \
        + (["--model", model] if model else []) + (["--conversation", session] if session else [])


def task(h, text):
    """The task as the program takes it: Antigravity reads one message in each line, as JSON."""
    return json.dumps({"event": "user", "message": {"content": text}}) + "\n" if h == "antigravity" else text


def no_web(h, app):
    """What a run gets besides, whose Mate has no internet: no search and no page. Its maker's service itself would do the search, so the
    gate (server/den.py) cannot hold it back. Antigravity has no switch for that but a hook, and reads hooks from each folder it is given."""
    return ["--disable-web-search"] if h == "grok" else ["--add-dir", f"{app}/image/antigravity-no-web"]


# Neither changes its version by itself (server/programs.py does). A run's sign-in ends with the run (sign_in): Grok would try to renew it
# five minutes before, and cannot.
STILL = {"GROK_DISABLE_AUTOUPDATER": "1", "AGY_CLI_DISABLE_AUTO_UPDATE": "true"}
RUN_ENV = {"grok": {"GROK_AUTH_EARLY_INVALIDATION_SECS": "0"}, "antigravity": {}}


# ---------- the sign-in ----------

FILES = {"grok": (".grok/auth.json",),
         # which of the two sign-ins of Google's program is the one in use, the third file says by being there
         "antigravity": tuple(f".gemini/antigravity-cli/antigravity-oauth-token{x}" for x in ("", "-unified", "-unified-session"))}


def renewal(h, secs):
    """What has the program renew the box's sign-in without asking a model: (its command line, more for its environment). Both ask for
    their list of models. xAI's then renews a sign-in that ends within so many seconds; Google's one that ends within five minutes or
    has run out, and no other (seen with a real one, agy 1.6.4; `agy login --status` says "signed in" and renews nothing). It lasts one
    hour: so that a run gets a whole one, the box says in the file that it has run out (run_out) before it asks."""
    return (["grok", "models"], {"GROK_AUTH_EARLY_INVALIDATION_SECS": str(int(secs))}) if h == "grok" else (["agy", "models"], {})


def seconds(when):
    """A time as these files write it, in seconds since 1970; None when it is none."""
    m = re.fullmatch(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.\d+)?(Z|[+-]\d\d:\d\d)?", str(when or ""))
    return datetime.datetime.fromisoformat(m[1] + (m[2] or "Z").replace("Z", "+00:00")).timestamp() if m else None


# who the account belongs to: neither program needs it for a run, and the Mates of others would read it there
WHO = ("email", "first_name", "last_name", "profile_image_asset_id", "id_token_email")


def without(v, ends):
    """The same without anything that renews it and without its owner's name, at any depth; the times at which it ends are laid into `ends`."""
    if isinstance(v, list):
        return [without(x, ends) for x in v]
    if not isinstance(v, dict):
        return v
    ends += [t for k in ("expiry", "expires_at") if (t := seconds(v.get(k)))]
    return {k: without(x, ends) for k, x in v.items() if "refresh" not in k.lower() and k not in WHO}


def run_out(text):
    """A sign-in file of Google's program that says it has run out; all else in it stays, what renews it too."""
    past = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 60))
    move = lambda v: [move(x) for x in v] if isinstance(v, list) else {k: past if k in ("expiry", "expires_at") and seconds(x) else move(x) for k, x in v.items()} if isinstance(v, dict) else v
    return json.dumps(move(json.loads(text)))


def signed_in(h, home):
    """Is there a sign-in of the box? Only looked for, not tried."""
    return any(p.is_file() and p.stat().st_size > 2 for p in (Path(home) / f for f in FILES[h]))     # "{}" is none


def sign_in(h, home):
    """The box's sign-in as a run gets it: (environment, files for the run's home, when it ends). Never what renews it: a file that
    is not understood is not handed over."""
    files, ends = {}, []
    for f in FILES[h]:
        try:
            with open(Path(home) / f, encoding="utf-8") as x:
                text = x.read(LIMIT)
        except FileNotFoundError:
            continue
        files[f] = "" if f.endswith("-session") else json.dumps(without(json.loads(text or "{}"), ends))     # that one only has to be there
    if not any(len(x) > 2 for x in files.values()):
        raise FileNotFoundError(FILES[h][0])
    if not ends:
        raise ValueError("it does not say when it ends")
    return dict(RUN_ENV[h]), files, min(ends)


# ---------- what a run says ----------

USED = {"grok": re.compile(r"out of credits|(usage|weekly|spending|credit)[ -](limit|balance)|usage balance", re.I),
        "antigravity": re.compile(r"quota (limit )?(reached|exhausted|exceeded)|(exceeded|exhausted) your [\w ]{0,30}(quota|capacity)|out of (AI )?credits", re.I)}
SIGNED_OUT = {"grok": re.compile(r"not signed in|not authenticated|sign-in (has )?(expired|ended)|status 401|unauthorized", re.I),
              "antigravity": re.compile(r"authentication (required|failed)|not signed in|(expired|revoked)[\w ]{0,20}(credential|token)|unauthenticated", re.I)}


def events(out):
    for line in (out or "").splitlines():
        if line.lstrip().startswith("{"):
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if isinstance(ev, dict):
                yield ev


def tools(h, ev):
    """The tools one line of the output tells of: [(name, what it was given)]. Each is told once."""
    if h == "grok":
        return [(ev.get("toolName"), ev.get("rawInput"))] if ev.get("type") == "tool_call" else []
    step = ev.get("step_update") if ev.get("event") == "step_update" else None
    if not isinstance(step, dict) or step.get("step_type") != "tool" or step.get("state") == "ACTIVE":
        return []
    return [(step.get("tool_name"), (step.get("tool_info") or {}).get("parameters"))]


def total(use, keys):
    return sum(int(use.get(k) or 0) for k in keys)


def read(h, out):
    """What came of a run: ok, text, sid (the conversation), ctx (how many tokens it holds now), usd (0: it names no cost), model, error."""
    r = {"ok": False, "text": "", "sid": None, "ctx": None, "usd": 0.0, "model": "", "error": ""}
    if h == "grok":
        parts, asked = [""], ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens")
        for ev in events(out):
            kind, use = ev.get("type"), ev.get("usage") if isinstance(ev.get("usage"), dict) else {}
            if kind == "text":
                parts[-1] += str(ev.get("data") or "")
            elif kind == "tool_call" and parts[-1].strip():
                parts.append("")             # what was said before a tool is not the answer
            elif kind == "usage":
                r["ctx"] = total(use, asked) or r["ctx"]      # one call of the model: it had the whole conversation
            elif kind == "error":
                r.update(ok=False, error=str(ev.get("message") or "")[:400], sid=ev.get("sessionId") or r["sid"])
            elif kind == "end":
                r.update(ok=ev.get("stopReason") in ("end_turn", "max_tokens", "refusal") and not ev.get("error"), sid=ev.get("sessionId"),
                         usd=float(ev.get("total_cost_usd") or 0), model=", ".join(ev.get("modelUsage") or {}), error=str(ev.get("error") or "")[:400])
                r["ctx"] = r["ctx"] or int(use.get("total_tokens") or 0) // max(int(ev.get("num_turns") or 1), 1) or None
        r["text"] = next((p for p in reversed(parts) if p.strip()), "")
        return r
    for ev in events(out):
        step, end = ev.get("step_update"), ev.get("result")
        if ev.get("event") == "init":
            r["model"] = str((ev.get("init") or {}).get("model") or "")
        elif ev.get("event") == "step_update" and isinstance(step, dict) and step.get("step_type") == "agent_response" and isinstance(step.get("usage"), dict):
            # what was read again from its store counts beside the input here. The figures at the run's end are those of the whole conversation
            r["ctx"] = total(step["usage"], ("input_tokens", "cache_read_tokens", "output_tokens")) or r["ctx"]
        elif ev.get("event") == "result" and isinstance(end, dict):
            r.update(ok=end.get("status") == "SUCCESS", text=str(end.get("response") or ""), sid=end.get("conversation_id") or None, error=str(end.get("error") or "")[:400])
    return r


def until(text):
    """When an allowance goes on, in seconds since 1970, if the words name it: "resets in 2h 5m", "resets at 2026-12-28T04:00:00Z"."""
    m = re.search(r"re(?:set|fresh)\w* (?:at|on) (\d{4}-\d\d-\d\dT[\d:.]+(?:Z|[+-]\d\d:\d\d))", text or "", re.I)
    if m:
        return seconds(m[1])
    m = re.search(r"re(?:set|fresh)\w* (?:in|after) ((?:\d+ ?(?:d|h|m|s)[a-z]* ?)+)", text or "", re.I)
    if m:
        return time.time() + sum(int(n) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[u.lower()] for n, u in re.findall(r"(\d+) ?([dhms])", m[1], re.I))
    return None


# ---------- its models ----------

LIST = {"grok": ["grok", "models"], "antigravity": ["agy", "models"]}


def models(h, said):
    """The models the program lists for who is signed in: ([{"value": what a run asks for, "name": as its maker calls it}], the one it takes by itself)."""
    if h == "grok":
        rows = re.findall(r"^\s*([*-]) (\S+)", said, re.M)
        return [{"value": m, "name": m} for _, m in rows], next((m for star, m in rows if star == "*"), "")
    rows = re.findall(r"^([a-z][\w.-]*\d[\w.-]*|[a-z][\w.]*(?:-[\w.]+)+)(?:\t+| {2,})(\S.*?)\s*$", said, re.M)
    return [{"value": m, "name": n} for m, n in rows], ""


def window(h, model, known):
    """How much a model holds, in tokens. `known`: asks the public list models.dev. Google's own page says of its program: up to
    512,000, whatever the model holds elsewhere (antigravity.google/docs/models, 2026-12-27)."""
    if h == "grok":
        return known("xai/" + model) if model else None
    return 512_000 if (model or "").startswith("gemini") else None
