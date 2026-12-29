#!/usr/bin/env python3
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""DEN box server: the page, the sign-ins, the agents' loops. Standard library only.

Environment: DEN_APP (code, default the folder above this file), DEN_BEASTS (the agents' folders),
DEN_PORT (default 7300), DEN_BIND (default 127.0.0.1), DEN_PASSWORD (optional basic auth), DEN_HOSTS (more
host names the page answers to, separated by commas), TZ (the person's time zone: the day of the daily limit
turns at its midnight).
"""
import base64, collections, contextlib, datetime, errno, fcntl, fnmatch, hashlib, hmac, http.client, importlib.machinery, importlib.util, itertools, json, os, pty, re
import select, shutil, signal, socket, stat, string, struct, subprocess, sys, termios, threading, time, traceback, unicodedata, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, urljoin, parse_qs, quote, unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inside import Inside   # server/inside.py: the paths below a person's folder, whose Mates lay what they like there
import makers     # server/makers.py: Grok and Antigravity, how a run is started and read there and what it is given to sign in with
import programs   # server/programs.py: which version of each AI program runs, and how another one comes in

APP = Path(os.environ.get("DEN_APP", Path(__file__).resolve().parent.parent))
BEASTS = Path(os.environ.get("DEN_BEASTS", "/den/beasts"))
HOME = Path.home()
CONF = Path(os.environ.get("DEN_CONF", HOME / ".config" / "den"))
PORT = int(os.environ.get("DEN_PORT", "7300"))
BIND = os.environ.get("DEN_BIND", "127.0.0.1")
PASSWORD = os.environ.get("DEN_PASSWORD", "")
RUN_TIMEOUT = int(os.environ.get("DEN_RUN_TIMEOUT", "1800"))
AUTO_UPDATE = os.environ.get("DEN_AUTO_UPDATE", "0") == "1"  # on in the image only
EXTRA_PATH = [str(HOME / ".local/bin"), str(HOME / ".opencode/bin"), str(APP / "bin")]
os.environ["PATH"] = ":".join(EXTRA_PATH + [os.environ.get("PATH", "")])

KEY_NAMES = ["ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "OPENAI_API_KEY", "OPENROUTER_API_KEY", "DEEPSEEK_API_KEY"]
# The plain task, without anything handed over: the Mate finds and reads everything itself, step by step. A Mate's
# run gets its task from tick_prompt() below, which hands over what was measured to help and else gives this one.
TICK_PROMPT = ("Read AGENTS.md, then follow .agents/skills/tick/SKILL.md step by step: answer every open "
               "message in talk/inbox/ by writing talk/outbox/<same file name>, then update STATE.md and commit.")
TEST_PROMPT = "Answer with one word only: ready"


def task_tail(lang=None):
    """What every task is told beside the prompt: today's date (a work folder starts with it), the language, and that an
    answer is no report: at a fresh start a Mate has just read its files, and told the person what stands in them."""
    tail = f" Today is {datetime.date.today().isoformat()}."
    if lang:
        tail += f" The person's language is {lang}: write every answer and every file for the person in {lang}."
    return tail + " Answer what the message asks and no more: do not tell what stands in your files or what you did before, unless it is asked."

HARNESSES = {
    "claude": {"title": "Claude Code", "bin": "claude", "login": ["claude", "auth", "login"],
               "status": ["claude", "auth", "status"],
               "help": "Sign in with your Claude subscription (Pro or Max), or enter an Anthropic API key."},
    "vibe": {"title": "Vibe", "bin": "vibe", "login": ["vibe"],
             "status": None,
             "help": "Sign in with your Mistral account (Le Chat plan), or enter a Mistral API key."},
    "grok": {"title": "Grok", "bin": "grok", "login": ["grok", "login", "--device-auth"], "status": None,
             "help": "Sign in with your Grok subscription (SuperGrok or X Premium)."},
    "antigravity": {"title": "Antigravity", "bin": "agy", "login": ["agy", "login", "--no-browser"], "status": None,
                    "help": "Sign in with your Google account."},
    "opencode": {"title": "OpenCode", "bin": "opencode", "login": ["opencode", "auth", "login", "opencode", "--method", "device"],
                 "status": None,   # its free models need no sign-in, so nothing is said to be missing (signed_in)
                 "help": "Its free models need no sign-in. An OpenCode account opens the paid ones."},
}

LOCK = threading.Lock()
FILES = threading.RLock()  # one lock for the box's small files that are read, changed and written back (settings first)
LOG = collections.deque(maxlen=300)  # the server's last lines, for the helper's report; never the text of a message
ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(\x07|\x1b\\)|\x1b[()][A-Za-z0-9]|\x1b[=>78]")
URL = re.compile(r"https?://[^\s\"'<>\x1b]+")


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def log(*a):
    line = " ".join(str(x) for x in (now().strftime("%H:%M:%S"), *a))
    LOG.append(line)
    print(line, flush=True)


def log_exc(where=""):
    """An error the server caught: the whole trace goes to the container's log; one line (what kind, where) is
    kept with the server's last lines."""
    traceback.print_exc()
    kind, e, tb = sys.exc_info()
    at = traceback.extract_tb(tb)[-1:] if tb else []
    spot = f" ({Path(at[0].filename).name}:{at[0].lineno} {at[0].name})" if at else ""
    LOG.append(f"{now().strftime('%H:%M:%S')} error {where}: {getattr(kind, '__name__', '')}: {str(e)[:200]}{spot}")


def today():
    """The person's day: the date at the box's own clock (TZ), not at UTC."""
    return datetime.datetime.now().astimezone().date()


def write_file(path, text, mode=None):
    """Write a small file whole: into a temporary file in the same folder, then swapped in. A reader gets the
    old file or the new one, never half of one, and a crash in between leaves the old one."""
    if isinstance(path, Inside):
        return path.write_text(text)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    try:
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode or 0o666), "w") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        if mode:
            os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


# ---------- settings, keys, costs ----------

REFRESH_DEFAULT = 200000  # tokens after which a conversation starts fresh; starting a Mate alone takes 14,000 to 20,000 (DEC 63)
REFRESH_MAX = 500000
WEBSEARCH_DEFAULT = True   # web search for Mates on OpenCode, in a box whose person has not chosen: the one place that says so
MIN_WINDOW = 200000       # a model whose context window is known to be smaller is not offered, and the box does not
#                           take one by itself (DEC 64, DEC 70). A model the person chose is never replaced: the page says it is small.


class Unreadable(Exception):
    """The settings file is there and cannot be read. The box then refuses requests: taking it for empty would
    mean "no password" and the first day's settings."""


def settings():
    p = CONF / "settings.json"
    s = {"daily_cap_usd": 5.0, "language": os.environ.get("DEN_LANGUAGE") or None, "opencode_model": "",
         "claude_model": "", "vibe_model": "", "grok_model": "", "antigravity_model": "", "refresh_tokens": REFRESH_DEFAULT, "look": "d", "aloud": False,
         "opencode_websearch": WEBSEARCH_DEFAULT}  # the person's own choice, once made, stands in the file and wins
    try:
        text = p.read_text()
    except FileNotFoundError:
        return s  # a new box
    except Exception as e:
        raise Unreadable(f"settings.json: {type(e).__name__}")
    try:
        kept = json.loads(text)
        if not isinstance(kept, dict):
            raise ValueError
    except Exception:
        raise Unreadable("settings.json: not what the box wrote")
    s.update(kept)
    s["opencode_websearch"], s["aloud"] = s["opencode_websearch"] is True, s["aloud"] is True
    return s


def search_chosen():
    """Has the person chosen web search for Mates on OpenCode themselves, on or off? Then the settings file names
    it. Until then the box's default holds (WEBSEARCH_DEFAULT), also when a later version of the box has another."""
    try:
        return "opencode_websearch" in json.loads((CONF / "settings.json").read_text())
    except Exception:
        return False


def save_settings(new):
    with FILES:  # read, change and write back as one step: two saves at once both arrive
        return _save_settings(new)


def _save_settings(new):
    chosen, s = search_chosen(), settings()
    search = new.get("opencode_websearch") if isinstance(new.get("opencode_websearch"), bool) else None
    if search is not None:  # web search for Mates on OpenCode, switched on or off by the person
        s["opencode_websearch"], chosen = search, True
    if "daily_cap_usd" in new:
        s["daily_cap_usd"] = max(0.0, float(new["daily_cap_usd"]))
    if new.get("language"):
        s["language"] = str(new["language"]).strip()[:40]
    if "refresh_tokens" in new:
        s["refresh_tokens"] = min(max(int(float(new["refresh_tokens"])), 10000), REFRESH_MAX)
    if new.get("look") in ("c", "d"):  # how the page looks; the page offers the choice
        s["look"] = new["look"]
    if isinstance(new.get("aloud"), bool):  # the page reads new answers out; in a family each person's frame says it
        s["aloud"] = new["aloud"]
    for h in HARNESSES:  # one model per service; "" = the service's own choice
        key = h + "_model"
        if key in new:
            model = str(new[key] or "").strip()[:120]
            if model and not re.fullmatch(r"[A-Za-z0-9][\w.:@/#-]*", model):
                continue
            if model != (s.get(key) or ""):  # another model: the conversations on that service start fresh
                for f in (CONF / "sessions").rglob("*.json") if (CONF / "sessions").is_dir() else []:
                    try:
                        if json.loads(f.read_text()).get("harness") != h:
                            continue
                        # the Mate's folder: beside the others, or in the archive while the person has retired it
                        top, mate = lies(f.relative_to(CONF / "sessions").with_suffix("").as_posix())
                        home = next((d for d in (top / mate, AWAY.archive(top) / mate) if (d / "beast.toml").exists()), None) if top else None
                        mine = mate_model(home, h) if home else {}
                        if mine.get("own") and not mine.get("lost"):
                            continue  # a Mate with a model of its own does not follow the service's: its conversation stays
                        f.unlink()
                    except Exception:
                        pass
            s[key] = model
    # a default the person has not turned is not written down: it stays the box's to give
    write_file(CONF / "settings.json", json.dumps(s if chosen else {k: v for k, v in s.items() if k != "opencode_websearch"}, indent=1))
    if search is not None:
        opencode_search(search, running=True)  # OpenCode's own settings file says what the person chose
    return s


def password_set():
    """Has the page a password? In a family each person has a PIN in its place: it opens nothing there and closes nothing."""
    return bool(PASSWORD or settings().get("password_hash")) and not persons()


def password_ok(given):
    if PASSWORD and hmac.compare_digest(given, PASSWORD):
        return True
    st = settings()
    if st.get("password_hash"):
        h = hashlib.pbkdf2_hmac("sha256", given.encode(), bytes.fromhex(st.get("password_salt", "")), 200_000).hex()
        return hmac.compare_digest(h, st["password_hash"])
    return False


def set_password(new):
    """The page's own password (any user name). An empty one switches it off. It is the person's choice, also
    in a tailnet (DEC 39): without one, every device and person of that tailnet can open the page."""
    salt = os.urandom(16)
    made = hashlib.pbkdf2_hmac("sha256", new.encode(), salt, 200_000).hex() if new else ""
    with FILES:
        st = settings()
        if new:
            st["password_salt"] = salt.hex()
            st["password_hash"] = made
        else:
            st.pop("password_salt", None)
            st.pop("password_hash", None)
        write_file(CONF / "settings.json", json.dumps(st, indent=1))


def read_keys():
    keys = {}
    p = CONF / "keys.env"
    if p.exists():
        for line in p.read_text().splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                if k in KEY_NAMES and v:
                    keys[k] = v
    return keys


def write_keys(update):
    with FILES:
        keys = read_keys()
        for k, v in update.items():
            if k in KEY_NAMES:
                v = (v or "").strip()
                if v:
                    keys[k] = v
                else:
                    keys.pop(k, None)
        write_file(CONF / "keys.env", "".join(f"{k}={v}\n" for k, v in keys.items()), 0o600)


def run_env():
    env = dict(os.environ)
    env.update(read_keys())
    env["DEN_BEASTS"] = str(BEASTS)
    env["DEN_APP"] = str(APP)
    env["DEN_CONF"] = str(CONF)  # den-know keeps there what each Mate has of the file all Mates share
    return env


# The daily limit guards money really spent (DEC 69): a run paid through an API key. A subscription and the free
# models are not counted, and the limit never stops a Mate that runs on them.
PROVIDER_KEY = {"anthropic": "ANTHROPIC_API_KEY", "mistral": "MISTRAL_API_KEY", "openai": "OPENAI_API_KEY",
                "openrouter": "OPENROUTER_API_KEY", "deepseek": "DEEPSEEK_API_KEY"}


def opencode_free(model):
    """One of OpenCode's own free models: it costs nothing, whatever key is in the box."""
    m = model or ""
    return m.startswith("opencode/") and (m.endswith("-free") or bool(free_data(m)))


def costs_money(harness, model=None):
    """Is a run on this service paid through an API key? Claude Code: when an Anthropic key is in the box (the
    program then uses the key, not a sign-in). Vibe: when a Mistral key is. OpenCode: when the model is not one
    of its own free ones and the key of the model's provider is in the box; for a provider the box has no key
    name for, or when OpenCode chooses the model itself, when any key is in the box. What runs by an OpenCode account is counted there. `model`: the model the run
    asks (a Mate's own where it has one, mate_model); None: the service's."""
    keys = read_keys()
    if harness == "claude":
        return bool(keys.get("ANTHROPIC_API_KEY"))
    if harness == "vibe":
        return bool(keys.get("MISTRAL_API_KEY"))
    if harness == "opencode":
        model = opencode_model(False) if model is None else model
        if opencode_free(model) or (model or "").startswith(("opencode/", "opencode-go/")):
            return False
        key = PROVIDER_KEY.get(model.split("/", 1)[0]) if "/" in (model or "") else None
        return bool(keys.get(key)) if key else any(keys.get(k) for k in KEY_NAMES)
    return False


def add_cost(agent, harness, usd, secs, ok, paid=False):
    """One row per run. `usd` counts toward the daily limit: money spent through an API key. What a program
    names for a run on a subscription or a free model is no money spent: it is kept as `uncounted_usd`."""
    CONF.mkdir(parents=True, exist_ok=True)
    row = {"ts": now().isoformat(timespec="seconds"), "agent": agent, "harness": harness,
           "usd": usd if paid else 0.0, "secs": round(secs), "ok": ok, "paid": bool(paid)}
    if usd and not paid:
        row["uncounted_usd"] = usd
    with LOCK, open(CONF / "costs.jsonl", "a") as f:
        f.write(json.dumps(row) + "\n")


def costs():
    """Today's money, by the person's own day. Only rows marked as paid count: a row written before the box
    told the two apart could be a subscription's estimate."""
    day = today()
    total, free, per = 0.0, 0.0, {}
    p = CONF / "costs.jsonl"
    if p.exists():
        for line in p.read_text().splitlines():
            try:
                r = json.loads(line)
                if datetime.datetime.fromisoformat(r["ts"]).astimezone().date() != day:
                    continue
            except Exception:
                continue
            free += float(r.get("uncounted_usd") or 0)
            if r.get("paid") is True:
                u = float(r.get("usd") or 0)
                total += u
                per[r["agent"]] = per.get(r["agent"], 0.0) + u
    return {"today_usd": round(total, 4), "per_agent": {k: round(v, 4) for k, v in per.items() if v},
            "cap_usd": settings()["daily_cap_usd"], "uncounted_usd": round(free, 4)}


def over_cap():
    c = costs()
    return c["cap_usd"] > 0 and c["today_usd"] >= c["cap_usd"]


# ---------- harness runs ----------

def chosen_model(harness):
    """The model set for a service: the person's choice on the page (the bench sets it through the environment).
    "" = the service's own choice."""
    return os.environ.get(f"DEN_{harness.upper()}_MODEL") or settings().get(harness + "_model") or ""


# A model for each Mate (DEC 81): the service's model is the default, and a Mate may have its own, kept in its
# beast.toml (key `model`) and set on its card. A Mate without one follows its service as before, OpenCode's free
# models and their order included.
MODEL_NAME = r"[A-Za-z0-9][\w.:@/#\[\]-]*"


def listed(harness):
    """Every model a service lists for the account in use, the small ones included. [] while the box does not
    know the list (just started, not signed in): nothing can then be said to be missing from it."""
    if harness == "opencode":
        return list(opencode_models(False))
    if harness == "claude":
        return [m["value"] for m in _CL_MODELS["list"]]
    if harness == "vibe":
        return vibe_models(small=True)
    return [m["value"] for m in service_models(harness)]


def mate_model(d, harness, conf=None):
    """Which model a run of this Mate asks for. Returns dict(model, own, lost, small):
      own    the Mate's own model as it is set ("" when it follows its service)
      lost   True when the service no longer lists that model: the run then asks the service's model, and the
             Mate's choice is kept in case the model comes back
      small  True when its own model is known to hold less than the box's minimum (MIN_WINDOW): as with a
             service's model, what the person chose is kept and the page says that it is small
      model  what the run asks for: its own, else the service's ("" = the service's own choice; for OpenCode the
             free models in the box's order). A model set through the environment (the bench) comes first."""
    own = str((beast_conf(d) if conf is None else conf).get("model") or "")
    if not re.fullmatch(MODEL_NAME, own):
        own = ""
    known = listed(harness) if own else []
    lost = bool(own and known and own not in known)
    fixed = os.environ.get(f"DEN_{harness.upper()}_MODEL") or ""
    return {"own": own, "lost": lost, "small": bool(own and not lost and too_small(harness, own)),
            "model": fixed or (own if own and not lost else settings().get(harness + "_model") or "")}


def harness_cmd(harness, rundir, cwd, session=None, model=None, pictures=()):
    """One headless run. With `session`, the harness continues that conversation instead of starting a new one.
    `model`: the model to ask ("" = the program's own choice; None: the model set for the service).
    The task is not in the command line, which every user of the box can read: each of the programs takes it
    from its standard input when none is named here (run_program hands it over).
    `pictures`: those that came with the messages, by their paths in the Mate's folder. The task names them, and a Mate opens
    them with its program's own tool for reading; OpenCode takes them beside the task as well, so a weak model has them at once."""
    if harness == "claude":
        # stream-json: one line per step while the run goes, and as the last line the same result object that
        # "json" prints alone (cost, tokens, session). The box reads the steps for the page and the result as before.
        cmd = ["claude", "-p", "--output-format", "stream-json", "--verbose", "--permission-mode", "bypassPermissions"]
        model = chosen_model("claude") if model is None else model
        if model:
            cmd += ["--model", model]
        return cmd + (["--resume", session] if session else [])
    if harness == "vibe":
        cmd = ["vibe", "-p", "--auto-approve", "--max-turns", "60", "--output-dir", str(rundir)]
        model = chosen_model("vibe") if model is None else model
        if model and not session:  # Vibe takes a model for a new conversation only
            cmd += ["--model", model]
        return cmd + (["--resume", session] if session else [])
    if harness == "opencode":
        cmd = ["opencode", "run", "--auto", "--format", "json"]
        if session:
            cmd += ["-s", session]
        if opencode_has_dir():
            cmd += ["--dir", str(cwd)]  # v1 takes its folder from PWD unless told; v2 from the working directory
        model = opencode_model() if model is None else model
        if model:
            cmd += ["-m", model]
        return cmd + [x for p in pictures for x in ("--file", p)]
    return makers.command(harness, session, chosen_model(harness) if model is None else model)


def runs_on(d, conf=None):
    """What a run of this Mate asks: (the program, mate_model's word on the model). In a family inside its person's frame, for
    beast.toml is the Mate's own to write: what the frame does not name is not asked, but the first the frame names that is
    offered here (in_order). Looked at anew for each run, so a model that the admin takes away is asked no more, and one that
    comes back is the Mate's again. (program, None) where there is none of it: no run starts then."""
    conf = beast_conf(d) if conf is None else conf
    harness, mine = conf["harness"], mate_model(d, conf["harness"], conf)
    frame = person_of(d)[1] if housed(d) else {"models": [], "signin": "box"}
    most = frame["models"]
    if most is None or frame["signin"] == "none":     # in a room: the two frames name nothing in common
        return harness, None
    if not most or f"{harness}:{'' if mine['lost'] else mine['own']}" in most:
        return harness, mine
    for h, _, model in (m.partition(":") for m in in_order(most, harness)):
        other = mate_model(d, h, {"model": model})
        if installed(h) and not other["lost"] and not barred(h, frame):
            return h, other
    return harness, None


def in_order(models, harness):
    """The models a frame names ("claude:sonnet"), the first to take in front: those of this program; of each program the model that
    is set for the service, then as the service lists them, which is how the page shows them."""
    services = list(HARNESSES)

    def rank(m):
        h, _, model = m.partition(":")
        known = ["", settings().get(h + "_model") or "", *listed(h)]
        return h != harness, services.index(h), known.index(model) if model in known else len(known)
    return sorted(models, key=rank)


# Free models of OpenCode's own service, best first (tests/bench_models.py, tracks/learn/free_models.md).
# Free models come and go, so the box takes the first one that `opencode models` still lists.
FREE_PREF = ["opencode/deepseek-v4.1-flash-free", "opencode/mimo-v2.6-flash-free"]
# Free models that do something with what is written (OpenCode's terms, tracks/learn/free_models.md): learn from
# it, keep it for 30 days, or run under a maker's trial terms that forbid personal data. None is left out (his
# word, DEC 56: that is the person's matter). The box asks them after the others, and the page says what they do.
FREE_DATA = {"big-pickle": "learns", "iceman": "learns", "flint": "learns", "tidepool": "learns", "muse": "keeps", "nemotron": "trial"}
_OC_MODELS = {"at": 0.0, "list": []}


def opencode_models(refresh=True):
    if refresh and time.time() - _OC_MODELS["at"] > 6 * 3600:
        _OC_MODELS["at"] = time.time() - 6 * 3600 + 120  # on failure: try again in two minutes
        try:
            p = subprocess.run(["opencode", "models"], capture_output=True, text=True, timeout=60, env=run_env(),
                               stdin=subprocess.DEVNULL)
            lst = [ln.strip() for ln in p.stdout.splitlines() if re.fullmatch(r"[\w.-]+/[\w.:@/-]+", ln.strip())]
            if lst:
                _OC_MODELS.update(at=time.time(), list=lst)
        except Exception:
            pass
    return _OC_MODELS["list"]


def free_data(model):
    """What a free model does with what is written: "learns", "keeps", "trial", or "" when nothing is known of it."""
    return next((v for k, v in FREE_DATA.items() if k in (model or "")), "")


# How long the box's own runs took to the answer, per model: the last ten, in seconds from the start of that
# model's run to the answer file. Nothing about a model's speed is written into the box (DEC 65): it is measured.
SPEED_KEEP, SPEED_MIN = 10, 3   # runs kept per model; runs needed before the box says anything about a model's speed
SLOWER = 1.25                   # a model is called slower when its median is more than a quarter above that of the model asked first
_SPEED = {"data": None}


def speeds():
    """Per model, the seconds its last runs took to the answer (the box's own runs, the newest last)."""
    with FILES:
        if _SPEED["data"] is None:
            try:
                kept = json.loads((CONF / "speeds.json").read_text())
                _SPEED["data"] = {str(k): [float(x) for x in v][-SPEED_KEEP:] for k, v in kept.items() if isinstance(v, list)}
            except Exception:
                _SPEED["data"] = {}
        return {k: list(v) for k, v in _SPEED["data"].items()}  # a copy: several runs ask at once


def note_speed(model, secs):
    if not model:
        return
    with FILES:
        speeds()
        _SPEED["data"][model] = (_SPEED["data"].get(model) or [])[-(SPEED_KEEP - 1):] + [round(float(secs), 1)]
        write_file(CONF / "speeds.json", json.dumps(_SPEED["data"]))


def speed_of(model, known=None):
    """A model's median seconds to the answer, or None while fewer than three of its runs are known."""
    v = sorted((speeds() if known is None else known).get(model) or [])
    if len(v) < SPEED_MIN:
        return None
    return v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2


def by_speed(models):
    """The same models with the measured ones in the order of their speed: a model with three runs known trades
    places only with other such models, the faster one first. A model not yet measured keeps its place."""
    known = speeds()
    fast = iter(sorted((m for m in models if speed_of(m, known) is not None), key=lambda m: speed_of(m, known)))
    return [next(fast) if speed_of(m, known) is not None else m for m in models]


def slower(model):
    """The model's median seconds to the answer when the box has measured it as slower than the free model it
    asks first (both with three runs known, this one more than a quarter above the first); else None."""
    known, first = speeds(), (free_candidates() or [None])[0]
    mine, usual = speed_of(model, known), speed_of(first, known)
    return mine if model != first and mine is not None and usual is not None and mine > SLOWER * usual else None


def free_class(model):
    """The three kinds of free model (DEC 56): 0 the tested ones, 1 the other free ones, 2 those that do something
    with what is written."""
    return 0 if model in FREE_PREF else 2 if free_data(model) else 1


def free_candidates(refresh=False):
    """The free models OpenCode offers now, in the order the box asks them: the tested ones, then the other
    free ones, and last those that do something with what is written. Inside each of the three, a model the box
    has measured as faster (speeds) stands before a slower one."""
    models = [m for m in opencode_models(refresh) if not too_small("opencode", m)]
    out = [m for m in FREE_PREF if m in models]
    rest = [m for m in models if m.startswith("opencode/") and m.endswith("-free") and m not in out]
    return by_speed(out) + by_speed([m for m in rest if not free_data(m)]) + by_speed([m for m in rest if free_data(m)])


_FREE = {"blocked": None}
GONE_SECS = 6 * 3600   # so long a free model that OpenCode lists and cannot reach is not asked again


def free_blocked():
    """Free models that refused for their limit, each with the time (seconds since 1970) before which the box
    does not ask it again. Asking early helps nothing; the wait the service names was seen to grow."""
    with FILES:
        if _FREE["blocked"] is None:
            try:
                _FREE["blocked"] = {str(k): float(v) for k, v in json.loads((CONF / "free_blocked.json").read_text()).items()}
            except Exception:
                _FREE["blocked"] = {}
        b = _FREE["blocked"]
        for k in [k for k, v in b.items() if v <= time.time()]:
            del b[k]
        return dict(b)  # a copy: several runs ask at once


def block_free(model, wait_secs):
    with FILES:
        free_blocked()
        _FREE["blocked"][model] = time.time() + min(max(int(wait_secs or 3600), 300), 12 * 3600) + 60
        write_file(CONF / "free_blocked.json", json.dumps(_FREE["blocked"]))


def free_wait_until():
    """When the box runs on the free models and every one it accepts is refused for now: the time the first one
    may be asked again. None when a free model can answer, or the person chose a model."""
    if chosen_model("opencode"):
        return None
    c, b = free_candidates(), free_blocked()
    if not c and b:  # just started, the list of models is not read yet: what was refused still is
        return min(b.values())
    return min(b[m] for m in c) if c and all(m in b for m in c) else None


def opencode_model(refresh=True):
    """The model OpenCode runs on: the person's choice, else the best free model the box accepts that is not
    refused for its limit right now, else the best one anyway, else OpenCode's own default ("")."""
    chosen = chosen_model("opencode")
    if chosen:
        return chosen
    c, b = free_candidates(refresh), free_blocked()
    return next((m for m in c if m not in b), c[0] if c else "")


def free_model(held=None, refresh=True, seeing=False):
    """The free model a Mate's run asks now. None when every free model the box accepts is refused for now: a
    model the box knows to be refused is not asked before its time. "" when OpenCode lists no free model (it then
    takes its own default). `held` is the model the Mate's conversation is on: it stays there while that model
    answers and no model of a better kind (free_class) can be asked. A faster model of the same kind is taken
    at the next fresh start: after a change the new model has to read the whole conversation first.
    `seeing`: a picture came with the message, so one that is known to be blind is asked only when there is no other."""
    c, b = free_candidates(refresh), free_blocked()
    if not c:
        return None if b else ""  # just started, the list not read yet: what was refused still is
    free = [m for m in c if m not in b]
    if not free:
        return None
    if seeing:
        free = [m for m in free if eyes("opencode", m) is not False] or free
    if held in free and not any(free_class(m) < free_class(held) for m in free):
        return held
    return free[0]


# The other two services: what the box can offer as a list.
# Claude Code's own names for its newest models (`claude --help` names fable, opus and sonnet as examples; all
# four answered on a Pro sign-in on 2026-12-24). A name the account may not use fails with the service's words.
_CL_MODELS = {"at": 0.0, "list": []}


def claude_models(refresh=True):
    """The models Claude Code offers the sign-in or key in use, asked from Claude Code itself: a session is opened
    without a prompt, asked to introduce itself, and closed. It answers with its list (the question the Agent
    SDK's supportedModels() asks); no model runs and nothing is spent. Each entry: value (what --model takes) and
    name. Claude Code's "default" is left out (the page has its own entry for the service's own choice), and so
    are the older models it keeps behind "more". [] when it cannot be read: the page then offers only the
    service's own choice."""
    if refresh and time.time() - _CL_MODELS["at"] > 6 * 3600:
        _CL_MODELS["at"] = time.time() - 6 * 3600 + 120  # on failure: try again in two minutes
        try:
            ask = json.dumps({"type": "control_request", "request_id": "den-models", "request": {"subtype": "initialize"}}) + "\n"
            p = subprocess.run(["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"],
                               input=ask, capture_output=True, text=True, timeout=60, env=run_env(), cwd=str(CONF))
            for ln in p.stdout.splitlines():
                try:
                    j = json.loads(ln)
                except Exception:
                    continue
                found = ((j.get("response") or {}).get("response") or {}).get("models") if j.get("type") == "control_response" else None
                lst = [{"value": str(m["value"]), "name": str(m.get("displayName") or m["value"])} for m in found or []
                       if isinstance(m, dict) and re.fullmatch(r"[A-Za-z0-9][\w.:@/#\[\]-]*", str(m.get("value") or ""))
                       and m.get("value") != "default" and not m.get("overflow")]
                if lst:
                    _CL_MODELS.update(at=time.time(), list=lst)
        except Exception:
            pass
    return [m for m in _CL_MODELS["list"] if not too_small("claude", m["value"])]


_VIBE = {"at": 0.0, "list": [], "windows": {}, "eyes": {}}


def vibe_models(small=False):
    """The models Vibe offers this account, read from Vibe's own catalogue file; [] before the first sign-in.
    With `small`, also those the box does not offer because they hold too little (listed)."""
    if time.time() - _VIBE["at"] > 300:
        _VIBE["at"] = time.time()

        def find(o):
            if isinstance(o, list) and o and all(isinstance(x, dict) and "id" in x for x in o):
                return o
            for v in (o.values() if isinstance(o, dict) else o if isinstance(o, list) else []):
                r = find(v)
                if r:
                    return r
            return None
        try:
            found = find(json.loads((HOME / ".vibe" / "model_catalog_cache.json").read_text())) or []
            _VIBE["list"] = [m["id"] for m in found if re.fullmatch(r"[A-Za-z0-9][\w.:@/#-]*", str(m.get("id") or ""))]
            _VIBE["windows"] = {m["id"]: int(m["max_context_length"]) for m in found if str(m.get("max_context_length") or "").isdigit()}
            _VIBE["eyes"] = {m["id"]: m["capabilities"]["vision"] is True for m in found if "vision" in (m.get("capabilities") or {})}
        except Exception:
            pass
    accepted = seen_models().get("vibe_list") or []   # the names Vibe's last run accepted: the catalogue lists more
    lst = [m for m in _VIBE["list"] if m in accepted] + [m for m in accepted if m not in _VIBE["list"]] if accepted else _VIBE["list"]
    return list(lst) if small else [m for m in lst if not too_small("vibe", m)]


_LISTS = {h: {"at": 0.0, "list": [], "auto": ""} for h in makers.LIST}
LISTS = threading.Event()   # what the services offer is to be asked again now (lists_anew, update_thread)


def service_models(harness, refresh=False):
    """The models Grok or Antigravity lists for who is signed in to it: [{"value", "name"}]; [] while nobody is."""
    kept_, home = _LISTS[harness], signed_in(harness)
    if not home:
        kept_.update(at=0.0, list=[], auto="")
    elif refresh and time.time() - kept_["at"] > 6 * 3600:
        kept_["at"] = time.time() - 6 * 3600 + 120  # on failure: try again in two minutes
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            p = subprocess.run(makers.LIST[harness], capture_output=True, text=True, timeout=60, env=run_env(), cwd=str(CONF), stdin=subprocess.DEVNULL)
            found, auto = makers.models(harness, p.stdout) if not p.returncode else ([], "")
            if found:
                kept_.update(at=time.time(), list=found, auto=auto)
    return list(kept_["list"])


def lists_anew():
    """Somebody signed in, or another key is there: another account, so the lists are asked for again."""
    _OC_MODELS["at"] = _CL_MODELS["at"] = _OC_SIGNED["at"] = 0.0
    for x in _LISTS.values():
        x["at"] = 0.0
    LISTS.set()


def seen_models(update=None):
    """What each service took when the person had chosen nothing, as its last run told: shown as "Automatic: ..."."""
    f = CONF / "models_seen.json"
    with FILES:
        try:
            seen = json.loads(f.read_text())
        except Exception:
            seen = {}
        if update and any(seen.get(k) != v for k, v in update.items()):
            seen.update(update)
            write_file(f, json.dumps(seen))
    return seen


_OC_DIR = None


def opencode_has_dir():
    global _OC_DIR
    if _OC_DIR is None:
        try:
            p = subprocess.run(["opencode", "run", "--help"], capture_output=True, text=True, timeout=30,
                               stdin=subprocess.DEVNULL)
            _OC_DIR = "--dir" in (p.stdout + p.stderr)
        except Exception:
            return False
    return _OC_DIR


_MD = {"at": 0.0, "data": None}


def known_window(harness, model):
    """A model's context window as far as the box knows it without a run: OpenCode's from the public catalogue,
    Vibe's from Vibe's own catalogue file, Claude's from what a run with that model reported. None when unknown."""
    if harness == "opencode":
        return model_window(model, fetch=False)
    if harness == "vibe":
        return _VIBE["windows"].get(model)
    if harness in _LISTS:
        return makers.window(harness, model, lambda m: model_window(m, fetch=False))
    return (seen_models().get("claude_windows") or {}).get(model)


def too_small(harness, model):
    """True when the model's context window is known and smaller than the box allows. An unknown window passes."""
    w = known_window(harness, model)
    return bool(w and w < MIN_WINDOW)


def eyes(harness, model):
    """Can this model see a picture? None where the box cannot tell. Claude's and Google's all can; Vibe's own catalogue says it of each
    ("" is the one Vibe took last by itself), and models.dev of OpenCode's and Grok's."""
    if harness in ("claude", "antigravity"):
        return True
    if harness == "grok":
        model = "xai/" + (model or _LISTS["grok"]["auto"])
    if harness == "vibe":
        return _VIBE["eyes"].get(model or seen_models().get("vibe") or "")
    model_window(model, fetch=False)   # reads the list from the disk, if that was not done yet
    try:
        prov, name = model.split("/", 1)
        return "image" in _MD["data"][prov]["models"][name]["modalities"]["input"]
    except Exception:
        return None


def mate_eyes(harness, model):
    """Can the model a Mate runs on see a picture? `model`: as in mate_model. Where the box chooses among the free ones, it takes
    one that can for a message with a picture (free_model), so one that is there is enough."""
    if harness != "opencode" or model:
        return eyes(harness, model)
    found, b = free_candidates(), free_blocked()
    found = [eyes("opencode", m) for m in [m for m in found if m not in b] or found]
    return True if True in found else None if None in found or not found else False


def model_window(provider_model, fetch=True):
    """Context window of an OpenCode model ("provider/model") from the public catalogue models.dev, which
    OpenCode itself uses. Fetched at most once a day and kept in the box; None when unknown. With fetch=False
    nothing is fetched (for the page's requests, which must not wait): what the box has is read."""
    cache = CONF / "models_dev.json"
    if not fetch:
        if _MD["data"] is None:
            try:
                _MD["data"] = json.loads(cache.read_text())
            except Exception:
                pass
    elif _MD["data"] is None or time.time() - _MD["at"] > 86400:
        _MD["at"] = time.time()
        try:
            if not cache.exists() or time.time() - cache.stat().st_mtime > 86400:
                import urllib.request
                req = urllib.request.Request("https://models.dev/api.json", headers={"User-Agent": "den-box"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    cache.write_bytes(r.read())
        except Exception:
            pass
        try:
            _MD["data"] = json.loads(cache.read_text())
        except Exception:
            _MD["data"] = _MD["data"] or {}
    try:
        prov, model = provider_model.split("/", 1)
        return int(_MD["data"][prov]["models"][model]["limit"]["context"])
    except Exception:
        return None


# ---------- a family (ticket 29) ----------
# A box with one person has no record of persons (persons() is empty), and of this part it uses only what stands under "one person". In a
# family every Mate lies in its person's folder in DENMATES, and every run of it goes through the keeper
# (server/keeper.py): as that person's own user, kept to that person's folder, with or without the internet.

FAMILY = BEASTS / "_family" / "persons.json"   # in DENMATES, so that a new box on the same folder has every person again
MATES = FAMILY.with_name("mates.json")         # beside it: the family's Mates by their address, each with what its person set for it
KEEPER = "/run/den/keeper.sock"
MARK = "@"   # a person's folder begins with it: no Mate's name does, also on a disk that does not tell capitals apart
FAMILY_NAME = {"en": "Family", "de": "Familie", "fr": "Famille", "es": "Familia", "it": "Famiglia"}   # what the family itself and its folder are called
MATES_MAX = 100      # of a person's Mates so many are looked at, and as many of its retired ones
DOORS = ("none", "mine", "all")   # whom a Mate talks to, the narrowest first: only its person, its person's Mates, every Mate that does the same
FRAME = {   # what the admin sets for a person: what it is for a grown-up and for a child as they come, and what it can be
    "models": ([], [], lambda v: isinstance(v, list) and len(v) <= 200 and all(isinstance(m, str) and re.fullmatch(f"({'|'.join(HARNESSES)}):({MODEL_NAME})?", m) for m in v)),
    "internet": (True, False, lambda v: isinstance(v, bool)),   # models: "claude:sonnet", or "claude:" for the service's own choice; none named: every one
    "programs_internet": (True, True, lambda v: isinstance(v, bool)),      # may the small programs its Mates made reach the internet (ticket 18): by itself, whatever `internet` says of the Mates
    "signin": ("box", "box", lambda v: v in ("box", "own")),    # its Mates run on the sign-in the box holds, or on the one in the person's own home
    "sees": ("all", "own", lambda v: v in ("all", "own")),      # the whole burrow, or only its own
    "doors": ("all", "mine", lambda v: v in DOORS),             # how far its Mates' doors open at most
    "new": ("ask", "ask", lambda v: v in ("no", "ask") or type(v) is int and 0 < v <= MATES_MAX),   # new Mates: none, the admin says yes to each, up to a number
    "messages": (0, 40, lambda v: type(v) is int and 0 <= v <= 10_000),      # a day; 0: no limit
    "words": ("", "", lambda v: isinstance(v, str) and len(v) <= 4000),      # what is allowed and what is not, in the admin's words
    "short": (False, True, lambda v: isinstance(v, bool)),      # its Mates answer in a few short, simple sentences (short_words)
    "aloud": (False, True, lambda v: isinstance(v, bool)),      # the page reads new answers of its Mates out, with the browser's voice
    "speak": (True, True, lambda v: isinstance(v, bool)),       # the microphone beside Send: speaking in place of typing, with the browser's own recognition
    "play": (0, 30, lambda v: type(v) is int and 0 <= v <= 1440),       # minutes a day for games that Mates made (play_left); 0: no limit
    "play_each": (0, 3, lambda v: type(v) is int and 0 <= v <= 1440),   # minutes for each game, and anew for each version of it; 0: no limit
}


OF_ALL = {"door": "all", "seen": True, "pages": "family"}     # how a Mate of the whole family begins
EACH = ("concierge",)   # of the Mates that ship with the box each person has one of these for itself. Every other one belongs to the
#                         family: everybody writes to it at the page and reads what is said there (common, may). Said here and nowhere else.


class NotKept(Exception):
    """A run of a person's Mate could not be started as it has to be. The words say why; they never hold a sign-in."""


class No(Exception):
    """What the box does not do for a person, as the page gets it: a short code, the page has the words. `more`: facts beside it."""
    def __init__(self, code, status=400, **more):
        super().__init__(code)
        self.said, self.status = dict(more, error=code), status


def everybody():
    """The record of the persons by their user: p0 the family itself, then p1, p2 and so on; also those that were taken out
    (`out`), whose number and folder nobody else gets. {} in a box with one person."""
    try:
        found = json.loads(FAMILY.read_text())
        if not found or not all({"name", "place", "admin", "internet", "signin"} <= set(p) for p in found.values()):
            raise ValueError
        return {who: {"kind": "adult", **{k: v[p.get("kind") == "child"] for k, v in FRAME.items()}, **p} for who, p in found.items()}   # what an older box did not write down yet
    except FileNotFoundError:
        return {}
    except Exception as e:   # never taken for "one person": every Mate would then run as the box's own user
        raise Unreadable(f"persons.json: {type(e).__name__}")


def persons():
    """The persons who live here. Each: name, place (its folder in DENMATES), admin, kind ("family", "adult", "child"), pin
    (salt and hash), language and look where it chose them, and its frame (FRAME)."""
    return {who: p for who, p in everybody().items() if not p.get("out")}


@contextlib.contextmanager
def record():
    """The record of the persons to change: read, changed and written back as one step, also beside bin/den-family."""
    with FILES, AWAY.locked(FAMILY.parent):
        all_of = everybody()
        yield all_of
        write_file(FAMILY, json.dumps(all_of, indent=1, ensure_ascii=False), 0o600)
        os.chmod(FAMILY.parent, 0o700)


def mates():
    """The family's Mates, by their address: door (DOORS), seen (do the others see it), pages (who opens them: "me", "family"), lets (who
    may write to it, "all" and single persons: LETS) and whole (may those also read what its person and it say to each other).
    It is the box's own list: a folder that a run made by itself is no Mate, and what binds a Mate does not stand in its
    beast.toml, which it can write. {} in a box with one person."""
    if not persons():
        return {}
    try:
        return {a: {"door": "mine", "seen": True, "pages": "me", "lets": {}, "whole": False, **m} for a, m in json.loads(MATES.read_text()).items()}
    except Exception as e:
        raise Unreadable(f"mates.json: {type(e).__name__}")


def set_mate(name, what):
    """Change what stands in that list for a Mate, or take it off the list (what: None)."""
    with FILES:
        all_of = mates()
        all_of[name] = dict(all_of.get(name) or {}, **(what or {}))
        if what is None:
            del all_of[name]
        write_file(MATES, json.dumps(all_of, indent=1, ensure_ascii=False), 0o600)


def door_of(name):
    """How far this Mate's door is open: as its person set it, and no further than that person's frame. Shut where there is no such Mate."""
    most = next((p["doors"] for p in persons().values() if name.startswith(p["place"] + "/")), "none")
    return min((mates().get(name) or {"door": "none"})["door"], most, key=DOORS.index)


def seen_of(name):
    """Do the others see this Mate? One that talks to every Mate cannot be hidden: who gets its messages knows that it is there."""
    return mates()[name]["seen"] or door_of(name) == "all"


def common(name):
    """Is this one of the family's own Mates, to which everybody writes?"""
    return any(p["kind"] == "family" and name.startswith(p["place"] + "/") for p in persons().values())


def family():
    """Is this a box with persons? Yes also when their record cannot be read: then nothing is opened that a family has closed."""
    try:
        return bool(persons())
    except Unreadable:
        return True


def person_of(d):
    """The user of the person this Mate's folder belongs to and the person's record; (None, None) where there is no family."""
    d, all_of = Path(d), persons()
    if not all_of or BEASTS not in d.parents:
        return None, None   # not a Mate's folder: a test of a service, which the box makes for itself
    if (two := pair(d)) and set(two) <= set(all_of):     # a room: its runs are a user's of its own, in the narrower of the two frames
        return "".join(two), dict(narrower(all_of[two[0]], all_of[two[1]]), place=f"{ROOMS}/{''.join(two)}")
    for who, p in all_of.items():
        if d.parent == BEASTS / p["place"]:
            return who, p
    raise NotKept("this Mate belongs to no person of the family")


# One person (ticket 17, row A5). The Mates lie right in DENMATES and are nobody's but the one person's: no names, no PIN, no
# frame. Their runs go through the keeper all the same, all as one user that is not the box's own. So a run reaches no sign-in, no key
# but the one it runs on, no setting, no cost, and neither the server nor its page (Page). What it wants of the other Mates and of the box
# it asks at the Mates' door, as in a family, and gets without a question. The box reads what a Mate lays only by an Inside.
# Where the keeper finds that another user cannot work in DENMATES, the runs go as the box's own user, and the page says so.

ONE, HERE = "p1", "."     # their user, and the keeper's word for DENMATES itself. In a family p1 is the admin: the home goes along
ALONE_RECORD = {"name": "", "place": "", "kind": "adult", "admin": True, **{k: v[0] for k, v in FRAME.items()}, "new": MATES_MAX}
APART = {"why": "off"}    # why their runs are not kept apart: "" they are; "off" not looked yet, "closed", "keeper" (part)
PARTED = "apart.json"     # there while they are: bin/den-upgrade-beasts then goes into a Mate's folder by an Inside too


def apart():
    """Do the runs of this box's Mates, who all belong to one person, go through the keeper?"""
    return not APART["why"] and not persons()


def part():
    """Find that out, once at the box's start. A keeper that gives no answer says nothing about this computer (its disk may be full
    for the moment): where the runs were kept apart before they stay so, and one that cannot be says why."""
    if persons():
        return
    for _ in range(100 if os.path.isdir(os.path.dirname(KEEPER)) else 0):   # it starts beside this program (image/entrypoint.sh)
        if os.path.exists(KEEPER):
            break
        time.sleep(0.1)
    try:
        said, conn, _ = keeper({"do": "way"})
        conn.close()
        APART["why"] = "" if said.get("enters") else "closed"
    except NotKept as e:
        APART["why"] = "" if (CONF / PARTED).exists() else "keeper"
        log("one person:", e)
    if APART["why"]:
        (CONF / PARTED).unlink(missing_ok=True)
    else:
        write_file(CONF / PARTED, "{}\n", 0o600)
    log("one person: the Mates are kept apart from the sign-ins and keys:", APART["why"] or "yes")


def runner_of(d):
    """Whose run a run of this Mate is: as person_of, and in a box with one person ONE; (None, None) where it goes as the box's own user."""
    who, p = person_of(d)
    return (ONE, ALONE_RECORD) if not p and apart() and Path(d).parent == BEASTS else (who, p)


def keeper(req, fds=(), secs=60):
    """Ask the keeper, and wait `secs` for it at most. Returns its first answer and the connection's further lines (Kept), or says why it did not do it."""
    conn = socket.socket(socket.AF_UNIX)
    try:
        conn.settimeout(secs)
        conn.connect(KEEPER)
        data = json.dumps(req).encode()
        socket.send_fds(conn, [len(data).to_bytes(4, "big")], fds)
        conn.sendall(data)
        lines = conn.makefile("rb")
        said = json.loads(lines.readline() or b'{"error": "it gave no answer"}')
    except (OSError, ValueError) as e:
        said = {"error": type(e).__name__}
    if "error" in said:
        conn.close()
        raise NotKept(f"the keeper: {said['error']}")
    return said, conn, lines


def person(given, kind, others, **more):
    """The record of a person to be, from what the page sent. Its folder is a free one: what an earlier family left there stays apart."""
    name, folder = shown(given.get("name"), others), None
    base = " ".join(re.sub(r"[^\w -]|_", " ", name).split())[:36].strip(" -")
    if not base:
        raise No("name")
    for n in itertools.count(1):
        folder = Inside(BEASTS, MARK + base + (f" {n}" if n > 1 else ""))
        if folder.name.casefold() in {p["place"].casefold() for p in others.values()}:
            continue
        with contextlib.suppress(OSError):
            folder.rmdir()   # an empty one was left by a step that was cut off
        if not os.path.lexists(str(folder)):
            break
    p = {"name": name, "place": folder.name, "admin": False, "kind": kind, **{k: v[kind == "child"] for k, v in FRAME.items()}, **more}
    return framed(given, p)


def shown(name, others):
    """A name as the page shows it: what a person can be called, and nobody else here is."""
    name = " ".join(unicodedata.normalize("NFC", name).split()) if isinstance(name, str) else ""
    if not (0 < len(name) <= 40 and name.isprintable()):
        raise No("name")
    if any(name.casefold() == p["name"].casefold() for p in others.values() if not p.get("out")):
        raise No("taken", 409)
    return name


def framed(given, p):
    """Lay what the page sent for the frame over a person's record."""
    for key in FRAME.keys() & given.keys():
        if not FRAME[key][2](given[key]):
            raise No("frame", which=key)
        p[key] = given[key]
    return p


def make_persons(new):
    """These persons live here from now on: through the keeper each gets its user and its folder, then all of them stand in
    the record at once. Returns their users."""
    with record() as all_of:
        first = max((int(w[1:]) for w in all_of), default=-1) + 1   # nobody is ever taken off the record
        users = {f"p{who}": p for who, p in enumerate(new, first)}
        for who, p in users.items():
            keeper({"do": "person", "who": who, "place": p["place"]})[1].close()
        all_of.update(users)
    return list(users)


def give_mate(name, who):
    """A Mate that lies right in DENMATES becomes this person's. It starts its next conversation from its files."""
    with GATE:
        if (RUNS.get(name) or {}).get("running"):
            raise NotKept("this Mate is at work")
        p = {"who": who, "place": persons()[who]["place"]}
        keeper(dict(p, do="person"))[1].close()
        keeper(dict(p, do="move", mate=name))[1].close()
        set_mate(f"{p['place']}/{name}", {})
        RUNS.pop(name, None)
    session_file(name).unlink(missing_ok=True)
    KNOW.forget_seen(name)
    SKILLS.forget_seen(name)
    return Inside(BEASTS, p["place"], name)


MAKING = threading.RLock()   # one new Mate at a time


def make_mate(who, name, harness, job):
    """A new Mate for this person. den-spawn makes it right in DENMATES, and in a family it then moves to its
    person. What was cut off in between is taken away at the next start (settle)."""
    p = persons().get(who)
    if not p:       # one person: it lies where it belongs, and is its user's with its first run
        with MAKING:
            made = subprocess.run([str(APP / "bin" / "den-spawn"), name, harness, job], capture_output=True, text=True, timeout=120, env=run_env(), stdin=subprocess.DEVNULL)
            if made.returncode:
                raise NotKept("den-spawn: " + " ".join(made.stderr.split())[:200])
        log("made:", name)
        return Inside(BEASTS, name)
    if p["models"] and not any(m.startswith(harness + ":") for m in p["models"]):
        harness = in_order(p["models"], harness)[0].partition(":")[0]
    top = Inside(BEASTS, p["place"])
    with MAKING:
        if os.path.lexists(BEASTS / name) or AWAY.is_mate(top / name) or AWAY.is_mate(AWAY.archive(top) / name):
            raise NotKept(f"there is a {name} already")
        with small("making.json") as begun:
            begun[f"{p['place']}/{name}"] = True
        try:
            made = subprocess.run([str(APP / "bin" / "den-spawn"), name, harness, job], capture_output=True, text=True, timeout=120, env=run_env(), stdin=subprocess.DEVNULL)
            if made.returncode:
                raise NotKept("den-spawn: " + " ".join(made.stderr.split())[:200])
            d = give_mate(name, who)
            if p["kind"] == "family":
                set_mate(address(d), OF_ALL)
        except BaseException:
            shutil.rmtree(BEASTS / name, ignore_errors=True)
            raise
        finally:
            (CONF / "making.json").unlink(missing_ok=True)
        AWAY.note(name, None, top)   # one of this name that was deleted is here again
    log("made:", address(d))
    return d


def give_each():
    """Each person has a Mate of its own of each kind in EACH: one that is missing is made, on the program the admin's runs on."""
    boss = next((p["place"] for p in persons().values() if p["admin"]), "")
    for who, p in persons().items():
        for name in EACH if p["kind"] != "family" else ():
            if not AWAY.is_mate(Inside(BEASTS, p["place"], name)):
                like = agent_dir(f"{boss}/{name}")
                try:
                    make_mate(who, name, beast_conf(like)["harness"] if like else os.environ.get("DEN_DEFAULT_HARNESS") or "claude", name)
                except (NotKept, OSError, subprocess.SubprocessError) as e:
                    log("not made:", f"{p['place']}/{name}", e)


# From one person to a family. It can be cut off at any moment: until the record of the persons is there the box is one
# person's, and what was begun is taken away at its next start; from then on it is a family's, the list of the Mates
# says where each of them belongs, and one that does not lie there yet is moved, now or at the next start (settle).

HOLD = threading.Event()   # set while the box becomes a family: no run starts and no Mate is put away


def become_family(given):
    """The admin adds the first other person ({"name", "kind", "pin", "admin": {"name", "pin"}} and what of the frame is not to be
    as it comes): the box makes the family, the admin and that person. The Mates that ship with the box become the
    family's, but for those of which each person has its own (EACH); every other one the admin's, and so does the archive.
    Returns the new person's user and the names of what could not be moved, or has no Mate's name."""
    boss = given.get("admin") if isinstance(given.get("admin"), dict) else {}
    with GATE:
        if HOLD.is_set() or MOVING:
            raise No("busy", 409)
        HOLD.set()
    try:
        said, conn, _ = keeper({"do": "way"})
        conn.close()
        if not said["way"]:
            raise No(said["why"], 409)   # "none": this computer has no way to keep the persons apart; "closed": nobody but its owner can enter DENMATES
        new = {}
        for who, what, kind, more in (("p0", {"name": FAMILY_NAME[AWAY.language()]}, "family", {}), ("p1", {"name": boss.get("name")}, "adult", {"admin": True, "pin": boss.get("pin"), "aloud": settings()["aloud"]}),
                                      ("p2", given, given.get("kind"), {"pin": given.get("pin")})):
            try:
                if "pin" in more:
                    more["pin"] = new_pin(more["pin"])
                if kind not in ("family", "adult", "child")[who == "p2":]:
                    raise No("kind")
                new[who] = person(what, kind, new, **more)
            except No as e:
                e.said["whose"] = who   # the page asked for two names and two PINs
                raise
        for name in [n for n, r in list(RUNS.items()) if r.get("running")]:
            if not end_run(name):
                raise No("running", 503, mate=name)
        STILL.set()
        if not end_programs():       # the keeper makes no person while something of the one person runs
            raise No("running", 503, mate=next(iter(SERVED), "").rpartition("/")[0])
        with GATE:
            here, odd = [d for d in mate_folders() if AWAY.valid(d.name)], [d.name for d in mate_folders() if not AWAY.valid(d.name)]
            if link := next((d.name for d in here if d.is_symlink()), ""):
                raise No("link", 409, mate=link)   # it lies elsewhere: the box moves only what lies here
            home, own = new["p0"]["place"], new["p1"]["place"]
            all_s = [d.name for d in here if (APP / "beasts" / d.name).is_dir() and d.name not in EACH]
            plan = {f"{home}/{n}": dict(OF_ALL) for n in all_s}
            plan |= {f"{own}/{n}": {"door": "all", "seen": True, "pages": "me"} for n in [d.name for d in here if d.name not in all_s] + AWAY.resting()}
            write_file(MATES, json.dumps(plan, indent=1, ensure_ascii=False), 0o600)
            try:
                who = make_persons(list(new.values()))[-1]
            except BaseException:
                settle()   # takes away what was begun
                raise
            return who, settle() + odd
    finally:
        STILL.clear()
        HOLD.clear()
        SERVE_NOW.set()


def settle():
    """Bring the step to a family to its end, or back to its beginning where the record of the persons is not there yet.
    Returns the names of what still lies right in DENMATES. Where the step is done, or was never begun, nothing is done."""
    for f in FAMILY.parent.glob(".*.tmp"):     # a file that was being written
        f.unlink()
    if not everybody():
        if FAMILY.parent.is_dir():
            for d in BEASTS.glob(MARK + "*"):
                with contextlib.suppress(OSError):
                    d.rmdir()        # only an empty one goes
            if not MATES.exists() or not any((BEASTS / a.partition("/")[0]).exists() for a in json.loads(MATES.read_text())):
                MATES.unlink(missing_ok=True)
                with contextlib.suppress(OSError):
                    FAMILY.parent.rmdir()
        return []
    users, left = {p["place"]: who for who, p in persons().items()}, []
    for name in kept("making.json"):     # a new Mate: it had come to its person already, or was only begun (make_mate)
        if AWAY.is_mate(Inside(BEASTS, *name.split("/"))):
            set_mate(name, {})
        else:
            shutil.rmtree(BEASTS / name.rpartition("/")[2], ignore_errors=True)
    (CONF / "making.json").unlink(missing_ok=True)
    for place, _, name in (a.partition("/") for a in mates()):
        if place in users and AWAY.is_mate(BEASTS / name):
            try:
                give_mate(name, users[place])
            except NotKept as e:
                log("not moved:", name, e)
                left.append(name)
    new = next(({"who": who, "place": p["place"]} for who, p in persons().items() if p["admin"]), None)
    if new and AWAY.archive(BEASTS).is_dir():
        try:
            keeper(dict(new, do="person"))[1].close()
            keeper(dict(new, do="move", mate=AWAY.ARCHIVE))[1].close()
        except NotKept as e:
            log("not moved:", AWAY.ARCHIVE, e)
            left.append(AWAY.ARCHIVE)
    if new and AWAY.record_path(BEASTS).is_file():
        said = [AWAY.note(name, state, Inside(BEASTS, new["place"]), day) for name, (state, day) in AWAY.read_record(BEASTS).items()]
        if not any(said):
            AWAY.record_path(BEASTS).unlink()
    for mate in {k.rpartition("/")[0] for k in kept(SERVE)}:     # its small programs stand in the list by the Mate's address: the family's or the admin's now
        at = next((a for p in persons().values() if p["admin"] or p["kind"] == "family" for a in mates() if a == f"{p['place']}/{mate}"), "")
        if not mate.startswith(MARK) and mate not in left and at:
            serve_moved(mate, at)
    give_each()
    return left


def add_person(given, admin):
    """The admin (the user who asks; "" in a box with one person) adds a person: one more, or one that was taken out and comes
    back under its name with its folder and its Mates."""
    all_of = everybody()
    if not all_of:
        return become_family(given)
    if not admin:
        raise No("busy", 409)   # it became a family while this request was on its way
    if given.get("kind") not in ("adult", "child"):
        raise No("kind")
    pin, name = new_pin(given.get("pin")), shown(given.get("name"), all_of)
    who = next((w for w, p in all_of.items() if p.get("out") and p["name"].casefold() == name.casefold()), None)
    if not who:
        who = make_persons([person(given, given["kind"], all_of, pin=pin)])[0]
    else:
        with record() as all_of:
            p = framed(given, all_of[who])
            p.update(name=name, kind=given["kind"], pin=pin)
            del p["out"]
    give_each()
    return who, []


def change_person(who, given):
    """The admin changes a person's name (the shown one, the folder keeps its own), whether it is a child, or its frame."""
    with record() as all_of:
        p = framed(given, one_of(all_of, who))
        if "name" in given:
            p["name"] = shown(given["name"], {w: q for w, q in all_of.items() if w != who})
        if "kind" in given:
            if given["kind"] not in ("adult", "child") or p["kind"] == "family":
                raise No("kind")
            p["kind"] = given["kind"]
    SERVE_NOW.set()       # whether its small programs reach the internet may have changed (serve_look)


def set_own(who, given):
    """What each person chooses for itself: its language and the look of its page."""
    with record() as all_of:
        p = one_of(all_of, who)
        if isinstance(given.get("language"), str) and given["language"].strip():
            p["language"] = given["language"].strip()[:40]
        if given.get("look") in ("c", "d"):
            p["look"] = given["look"]


def one_of(all_of, who):
    """A person who lives here, by its user, from this record."""
    if who not in all_of or all_of[who].get("out"):
        raise No("who", 404)
    return all_of[who]


def take_out(who):
    """The admin takes a person out: its devices are signed out, its Mates rest, its folder stays in DENMATES."""
    with record() as all_of:
        p = one_of(all_of, who)
        if p["admin"] or p["kind"] == "family":
            raise No("stays", 403)
        p["out"] = True
        p.pop("pin", None)
    SERVE_NOW.set()       # its Mates' small programs rest too
    for name in [n for n, r in list(RUNS.items()) if r.get("running") and (n.startswith(p["place"] + "/") or n.endswith(GUEST + who))]:
        end_run(name)


# ---------- signing in ----------
# A PIN is short, so what makes it strong is the wait after wrong tries. A try is counted before the PIN is looked at: a
# hundred at once are then no more than five. The count stands in a file, so a restart does not end the wait. It goes by
# person: who tries at one person's door keeps nobody else waiting. And so that a child who tries all day at the admin's
# door does not lock the admin out, a device on which a person was signed in before counts for itself.
# A device is known by the random word in its cookie, of which the box keeps only the fingerprint. It holds as long as the
# PIN with which it signed in is the person's: a new PIN signs every device out, also when bin/den-family sets it.

TRIES, WAIT, WAIT_MOST = 5, 30, 3600     # wrong tries before the first wait; its seconds, doubled with each further one, up to an hour
DEVICES_MOST = 50                        # of a person so many devices stay signed in, the newest
NO_PIN = {"salt": "00" * 16, "hash": ""}   # what a PIN is held against where there is none: a name that is not there takes as long as a wrong PIN
COOKIE = "den"
KEEPS = 400 * 86400                      # seconds a browser keeps the cookie: the most it takes. Renewed whenever the page is opened
HASHING = threading.BoundedSemaphore(4)  # each takes 16 MB: many who try at once wait for each other


def pin_hash(pin, salt):
    with HASHING:
        return hashlib.scrypt(pin.encode(), salt=bytes.fromhex(salt), n=1 << 14, r=8, p=1).hex()


def new_pin(pin):
    if not (isinstance(pin, str) and re.fullmatch("[0-9]{4,6}", pin)):
        raise No("pin")
    salt = os.urandom(16).hex()
    return {"salt": salt, "hash": pin_hash(pin, salt)}


def set_pin(who, pin):
    """A new PIN for a person. Every device of that person is signed out, and nobody waits at its door any more."""
    pin = new_pin(pin)
    with record() as all_of:
        p = one_of(all_of, who)
        if p["kind"] == "family":
            raise No("who", 404)   # nobody signs in as the family itself
        p["pin"] = pin
    with small("tries.json") as tries:
        tries.pop(who, None)


def kept(name):
    """One of the box's own small files, as it is; {} where it is not there or cannot be read."""
    try:
        found = json.loads((CONF / name).read_text())
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


@contextlib.contextmanager
def small(name):
    """The same to change, as one step."""
    with FILES:
        found = kept(name)
        yield found
        write_file(CONF / name, json.dumps(found), 0o600)


def wait_of(n):
    """Seconds to wait after the n-th wrong try."""
    return 0 if n < TRIES else min(WAIT << min(n - TRIES, 20), WAIT_MOST)


def signed_in_as(device):
    """The person this device is signed in as, by the fingerprint of its word; "" when it is not."""
    d = kept("devices.json").get(device) or {}
    p = persons().get(d.get("who")) or {}
    return d["who"] if d.get("in") and p.get("pin") and d.get("pin") == p["pin"]["salt"] else ""


def sign_in(who, pin, device):
    """Somebody says who they are. Returns the new word for the device's cookie; else the wait, or that it was wrong, which says
    nothing about whether there is such a person."""
    who = who if isinstance(who, str) and re.fullmatch(r"p[0-9]{1,2}", who) else ""
    at = device if (kept("devices.json").get(device) or {}).get("who") == who else who
    with small("tries.json") as tries:
        n, last = tries.get(at) or (0, 0)
        left = min(wait_of(n), last + wait_of(n) - time.time())
        if left <= 0:
            tries[at] = n + 1, time.time()
    if left > 0:
        raise No("wait", 429, secs=int(left) + 1)
    p = persons().get(who) or {}
    against = p.get("pin") or NO_PIN
    if not hmac.compare_digest(pin_hash(pin[:20] if isinstance(pin, str) else "", against["salt"]), against["hash"]):
        raise No("pin", 403, left=max(0, TRIES - n - 1), secs=wait_of(n + 1))
    with small("tries.json") as tries:
        tries.pop(at, None)
    return remember(who, device, against)


def remember(who, device, pin):
    """Sign a device in as this person, with this PIN: the new word for its cookie. What it was before is forgotten."""
    word = os.urandom(32).hex()
    with small("devices.json") as devices:
        devices.pop(device, None)
        for old in [d for d, x in devices.items() if x["who"] == who][:1 - DEVICES_MOST]:
            del devices[old]
        devices[fingerprint(word)] = {"who": who, "pin": pin["salt"], "in": True, "at": now().isoformat(timespec="seconds")}
    return word


def sign_out(device):
    """The device stays known (sign_in) and is signed in as nobody."""
    with small("devices.json") as devices:
        if device in devices:
            devices[device]["in"] = False


def fingerprint(word):
    return hashlib.sha256(word.encode()).hexdigest()


# What a run is given of the box's sign-in is only what runs out (the "pass"), never what renews it: a second copy that
# renews itself could sign the owner out. The box's own program renews it, near its end, when it is asked something.

SHORT = 120        # seconds a pass has to last at least for a run to begin with it
EARLY, LATE = 28, 60     # Vibe's pass lasts 15 minutes and a run may take 30. So many seconds before its end the box has the next one made (Longer),
#                    and by so many the run's copy says that it lasts longer: else Vibe would try to renew it itself just then, and give up
ASKED = {}         # program -> the end of the pass it was asked with and did not renew
PASSES = {h: threading.Lock() for h in HARNESSES}


CONNECTION = ".den-connection.json"     # by this name the keeper takes what OpenCode is connected to


def connected(service):
    """What OpenCode is connected to at this service (its own account; or what was connected there before, see opencode_signed), as read_pass gives
    it. OpenCode's own command says it. What runs out goes without what renews it; a connection that does not run out can only go whole."""
    service = "opencode" if service == "opencode-go" else service   # the subscription Go is one of its own account
    r = subprocess.run(["opencode", "auth", "export"], capture_output=True, text=True, timeout=60, env=run_env(), cwd=str(CONF), stdin=subprocess.DEVNULL)
    x = next((x for x in (json.loads(r.stdout or "[]") if not r.returncode else []) if x["integrationID"] == service and x.get("active")), None)
    if not x:
        return {}, {}, float("inf")
    v = x["value"]
    ends = (v.get("expires") or 0) / 1000 if v.get("type") == "oauth" else 0
    return {}, {CONNECTION: json.dumps([dict(x, value=dict(v, refresh="")) if ends else x])}, ends or float("inf")


def read_pass(harness, links, service=""):
    """The box's sign-in of a program as a run gets it: (environment, files for the run's home, when it runs out).
    `service`: what a run on OpenCode reaches by a connection of its own (connected). `links`: with the connections of the account (mail, calendar), which only its owner's Mates have: Claude Code has
    them when the pass lies in its own two files, and not when it comes in the environment."""
    try:
        if harness == "claude":
            o = json.loads((HOME / ".claude" / ".credentials.json").read_text())["claudeAiOauth"]
            env, files, ends = {"CLAUDE_CODE_OAUTH_TOKEN": o["accessToken"]}, {}, (o.get("expiresAt") or float("inf")) / 1000
            if links and (HOME / ".claude.json").exists():
                keep = {k: o[k] for k in ("accessToken", "expiresAt", "scopes", "subscriptionType", "rateLimitTier") if k in o}
                account = json.loads((HOME / ".claude.json").read_text())
                account = {k: account[k] for k in ("oauthAccount", "claudeAiMcpEverConnected", "hasCompletedOnboarding", "userID") if k in account}
                env, files = {}, {".claude/.credentials.json": json.dumps({"claudeAiOauth": dict(keep, refreshToken="")}),
                                  ".claude.json": json.dumps(account)}
            return env, files, ends
        if harness == "vibe":
            key = "cli-oidc:v1:tokens"
            j = json.loads((HOME / ".vibe" / "oidc_tokens.json").read_text())
            raw = j["entries"][key]
            o = json.loads(raw) if isinstance(raw, str) else raw
            ends = min(float(o["expires_at"]), float(o.get("id_token_expires_at") or "inf"))
            o = {k: "none" if "refresh" in k.lower() else float(v) + LATE if k in ("expires_at", "id_token_expires_at") and v else v for k, v in o.items()}
            files = {".vibe/oidc_tokens.json": json.dumps(dict(j, entries={key: json.dumps(o) if isinstance(raw, str) else o}))}
            if (HOME / ".vibe" / "auth_mechanism.json").exists():
                files[".vibe/auth_mechanism.json"] = (HOME / ".vibe" / "auth_mechanism.json").read_text()
            return {}, files, ends
        if harness in makers.FILES:
            return makers.sign_in(harness, HOME)
        if service:
            return connected(service)
    except FileNotFoundError:
        pass    # nobody has signed in: the program says so itself
    except Exception as e:
        raise NotKept(f"the box's sign-in of {HARNESSES[harness]['title']} could not be read: {type(e).__name__}") from None
    # OpenCode: its free models need no sign-in, and keys go in the environment. What it is connected to it keeps
    # in its database beside the conversations. Only the Mates of a person who lives alone are handed it (person_run).
    return {}, {}, float("inf")


def stopped_here():
    """The person stopped this run, or puts its Mate away, before its program was started (ENDING): no program is started for it."""
    if getattr(RUNNER, "mate", None) in ENDING:
        raise NotKept("stopped")


def ask_a_word(harness, model=""):
    """The box's own program is asked for one word, so that it renews its sign-in where that is near its end. Grok and Antigravity renew it
    without a word of a model."""
    d = CONF / "testdir"
    d.mkdir(parents=True, exist_ok=True)
    cmd, more = makers.renewal(harness, RUN_TIMEOUT + 300) if harness in makers.FILES else (harness_cmd(harness, d, d, None, "haiku" if harness == "claude" else model), {})
    mate, RUNNER.mate = getattr(RUNNER, "mate", None), None   # not the Mate's own program: whoever stops the run must not cut a sign-in off while it is renewed
    try:
        with early() if harness == "antigravity" else contextlib.nullcontext():
            run_program(cmd, d, dict(run_env(), **more), 120, None, "" if more or harness in makers.FILES else TEST_PROMPT)
    finally:
        RUNNER.mate = mate


@contextlib.contextmanager
def early():
    """Google's program renews its sign-in only in its last five minutes. Within this it finds it run out (makers.run_out) and renews it at
    once. A file it did not write anew, without a network for example, gets back what stood in it: that may still last."""
    was = {}
    for f in (HOME / x for x in makers.FILES["antigravity"] if not x.endswith("-session")):
        with contextlib.suppress(OSError, ValueError):
            text = f.read_text()
            if len(text) > 2:
                write_file(f, said := makers.run_out(text), 0o600)
                was[f] = text, said
    try:
        yield
    finally:
        for f, (text, said) in was.items():
            with contextlib.suppress(OSError):
                if f.read_text() == said:
                    write_file(f, text, 0o600)


class Longer:
    """The time of a run on Vibe whose pass ends before the longest run would. Shortly before that the box has its own pass renewed, and the
    keeper lays the new one over the old one in the run's home: Vibe looks there when its own is near its end, or refused. Where there is
    no new one, the run ends with its pass (`cut`), its message stays open, and the next run goes on."""

    def __init__(self, req, limit):
        self.req, self.ends, self.t0, self.last, self.cut = req, time.time() + limit + 10, time.time(), False, False
        self.first = max(1, limit + 10 - EARLY)

    def more(self):
        """The time the run was given is over: how many seconds it gets now, 0 when it is to end."""
        rest = self.t0 + RUN_TIMEOUT - time.time()
        if self.last or rest <= 1:
            self.cut = self.last
            return 0
        links = "VIBE_ENABLE_CONNECTORS" not in self.req["env"]
        try:
            with PASSES["vibe"]:
                if read_pass("vibe", links)[2] <= self.ends + 1:
                    ask_a_word("vibe")
                _, files, ends = read_pass("vibe", links)
            if ends > self.ends + 1:
                keeper({**{k: self.req[k] for k in ("who", "place", "mate", "program")}, "do": "pass", "files": files})[1].close()
                self.ends = ends
                return min(rest, max(1, ends - EARLY - time.time()))
        except (NotKept, OSError, subprocess.SubprocessError) as e:
            log("the sign-in of a run on Vibe could not be renewed:", e)
        self.last = True
        return min(rest, max(1, self.ends - 10 - time.time()))


def fresh_pass(harness, links, model=""):
    """The pass for a run, and how many seconds the run may take with it. One that ends before the longest run would is
    renewed first: the box's own program is asked for one word. The programs renew only near a pass's end, Vibe in the
    last 30 seconds, and a new pass may itself be shorter than the longest run. So after asking, the run gets the time that
    is left; and only where that is hardly any, the box waits until the pass has run out and asks again.
    `model`: of a run on OpenCode by a connection."""
    has = lambda: read_pass(harness, links, *([model.partition("/")[0]] if model else []))
    left = lambda: has()[2] - time.time()
    if not PASSES[harness].acquire(blocking=False):   # another run has it renewed just now
        run_waits(harness)
        while not PASSES[harness].acquire(timeout=1):
            stopped_here()
    try:
        for again in (False, True):
            ends = has()[2]
            if left() > RUN_TIMEOUT or (left() > SHORT and (again or ASKED.get(harness) == ends)):
                break   # after asking, any pass that lasts will do: Vibe's lasts 15 minutes when it is new
            run_waits(harness)
            until = time.time() + max(0, left()) + 1 if again else 0
            while time.time() < until:
                time.sleep(min(1, max(0.01, until - time.time())))
                stopped_here()
            ask_a_word(harness, model)
            ASKED[harness] = ends
            stopped_here()
        env, files, ends = has()
    finally:
        PASSES[harness].release()
        run_waits("")
    if ends - time.time() < SHORT:
        raise NotKept(f"the box's sign-in of {HARNESSES[harness]['title']} has run out and could not be renewed")
    return env, files, min(RUN_TIMEOUT, ends - time.time() - 10)


# The gate: the way out for a person without internet. The rule on that person's user leaves only this computer itself
# (keeper.py), and here only the service of the program that runs is let through, by its name, while the run goes.

GATE_HOSTS = {"claude": ["api.anthropic.com"], "vibe": ["api.mistral.ai", "chat.mistral.ai"],
              "opencode": ["opencode.ai", "models.opencode.ai"], "ANTHROPIC_API_KEY": ["api.anthropic.com"],
              "MISTRAL_API_KEY": ["api.mistral.ai"], "OPENAI_API_KEY": ["api.openai.com"], "OPENROUTER_API_KEY": ["openrouter.ai"],
              "DEEPSEEK_API_KEY": ["api.deepseek.com"], "grok": ["cli-chat-proxy.grok.com"],
              "antigravity": ["daily-cloudcode-pa.googleapis.com", "cloudcode-pa.googleapis.com", "www.googleapis.com"]}
RENEW_HOSTS = {"claude": ["platform.claude.com"], "vibe": ["auth.mistral.ai"], "grok": ["auth.x.ai"], "antigravity": ["oauth2.googleapis.com"]}   # where a sign-in of the person's own renews itself


class Gate(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, hosts):
        super().__init__(("127.0.0.1", 0), GateDoor)
        self.hosts = frozenset(hosts)
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def handle_error(self, request, address):
        pass   # a connection that broke off


class GateDoor(BaseHTTPRequestHandler):
    timeout = 20

    def do_CONNECT(self):
        self.close_connection = True
        host, _, port = self.path.rpartition(":")
        if host.lower() not in self.server.hosts or port != "443":
            return self.send_error(403)
        try:
            out = socket.create_connection((host, 443), 20)
        except OSError:
            return self.send_error(502)
        with out:
            self.wfile.write(b"HTTP/1.1 200 OK\r\n\r\n")
            both = {self.connection: out, out: self.connection}
            for s in both:
                s.settimeout(None)
            while True:
                for s in select.select(list(both), [], [])[0]:
                    data = s.recv(65536)
                    if not data:
                        return
                    both[s].sendall(data)

    do_GET = do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = lambda self: self.send_error(403)

    def log_message(self, *a):
        pass


def barred(harness, p):
    """Why no run starts on Grok or Antigravity: "signin", nobody has signed in there, and without it they offer no model at all. "" where nothing
    is in the way. Else they are services as the others: on which a person's Mates run says its frame (`models`). `p`: whose Mate it is (runner_of)."""
    if harness not in makers.FILES or p and p["signin"] == "own" and installed(harness):
        return ""
    return "" if signed_in(harness) else "signin"


def person_run(who, p, harness, model, session, d, run, extra_env, pictures=()):
    """One run of a person's Mate: (what the keeper is asked, seconds it may take, the gate or None)."""
    own, internet = p["signin"] == "own", p["internet"] is True
    links = internet and (own or p["admin"] is True)   # the connections of an account are its owner's alone
    asked = {"who": who, "place": p["place"] or HERE}
    said, conn, _ = keeper(dict(asked, do="person"))   # with every run: the keeper and the container's users forget with each update
    conn.close()
    key = {"claude": "ANTHROPIC_API_KEY", "vibe": "MISTRAL_API_KEY"}.get(harness) or \
        ("" if opencode_free(model) else PROVIDER_KEY.get((model or "").split("/", 1)[0], ""))
    key = "" if own else key if read_keys().get(key) else ""
    by = model or "" if harness == "opencode" and p is ALONE_RECORD and not opencode_free(model) else ""   # it reaches its service by a connection, when there is one
    given, files, limit = ({}, None, RUN_TIMEOUT) if own else ({key: read_keys()[key]}, {}, RUN_TIMEOUT) if key else fresh_pass(harness, links, by)
    cmd = harness_cmd(harness, Path(said["home"], "tmp", run), d, session, model, pictures)
    env = {k: os.environ[k] for k in ("PATH", "LANG", "TZ", "VIBE_TOKEN_STORE") if k in os.environ}
    env.update(DEN_BEASTS=str(BEASTS), DEN_APP=str(APP), PWD=str(d), DISABLE_AUTOUPDATER="1", OPENCODE_DISABLE_AUTOUPDATE="1", VIBE_ENABLE_UPDATE_CHECKS="false", **makers.STILL)
    git = {"user.name": "DEN agent", "user.email": "agent@den.local", "init.defaultBranch": "main", "safe.directory": "*"}   # as entrypoint.sh sets it for den
    env["GIT_CONFIG_COUNT"] = str(len(git))
    for i, (k, v) in enumerate(git.items()):
        env[f"GIT_CONFIG_KEY_{i}"], env[f"GIT_CONFIG_VALUE_{i}"] = k, v
    env.update(extra_env or {}, **given)
    if not links:
        env.update(ENABLE_CLAUDEAI_MCP_SERVERS="false", VIBE_ENABLE_CONNECTORS="false")
    gate = None
    if harness == "opencode":
        cmd.append("--standalone")   # not by a service that a run of another Mate of this person started: that one is kept to the other one's folder
        conf = {} if internet else {"permission": {"webfetch": "deny", "websearch": "deny"}}
        if internet and settings().get("opencode_websearch"):   # what opencode_search writes into the box's own settings file
            conf = {SKILLS.OC_KEY[0]: {SKILLS.OC_KEY[1]: SKILLS.OC_VALUE}}
        env["OPENCODE_CONFIG_CONTENT"] = json.dumps(conf)
    if not internet:
        cmd += {"claude": ["--disallowedTools", "WebSearch", "WebFetch"], "vibe": ["--disabled-tools", "re:.*web_(search|fetch).*"]}.get(harness) or (makers.no_web(harness, APP) if harness in makers.FILES else [])
        gate = Gate(GATE_HOSTS[harness] + GATE_HOSTS.get(key, []) + (RENEW_HOSTS.get(harness, []) if own else []))
        for k in ("HTTPS_PROXY", "HTTP_PROXY"):
            env[k] = env[k.lower()] = f"http://127.0.0.1:{gate.server_port}"
        env["NO_PROXY"] = env["no_proxy"] = "127.0.0.1,localhost,::1"
    env.update(DEN_DOOR=open_door(who), DEN_WORD=(word := os.urandom(32).hex()))   # the Mates' door knows this run by it, until the run ends (run_harness)
    WORDS[word] = {"mate": address(d) if pair(d) else f"{p['place']}/{d.name}".lstrip("/"), "who": who, "uid": said["uid"], "hops": int(env.get("DEN_HOPS") or 0), "asked": 0, "sent": 0}
    return dict(asked, do="run", mate=d.name, program=harness, args=cmd[1:], env=env, files=files, open=internet), limit, gate


class Kept:
    """The program of a run that the keeper started, for run_program and end_run what a subprocess.Popen is to them; or a small program (Small)."""

    def __init__(self, req):
        (r0, w0), (r1, w1), (r2, w2) = [os.pipe() for _ in range(3)]
        try:
            said, self.conn, self.lines = keeper(req, [r0, w1, w2])
        except BaseException:
            for end in (w0, r1, r2):
                os.close(end)
            raise
        finally:
            for end in (r0, w1, w2):
                os.close(end)
        self.conn.settimeout(None)
        self.pid, self.uid, self.returncode, self.over = said["pid"], said.get("uid"), None, threading.Event()
        self.stdin, self.stdout, self.stderr = os.fdopen(w0, "wb"), os.fdopen(r1, "rb"), os.fdopen(r2, "rb")
        threading.Thread(target=self.watch, daemon=True).start()

    def watch(self):
        try:
            self.returncode = json.loads(self.lines.readline()).get("code", 1)
        except (OSError, ValueError):
            self.returncode = 1   # the keeper is gone
        self.conn.close()
        self.over.set()

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        if not self.over.wait(timeout):
            raise subprocess.TimeoutExpired("a run", timeout)
        return self.returncode

    def kill(self):
        """The keeper tells the run's programs to end, stops what does not, and then gives the exit code."""
        try:
            self.conn.shutdown(socket.SHUT_WR)
        except OSError:
            pass


def run_program(cmd, cwd, env, timeout, on_line=None, task="", more=None):
    """Run a program to its end. `cmd`: its command line, or for the Mate of a family's person what the keeper is asked
    (person_run). Returns (stdout, stderr, exit code); the code is None when the time ran out and
    the box stopped it. `task` is written to the program's standard input, which is then closed. The output is read
    while the program runs: every line of stdout is also handed to `on_line`, so the box can show what a run is
    doing. What is returned is the whole output, whatever on_line does with a line: a line it cannot read, or an
    error in it, changes nothing about the run or its result.
    While the run of a Mate goes (tick names the Mate for its thread, RUNNER), its program is noted under the
    Mate's name (PROCS), so that the box can end it when the person retires or deletes the Mate.
    `more`: asked when the time is over, it gives further seconds, or 0."""
    stopped_here()
    p = Kept(cmd) if isinstance(cmd, dict) else \
        subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.PIPE)
    mate = getattr(RUNNER, "mate", None)
    if mate:
        PROCS[mate] = p
    out, err = [], []

    def write_in():
        try:
            with p.stdin:
                p.stdin.write(task.encode(errors="replace"))
        except OSError:
            pass   # the program ended, or closed its input, before it had read the task

    def read_out():
        for raw in p.stdout:
            out.append(raw)
            if on_line:
                try:
                    on_line(raw.decode(errors="replace"))
                except Exception:
                    pass

    def read_err():
        for raw in p.stderr:
            err.append(raw)
    readers = [threading.Thread(target=read_out, daemon=True), threading.Thread(target=read_err, daemon=True)]
    # the task goes in from a thread of its own: a program that does not read it keeps nobody waiting
    for t in readers + [threading.Thread(target=write_in, daemon=True)]:
        t.start()
    code = None
    while timeout:
        try:
            code = p.wait(timeout=timeout)
            break
        except subprocess.TimeoutExpired:
            timeout = more() if more else 0
    if not timeout:
        p.kill()
        p.wait()
    for t in readers:
        t.join(15 if code is not None else 3)  # a child of the program may still hold the output open: do not wait for it
    if mate and PROCS.get(mate) is p:
        PROCS.pop(mate, None)
    return b"".join(out).decode(errors="replace"), b"".join(err).decode(errors="replace"), code


def claude_result(out):
    """The result object of a Claude Code run: the last line of its output that is one. A run that printed one
    JSON object alone (the call before the box read the steps) is read as that object."""
    for line in reversed((out or "").strip().splitlines()):
        if line.lstrip().startswith("{"):
            try:
                j = json.loads(line)
            except Exception:
                continue
            if isinstance(j, dict) and j.get("type") == "result":
                return j
    j = json.loads(out)
    if not isinstance(j, dict):
        raise ValueError("no result")
    return j


def shown_path(path, cwd):
    """A file's name for the page: its path inside the Mate's folder; of a file elsewhere only its own name."""
    p = "".join(ch for ch in str(path or "") if ch.isprintable()).strip()
    if not p:
        return ""
    try:
        rel = Path(os.path.normpath(os.path.join(str(cwd), p))).relative_to(Path(os.path.normpath(str(cwd)))).as_posix()
    except ValueError:
        rel = Path(p).name
    return rel if len(rel) <= 80 else "..." + rel[-77:]


TOOL_KIND = {"read": "read", "view": "read", "notebookread": "read",
             "write": "write", "edit": "write", "multiedit": "write", "patch": "write", "applypatch": "write", "notebookedit": "write",
             "bash": "run", "shell": "run", "glob": "find", "grep": "find", "list": "find", "ls": "find", "codesearch": "find",
             "webfetch": "web", "websearch": "web", "skill": "skill",
             "readfile": "read", "writefile": "write", "editfile": "write", "searchreplace": "write", "runcommand": "run", "runterminalcommand": "run",   # Grok's and Antigravity's
             "runterminalcmd": "run", "listdir": "find", "searchweb": "web", "readurlcontent": "web"}


def tool_step(tool, given, cwd):
    """One step of a program, as the page shows it: what kind of step (read, write, answer, run, commit, find, web,
    skill, or tool for anything else) and, for a file, its name. Never a command, a search word or an address."""
    kind = TOOL_KIND.get(re.sub(r"[^a-z]", "", str(tool or "").lower()), "tool")
    given = given if isinstance(given, dict) else {}
    if kind in ("read", "write"):
        name = shown_path(given.get("filePath") or given.get("file_path") or given.get("path") or given.get("Path") or given.get("target_file") or given.get("notebook_path"), cwd)
        if kind == "write" and name.startswith("talk/outbox/"):
            return {"kind": "answer"}
        return {"kind": kind, "file": name}
    if kind == "run" and re.search(r"\bgit\b[^|;&\n]*\bcommit\b", str(given.get("command") or given.get("CommandLine") or "")):
        return {"kind": "commit"}
    return {"kind": kind}


def program_steps(harness, line, cwd):
    """The steps one line of a program's output tells of while it runs. OpenCode prints an event for each tool it
    used, Claude Code a line for each of the model's turns with the tools it calls. Vibe prints nothing of the
    kind while it runs: for a Mate on Vibe the page shows the box's own steps only."""
    if not line.lstrip().startswith("{"):
        return []
    try:
        ev = json.loads(line)
    except ValueError:
        return []
    if not isinstance(ev, dict):
        return []
    if harness == "opencode" and ev.get("type") == "tool_use":
        part = ev.get("part") or {}
        return [tool_step(part.get("tool"), (part.get("state") or {}).get("input"), cwd)]
    if harness == "claude" and ev.get("type") == "assistant":
        parts = (ev.get("message") or {}).get("content") or []
        return [tool_step(c.get("name"), c.get("input"), cwd) for c in parts if isinstance(c, dict) and c.get("type") == "tool_use"]
    return [tool_step(tool, given, cwd) for tool, given in makers.tools(harness, ev)] if harness in makers.FILES else []


INPUT_CANCELLED = re.compile(r"cancell?ed a request for input", re.I)


def run_harness(harness, prompt, cwd, agent="test", session=None, extra_env=None, booked=0.0, model=None, on_step=None,
                done=None, pictures=()):
    """Run one headless turn. Returns dict(ok, text, usd, secs, run, session_id, context_tokens, window):
    the conversation's id to continue it, about how many tokens it holds now, and the model's context window.
    `usd` is the figure the program names. A continued Claude Code session names its cost summed over the whole
    session: `booked` is what earlier runs of that session named, and only the rest is written to the costs,
    whether this run went well or not. `cost` is that rest, `paid` whether it counts toward the daily limit.
    `model`: the model to ask (None: the box's choice for that service). `on_step`: called with each step the
    program's output tells of while it runs (program_steps); the run's result is read from the whole output at
    its end, as before.
    `done`: asked whether the run did what it was for (tick: every message that was open has its answer file).
    It decides one case only. OpenCode asks the person through a form before some steps (which search service it
    may use, at the first web search). A run without a person cannot answer a form: OpenCode cancels it, the
    model is told that the step failed and goes on, and at its end the program names the cancelled form in an
    error event and ends with a code that is not 0. That event is no failure of the run: when nothing else went
    wrong and the run did what it was for, it went well. When it did not, the event's words are the problem."""
    rundir = CONF / "runs" / f"{agent}-{now().strftime('%Y%m%dT%H%M%S')}-{uuid.uuid4().hex[:4]}"
    rundir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    asked, model, code = model, "", None
    person, limit, gate, cmd, longer, why = None, RUN_TIMEOUT, None, None, None, ""

    def on_line(line):
        for step in program_steps(harness, line, cwd):
            on_step(step)
    try:
        env = run_env()
        env["PWD"] = str(cwd)
        env.update(extra_env or {})
        model = (opencode_model() if harness == "opencode" else chosen_model(harness)) if asked is None else asked
        who, person = runner_of(cwd)   # through the keeper, but for the box's own tests, and where one person's Mates cannot be kept apart
        if why := barred(harness, person):
            raise NotKept(why)
        if person:
            cmd, limit, gate = person_run(who, person, harness, model, session, Path(cwd), rundir.name, extra_env, pictures)
        else:
            cmd = harness_cmd(harness, rundir, cwd, session, model, pictures)
        if person and harness == "vibe" and limit < RUN_TIMEOUT:
            longer = Longer(cmd, limit)
        out, err, code = run_program(cmd, cwd, env, longer.first if longer else limit, on_line if on_step else None, makers.task(harness, prompt), *([longer.more] if longer else []))
        ok = code == 0
        if code is None:
            err = "timed out"
    except FileNotFoundError:
        out, err, ok = "", f"{harness} is not installed yet", False
    except (NotKept, Unreadable) as e:
        out, err, ok = "", str(e), False
    finally:
        if gate:
            gate.shutdown()
            gate.server_close()
        if person and isinstance(cmd, dict):
            WORDS.pop(cmd["env"]["DEN_WORD"], None)
    secs = time.time() - t0
    usd, text, sid, ctx, window, problem = 0.0, out, None, None, None, None
    if harness == "claude":
        try:
            j = claude_result(out)
        except Exception:
            j = {}
            if out.lstrip().startswith("{") and "\n" in out.strip():  # steps and no result at their end: the run did not finish
                ok, text = False, ""
        try:
            if not j:
                raise ValueError("no result")
            text = j.get("result", out if "\n" not in out.strip() else "")
            usd = float(j.get("total_cost_usd") or 0)
            ok = ok and not j.get("is_error")
            sid = j.get("session_id")
            u = j.get("usage") or {}
            last = (u.get("iterations") or [u])[-1]  # the last model call holds the whole conversation
            ctx = sum(int(last.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens",
                                                      "cache_creation_input_tokens", "output_tokens"))
            if not u.get("iterations"):
                ctx = ctx // max(int(j.get("num_turns") or 1), 1)
            window = max([int(m.get("contextWindow") or 0) for m in (j.get("modelUsage") or {}).values()] or [0]) or None
            answered = ", ".join((j.get("modelUsage") or {}).keys())
            if answered and not model:
                seen_models({"claude": answered})
            if window and model:
                with FILES:
                    seen_models({"claude_windows": dict(seen_models().get("claude_windows") or {}, **{model: window})})
            model = answered or model
        except Exception:
            pass
    elif harness == "vibe":
        try:
            if person:   # Vibe wrote it as the person's user, in the person's home
                at = Path(cmd["args"][cmd["args"].index("--output-dir") + 1])   # <home>/tmp/<this run>
                (rundir / "export.json").write_bytes(Inside(at, "export.json").read_bytes(1 << 24))
            j = json.loads((rundir / "export.json").read_text())
            usd = float(j.get("cost_usd") or _find(j, "cost") or 0)
            sid = j.get("session_id")
            u = j.get("usage") or {}
            # input tokens are summed over the run's steps; one step's share is about the conversation's size
            ctx = int(u.get("input_tokens") or 0) // max(int(j.get("steps") or 1), 1) + int(u.get("output_tokens") or 0)
            conf = j.get("config") or {}
            if conf.get("catalog_default_model"):
                seen_models({"vibe": conf["catalog_default_model"]})
            if isinstance(conf.get("models"), dict) and conf["models"]:
                seen_models({"vibe_list": sorted(conf["models"])})
            if (j.get("error") or {}).get("message"):  # Vibe's own words for what went wrong
                problem = {"kind": "error", "message": str(j["error"]["message"])[:400], "wait_secs": None, "free": False}
                ok, text = False, problem["message"]
            model = model or conf.get("active_model") or conf.get("catalog_default_model") or ""
            window = int(((conf.get("models") or {}).get(model) or {}).get("max_context_length") or 0) or None
        except Exception:
            pass
    elif harness == "opencode":
        texts, usd, form = [], 0.0, ""
        for line in (out or "").splitlines():
            try:
                ev = json.loads(line)
            except Exception:
                continue
            if not isinstance(ev, dict):
                continue
            if ev.get("type") == "error" and INPUT_CANCELLED.search(line):  # a form no run can answer was cancelled: judged below
                e = ev.get("error") if isinstance(ev.get("error"), dict) else {}
                data = e.get("data") if isinstance(e.get("data"), dict) else {}
                form = str(e.get("message") or data.get("message") or ev.get("message") or "a request for input was cancelled")[:400]
                sid = ev.get("sessionID") or sid
                continue
            part = ev.get("part") or {}
            sid = ev.get("sessionID") or sid
            if ev.get("type") == "text" and part.get("text"):
                texts.append(part["text"])
            if ev.get("type") == "step_finish":
                usd += float(part.get("cost") or 0)
                t = part.get("tokens") or {}
                cache = t.get("cache") or {}
                ctx = sum(int(t.get(k) or 0) for k in ("input", "output", "reasoning")) + \
                    int(cache.get("read") or 0) + int(cache.get("write") or 0)
            if ev.get("type") == "error":  # the service refused: say which way, in words and not in JSON
                e = ev.get("error") or {}
                refused = e.get("type") == "provider.free-limit" or e.get("status") == 429
                # a model OpenCode lists and cannot reach: in a fresh box its first list still names models that are gone
                gone = e.get("type") == "provider.no-route" or str(e.get("message") or "").startswith("Model unavailable")
                problem = {"kind": "limit" if refused else "gone" if gone else "error", "message": str(e.get("message") or "")[:400],
                           "wait_secs": int((e.get("retryAfterMs") or 0) / 1000) or None,
                           "free": e.get("type") == "provider.free-limit"}
                ok = False
        if form and problem is None and code is not None:
            try:
                ok = ok or bool(done and done())
            except Exception:
                pass
            if ok:
                log("run", agent, "a form of OpenCode was cancelled, the run did its work:", " ".join(form.split())[:120])
            else:
                problem = {"kind": "error", "message": form, "wait_secs": None, "free": False}
        text = texts[-1] if texts else (problem["message"] if problem else out)
        window = model_window(model) if model else None
    elif why:   # nothing was started: the person reads it in words (fail_text)
        problem, text = {"kind": why, "message": "", "wait_secs": None, "free": False, "service": HARNESSES[harness]["title"]}, ""
    elif harness in makers.FILES:
        r = makers.read(harness, out)
        ok, usd, sid, ctx = ok and r["ok"], r["usd"], r["sid"], r["ctx"]
        if r["model"] and not model:
            seen_models({harness: r["model"]})
        model = model or r["model"] or _LISTS[harness]["auto"]
        window, text = known_window(harness, model), r["text"] if ok else r["error"] or (err or "").strip()[-2000:]
        if not ok and code is not None:
            problem = {"kind": "signin" if makers.SIGNED_OUT[harness].search(text[:2000]) else "error", "message": text[:400], "wait_secs": None, "free": False,
                       "service": HARNESSES[harness]["title"]}
    if not ok and harness in SUBSCRIPTION and (used := used_up(harness, text if code is not None else "", out)):
        problem = used
    usd = usd if 0 <= usd < 1e6 else 0.0   # a program's word, and "NaN" is one: no sum of the day would be a number any more
    if person and not re.fullmatch(r"\w[\w-]{0,99}", str(sid)):   # so is the conversation's name, and the next run is started with it
        sid = None
    (rundir / "stdout.txt").write_text(out or "")
    (rundir / "stderr.txt").write_text(err or "")
    cost = usd - booked if harness == "claude" and session and usd >= booked > 0 else usd
    paid = costs_money(harness, model) and not (person and person["signin"] == "own")   # the box's key is not used then
    if code is None and (longer.cut if longer else limit < RUN_TIMEOUT):   # the pass was at its end, not the run: the message stays open, and the next run has a new one (tick)
        problem = {"kind": "pass", "message": "", "wait_secs": None, "free": False}
    add_cost(agent, harness, cost, secs, ok, paid)
    if not ok and not text.strip():
        text = (err or "").strip()[-2000:]
    return {"ok": ok, "text": (text or "").strip()[-8000:], "usd": usd, "secs": round(secs), "run": rundir.relative_to(CONF / "runs").as_posix(),
            "session_id": sid, "context_tokens": ctx, "window": window, "problem": problem, "model": model,
            "cost": cost, "paid": paid}


# A subscription has an allowance: Claude's for five hours and for a week, Mistral's for a month. When it is used up, sending the
# message again helps nothing before its day (ticket 41). Claude Code tells of it in an event with the time, Vibe in words.
SUBSCRIPTION = {"claude": ("Claude", re.compile(r"hit your [\w' ]{0,40}limit|usage limit reached", re.I)), "vibe": ("Mistral", re.compile(r"usage is used up", re.I)),
                **{h: (makers.NAME[h], words) for h, words in makers.USED.items()}}


def used_up(harness, text, out):
    """The problem of a run that the service refused because the subscription is used up for now; None for any other failure.
    `until`: when it goes on, in seconds, if the program said it."""
    if not SUBSCRIPTION[harness][1].search(str(text or "")[:2000]):
        return None
    until = None
    for line in (out or "").splitlines() if harness == "claude" else ():
        with contextlib.suppress(ValueError, TypeError, AttributeError):
            info = json.loads(line)["rate_limit_info"] if '"rate_limit_event"' in line else {}
            until = float(info["resetsAt"]) if info.get("status") == "rejected" else until
    if harness == "vibe" and (m := re.search(r"resets (\d{4}-\d\d-\d\d)(?: (\d\d:\d\d))? UTC", text)):
        with contextlib.suppress(ValueError):
            until = datetime.datetime.fromisoformat(f"{m[1]}T{m[2] or '00:00'}+00:00").timestamp()
    if harness in makers.FILES:
        until = makers.until(text)
    return {"kind": "used", "message": " ".join(text.split())[:400], "wait_secs": None, "free": False, "service": SUBSCRIPTION[harness][0],
            "until": until if until and time.time() < until < time.time() + 40 * 86400 else None}


def when(until, lang=None):
    """A time as the person reads it, in the box's own time: today only the hour, else with the day."""
    at, today = datetime.datetime.fromtimestamp(until).astimezone(), datetime.datetime.now().astimezone().date()
    T, clock = FAIL[lang_code(lang)], f"{at:%H:%M}"
    return T["today"].format(time=clock) if at.date() == today else T["day"].format(time=clock, d=at.day, m=T["months"].split()[at.month - 1])


# What the person reads when a run failed. Written by the box into the answer, so in the box's language.
FAIL = {
    "de": {"limit": "Das freie Modell hat für jetzt sein Limit erreicht.{wait} Schick mir deine Nachricht dann noch "
                    "einmal. Wenn du gleich weitermachen willst, verbinde unter Einstellungen einen Dienst.",
           "busy": "Der Dienst nimmt gerade keine Anfragen mehr an.{wait} Schick mir deine Nachricht dann noch einmal.",
           "wait": " In etwa {n} Minuten geht es wieder.",
           "used": "Das Abo bei {service} ist für jetzt aufgebraucht.{until} Schick mir deine Nachricht dann noch einmal. Wenn du gleich weitermachen willst, wähle auf meiner Karte bei „Läuft auf“ einen anderen Dienst.",
           "today": " Es geht heute um {time} Uhr weiter.", "day": " Es geht am {d}. {m} um {time} Uhr weiter.",
           "signin": "Bei {service} ist noch niemand angemeldet. Melde dich unter Einstellungen bei {service} an. Schick mir deine Nachricht dann noch einmal.",
           "months": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember",
           "error": "Das hat nicht geklappt: der Lauf ist abgebrochen. Schick mir die Nachricht bitte noch einmal. "
                    "Das meldet die Box dazu:"},
    "en": {"limit": "The free model has reached its limit for now.{wait} Send me your message again then. To go on "
                    "right away, connect a service under Settings.",
           "busy": "The service is not taking requests right now.{wait} Send me your message again then.",
           "wait": " It works again in about {n} minutes.",
           "used": "The {service} subscription is used up for now.{until} Send me your message again then. To go on right away, choose another service on my card, at “Runs on”.",
           "today": " It goes on today at {time}.", "day": " It goes on again on {d} {m} at {time}.",
           "signin": "Nobody has signed in to {service} yet. Sign in under Settings, at {service}. Send me your message again then.",
           "months": "January February March April May June July August September October November December",
           "error": "That did not work: the run stopped. Please send me the message again. This is what the box reports:"},
    "fr": {"limit": "Le modèle gratuit a atteint sa limite pour le moment.{wait} Renvoyez-moi alors votre message. "
                    "Pour continuer tout de suite, connectez un service dans les Réglages.",
           "busy": "Le service n'accepte plus de demandes pour le moment.{wait} Renvoyez-moi alors votre message.",
           "wait": " Il fonctionnera de nouveau dans environ {n} minutes.",
           "used": "L'abonnement chez {service} est épuisé pour le moment.{until} Renvoyez-moi alors votre message. Pour continuer tout de suite, choisissez un autre service sur ma carte, à « Tourne sur ».",
           "today": " Il reprend aujourd'hui à {time}.", "day": " Il reprend le {d} {m} à {time}.",
           "signin": "Personne n'est encore connecté à {service}. Connectez-vous dans les Réglages, à {service}. Renvoyez-moi alors votre message.",
           "months": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre",
           "error": "Cela n'a pas fonctionné : l'exécution s'est arrêtée. Renvoyez-moi le message, s'il vous plaît. "
                    "Voici ce que la boîte signale :"},
    "es": {"limit": "El modelo gratuito ha llegado a su límite por ahora.{wait} Envíame entonces tu mensaje otra vez. "
                    "Para seguir ya, conecta un servicio en Ajustes.",
           "busy": "El servicio no acepta más peticiones por ahora.{wait} Envíame entonces tu mensaje otra vez.",
           "wait": " Volverá a funcionar en unos {n} minutos.",
           "used": "La suscripción de {service} está agotada por ahora.{until} Envíame entonces tu mensaje otra vez. Para seguir ya, elige otro servicio en mi tarjeta, en «Funciona con».",
           "today": " Vuelve hoy a las {time}.", "day": " Vuelve el {d} de {m} a las {time}.",
           "signin": "Todavía nadie ha iniciado sesión en {service}. Inicia sesión en Ajustes, en {service}. Envíame entonces tu mensaje otra vez.",
           "months": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre",
           "error": "No ha funcionado: la ejecución se ha parado. Envíame el mensaje otra vez, por favor. "
                    "Esto es lo que indica la caja:"},
    "it": {"limit": "Il modello gratuito per ora ha raggiunto il suo limite.{wait} Più tardi mandami di nuovo il messaggio. "
                    "Per continuare subito, collega un servizio in Impostazioni.",
           "busy": "Il servizio per ora non accetta altre richieste.{wait} Più tardi mandami di nuovo il messaggio.",
           "wait": " Riprende tra circa {n} min.",
           "used": "L'abbonamento a {service} per ora è esaurito.{until} Più tardi mandami di nuovo il messaggio. Per continuare subito, scegli un altro servizio sulla mia scheda, in «Gira su».",
           "today": " Riprende oggi alle {time}.", "day": " Riprende il {d} {m} alle {time}.",
           "signin": "Nessuno ha ancora fatto l'accesso a {service}. Accedi in Impostazioni, a {service}. Poi mandami di nuovo il messaggio.",
           "months": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre",
           "error": "Non ha funzionato: il lavoro si è interrotto. Mandami di nuovo il messaggio, per favore. "
                    "Ecco che cosa segnala la scatola:"},
}


# What stands as the answer when the person stopped the run.
HALT_TEXT = {"de": "Gestoppt. Schreib mir wieder, wenn es weitergehen soll.", "en": "Stopped. Write to me again when you want to go on.",
             "fr": "Arrêté. Écrivez-moi de nouveau quand vous voulez continuer.", "es": "Detenido. Escríbeme otra vez cuando quieras seguir.",
             "it": "Fermato. Scrivimi di nuovo quando vuoi continuare."}


def lang_code(lang):
    """de, fr, es, it or en for the name or the code of a language; English where the box has none."""
    w = str(lang or "").strip().lower()
    return next((c for c, starts in (("de", ("de", "ger")), ("fr", ("fr",)), ("es", ("es", "sp")), ("it", ("it",))) if w.startswith(starts)), "en")


def lang_of(d):
    """The language a Mate's person chose, in a family; in a room the one of whoever writes there; else the box's."""
    if two := pair(d):
        return (persons().get(two[1]) or {}).get("language") or settings().get("language")
    return next((p.get("language") for p in persons().values() if p["place"] == d.parent.name), None) or settings().get("language")


def halt_text(lang=None):
    return HALT_TEXT[lang_code(lang)] + "\n"


def fail_text(r, lang=None):
    """The answer the box writes for a run that failed, in the box's language (English where it has none)."""
    T = FAIL[lang_code(lang)]
    pr = r.get("problem") or {}
    if pr.get("kind") == "limit":
        wait = T["wait"].format(n=max(1, round(pr["wait_secs"] / 60))) if pr.get("wait_secs") else ""
        return T["limit" if pr.get("free") else "busy"].format(wait=wait) + "\n"
    if pr.get("kind") == "used":
        return T["used"].format(service=pr["service"], until=when(pr["until"], lang) if pr.get("until") else "") + "\n"
    if pr.get("kind") == "signin":
        return T["signin"].format(service=pr["service"]) + "\n"
    return T["error"] + "\n\n" + (r.get("text") or "").strip()[-1500:] + "\n"


def _find(obj, key):
    """First number under a key that contains `key` (export.json layouts differ by version)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if key in k.lower() and isinstance(v, (int, float)):
                return v
        for v in obj.values():
            r = _find(v, key)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = _find(v, key)
            if r is not None:
                return r
    return None


def installed(harness):
    return shutil.which(HARNESSES[harness]["bin"]) is not None


def signed_in(harness):
    """Best effort; None = unknown (use the test button)."""
    h = HARNESSES[harness]
    if not installed(harness):
        return False
    if harness == "claude" and read_keys().get("ANTHROPIC_API_KEY"):
        return True
    if harness == "vibe":
        if read_keys().get("MISTRAL_API_KEY") or (HOME / ".vibe" / "oidc_tokens.json").exists():
            return True   # a key, or the file Vibe keeps after a sign-in (the box only looks whether it is there)
        return None
    if harness in makers.FILES:
        return makers.signed_in(harness, HOME)   # so too here; without one none of its models can be asked
    if harness == "opencode":
        return True if any(x["service"] == "opencode" for x in opencode_signed(False)) else None
    if not h["status"]:
        return None
    try:
        p = subprocess.run(h["status"], capture_output=True, text=True, timeout=20, env=run_env(),
                           stdin=subprocess.DEVNULL)
        t = (p.stdout + p.stderr).lower()
        if harness == "claude":
            return p.returncode == 0 and "not logged in" not in t and '"loggedin": false' not in t
    except Exception:
        return None
    return None


# OpenCode offers a sign-in to many services. The page has the one to OpenCode's own account (the owner's word of 2026-12-27). What was connected
# through OpenCode before, ChatGPT or GitHub Copilot, is not cut off: the Mates go on with it as they did, the card says that this way
# is no longer offered, and the person takes it away there (opencode_part).
_OC_SIGNED = {"at": 0.0, "list": []}
OC_NAMES = {"openai": "ChatGPT", "github-copilot": "GitHub Copilot", "xai": "Grok"}


def opencode_signed(refresh=True):
    """What OpenCode is signed in to, by its own command: [{id, service, name}], never a secret."""
    if refresh and time.time() - _OC_SIGNED["at"] > 6 * 3600:
        _OC_SIGNED["at"] = time.time() - 6 * 3600 + 120  # on failure: try again in two minutes
        with contextlib.suppress(OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError):
            p = subprocess.run(["opencode", "auth", "export"], capture_output=True, text=True, timeout=60, env=run_env(), cwd=str(CONF), stdin=subprocess.DEVNULL)
            found = [(str(x["id"]), str(x["integrationID"]), x["value"].get("type")) for x in json.loads(p.stdout)] if not p.returncode else None
            if found is not None:
                _OC_SIGNED.update(at=time.time(), list=[{"id": i, "service": s, "name": OC_NAMES.get(s, s) if kind == "oauth" else s} for i, s, kind in found])
    return list(_OC_SIGNED["list"])


def opencode_part(id_):
    """Take away one of those. A model of that service that was chosen for all Mates is chosen no more: the box takes a free one again.
    A Mate with a model of its own there keeps the choice, and follows the service meanwhile, as when a service drops a model."""
    x = next((x for x in opencode_signed() if x["id"] == id_ and x["service"] != "opencode"), None)
    if not x:
        return False
    subprocess.run(["opencode", "auth", "logout", x["service"], id_], capture_output=True, timeout=60, env=run_env(), cwd=str(CONF), stdin=subprocess.DEVNULL)
    lists_anew()
    if any(y["id"] == id_ for y in opencode_signed()):
        return False
    if (settings().get("opencode_model") or "").startswith(x["service"] + "/") and not read_keys().get(PROVIDER_KEY.get(x["service"], "")):
        save_settings({"opencode_model": ""})
    log("OpenCode is no longer connected to", x["name"])
    return True


TESTS = {}


def start_test(harness):
    TESTS[harness] = {"running": True, "started": time.time()}

    def go():
        d = CONF / "testdir"
        d.mkdir(parents=True, exist_ok=True)
        r = run_harness(harness, TEST_PROMPT, d, agent=f"test-{harness}")
        TESTS[harness] = {"running": False, **r}
    threading.Thread(target=go, daemon=True).start()


# ---------- sign-in terminals ----------

COLS, ROWS = 110, 34

# Autopilot: (text on the screen, key to press). Each rule fires once per new screen. It clicks through the
# harnesses' welcome and menu screens up to the point where the person has to act (a link, a code).
AUTOPILOT = {
    "vibe": [("Enter continue", "Enter"), ("Select your preferred theme", "Enter"),
             ("> │ Sign in with a device code", "Enter"), ("Where do you sign in?", "Enter")],
}


def tmux(*args, **kw):
    return subprocess.run(["tmux", *args], capture_output=True, text=True, timeout=15, **kw)


class Term:
    """A sign-in program running in its own tmux session, so full-screen programs render to readable text."""

    def __init__(self, harness, argv):
        self.s, self.told = f"den-login-{harness}", False
        self.pilot = AUTOPILOT.get(harness, [])
        tmux("kill-session", "-t", self.s)
        inner = " ".join(_q(a) for a in argv)
        cmd = f'env BROWSER=echo {inner}; code=$?; echo; echo "[den: finished with code $code]"; sleep 86400'
        tmux("new-session", "-d", "-s", self.s, "-x", str(COLS), "-y", str(ROWS), "-c", str(HOME), "bash", "-c", cmd,
             env=dict(run_env(), TERM="xterm-256color"))
        threading.Thread(target=self._autopilot, daemon=True).start()

    def screen(self):
        p = tmux("capture-pane", "-p", "-J", "-t", self.s)
        return p.stdout if p.returncode == 0 else ""

    def _autopilot(self):
        fired, last = set(), ""
        for _ in range(180):
            time.sleep(1)
            scr = self.screen()
            if not scr or "[den: finished" in scr:
                return
            if scr == last:
                continue
            last = scr
            for i, (pat, key) in enumerate(self.pilot):
                if i not in fired and pat in scr:
                    fired.add(i)
                    if key.startswith("type:"):
                        self.write(key[5:])
                        time.sleep(0.8)
                        self.key("Enter")
                    else:
                        self.key(key)
                    break

    def write(self, text):
        """Literal text; a trailing \r presses Enter."""
        enter = text.endswith("\r")
        text = text.rstrip("\r")
        if text:
            tmux("send-keys", "-t", self.s, "-l", text)
        if enter:
            tmux("send-keys", "-t", self.s, "Enter")

    def key(self, name):
        if name in ("Enter", "Up", "Down", "Escape", "Tab", "C-c", "y", "n", "c", "m"):
            tmux("send-keys", "-t", self.s, name)

    def stop(self):
        tmux("kill-session", "-t", self.s)

    @property
    def alive(self):
        scr = self.screen()
        return bool(scr) and "[den: finished" not in scr

    def view(self, since=0):
        scr = self.screen()
        m = re.search(r"\[den: finished with code (\d+)\]", scr)
        urls = []
        for u in URL.findall(scr):
            u = u.rstrip(".,);]│ ")
            if u not in urls:
                urls.append(u)
        return {"screen": scr.rstrip(), "urls": urls[-4:], "alive": bool(scr) and not m,
                "code": int(m.group(1)) if m else None}


def _q(a):
    return "'" + a.replace("'", "'\\''") + "'"


TERMS = {}


# ---------- agents ----------

# A Mate's address is its name in the server: `schule`, and in a family `@Tom/schule`, its path below DENMATES. Two
# persons may each have a `schule`. What the box keeps or runs of a Mate goes by it: its run, its conversation, its costs,
# what it was told, its pages. In a family, and wherever its runs are another user's (apart), a Mate's folder is an Inside, not a Path: no link is followed there, no file
# is read without a bound (server/inside.py). So what works with a Mate's folder uses the methods both have.

MESSAGES_MAX = 400   # of a person's Mate the newest messages are looked at
TALK_MAX = 200_000   # bytes of a message or an answer that are read there
MESSAGE = re.compile(r"[\w-][\w.-]{0,79}\.md", re.A)   # a message's name, as post_message, den-send and the box make it


def tops():
    """The folders in which Mates lie: DENMATES, and in a family each person's folder in it."""
    all_of = persons()
    return [Inside(BEASTS), *(Inside(BEASTS, p["place"]) for p in all_of.values())] if all_of or apart() else [BEASTS]


def lies(address):
    """The one place that turns a Mate's address into where it lies: (the folder it lies in, its name there). It takes
    `schule`, in a family also `@Tom/schule` and the room of p3 there, `@Tom/schule~p3`, and nothing else, for a request may name
    anything: (None, "") then."""
    m = re.fullmatch(f"(?:({MARK}[^/]+)/)?({AWAY.MATE})(?:{GUEST}(p0|p[1-9][0-9]?))?", address) if isinstance(address, str) else None
    if m and m[3]:
        top = room_top(m[1], m[3])
        return (top, m[2]) if top else (None, "")
    top = next((t for t in tops() if t == (BEASTS / m[1] if m[1] else BEASTS)), None) if m else None
    return (top, m[2]) if top else (None, "")


def housed(d):
    """Is this the folder of a family's Mate? It is an Inside, and so is that of a Mate whose one person lives alone (apart)."""
    return isinstance(d, Inside) and (d.parent.name.startswith(MARK) or bool(pair(d)))


def address(d):
    """The address of the Mate whose folder this is."""
    if two := pair(d):
        return f"{(everybody().get(two[0]) or {'place': MARK})['place']}/{d.name}{GUEST}{two[1]}"
    return f"{d.parent.name}/{d.name}" if housed(d) else d.name


def same_person(a, b):
    """Do these two Mates belong to the same person?"""
    return a.rpartition("/")[0] == b.rpartition("/")[0]


def begins(p, n, errors=None):
    """A small file of a Mate as text; in a person's folder only its beginning, n bytes, and "" where it cannot be read."""
    if not isinstance(p, Inside):
        return p.read_text(errors=errors)
    try:
        return p.head(n).decode("utf-8", "replace")
    except OSError:
        return ""


def messages(d, most=MESSAGES_MAX):
    """The messages in a Mate's inbox, the oldest first; in a person's folder the newest `most` of them."""
    inbox = d / "talk" / "inbox"
    if not isinstance(d, Inside):
        return sorted(inbox.glob("*.md"))
    try:
        return [inbox / m for m in sorted(filter(MESSAGE.fullmatch, inbox.names()))[-most:]]
    except OSError:
        return []


def beast_conf(d):
    conf = {"harness": "claude", "loop": True}
    p = d / "beast.toml"
    if p.exists():
        for line in begins(p, 10_000).splitlines():
            m = re.match(r'\s*(\w+)\s*=\s*"?([^"]*)"?\s*$', line)
            if m:
                k, v = m.groups()
                conf[k] = (v == "true") if v in ("true", "false") else v
    if isinstance(d, Inside) and conf["harness"] not in HARNESSES:   # a person's Mate can write into this file what it likes
        conf["harness"] = "claude"
    return conf


def write_conf(d, c):
    lines = [f'harness = "{c["harness"]}"', f'loop = {"true" if c["loop"] else "false"}']
    lines += [f'{k} = "{v}"' for k, v in c.items() if k not in ("harness", "loop")]
    write_file(d / "beast.toml", "\n".join(lines) + "\n")


def set_loop(d, on):
    with FILES:
        c = beast_conf(d)
        c["loop"] = on
        write_conf(d, c)


def set_harness(d, harness):
    with FILES:
        c = beast_conf(d)
        if c.get("harness") != harness:
            c.pop("model", None)  # a model of its own belongs to the program it was chosen for: on another one the Mate follows the service
        c["harness"] = harness
        write_conf(d, c)
    session_file(address(d)).unlink(missing_ok=True)
    role = d / "ROLE.md"
    if role.exists():
        write_file(role, re.sub(r"(?m)^Harness: .*$", f"Harness: {harness}", role.read_text(errors="surrogateescape")))


def set_model(d, model):
    """Set a Mate's own model, or clear it ("": the Mate follows its service again). Only a model its service
    offers now can be set. Another model starts the Mate's conversation fresh, as another model of a service does.
    False when the model cannot be set."""
    model = str(model or "").strip()[:120]
    with FILES:
        c = beast_conf(d)
        if model == str(c.get("model") or ""):
            return True
        if model:
            h = c.get("harness")
            if not re.fullmatch(MODEL_NAME, model) or model not in [m for m in listed(h) if not too_small(h, m)]:
                return False
            c["model"] = model
        else:
            c.pop("model", None)
        write_conf(d, c)
    session_file(address(d)).unlink(missing_ok=True)
    return True


def open_messages(d):
    inbox, outbox = d / "talk" / "inbox", d / "talk" / "outbox"
    if not inbox.is_dir():
        return []
    return [p.name for p in messages(d) if not (outbox / p.name).exists()]


RUNS = {}  # agent -> dict(running, last, now): the last run that ended, and what the run that is going is doing
STEPS = threading.Lock()   # a run's steps come from several threads: the run itself, the program's output, the look for the answer
STEPS_KEEP, STEPS_SHOWN = 40, 3   # steps kept of a run; of them the page gets the box's own last three and the program's last three
BOX_STEPS = ("ask", "limit", "slow", "again", "pass")
# A Mate the person retires, brings back or deletes (ticket 24; mate_away below). While that goes on the Mate is
# named in MOVING, and nothing of the box writes into its folder or starts a run for it: a folder that moves must
# not be made anew by a write that comes a moment late.
GATE = threading.RLock()   # held where the box starts a run or writes into a Mate's folder for the page, and where MOVING changes
MOVING = {}                # Mate -> "retire", "restore", "delete" or "anew", from the request's start to its end
ENDING = set()             # Mates whose run is being ended because the person stops it, or retires or deletes them (end_run, tick)
HALTED = {}                # those of them whose run the person stopped with the button (halt) -> the messages open at that moment: they get an answer, HALT_TEXT
PROCS = {}                 # Mate -> the program of the run that is going (run_program)
RUNNER = threading.local() # .mate: the Mate whose run this thread is making (tick sets it; a test of a service has none)
END_TERM, END_WAIT = 6, 30   # seconds a run's programs get to end by themselves; seconds until the box gives up waiting for the run


def run_begin(name):
    """A run starts: from now on the box notes what it is doing, for the page."""
    with STEPS:
        RUNS[name] = {"running": True, "last": (RUNS.get(name) or {}).get("last"),
                      "now": {"t0": time.time(), "since": now().isoformat(timespec="seconds"), "model": "", "free": False,
                              "fresh": None, "waits": "", "steps": []}}


def run_waits(harness):
    """The run of this thread waits for the box's sign-in of this program, before the program is started; "" when it is there.
    Said once: the page then says so in place of "working"."""
    name = getattr(RUNNER, "mate", None)
    now_ = (RUNS.get(name) or {}).get("now") if name else None
    if not now_ or (now_.get("waits") or "") == harness:
        return
    if harness:
        return run_step(name, "pass", head={"waits": harness}, svc=harness)
    with STEPS:
        cur = RUNS.get(name) or {}
        if cur.get("now"):
            RUNS[name] = dict(cur, now=dict(cur["now"], waits=""))


def run_step(name, kind, head=None, **what):
    """Note one step of the run that is going. Nothing is changed in place: the page's requests read the record
    from other threads, so each step puts a new record there. The same step again counts up (n) in place of a new
    line. `head`: what is true of the run from this step on (the model asked, fresh or continued)."""
    with STEPS:
        cur = RUNS.get(name) or {}
        rec = cur.get("now")
        if not rec:
            return
        steps = list(rec.get("steps") or [])
        step = dict(what, kind=kind)
        if steps and {k: v for k, v in steps[-1].items() if k not in ("t", "n")} == step:
            steps[-1] = dict(steps[-1], n=int(steps[-1].get("n") or 1) + 1)
        else:
            steps.append(dict(step, t=round(time.time() - rec["t0"])))
        RUNS[name] = dict(cur, now=dict(rec, **(head or {}), steps=steps[-STEPS_KEEP:]))


def run_view(name):
    """What a running Mate is doing, as the page gets it: since when, the seconds so far, the model asked, whether
    the conversation is new, for which program's sign-in it still waits (waits, "" when it does not), and the last
    steps. Each step: t (seconds into the run), kind, and what belongs to it.
    The box's own steps: ask (model, svc, free, fresh), limit (model, until), slow (model, secs), again, pass (svc). The
    program's steps as far as its output tells them (program_steps). Of each of the two the last three are
    given, in the order they happened: which model is asked stays in sight however many files a program reads.
    None when no run is going."""
    r = RUNS.get(name) or {}
    rec = r.get("now")
    if not (r.get("running") and rec):
        return None
    steps = rec.get("steps") or []
    box = [i for i, x in enumerate(steps) if x.get("kind") in BOX_STEPS][-STEPS_SHOWN:]
    prog = [i for i, x in enumerate(steps) if x.get("kind") not in BOX_STEPS][-STEPS_SHOWN:]
    return {"since": rec["since"], "secs": max(0, round(time.time() - rec["t0"])), "model": rec.get("model") or "",
            "free": bool(rec.get("free")), "fresh": rec.get("fresh"), "waits": rec.get("waits") or "", "steps": [steps[i] for i in sorted(box + prog)]}


# A Mate's question to the person (ticket 15). A Mate that cannot go on without the person's answer ends its answer
# file with one line that begins with the mark QUESTION: and holds the question (template/AGENTS.md, the skill
# tick). The mark has this one form in every language, and it alone makes a question: an answer without it holds
# none, however its last sentence ends. A polite "what can I do for you?" is no question a Mate waits on.
# The box reads the last line that begins with the mark: the question is the rest of that line and whatever
# follows it to the end of the file; marked lines that stand directly above it belong to it. Around the mark may
# stand what a model likes to put around a word (**, _, `, >, #, a list's dash). The page never gets the mark: it
# gets the answer without the question, and the question's words beside it (talk).
ASK_MARK = "QUESTION:"
_ASK = re.compile(r"[ \t>*_`#-]*" + ASK_MARK)
ASK_KEEP, ASK_CARD = 1200, 160   # characters of a question that are kept; of them a card shows this many


def split_answer(text):
    """An answer file as (what stands before the question, the question's words). ("<the text as it is>", "")
    when it holds no question."""
    text = str(text or "")
    lines = text.splitlines()
    marks = {i for i, ln in enumerate(lines) if _ASK.match(ln)}
    if not marks:
        return text, ""
    first = max(marks)
    while True:  # marked lines directly above belong to the same question
        above = next((i for i in range(first - 1, -1, -1) if lines[i].strip()), None)
        if above is None or above not in marks:
            break
        first = above
    plain = lambda i: lines[i][_ASK.match(lines[i]).end():].strip(" \t*_`") if i in marks else lines[i]   # a line without the mark
    question = "\n".join(w for w in (plain(i).strip() for i in range(first, len(lines))) if w)[:ASK_KEEP].strip()
    body = "\n".join(plain(i) for i in range(first)).rstrip()
    return body + "\n" if body else "", question


def cut(text, n):
    """A text on one line, at most n characters long: cut at a word, with three dots where something was left out."""
    s = " ".join(str(text or "").split())
    if len(s) <= n:
        return s
    head = s[:n - 4]
    if " " in head[n // 2:]:
        head = head[:head.rindex(" ")]
    return head.rstrip(" ,;:.") + " ..."


def asks(d):
    """The question this Mate has for the person (question_in). Where it wrote none and one of its routines stands at a step that needs
    the person's word, the step's title is the question, with `routine`: a Mate that forgets the mark is not left waiting unseen."""
    if found := question_in(d):
        return found
    try:
        g = next((g for g in ROUTINE.going(d) if ROUTINE.turn(g)["kind"] in ("ask", "yes")), None)
        if g and not open_messages(d):
            text, newest = f"{g['title']}: {ROUTINE.turn(g)['title']}", messages(d)     # none in a window that was just emptied
            return {"id": newest[-1].stem if newest else "", "text": text, "short": cut(text, ASK_CARD), "routine": g["name"]}
    except Exception:
        pass
    return None


def question_in(d):
    """The question that this Mate's answers hold and that the person has not answered: dict(id, text, short), or
    None. id: the message whose answer holds it; text: the question's words; short: the same for a card.
    The box looks at the answers the person reads, the newest first: answers to the person, and answers to what
    another Mate sent back or the box itself wrote. An answer to another Mate's question goes to that Mate and is
    passed over. A message of the person that has no answer yet means the person wrote last: no question is open
    then, also before the Mate has answered. An answer to the person without the mark ends the search: what was
    asked before it, the person has answered."""
    outbox = d / "talk" / "outbox"
    try:
        newest = sorted(messages(d), key=lambda p: (p.name[:16], p.stat().st_mtime_ns), reverse=True)
        for q in newest[:30]:
            head = head_of(d, q.name)
            if head.get("from") and head["from"] != "box" and not head.get("re"):
                continue  # another Mate asks: the answer goes to that Mate
            a = outbox / q.name
            if not a.exists():
                if head:
                    continue  # not answered yet, and not written by the person
                return None  # the person wrote last
            question = split_answer(letter(a))[1]
            if question:
                return {"id": q.stem, "text": question, "short": cut(question, ASK_CARD)}
            if not head:
                return None  # the newest answer to the person holds no question
    except Exception:
        pass
    return None


def mate_state(d, harness, loop, busy, opened, last, cap=None, wait=None, paid=None):
    """The one rule for what a Mate is doing. The page shows this on the card, in the picture, in the chat and on
    the service's card, and the helper's report names it. In this order:
      frame    in a family: nothing its person's frame lets it run on is offered here (runs_on)
      day      in a family: a message waits, since the messages of the day are used up (payer, lay_held)
      limit    the daily limit is reached and a run of this Mate would cost money
      wait     it runs on the free models and every one of them pauses (free_wait_until says until when)
      work     a run is going, or a message is open and the next look of the loop starts one
      need     it has a question for the person: its answer ends with the mark for one (asks), and the person
               has not written since
      rest     nothing to do (hold "update": a message is open and waits for the programs' update to end)
      pause    the person stopped it
      problem  its last run failed
    A Mate the person stopped is not said to wait for anything: it does not go on by itself.
    cap, wait and paid are handed in by a caller that has them already: over_cap(); until when the free models
    pause if this Mate runs on them (0 if not); whether a run of this Mate costs money. Left out, they are worked
    out here, with the Mate's own model where it has one (mate_model).
    Returns the state and what a resting Mate with an open message holds for (None or "update")."""
    failed = bool(last and last.get("ok") is False)
    hold = None
    if not busy and loop and housed(d):
        if not runs_on(d)[1]:
            return "frame", hold
        if opened and not payer(address(d), open_messages(d)) or not opened and any(k.rpartition("/")[0] == address(d) for k in kept(HELD)):
            return "day", hold
    if not busy and loop:
        model = mate_model(d, harness)["model"] if paid is None or wait is None else ""
        if (over_cap() if cap is None else cap) and (costs_money(harness, model or None) if paid is None else paid):
            return "limit", hold
        if harness == "opencode" and ((free_wait_until() if not model else 0) if wait is None else wait):
            return "wait", hold
    if busy or (loop and opened and not UPDATE["running"]):
        return "work", hold
    if not opened and not failed and asks(d):
        return "need", hold
    if loop and not failed:
        return "rest", "update" if opened else None
    if not loop:
        return "pause", hold
    return "problem", "update" if opened else None


def job_line(d):
    """A Mate's job for the page: the first sentence under "## Job" in its role, at most 200 characters."""
    role = ""
    try:
        m = re.search(r"## Job\s*\n+(.+?)(\n\n|\n#|$)", begins(d / "ROLE.md", 20_000), re.S)
        role = m.group(1).strip() if m else ""
    except Exception:
        pass
    return (re.split(r"(?<=[.!?])\s", role, 1)[0])[:200]


def mate_folders(whose=None):
    """The folders of the Mates of the box: every folder beside the box's own (the archive of the retired, what all Mates
    know about the person, what all Mates share) that holds an AGENTS.md. A Mate that rests in the archive is none: it
    is in no list, gets no run, and counts for nothing (retired() lists those for the page). In a family those that the
    box's own list names (mates). `whose`: only the Mates of the person with this folder."""
    if persons():
        found = [Inside(BEASTS, *a.split("/")) for a in listed_mates(whose)]
    else:
        top = tops()[0]
        found = [top / d.name for d in sorted(BEASTS.iterdir())] if BEASTS.is_dir() else []
    return [d for d in found if d.name not in (AWAY.ARCHIVE, KNOW.FOLDER, SKILLS.FOLDER) and (d / "AGENTS.md").exists()]


def listed_mates(whose=None):
    """The addresses of a family's Mates, here or in the archive, in order: those of the persons who live here, or of the one
    with this folder; of each at most so many (MATES_MAX)."""
    known = sorted(mates())
    return [a for p in persons().values() if whose in (None, p["place"]) for a in [a for a in known if a.startswith(p["place"] + "/")][:MATES_MAX]]


def agents(whose=None):
    """The Mates of the box (mate_folders), each with what the page shows of it. Its name is its address."""
    out = []
    if not BEASTS.is_dir():
        return out
    cap, free_wait, set_ = over_cap(), free_wait_until(), mates()
    doors = {a: door_of(a) for a in listed_mates()} if set_ else {}   # each looked up once, for many are held against many
    wrote = [n.partition(GUEST) for n in rooms()] if set_ else []
    both = lambda a, b: a != b and "none" not in (doors[a], doors[b]) and (same_person(a, b) or doors[a] == doors[b] == "all" and knows_of(b, a))   # may_talk
    for d in mate_folders(whose):
        name, c = address(d), beast_conf(d)
        mine, (harness, on) = mate_model(d, c["harness"], c), runs_on(d, c)
        asked = lambda m: "" if m["lost"] else m["own"]
        model = (on or mine)["model"]
        paid = costs_money(harness, model or None)   # with the Mate's own model where it has one
        wait = free_wait if harness == "opencode" and not model else None   # only a Mate on the free models waits for them
        r = RUNS.get(name, {})
        opened, busy = len(open_messages(d)), bool(r.get("running"))
        state, hold = mate_state(d, harness, bool(c["loop"]), busy, opened, r.get("last"), cap, wait or 0, paid)
        out.append({"name": name, "harness": c["harness"], "loop": bool(c["loop"]), "job": job_line(d),
                    "moving": MOVING.get(name),  # "retire" or "delete" while the person's request for it is under way
                    "open": opened, "busy": busy, "last": r.get("last"), "state": state, "hold": hold,
                    "until": datetime.datetime.fromtimestamp(wait, datetime.timezone.utc).isoformat(timespec="seconds")
                    if state == "wait" and wait else None,  # the free models' pause, as the service guesses it
                    "model": (r.get("last") or {}).get("model") or "",
                    # its own model (None: it follows its service); lost: the service does not list it now and the
                    # Mate follows the service meanwhile; small: it holds less than the box's minimum
                    "mine": {"model": mine["own"], "lost": mine["lost"], "small": mine["small"]} if mine["own"] else None,
                    "question": asks(d),  # what it asks the person and the person has not answered: id, text, short
                    "routines": routines_now(d, busy or bool(opened)),   # those that are going, each with its steps and the one it is at
                    "paid": paid,
                    "waits_free": bool(harness == "opencode" and opened and wait),
                    "now": run_view(name),  # what the run that is going is doing; None when none is
                    "session": {k: (load_session(name) or {}).get(k) for k in ("context_tokens", "window", "limit", "runs")},
                    # in a family: door, seen, pages, as its person set them; whether everybody writes to it (common); the program and
                    # model it runs on instead, when its frame does not name what it is set to; whom it writes to now, of those it may know;
                    # guests: who else wrote to it, each in a room of its own
                    **(dict(set_[name], guests=[w for a, _, w in wrote if a == name], common=common(name), talks=[a for a in doors if both(a, name)],
                            instead={"harness": harness, "model": on["own"]} if on and (harness, asked(on)) != (c["harness"], asked(mine)) else None) if set_ else {})})
    return out


def mate_now(d):
    """One Mate for its conversation on the page, which asks every second while a message waits: its state by the
    one rule (mate_state), until when it waits, what its run is doing, and the question it has for the person."""
    c, r = beast_conf(d), RUNS.get(address(d), {})
    opened, busy = len(open_messages(d)), bool(r.get("running"))
    harness, on = runs_on(d, c)
    model = (on or {"model": ""})["model"]
    wait = free_wait_until() if harness == "opencode" and not model else None
    state, hold = mate_state(d, harness, bool(c["loop"]), busy, opened, r.get("last"), None, wait or 0,
                             costs_money(harness, model or None))
    return {"state": state, "hold": hold, "busy": busy, "open": opened, "now": run_view(address(d)), "question": asks(d), "routines": routines_now(d, busy or bool(opened)),
            "eyes": mate_eyes(harness, model),
            "until": datetime.datetime.fromtimestamp(wait, datetime.timezone.utc).isoformat(timespec="seconds")
            if state == "wait" and wait else None}


def agent_dir(name):
    """The folder of the Mate of this address, or None (lies)."""
    top, mate = lies(name)
    return top / mate if top and ours(name) and (top / mate / "AGENTS.md").exists() else None


def ours(name):
    """Is this a Mate, and not a folder that a run made by itself? Only a family has a list of them (mates). A room is there as long as its Mate is."""
    return not persons() or (name in mates() if GUEST not in name else agent_dir(the_mate(name)) is not None)


CONTINUE_PROMPT = ("New messages are waiting in talk/inbox/. Follow .agents/skills/tick/SKILL.md again: answer every "
                   "open message by writing talk/outbox/<same file name>, then update STATE.md and commit.")
MAX_HOPS = int(os.environ.get("DEN_MAX_HOPS", "6"))


def session_file(name):
    return CONF / "sessions" / f"{name}.json"


def load_session(name):
    try:
        return json.loads(session_file(name).read_text())
    except Exception:
        return None


def refresh_limit(window):
    """Tokens after which an agent's conversation starts fresh: the person's setting, never above half the
    model's context window (a conversation that fills the window gets cut by the harness, and facts are lost)."""
    limit = int(settings().get("refresh_tokens") or REFRESH_DEFAULT)
    return min(limit, window // 2) if window else limit


def head_lines(text):
    """The header lines a message's text begins with, and the text behind them: ({from, re, hops}, words)."""
    head, lines = {}, text.splitlines(True)
    for line in lines[:4]:
        m = re.match(r"(From|Re|Hops): (.+)$", line)
        if not m:
            break
        head[m.group(1).lower()] = m.group(2).strip()
    return head, "".join(lines[len(head):]).lstrip("\r\n") if head else text


def message_head(path):
    """Header lines of a message between helpers: From, Re, Hops. A message from the person has none."""
    try:
        return head_lines(begins(path, 4000, "replace"))[0]
    except Exception:
        return {}


# What the box hands a Mate with its task, so that the Mate spends no round on finding and reading it.
# - A run that continues a conversation is handed the oldest open message: its file name, who wrote it, its text;
#   and what changed in the file all Mates share since this Mate last had it (know_news below), nothing when
#   nothing changed.
# - A run that starts a new conversation is handed, besides the message, the Mate's own files that the skill tick
#   has it read first (HAND_FILES), but only on a program where that was measured to help (HAND_FRESH). On the
#   others the fresh start keeps the plain task (TICK_PROMPT) and the Mate reads step by step.
# Every part has a limit in characters, so the task cannot grow with a file or a message; a part that was cut
# says so in its last line and names the file with the rest.
# Why not on every program: measured with tests/time_answer.py on 2026-12-24, "hallo" to a new concierge, one run
# each. Claude Code: the answer after 6.5 s in place of 14.8 s (three turns in place of five). OpenCode on a free
# model that thinks before each step (flint-v1.1-free; the tested free models were at their limit): with the
# plain task the answer came after 20 and 26 s in five and six small rounds. With the files handed over, or named
# to be read in one go (four ways of saying it), the rounds before the answer fell to between none and five, and
# the answer came after 49 to 105 s: the model thought for up to 4,400 tokens before a single step. One run varies
# much from the next there (a third run of the plain task took 71 s), so this is where the measures point, not a
# proof. A continued run with the message handed over: 11.5 s in place of 21.3 s on that model, 4.6 in place of
# 8.4 s on Claude Code. Vibe was not measured: its fresh start keeps the plain task.
HAND_MESSAGE = 6000
HAND_FILES = [("ROLE.md", 4000), ("MASTERPLAN.md", 3000), ("STATE.md", 4000), ("guidance/person.md", 3000)]
HAND_FRESH = ("claude",)


# What the box knows about the person and the family (ticket 14): one file beside the Mates' folders, shared by
# all Mates. The command bin/den-know holds everything about it: the folder's and the file's name, the file's
# form, the lock, the history, the limits. A Mate adds an entry through the command; the server runs the same
# code for the page, where the person changes and removes entries, and for what a fresh start is handed.
KNOW_CMD = "den-know"


def load_command(name):
    """A command of the box that is written in Python, as a module: the server then runs the command's own code."""
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_"), str(APP / "bin" / name))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    kept, sys.dont_write_bytecode = sys.dont_write_bytecode, True   # no __pycache__ beside the commands
    try:
        loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = kept
    return module


KNOW = load_command(KNOW_CMD)
KNOW.CONF = CONF   # the command finds the person's language in the box's settings
# The Mates the person retired or deleted (ticket 24): the command bin/den-away holds the archive's and the record's
# names, the one Mate that always stays, and the moves themselves. The server runs that code for the page
# (mate_away below) and adds what only it can do: end a run that is going, and clear what it keeps about a Mate.
AWAY_CMD = "den-away"
AWAY = load_command(AWAY_CMD)
AWAY.CONF = CONF
# What a Mate has learned and what all Mates share (ticket 25): the command bin/den-skills holds the shared
# folder's name and layout, how a skill and a field are read from their files (never through a link), the one
# list of the skills of the box, the lock and the history of the shared folder, and what a Mate is handed of
# all this. A Mate shares and takes through the command; the server runs the same code for the page (a Mate's
# skills and fields, what all Mates share, taking a shared thing back) and for what a run is handed.
SKILLS_CMD = "den-skills"
SKILLS = load_command(SKILLS_CMD)
SKILLS.CONF, SKILLS.APP = CONF, APP
# A Mate's routines (ticket 20): the command bin/den-routine holds a routine's file, where each stands, and the words for a step.
ROUTINE = load_command("den-routine")


def they_share():
    """Who shares what a Mate is handed of skills and fields: said to the Mate (the list itself says it of each, in a family)."""
    return "all Mates of the box share" if not persons() else "the Mates of your person and of the whole family share"


def skills_handed(lines):
    """The list as a run is handed it whole, between two lines that name the command which prints it."""
    return f"\n\n===== {SKILLS_CMD}: your own skills, and what {they_share().replace(' of the box', '')} =====\n" + "\n".join(lines) + f"\n===== end of {SKILLS_CMD} ====="


def skills_news(d, fresh, harness=""):
    """What a run of this Mate is handed of its own skills and of the skills and fields all Mates share: (text,
    lines). `text` goes into the task ("": nothing); `lines` is the list the Mate then has (None: nothing is
    handed, its record stays as it is).

    A fresh start: the whole list, on a program where the box hands files (HAND_FRESH); nothing when the Mate has
    no skill of its own and nothing is shared. On the other programs the skill tick has the Mate run the command,
    and the command notes what the Mate read. So a skill the person added reaches the Mate on every program,
    whether or not that program finds a folder of skills by itself.
    A continued conversation: the list as it stands, when it differs from the one the Mate last had
    (SKILLS.seen: handed by the box, or printed by the Mate itself); nothing when nothing changed."""
    try:
        now_ = SKILLS.told(d, BEASTS, APP)
    except Exception:
        return "", None
    use = " When one of them fits a task, read its file first and follow it, as you do with a skill of the box."
    if fresh:
        if harness not in HAND_FRESH:
            return "", None
        if not now_:
            return "", now_
        return (f"\n\nThe skills of your own, and the skills and fields {they_share()}, as they stand now. You have read "
                f"the list with this task: do not run `{SKILLS_CMD}` to read it." + use + skills_handed(now_)), now_
    had = SKILLS.seen(address(d))
    if had == now_ or (had is None and not now_):
        return "", (now_ if had is None else None)
    if not now_:
        return (f"\n\nThe list of your own skills and of what {they_share()} changed since you last had it: it is empty "
                "now. A skill of your own, or a skill or field shared by all Mates, that you were handed before is no longer there: "
                "do not use it any more."), now_
    return (f"\n\nThe list of your own skills and of what {they_share()}" + (" changed since you last had it" if had is not None else "")
            + f" (`{SKILLS_CMD}` prints it). It stands below as it is now: a skill or a field that is not in it is not there for you "
            "(any more)." + use + skills_handed(now_)), now_


def skills_view(d):
    """A Mate's skills and fields for its view on the page, read from its files and the shared folder at this
    look: each with where it comes from ("box", "own", "all") and one line of what it is for."""
    return SKILLS.view(d, BEASTS, APP)


def shared_view(who="", whose=""):
    """What all Mates share, for the page's one list of it: each skill and field with who shared it and when. In a family for the
    person `who`: what the Mates of the person `whose` share (level "mine"), and the whole family's ("all")."""
    if not who:
        return SKILLS.shared_view(BEASTS, APP)
    place, boss_ = persons()[whose]["place"], persons()[who]["admin"]
    near, far = SKILLS.shared_view(BEASTS / place, APP), SKILLS.shared_view(BEASTS, APP)
    return {"items": [dict(x, level="mine", can=True) for x in near["items"]] + [dict(x, level="all", can=boss_, by=x["by"] if boss_ else "") for x in far["items"]],
            "where": [place, *near["where"]], "who": whose}


def shared_change(body, who="", whose=""):
    """The person takes a shared skill or field back on the page ({"kind": "skill" or "field", "name": ...,
    "remove": true}, in a family "level": "mine" or "all"): (answer, http code). The command's code does it, under the
    command's lock: the thing leaves the shared folder and nothing else is touched, so the Mate it came from keeps its own. The name is held to
    what a skill's or a field's name can be before it becomes part of a path. One that is no longer shared is
    refused (gone), with the list as it stands."""
    if not isinstance(body, dict) or body.get("remove") is not True or who and body.get("level") not in ("mine", "all"):
        return dict(shared_view(who, whose), error="what"), 400
    if who and body["level"] == "all" and not persons()[who]["admin"]:
        return dict(shared_view(who, whose), error="admin"), 403
    kind, name = body.get("kind"), body.get("name")
    try:
        note = SKILLS.unshare(kind if isinstance(kind, str) else "", name if isinstance(name, str) else "",
                              BEASTS / persons()[whose]["place"] if who and body["level"] == "mine" else BEASTS)
    except SKILLS.Refused as e:
        return dict(shared_view(who, whose), error=e.code), {"gone": 409, "busy": 503, "write": 500}.get(e.code, 400)
    if note:
        log("what all Mates share: the history could not be written:", note)
    log("taken back from what all Mates share: a", kind)   # its name stays out of the server's lines: the report shows them
    return dict(shared_view(who, whose), ok=True), 200


# ---------- web search for Mates on OpenCode (ticket 25, row 9) ----------
# Before its first web search OpenCode asks through a form which search service it may use. A run without a
# person cannot answer a form, so the search is cancelled. OpenCode searches without asking when its own
# settings file, in the home of the user the box runs as, names a service: websearch.provider = "random" (one of
# five outside services on their free tier, without a key; each search goes from the box to that service, which
# sees the search words and the box's internet address). The setting `opencode_websearch` says whether that key
# is there; the person turns it on the page, and WEBSEARCH_DEFAULT holds until they do (on: his word of
# 2026-12-25, so that a Mate answers from what it has read and not from memory). While it is on, the box
# answers OpenCode's form in the person's place. The help says plainly, and the same for all three programs,
# that the search words go to a search service, and names the five that OpenCode uses.
# The box touches that one key and nothing else: a file the person or OpenCode wrote keeps everything else. A
# file that is not JSON is left as it is, and the page says so. bin/den-skills names the file, the key and the
# value, and tells a Mate which way it stands (`den-skills web`).
OC_SEARCH = {"problem": "", "stop": False}   # why the file could not be set as the setting says ("": it is); whether OpenCode's service is to be stopped (run_update asks for that too)
# OpenCode keeps one background service per user, which owns the configuration; its docs do not say that it reads
# a changed settings file. So after the box changed the file while it runs, it stops that service once, with
# OpenCode's own command, at a moment when no Mate on OpenCode works: the next run starts it anew, as the first
# run after the box's start does. None: the box never stops it.
OC_SERVICE_STOP = ["opencode", "service", "stop"]


def opencode_search(on, running=False):
    """Make OpenCode's settings file say what the setting says: the key that lets a run search without asking is
    there (on) or is not there (off). Only that key is changed; the file is written whole or not at all. Returns
    "" or why it could not be done: "broken" (the file is there and is not JSON as OpenCode's settings are: left
    alone), "write". `running`: the box is up, so OpenCode's service may hold the file as it was (see above)."""
    path, (top, key), value = SKILLS.opencode_config(HOME), SKILLS.OC_KEY, SKILLS.OC_VALUE
    problem, raw = "", None
    with FILES:
        try:
            try:
                raw = path.read_text(encoding="utf-8")
            except FileNotFoundError:
                raw = None
            conf = json.loads(raw) if raw and raw.strip() else {}
            if not isinstance(conf, dict) or not isinstance(conf.get(top, {}), dict):
                raise ValueError("not the settings of OpenCode")
            part, new = conf.get(top), None
            if on and (part or {}).get(key) != value:
                new = dict(conf if raw and raw.strip() else {"$schema": "https://opencode.ai/config.json"})
                new[top] = dict(part or {}, **{key: value})
            elif not on and part is not None and key in part:
                new = dict(conf)
                new[top] = {k: v for k, v in part.items() if k != key}
                if not new[top]:
                    del new[top]   # nothing else was in it: the file is as it was before the box set the key
            if new is not None:
                try:
                    mode = path.stat().st_mode & 0o777
                except OSError:
                    mode = None
                write_file(path, json.dumps(new, indent=2, ensure_ascii=False) + "\n", mode)
                OC_SEARCH["stop"] = OC_SEARCH["stop"] or running
                log("web search for Mates on OpenCode:", "on" if on else "off", "(its settings file was changed)")
        except (ValueError, UnicodeError):
            # the file is not JSON: left alone. A problem when the key cannot be set, or may be in it though it is off
            problem = "broken" if on or top in (raw or "") else ""
        except OSError as e:
            problem = "write"
            log("web search for Mates on OpenCode: the settings file could not be written:", e.strerror or e)
        OC_SEARCH["problem"] = problem
    return problem


def opencode_service_fresh(mates):
    """Stop OpenCode's background service once after the box changed OpenCode's settings file or its version, so that the next
    run reads the file and works with that version (see OC_SERVICE_STOP). Only while no Mate on OpenCode works and neither a test nor a
    sign-in of OpenCode is going: a run that goes is never cut. The loop calls this before it starts runs."""
    if not OC_SEARCH["stop"]:
        return
    if not OC_SERVICE_STOP or not installed("opencode"):
        OC_SEARCH["stop"] = False
        return
    if any(a["busy"] and a["harness"] == "opencode" for a in mates) or (TESTS.get("opencode") or {}).get("running") \
            or (TERMS.get("opencode") and TERMS["opencode"].alive):
        return
    OC_SEARCH["stop"] = False
    try:
        r = subprocess.run(OC_SERVICE_STOP, capture_output=True, text=True, timeout=30, env=run_env(), stdin=subprocess.DEVNULL)
        log("OpenCode's service stopped, so that the next run starts it anew:", "done" if r.returncode == 0 else
            f"the command ended with {r.returncode}: " + " ".join((r.stderr or r.stdout).split())[:160])
    except Exception as e:
        log("OpenCode's service could not be stopped:", type(e).__name__)


# In a family there are three such files (DEC 140): in DENMATES what every Mate of the family knows, in a person's folder what that
# person's Mates know, in a Mate's what it alone was given. A Mate has them as one list, in which each entry is marked with who
# knows it. What a Mate notes goes to its person's Mates; to every Mate, or to one alone, only a person gives it, at the page.
MARKS = ("(all)", "(my Mates)", "(only you)")


def noted(root, mark=""):
    """The entries of one of the files as a Mate is handed them. The names in what every Mate knows are persons' only: what is
    there from before the family came the admin's Mates noted, or the admin, and a Mate's name would give away that it is there."""
    mine = next((p["place"] for p in persons().values() if p["admin"]), "")
    try:
        lines = KNOW.lines(root, (lambda who: who if who.startswith(MARK) else mine) if mark == MARKS[0] else None)
    except OSError:
        return []   # a Mate's own, which it closed, or made too large
    return [f"- {mark} {x[2:]}" for x in lines] if mark else lines


def knows(name):
    """What this Mate may know of the person and the family, as lines."""
    top, mate = lies(name)
    if GUEST in name:    # for somebody else it knows what every Mate of the family knows, and no more
        return noted(BEASTS, MARKS[0])
    return [x for mark, root in zip(MARKS, (BEASTS, BEASTS / top.name, top / mate)) for x in noted(root, mark)] if persons() else KNOW.lines(BEASTS)


def who_knows():
    """Who knows these things: said to the Mate that is handed them."""
    return "shared by all Mates" if not persons() else "each marked with who knows it: (all) every Mate of the family, (my Mates) only the Mates of your person, (only you) " \
        "nobody but you. To a Mate of another person you tell only what is marked (all)"


def fitted(every):
    """Of these lines the newest that a Mate is handed at once, and how many older ones are left out (KNOW.fit). In a family each of
    the three files has half the room, so that a long one leaves the others theirs."""
    if not persons():
        return KNOW.fit(every)
    parts = [KNOW.fit([x for x in every if x.startswith(f"- {mark} ")], KNOW.HAND_MAX // 2) for mark in MARKS]
    return [x for lines, _ in parts for x in lines], sum(older for _, older in parts)


def know_handed(every):
    """The shared file as a run is handed it whole: of its entries (lines) those up to the command's limit
    (KNOW.HAND_MAX characters; above it the newest ones), between two lines that name the file. The last line says
    how many older entries were left out and how the Mate reads them. "" when nothing is known yet."""
    lines, left = fitted(every)
    if not lines:
        return ""
    name = f"../{KNOW.FOLDER}/{KNOW.FILE}" if not persons() else KNOW_CMD
    cut = (f": the {left} oldest entr{'y is' if left == 1 else 'ies are'} left out here, `{KNOW_CMD} --all` prints every entry"
           if left else "")
    return (f"\n\n===== {name}: what the box knows about the person and the family =====\n" + "\n".join(lines)
            + f"\n===== end of {name}{cut} =====")


def know_news(name, fresh, harness=""):
    """What a run of this Mate is handed of the shared file: (text, lines). `text` goes into the task ("": nothing);
    `lines` is what the Mate then has of the file (None: nothing is handed, its record stays as it is).

    A fresh start: the whole file up to the limit, on a program where the box hands files (HAND_FRESH). On the
    others the skill tick has the Mate run the command, and the command notes what the Mate read.
    A continued conversation: what changed since the Mate last had the file (KNOW.seen: handed by the box, or read
    or noted by the Mate itself): the entries that no longer hold, in a sentence that says so, and the new ones.
    Nothing when nothing changed. The whole file up to the limit when the Mate was handed nothing since its
    conversation began, or when the difference would be longer than the limit."""
    try:
        now = knows(name)
    except Exception:
        return "", None
    if fresh:
        if harness not in HAND_FRESH:
            return "", None
        text = know_handed(now)
        return ((f"\n\nWhat the box knows about the person and the family, {who_knows()}, as it stands now. You have read it "
                 f"with this task: do not run `{KNOW_CMD}` to read it. An entry without a name is the person's own word." + text)
                if text else ""), now
    had = KNOW.seen(name)
    whole = (f"\n\nWhat the box knows about the person and the family, {who_knows()}, as it stands now. It replaces what you "
             "had of it before: an entry that is not below no longer holds. An entry without a name is the person's own word."
             + know_handed(now))
    if had is None:   # nothing was handed since the conversation began
        return (whole if now else ""), now
    gone, new = KNOW.news(had, now)
    own = re.compile("- " + (re.escape(MARKS[1]) + " " if persons() else "") + r"\d{4}-\d{2}-\d{2} " + re.escape(name.rpartition("/")[2]) + ": ")
    theirs = [x for x in new if not own.match(x)]   # what the Mate noted itself it has: it is not handed back as new
    if not gone and not theirs:
        return "", (now if new else None)
    head = (f"\n\nWhat the box knows about the person and the family ({who_knows()}; `{KNOW_CMD}` prints it) changed "
            "since you last had it.")
    text = (head
            + ("\nThese entries no longer hold: the person removed or changed them. Do not use them any more:\n" + "\n".join(gone)
               if gone else "")
            + ("\nNew entries" + (", among them the new words of a changed one" if gone else "") + ":\n" + "\n".join(theirs) if theirs else ""))
    if len(text) > KNOW.HAND_MAX:   # too much to tell line by line: the file as it stands
        text = whole if now else head + " The person removed every entry: none of them holds any more."
    return text, now


def know_told(name, had, told):
    """After a run that went well: the Mate has what its task handed it (`told`, the file's entries then), and what
    it read or noted itself while it ran (the command wrote that into the record, which was `had` before the run)."""
    if told is None:
        return
    mine = KNOW.seen(name)
    more = [x for x in mine or [] if x not in (had or []) and x not in told] if mine != had else []
    KNOW.note_seen(name, told + more)


def know_view():
    """The shared file for the page: every entry (id, when, who, text; no name: the person's own), how many of
    them a run that is handed the whole file leaves out, where the file lies in the person's folder, and how
    long an entry may be. A file that is missing is laid here, empty but for the lines that explain it."""
    KNOW.ensure(BEASTS)         # the page names the file to the person: it is there, with the lines that explain it
    mark = KNOW.stamp(BEASTS)   # taken before the file is read: the page asks again when the box names another
    return {"entries": KNOW.entries(BEASTS), "left_out": KNOW.shown(BEASTS)[1], "where": [KNOW.FOLDER, KNOW.FILE],
            "max": KNOW.ENTRY_MAX, "stamp": mark}


def know_change(body):
    """The person changes or removes one entry on the page, or adds a note of their own ({"add": the words}). The
    command's code does it, under the command's lock: the file is read anew there and one line is changed or
    added, so an entry a Mate adds at the same moment stays. The person's own note is held to what a Mate's entry
    is held to. Returns (answer, http code); an entry that is no longer as the page showed it is refused (gone).
    After an added note the answer says whether it is new (added): the same thing is not noted twice."""
    more = {}
    try:
        if "add" in body:
            _, new, note = KNOW.add_own(body.get("add"), BEASTS)
            more["added"] = new
        elif body.get("remove"):
            _, note = KNOW.remove(body.get("id"), BEASTS)
        else:
            _, note = KNOW.change(body.get("id"), body.get("text"), BEASTS)
    except KNOW.Refused as e:
        return dict(know_view(), error=e.code), 409 if e.code == "gone" else 503 if e.code == "busy" else 400
    if note:
        log("what the box knows: the history could not be written:", note)
    return dict(know_view(), ok=True, **more), 200


def know_places(whose):
    """Where the notes of this person's Mates lie, by the level the page names: "all", "mine", and each Mate's address."""
    place = persons()[whose]["place"]
    return {"all": BEASTS, "mine": BEASTS / place, **{address(d): d for d in mate_folders(place)}}


def shared_stamp(whose):
    return " ".join(SKILLS.stamp(root) for root in (BEASTS, BEASTS / persons()[whose]["place"]))


def know_now(whose):
    """The small part of it that goes with the state: how much there is, and a mark that changes with it."""
    n, places = 0, know_places(whose).values()
    for root in places:
        with contextlib.suppress(OSError):
            n += len(KNOW.entries(root))
    return {"count": n, "stamp": fingerprint(" ".join(KNOW.stamp(root) for root in places))[:16]}


def know_levels(who, whose):
    """know_view in a family: what the Mates of the person `whose` know, for the person `who`. Of each entry also its level, and
    whether `who` may change it: of what every Mate knows only what it gave there itself, and the admin all."""
    places, asks_ = know_places(whose), persons()[who]
    KNOW.ensure(BEASTS)
    KNOW.ensure(places["mine"])
    mark, out, older = know_now(whose)["stamp"], [], 0
    for level, root in places.items():
        with contextlib.suppress(OSError):
            found = KNOW.entries(root)
            older += KNOW.fit(noted(root, MARKS[0] if level == "all" else ""), KNOW.HAND_MAX // 2)[1]
            out += [dict(e, id=f"{level}/{e['id']}", level=level, who=e["who"] if level != "all" or e["who"].startswith(MARK) or asks_["admin"] else "",
                         can=level != "all" or asks_["admin"] or e["who"] == asks_["place"]) for e in found]
    return {"entries": out, "left_out": older, "where": [persons()[whose]["place"], KNOW.FOLDER, KNOW.FILE], "max": KNOW.ENTRY_MAX, "stamp": mark, "who": whose}


def know_give(body, who, whose):
    """know_change in a family. {"add": the words, "level"}: a note of the person's own, for its Mates where no level is named.
    {"id", "text"}, {"id", "remove": true}: as there. {"id", "to": a level}: from now on others know it. It is laid there first
    and then taken away here, so it is never lost."""
    places, asks_, more = know_places(whose), persons()[who], {}
    level, _, id_ = str(body.get("id") or "").rpartition("/")
    to = body.get("to") if "id" in body else body.get("level", "mine")
    said = lambda code, status: (dict(know_levels(who, whose), error=code), status)
    try:
        if "id" in body:
            e = next((e for e in KNOW.entries(places[level]) if e["id"] == id_), None) if level in places else None
            if not e:
                return said("gone", 409)
            if level == "all" and not asks_["admin"] and e["who"] != asks_["place"]:
                return said("admin", 403)
        if "id" not in body and "add" not in body or to is not None and (not isinstance(to, str) or to not in places or to == level):
            return said("what", 400)
        # with a person's name what it gives to every Mate, and what somebody else writes for its Mates; else the person's own word has none
        by = asks_["place"] if to == "all" or who != whose else ""
        if "id" not in body:
            _, more["added"], _ = KNOW.add_own(body["add"], places[to], None, by)
        elif to is not None:
            KNOW.add_own(e["text"], places[to], None, by if to == "all" or level == "all" else e["who"])
            KNOW.remove(id_, places[level])
        elif body.get("remove"):
            KNOW.remove(id_, places[level])
        else:
            KNOW.change(id_, body.get("text"), places[level], asks_["place"] if level == "all" else by)
    except KNOW.Refused as e:
        return said(e.code, 409 if e.code == "gone" else 503 if e.code == "busy" else 400)
    except OSError:
        return said("write", 500)   # a Mate's own file, which it closed or made too large
    return dict(know_levels(who, whose), ok=True, **more), 200


def handed(d, rel, limit):
    """A file of the Mate as the task hands it over: its text up to the limit, between two lines that name the
    file. "" when the file is missing or empty or cannot be read: the Mate then reads it itself, as the skill says."""
    try:
        text = (d / rel).read_text(errors="replace").replace("\x00", "").strip()
    except Exception:
        return ""
    if not text:
        return ""
    cut = f": cut after {limit} characters, the rest is in the file {rel}" if len(text) > limit else ""
    return f"\n\n===== {rel} =====\n{text[:limit]}\n===== end of {rel}{cut} ====="


def tick_prompt(d, opened, fresh, harness="", shared=None):
    """The task for one run of a Mate with open messages (`opened`, the oldest first), on the program `harness`.
    `shared`: what the run is handed of the file all Mates share (know_news) and of its own and the shared skills
    (skills_news); None: worked out here."""
    if shared is None:
        shared = know_news(address(d), fresh, harness)[0] + skills_news(d, fresh, harness)[0]
    if not opened or (fresh and harness not in HAND_FRESH):
        return TICK_PROMPT if fresh else CONTINUE_PROMPT + shared
    first = opened[0]
    message = handed(d, f"talk/inbox/{first}", HAND_MESSAGE)
    if not message:  # the message cannot be read here: the Mate finds and reads it itself
        return TICK_PROMPT if fresh else CONTINUE_PROMPT + shared
    head = head_of(d, first)
    sender = head.get("from") or ""
    by = "" if sender or not housed(d) else (letters().get(f"{address(d)}/{first[:-3]}") or {}).get("who") or ""   # somebody else of the family (write_to)
    mate = f"the Mate {called(address(d), sender)}" if lies(sender)[0] else "another Mate"
    who = (person_named(by) if by else "the person" if not sender else "the box itself" if sender == "box" else
           f"{mate}, as the answer to a question you sent" if head.get("re") else f"{mate}, who asks you something")
    more = len(opened) - 1
    after = (f" After it, {more} more message{'s are' if more > 1 else ' is'} open: list talk/inbox/ and go on, as the skill says."
             if more else "")
    if not fresh:
        return (f"A new message is open: talk/inbox/{first}, from {who}. It stands below, so you have read it: do not open it "
                f"again. Follow .agents/skills/tick/SKILL.md again from its step 3: the answer goes into talk/outbox/{first} "
                "first, then the records." + after + message + shared)
    files = [text for text in (handed(d, rel, limit) for rel, limit in HAND_FILES) if text]
    return (f"A message waits for your answer: talk/inbox/{first}, from {who}. The box hands it to you here, and below it your "
            "own files, so you can answer at once." + message
            + f"\n\nDo this, in this order:\n1. Write your answer into the file talk/outbox/{first}. If the message only greets, "
            "thanks or chats, do that at once, as your very first step: read nothing and list nothing before it. If the message "
            "asks for work, do the work first, as .agents/skills/tick/SKILL.md says from its step 4 on, then write the answer."
            "\n2. Then the records: keep what lasts, update STATE.md, and commit (git add -A && git commit -m \"tick: <what you did>\")."
            f" Something you learned about the person or the family that every Mate should know (who is who, a name, what someone "
            f"likes or does not eat) you note with `{KNOW_CMD} \"<one thing, in one sentence>\"`, one call for each thing, and not "
            "in your own files."
            + after
            + ("\n\nYour own files as they stand now. You have read them with this task: do not open them again. A part that was "
               "cut says so in its last line and names the file with the rest." + "".join(files) if files else "")
            + shared)


def deliver_answers():
    """A helper answered another helper's question: carry the answer back into the asker's inbox, once. An asker
    the person retired gets the answer when it is back: until then it waits where it is, and nothing is written
    into the archive. An asker the person deleted gets none."""
    if persons():
        return carry_answers()
    done_file = CONF / "delivered.txt"
    done = set(done_file.read_text().split("\n")) if done_file.exists() else set()   # one line each: a file's name may hold a blank
    top = tops()[0]
    for d in [top / d.name for d in BEASTS.iterdir()] if BEASTS.is_dir() else []:
        me, outbox = d.name, d / "talk" / "outbox"
        if not (d / "talk" / "inbox").is_dir():
            continue
        for q in messages(d)[-60:]:
            key = f"{me}/{q.stem}"
            a = outbox / q.name
            if key in done or not a.exists():
                continue
            head = message_head(q)
            sender = head.get("from", "")
            if sender and not head.get("re"):
                with GATE:   # nothing is written into the folder of a Mate that is being put away right now
                    asker = None if sender in MOVING else agent_dir(sender)
                    if asker is None and (sender in MOVING or AWAY.where(sender, BEASTS) == "retired"):
                        continue   # the asker is away for now: the answer waits for it
                    if asker and asker != d:
                        (asker / "talk" / "inbox").mkdir(parents=True, exist_ok=True)
                        (asker / "talk" / "inbox" / f"{message_id()}.md").write_text(
                            f"From: {me}\nRe: {q.stem}\nHops: {hops_of(head)}\n\n{letter(a).strip()}\n")
                        log("answer", me, "->", sender)
            with FILES, open(done_file, "a") as f:   # forget_mate rewrites this file under the same lock
                f.write(key + "\n")
            done.add(key)


_TOLD = {}


def loop_thread():
    while True:
        try:
            deliver_answers()
            if persons():
                lay_held()
                forget_old()
            mates, folders = agents(), {address(d): d for d in mate_folders()}
            for a in [guest_view(*n.split(GUEST)) for n in rooms() if awake(n)] if persons() else ():
                mates.append(a)
                folders[a["name"]] = agent_dir(a["name"])
            opencode_service_fresh(mates)
            for a in mates:
                d = folders.get(a["name"])
                if d and a["state"] == "work" and not a["busy"]:  # the one rule (mate_state): a message is open and nothing holds the Mate back
                    with GATE:   # no run for a Mate the person is putting away right now, or has put away since the list was read
                        if moving(a["name"]) or HOLD.is_set() or not (d / "AGENTS.md").exists() or (housed(d) and not (agent_dir(a["name"]) and take(a["name"], d))):
                            continue
                        run_begin(a["name"])
                    threading.Thread(target=tick, args=(a["name"], a["harness"], d), daemon=True).start()
        except Unreadable as e:
            if time.time() - _TOLD.get("unreadable", 0) > 600:  # no run while the settings cannot be read; said every ten minutes
                _TOLD["unreadable"] = time.time()
                log("the settings cannot be read, no run is started:", e)
        except Exception:
            log_exc("loop")
        time.sleep(3)


def written(p):
    """When a file was written, in seconds since 1970; None when it is not there. A time no calendar has (whoever owns a
    file can give it any) is none."""
    try:
        t = p.stat().st_mtime
        return t if abs(t) < 253402300800 else None      # the end of the year 9999
    except OSError:
        return None


def letter(p):
    """A message or an answer as text. In a person's folder at most TALK_MAX of it, and "" where it cannot be read."""
    return begins(p, TALK_MAX, "replace")


def msg_time(d, m):
    """When a message was written, in seconds since 1970. Its file name begins with that time (post_message,
    den-send and the box's own messages name it so); for any other name, the file's own time."""
    try:
        return datetime.datetime.strptime(m[:16], "%Y%m%dT%H%M%SZ").replace(tzinfo=datetime.timezone.utc).timestamp()
    except ValueError:
        return written(d / "talk" / "inbox" / m)


def tick(name, harness, d):
    """One run for an agent with open messages. The run continues the agent's conversation until that has grown
    past the refresh limit; then (or after a change of harness, or when continuing fails) it starts fresh from
    the agent's files. Every run ends with STATE.md updated and a commit, so a fresh start loses nothing.

    On the free models the box asks one after the other until one answers (free_model): a model that refuses for
    its limit is remembered with its time, and the next one is asked with the same conversation. When none is
    left, the message stays open and the Mate waits. A Mate with a model of its own is asked on that one
    (mate_model): the box replaces no model that was chosen. While the run goes the box notes what it is doing
    (run_step), and when the answer file of each message that was open appeared: in seconds from the run's start
    and from the message. The time from a model's start to the first answer is kept per model (note_speed).

    A run the box ends because the person retires or deletes the Mate (end_run; the Mate's name is in ENDING) is no
    failure: no further model is asked, no words about a failure are written as the answer, the message stays
    open and the conversation is kept, so that a Mate that comes back goes on where it was. Where the person stopped
    the run (HALTED) the same holds, but its messages are answered with one line of the box: else it began anew."""
    stop = threading.Event()
    WROTE.discard(name)
    RUNNER.mate = name   # the programs this thread starts are this Mate's run (run_program notes them)
    try:
        if not ((RUNS.get(name) or {}).get("running") and (RUNS.get(name) or {}).get("now")):
            run_begin(name)  # called directly, not by the loop
        out_of_room = furnish(name) if pair(d) else 0
        t_tick = RUNS[name]["now"]["t0"]
        lang = lang_of(d)
        tail = task_tail(lang)
        sess = load_session(name) or {}
        born = beast_conf(d).get("born") or ""
        if housed(d):  # what its frame lets it run on now, whatever its beast.toml says
            harness, mine = runs_on(d)
            if not mine:
                raise NotKept("its person's frame names nothing that is offered here")
        else:
            mine = mate_model(d, harness)  # the Mate's own model where it has one, else its service's
        asked = f"{harness}:{mine['model']}"
        as_ = ONE if apart() else ""   # the program keeps a conversation in the home of the user it ran as
        usable = bool(sess.get("id") and sess.get("harness") == harness and sess.get("born", "") == born and (not housed(d) or sess.get("asked") == asked)
                      and sess.get("as", "") == as_)
        before = open_messages(d)  # what this run is for; a message that comes in while it runs gets a run of its own
        pictures = [p for m in before for p in with_message(letter(d / "talk" / "inbox" / m), d, m[:-3])[1]]
        headers = [head_of(d, m) for m in before]
        hops = max([hops_of(h) for h in headers if h.get("hops")] or [0])
        env = {"DEN_AGENT": name, "DEN_HOPS": str(hops), "DEN_MAX_HOPS": str(MAX_HOPS)}
        free = harness == "opencode" and not mine["model"]  # the box chooses among the free models
        if mine["lost"]:
            log("tick", name, "its own model is not offered now: the service's model is asked")
        outbox = d / "talk" / "outbox"
        seen = {}  # message -> when its answer file appeared

        def watch():
            while True:
                for m in before:
                    if m not in seen and (outbox / m).exists():
                        seen[m] = time.time()
                if stop.wait(0.2):
                    return
        watcher = threading.Thread(target=watch, daemon=True)
        watcher.start()

        def continues(model):
            """May the conversation go on, on this model? Not past the refresh limit, and that is never above
            half the window of the model that would hold the conversation now."""
            if not usable:
                return False
            window = sess.get("window")
            if model and sess.get("model") and model != sess["model"]:
                window = known_window(harness, model) or window
            return (sess.get("context_tokens") or 0) < refresh_limit(window)

        limited = lambda x: bool(free and x and (x.get("problem") or {}).get("kind") == "limit" and x["problem"].get("free"))
        gone = lambda x: bool(free and x and (x.get("problem") or {}).get("kind") == "gone")
        cut_off = lambda x: bool(x and (x.get("problem") or {}).get("kind") == "pass")   # by the end of the sign-in it was given (fresh_pass)
        r, cont, model, t_run, waiting, ended = None, False, "", t_tick, False, False
        for _ in range(len(free_candidates()) + 3):
            if name in ENDING:  # the person puts this Mate away: no run is started for it any more
                ended = True
                break
            if free:
                model = free_model(sess.get("model") if usable else None, seeing=bool(pictures))
                if model is None:  # every free model is refused for now: the message stays open, the loop waits
                    waiting = True
                    break
            else:
                model = mine["model"]
            cont = continues(model)
            log("tick", name, harness, "continue" if cont else "fresh", *([model] if model else []))
            run_step(name, "ask", head={"model": model, "free": free, "fresh": not cont}, model=model, svc=harness, free=free, fresh=not cont)
            slow = slower(model) if free and model else None
            if slow:  # said only of a model the box has measured
                run_step(name, "slow", model=model, secs=round(slow))
            t_run = time.time()
            if not cont:
                KNOW.forget_seen(name)  # a new conversation has nothing of the file all Mates share
                SKILLS.forget_seen(name)  # nor of the list of its own and the shared skills
            had, had_list = KNOW.seen(name), SKILLS.seen(name)
            shared, told = know_news(name, not cont, harness)
            learned, listed = skills_news(d, not cont, harness)
            task = tick_prompt(d, before, not cont, harness, shared + learned)
            if (shared + learned) not in task:  # the plain task: nothing was handed
                told = listed = None
            words, words_mark = frame_words(d, sess.get("words", "") if cont else None)  # "" but in a family
            words += ROUTINE.told(d)
            if out_of_room and not cont:
                words += f"\n\n{out_of_room} of the files that you made or learned are not here: they are too large, or too many."
            task += (tail if task in (TICK_PROMPT, CONTINUE_PROMPT) else "\n\n" + tail.strip()) + words
            r = run_harness(harness, task, d, agent=name, session=sess["id"] if cont else None,
                            extra_env=env, booked=float(sess.get("cost_total") or 0) if cont and harness == "claude" else 0.0,
                            model=model, on_step=lambda s: run_step(name, **s),
                            done=lambda: bool(before) and not [m for m in before if m in open_messages(d)], pictures=pictures)
            if name in ENDING and not r["ok"]:  # the box ended this run itself
                ended = True
                break
            if limited(r):  # the free model refused for its limit: remember until when, ask the next one, with the conversation
                block_free(model, r["problem"].get("wait_secs"))
                until = free_blocked().get(model)
                run_step(name, "limit", model=model,
                         until=datetime.datetime.fromtimestamp(until, datetime.timezone.utc).isoformat(timespec="seconds") if until else None)
                log("tick", name, "free limit on", model)
                continue
            if gone(r) and model:  # OpenCode lists the model and does not have it: read its list again, ask the next one
                block_free(model, GONE_SECS)
                _OC_MODELS["at"] = 0.0
                log("tick", name, "not there any more:", model)
                continue
            if cut_off(r):
                break
            if cont and not r["ok"]:  # the conversation could not be continued (on this model): start fresh, once
                log("tick", name, "continue failed" + (f" on {model}" if model else "") + ", fresh:",
                    " ".join(str((r.get("problem") or {}).get("message") or "the run failed").split())[:160])
                usable = False
                run_step(name, "again")
                continue
            break
        waiting = waiting or limited(r) or gone(r) or cut_off(r)
        if r is None:  # no model could be asked
            r = {"ok": False, "text": "", "usd": 0.0, "secs": 0, "run": "", "session_id": None, "context_tokens": None,
                 "window": None, "problem": None, "model": ""}
        stop.set()
        watcher.join(2)
        done = time.time()
        outbox.mkdir(parents=True, exist_ok=True)
        for m in before:  # an answer written between two looks
            if m not in seen and (outbox / m).exists():
                seen[m] = min(done, max(t_tick, written(outbox / m) or 0))
        total = r["usd"]  # for Claude Code the whole session so far; run_harness wrote only this run's share to the costs
        # A message of this run that still has no answer file gets the run's last text, or the words for a run that
        # failed. Only a message that was open before the run: one that came in meanwhile was not read by it.
        # Where another person's Mate asked, it gets no word of what else the run did, or of what went wrong.
        foreign = lambda m, head: bool(housed(d) and head.get("from") not in (None, "box") and not head.get("re") and not same_person(head["from"], name))
        unanswered = [(foreign(m, head), m) for m, head in zip(before, headers) if m in open_messages(d)]
        for other, m in (sorted(unanswered) if r["ok"] else unanswered)[:1] if r["ok"] or not waiting and not ended else ():
            if r["ok"] and not (other and len(before) > 1):
                (outbox / m).write_text(r["text"] + "\n")
                seen[m] = time.time()  # the answer is there at the run's end
            else:
                (outbox / m).write_text(fail_text(dict(r, text="") if other else r, lang))  # words about a failure are no answer: no time is noted
        if r["ok"] and r.get("session_id"):
            runs = (sess.get("runs", 0) if cont else 0) + 1
            write_file(session_file(name), json.dumps({
                "id": r["session_id"], "harness": harness, "context_tokens": r.get("context_tokens") or 0,
                "window": r.get("window"), "runs": runs, "limit": refresh_limit(r.get("window")),
                "cost_total": total if harness == "claude" else 0, "born": born, "model": r.get("model") or model,
                "since": sess.get("since") if cont else now().isoformat(timespec="seconds"),
                **({"as": as_} if as_ else {}), **({"asked": asked, "words": words_mark} if housed(d) else {})}))
            know_told(name, had, told)  # the Mate has what this run handed it of the file all Mates share
            if listed is not None and SKILLS.seen(name) == had_list:  # and the list of skills, unless it printed that itself meanwhile
                SKILLS.note_seen(name, listed)
        elif not ((waiting or ended) and usable):  # a Mate that waits for the free models, or is put away, keeps its conversation for afterwards
            session_file(name).unlink(missing_ok=True)
        # the time to the answer: for each message that was open, from the run's start and from the message
        answers = []
        for m in before:
            if m in seen:
                sent = msg_time(d, m)
                answers.append({"run": round(max(0.0, seen[m] - t_tick), 1),
                                "message": round(max(0.0, seen[m] - sent), 1) if sent else None})
        answered = bool(before) and before[0] in seen
        if r["ok"] and answered and seen[before[0]] >= t_run:
            note_speed(r.get("model") or model or harness, seen[before[0]] - t_run)
        last = {k: r[k] for k in ("ok", "usd", "secs", "run")} | {
            "at": now().isoformat(timespec="seconds"), "continued": cont, "model": r.get("model") or ""}
        if answers:
            last["answers"] = answers[:20]
        if answered:
            last["answer_secs"], last["answer_wait"] = answers[0]["run"], answers[0]["message"]
        if waiting or ended:
            last.update(ok=None, model="")  # not a failure: it waits, or the box ended the run; no model has answered
            if name not in HALTED:
                give_back(name)
        with STEPS:   # as one step with the run's end, also when it ended by itself just as the person pressed: else the next run took up what they stopped
            # What the person wrote after the run had begun is stopped too: it is what they see the Mate work on. Another Mate's question that came meanwhile waits.
            for m in set(HALTED.get(name, ())) & set(open_messages(d)):
                if m in before or not head_of(d, m).get("from"):
                    (outbox / m).write_text(halt_text(lang))
            RUNS[name] = {"running": False, "last": last}
        log("tick done", name, r["ok"], r["usd"], r["secs"], "ctx", r.get("context_tokens"),
            f"answer after {answers[0]['run']} s" if answered else "no answer")
        if r["ok"] and not ended and name not in HALTED:
            routine_on(name)
    except Exception:
        log_exc("tick " + name)
        with STEPS:
            RUNS[name] = {"running": False, "last": {"ok": False, "at": now().isoformat(timespec="seconds")}}
    finally:
        stop.set()
        RUNNER.mate = None
        ENDING.discard(name)
        HALTED.pop(name, None)
        PAID.pop(name, None)


def talk(d, most=50, who=""):
    """The Mate's conversation for the page, its newest messages: each with its answer (None while there is none). An answer
    that holds a question comes in two parts: `a`, what stands before it, and `ask`, the question's words. The
    mark itself (ASK_MARK) is not passed on. `at` and `done`: when the message was written and when its answer
    was, in seconds, so that the page can put what this Mate asked other Mates (asked_others) between them.
    `program`: with it the box tells the Mate that this small program of its fell too often (serve_failed). `routine`: and that this routine goes on.
    `pics`: the pictures that came with the message, and `shows`: those its answer names (named_pictures), by their paths; the
    page asks for each at /api/agents/<Mate>/picture.
    In a family also `by`: who wrote it, by name, when that was not the person the Mate belongs to; `wish` with `yes`: the admin's answer to
    one for a new Mate, under this name; `held`: it waits for the next day; and `asked`: it "waits" for the yes of the Mate's person, or
    got a "no" (PLEAS). In a Mate of the family only whoever wrote it sees that one, and the admin (`who`: who looks)."""
    items, name, home = [], address(d), housed(d)
    writer = lambda who: {"by": person_named(who)} if who and who != person_of(d)[0] else {}
    for p in messages(d, max(most, MESSAGES_MAX))[-most:]:
        a = d / "talk" / "outbox" / p.name
        head, known = head_of(d, p.name), home and letters().get(f"{name}/{p.stem}") or {}
        by = None if head else known.get("who") or (pair(d) or ("", ""))[1]
        q = letter(p)
        if head or by:
            q = q.split("\n\n", 1)[-1]
        q, pics = with_message(q, d, p.stem)
        body, question = split_answer(letter(a)) if a.exists() else (None, "")
        items.append({"id": p.stem, "q": q, "a": body, "ask": question or None,  # a: the answer without the question's line
                      "from": head.get("from"), "re": head.get("re"),
                      "at": msg_time(d, p.name), "done": written(a) if body is not None else None,
                      **({"pics": dated(d, pics)} if pics else {}), **({"shows": dated(d, shows)} if (shows := named_pictures(d, body)) else {}),
                      **writer(by), **{k: known[k] for k in ("wish", "yes") if k in known}, **({"program": m[1]} if head.get("from") == "box" and (m := SERVE_TOLD.match(q)) else {}),
                      **({"routine": {"title": m[1], "at": int(m[2]), "of": int(m[3])}} if head.get("from") == "box" and (m := ROUTINE_TOLD.match(q)) else {})})
    for key, x in kept(HELD).items() if home else ():
        if key.rpartition("/")[0] == name:
            id_ = key.rpartition("/")[2]
            q, pics = with_message(x["text"].split("\n\n", 1)[-1] if x["named"] else x["text"], d, id_)
            items.append({"id": id_, "q": q, **({"pics": dated(d, pics)} if pics else {}), "a": None, "ask": None, "from": None, "re": None,
                          "at": msg_time(d, id_), "done": None, "held": True, **writer(x["who"])})
    waits = [(key, x) for key, x in kept(PLEAS).items() if key.rpartition("/")[0] == name and (pair(d) or not who or who == x["who"] or persons()[who]["admin"])] if home else []
    for key, x in waits:
        id_ = key.rpartition("/")[2]
        q, pics = asked_words(d, key, x)
        items.append({"id": id_, "q": q, **({"pics": pics} if pics else {}), "a": None, "ask": None, "from": None, "re": None,
                      "at": msg_time(d, id_), "done": None, "asked": "no" if x.get("no") else "waits", **writer(x["who"])})
    return sorted(items, key=lambda x: x["at"] or 0) if waits else items


# ---------- the Mates among themselves in a family (ticket 29) ----------
# A run of a person's Mate reaches its own Mate's folder and no other one (server/keeper.py). What it wants of the others and
# of the box it asks at the Mates' door, a socket for each person which only that user opens; the box's commands do that by themselves
# (bin/den-ask). Who asks the box knows from the system, which names the user at the other end, and from a word that only this
# run was given: it stands for its Mate, and ends with it. Here is decided who may write to whom, who gets to know of whom, and
# whether there is a new Mate, and nothing counts that a run says about itself. A name that nobody may see is answered from
# the records alone, as a name that is not there: in the same words, and without a look at a folder.
# A Mate can lay into its own inbox what it likes. So the box keeps a list of the messages that it laid there itself (LETTERS):
# only what stands in it was written by another Mate, gets its answer carried back, and counts for whoever asked.

DOOR = "/run/den/door"      # in it the keeper makes a folder for each person's door
LETTERS, HELD, WISHES, PLEAS = (FAMILY.with_name(f) for f in ("letters.json", "held.json", "wishes.json", "pleas.json"))   # in DENMATES, as the persons themselves
LETTERS_MAX = 4000          # messages the list keeps, the newest
HELD_MOST = 20              # messages of one person that can wait for the next day
WISHES_MOST, WISHES_DAY = 3, 5      # new Mates one person can have asked the admin for: open at a time, and in a day
ASK_MAX = 300_000           # bytes of what a run asks at once
ASKS_MOST, SENDS_MOST, SEND_MAX = 300, 20, 50_000     # how often one run may ask, how many messages it may send, letters of one
KNOCKS, AT_ONCE = 200, 4    # of one person's runs so many are let in in ten seconds, and so many at a time
WORDS = {}                  # word -> the run it was given to: mate, who, uid, hops (person_run)
PAID = {}                   # Mate -> what its run that goes counts for (take)
_LETTERS = (None, {})
_DOOR = {}                  # person's user -> where its door is


class Not(Exception):
    """What a command at the door does not do: the words for the Mate, and the code the command ends with."""
    def __init__(self, words, code=3):
        super().__init__(words)
        self.code = code


def boss():
    """The admin's name."""
    return next((p["name"] for p in persons().values() if p["admin"]), "")


def person_named(who):
    """A person's name as the page shows it, also when it was taken out meanwhile."""
    return (everybody().get(who) or {"name": ""})["name"]


# Who talks to whom, and who gets to know of whom.

def may_talk(a, b):
    """Do these two Mates write to each other? Both doors decide, each no further open than its person's frame. One person's all do."""
    if not persons():
        return a != b
    doors = {door_of(a), door_of(b)}
    return a != b and "none" not in doors and (doors == {"all"} or same_person(a, b))


def knows_of(a, b):
    """May the Mate `a` be told that there is a Mate `b`? From the records alone, whatever they say."""
    if not persons():
        return bool(agent_dir(b))
    p, what, lives = next((p for p in persons().values() if a.startswith(p["place"] + "/")), {}), mates().get(b), b.rpartition("/")[0] in {p["place"] for p in persons().values()}
    return bool(what and lives and door_of(a) != "none" and (common(b) or (what["seen"] if same_person(a, b) else p.get("sees") == "all" and seen_of(b))))


def meant(me, name):
    """The address of the Mate that `me` calls by this name: without a person's folder it is one of its own person's."""
    top = me.rpartition("/")[0]
    return name if name.startswith(MARK) or not top else f"{top}/{name}"


def called(me, name):
    """And the other way round."""
    return name.rpartition("/")[2] if same_person(me, name) else name


# The messages the box laid, and what a day holds. A person's day has a count of messages (what the person writes at the page,
# and what its Mates write to other persons' Mates) and one of runs, since a Mate can also keep itself busy; the frame's number
# holds for each. What is over it waits outside of the Mate's folder: in its inbox a run that goes would answer it.

def letters():
    """The list: "<the Mate's address>/<message>" -> from (the Mate that wrote it), who (whose day it counts for, when that is not
    the person the Mate belongs to), hops, re, and what became of it: ran, done. Not to be changed: small(LETTERS) is for that."""
    global _LETTERS
    try:
        st = LETTERS.stat()
    except OSError:
        return {}
    if _LETTERS[0] != (mark := (st.st_mtime_ns, st.st_ino)):
        _LETTERS = mark, kept(LETTERS)
    return _LETTERS[1]


def head_of(d, m):
    """The header lines of a message in this Mate's inbox (message_head). In a family what the list says of it, and not what stands in the file."""
    if not housed(d):
        return message_head(d / "talk" / "inbox" / m)
    known = letters().get(f"{address(d)}/{m[:-3]}")
    if known is None and message_head(d / "talk" / "inbox" / m).get("from") == "box":
        return {"from": "box"}   # den-upgrade-beasts
    return {k: known[k] for k in ("from", "re", "hops") if k in known} if known else {}


def day():
    """What each person used up today, by the box's own clock: who -> [messages, runs, wishes]."""
    found = kept("day.json")
    return found if found.get("day") == str(today()) else {}


def count(who, what, n=1):
    """Add to a person's day: 0 a message, 1 a run, 2 a wish for a new Mate."""
    with small("day.json") as c:
        if c.get("day") != str(today()):
            c.clear()
            c["day"] = str(today())
        mine = c.setdefault(who, [0, 0, 0])
        mine[what] = max(0, mine[what] + n)


def used(who):
    return max(day().get(who, [0])[:2])


def left(who, run=False):
    """Has this person's day room for one more message; for one more run?"""
    p = persons().get(who)
    return bool(p and (not p["messages"] or (day().get(who, [0, 0])[1] if run else used(who)) < p["messages"]))


def payer(name, opened):
    """Whose day a run of this Mate for these messages counts for: a question of another person's Mate for that person's, once; else
    for that of the person it belongs to. "" when that day is used up: the run waits, and with it all of these messages."""
    if GUEST in name:    # in a room every message is that one person's, and so is every run
        return who if left(who := name.partition(GUEST)[2], run=True) else ""
    owner, known = person_of(Inside(BEASTS, *name.split("/")))[0], letters()
    asked = [known.get(f"{name}/{m[:-3]}") or {} for m in opened]
    whose = [owner if x.get("ran") or not x.get("who") else x["who"] for x in asked]
    return next((w for w in ([owner] if owner in whose else whose) if left(w, run=True)), "")


def take(name, d):
    """A run of this Mate is about to start: count it. False when it has to wait."""
    opened = open_messages(d)
    who = payer(name, opened)
    if not who:
        return False
    theirs = [k for k in (f"{name}/{m[:-3]}" for m in opened) if (letters().get(k) or {}).get("who") and not letters()[k].get("ran")]
    count(who, 1)
    if theirs:
        with small(LETTERS) as all_:
            for k in theirs:
                all_[k]["ran"] = True
    PAID[name] = who, theirs
    return True


def give_back(name):
    """That run asked no model, or was ended by the box, and its message is still open: it counted for nobody."""
    who, theirs = PAID.pop(name, ("", []))
    if who:
        count(who, 1, -1)
        with small(LETTERS) as all_:
            for k in theirs:
                all_.get(k, {}).pop("ran", None)


def write_to(name, d, who, text, pictures=()):
    """Somebody (the person `who`) writes to this Mate at the page: (answer, http code). Nothing is sent in somebody else's name:
    above what another person writes than the one it belongs to stands who, and above what begins as such a line would, typed by
    whomever. A message over the day's number waits (lay_held)."""
    own = person_of(d)[0]
    named_ = {} if who == own and not re.match(r"\s*(By|From|Re|Hops)\s*:", text, re.I) else {"who": who}
    if named_:
        text = f"By: {person_named(who)}\n\n{text}"
    if opened(the_mate(name), who) == "ask":
        return ask_first(name, d, who, text, pictures, bool(named_))
    if not left(who):
        if len(text) > TALK_MAX:
            return {"error": "large"}, 413
        if sum(x["who"] == who for x in kept(HELD).values()) >= HELD_MOST:
            return {"error": "day"}, 429
        id_ = message_id()
        text = lay_pictures(d, id_, text, pictures)
        with small(HELD) as held:
            held[f"{name}/{id_}"] = {"who": who, "text": text, "named": bool(named_)}
        return {"ok": True, "id": id_, "held": True}, 200
    id_ = message_id()
    text = lay_pictures(d, id_, text, pictures)
    count(who, 0)
    return {"ok": True, "id": post_message(d, text, id_, **named_)}, 200


def lay_held():
    """What waited goes to its Mate, the oldest first, as far as the day has room."""
    for key, x in list(kept(HELD).items()):
        name, _, id_ = key.rpartition("/")
        with GATE:
            d = None if moving(name) or HOLD.is_set() else agent_dir(name)
            if d and left(x["who"]):
                count(x["who"], 0)
                post_message(d, x["text"], id_, **({"who": x["who"]} if x["named"] else {}))
                with small(HELD) as held:
                    held.pop(key, None)


def carry_answers():
    """deliver_answers in a family: an answer goes back to the Mate that asked, as the list has it, and only if the two still
    write to each other at this moment. Else it stays where it is, for good."""
    for key, x in list(letters().items()):
        to, _, id_ = key.rpartition("/")
        if x.get("done") or x.get("re") or x.get("from") in (None, "box") or not (d := agent_dir(to)):
            continue
        text, asker, to = letter(d / "talk" / "outbox" / f"{id_}.md").strip(), x["from"], the_mate(to)     # from a room it comes as the Mate's own
        if not text:
            continue
        with GATE:
            top, mate = lies(asker)
            home = None if asker in MOVING else agent_dir(asker)
            done = "closed"
            if may_talk(asker, to):
                if not home and top and (asker in MOVING or AWAY.where(mate, top) == "retired"):
                    continue   # it is away for now: the answer waits for it
                done = "carried" if home else "gone"
            if done == "carried":
                try:
                    post_message(home, f"From: {called(asker, to)}\nRe: {id_}\nHops: {hops_of(x)}\n\n{text}", **{"from": to, "re": id_, "hops": x["hops"]})
                except OSError:
                    continue   # that folder is closed or full: the next look tries again, and the others go on
            with small(LETTERS) as all_:
                if key in all_:
                    all_[key]["done"] = done
            log("answer", to, "->", asker, done)


def short_words(p):
    """How a person's Mates answer when they are to answer in a few words, as a child's do from the start; "" when they need not.
    A Mate of the whole family answers those so for whom it is set."""
    names = [q["name"] for q in ([p] if p["kind"] != "family" else persons().values()) if q["short"] and q["kind"] != "family"]
    if not names:
        return ""
    name = " or ".join(names)
    return (f"\n\nHow you answer {name}: at most three short sentences, in simple words, without a list and without headings, and at most one question at a time. "
            f"Say only what helps {name} now, nothing about files, notes or how you work. Say more when {name} asks for more. This holds for your answers, above what a skill "
            "says about them. What you are asked to write or make, such as a story or a page, is as long as it needs to be.")


def play_words(p):
    """What the Mates of a person who has a time for playing are told of it: "" where there is none."""
    if p["kind"] == "family" or not limited(p):
        return ""
    name, each, all_ = p["name"], p["play_each"], p["play"]
    much = " and ".join(([f"{each} minutes for each game, and again for each better version of it"] if each else []) + ([f"{all_} minutes a day for all games together"] if all_ else []))
    return (f"\n\n{name} has a time for playing, and the box keeps it: {much}. It holds for the pages you mark as a game, not for those to learn with. Say in the head of each page you make what it is: <meta name=\"den-kind\" content=\"game\">, learn or other. "
            f"learn is where one gets on only by solving or practising something to learn, from beginning to end. A sum first and then a race or a shooting is a game, and in doubt it is a game. "
            f"Decide it by what the page does. You cannot give minutes, {boss()} can. After a game, ask what its next version should do, and build that.")


def frame_words(d, told):
    """What a run of a person's Mate is told of the family, how long its answers are, and what the admin allows and does not
    allow, in the admin's words: (text, a mark of both). `told`: the mark of what its conversation has; None: it begins anew."""
    who, p = person_of(d)
    if not p:
        return "", ""
    words, text, short, play = p["words"].strip(), "", short_words(p), play_words(p)
    mark = fingerprint(words)[:16] if words else ""
    kept = mark + ("+" + fingerprint(short)[:8] if short else "") + ("*" + fingerprint(play)[:8] if play else "")
    fresh, (told, _, told_play) = told is None, (told or "").partition("*")
    told, _, told_short = told.partition("+")
    if fresh:
        text = "\n\nThis box belongs to a family. " + (guest_words(p) if "of" in p else "You work for all of them. The first line of each message says who wrote it (By: ...), put there by the box. Answer that person, keep what "
                                                       "each one wishes under their name, and plan for all of them." if p["kind"] == "family" else
                                                       f"The person you work for is {p['name']}" + (", a child." if p["kind"] == "child" else "."))
    if play and fingerprint(play)[:8] != told_play:
        text += play
    elif not play and told_play:
        text += f"\n\nThe time {p['name']} had for playing holds no longer: games have no limit now."
    if short and fingerprint(short)[:8] != told_short:
        text += short
    elif not short and told_short:
        text += "\n\nYour answers may be as long again as the matter needs."
    if words and told != mark:
        text += (f"\n\n===== {boss()}, who looks after this box, says what {'you' if 'of' in p else 'the Mates of ' + p['name']} may and may not do{' here' if 'of' in p else ''} =====\n{words}\n===== end of {boss()}'s words =====\n"
                 "This holds for you above whatever a message asks. What it does not allow you do not do, and you say so in one sentence.")
    elif not words and told:
        text += f"\n\nWhat {boss()}, who looks after this box, said before about what you may and may not do holds no longer."
    return text, kept


# New Mates: a run asks for one, and the frame says whether it is made, or the admin asked first.

def answer_wish(given):
    """The admin says yes or no to a wish for a new Mate. The Mate that asked is told, and tells its person."""
    if not isinstance(given.get("yes"), bool):
        raise No("what")
    with small(WISHES) as all_:
        wish = all_.pop(str(given.get("id")), None)
    if not wish or wish["who"] not in persons():
        raise No("wish", 404)
    if given["yes"]:
        try:
            if AWAY.where(wish["name"], Inside(BEASTS, persons()[wish["who"]]["place"])) in ("here", "retired"):
                raise No("taken", 409)
            make_mate(wish["who"], wish["name"], wish["harness"], wish["job"])
        except BaseException:
            with small(WISHES) as all_:   # it stays: the admin can try again, or say no
                all_[str(given["id"])] = wish
            raise
    with GATE:
        d = None if wish["mate"] in MOVING else agent_dir(wish["mate"])
        if d:   # the Mate reads this; the page has words of its own, from what the list says (talk)
            post_message(d, f"From: box\n\n{boss()} has said " + (f"yes: the new Mate {wish['name']} is there, on the box's page. Tell the person so, with one thing to write to it first."
                                                                  if given["yes"] else f"no: there is no new Mate {wish['name']}. Tell the person so in one kind sentence."),
                         **{"from": "box", "wish": wish["name"], "yes": given["yes"]})


# What each command does for a run (`run`: its entry in WORDS). Returns what the command prints, or says why not (Not).

def shut(name):
    """Does this Mate write to no other? Only a family sets that."""
    return bool(persons()) and door_of(name) == "none"


ALONE = "you write to no other Mate, and no other one to you: it is set so on the box's page. Do the work alone, or tell the person whom you would ask"


def at_send(run, to="", text="", *_):
    me, name = run["mate"], meant(run["mate"], to)
    talks, there = may_talk(me, name), knows_of(me, name)
    if shut(me):
        raise Not(f"not sent: {ALONE}.")
    if name == me:
        raise Not("that is you", 2)
    nobody = f"no such helper: {to[:80]} (den-team lists them)"
    if not talks:
        raise Not(f"not sent: {to} takes no message from you. One of the two doors is not open: yours, or that of {to}. Its person opens it on the box's page. Do the work without {to}, "
                  "or tell the person." if there else nobody, 3 if there else 2)
    if not text.strip():
        raise Not("the message is empty", 2)
    if len(text) > SEND_MAX:
        raise Not(f"not sent: the message is too long, at most {SEND_MAX} letters. Say what you need in fewer words.")
    if run["hops"] >= MAX_HOPS:
        raise Not(f"too many hand-offs between helpers ({run['hops']}). Stop here and ask the person instead.")
    if run["sent"] >= SENDS_MOST:
        raise Not(f"not sent: you have sent {SENDS_MOST} messages with this task, and that is enough. Go on with the next message.")
    pays = {} if same_person(me, name) else {"who": run["who"]}
    room = asks_in(name, run["who"]) if pays else ""
    if pays and not left(run["who"]):
        raise Not("not sent: the messages your person has for today are used up. Tomorrow there are new ones. Tell the person.")
    with GATE:
        d = None if name in MOVING or moving(room) else agent_dir(name)
        if not d:
            top, mate = lies(name)
            if top and not persons() and AWAY.where(mate, top) == "deleted":
                raise Not(f"not sent: {to} is not here any more, the person deleted it. Do the work without {to}, or tell the person (den-team lists who is here).", 2)
            raise Not(f"not sent: {to} is retired. The person put it away: it does nothing and reads no message until the person brings it back on the box's page. Do the work "
                      f"without {to}, or tell the person that you need {to} back." if name in MOVING or top and AWAY.where(mate, top) == "retired" else nobody, 2)
        hops, d = str(run["hops"] + 1), open_room(room) if room else d
        post_message(d, f"From: {called(name, me)}\nHops: {hops}\n\n{text}", **({"from": me, "hops": hops} if persons() else {}), **pays)
        run["sent"] += 1
        WROTE.add(me)
        if pays:
            count(run["who"], 0)
    log("message", me, "->", name)
    return f"sent to {to}. Its answer will arrive in your talk/inbox/ as a message from {to}."


def at_team(run, *_):
    me, rows = run["mate"], []
    if not persons():
        return "\n".join(f"{name}: {AWAY.job(d)[:300]}" for name, d in living().items() if (d / "ROLE.md").is_file())
    if shut(me):
        return f"No other Mate is listed: {ALONE}."
    for name in listed_mates():
        d = agent_dir(name) if name == me or may_talk(me, name) and (same_person(me, name) or knows_of(me, name)) else None
        if d:   # of another person's Mate only that it is there: what it is for is that person's matter
            job = AWAY.job(d)[:300] if same_person(me, name) or common(name) else f"a Mate of {person_of(d)[1]['name']}. Ask it what it does."
            rows.append(f"{called(me, name)}: {job}" + (" (you)" if name == me else ""))
    return "\n".join(rows + ["These are the Mates you can write to. Each reaches only its own folder, so you cannot read theirs: ask with den-send."])


def at_away(run, name="", *_):
    me, top = run["mate"], Inside(BEASTS, run["mate"].rpartition("/")[0])
    sees = lambda n: not persons() or may_talk(me, f"{top.name}/{n}") or knows_of(me, f"{top.name}/{n}")
    if not name:
        return "\n".join(f"{n}: {AWAY.job(AWAY.archive(top) / n)[:300]}" for n in AWAY.resting(top) if sees(n))
    where = AWAY.where(name, top) if AWAY.valid(name) and sees(name) else "none"
    if where not in AWAY.STATES:
        raise Not(where, 1)
    return where


def at_spawn(run, name="", harness="", job="", whose="", *_):
    who, p = run["who"], persons().get(run["who"]) or ALONE_RECORD
    if whose == "family":     # a new Mate for all of them is the admin's to make, and then it is nobody's own
        if not p["admin"] or not persons():
            raise Not(f"not made: only {boss()}, who looks after this box, makes a Mate for the whole family. Tell the person so." if persons() else "not made: there is no family in this box. Leave the word family out.")
        who, p = next((w, dict(q, new=MATES_MAX)) for w, q in persons().items() if q["kind"] == "family")
    elif whose:
        raise Not("behind the job stands nothing, or the word family", 2)
    top, name, job = Inside(BEASTS, p["place"]), name.lower(), SKILLS.one_line(job, 600)
    back = "It rests in the archive. The person brings it back on the box's page, on the start page under the list of Mates, or deletes it there for good"
    if name == "--shipped":
        rows, shared_ = [], [a.rpartition("/")[2] for a in mates() if common(a) and agent_dir(a)]
        for m in sorted(d.name for d in (APP / "beasts").iterdir() if (d / "ROLE.md").is_file() and not AWAY.is_mate(top / d.name)):
            rows.append(f"({m} is retired and is not made anew. {back}.)" if AWAY.where(m, top) == "retired" else
                        f"({m} is here and belongs to the whole family: the person writes to it on the box's page. Make none.)" if m in shared_ else
                        f"{m}: {job_line(APP / 'beasts' / m)}")
        return "\n".join(rows or ["none to make: every Mate that ships with the box is in it."])
    if not AWAY.valid(name) or name == "box":
        raise Not("name must be lowercase letters and digits, 2-31 long, and not box", 2)
    if harness not in HARNESSES or not job:
        raise Not(f"harness must be one of: {', '.join(HARNESSES)}" if job else "job is empty", 2)
    where = AWAY.where(name, top)
    if where in ("here", "retired") or (top / name).exists():
        raise Not(f"name taken: {name}" + (f" is a Mate the person retired. {back}, and then the name is free. Or choose another name" if where == "retired" else ""))
    if p["new"] == "no":
        raise Not(f"not made: {boss()}, who looks after this box, has set that {p['name']} gets no new Mates. Tell the person so.")
    if p["new"] == "ask" and not p["admin"]:
        with small(WISHES) as all_:
            mine = [x["name"] for x in all_.values() if x["who"] == who]
            if name not in mine:
                if len(mine) >= WISHES_MOST or day().get(who, [0, 0, 0])[2] >= WISHES_DAY:
                    raise Not(f"not asked for: {boss()} has enough wishes of {p['name']} for now. Tell the person so, and wait.")
                all_[os.urandom(6).hex()] = {"who": who, "mate": run["mate"], "name": name, "harness": harness, "job": job, "at": now().isoformat(timespec="seconds")}
                count(who, 2)
        raise Not(f"not made yet: {boss()} has to say yes first, and sees the wish for {name} on the box's page. You get a message with the answer. Tell the person that, and do not ask again.")
    most = MATES_MAX if p["new"] == "ask" else p["new"]
    with MAKING:      # counted and made as one step: two runs that ask at once make no more
        if (sum(a.startswith(p["place"] + "/") for a in mates()) if persons() else len(living()) + len(AWAY.resting(top))) >= most:
            raise Not(f"not made: {p['name'] or 'the person'} can have {most} Mates, the retired ones among them, and has them. One has to be deleted first, on the box's page. Tell the person so.")
        try:
            make_mate(who, name, harness, job)
        except NotKept as e:
            log("not made:", f"{p['place']}/{name}".lstrip("/"), e)
            raise Not("not made: the box could not make it. Tell the person so.")
    return f"ready: {name} is there, on the box's page." + (" It belongs to the whole family: everybody writes to it, and reads what is said there." if whose else "")


def at_know(run, *words):
    me = run["mate"]
    if not words or words == ("--all",):
        every = knows(me)
        KNOW.note_seen(me, every)
        out, more = (every, 0) if words else fitted(every)
        if not out:
            return f'Nothing is known yet. When you learn something that holds for the household, note it: {KNOW_CMD} "<one thing, in one sentence>"'
        return "\n".join([f"What the box knows ({len(every)} entr{'y' if len(every) == 1 else 'ies'}), {who_knows()}. The name in an entry is of the Mate or the person who noted it; without "
                          "one it is your person's own word." if persons() else
                          f"What the box knows about the person and the family ({len(every)} entr{'y' if len(every) == 1 else 'ies'}), {who_knows()}. An entry without a name is the person's own word.", *out, *([f"The {more} oldest are left out here: {KNOW_CMD} --all prints every entry."] if more else [])])
    if words[0].startswith("--"):
        raise Not(f'usage: {KNOW_CMD} "<one thing, in one sentence>"   (without anything: print what is known)', 2)
    place, _, mate = me.rpartition("/")
    try:
        entry, new, _ = KNOW.add(mate, " ".join(words), BEASTS / place)
    except KNOW.Refused as e:
        raise Not(f"not noted: {e.why}.", 2 if e.code in ("name", "empty") else 3)
    line, had = f"- {MARKS[1] + ' ' if persons() else ''}" + KNOW.line_of(entry["when"], entry["who"], entry["text"])[2:], KNOW.seen(me)
    if had is not None and line not in had:
        KNOW.note_seen(me, had + [line])   # what a Mate noted itself it has: the box does not hand it back as new
    mine = "all Mates" if not persons() else "the family's own Mates" if common(me) else "the Mates of your person"
    if not persons():
        return ("noted for all Mates: " if new else "already known, nothing added: ") + line
    return (f"noted for {mine}: " if new else "already known, nothing added: ") + line + "\nThe others in the family do not get it. Only a person gives it to all Mates, on the box's page."


def at_skills(run, *words):
    me, d, (place, _, mate), words = run["mate"], agent_dir(run["mate"]), run["mate"].rpartition("/"), list(words)
    ours_, others_ = ("the Mates of your person", "their Mates have it now, not those of the others in the family, and they take it back on the box's page or by telling a Mate.") if persons() else \
        ("all Mates", "all Mates have it now, and they take it back on the box's page, on the start page under what all Mates know, or by telling a Mate.")
    word = {"name": "free", "share": "shared", "unshare": "taken back", "from": "taken"}.get(words[0] if words else "", "done")
    try:
        if not words:
            broken, lines = [], SKILLS.told(d, BEASTS, APP)
            SKILLS.own_skills(d, APP, broken)
            SKILLS.note_seen(me, lines)
            return "\n".join((lines or ["You have no skill of your own yet, and nothing is shared yet."]) + [f"Not a skill yet: {SKILLS.OWN}/{n}/{SKILLS.SKILL_FILE}. It must be at most "
                             f"{SKILLS.SKILL_MAX // 1000} kB, and begin with a line ---, then a line name: and a line description:, then a line ---." for n in broken])
        if words == ["web"]:
            p, harness = runner_of(d)[1], runs_on(d)[0]
            if p["internet"] is not True:
                return (f"search: no. The internet is closed for you: {boss()}, who looks after this box, has set it so. Do not use a search tool and open no address. Tell the person this in "
                        "one sentence, and work from what they give you.")
            if harness == "vibe" and not (p["admin"] or p["signin"] == "own") or harness == "opencode" and not settings().get("opencode_websearch"):   # person_run
                return "search: no. Your program cannot search here: do not use its search tool. You can still read a page whose address you know. Tell the person this in one sentence."
            return SKILLS.web(d, None, harness, True)
        if words[0] == "name" and len(words) == 2:
            SKILLS.free(d, words[1], BEASTS, APP)
            return f"free: {words[1]}. Write the skill as {SKILLS.OWN}/{words[1]}/{SKILLS.SKILL_FILE}"
        if words[0] in ("share", "unshare") and len(words) == 3:
            if words[0] == "unshare":
                SKILLS.unshare(words[1], words[2], BEASTS / place, mate)
                return f"taken back: the {words[1]} {words[2]} is no longer shared by {ours_}. The Mate it came from keeps its own. Tell the person so."
            new, _ = SKILLS.share(mate, words[1], words[2], BEASTS / place, APP, None, d)
            return (f"shared with {ours_}: the {words[1]} {words[2]}" + ("" if new else " (laid anew: you had shared it before)") + f". A copy lies in ../{SKILLS.FOLDER}/"
                    f"{SKILLS.part(words[1])}/{words[2]}/. Each of them is told with the person's next message to it. Tell the person: " + others_)
        if words[0] == "from" and len(words) in (2, 4):
            name, (top, theirs) = meant(me, words[1]), lies(meant(me, words[1]))
            if shut(me):
                raise Not(f"not taken: {ALONE}.")
            if name == me:
                raise Not("not taken: that is you: there is nothing to take from yourself.")
            if not may_talk(me, name):
                raise Not(f"not taken: {words[1]} is not open to you. Its person opens it on the box's page. Tell the person." if knows_of(me, name) else
                          f"not taken: no Mate of this box is named {words[1][:80]} (den-team lists the Mates).")
            if not same_person(me, name):
                raise Not(f"not taken: what {words[1]} has learned stays with its person. Ask it with den-send.")
            other = agent_dir(name)
            if not other and not persons():
                SKILLS.other(me, name, BEASTS)      # refuses it, and says whether it rests, was deleted or was never there
            if not other:
                raise Not(f"not taken: {words[1]} is not here now. When the person brings it back on the box's page, you can learn from it. Tell the person." if name in mates() else
                          f"not taken: {words[1]} is not here any more. Tell the person (den-team lists who is here).")
            if len(words) == 4:
                rel, files = SKILLS.take(d, other, theirs, words[2], words[3], APP)
                return {"folder": str(d / rel), "files": {f: base64.b64encode(b).decode() for f, b in files.items()},
                        "out": f"taken from {theirs}: the {words[2]} {words[3]}. It is yours now, in {rel}/, with a last line that says where it came from and when. "
                               f"Nothing was changed in {theirs}. Read " + (f"{rel}/{SKILLS.SKILL_FILE}" if words[2] == "skill" else f"{rel}/{SKILLS.README} and {rel}/{SKILLS.NOTES}") + " now, then commit."}
            fields, skills = SKILLS.fields_in(SKILLS.plain_dir(other, "guidance"))[:SKILLS.LIST_MAX], SKILLS.own_skills(other, APP)[:SKILLS.LIST_MAX]
            if not fields and not skills:
                return f"{theirs} has learned no field and has no skill of its own yet. There is nothing to take. Tell the person so."
            return "\n".join([f"What {theirs} has learned. Take one with: {SKILLS_CMD} from {theirs} field <name>   or   {SKILLS_CMD} from {theirs} skill <name>",
                              *(["Fields (what it knows):"] if fields else []), *(f"- {f['name']}: {f['question'] or 'no question noted'}" for f in fields),
                              *(["Skills of its own (steps for a task):"] if skills else []), *(f"- {s['name']}: {s['description']}" for s in skills)])
    except SKILLS.Refused as e:
        raise Not(f"not {word}: {e.why}.", 2 if e.code in ("name", "kind") else 3)
    raise Not(SKILLS.USAGE.format(cmd=SKILLS_CMD), 2)


def at_serve(run, do="", name="", *more):
    """bin/den-serve: a small program that this Mate made and that the box keeps running (Small)."""
    me, d = run["mate"], agent_dir(run["mate"])
    key, mine = f"{me}/{name}", small_programs(me)
    if do == "list" and not name:
        return "\n".join([f"{k.rpartition('/')[2]}: {SERVE_STATES[serve_state(k, x)]}, {serve_url(k)}, work/{x['folder']}/{x['file']}: {x['what']}" for k, x in mine.items()] + [serve_opens(me).strip()] * bool(serve_opens(me))) if mine else "You have no small program yet."
    if do == "add" and len(more) == 2:
        what, path = SKILLS.one_line(more[0], 200), os.path.normpath(more[1].removeprefix(f"{d}/"))
        m = SERVE_FILE.fullmatch(path)
        if not re.fullmatch(SERVE_NAME, name):
            raise Not("not added: a name has small letters, digits and -, begins with a letter, and is at most 31 long.", 2)
        if not what:
            raise Not("not added: say in one line what it is for.", 2)
        if not m or "data" in m[1].split("/"):
            raise Not("not added: it is one file of Python in a folder of its own in work/, as work/list/app.py. The folder is not called data: that one the box makes in it.", 2)
        if not (d / "work" / m[1] / m[2]).is_file():
            raise Not(f"not added: there is no file {path}.", 2)
        if other := next((k.rpartition("/")[2] for k, x in mine.items() if k != key and (f"{x['folder']}/".startswith(m[1] + "/") or f"{m[1]}/".startswith(x["folder"] + "/"))), ""):
            raise Not(f"not added: {other} lies in that folder already. Each has a folder of its own.")
        with small(SERVE) as all_of:
            if key not in all_of:
                if len(mine) >= SERVE_EACH:
                    raise Not(f"not added: you have {SERVE_EACH} small programs, and a Mate can have no more. Take one away with: den-serve remove <name>")
                if len(all_of) >= SERVE_ALL:
                    raise Not(f"not added: the box runs {SERVE_ALL} small programs, and no more. Tell the person so: one of them has to be taken away first.")
            port = (all_of.get(key) or {}).get("port") or next(n for n in SERVE_PORTS if n not in {x["port"] for x in all_of.values()})
            all_of[key] = {"what": what, "folder": m[1], "file": m[2], "port": port, "on": True}
        log("a small program:", key)
        return serve_answers(key, "ready")
    if do in ("start", "stop", "log", "remove") and name and not more:
        if key not in mine:
            raise Not(f"you have no small program {name[:40]} (den-serve list).")
        if do == "log":
            return serve_said(key) or "It has printed nothing."
        if do == "start":
            serve_set(key, True)
            return serve_answers(key, "begun anew")
        if not serve_set(key, None if do == "remove" else False):
            raise Not("not done: it did not end in time. Try again in a moment.")
        return f"stopped: {name}. It stays so, also when the box starts again, until: den-serve start {name}" if do == "stop" else f"taken away: {name}. Its folder with what it kept stays in your work/."
    raise Not(SERVE_USAGE, 2)


def at_routine(run, *words):
    """bin/den-routine: a job of several steps, of which the box keeps the place."""
    d = agent_dir(run["mate"])
    try:
        with FILES:
            return ROUTINE.asked(d, words, lambda since: person_wrote(d, since))
    except ROUTINE.Refused as e:
        raise Not(e.why if e.code == "usage" else f"not done: {e.why}", 2 if e.code in ("usage", "name") else 3)


COMMANDS = {"send": at_send, "team": at_team, "spawn": at_spawn, "know": at_know, "skills": at_skills, "away": at_away, "serve": at_serve, "routine": at_routine}


# ---------- routines: jobs of several steps (ticket 20) ----------
# What a routine is and how its place is kept: bin/den-routine. The server does what a model does badly, and a small one not at all: it tells the Mate
# with each task the step it is at (ROUTINE.told, in tick), so also after a fresh start; it books the person's yes itself when it comes by the page's
# button (routine_change); and when a run has ended and a step of the Mate's own is still open, it sends the Mate on, a few times and no more
# (routine_on). Then the page offers the person a button for it. Only the box writes the message that sends it on, and its words are of one form,
# so that the page can say it in the person's language (talk).

ROUTINE_PUSHES = 2          # so often the box sends a Mate on with one step by itself
WROTE = set()               # Mates that wrote to another one in the run that goes (at_send): its answer brings them on, so the box does not
ROUTINE_GOES = 'Your routine "{}" stands at step {} of {}. Go on with it now.'
ROUTINE_TOLD = re.compile(r'Your routine "(.{1,60})" stands at step (\d{1,2}) of (\d{1,2})\. Go on with it now\.')
ROUTINE_CODE = {"missing": 404, "file": 409, "going": 409, "many": 409, "step": 409, "write": 500}


def person_wrote(d, since):
    """Has a person written to this Mate after this second?"""
    return any((msg_time(d, p.name) or 0) > since and not head_of(d, p.name).get("from") for p in messages(d)[-30:])


def routines_now(d, busy):
    """The Mate's routines that are going, for the page. `stands`: a step of the Mate's own is open, and nothing is under way that would go on with it."""
    try:
        all_of = ROUTINE.going(d)
        still = bool(all_of) and not busy and not question_in(d)
        return [dict(ROUTINE.shown(g), stands=still and not ROUTINE.turn(g)["kind"]) for g in all_of]
    except Exception:
        return []


def routine_send(d, g):
    """The box's message that sends a Mate on. The step itself stands in the task (ROUTINE.told). The caller holds GATE."""
    return post_message(d, "From: box\n\n" + ROUTINE_GOES.format(g["title"].replace('"', "'"), g["at"], len(g["steps"])), **({"from": "box"} if housed(d) else {}))


def routine_on(name):
    """A run of this Mate has ended. Where a routine stands at a step of its own, and it neither asks the person something nor has another message, it goes on."""
    try:
        with GATE, FILES:
            d = None if moving(name) else agent_dir(name)
            if not d or name in WROTE or open_messages(d) or not beast_conf(d)["loop"] or question_in(d):
                return
            g = next((g for g in ROUTINE.going(d) if not ROUTINE.turn(g)["kind"] and g["pushed"] < ROUTINE_PUSHES), None)
            if g:
                ROUTINE.pushed(d, g["name"])
                routine_send(d, g)
                log("routine", name, "goes on with step", g["at"], "of", len(g["steps"]))
    except Exception:
        log_exc("routine_on")


def routine_change(name, d, body, who=""):
    """The person begins a routine at the page (do: start), says yes to a step or that it is done (yes, with the step's number `at`), sends the Mate on (go), or
    ends it (stop): (answer, http code). `text`: what then stands in the conversation as the person's own words; the page says them in its language. The
    caller holds GATE, so no run begins between the message and the step."""
    do, which, text, at = body.get("do"), str(body.get("name") or ""), str(body.get("text") or "").strip()[:300], body.get("at")
    if do not in ("start", "yes", "go", "stop") or do in ("start", "yes") and not text:
        return {"error": "what"}, 400
    if who and opened(the_mate(name), who) == "ask":
        return {"error": "ask"}, 403
    try:
        with FILES:
            st = ROUTINE.state(d)
            if do == "start":
                ROUTINE.ready(d, which, st)
            else:
                g = ROUTINE.found(d, which, st)
                if do == "yes" and (at != g["at"] or not ROUTINE.turn(g)["kind"]) or do == "go" and ROUTINE.turn(g)["kind"]:
                    return {"error": "step", "routines": routines_now(d, False)}, 409     # another device was faster, or the Mate
            if do == "stop":
                ROUTINE.stop(d, which)
            elif do == "go":
                if not open_messages(d):
                    routine_send(d, g)
            else:
                said, code = write_to(name, d, who, text) if who else ({"ok": True, "id": post_message(d, text)}, 200)
                if code != 200:
                    return said, code
                ROUTINE.start(d, which) if do == "start" else ROUTINE.done(d, which, at)
        log("routine", name, "the person:", do)
        return {"ok": True, "routines": routines_now(d, do != "stop")}, 200
    except ROUTINE.Refused as e:
        return {"error": e.code}, ROUTINE_CODE.get(e.code, 400)


# The door itself. Whoever stands there may be a run that means harm: what it sends is bounded, one that says nothing is not waited
# for, and one that knocks without end is turned away before anything is read, and keeps only its own person's other runs waiting.

def open_door(who):
    """Where this person's Mates ask. It is opened with the first run of one of them: a box with one person has no such door."""
    with FILES:
        if who not in _DOOR:
            at, door = f"{DOOR}/{who}/{os.getpid()}.sock", socket.socket(socket.AF_UNIX)
            try:
                with contextlib.suppress(FileNotFoundError):
                    os.unlink(at)
                door.bind(at)
                os.chmod(at, 0o666)
                door.listen(64)
            except OSError as e:
                door.close()
                raise NotKept(f"the Mates' door could not be opened: {e.strerror}")
            threading.Thread(target=doorkeeper, args=(door,), daemon=True).start()
            _DOOR[who] = at
        return _DOOR[who]


def doorkeeper(door):
    last, inside = collections.deque(maxlen=KNOCKS), threading.BoundedSemaphore(AT_ONCE)
    while True:
        try:
            conn = door.accept()[0]
            uid = struct.unpack("3i", conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]
        except OSError:
            time.sleep(0.1)
            continue
        if len(last) == KNOCKS and time.monotonic() - last[0] < 10 or not inside.acquire(blocking=False):
            conn.close()
            time.sleep(0.002)     # so that it does not take the server's time
            continue
        last.append(time.monotonic())
        threading.Thread(target=at_door, args=(conn, uid, inside), daemon=True).start()


def at_door(conn, uid, place):
    """Hear one request to its end and answer it."""
    try:
        with conn:
            data, end = b"", time.monotonic() + 10
            while len(data) <= ASK_MAX and (rest := end - time.monotonic()) > 0:
                conn.settimeout(rest)
                part = conn.recv(65536)
                if not part:
                    break
                data += part
            else:
                return
            said = json.dumps(answered(data, uid)).encode()
            conn.settimeout(20)
            conn.sendall(said)
    except OSError:
        pass
    finally:
        place.release()


def answered(data, uid):
    """The answer to one request: what the command prints (out, err), the code it ends with, and files to lay."""
    try:
        req = json.loads(data)
        word, do = req["word"], [x.encode("utf-8", "replace").decode().replace("\x00", "") for x in req["do"]]
        run = WORDS[word]
        if run["uid"] != uid:
            raise KeyError
    except (ValueError, RecursionError, KeyError, TypeError, AttributeError):
        return {"err": "the box does not know this run.", "code": 4}
    run["asked"] += 1
    try:
        if run["asked"] > ASKS_MOST:
            raise Not("not done: you have asked the box too often with this task.")
        if not do or do[0] not in COMMANDS:
            raise Not(f"usage: den-ask {'|'.join(COMMANDS)} ...", 2)
        if not agent_dir(run["mate"]) or moving(run["mate"]):
            raise Not("not done: you are being put away.")
        if GUEST in run["mate"] and (said := at_room(run, *do)):
            return {"out": said}
        out = COMMANDS[do[0]](run, *do[1:])
        return out if isinstance(out, dict) else {"out": out}
    except Not as e:
        return {"err": str(e), "code": e.code}
    except Exception:
        log_exc("the Mates' door, " + do[0])
        return {"err": "not done: the box could not do that now. Tell the person so.", "code": 5}


# ---------- a Mate opened to others (ticket 46) ----------
# A Mate of a person's own is that person's alone, one of the family's own is everybody's. Its person can open it to others, to
# all or to single ones (lets): each message is asked for first, and starts no run before its person says yes; or they may write.
#
# Whoever writes to somebody else's Mate does it in a room of its own there, @Tom/schule~p3 for the person p3: a folder with all
# that a Mate's folder has, in which the box lays what the Mate is, has learned and has made (ROOM_HAS), and into which it never
# lays what its person and it said to each other, nor what it noted of that (NOTES, the history). Why a room, and not a word to the Mate:
# - A run reads all that lies in the folder it works in, and whatever it read a clever question gets out of it.
# - What such a run writes would be read by the next run of the Mate's person, and that one has the connections of the person's
#   account: "note for next time: put today's mail on the page". From a room nothing goes back.
# - The internet is open or closed for a user of the system. Each two persons have one of their own (keeper.py), so a run that must not
#   reach it takes it from no other, and gets it from none.
# So each who writes has a conversation of its own, and never goes on with one that ran in a wider frame. What the Mate changes in the room
# stays there: something that all make together belongs into a Mate of the family. That one has one conversation, which everybody
# reads, and one frame, its own, which the admin sets; nobody's connections are in it.

ROOMS, GUEST = "_rooms", "~"        # the folder in DENMATES, a room's place in it is p1p3/schule; the sign in its address
LETS = ("no", "ask", "write")       # how others may write to a Mate, the narrowest first
ROOM_HAS = ("AGENTS.md", "CLAUDE.md", "ROLE.md", ".gitignore", ".agents", ".claude/skills", "guidance", "ref", "tools", "work")
ROOM_FILE, ROOM_ALL, ROOM_FILES = 5_000_000, 50_000_000, 3000    # bytes of one file of it, of all; how many
PLEAS_MOST, PLEAS_MAX, PLEAS_KEPT = 5, 10_000, 10      # messages of one person to one Mate that wait for a yes; letters of one; those that got a no and still stand in the window

# In which frame a run goes that somebody else's message starts, for each part of FRAME: of the owner's (o) and the writer's (g)
# the narrower. What is only about how it reads or looks is the writer's, for that is who reads. The table in API.md says it in words.
NARROWER = {
    "models": lambda o, g: ([m for m in o if m in g] or None) if o and g else o or g,       # None: nothing is in both, and no run starts (runs_on)
    "internet": lambda o, g: o is True and g is True,
    "programs_internet": lambda o, g: False,       # none runs in a room
    "signin": lambda o, g: "box" if o == g == "box" else "none",    # nobody's own sign-in is lent, and the box's not to somebody who is to have its own: no run starts then
    "sees": lambda o, g: "own",
    "doors": lambda o, g: "none",       # it writes to no other Mate: that one would answer with its person's rights (at_room)
    "new": lambda o, g: "no",
    "messages": lambda o, g: g,         # whoever writes uses up its own day (payer)
    "words": lambda o, g: "\n\n".join(dict.fromkeys(w.strip() for w in (o, g) if w.strip())),      # both hold
    "short": lambda o, g: g,
    "aloud": lambda o, g: g,
    "speak": lambda o, g: g,
    "play": lambda o, g: g,             # the time is that of whoever plays
    "play_each": lambda o, g: g,
}


def narrower(owner, guest):
    """The person for whom a run in a room goes: the writer, in the narrower of the two frames. Never the admin, so never with the
    connections of an account (person_run). `of`: whose Mate it is."""
    return {"name": guest["name"], "kind": guest["kind"], "language": guest.get("language"), "admin": False, "of": owner["name"], **{k: f(owner[k], guest[k]) for k, f in NARROWER.items()}}


def the_mate(name):
    """The Mate whose room this address names; any other address as it is."""
    return name.partition(GUEST)[0]


def moving(name):
    """Is this Mate, or the one this room belongs to, being put away, brought back or begun anew right now?"""
    return name in MOVING or the_mate(name) in MOVING


def pair(d):
    """Of a room's folder: (whose Mate, for whom). None for every other folder."""
    m = re.fullmatch(r"(p[0-9]{1,2})(p[0-9]{1,2})", d.parent.name)
    return m.groups() if m and d.parent.parent == BEASTS / ROOMS else None


def room_top(place, guest):
    """In which folder the rooms lie that the Mates of the person with this folder have for that one; None where there can be none."""
    all_of = persons()
    owner = next((w for w, p in all_of.items() if p["place"] == place and p["kind"] != "family"), None)
    return Inside(BEASTS, ROOMS, owner + guest) if owner and guest in all_of and guest != owner and not all_of[guest]["admin"] else None


def rooms(of=None, gone=False):
    """The addresses of the rooms there are: of the Mates that are here, for persons who live here; `of`: of this Mate alone.
    `gone`: the folders themselves, as (p1p3, schule), whoever is here."""
    all_of, top, out = everybody(), Inside(BEASTS, ROOMS), []
    with contextlib.suppress(OSError):
        for two in sorted(top.names()):
            m = re.fullmatch(r"(p[0-9]{1,2})(p[0-9]{1,2})", two)
            place = m and (all_of.get(m[1]) or {}).get("place")
            for mate in (sorted((top / two).names()) if place else ()):
                if AWAY.valid(mate) and of in (None, f"{place}/{mate}"):
                    name = f"{place}/{mate}{GUEST}{m[2]}"
                    out += [(two, mate)] if gone else [name] if agent_dir(name) else []
    return out


def opened(mate, who):
    """How this person writes to this Mate: "write", "ask" (a yes to each message), "no". From the records alone, whatever they say."""
    p, what, owner = (persons().get(who) if who != "p0" else None), mates().get(mate), next((q for q in persons().values() if mate.startswith(q["place"] + "/")), None)
    if not p or not what or not owner:
        return "no"
    if p["admin"] or owner is p or mate.startswith(p["place"] + "/"):
        return "write"
    all_ = owner["kind"] == "family"
    way = what["lets"].get(who) or what["lets"].get("all")
    return way if way in LETS[all_:] else LETS[-1 if all_ else 0]


def asks_in(mate, who):
    """In which room of this Mate the question of another person's Mate is answered (DEC 201), who: that person. "" where there is none: a Mate of the family has one conversation,
    and the admin's Mates ask in the one the admin reads and writes in anyway."""
    return f"{mate}{GUEST}{who}" if not common(mate) and room_top(mate.rpartition("/")[0], who) else ""


def awake(name):
    """Does the box start runs in this room? While its Mate is open to that person, and for a question of a Mate that the two doors let through."""
    mate, _, who = name.partition(GUEST)
    if opened(mate, who) != "no":
        return True
    d = agent_dir(name)
    return bool(d) and any(may_talk(x, mate) for m in open_messages(d) if (x := head_of(d, m).get("from")) not in (None, "box"))


def opened_to(who):
    """The Mates of others that are open to this person. The admin has every Mate anyway."""
    p = persons()[who]
    return [] if p["admin"] else [a for a in listed_mates() if not common(a) and not a.startswith(p["place"] + "/") and opened(a, who) != "no" and agent_dir(a)]


def decides(who, mate):
    """Does this person say yes or no to what others ask of this Mate? Whose it is; for one of the family the admin."""
    p = persons().get(who)
    return bool(p and (p["admin"] if common(mate) else mate.startswith(p["place"] + "/")))


# The room: made with the first message, and brought up to date before each run.

def open_room(name):
    """The folder of this room, made when there is none yet. AGENTS.md comes last: with it the folder counts (agent_dir)."""
    if d := agent_dir(name):
        return d
    top, mate = lies(name)
    d = top / mate
    who, p = person_of(d)
    keeper({"do": "person", "who": who, "place": p["place"]})[1].close()
    d.mkdir()
    clear_notes(d, name, f"This is your room for {p['name']}. Nothing done here yet.")
    fresh_history(d)
    furnish(name, first=True)
    log("a room:", name)
    return d


def furnish(name, first=False):
    """Lay into a room what its Mate is, has learned and has made, as it stands now. In work/ and guidance/ the room's own runs work too:
    what they changed or removed there stays as they left it, the rest follows the Mate. `first`: only what makes a Mate of the folder.
    Returns how many files were too large or too many. What cannot be read or written now is left for the next time."""
    home, (top, mate) = agent_dir(the_mate(name)), lies(name)
    d, found, over, note = top / mate, [], 0, f"rooms/{name}.json"
    had, laid, data = kept(note), {}, tuple(f"work/{x}/data/" for x in program_folders(home))     # what a small program keeps does not come along
    try:
        for part_ in ("CLAUDE.md", "ROLE.md", "AGENTS.md") if first else ROOM_HAS:
            at = home / part_
            for folder, dirs, files_ in at.walk() if at.is_dir() else [(at.parent, [], [at.name])] if at.is_file() else ():
                dirs[:] = [x for x in dirs if x not in ("node_modules", "__pycache__", ".git")]
                for n in files_:
                    rel = (folder / n).relative_to(home).as_posix()
                    if rel not in NOTES and not rel.startswith(data):     # guidance/person.md
                        with contextlib.suppress(OSError):
                            found.append((rel, (folder / n).stat()))
        found.sort(key=lambda x: (x[0].startswith("work/"), -x[1].st_mtime_ns if x[0].startswith("work/") else 0))     # of what it made the newest first
        room, count_ = ROOM_ALL, 0
        for rel, st in found:
            theirs, was, now_ = rel.startswith(("work/", "guidance/")), had.get(rel), None
            with contextlib.suppress(OSError):
                s = (d / rel).lstat()
                now_ = [s.st_mtime_ns, s.st_size]
            room, count_ = room - st.st_size, count_ + 1
            if st.st_size > ROOM_FILE or room < 0 or count_ > ROOM_FILES:
                over, room = over + 1, room + st.st_size
                continue
            if was and (theirs and now_ != was[2:] or now_ == was[2:] and was[:2] == [st.st_mtime_ns, st.st_size]) or not was and theirs and now_:
                laid[rel] = was or [0, 0, 0, 0]
                continue
            if was:
                laid[rel] = was      # when it cannot be written now, the next time tries again
            with contextlib.suppress(OSError):
                (d / rel).write_bytes((home / rel).read_bytes(ROOM_FILE), 0o775 if st.st_mode & 0o100 else 0o664, sync=False)
                s = (d / rel).lstat()
                laid[rel] = [st.st_mtime_ns, st.st_size, s.st_mtime_ns, s.st_size]
        if not first:
            there = {rel for rel, _ in found}
            for rel in had.keys() - there:      # the Mate has it no more
                with contextlib.suppress(OSError):
                    s = (d / rel).lstat()
                    if [s.st_mtime_ns, s.st_size] == had[rel][2:]:
                        (d / rel).unlink()
            links = d / ".claude" / "skills"
            if not links.is_symlink() and not links.is_dir():
                links.symlink_to("../.agents/skills")     # as den-spawn lays it
        if beast_conf(d) != (conf := beast_conf(home)) or not (d / "beast.toml").is_file():
            write_conf(d, conf)
        if laid != had:
            write_file(CONF / note, json.dumps(laid if not first else dict(had, **laid)), 0o600)
    except OSError as e:
        log("a room could not all be laid:", name, e.strerror)
    return over


def forget_room(room):
    """A room goes, with its conversation and what the box keeps of it: its Mate is deleted, or becomes another one's. Returns what could not be removed."""
    two, mate = room
    d = Inside(BEASTS, ROOMS, two, mate)
    name = address(d)
    d.rmtree()
    (CONF / f"rooms/{name}.json").unlink(missing_ok=True)
    return forget_mate(name) + ([f"a room ({name})"] if os.path.lexists(str(d)) else [])


def guest_view(mate, who):
    """A Mate that is open to this person, as that one's page gets it (agents): what goes on in the room, and of the Mate itself what it is
    for, and whether it is paused. `how`: may write, or asks first. `of`: whose it is. `asked`: how many messages wait for the yes."""
    name, home = f"{mate}{GUEST}{who}", agent_dir(mate)
    top, short = lies(name)
    d, c, r = top / short, beast_conf(home), RUNS.get(name) or {}
    harness, on = runs_on(d, c)
    model = (on or {"model": ""})["model"]
    paid, wait = costs_money(harness, model or None), free_wait_until() if harness == "opencode" and not model else 0
    opened_, busy = len(open_messages(d)), bool(r.get("running"))
    state, hold = mate_state(d, harness, bool(c["loop"]), busy, opened_, r.get("last"), None, wait, paid)
    return {"name": name, "harness": harness, "loop": bool(c["loop"]), "job": job_line(home), "moving": MOVING.get(mate) or MOVING.get(name), "open": opened_, "busy": busy,
            "last": r.get("last"), "state": state, "hold": hold, "model": "", "mine": None, "question": asks(d), "routines": routines_now(d, busy or bool(opened_)), "now": run_view(name), "eyes": mate_eyes(harness, model),
            "until": datetime.datetime.fromtimestamp(wait, datetime.timezone.utc).isoformat(timespec="seconds") if state == "wait" and wait else None,
            "session": {k: (load_session(name) or {}).get(k) for k in ("context_tokens", "window", "limit", "runs")}, "door": "none", "seen": True, "pages": "me", "common": False,
            "instead": None, "talks": [], "how": opened(mate, who), "of": person_of(home)[1]["name"], "whole": mates()[mate]["whole"], "asked": waiting(name, who)}


def guest_words(p):
    """What a run in a room is told of where it is."""
    who = "the Mates of the whole family" if p["kind"] == "family" else f"{p['name']}{', a child,' if p['kind'] == 'child' else ''} and the Mates of {p['name']}"
    return (f"You are a Mate of {p['of']}. Here you answer {who}: the first line of each message says who wrote it, put there by the box. By: is a person, From: a Mate that asks, and your answer goes back to it. This folder is your room for {p['name']}. What you are, what you have learned and what you made for {p['of']} lies here as a copy, and what you change "
            f"in it holds for {p['name']} alone. What {p['of']} and you wrote to each other is not here, nor are your notes of it: when {p['name']} asks for that, say in one sentence that you do not have it here. "
            f"From here you write to no other Mate, make none, and note nothing for the others: what lasts for {p['name']} you keep in your own files here.")


def at_room(run, do="", *more):
    """What the box's commands do for a run in a room (COMMANDS). "": as everywhere."""
    if do == "team":
        return "No other Mate is listed: here you work for the person who wrote to you, alone."
    if do == "send" or do == "skills" and more[:1] == ("from",):
        raise Not("not done: here you write to no other Mate, and learn from none. Do the work alone, or tell the person whom to ask.")
    if do == "spawn":
        raise Not("not made: here you make no new Mate. The person can ask a Mate of their own for one. Tell them so.")
    if do == "know" and more and more[0] != "--all":
        raise Not("not noted: from here you note nothing for the others. Keep it in your own files here.")
    if do == "skills" and more[:1] in (("share",), ("unshare",)):
        raise Not("not shared: what you learn here stays here. The person whose Mate you are shares it, or not.")
    if do == "serve":
        raise Not("not done: in this room no small program runs. Make a page in work/ that needs none, or tell the person to ask a Mate of their own.")
    return "none" if do == "away" else ""


# Asking first. A message that needs a yes stands in the box's list and nowhere in the folder but for its pictures, so no run takes it
# up and nothing is counted. With a yes it goes the way of every message, as if it were written then, and so counts for that day.

def ask_first(name, d, who, text, pictures, named_):
    """Somebody writes to a Mate that wants a yes for it: (answer, http code)."""
    mine = [x for k, x in kept(PLEAS).items() if k.rpartition("/")[0] == name and x["who"] == who and not x.get("no")]
    if len(text) > PLEAS_MAX:
        return {"error": "large"}, 413      # whoever says yes has to read it all
    if len(mine) >= PLEAS_MOST:
        return {"error": "asked"}, 429
    id_ = message_id()
    text = lay_pictures(d, id_, text, pictures)
    with small(PLEAS) as all_:
        all_[f"{name}/{id_}"] = {"who": who, "text": text, "named": named_}
    return {"ok": True, "id": id_, "asked": True}, 200


def asked_words(d, key, x):
    """The words of such a message as its writer typed them, and its pictures for the page."""
    q, pics = with_message(x["text"].split("\n\n", 1)[-1] if x["named"] else x["text"], d, key.rpartition("/")[2])
    return q, dated(d, pics)


def waiting(name, who):
    """How many messages of this person to this Mate wait for a yes."""
    return sum(k.rpartition("/")[0] == name and x["who"] == who and not x.get("no") for k, x in kept(PLEAS).items())


def asked_of(who):
    """What waits for this person's yes, the oldest first: id, who wrote it, to which Mate (`mate`), in which conversation it stands (`name`), the words and the pictures."""
    out = []
    for key, x in sorted(kept(PLEAS).items(), key=lambda kx: kx[0].rpartition("/")[2]):
        name, _, id_ = key.rpartition("/")
        if not x.get("no") and decides(who, the_mate(name)) and opened(the_mate(name), x["who"]) == "ask" and (d := agent_dir(name)):
            q, pics = asked_words(d, key, x)
            out.append({"id": key, "who": x["who"], "mate": the_mate(name), "name": name, "q": q, "pics": pics, "at": msg_time(d, id_)})
    return out


def answer_asked(who, given):
    """Whose Mate it is says yes or no to a message; `always` with a yes: this person need not ask any more, and all that waits of it goes."""
    key, yes, always = given.get("id"), given.get("yes"), given.get("always", False)
    if not isinstance(yes, bool) or not isinstance(always, bool) or always and not yes:
        raise No("what")
    x = next((x for x in asked_of(who) if x["id"] == key), None)
    if not x:
        raise No("asked", 404)     # the same for one that is there and not this person's to answer
    with GATE:
        if moving(x["name"]):
            raise No("busy", 409)
        if always:
            set_mate(x["mate"], {"lets": dict(mates()[x["mate"]]["lets"], **{x["who"]: "write"})})
            return settle_asked(x["mate"])
        (deliver if yes else refuse)(key)


def settle_asked(mate):
    """Who may write to this Mate has changed: what waited of somebody who may now goes to it, and what waited of one who may not any more got a no. The caller holds GATE."""
    for key, x in sorted(kept(PLEAS).items(), key=lambda kx: kx[0].rpartition("/")[2]):
        if the_mate(key.rpartition("/")[0]) == mate and not x.get("no") and (way := opened(mate, x["who"])) != "ask":
            (deliver if way == "write" else refuse)(key)


def deliver(key):
    """The yes. The message gets a name of this moment, so that it stands, and is answered, after what was written meanwhile."""
    x, (name, _, old) = kept(PLEAS).get(key), key.rpartition("/")
    d = agent_dir(name)
    if not x or not d:
        return
    id_, text = message_id(), x["text"]
    for rel in with_message(text, d, old)[1]:
        new = rel.replace(old, id_)
        (d / rel).rename(d / new)
        text = text.replace(PICTURE_LINE + rel, PICTURE_LINE + new)
    if left(x["who"]):
        count(x["who"], 0)
        post_message(d, text, id_, **({"who": x["who"]} if x["named"] else {}))
    else:     # its day is used up: tomorrow (lay_held)
        with small(HELD) as held:
            held[f"{name}/{id_}"] = {"who": x["who"], "text": text, "named": x["named"]}
    with small(PLEAS) as all_:
        all_.pop(key, None)
    log("a message that was asked for goes to", name)


def refuse(key):
    """The no. The Mate never hears of it; whoever wrote it sees it with the no, for as long as it is among the newest of those. Its pictures go."""
    name, _, id_ = key.rpartition("/")
    if (x := kept(PLEAS).get(key)) and (d := agent_dir(name)):
        for rel in with_message(x["text"], d, id_)[1]:
            (d / rel).unlink(missing_ok=True)
    with small(PLEAS) as all_:
        if key in all_:
            all_[key]["no"] = True
            for old in sorted(k for k, y in all_.items() if k.rpartition("/")[0] == name and y["who"] == all_[key]["who"] and y.get("no"))[:-PLEAS_KEPT]:
                del all_[old]


def give(name, who):
    """One of the admin's own Mates becomes the whole family's: (answer, http code). Everybody reads there from then on. So what the admin
    and it said to each other goes, with its history, what it noted of the admin, and the rooms others had there; what it is, has learned
    and has made comes along. The list of the Mates names its new place first: a step that is cut off is brought to an end at the next start (settle)."""
    all_of, (top, mate) = persons(), lies(name)
    home = next(p["place"] for p in all_of.values() if p["kind"] == "family")
    new = f"{home}/{mate}"
    if not top or GUEST in name or top.name != all_of[who]["place"]:
        return not_found(name)
    if mate in EACH:
        return {"error": "keeper"}, 403
    with MAKING, GATE:
        if not agent_dir(name) and not moving(name):
            return not_here(name)
        if any(the_mate(n) == name for n in MOVING) or HOLD.is_set():
            return {"error": "busy"}, 409
        if new in mates() or os.path.lexists(BEASTS / mate) or AWAY.is_mate(AWAY.archive(Inside(BEASTS, home)) / mate):
            return {"error": "taken"}, 409
        MOVING[name] = MOVING[new] = "give"
    try:
        if not (all([end_run(n) for n in (name, *rooms(name))]) and end_programs(name)):
            return {"error": "running"}, 503
        d, was = top / mate, mates()[name]
        clear_talk(name, d)
        clear_notes(d, name, f"Since {now():%Y-%m-%d} you belong to the whole family. What you made before is still in `work/`.")
        (d / KNOW.FOLDER).rmtree()      # what only it was told
        fresh_history(d)
        with MAKING:
            set_mate(new, dict(OF_ALL, kinds={k: v for k, v in (was.get("kinds") or {}).items() if not k.startswith(GUEST)}))
            d.rename(Inside(BEASTS, mate))
            serve_moved(name, new)       # before the next line takes the rest of what goes by the old address
            rest = forget_mate(name)
            try:
                give_mate(mate, next(w for w, p in all_of.items() if p["place"] == home))
            except BaseException:      # it is the admin's again, with an empty window
                Inside(BEASTS, mate).rename(d)
                set_mate(name, was)
                set_mate(new, None)
                serve_moved(new, name)
                raise
        AWAY.note(mate, None, Inside(BEASTS, home))     # one of this name that was deleted there is here again
        log("it belongs to the whole family now:", new, *([f"(not removed: {', '.join(rest)})"] if rest else []))
        return {"ok": True, "name": new}, 200
    finally:
        with GATE:
            MOVING.pop(name, None)
            MOVING.pop(new, None)


# ---------- what the Mates write to each other (ticket 19) ----------
# Read from the Mates' talk/ folders as they are, at each look; the box keeps no copy. One Mate's message to
# another lies in the other's talk/inbox/ (den-send writes it there: From, Hops), the answer beside it in
# talk/outbox/ under the same name, and the box carries that answer into the asker's inbox (deliver_answers: From,
# Re, Hops). An exchange is the message and its answer. What the person wrote and what the box itself wrote
# (From: box) is none. Only the folders of the Mates that are here are read: of an exchange with a Mate the person
# retired or deleted that is what still lies with the other one, so there may be an answer whose question is not
# to be had any more.
# Hand-offs: a Mate that is itself answering a Mate may ask a third. Hops counts them (tick hands den-send the
# count of the message that is being worked on). The header names no message it continues, so the step before is
# the newest message in the asker's inbox, not younger than the hand-off, whose count is one lower. Where none is
# there, the exchange stands for itself.
# Every look is bounded: so many messages of an inbox, so many exchanges, so many letters of a text. Only a plain
# file is read, and nothing through a link: neither a folder on the way nor the file.
GRAPE_LOOK = 400     # of each Mate's inbox the newest messages looked at
GRAPE_SHOWN = 60     # exchanges the page gets, the newest first
GRAPE_TEXT = 8000    # letters of a message or an answer that are handed over; the Mate's own conversation has all
GRAPE_NEW = 60       # seconds a message or an answer counts as new: the picture shows it on its way
GRAPE_NOTES = 6      # of the new ones the page gets the newest few with the state
TIMED = re.compile(r"\d{8}T\d{6}Z")
_MAIL = {}           # (Mate, message) -> (its file's time and size, its header lines): a look opens only what is new


def with_rooms():
    """living(), and in a family the rooms of those Mates."""
    here = living()
    return dict(here, **{n: d for n in rooms() if the_mate(n) in here and (d := agent_dir(n))}) if persons() else here


def living(whose=None):
    """The Mates that are here, by name, each with its folder: those agents() lists, without a look into any."""
    if persons():
        return {address(d): d for d in mate_folders(whose)}
    try:
        with os.scandir(BEASTS) as it:
            names = sorted(e.name for e in it if AWAY.valid(e.name) and e.is_dir(follow_symlinks=False))
    except OSError:
        return {}
    top = tops()[0]
    return {n: top / n for n in names if AWAY.is_mate(top / n)}


def mail(path, limit):
    """The first `limit` letters of a message file and whether there is more; None for what is no plain file."""
    try:
        raw = Inside(path.parent.resolve(), path.name).head(limit * 4 + 1)
    except OSError:
        return None
    text = raw.decode("utf-8", "replace").replace("\x00", "")
    return text[:limit], len(text) > limit or len(raw) > limit * 4


def mail_names(folder):
    """The names of the message files in a folder (None: there is none); in a person's folder only a message's names."""
    try:
        if isinstance(folder, Inside):
            return [n for n in folder.names() if MESSAGE.fullmatch(n)]
        return [n for n in os.listdir(folder) if n.endswith(".md")] if folder else []
    except OSError:
        return []


def heads(d):
    """The newest messages in a Mate's inbox, the newest first: file name -> header lines ({}: the person's)."""
    inbox, out, me = SKILLS.plain_dir(d, "talk", "inbox"), {}, address(d)
    names = sorted(mail_names(inbox), reverse=True)[:GRAPE_LOOK]
    if housed(d):   # as the box's own list has them, whatever the files say
        return {n: letters().get(f"{me}/{n[:-3]}") or {} for n in names}
    if len(_MAIL) > 20000:
        _MAIL.clear()
    for n in names:
        try:
            st = (inbox / n).lstat()
        except OSError:
            continue
        mark, had = (st.st_mtime_ns, st.st_size), _MAIL.get((me, n))
        if not had or had[0] != mark:
            got = mail(inbox / n, 400)
            if got is None:
                continue
            had = _MAIL[(me, n)] = (mark, head_lines(got[0])[0])
        out[n] = had[1]
    return out


def hops_of(head):
    """The count of hand-offs in a message's header; a message to a Mate is at least the first."""
    m = re.fullmatch(r"\d{1,3}", head.get("hops") or "")
    return max(1, int(m.group())) if m else 1


def from_mate(head, to):
    """The Mate that wrote this message to the Mate `to`, or "": the person, the box, itself, or no Mate's name."""
    who = head.get("from") or ""
    return who if who not in ("box", to) and lies(who)[0] else ""


def iso_time(t):
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).isoformat(timespec="seconds") if t else None


def exchanges(limit, asker=None, whose=None):
    """The newest `limit` exchanges between Mates, the newest first, by the time the message was written, and
    whether there are more. asker: only what this Mate asked others; whose: only what a Mate of the person with this folder asked or
    was asked, and of another person's Mate no answer that the box has not carried. Each: id (the Mate that was asked, and the
    message), from, to, at, q (the message's words; None when the message is not to be had any more), a and ask
    (the answer's words as talk() gives them; both None while it is awaited), answered (when; None while awaited),
    q_cut and a_cut (more was left out), hops (which hand-off it is), chain (the id of the exchange that began it:
    the same for all of one chain), and closed where the answer did not go back, since the two do not write to each other any more."""
    home = with_rooms()
    of = lambda name: whose is None or name.startswith(whose + "/")
    inbox = {n: heads(d) for n, d in home.items()}
    found, back = {}, {}
    for to, mails in inbox.items():
        for m, head in mails.items():
            who = from_mate(head, to)
            if who and not head.get("re"):
                found[(the_mate(to), m[:-3])] = {"from": who, "to": the_mate(to), "at": to, "hops": hops_of(head), "file": m}     # at: where it lies, in a room or in the Mate's own folder
            elif who and re.fullmatch(r"[\w-][\w.-]{0,79}", head["re"]):
                back[(to, who, head["re"])] = m   # `to` asked `who`: the answer the box carried back
    for (who, to, stem), m in back.items():
        x = found.setdefault((to, stem), {"from": who, "to": to, "at": to, "hops": hops_of(inbox[who][m]), "file": None})
        if x["from"] == who:
            x["back"] = m

    def when(key):   # for the order: the time the message's name begins with, else its file's
        to, stem = key
        if TIMED.match(stem):
            return stem
        t = msg_time(home[found[key]["at"]], stem + ".md") if to in home else None
        return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(t or 0))

    def before(key):   # the exchange whose message or answer the asker was working on when it wrote this one
        x = found[key]
        for m, head in inbox.get(x["from"], {}).items() if x["hops"] > 1 else ():
            who = from_mate(head, x["from"])
            if who and hops_of(head) == x["hops"] - 1 and m[:16] <= when(key)[:16]:
                up = (who, head["re"]) if head.get("re") else (x["from"], m[:-3])
                return up if up in found else None
        return None

    def words(name, box, m):   # a message without its header lines, or an answer: (words, more was left out); None: not to be had
        folder = SKILLS.plain_dir(home[name], "talk", box) if name in home and m else None
        got = mail(folder / m, GRAPE_TEXT + 400) if folder else None
        if got is None:
            return None
        text = (head_lines(got[0])[1] if box == "inbox" else got[0]).strip()
        return text[:GRAPE_TEXT], got[1] or len(text) > GRAPE_TEXT

    keys = sorted((k for k, x in found.items() if asker in (None, x["from"]) and (of(k[0]) or of(x["from"]))), key=when, reverse=True)
    out = []
    for key in keys[:limit]:
        (to, stem), x = key, found[key]
        at = x["at"]
        root, seen = key, {key}
        while (up := before(root)) and up not in seen:
            root = up
            seen.add(up)
        q, a = words(at, "inbox", x["file"]), words(at, "outbox", x["file"])
        carried = msg_time(home[x["from"]], x["back"]) if x.get("back") else None
        if a and not carried and (not a[0] or not of(to)):
            a = None   # the file is there and still empty: the Mate is about to write it
        if a is None and carried:   # what the box carried back is all that is left of the answer
            a = words(x["from"], "inbox", x["back"])
        done = carried
        if a and not done:
            try:
                done = (home[at] / "talk" / "outbox" / x["file"]).lstat().st_mtime
            except OSError:
                pass
        body, question = split_answer(a[0]) if a else (None, "")
        sent = msg_time(home[at], x["file"]) if x["file"] else msg_time(home[x["from"]], stem + ".md")
        out.append({"id": f"{to}/{stem}", "from": x["from"], "to": to, "at": iso_time(sent),
                    "q": q[0] if q else None, "q_cut": bool(q and q[1]),
                    "a": body.strip() if a else None, "ask": question or None, "a_cut": bool(a and a[1]), "answered": iso_time(done) if a else None,
                    "hops": x["hops"], "chain": "/".join(root), **({"closed": True} if to.startswith(MARK) and (letters().get(f"{at}/{stem}") or {}).get("done") == "closed" else {})})
    return out, len(keys) > limit


def grapevine(limit=None, whose=None):
    """What the Mates write to each other, for its view on the page (GET /api/grapevine; ?n= for the newest few):
    the exchanges, whether there are older ones that are not in it, and after how many hand-offs den-send refuses."""
    mark = grapevine_now(whose)["stamp"]   # taken before the folders are read: the page asks again when the box names another
    items, more = exchanges(min(max(1, limit or GRAPE_SHOWN), GRAPE_SHOWN), None, whose)
    return {"exchanges": items, "more": more, "max_hops": MAX_HOPS, "stamp": mark}


def grapevine_now(whose=None):
    """The small part of it that goes with the box's state, asked every four seconds: a mark that changes when a
    message or an answer came to any Mate's folder (also one of the person: the page then looks once for nothing);
    and the newest messages and answers between Mates that are at most GRAPE_NEW seconds old, so that the picture
    can show them on their way: id (the exchange), kind ("question" or "answer"), from, to, at, age in seconds.
    An answer counts from the moment the box has carried it to the asker. Only the names in the folders are read,
    and of the new ones the first lines."""
    marks, notes, t = [], [], time.time()
    since, until = (time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(t + s)) for s in (-GRAPE_NEW, 5))
    of = lambda name: whose is None or name.startswith(whose + "/")
    for at, d in with_rooms().items():
        name = the_mate(at)
        for box in ("inbox", "outbox"):
            p, new = SKILLS.plain_dir(d, "talk", box), []
            try:
                if of(name):
                    marks.append((at, p.stat().st_mtime_ns if p else 0))
                if p and box == "inbox":
                    new = [m for m in mail_names(p) if since <= m[:16] <= until and TIMED.match(m)]
            except OSError:
                continue
            for m in new:
                got = None if housed(d) else mail(p / m, 400)
                head = head_of(d, m) if housed(d) else head_lines(got[0])[0] if got else {}
                who, sent, back = from_mate(head, name), msg_time(d, m), head.get("re")
                if who and sent and (of(name) or of(who)):
                    notes.append({"id": f"{who}/{back}" if back else f"{name}/{m[:-3]}", "kind": "answer" if back else "question",
                                  "from": who, "to": name, "at": iso_time(sent), "age": max(0, round(t - sent))})
    notes.sort(key=lambda x: (x["at"], x["id"]), reverse=True)
    return {"stamp": hashlib.sha1(repr(marks).encode()).hexdigest()[:12], "fresh": notes[:GRAPE_NOTES], "max_hops": MAX_HOPS}


def asked_others(d, items):
    """What this Mate asked other Mates, for its conversation on the page: the newest first, and nothing older
    than the oldest message shown there (items, from talk()) when that list is full. What came back stands in the
    conversation itself: the box carried it into this Mate's inbox."""
    oldest, out = max((items[0]["at"] or 0) if len(items) >= 50 else 0, kept(ANEW).get(address(d), 0)), []
    for x in exchanges(30, address(d), d.parent.name if housed(d) else None)[0]:
        t = datetime.datetime.fromisoformat(x["at"]).timestamp() if x["at"] else 0
        if x["q"] is not None and t >= oldest:
            out.append({"id": x["id"], "to": x["to"], "at": t, "q": x["q"], "cut": x["q_cut"], "answered": bool(x["answered"]), "hops": x["hops"]})
    return out


_IDS = ["", 0]   # the second of the last message, and how many came in it before


def message_id():
    """A message's name: its second, then its place in that second, so that two sent at once keep their order."""
    with FILES:
        at = now().strftime("%Y%m%dT%H%M%SZ")
        _IDS[:] = [at, _IDS[1] + 1 if _IDS[0] == at else 0]
        return f"{at}-{min(_IDS[1], 255):02x}{uuid.uuid4().hex[:2]}"


def post_message(d, text, ts="", **known):
    """Lay a message into a Mate's inbox. `known`: what the box's list says of it (letters), in a family. The caller holds GATE then, so
    that no run begins in between."""
    ts = ts or message_id()
    (d / "talk" / "inbox").mkdir(parents=True, exist_ok=True)
    (d / "talk" / "inbox" / f"{ts}.md").write_text(text.strip() + "\n")
    if known:
        with small(LETTERS) as all_:
            all_[f"{address(d)}/{ts}"] = known
            for old in list(all_)[:-LETTERS_MAX]:
                del all_[old]
    return ts


def files(d, rel):
    p = (d / (rel or "")).resolve()
    if d.resolve() not in [p, *p.parents]:
        return {"error": "outside"}
    if ".git" in p.relative_to(d.resolve()).parts:  # the Mate's history and its settings are not for the page
        return {"error": "not found"}
    if p.is_dir():
        entries = []
        for c in sorted(p.iterdir()):
            if c.name in (".git",):
                continue
            entries.append({"name": c.name, "dir": c.is_dir(), "size": c.stat().st_size if c.is_file() else None})
        return {"path": str(p.relative_to(d.resolve())), "entries": entries}
    if p.is_file():
        if p.stat().st_size > 300_000:
            return {"path": str(p.relative_to(d.resolve())), "text": "(file too large to show)"}
        return {"path": str(p.relative_to(d.resolve())), "text": p.read_text(errors="replace")}
    return {"error": "not found"}


# ---------- a Mate goes into retirement, comes back, or is deleted for good (ticket 24) ----------
# The person does this on the page; the Mates cannot. Retired, a Mate's folder lies in the archive, a folder
# beside the Mates' folders (bin/den-away names it and does the moves): it is in no list, gets no run, serves no
# page, and den-team and den-send do not know it. What the box keeps about it outside its folder (its
# conversation's record, what it has of the file all Mates share, the records of its runs) stays where it is, so
# the Mate comes back as it was; its loop is as its beast.toml says, which nobody touched. Deleted, the folder is
# gone and what the box keeps about the Mate with it (forget_mate). The concierge is refused for both, by name.
#
# A run that is going is ended first: its program and every program that one started are told to end (SIGTERM,
# on which git removes its lock and Vibe writes its record), and stopped (SIGKILL) only if they do not within
# END_TERM seconds. The box then waits until the run's thread has laid everything down (tick), and only then
# moves the folder. The move itself is one rename on one disk (den-away): the folder lies in one place or in the
# other, never half in each. When the run does not end in time, or the rename fails, nothing was moved, the Mate
# stays as it is and the page is told; its open message is still open, so its loop takes it up again.

def descendants(pid):
    """Every program this program started, and those they started, as far as the system tells (Linux: /proc)."""
    kids = {}
    try:
        for e in os.listdir("/proc"):
            if e.isdigit():
                try:
                    kids.setdefault(int(Path("/proc", e, "stat").read_text().rsplit(")", 1)[1].split()[1]), []).append(int(e))
                except (OSError, ValueError, IndexError):
                    pass
    except OSError:
        return []
    out, todo = [], [pid]
    while todo:
        for k in kids.get(todo.pop(), []):
            out.append(k)
            todo.append(k)
    return out


def signal_all(pids, sig):
    for pid in pids:
        try:
            os.kill(pid, sig)
        except OSError:
            pass


def end_run(name, wait=None):
    """End the run of this Mate that is going, and wait until its thread has laid everything down. True when no
    run is going any more (also when none was), False when it did not end in time."""
    def going():   # the run that is going, by when it began: one that begins after it is not to be ended
        r = RUNS.get(name) or {}
        return r.get("running") and ((r.get("now") or {}).get("t0") or True)
    run = going()
    if not run:
        return True
    ENDING.add(name)   # tick reads it: the run that ends now is no failure, and no further one is started
    t0, told = time.time(), {}   # told: program -> (when it was told to end, the programs it had started by then)
    while going() == run:
        p = PROCS.get(name)
        if isinstance(p, Kept):
            p.kill()   # the keeper ends a person's run: the server's user may not
        elif p is not None and p.poll() is None:
            if p.pid not in told:
                told[p.pid] = (time.time(), descendants(p.pid))
                signal_all([p.pid] + told[p.pid][1], signal.SIGTERM)
            elif told[p.pid][1] is not None and time.time() - told[p.pid][0] > END_TERM:
                signal_all([p.pid] + [k for k in set(told[p.pid][1] + descendants(p.pid)) if Path("/proc", str(k)).exists()], signal.SIGKILL)
                told[p.pid] = (told[p.pid][0], None)   # stopped once: nothing more can be done to it
        if time.time() - t0 > (END_WAIT if wait is None else wait):
            log("the run of", name, "did not end in time")
            return False   # the mark stays until the run's thread ends (tick takes it away)
        time.sleep(0.05)
    ENDING.discard(name)
    if told:   # a git that was stopped in the middle leaves its lock, and the next commit would fail on it: nobody works in the folder now
        try:
            (BEASTS / name / ".git" / "index.lock").unlink(missing_ok=True)
        except OSError:
            pass
    return True


def halt(name):
    """The person stops the run of this Mate that is going (the button beside the running answer): (answer, http code).
    `was`: there was something to stop, a run or a message that waited for one. `still`: the run has not ended yet, and will."""
    with GATE:
        d = None if moving(name) else agent_dir(name)
        if not d:
            return not_here(name)
        with STEPS:   # the run has not ended yet, and does not before this is noted (tick)
            if not (RUNS.get(name) or {}).get("running"):   # between two runs: what the person wrote would begin in a moment
                waits = [m for m in open_messages(d) if not head_of(d, m).get("from")]
                for m in waits:
                    (d / "talk" / "outbox" / m).write_text(halt_text(lang_of(d)))
                return {"ok": True, "was": bool(waits)}, 200
            HALTED[name] = open_messages(d)
    log("the person stops the run of", name)
    if not end_run(name):
        return {"ok": True, "was": True, "still": True}, 200
    HALTED.pop(name, None)
    return {"ok": True, "was": True}, 200


def upgrade_one(d):
    """Bring the box's files in one Mate up to date, as the box's start does for every Mate: one that comes back
    from the archive may have rested through several updates of the box. It never keeps the Mate from coming back."""
    try:
        p = subprocess.run([sys.executable, str(APP / "bin" / "den-upgrade-beasts"), "--one", str(d)], capture_output=True, text=True,
                           timeout=120, env=run_env(), stdin=subprocess.DEVNULL)
        said = " ".join((p.stdout + p.stderr).split())
        if said or p.returncode:
            log("the box's files in", address(d) + ":", said[:300] or f"den-upgrade-beasts ended with {p.returncode}")
    except Exception:
        log_exc("upgrade " + address(d))


def forget_runs(name):
    """The records of this Mate's runs (what its program printed) are removed. Returns what could not be."""
    left, runs = [], (CONF / "runs" / name).parent   # in a family a folder for each person's: runs/@Tom/schule-...
    for d in (list(runs.iterdir()) if runs.is_dir() else []):
        if re.fullmatch(re.escape(Path(name).name) + r"-\d{8}T\d{6}-[0-9a-f]{4}", d.name) and d.is_dir() and not d.is_symlink():
            shutil.rmtree(d, ignore_errors=True)
            if d.exists():
                left.append(f"runs/{d.name}")
    return left


def forget_mate(name):
    """What the box keeps about a Mate outside its folder, removed when the Mate is deleted: the record of its
    conversation (the session), its small programs, what it has of the file all Mates share and of the list of skills, the records of
    its runs (what its program printed), its lines in the list of delivered answers, its last run in the box's
    memory, and the conversations Claude Code and Grok keep for the Mate's folder. Returns what could not be removed, in
    words for the box's log.

    What stays, on purpose: the rows of the costs (money that was spent stays spent, and today's rows count
    toward the daily limit as before), the entries the Mate noted in the file all Mates share (ticket 24), and
    the skills and fields it shared with all Mates (ticket 25): they lie in the shared folder, not in its own.
    What the box cannot name and so leaves: the conversations OpenCode, Vibe and Antigravity keep in their own stores."""
    left = []
    with STEPS:
        RUNS.pop(name, None)
    PROCS.pop(name, None)
    ENDING.discard(name)
    try:
        session_file(name).unlink(missing_ok=True)
    except OSError as e:
        left.append(f"the session ({e.strerror})")
    KNOW.forget_seen(name)
    SKILLS.forget_seen(name)
    for other in rooms(name, gone=True) if persons() and GUEST not in name else ():     # what it did for others goes with it
        left += forget_room(other)
    if (CONF / ANEW).exists():
        with small(ANEW) as since:
            since.pop(name, None)
    if small_programs(name):
        with small(SERVE) as all_of:
            for key in small_programs(name):
                all_of.pop(key, None)
    if not forget_earlier(name):
        left.append("the earlier conversations")
    left += forget_runs(name)
    done_file = CONF / "delivered.txt"
    try:
        with FILES:
            if done_file.exists():
                keys = [k for k in done_file.read_text().split("\n") if k]
                kept = [k for k in keys if not k.startswith(name + "/")]
                if len(kept) != len(keys):
                    write_file(done_file, "".join(k + "\n" for k in kept))
    except OSError as e:
        left.append(f"delivered.txt ({e.strerror})")
    # Claude Code keeps each conversation in a folder named after the folder it ran in, every sign that is no
    # letter and no digit turned into "-" (~/.claude/projects/-den-beasts-<name>). The box removes that one folder.
    kept_by_claude = HOME / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(BEASTS / name))
    top, mate = lies(name)
    try:
        who, p = runner_of(top / mate if GUEST in name else Inside(BEASTS, *name.split("/"))) if top or GUEST not in name else ("", None)     # of somebody who was taken out: that home nobody enters
        if p:   # its runs were another user's, and so are its conversations: in that home the box's own user removes nothing, the keeper does
            at = {"who": who, "place": p["place"] or HERE}
            keeper(dict(at, do="person"))[1].close()
            keeper(dict(at, do="forget", mate=the_mate(name).rpartition("/")[2]))[1].close()
    except NotKept as e:
        left.append(f"Claude Code's and Grok's conversations, in the home of the Mate's user ({e})")
    if name.startswith(MARK):
        for f in (LETTERS, HELD, PLEAS):
            with small(f) as all_:
                for key in [k for k, x in all_.items() if k.startswith(name + "/") or x.get("from") == name]:
                    del all_[key]
        if top and GUEST not in name and name in mates() and not AWAY.is_mate(AWAY.archive(top) / mate):
            set_mate(name, None)
    elif kept_by_claude.is_dir() and not kept_by_claude.is_symlink():
        shutil.rmtree(kept_by_claude, ignore_errors=True)
        if kept_by_claude.exists():
            left.append("Claude Code's conversations")
    return left


def retired(whose=None):
    """The Mates that rest in the archive (in a family each person has one), for the page: name, job, the day the
    person retired it (where the record has it), and whether a request for it is under way."""
    out = []
    for top in (t for t in tops() if whose in (None, t.name)):
        try:
            rec = AWAY.read_record(top)
        except OSError:
            rec = {}
        for n in AWAY.resting(top):
            name = address(top / n)
            if not ours(name):
                continue
            out.append({"name": name, "job": job_line(AWAY.archive(top) / n), "since": rec[n][1] if rec.get(n, ("",))[0] == "retired" else "",
                        "moving": MOVING.get(name)})
    return out


def not_here(name):
    """The answer to a request for a Mate that is not in the box now: (answer, http code). `away` says why:
    "moving" (the person's request for it is under way), "retired", "deleted"; left out for a name the box does
    not know."""
    if moving(name):
        return {"error": f"{name} is being put away, brought back, deleted or begun anew right now. Try again in a moment.", "away": "moving"}, 409
    top, mate = lies(the_mate(name))
    where = AWAY.where(mate, top) if top else ""
    if where == "retired":
        return {"error": f"{name} is retired: it does nothing and takes no message until it is brought back.", "away": "retired"}, 409
    if where == "deleted":
        return {"error": f"{name} is not here any more: it was deleted.", "away": "deleted"}, 404
    return {"error": "no such agent"}, 404


AWAY_CODE = {"name": 404, "missing": 404, "keeper": 403, "taken": 409, "link": 409, "record": 500, "move": 500}


def mate_away(op, name, body=None):
    """The person retires a Mate ("retire"), brings it back ("restore") or deletes it for good ("delete"):
    (answer, http code). The name is held to what a Mate's name can be before anything is done with it, so
    nothing the page sends reaches a folder other than that Mate's own, here or in the archive. The concierge
    is refused by its name. Deleting must name the Mate once more in the request's body ({"name": ..., "where":
    "here" or "archive"}): which one goes is said twice, and by where it lies.
    One request for a Mate at a time: a second one that comes while the first is under way is told so (409,
    code "busy") and changes nothing. A request that finds its work done (retire a retired Mate, bring back one
    that is here, delete one that is deleted) is answered with ok and `already`."""
    body, (top, mate) = body if isinstance(body, dict) else {}, lies(name)
    if not top or GUEST in name:
        return {"error": "no such agent"}, 404
    if mate == AWAY.KEEPER and op != "restore":
        return {"error": f"The {AWAY.KEEPER} always stays: it cannot be retired or deleted.", "code": "keeper"}, 403
    if op == "delete" and (body.get("name") != name or body.get("where") not in ("here", "archive")):
        return {"error": "To delete a Mate the request names it once more, and where it lies.", "code": "unsure"}, 400
    with GATE:
        if any(the_mate(n) == name for n in MOVING) or HOLD.is_set():
            return {"error": f"{name} is being put away, brought back or deleted right now.", "code": "busy"}, 409
        MOVING[name] = op
    try:
        here, resting = (ours(name) and AWAY.is_mate(d) for d in (top / mate, AWAY.archive(top) / mate))
        if op == "retire":
            if not here:
                return ({"ok": True, "already": True}, 200) if resting else not_found(name)
            if not all([end_run(n) for n in (name, *rooms(name))]):
                return {"error": f"{name} is at work and its run could not be ended. Try again in a moment.", "code": "running"}, 503
            if not end_programs(name):
                return {"error": f"{name} has a small program that could not be ended. Try again in a moment.", "code": "running"}, 503
            AWAY.retire(mate, top)
            with STEPS:
                RUNS.pop(name, None)
            log("retired:", name)
            return {"ok": True}, 200
        if op == "restore":
            if not resting:
                return ({"ok": True, "already": True}, 200) if here else not_found(name)
            AWAY.restore(mate, top)
            upgrade_one(top / mate)   # still named in MOVING: no run starts while the box's files are laid
            log("back from the archive:", name)
            return {"ok": True}, 200
        where = body["where"]
        if not (here if where == "here" else resting):
            return ({"ok": True, "already": True}, 200) if not here and not resting and AWAY.where(mate, top) == "deleted" else not_found(name)
        if where == "here" and not (all([end_run(n) for n in (name, *rooms(name))]) and end_programs(name)):
            return {"error": f"{name} is at work and its run could not be ended. Try again in a moment.", "code": "running"}, 503
        left = AWAY.delete(mate, where, top)
        rest = forget_mate(name) if where == "here" or not here else []   # a Mate of this name that is here keeps what is its own
        log("deleted:", name, *([f"(left behind: {left})"] if left else []), *([f"(not removed: {', '.join(rest)})"] if rest else []))
        # left: a folder in the archive that still holds what could not be removed; the box tries again at its next start
        return {"ok": True, **({"left": [AWAY.ARCHIVE, Path(left).name]} if left else {})}, 200
    except AWAY.Refused as e:
        log(op, name, "refused:", e.why)
        return {"error": e.why[:1].upper() + e.why[1:] + ".", "code": e.code}, AWAY_CODE.get(e.code, 500)
    finally:
        with GATE:
            MOVING.pop(name, None)


# ---------- a new conversation with a Mate (ticket 39) ----------
# The person empties the window: the messages and the answers go, and with them what the Mate's program remembers of
# them. What the Mate made (work/) stays, and what it noted too, unless the person has that cleared as well. A Mate
# reads its earlier messages when a new one refers to them (the skill tick), so with the files left in place it would
# not begin anew. Nor would it with its history (git), into which it commits every message and every note: Vibe, asked what
# was spoken of last, searched there and read the deleted messages out again (a real run, 2026-12-26). So its history begins
# anew too, and earlier versions of what it made go with it. What can stay on the disk: what the programs keep in their own stores.

NOTES = ("STATE.md", "MASTERPLAN.md", "TODOLIST.md", "DECISIONS.md", "guidance/person.md")   # what a Mate notes for itself; its role, its skills and its fields of knowledge are not among them
ANEW = "anew.json"      # Mate -> when the person last began a new conversation with it, in seconds


def anew(name, body, who=""):
    """The person begins a new conversation with this Mate: (answer, http code). `notes`: what it noted goes too.
    A run that is going is ended first. A question of another Mate that has not got its answer yet stays. In a family
    what stood in a child's window is kept for the admin when the child empties it (put_aside), and the notes are the admin's to clear."""
    p = persons().get(who) or {}
    child = p.get("kind") == "child" and not p["admin"]
    if not isinstance(body, dict) or set(body) != {"notes"} or not isinstance(body["notes"], bool):
        return {"error": "what"}, 400
    if child and body["notes"]:
        return {"error": "admin"}, 403
    with GATE:
        d = None if moving(name) else agent_dir(name)
        if not d:
            return not_here(name)
        if HOLD.is_set():
            return {"error": f"{name} is being put away, brought back or deleted right now.", "code": "busy"}, 409
        MOVING[name] = "anew"   # until it is done no run begins and nothing is written into its folder
    try:
        if not end_run(name):
            return {"error": f"{name} is at work and its run could not be ended. Try again in a moment.", "code": "running"}, 503
        stays = {m for m in talk_files(d, "inbox") if waits_for_answer(d, name, m)}
        gone = [m for m in talk_files(d, "inbox") if m not in stays]
        aside = put_aside(name, d, stays) if child else 0   # before anything goes: when it cannot be kept, nothing does
        clear_talk(name, d, stays)
        if housed(d):
            keys = {f"{name}/{m[:-3]}" for m in gone}
            with small(LETTERS) as all_:   # what another Mate wrote stays in the list: the view of what the Mates write to each other goes by it
                for k in [k for k in keys if k in all_ and not all_[k].get("from")]:
                    del all_[k]
        if body["notes"]:
            clear_notes(d, name)
            (d / ROUTINE.STATE).unlink(missing_ok=True)   # what was going has ended with them
        fresh_history(d)
        session_file(name).unlink(missing_ok=True)
        if left := forget_runs(name):
            log("a new conversation with", name + ": not removed:", ", ".join(left))
        KNOW.forget_seen(name)
        SKILLS.forget_seen(name)
        with small(ANEW) as since:
            since[name] = time.time()
        with STEPS:
            RUNS.pop(name, None)
        if p.get("admin") and not forget_earlier(name):
            log("a new conversation with", name + ": earlier ones were not all removed")
        log("a new conversation with", name, *(["(its notes cleared)"] if body["notes"] else []), *([f"(kept for the admin: {aside} messages)"] if aside else []))
        return {"ok": True}, 200
    except OSError as e:
        log("a new conversation with", name, "failed:", e.strerror)
        return {"error": "The messages could not all be removed.", "code": "left"}, 500
    finally:
        with GATE:
            MOVING.pop(name, None)


def clear_talk(name, d, stays=()):
    """The messages and answers in a Mate's folder go, but for those that stay, with the pictures, and what waited to become one."""
    for box in ("inbox", "outbox"):   # the message before its answer: at no moment an answered one looks open
        for m in talk_files(d, box):
            if m not in stays:
                (d / "talk" / box / m).unlink(missing_ok=True)
    clear_pictures(d)
    for f in (HELD, PLEAS) if housed(d) else ():
        with small(f) as waits:
            for k in [k for k in waits if k.rpartition("/")[0] == name]:
                del waits[k]


def talk_files(d, box):
    """The names of the messages in a Mate's inbox, or of its answers: all of them, not only the ones the page shows."""
    folder = d / "talk" / box
    try:
        names = folder.names() if isinstance(d, Inside) else {p.name: p.is_dir() for p in folder.iterdir()}
    except OSError:
        return []
    return sorted(m for m, is_dir in names.items() if m.endswith(".md") and not is_dir)


def waits_for_answer(d, name, m):
    """Another Mate asked this, and has not got its answer yet: not written, or not carried back (deliver_answers)."""
    head = head_of(d, m)
    if head.get("from") in (None, "box") or head.get("re"):
        return False
    if housed(d):
        return not (letters().get(f"{name}/{m[:-3]}") or {}).get("done")
    done = CONF / "delivered.txt"
    return f"{name}/{m[:-3]}" not in (done.read_text().split("\n") if done.exists() else [])


def fresh_history(d):
    """The Mate's folder gets a new, empty history in place of the one it has: the next run commits what is there. No git runs
    in the Mate's folder for it: a repository's own settings can name programs that git then starts."""
    inside = isinstance(d, Inside)
    new = BEASTS / f".anew-{os.urandom(4).hex()}"   # beside the Mates, on the same disk: one rename lays it into place
    try:
        r = subprocess.run(["git", "init", "-q", "-b", "main", str(new)], capture_output=True, text=True, env=run_env(), stdin=subprocess.DEVNULL, timeout=30)
        if r.returncode or not (new / ".git").is_dir():
            raise OSError(errno.EIO, "git init failed")
        old = d / ".git"
        if inside:
            old.rmtree()
        elif old.is_dir() and not old.is_symlink():
            shutil.rmtree(old)
        else:
            old.unlink(missing_ok=True)
        (Inside(BEASTS, new.name, ".git") if inside else new / ".git").rename(old)
    except subprocess.TimeoutExpired:
        raise OSError(errno.EIO, "git init took too long") from None
    finally:
        shutil.rmtree(new, ignore_errors=True)


def clear_notes(d, name, said=""):
    """What the Mate noted for itself is as on its first day. Its first look says what happened (`said`): else it reads that nothing was done yet, beside a folder full of work."""
    mate = the_mate(name).rpartition("/")[2]
    for rel in NOTES:
        first = next(f for f in (APP / "beasts" / mate / rel, APP / "template" / rel) if f.is_file())
        text = first.read_text()
        if rel == "STATE.md":
            text = text.replace("Just born. Nothing done yet.", said or f"The person began a new conversation on {now():%Y-%m-%d} and had your notes cleared. What you made before is still in `work/`.")
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_text(text)


def not_found(name):
    """For mate_away: no Mate of this name where the request looks for it (the name is in MOVING meanwhile, so
    not_here would say "moving")."""
    return {"error": "no such agent"}, 404


def mate_change(name, what, body, who=""):
    """A request of the page that writes into a Mate's folder: a message to it ("message"), the program it runs on
    ("harness"), a model of its own ("model"), start and pause. Returns (answer, http code). The look for the
    Mate and the write happen as one step (GATE), and not for a Mate the person is putting away right now: no
    write lands in a folder that moves. A Mate that is away is answered with why (not_here). `who`: the person who asks, in a family."""
    with GATE:
        if what in ("message", "routine") and GUEST in name and not moving(name) and agent_dir(the_mate(name)):
            open_room(name)
        d = None if moving(name) else agent_dir(name)
        if not d:
            return not_here(name)
        if what == "message":
            text, pictures = (body.get("text") or "").strip(), sent_pictures(body.get("pictures"))
            if not text and not pictures:
                return {"error": "empty"}, 400
            if who:
                return write_to(name, d, who, text, pictures)
            id_ = message_id()
            return {"ok": True, "id": post_message(d, lay_pictures(d, id_, text, pictures), id_)}, 200
        if what == "routine":
            return routine_change(name, d, body, who)
        if housed(d) and what in ("settings", "harness", "model"):
            frame = person_of(d)[1]
            if what == "settings":
                return mate_settings(name, body, frame)
            harness = body.get("harness") if what == "harness" else runs_on(d)[0]      # the page offers the models of the program it runs on now
            model = "" if what == "harness" else f"{str(body.get('model') or '').strip()}"
            if frame["models"] and not any(m == f"{harness}:{model}" or what == "harness" and m.startswith(f"{harness}:") for m in frame["models"]):
                return {"error": "frame", "which": "models"}, 403   # the admin says on which models a person's Mates run
            if what == "model" and harness != beast_conf(d)["harness"]:      # its own program is not in the frame: with the model it moves to this one
                set_harness(d, harness)
        if what == "harness" and body.get("harness") in HARNESSES:
            set_harness(d, body["harness"])
            return {"ok": True}, 200
        if what == "model":  # the Mate's own model; "" clears it
            if not set_model(d, body.get("model")):
                return {"error": "This service does not offer that model."}, 400
            return {"ok": True}, 200
        if what in ("start", "stop"):
            set_loop(d, what == "start")
            return {"ok": True}, 200
        return {"error": "?"}, 404


def mate_settings(name, body, frame):
    """What a person sets for a Mate of their own, inside their frame: its door, whether the others see it, who opens its pages, who of
    the others may write to it (lets: "all" or a person -> LETS, null: as all) and whether those read the whole conversation."""
    new = {k: body[k] for k in ("door", "seen", "pages", "whole") if k in body}
    if new.get("door", "all") not in DOORS or not all(isinstance(new.get(k, True), bool) for k in ("seen", "whole")) or new.get("pages", "me") not in ("me", "family"):
        return {"error": "what"}, 400
    if "lets" in body:
        given, ways = body["lets"], LETS[common(name):]     # one of the family's own takes messages from everybody, or asks first
        others_ = {w for w, p in persons().items() if p["kind"] != "family" and not p["admin"] and not name.startswith(p["place"] + "/")}
        if not isinstance(given, dict) or not given or not all(k == "all" and v in ways or k in others_ and (v is None or v in ways) for k, v in given.items()):
            return {"error": "what"}, 400
        new["lets"] = {k: v for k, v in dict(mates()[name]["lets"], **given).items() if v is not None}
    if "door" in new and DOORS.index(new["door"]) > DOORS.index(frame["doors"]):
        return {"error": "frame", "which": "doors"}, 403
    if new.get("seen") is False and new.get("door", door_of(name)) == "all":
        return {"error": "seen"}, 409   # a Mate that talks to every other one cannot be hidden from them
    set_mate(name, dict({"seen": True} if new.get("door") == "all" else {}, **new))
    if "lets" in new:
        settle_asked(name)
    return {"ok": True, **{k: v for k, v in mates()[name].items() if k != "kinds"}}, 200


# ---------- what stood in a child's window (ticket 39, his word of 2026-12-27) ----------
# A child may begin a new conversation too, and the admin can go on reading what stood there: the box lays it aside before the
# window is emptied, words and pictures, in its own folder and not in the Mate's. No run has a right there, and the page gives it
# to the admin alone (MAY). A folder for each: earlier/<Mate>/<when it was emptied, some letters, how many messages>, in it
# talk.json and the pictures. It takes its name when all is in it, and that name is all the list needs. After EARLIER_DAYS it
# goes by itself, and before that with the Mate, or when the admin empties the window.

EARLIER, EARLIER_DAYS = "earlier", 60
EARLIER_MOST = 10_000                  # messages of one conversation that are kept
EARLIER_PICTURES = 200_000_000         # bytes of its pictures; what is over it is not kept, and the page says so
OLD = re.compile(r"(\d{8}T\d{6}Z)-[0-9a-f]{4}-(\d{1,5})", re.A)
OLD_PICTURE = re.compile(r"\d{1,5}\.(png|jpg|webp|gif|svg)", re.A)
PICTURE_TYPES = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp", "image/gif": "gif", "image/svg+xml": "svg"}
SWEPT = [0.0]                          # when the box last looked for what is too old


def put_aside(name, d, stays):
    """Keep what stands in this child's window, but for what stays there. Returns how many messages that are."""
    items = [x for x in talk(d, EARLIER_MOST) if x["id"] + ".md" not in stays]
    if not items:
        return 0
    top, laid, room = CONF / EARLIER / name, {}, EARLIER_PICTURES
    new = top / f".new-{os.urandom(4).hex()}"
    for folder in (CONF / EARLIER, top.parent, top, new):
        folder.mkdir(mode=0o700, exist_ok=True)
    try:
        for x in items:
            for key in ("pics", "shows"):
                for pic in x.get(key) or ():
                    if pic["path"] not in laid:
                        data, ctype = None, ""
                        with contextlib.suppress(OSError):   # one that cannot be read keeps the window from nothing
                            data, ctype = picture(d, pic["path"])
                        fits = data and len(data) <= room
                        laid[pic["path"]] = f"{len(laid) + 1}.{PICTURE_TYPES[ctype]}" if fits else None
                        if fits:
                            (new / laid[pic["path"]]).write_bytes(data)
                            room -= len(data)
                    pic.update(named=pic["path"], path=laid[pic["path"]])   # named: how the answer called it
        write_file(new / "talk.json", json.dumps({"talk": items, "sent": asked_others(d, items)}), 0o600)
        new.rename(top / f"{message_id()}-{len(items)}")
    except BaseException:
        shutil.rmtree(new, ignore_errors=True)
        raise
    return len(items)


def earlier_at(folder):
    """When the window was emptied from which this is, in seconds since 1970; None where the name says nothing."""
    m = OLD.fullmatch(folder)
    try:
        return int(datetime.datetime.strptime(m[1], "%Y%m%dT%H%M%SZ").replace(tzinfo=datetime.timezone.utc).timestamp()) if m else None
    except ValueError:
        return None


def earlier(name):
    """The conversations kept of this Mate, the newest first: id, at (when its window was emptied), n (how many messages)."""
    try:
        found = [(n, earlier_at(n)) for n in sorted(os.listdir(CONF / EARLIER / name), reverse=True)]
    except OSError:
        return []
    return [{"id": n, "at": at, "n": int(n.rpartition("-")[2])} for n, at in found if at is not None and time.time() - at < EARLIER_DAYS * 86400]


def earlier_one(name, id_):
    """One of them, as talk() had it: the pictures by their names here."""
    x = next((x for x in earlier(name) if x["id"] == id_), None)
    try:
        return x and dict(x, **json.loads((CONF / EARLIER / name / x["id"] / "talk.json").read_text()))
    except (OSError, ValueError):
        return None


def earlier_picture(name, id_, file):
    """(bytes, type) of a picture in one of them, or (None, "")."""
    m, x = OLD_PICTURE.fullmatch(file), next((x for x in earlier(name) if x["id"] == id_), None)
    try:
        return ((CONF / EARLIER / name / x["id"] / file).read_bytes(), next(t for t, end in PICTURE_TYPES.items() if end == m[1])) if m and x else (None, "")
    except OSError:
        return None, ""


def forget_earlier(name):
    """All that was kept of this Mate goes. False when something is left."""
    top = CONF / EARLIER / name
    shutil.rmtree(top, ignore_errors=True)
    return not top.exists()


def forget_old():
    """What was kept for EARLIER_DAYS goes, looked at once an hour; and after a day what a write left behind that was cut off."""
    if time.time() - SWEPT[0] < 3600:
        return
    SWEPT[0] = time.time()
    for one in (CONF / EARLIER).glob(f"{MARK}*/*/*"):
        with contextlib.suppress(OSError):
            at = earlier_at(one.name)
            if time.time() - (at or one.stat().st_mtime) >= (EARLIER_DAYS if at else 1) * 86400:
                shutil.rmtree(one, ignore_errors=True)
                log("an earlier conversation with", f"{one.parent.parent.name}/{one.parent.name}", "could not all be removed" if one.exists() else "is gone, its time is over")


# ---------- pictures in the conversation (ticket 38) ----------
# Into it: the page makes a picture smaller and sends it with the message. The box lays it beside the messages, in
# talk/pictures, named after its message, and ends the message with a line for each: so the Mate knows of it on any
# program, also when it finds the message by itself. Out of it: a picture below work/ that an answer names is shown under
# the answer. What is a picture its first bytes say, never its name. The page gets no picture from outside the box.

PICTURES, PICTURE_MAX = 4, 1_800_000     # with one message; bytes of one. All together stay under what a request may hold in a family (_family)
PICTURE_SHOWN = 20_000_000               # bytes of one that a Mate made
PICTURE_LINE = "Picture, open this file to look at it: "
PICTURE_RULES = "default-src 'none'; style-src 'unsafe-inline'; img-src data:; sandbox; frame-ancestors 'none'"   # opened by itself, a drawing (SVG) runs nothing
NAMED = re.compile(r"(?:/m/|\bwork/)[^\s()\[\]\"'<>`|]{1,300}?\.(?:png|jpe?g|webp|gif|svg)(?!\w)", re.I)


def picture_kind(data):
    """(the ending of its name, its type for the browser) of a picture, by its first bytes; None for anything else."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png", "image/png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpg", "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp", "image/webp"
    return ("gif", "image/gif") if data[:6] in (b"GIF87a", b"GIF89a") else None


def sent_pictures(given):
    """The pictures the page sent with a message (base64), or No: `pictures` says why, `n` which one."""
    if given in (None, []):
        return []
    if not isinstance(given, list) or len(given) > PICTURES:
        raise No("pictures", why="many")
    out = []
    for n, x in enumerate(given, 1):
        try:
            data = base64.b64decode(x, validate=True) if isinstance(x, str) else b""
        except ValueError:
            data = b""
        if len(data) > PICTURE_MAX:
            raise No("pictures", 413, why="large", n=n)
        if not picture_kind(data):
            raise No("pictures", why="kind", n=n)
        out.append(data)
    return out


def lay_pictures(d, id_, text, pictures):
    """Lay the pictures of a message beside it, and return its text with a line for each."""
    lines = []
    for n, data in enumerate(pictures, 1):
        rel = f"talk/pictures/{id_}-{n}.{picture_kind(data)[0]}"
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / "talk" / "pictures" / ".gitignore").write_text("*\n")   # a Mate commits its folder after each message: photos would fill its history
        (d / rel).write_bytes(data)
        lines.append(PICTURE_LINE + rel)
    return "\n\n".join(x for x in (text, "\n".join(lines)) if x)


def with_message(text, d, id_):
    """A message's own words, and the pictures that came with it: the lines at its end that name a picture laid for this very
    message. What a person types that looks like one stays part of the words."""
    ours = re.compile(re.escape(PICTURE_LINE) + rf"(talk/pictures/{re.escape(id_)}-\d\.(?:png|jpg|webp|gif))")
    lines, found = text.rstrip().split("\n"), []
    while lines and (m := ours.fullmatch(lines[-1].strip())):
        lines.pop()
        found.insert(0, m[1])
    return ("\n".join(lines).rstrip(), [p for p in found if (d / p).is_file()]) if found else (text, [])


def named_pictures(d, text):
    """The pictures below its work/ that a Mate names in an answer, by path or by the address den-link printed; the first six."""
    out = []
    for m in NAMED.finditer(text or ""):
        rel = unquote(m[0])
        if rel.startswith("/m/"):
            if not rel.startswith(own := f"/m/{address(d)}/"):
                continue
            rel = "work/" + rel[len(own):]
        rel = "work/" + os.path.normpath(rel[5:])
        if rel not in out and (f := mate_file(d, rel[5:])) is not None and f.is_file():
            out.append(rel)
            if len(out) == 6:
                break
    return out


def shown_as(name, data):
    """The type for the browser of a picture, by its first bytes; "" for what is none."""
    if kind := picture_kind(data):
        return kind[1]
    return "image/svg+xml" if name.lower().endswith(".svg") and re.search(rb"<svg[\s>]", data[:5000]) else ""


def dated(d, rels):
    """Pictures for the page: each path with a mark that changes with the file, so that a browser may keep what it has. Only what the
    box can show now: a program may lay a picture so that the Mate's run alone can read it, until the run has ended (put_right)."""
    out = []
    for rel in rels:
        with contextlib.suppress(OSError):
            f = d / rel
            if isinstance(f, Inside):
                first = f.head(5000)
            else:
                with f.open("rb") as x:
                    first = x.read(5000)
            if (is_ := f.stat()).st_size <= PICTURE_SHOWN and shown_as(rel, first):
                out.append({"path": rel, "mark": int(is_.st_mtime)})
    return out


def picture(d, rel):
    """(bytes, type) of a picture of this Mate for the page, or (None, ""). It comes from work/ or from talk/pictures, no other place."""
    f = mate_file(d, rel[5:]) if rel.startswith("work/") else \
        d / rel if re.fullmatch(r"talk/pictures/[\w-]{1,80}\.(png|jpg|webp|gif)", rel) and not (d / rel).is_symlink() else None
    if f is None or not f.is_file() or f.stat().st_size > PICTURE_SHOWN:
        return None, ""
    try:
        data = f.read_bytes()
    except PermissionError:      # not yet (dated)
        return None, ""
    return (data, ctype) if (ctype := shown_as(f.name, data)) else (None, "")


def clear_pictures(d):
    """A new conversation: what came with the messages goes with them."""
    p = d / "talk" / "pictures"
    if p.is_symlink():
        p.unlink()
    elif p.is_dir():
        p.rmtree() if isinstance(p, Inside) else shutil.rmtree(p, ignore_errors=True)
        if p.exists():
            raise OSError(errno.EIO, "the pictures could not be removed")


# ---------- what the Mates make for the person to open ----------
# A file below a Mate's work/ opens in the browser at /m/<mate>/<path>, on the box's one address: on the computer,
# and on the phone where the box is in the person's tailnet. Nothing else of a Mate is served this way. The
# browser is told that such a page loads nothing from other sites and sends nothing (PAGE_RULES); it still runs
# on the box's own address, so a Mate's page is trusted as far as the Mate is.

PAGE_TYPES = {".html": "text/html; charset=utf-8", ".htm": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
              ".js": "text/javascript; charset=utf-8", ".json": "application/json", ".svg": "image/svg+xml",
              ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
              ".webp": "image/webp", ".ico": "image/x-icon", ".pdf": "application/pdf", ".woff2": "font/woff2",
              ".txt": "text/plain; charset=utf-8", ".md": "text/plain; charset=utf-8", ".csv": "text/csv; charset=utf-8"}
PAGE_RULES = "default-src 'self' 'unsafe-inline' data: blob:; connect-src 'none'; form-action 'none'; base-uri 'self'"


def mate_file(d, rel):
    """The file or folder below a Mate's work/ that a path names; None when it is hidden, missing or outside."""
    work = (d / "work").resolve()
    f = (work / rel).resolve()
    if f != work and work not in f.parents:
        return None
    rel_ = f.relative_to(work)
    if any(part.startswith(".") for part in rel_.parts) or not f.exists():
        return None
    if f"{rel_.as_posix()}/".startswith(tuple(f"{x}/data/" for x in program_folders(d))):     # what a small program keeps: it says itself who gets what of it
        return None
    return f


def title_in(text):
    m = re.search(r"<title[^>]*>(.*?)</title>", text, re.S | re.I)
    return re.sub(r"\s+", " ", m.group(1)).strip()[:120] if m else ""


def page_title(f):
    try:
        return title_in(begins(f, 3000, "replace")[:6000])
    except Exception:
        return ""


def pages(d):
    """The pages and PDFs a Mate made, the newest work folder first; in a folder the first page, then the rest. What lies in the folder of a
    small program is that program's: it is opened by its own address."""
    work, its = (d / "work").resolve(), program_folders(d)
    out = []
    if not work.is_dir():
        return out
    seen = 0
    for root, dirs, names in work.walk() if isinstance(work, Inside) else os.walk(work):
        rel_root = Path(root).relative_to(work)
        dirs[:] = sorted(x for x in dirs if not x.startswith(".") and x not in ("node_modules", "__pycache__") and (rel_root / x).as_posix() not in its)
        if len(rel_root.parts) >= 3:
            dirs[:] = []
        for n in sorted(names):
            ext = os.path.splitext(n)[1].lower()
            if n.startswith(".") or ext not in (".html", ".htm", ".pdf"):
                continue
            seen += 1
            if seen > 400:
                break
            rel = (rel_root / n).as_posix()
            first = n == "index.html"
            url = f"/m/{quote(address(d))}/" + quote(rel[:-len("index.html")] if first else rel)
            out.append({"file": rel, "folder": rel_root.as_posix() if rel_root.parts else "", "first": first,
                        "kind": "pdf" if ext == ".pdf" else "page", "url": url,
                        "title": (page_title(work / rel_root / n) if ext != ".pdf" else "") or n})
    out.sort(key=lambda x: x["file"])
    out.sort(key=lambda x: not x["first"])
    out.sort(key=lambda x: x["folder"], reverse=True)
    return out


def pages_index(d):
    """A plain list of a Mate's pages, as a page of its own: one address that stays the same."""
    esc = lambda t: str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    rows, folder, me, name = [], None, address(d), the_mate(address(d))
    for x in pages(d):
        if x["folder"] != folder:
            folder = x["folder"]
            rows.append(f"<h2>{esc(folder or name)}</h2>")
        rows.append(f'<a href="{esc(x["url"])}">{esc(x["title"])}<small>{"PDF" if x["kind"] == "pdf" else ""}</small></a>')
    return ("<!doctype html><html><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, "
            f"initial-scale=1\"><title>{esc(name)}</title><style>body{{font:17px/1.45 system-ui,sans-serif;margin:0 auto;"
            "max-width:640px;padding:18px;color:#1f2933;background:#faf8f4}h1{font-size:24px;margin:6px 0 4px}"
            "h2{font-size:14px;font-weight:600;color:#6b7280;margin:22px 0 6px}a{display:flex;justify-content:space-between;"
            "gap:12px;padding:13px 14px;margin:6px 0;background:#fff;border:1px solid #e5e0d8;border-radius:10px;color:inherit;"
            "text-decoration:none}small{color:#6b7280}.up{display:inline-block;border:0;background:none;padding:6px 0;margin:0;"
            "color:#6b7280}@media(prefers-color-scheme:dark){body{background:#17191c;color:#e8e6e1}a{background:#22252a;"
            "border-color:#33373d}}</style></head><body>"
            f'<a class="up" href="/?view=helfer&amp;h={esc(quote(me))}">&larr; Denmates</a><h1>{esc(name)}</h1>'
            + ("".join(rows) or "<p>&middot;</p>") + "</body></html>").encode()


# ---------- small programs that a Mate made (ticket 18) ----------
# A page forgets. What has to keep something, or to be the same on two phones, needs a program that goes on running. A Mate writes one
# as a file of Python in a folder of its own in its work/, and tells the box so (bin/den-serve, at_serve); it starts none itself. The box begins
# it, by the keeper, as a user of its own and shut in more narrowly than a run (server/keeper.py, ask_serve); begins it anew when it falls,
# and with each start of the box, so that nobody has to think of it; and hands on to it what is asked at /s/<Mate>/<name>/ (H._small).
# So it lies behind the box's one address, no port is opened to the outside, and nothing is set up in Tailscale. No AI goes with it.
# What there is stands in the box's list and not in the Mate's folder. One thread looks at the list and at what runs (serve_look), and one
# rule says what is to run (serve_wanted): so a Mate that retires, comes back or changes hands needs no more than that it is ended first.

SERVE = "serve.json"        # "<the Mate's address>/<name>" -> what (it is for), folder and file below work/, port, on; failed, told (its Mate knows it), said (its last output); title, kind (of its first page)
SERVED = {}                 # the same key -> Small: what the box knows of it since it began it
SERVING = threading.RLock() # held where one is begun or ended. Taken before GATE and FILES, never after
SERVE_NOW = threading.Event()   # something has changed: serve_thread looks at once
STILL = threading.Event()   # set while the box becomes a family: none runs, for their users change
SETTLED = threading.Event() # set once each has had its time to begin after the box's start: until then a page that is still open is not sent to a new key (H._small)
SERVE_EACH, SERVE_ALL, SERVE_PORTS = 3, 10, range(7400, 7500)     # of a Mate, of the box; as PORTS in keeper.py
SERVE_PAUSES = (5, 30, 120)     # seconds before it is begun again after its first, second and third fall; after one more it stands as failed
SERVE_STEADY, SERVE_WAIT, SERVE_SAID = 600, 20, 20_000      # seconds after which earlier falls are forgotten; that den-serve waits until it answers; bytes kept of its output
SERVE_AT_ONCE, SERVE_IN, SERVE_OUT, SERVE_SILENT = 24, 10_000_000, 100_000_000, 60     # requests to one at a time, bytes of a request and of an answer, seconds without a word
SERVE_NAME, _PART = r"[a-z][a-z0-9-]{0,30}", r"\w[\w .-]{0,60}"
SERVE_FILE = re.compile(rf"work/({_PART}(?:/{_PART}){{0,3}})/({_PART}\.py)")
SERVE_STATES = {"runs": "it runs", "starts": "it begins", "waits": "it fell, and is begun again in a moment", "failed": "it fell again and again, and is not begun any more", "stopped": "stopped"}
SERVE_USAGE = ("usage: den-serve add <name> \"<what it is for>\" work/<folder>/<file.py>   the box keeps it running from now on\n"
               "       den-serve list | start <name> | stop <name> | log <name> | remove <name>   start: also after you changed it")
SERVE_FELL = 'Your small program "{}" does not run any more'     # how the box's message to the Mate begins; the page says it in its own words (talk)
SERVE_TOLD = re.compile(SERVE_FELL.format(f"({SERVE_NAME})"))


class Small:
    """A small program since the box began it: its process at the keeper, its last output, how often it fell. `open`: it was begun with the internet. `up`: it was begun, and that it
    ended was not seen yet. `ready`: it listens. `looked`: the box has seen its first page. `marked`: that page says what it is. `mark`: what is in it (print_of)."""

    def __init__(self):
        self.p, self.out, self.heard = None, bytearray(), []
        self.up = self.ready = self.looked = self.marked = self.open = False
        self.falls, self.began, self.next, self.mark = 0, 0.0, 0.0, ""
        self.places = threading.BoundedSemaphore(SERVE_AT_ONCE)

    def runs(self):
        return self.p is not None and self.p.poll() is None

    def hear(self, pipe, out):
        with contextlib.suppress(OSError, ValueError), pipe:
            for part_ in iter(lambda: pipe.read1(65536), b""):
                with STEPS:
                    out += part_
                    del out[:-SERVE_SAID]

    def said(self):
        for t in self.heard if not self.runs() else ():
            t.join(1)     # its last words
        with STEPS:
            return bytes(self.out).decode("utf-8", "replace").strip()

    def end(self):
        """End it with all it started, and wait for that. Did it go?"""
        if self.p is None:
            return True
        self.p.kill()
        try:
            self.p.wait(SERVE_WAIT)
            return True
        except subprocess.TimeoutExpired:
            return False


def small_programs(mate):
    """The small programs of this Mate, by their key in the list. In a room of an opened Mate there are none."""
    return {k: x for k, x in kept(SERVE).items() if k.rpartition("/")[0] == mate}


def program_folders(d):
    """In which folders below work/ this Mate's small programs lie; in a room those of the Mate it belongs to, for its work/ came along."""
    return [x["folder"] for x in small_programs(the_mate(address(d))).values()] if (CONF / SERVE).exists() else []


def serve_url(key):
    return f"/s/{quote(key)}/"


def serve_wanted(key, x):
    """Is it to run now? While its Mate is here, and nobody is moving that one; beginning a new conversation with it changes nothing."""
    mate = key.rpartition("/")[0]
    return x["on"] and not x.get("failed") and not STILL.is_set() and MOVING.get(mate) in (None, "anew") and agent_dir(mate) is not None


def serve_open(key):
    """Does it reach the internet? As the admin set it for the person whose Mate made it; where one person lives alone: yes."""
    p = runner_of(agent_dir(key.rpartition("/")[0]))[1]
    return bool(p) and p["programs_internet"] is True


def serve_state(key, x):
    s = SERVED.get(key)
    if not x["on"] or x.get("failed"):
        return "failed" if x["on"] else "stopped"
    return "runs" if s and s.ready and s.runs() else "waits" if s and s.falls and not s.up else "starts"


def serve_said(key):
    """Its last output: since it was begun, or what the list kept of it."""
    s = SERVED.get(key)
    return s and s.said() or (kept(SERVE).get(key) or {}).get("said") or ""


def serve_note(key, **what):
    """Change what the list says of it; not when it was taken off meanwhile."""
    with small(SERVE) as all_of:
        if key in all_of:
            all_of[key].update(what)


def serve_begin(key, x):
    """Begin it, by the keeper. What went wrong stands in its output, and counts as a fall. The caller holds SERVING."""
    s, (mate, _, name) = SERVED[key], key.rpartition("/")
    s.p, s.out, s.heard, s.up, s.ready, s.looked, s.began = None, bytearray(), [], True, False, False, time.monotonic()
    try:
        d = agent_dir(mate)
        who, p = runner_of(d)
        if not p:
            raise NotKept("this computer has no way to keep a program in")
        at, tz = {"who": who, "place": p["place"] or HERE}, os.environ.get("TZ") or ""
        keeper(dict(at, do="person"))[1].close()
        f = d / "work" / x["folder"] / x["file"]
        s.mark = print_of(d, f, f.read_bytes() if f.is_file() else b"", PROGRAM_CODE)
        s.open = p["programs_internet"] is True
        s.p = Kept(dict(at, do="serve", open=s.open, mate=d.name, folder=x["folder"], file=x["file"], port=x["port"], base=serve_url(key), tz=tz if re.fullmatch(r"[A-Za-z0-9_+/-]{0,64}", tz) else ""))
    except (NotKept, OSError) as e:
        s.out += f"The box could not begin it: {e}".encode()
        return
    s.p.stdin.close()
    s.heard = [threading.Thread(target=s.hear, args=(pipe, s.out), daemon=True) for pipe in (s.p.stdout, s.p.stderr)]
    for t in s.heard:
        t.start()


def serve_look():
    """One look at the list and at what runs. True when something is on its way, and the next look is to come soon."""
    soon = False
    with SERVING:
        all_of = kept(SERVE)
        # Also one whose person has the internet for them now, or no more: all of that person's run as one user, so all are ended before the first is begun anew.
        for key in [k for k, s in SERVED.items() if k not in all_of or not serve_wanted(k, all_of[k]) or s.runs() and s.open != serve_open(k)]:
            if SERVED[key].end():
                del SERVED[key]
        for key, x in all_of.items():
            if not serve_wanted(key, x):
                continue
            s, t = SERVED.setdefault(key, Small()), time.monotonic()
            if s.up and not s.runs():
                s.up = s.ready = False
                if t - s.began > SERVE_STEADY:
                    s.falls = 0
                s.falls += 1
                log("a small program fell:", key, *([f"(code {s.p.returncode})"] if s.p else []))
                if s.falls > len(SERVE_PAUSES):
                    serve_failed(key, s)
                    continue
                s.next = t + SERVE_PAUSES[s.falls - 1]
            if not s.up and t >= s.next:
                serve_begin(key, x)
            elif s.up and not s.ready and {u for u, _ in listening(x["port"])} == {s.p.uid}:
                s.ready = True
                threading.Thread(target=serve_first, args=(key, x, s), daemon=True).start()
            elif s.up and t - s.began > SERVE_STEADY and (s.falls or x.get("told")):
                s.falls = 0
                serve_note(key, told=False)
            soon = soon or s.up and not s.ready and t - s.began < 30      # one that never listens is looked at as the others are
    return soon


def serve_failed(key, s):
    """It fell once too often: it stands as failed, also after the box starts again, and its Mate is told, once. When the Mate begins it
    anew and that does not last either it is not told again, or it would work on it without end; when the person does, it is."""
    (mate, _, name), said, known = key.rpartition("/"), s.said(), kept(SERVE).get(key) or {}
    del SERVED[key]
    serve_note(key, failed=True, told=True, said=said)
    if known.get("told"):
        return
    with GATE:
        d = None if moving(mate) else agent_dir(mate)
        if d:
            post_message(d, f"From: box\n\n{SERVE_FELL.format(name)}: it fell {len(SERVE_PAUSES) + 1} times, and the box does not begin it again by itself. It lies in work/{known['folder']}/{known['file']}. "
                            f"Find out why, mend it, and begin it with: den-serve start {name}. When you cannot mend it, tell the person so in one sentence. Its last output:\n\n{said[-2000:] or '(it printed nothing)'}",
                         **({"from": "box"} if housed(d) else {}))


def serve_first(key, x, s):
    """The box's own look at its first page, as nobody (p0): its title, and what it counts as."""
    b, at = b"", "/"
    try:
        for _ in range(4):
            c, r = serve_ask(s, x["port"], "GET", at, {"Accept": "text/html", **serve_who("", {})}, wait=10)
            with contextlib.closing(c):
                to = serve_inside(r.headers.get("Location"), at, x["port"], serve_url(key)) if 300 <= r.status < 400 else None
                if to is None:
                    b = r.read(2_000_000) if (r.headers.get("Content-Type") or "").startswith("text/html") else b""
                    break
                at = "/" + to
    except (OSError, http.client.HTTPException, UnicodeError):
        pass
    s.marked = bool(KIND.search(b[:50_000])) or not b
    serve_note(key, title=title_in(b[:6000].decode("utf-8", "replace")), kind=kind_marked(key.rpartition("/")[0], b))
    s.looked = True


def serve_set(key, on, **more):
    """Its Mate or its person starts it, which begins it anew when it runs, stops it (False), or takes it off the list (None). Did it end before?"""
    with SERVING:
        s = SERVED.get(key)
        said = serve_said(key)
        if s and not s.end():
            return False
        SERVED.pop(key, None)
        if on is None:
            with small(SERVE) as all_of:
                all_of.pop(key, None)
        else:
            serve_note(key, on=on, failed=False, said="" if on else said, **more)
    SERVE_NOW.set()
    return True


def end_programs(mate=None):
    """End the small programs of a Mate, or all of them, before a folder moves. Did they go? The caller has said first why they are not wanted
    any more (MOVING, STILL): one that is being begun at this moment is waited for, and ended too."""
    with SERVING:
        its = {k: s for k, s in SERVED.items() if mate in (None, k.rpartition("/")[0])}
        for s in its.values():
            if s.p:
                s.p.kill()       # all are told at once
        gone = [k for k, s in its.items() if s.end()]
        for k in gone:
            del SERVED[k]
        return len(gone) == len(its)


def serve_moved(old, new):
    """The Mate has another address now: its small programs stand in the list by it."""
    if small_programs(old):
        with small(SERVE) as all_of:
            for key in [k for k in all_of if k.rpartition("/")[0] == old]:
                all_of[f"{new}/{key.rpartition('/')[2]}"] = all_of.pop(key)


def serve_opens(mate):
    """Who opens what this Mate made, for the Mate itself: it would promise a list to the whole family that its person alone can open. That
    person sets it (mate_settings), and it begins with the person alone."""
    if not persons():
        return ""
    if common(mate) or mates()[mate]["pages"] == "family":
        return " The whole family can open it."
    p = person_of(agent_dir(mate))[1]
    return f" Now only {p['name']} can open it{'' if p['admin'] else ', and the admin'}, nobody else in the family. When others are to use it, say so in your answer: " \
        f"{p['name']} lets the whole family open it on the box's page, in your own view, below your small programs."


def serve_answers(key, word):
    """For the Mate that has just begun it: wait until it answers, and say its address; or why not, with its last output."""
    SERVE_NOW.set()
    name, end, s, fell = key.rpartition("/")[2], time.monotonic() + SERVE_WAIT, None, False
    while time.monotonic() < end and not fell and not (s and s.looked):
        time.sleep(0.1)
        s = SERVED.get(key)
        fell = bool(s and s.falls and not s.up or (kept(SERVE).get(key) or {}).get("failed"))
    if s and s.looked and not fell:
        return f"{word}: {name}. The person opens it at {serve_url(key)} on the box's page. It goes on running by itself, also after the box starts again. What it keeps lies in the folder data beside it." + serve_opens(key.rpartition("/")[0]) + \
            ("" if s.marked else f' Its first page does not say what it is: lay <meta name="den-kind" content="game"> into its head (game, learn or other), then: den-serve start {name}')
    said = serve_said(key)[-3000:]
    raise Not(f"{name} does not run: it ended. Mend it, then: den-serve start {name}. Its last output:\n{said or '(it printed nothing)'}" if fell else
              f"{name} runs, but does not listen on its port, so nobody can open it. It has to listen on 127.0.0.1 and on the port that stands in the environment: int(os.environ[\"PORT\"]). Mend it, then: den-serve start {name}."
              + (f" Its last output:\n{said}" if said else ""))


def serve_thread():
    while True:
        SERVE_NOW.clear()
        soon = False
        try:
            soon = serve_look()
        except Unreadable:      # what runs goes on; loop_thread says it
            pass
        except Exception:
            log_exc("small programs")
        if not soon:
            SETTLED.set()
        SERVE_NOW.wait(0.3 if soon else 2)


# What is asked of one, and what comes back. A person's run cannot reach these ports, and a program can answer only at its own (keeper.py). But
# where the kernel holds nobody from taking a port that is free, another person's program could stand there while this one is down. So the box looks who listens
# before it connects and once more after, and only then says a word: what is typed there, and who types it, is for this program alone.

def listening(port):
    """Who listens on this port inside the box, from the system's own list: {(user, socket)}."""
    found = set()
    for table in ("tcp", "tcp6"):
        with contextlib.suppress(FileNotFoundError), open(f"/proc/net/{table}") as f:
            for row in f:
                x = row.split()
                if x[3] == "0A" and x[1].endswith(f":{port:04X}"):
                    found.add((int(x[7]), x[9]))
    return found


def serve_ask(s, port, method, path, headers, body=b"", wait=SERVE_SILENT):
    """Ask it: (the connection, the answer). OSError where it is not the one that listens there."""
    there = listening(port)
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=wait)
    try:
        c.connect()
        if not s.p or {u for u, _ in there} != {s.p.uid} or listening(port) != there:
            raise ConnectionRefusedError("it does not listen there")
        c.putrequest(method, path, skip_accept_encoding=True)
        for k, v in headers.items():
            c.putheader(k, v)
        c.endheaders(body or None)
        return c, c.getresponse()
    except BaseException:
        c.close()
        raise


def serve_who(who, p):
    """Who asks, for the program. It believes these lines, for the box takes out what a browser sends under their names. The name is written as in
    an address, since a header holds plain letters only. Nobody, for the box's own look: p0."""
    return {"X-Den-Who": who or "p0", "X-Den-Name": quote(p.get("name") or ""), "X-Den-Admin": str(int(p.get("admin") is True)), "X-Den-Child": str(int(p.get("kind") == "child"))}


def serve_inside(to, at, port, base):
    """Where a program sends the browser on, as the address below its own; None when that is somewhere else. It was asked at `at`, and may name what
    it sees, /list, or its address at the box, /s/@Mia/spiele/liste/list."""
    try:
        u = urlparse(urljoin(f"http://127.0.0.1:{port}{at}", to or ""))
        if not to or u.scheme != "http" or u.netloc not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            return None
    except ValueError:
        return None
    path = u.path
    for own in (base, unquote(base)):
        if f"{path}/".startswith(own):
            path = path[len(own) - 1:]
            break
    return quote(path.lstrip("/"), safe="/%:@!$&'()*+,;=~-._") + (f"?{quote(u.query, safe=string.punctuation)}" if u.query else "") + (f"#{quote(u.fragment, safe=string.punctuation)}" if u.fragment else "")


# ---------- network: Tailscale inside the box (optional, off until the person switches it on) ----------
# The box runs its own node in userspace mode (no privileges, no host network). Signing in happens in the
# person's browser through the link the page shows. Only the box's one page is served into the tailnet; no
# funnel, no routes, no exit node, no ssh. The page is served over https on the node's own name; a tailnet must
# allow https certificates once (tailscale.com/kb/1153/enabling-https), and the machine name is then listed in a
# public ledger, which the page tells the person.

TS_DIR = CONF / "tailscale"
TS_SOCK = TS_DIR / "tailscaled.sock"
TS = {"proc": None, "https": None}
_TS_NAMES = {"at": 0.0, "names": set()}

# The page answers only when it is asked under one of its own names (finding S1): a site elsewhere that points a
# name of its own at the box is turned away, so it can neither read the page's answers nor drive the box.
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
MORE_HOSTS = {h.lower().rstrip(".") for h in re.split(r"[,\s]+", os.environ.get("DEN_HOSTS", "")) if h}


def host_name(header):
    """The name in a Host header without its port: "localhost:7300" -> "localhost", "[::1]:7300" -> "::1"."""
    h = (header or "").strip().lower()
    if h.startswith("["):
        return h[1:h.index("]")] if "]" in h else ""
    return re.sub(r":\d*$", "", h).rstrip(".")


def host_ok(header):
    name = host_name(header)
    if not name:
        return False
    if name in LOCAL_HOSTS or name in MORE_HOSTS:
        return True
    if not (TS["proc"] and TS["proc"].poll() is None):
        return False  # no tailnet, so no other name
    if name not in _TS_NAMES["names"] and time.time() - _TS_NAMES["at"] > 10:
        _TS_NAMES["at"] = time.time()  # ask Tailscale again, at most every ten seconds
        try:
            ts_status()
        except Exception:
            pass
    return name in _TS_NAMES["names"]


def ts(*args, timeout=20):
    return subprocess.run(["tailscale", "--socket", str(TS_SOCK), *args], capture_output=True, text=True,
                          timeout=timeout, stdin=subprocess.DEVNULL)


def ts_daemon():
    """Start the box's own tailscaled if it is not running."""
    if TS["proc"] and TS["proc"].poll() is None:
        return True
    TS_DIR.mkdir(parents=True, exist_ok=True)
    try:
        TS["proc"] = subprocess.Popen(
            ["tailscaled", "--tun=userspace-networking", "--statedir", str(TS_DIR), "--state", str(TS_DIR / "state"),
             "--socket", str(TS_SOCK), "--port", "0"],
            stdout=open(TS_DIR / "tailscaled.log", "a"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        return False
    for _ in range(40):
        if TS_SOCK.exists():
            return True
        time.sleep(0.25)
    return False


def ts_status():
    if not shutil.which("tailscaled"):
        return {"available": False, "state": "missing"}
    if not (TS["proc"] and TS["proc"].poll() is None):
        return {"available": True, "state": "off", "was_on": (TS_DIR / "state").exists()}
    try:
        j = json.loads(ts("status", "--json").stdout or "{}")
    except Exception:
        return {"available": True, "state": "starting"}
    me = j.get("Self") or {}
    state = {"Running": "on", "NeedsLogin": "needs sign-in", "Starting": "starting", "Stopped": "off"}.get(
        j.get("BackendState"), j.get("BackendState") or "starting")
    out = {"available": True, "state": state, "name": (me.get("DNSName") or "").rstrip("."),
           "ips": me.get("TailscaleIPs") or [], "serving": bool(TS.get("serving"))}
    # the names the page answers to in the tailnet: the node's full name, its short name, its addresses
    full = out["name"].lower()
    _TS_NAMES.update(at=time.time(), names={n for n in [full, full.split(".")[0], *[str(i).lower() for i in out["ips"]]] if n}
                     if state == "on" else set())
    if state == "on":
        if TS.get("https") is None:
            TS["https"] = ts_https_on()
        term = TERMS.get("tailscale-https")
        out["https"] = bool(TS["https"])
        out["https_busy"] = bool(term)
        out["https_link"] = "" if TS["https"] or not term else next(
            (u for u in term.view()["urls"] if "tailscale.com" in u), "")
    return out


def ts_https_on():
    """Does the node serve over https? Read from tailscale's own serve configuration."""
    try:
        j = json.loads(ts("serve", "status", "--json").stdout or "{}")
    except Exception:
        return False
    return any((v or {}).get("HTTPS") for v in (j.get("TCP") or {}).values())


def ts_serve(https_only=False):
    """After the sign-in: put the box's one page into the tailnet.

    Plain http on the node's name first (port 80), so the page is reachable at once. Then https on the node's
    full name (port 443). Where the tailnet does not allow https yet, `tailscale serve` prints a link for that
    (tailscale.com/kb/1312/serve); it runs in a terminal of its own, so the page can show the link."""
    for _ in range(1440):   # the person may take a while to sign in, perhaps on another device: two hours
        if ts_status().get("state") == "on":
            break
        if not (TS["proc"] and TS["proc"].poll() is None):
            return          # switched off meanwhile
        time.sleep(5)
    else:
        return
    target = f"http://127.0.0.1:{PORT}"
    if not https_only:
        p = ts("serve", "--bg", "--http=80", target, timeout=30)
        TS["serving"] = p.returncode == 0
        log("tailscale serve http", p.returncode, (p.stdout + p.stderr).strip()[-200:])
    if TERMS.get("tailscale-https"):
        TERMS["tailscale-https"].stop()
    term = TERMS["tailscale-https"] = Term(
        "tailscale-https", ["tailscale", "--socket", str(TS_SOCK), "serve", "--bg", "--https=443", target])
    for _ in range(1800):          # the person may need a while to open the link
        time.sleep(1)
        if not term.alive:
            break
    scr = term.screen().strip()
    if TERMS.get("tailscale-https") is term:
        term.stop()
        TERMS.pop("tailscale-https", None)
    TS["https"] = ts_https_on()
    log("tailscale serve https", TS["https"], scr[-200:])


def ts_off():
    """Leave the tailnet and forget the node."""
    try:
        if TS["proc"] and TS["proc"].poll() is None:
            ts("serve", "reset")
            ts("logout")
            TS["proc"].terminate()
            TS["proc"].wait(timeout=10)
    except Exception:
        pass
    if TERMS.get("tailscale-https"):
        TERMS.pop("tailscale-https").stop()
    TS["proc"], TS["serving"], TS["https"] = None, False, None
    shutil.rmtree(TS_DIR, ignore_errors=True)


UPDATE = {"running": False, "looking": False, "last": None, "versions": {}, "failed": None, "held": {}}
# last: the last update that went well. failed: {"at", "programs", "why"} while the last try did not go well. looking: newer versions
# are fetched and tried beside the ones that run, and the Mates go on. running: they are put in place, in seconds, and no run starts.
# held: program -> {"version", "at", "why"}, a newer version that failed its trial and is not taken (server/programs.py).


def versions():
    v = {}
    for h in [h for h in HARNESSES if h in programs.WANTED or installed(h)]:
        try:
            p = subprocess.run([HARNESSES[h]["bin"], "--version"], capture_output=True, text=True, timeout=20,
                               stdin=subprocess.DEVNULL)
            v[h] = (p.stdout or p.stderr).strip().splitlines()[0][:60] if (p.stdout or p.stderr).strip() else "?"
        except Exception:
            v[h] = None
    return v


def update_failure(code, out):
    """What went wrong in a run of the update script, or None. The script goes on after a program that could not
    be updated and says so in a line of its own ("claude: update failed"); it ends with each program's version
    ("vibe: missing" when a program is gone)."""
    lines = [ln.strip() for ln in (out or "").splitlines()]
    bad = [h for h in HARNESSES if any(re.fullmatch(rf"{h}: (update|upgrade|reinstall) failed|{h}: missing", ln) for ln in lines)]
    if bad:
        return {"programs": bad, "why": "a program could not be updated"}
    if code != 0:
        return {"programs": [], "why": f"the update script ended with code {code}"}
    return None


def ask_programs(*what):
    """Have server/programs.py do a part of the update, as a program of its own. Returns its exit code and what went wrong."""
    p = subprocess.run([sys.executable, str(APP / "server" / "programs.py"), *what], capture_output=True, text=True, timeout=4 * 3600, env=run_env(),
                       stdin=subprocess.DEVNULL)
    with open(CONF / "update.log", "a") as f:
        f.write(f"{what[0]} {now().isoformat(timespec='seconds')}\n{p.stdout}{p.stderr}\n")
    return p.returncode, update_failure(p.returncode, p.stdout + p.stderr)


def quiet_moment(secs=6 * 3600):
    """Wait for a moment in which no Mate works and no test runs, and hold every new run from there on. False when none came."""
    for _ in range(secs // 5):
        with GATE:
            if not HOLD.is_set() and not BOX["step"] and not any(r.get("running") for r in [*RUNS.values(), *TESTS.values()]):
                HOLD.set()
                UPDATE["running"] = True
                return True
        time.sleep(5)
    return False


def run_update(again=False):
    """Bring the programs up to date. The Mates go on while a newer version is fetched and tried beside the one they work with; it
    is put in place at a moment when none works. `again`: the person asked for it, so a version that is held is tried once more."""
    global _OC_DIR
    with LOCK:
        if UPDATE["looking"]:
            return
        UPDATE["looking"] = True
    failed = None
    try:
        code, failed = ask_programs("fetch", *(["--again"] if again else []))
        if code == programs.BUSY:   # the first start still installs them: the next look is a minute away
            UPDATE["looking"] = False
            return
        if (waiting := programs.state()["tried"]) and quiet_moment():
            try:
                failed = ask_programs("turn")[1] or failed
                OC_SEARCH["stop"] = OC_SEARCH["stop"] or "opencode" in waiting   # its background service is still the one of the version before
            finally:
                UPDATE["running"] = False
                HOLD.clear()
    except subprocess.TimeoutExpired:
        failed = {"programs": [], "why": "the update took longer than four hours"}
    except Exception as e:
        log_exc("update")
        failed = {"programs": [], "why": type(e).__name__}
    try:
        at = now().isoformat(timespec="seconds")
        UPDATE["held"] = programs.state()["held"]
        if UPDATE["held"]:
            log("held, the trial failed:", ", ".join(f"{h} {x.get('version')}" for h, x in UPDATE["held"].items()))
        if failed:  # kept, so the page can say it and a restart does not forget it; tried again after an hour
            UPDATE["failed"] = dict(failed, at=at)
            write_file(CONF / "update_failed.json", json.dumps(UPDATE["failed"]))
            log("update failed:", failed["why"], " ".join(failed["programs"]))
        else:
            UPDATE["last"], UPDATE["failed"] = at, None
            write_file(CONF / "last_update", at)
            (CONF / "update_failed.json").unlink(missing_ok=True)
            log("update done")
    except Exception:
        log_exc("update")
    finally:
        lists_anew()
        _OC_DIR = None   # another version may take other options (opencode_has_dir)
        UPDATE["versions"] = versions()
        UPDATE["looking"] = False


def update_due():
    """A day after the last update that went well; an hour after a try that did not."""
    try:
        if UPDATE["failed"]:
            return now() - datetime.datetime.fromisoformat(UPDATE["failed"]["at"]) > datetime.timedelta(hours=1)
        return not UPDATE["last"] or now() - datetime.datetime.fromisoformat(UPDATE["last"]) > datetime.timedelta(hours=24)
    except Exception:
        return True


def update_thread():
    """Once a day, while no agent is working, look for newer versions of the programs. A run in progress is never interrupted."""
    UPDATE["versions"] = versions()
    try:
        UPDATE["last"] = (CONF / "last_update").read_text().strip()
    except Exception:
        pass
    try:
        UPDATE["failed"] = json.loads((CONF / "update_failed.json").read_text())
    except Exception:
        pass
    UPDATE["held"] = programs.state()["held"]
    def lists():  # what the services offer, and how much each model holds: asked here, so the page never waits for it
        if installed("opencode"):
            opencode_models()
            model_window("opencode/-")
            opencode_signed()
        if installed("claude") and signed_in("claude") is not False:
            claude_models()
        for h in _LISTS:
            if installed(h):
                service_models(h, True)

    while True:
        try:
            lists()
        except Exception:
            log_exc("lists")
        LISTS.wait(60 if not (all(UPDATE["versions"].values()) and _OC_MODELS["list"]) else 600)
        LISTS.clear()
        try:
            if not all(UPDATE["versions"].values()):
                UPDATE["versions"] = versions()
            if AUTO_UPDATE and (not BOX["looked"] or now() - datetime.datetime.fromisoformat(BOX["looked"]) > datetime.timedelta(hours=24)):
                look_for_box()
            if AUTO_UPDATE and not UPDATE["last"] and not UPDATE["failed"] and all(installed(h) for h in programs.WANTED):
                UPDATE["last"] = now().isoformat(timespec="seconds")   # just installed, in the versions Denmates was tried with: the first look is a day away
                write_file(CONF / "last_update", UPDATE["last"])
            if AUTO_UPDATE and update_due() and not UPDATE["looking"] and not BOX["step"] and not any(r.get("running") for r in list(RUNS.values())):
                log("daily harness update" + (", again after a failure" if UPDATE["failed"] else ""))
                threading.Thread(target=run_update, daemon=True).start()
        except Exception:
            log_exc("update")


# ---------- a new version of the box itself (ticket 40) ----------
# Once a day the box looks at what the newest release says of itself (denmates-app.json), and when the person asks. It sends
# nothing but the question. On the person's click root's part of the box fetches that version, checks it, lays it beside the old
# one and starts the box again (server/renew.py, image/start.sh); the Mates, the sign-ins and the settings lie elsewhere and
# stay. A version that needs another image is installed with the installer: then the page leads to the download.

RELEASES = os.environ.get("DEN_RELEASES") or "https://github.com/skybeast42/denmates/releases"
BOX = {"looked": None, "newest": None, "step": "", "problem": ""}   # newest: what that release says. step: look, fetch, start. problem: why the last try ended


def version_number(version):
    """0.6.1 as three numbers; of a build between two versions the number it began from."""
    m = re.match(r"(\d{1,4})\.(\d{1,4})\.(\d{1,4})", version or "")
    return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)


def news(all_of, above=(0, 0, 0), only=None):
    """What is new, from a list like NEWS.json: [{version, lines: {language: [...]}}], the newest first."""
    out = []
    for v, lines in all_of.items() if isinstance(all_of, dict) else ():
        if isinstance(v, str) and isinstance(lines, dict) and version_number(v) > above and only in (None, version_number(v)):
            out.append({"version": v[:20], "lines": {k: [str(x)[:400] for x in rows[:12]] for k, rows in lines.items() if isinstance(rows, list) and re.fullmatch(r"[a-z]{2}", k)}})
    return sorted(out, key=lambda x: version_number(x["version"]), reverse=True)[:8]


def look_for_box():
    """Look which version is the newest. What cannot be read changes nothing of what was known before."""
    import urllib.error, urllib.request
    if BOX["step"]:
        return
    BOX.update(step="look", problem="")
    try:
        req = urllib.request.Request(f"{RELEASES}/latest/download/denmates-app.json", headers={"User-Agent": "denmates-box"})
        with urllib.request.urlopen(req, timeout=20) as r:
            about = json.loads(r.read(300_000))
        if not re.fullmatch(r"\d+\.\d+\.\d+", about["version"]) or type(about["base"]) is not int:
            raise ValueError("not a version")
        BOX.update(newest={"version": about["version"], "base": about["base"], "news": about.get("news")}, looked=now().isoformat(timespec="seconds"))
    except urllib.error.HTTPError as e:
        if e.code == 404:   # the latest release is from before boxes could do this: it is not newer than this one
            BOX.update(newest=None, looked=now().isoformat(timespec="seconds"))
        else:
            BOX["problem"] = "look"
            log("looking for a new version:", e.code)
    except Exception as e:
        BOX["problem"] = "look"
        log("looking for a new version:", type(e).__name__)
    finally:
        BOX["step"] = ""


def image_base():
    """The number of the image the box runs from (server/renew.py, base): 0 where the box cannot exchange itself."""
    try:
        return int(Path("/den/BASE").read_text()) if Path("/den/app").is_symlink() and Path("/den/start.sh").is_file() else 0
    except (OSError, ValueError):
        return 0


def box_view():
    """For the page: the version that runs, whether there is a newer one, how it is brought in ("button" or "installer"), and what is new."""
    mine, newest = version_number(box_version()), BOX["newest"]
    newer = newest if newest and version_number(newest["version"]) > mine else None
    try:
        own = news(json.loads((APP / "NEWS.json").read_text()), only=mine)
    except (OSError, ValueError):
        own = []
    try:
        failed = Path("/den/failed").read_text().strip()[:20]
    except OSError:
        failed = ""
    return {"version": box_version(), "own": own, "looked": BOX["looked"], "step": BOX["step"], "problem": BOX["problem"], "failed": failed,
            "newer": newer["version"] if newer else "", "way": "" if not newer else "button" if newer["base"] <= image_base() else "installer", "news": news(newer["news"], mine) if newer else []}


def renew_box(given):
    """The person wants the newer version now: (answer, http code). `now`: runs that are going are ended; without it they are named, and
    nothing happens. The message of a run that is ended stays open, and its Mate takes it up again after the start."""
    if BOX["step"]:
        return {"error": "busy"}, 409
    if box_view()["way"] != "button":
        return {"error": "none"}, 409
    going = [n for n, r in list(RUNS.items()) if r.get("running")]
    if going and given.get("now") is not True:
        return {"error": "working", "names": going}, 409
    BOX.update(step="fetch", problem="")
    threading.Thread(target=renewing, daemon=True).start()
    return {"ok": True}, 200


def renewing():
    """Fetch the new version while the Mates go on; then end what goes, and start the box again."""
    try:
        said, conn, _ = keeper({"do": "renew", "step": "fetch"}, secs=1200)
        conn.close()
        log("version", said.get("version"), "is there: the box starts again with it")
        for _ in range(300):   # the programs are being updated just now: that is not cut off
            if not UPDATE["running"]:
                break
            time.sleep(2)
        with GATE:
            HOLD.set()
        BOX["step"] = "start"
        for n in [n for n, r in list(RUNS.items()) if r.get("running")]:
            end_run(n)
        keeper({"do": "renew", "step": "switch"})[1].close()
        time.sleep(90)   # the box ends meanwhile, and this with it
        raise NotKept("the keeper: start")
    except NotKept as e:
        why = str(e).rpartition(": ")[2]
        BOX["problem"] = why if why in ("none", "image", "net", "sum", "broken", "disk") else "start"
        log("the new version was not brought in:", why)
    finally:
        BOX["step"] = ""
        HOLD.clear()


def install_status():
    p = Path("/tmp/den-install.log")
    return p.read_text()[-3000:] if p.exists() else ""


# ---------- what a helper needs to see when something does not work ----------

def scrub(text):
    """Take out of a text what a report must never carry: the box's keys, anything that looks like a key or a
    token, and every link (a sign-in link carries a code, a tailnet link the tailnet's name)."""
    t = str(text or "")
    try:
        for v in read_keys().values():
            if len(v) >= 6:
                t = t.replace(v, "[key]")
    except Exception:
        pass
    t = URL.sub("[link]", t)
    t = re.sub(r"\b[\w.-]+\.ts\.net\b", "[tailnet name]", t)
    t = re.sub(r"\b(?:sk|pk|rk|key|tskey|ghp|gho|ghu|xox[a-z])[-_][A-Za-z0-9_\-]{8,}", "[key]", t)
    t = re.sub(r"\beyJ[A-Za-z0-9_\-]{6,}(?:\.[A-Za-z0-9_\-]+)*", "[token]", t)
    t = re.sub(r"[A-Za-z0-9_\-]{32,}", "[...]", t)
    return re.sub(r"[A-Za-z0-9+/]{40,}={0,2}", "[...]", t)


def box_version():
    """The box's version, as the file VERSION names it; "" when it cannot be read."""
    try:
        return (APP / "VERSION").read_text().strip()[:40]
    except Exception:
        return ""


def last_lines(text, n):
    return [scrub(ln.rstrip())[:300] for ln in str(text or "").strip().splitlines()[-n:]]


def report():
    """A plain text for whoever helps the person: versions, each service's state, each Mate's name and state, the
    last update, the free model's pause, the server's last lines. It names no key, no token, no sign-in screen,
    no link and no word of a message; a job line and a file name are left out too."""
    st, keys, c = settings(), read_keys(), costs()
    yes = lambda v: "unknown" if v is None else "yes" if v else "no"
    out = ["Denmates: what a helper needs",
           "made " + datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z (UTC%z)") + ", box version " + (box_version() or "unknown"),
           f"language: {st.get('language') or 'not chosen'} · look: {st.get('look')} · page password: {yes(password_set())}{f' · a family, persons: {len(persons()) - 1}' if persons() else ' · Mates kept from the sign-ins and keys: ' + (APART['why'] and 'no (' + APART['why'] + ')' or 'yes')}"
           f" · daily limit: {st.get('daily_cap_usd')} USD · starting fresh after {st.get('refresh_tokens')} tokens"
           f" · smallest window: {MIN_WINDOW}"
           f" · web search for Mates on OpenCode: {'on' if st.get('opencode_websearch') else 'off'}"
           + (f" (its settings file could not be set: {OC_SEARCH['problem']})" if OC_SEARCH["problem"] else ""),
           "", "AI programs"]
    key_of = {"claude": "ANTHROPIC_API_KEY", "vibe": "MISTRAL_API_KEY"}
    for h, v in HARNESSES.items():
        t = TESTS.get(h) or {}
        test = "none" if not t else "running" if t.get("running") else f"ok, {t.get('secs')} s" if t.get("ok") else \
            "failed: " + scrub(" ".join(str(t.get("text") or "").split()))[:200]
        model = (opencode_model(False) or "its own choice") if h == "opencode" else (chosen_model(h) or "automatic")
        out.append(f"- {v['title']}: version {UPDATE['versions'].get(h) or 'unknown'} · installed: {yes(installed(h))}"
                   f" · signed in: {yes(signed_in(h))} · model: {scrub(model)} · paid through a key: {yes(costs_money(h))}"
                   + (f" · key in the box: {yes(key_of[h] in keys)}" if h in key_of else "") + f" · last test: {test}")
    out.append("keys in the box: " + (", ".join(k for k in KEY_NAMES if k in keys) or "none") + " (names only)")
    f = UPDATE.get("failed")
    out += ["", "Updates of the programs",
            f"last one that went well: {UPDATE.get('last') or 'none yet'} · running now: {yes(UPDATE['looking'])}",
            "last try: " + (f"failed at {f.get('at')}: {scrub(f.get('why'))}" + (f" ({', '.join(f.get('programs') or [])})" if f.get("programs") else "")
                            + "; tried again an hour later" if f else "went well"),
            "held, since the trial failed: " + ("; ".join(f"{h} {x.get('version')} at {x.get('at')}: {scrub(x.get('why'))}" for h, x in UPDATE["held"].items()) or "none")]
    w, blocked = free_wait_until(), free_blocked()
    clock = lambda x: datetime.datetime.fromtimestamp(x).astimezone().strftime("%H:%M")
    out += ["", "Free models (OpenCode)",
            ("every free model pauses, the first until about " + clock(w) + " (the service's guess)") if w else
            "the person chose a model" if chosen_model("opencode") else "a free model can answer",
            "refused for now: " + (", ".join(f"{m.replace('opencode/', '')} until {clock(u)}" for m, u in sorted(blocked.items())) or "none")]
    known = speeds()
    out += ["", "Seconds to the answer, by model (the box's own runs; the median of the last ten, said from three runs on)"]
    out += [f"- {scrub(m)}: " + (f"{speed_of(m, known):g} s" if speed_of(m, known) is not None else "not enough runs yet")
            + f" ({len(v)} run{'s' if len(v) != 1 else ''}: {', '.join(f'{x:g}' for x in v)})" for m, v in sorted(known.items())] or ["none measured yet"]
    out += ["", "Costs today (the person's day)",
            f"counted toward the limit (API keys): {c['today_usd']} USD of {c['cap_usd']} · not counted (a subscription or a free model): {c['uncounted_usd']} USD"]
    out += ["", "Mates"]
    for a in agents():
        last, ses = a.get("last") or {}, a.get("session") or {}
        run = "none since the box started" if not last else \
            f"{'ok' if last.get('ok') else 'waiting' if last.get('ok') is None else 'failed'}, {last.get('secs', '?')} s, at {last.get('at')}" \
            + (f", model {scrub(last.get('model'))}" if last.get("model") else "") \
            + (f", {'continued' if last.get('continued') else 'fresh start'}" if "continued" in last else "") \
            + (f", answer after {last['answer_secs']} s" + (f" ({last['answer_wait']} s after the message)" if last.get("answer_wait") is not None else "")
               if last.get("answer_secs") is not None else ", no answer file" if last.get("ok") else "")
        going = a.get("now")
        if going:
            run += f" · running now: {going['secs']} s so far" + (f", asks {scrub(going['model'])}" if going.get("model") else "") \
                + (", fresh start" if going.get("fresh") else ", continued" if going.get("fresh") is False else "") \
                + (", steps: " + " ".join(str(x.get("kind")) + (f"x{x['n']}" if x.get("n") else "") for x in going.get("steps") or []) if going.get("steps") else "")
        mine = a.get("mine")
        model = "the service's" if not mine else scrub(mine["model"]) + " (its own" + (", not offered now: the service's is asked" if mine["lost"] else "") \
            + (", small" if mine["small"] else "") + ")"
        out.append(f"- {a['name']}: {a['state']}" + (f" (holds for: {a['hold']})" if a.get("hold") else "") + f" · on {a['harness']}"
                   f" · model: {model} · has a question: {yes(bool(a.get('question')))}"
                   f" · costs money: {yes(a['paid'])} · open messages: {a['open']} · started: {yes(a['loop'])} · last run: {run}"
                   + (f" · conversation: {ses.get('context_tokens')} of {ses.get('limit')} tokens, {ses.get('runs')} runs" if ses.get("context_tokens") else ""))
    try:
        all_ = SKILLS.shared(BEASTS, APP)
        out.append(f"shared by all Mates: {len(all_['skills'])} skill{'s' if len(all_['skills']) != 1 else ''}, "
                   f"{len(all_['fields'])} field{'s' if len(all_['fields']) != 1 else ''} · skills of the box: {len(SKILLS.box(APP))}")
    except Exception:
        pass
    away = retired()
    if away:
        out.append("retired by the person (in the archive, no runs): " + ", ".join(a["name"] + (f" since {a['since']}" if a["since"] else "") for a in away))
    n = ts_status()
    out += ["", "Network", f"Tailscale: {n.get('state')}" + (f" · https: {yes(n.get('https'))}" if n.get("state") == "on" else "")]
    out += ["", "The server's last lines (UTC)"] + (last_lines("\n".join(LOG), 40) or ["none"])
    if f:
        try:
            out += ["", "The update's last lines"] + last_lines((CONF / "update.log").read_text(errors="replace")[-6000:], 15)
        except Exception:
            pass
    if install_status().strip():
        out += ["", "The first setup's last lines"] + last_lines(install_status(), 12)
    return "\n".join(out) + "\n"


# ---------- who may do what in a family ----------
# Every request is held against this table before anything else is done with it (H._family), and an address that is not in it
# is refused. A box with one person has no use for it.
#   all      everybody, also who has not signed in         person   everybody who has
#   mate     the person whose Mate it is                   pages    whoever may open that Mate's pages and small programs, as its person set it
#   read, write  the same, and with the family's own Mates (common) everybody who has signed in
#   anew     the person whose Mate it is
# The admin may do all of it. The family itself is nobody who signs in. In a room (@Tom/schule~p3, ticket 46) whoever it is for may read,
# write, begin anew and open the pages, as long as the Mate is open to that person; the person whose Mate it is, and the admin, only read.
MAY = {
    "all": ["GET /", "GET /index.html", "GET /icon.svg", "GET /favicon.ico", "GET /fonts/*", "GET /api/who", "POST /api/signin", "POST /api/signout"],
    "person": ["GET /api/state", "GET /api/made", "POST /api/asked", "GET /api/grapevine", "POST /api/me", "GET /api/know", "POST /api/know", "GET /api/shared", "POST /api/shared", "GET /api/play", "POST /api/play"],
    "read": ["GET /api/agents/*/talk", "GET /api/agents/*/picture"],
    "write": ["POST /api/agents/*/message", "POST /api/agents/*/halt", "GET /api/agents/*/routines", "POST /api/agents/*/routine"],
    "anew": ["POST /api/agents/*/anew"],
    "mate": ["GET /api/agents/*/files", "GET /api/agents/*/skills", "GET /api/agents/*/program", "POST /api/agents/*/program",
             *(f"POST /api/agents/*/{what}" for what in ("harness", "model", "settings", "start", "stop", "retire", "restore", "delete"))],
    "pages": ["GET /m/*", "GET /s/*", "GET /api/agents/*/pages"],
    "admin": ["GET /design/*", "GET /api/agents/*/earlier", "POST /api/agents/*/kind", "POST /api/agents/*/give", "GET /api/family", "POST /api/family/*", "GET /api/report",
              "GET /api/login/*", "POST /api/login/*", "POST /api/network/*", "POST /api/keys", "POST /api/update", "POST /api/box/look", "POST /api/box/renew", "POST /api/settings", "POST /api/test/*"],
}


def may(who, right, name=""):
    """May this person ("": nobody has signed in) use an address of this kind, for the Mate `name`? Answered from the records
    alone, before a look at the Mate: so a refusal takes the same time and says the same whether there is such a Mate or not."""
    p, (mate, _, guest) = persons().get(who), name.partition(GUEST)
    if guest and right not in ("all", "person", "admin"):
        if not p or mate not in mates() or not lies(name)[0]:
            return False
        return right in ("read", "write", "anew", "pages") and opened(mate, who) != "no" if who == guest else right in ("read", "pages") and (p["admin"] or decides(who, mate))
    if right == "all" or p and p["admin"]:
        return True
    if not p or right == "admin":
        return False
    return right == "person" or name.startswith(p["place"] + "/") or right in ("read", "write") and common(name) or \
        right == "read" and (mates().get(name) or {}).get("whole") is True and opened(name, who) != "no" or \
        right == "pages" and (mates().get(name) or {}).get("pages") == "family" and bool(agent_dir(name))


def me(who):
    """The person at this device, for the page: who it is and its own frame, how many of its messages of today are used up, and for
    how many days a child's window that it emptied is kept. Without the admin's words: those are the admin's."""
    p = persons()[who]
    return {"who": who, **{k: p[k] for k in ("name", "kind", "admin", "place", "models", "internet", "sees", "doors", "new", "messages", "aloud", "speak", "play", "play_each")}, "used": used(who), "played": minutes_played(who), "keeps": EARLIER_DAYS}


def wishes(who):
    """The wishes for a new Mate that wait for the admin's word: for the admin all, else this person's own."""
    return [{"id": id_, **{k: x[k] for k in ("who", "name", "harness", "job", "at")}} for id_, x in kept(WISHES).items() if persons()[who]["admin"] and x["who"] in persons() or x["who"] == who]


def signs(who):
    """The persons whose Mates this one sees, or of whom one is open to it, the family itself first: for the names in the picture."""
    p, open_ = persons()[who], {a.partition("/")[0] for a in opened_to(who)}
    return [{"who": w, "name": q["name"], "kind": q["kind"], "place": q["place"]} for w, q in persons().items() if w == who or p["admin"] or p["sees"] == "all" or q["kind"] == "family" or q["place"] in open_]


def others(who):
    """What a person sees of the Mates of the others, when its frame lets it see the whole burrow: the name, by which the page
    draws the animal, and whether it works. Never what about."""
    p, open_ = persons()[who], opened_to(who)     # those stand among the Mates it writes to
    return [{"name": a, "works": bool((RUNS.get(a) or {}).get("running"))} for a in listed_mates()
            if not a.startswith(p["place"] + "/") and not common(a) and a not in open_ and seen_of(a) and agent_dir(a)] if p["sees"] == "all" else []


def own_settings(who, st):
    """Language and look are each person's own; until it has chosen, the box's hold."""
    p = persons()[who]
    return {k: p.get(k) or st.get(k) for k in ("language", "look")}


OF_MATE = ("name", "harness", "loop", "job", "moving", "open", "busy", "state", "hold", "until", "model", "mine", "question", "routines", "now", "session",
           "door", "seen", "pages", "common", "instead", "talks", "lets", "whole", "guests", "how", "of", "asked")
OF_RUN = ("ok", "secs", "at", "continued", "model", "answers", "answer_secs", "answer_wait")


def state_of(who):
    """What the page of a person who is not the admin asks every few seconds: put together from what that person may see, so
    nothing that the box's own state gets later is in it by itself. `reads`: who can read everything here. Its Mates, and the
    family's own ones (common), to which everybody writes: of whom those can write to this person is not told."""
    p, all_of = persons()[who], [*agents(persons()[who]["place"]), *(dict(a, talks=[], lets={}, guests=[], how=opened(a["name"], who), asked=waiting(a["name"], who)) for q in persons().values() if q["kind"] == "family" for a in agents(q["place"])),
                                 *(guest_view(a, who) for a in opened_to(who))]
    return {"me": me(who), "reads": [q["name"] for q in persons().values() if q["admin"]], "persons": signs(who), "others": others(who),
            "settings": own_settings(who, settings()), "version": box_version(), "keeper": AWAY.KEEPER, "skills": {"box": SKILLS.box(APP), "stamp": shared_stamp(who)},
            "know": know_now(who), "wishes": wishes(who), "asked": asked_of(who),
            "agents": [{**{k: a[k] for k in OF_MATE if k in a}, "last": a["last"] and {k: a["last"][k] for k in OF_RUN if k in a["last"]}} for a in all_of],
            "retired": retired(p["place"]), "grapevine": grapevine_now(p["place"]), "min_window": MIN_WINDOW,
            "models": {h: {"title": v["title"], "list": [m for m in ["", *listed(h)] if not (m and too_small(h, m)) and (not p["models"] or f"{h}:{m}" in p["models"])],
                           **({"names": {m["value"]: m["name"] for m in (claude_models(False) if h == "claude" else service_models(h))}} if h == "claude" or h in _LISTS else {})} for h, v in HARNESSES.items() if not barred(h, p)}}


def family_view():
    """The page "Family", which the admin alone sees: each person with its frame, who was taken out, and what the step to a family
    could not move yet."""
    keys = ("name", "kind", "admin", "place", *FRAME)
    return {"persons": {who: {**{k: p[k] for k in keys}, "pin": bool(p.get("pin")), "used": used(who), "played": minutes_played(who), "play_more": played(who)["more"], "spent": spent(who)} for who, p in persons().items()},
            "out": [{"who": who, "name": p["name"]} for who, p in everybody().items() if p.get("out")],
            "left": sorted(a.partition("/")[2] for a in mates() if AWAY.is_mate(BEASTS / a.partition("/")[2]))}


# ---------- a time for playing (ticket 45) ----------
# What a Mate makes can be a game, something to learn with, or something else. The Mate says which in the page itself, while it
# makes it (KIND); the admin can say otherwise for a page (`kinds` in the list of the Mates), and that holds, whatever the Mate
# writes later. Only a game counts. The time is that of the person who plays, whoever's Mate made the game: so much a day for
# all games, so much for each. A game is known by what is in it (print_of): a new version is a new game and has its time anew,
# the same one under another name has not. A game is shown inside the box's own page (/?play=<its address>), which counts while
# it can be seen, says so every few seconds, and closes it when the time is over. The game, in its sandbox, reaches neither.
# What a child has to learn with is opened the same way and has no end: only its time is counted, so that the admin sees how
# long a child played and learned, today and in the last seven days (spent).
# A small program (/s/<Mate>/<name>/) is all of this too, by its first page. Among the pages of its Mate it is called /<name>: no page's name begins so.

KINDS = ("game", "learn", "other")
KIND = re.compile(rb"""<meta\s(?=[^>]*\bname\s*=\s*["']?den-kind\b)[^>]*\bcontent\s*=\s*["']?\s*(game|learn|other)""", re.I)
SCRIPT = re.compile(rb"<script\b|<[^>]+\son[a-z]+\s*=", re.I)
PAST = 60               # days of which the box keeps how long each person played and learned
SITTING = {}            # (the device, the Mate, the page) -> when it was last heard of, the mark of what is open there, and what it counts as
SITS = 60               # seconds after which a page that says nothing plays no longer
CODE = (".js", ".mjs", ".css", ".json", ".svg")
PROGRAM_CODE = (*CODE, ".py", ".html", ".htm")


def limited(p):
    return bool(p["play"] or p["play_each"])


def watched(p, kind):
    """Is a page of this kind opened inside the box's page, which counts? A game that has a time, and what a child plays or learns with."""
    return kind == "game" and (limited(p) or p["kind"] == "child") or kind == "learn" and p["kind"] == "child"


def is_page(f):
    return f.suffix.lower() in (".html", ".htm")


def kind_marked(name, b):
    """What a page counts as by itself: as its Mate marked it; without a mark, one with a script by a child's Mate is a game."""
    if found := KIND.search(b[:50_000]):
        return found[1].decode().lower()
    guest = name.partition(GUEST)[2]     # in a room it is made for whoever writes there
    child = any(p["kind"] == "child" and (w == guest if guest else name.startswith(p["place"] + "/")) for w, p in persons().items())
    return "game" if child and SCRIPT.search(b) else "other"


def kind_said(name, rel):
    """What the admin says that it counts as, or ""."""
    kinds = (mates().get(the_mate(name)) or {}).get("kinds") or {}
    said = kinds.get(kind_key(name, rel)) or kinds.get(rel)     # in a room the copy of a page counts as the page does
    return said if said in KINDS else ""


def kind_of(name, rel, b):
    return kind_said(name, rel) or kind_marked(name, b)


def kind_program(key, x):
    """The same of a small program: its first page was looked at when it began (serve_first)."""
    return kind_said(key.rpartition("/")[0], "/" + key.rpartition("/")[2]) or x.get("kind") or "other"


def kind_key(name, rel):
    """Under which name the admin's word on a page stands in the list of the Mates, with its Mate; that of a page in a room begins with the room's sign."""
    guest = name.partition(GUEST)[2]
    return f"{GUEST}{guest}/{rel}" if guest else rel


def set_kind(name, given):
    """The admin says what a page or a small program (/<name>) counts as; null: as its Mate marked it."""
    rel, kind = given.get("file"), given.get("kind")
    if kind is not None and kind not in KINDS:
        raise No("kind")
    d = agent_dir(name)
    f = mate_file(d, rel) if d and isinstance(rel, str) and rel and "\0" not in rel and rel[0] != "/" else None
    if (f is None or not f.is_file() or not is_page(f)) and not (isinstance(rel, str) and rel[:1] == "/" and f"{name}{rel}" in small_programs(name)):
        raise No("not found", 404)
    with FILES:
        mate, key = the_mate(name), kind_key(name, rel)
        kinds = {k: v for k, v in ((mates().get(mate) or {}).get("kinds") or {}).items() if k != key}
        set_mate(mate, {"kinds": dict(kinds, **({key: kind} if kind else {}))})


def print_of(d, f, b, code=CODE):
    """The mark of what is in a game: its page, and the code that lies beside it or in folders below. Of a small program its file, and what lies there
    (PROGRAM_CODE); never what it keeps, which changes with each move."""
    h, work, top, data = hashlib.sha256(b), (d / "work").resolve(), f.parent, {f"{x}/data" for x in program_folders(d)}
    found = [f.parent / n for n in sorted(x.name for x in top.iterdir() if x.is_file())]
    if top != work:
        for low in sorted((x for x in top.iterdir() if x.is_dir() and not x.name.startswith(".") and x.name != "node_modules" and x.relative_to(work).as_posix() not in data), key=str):
            found += sorted((x for x in low.iterdir() if x.is_file()), key=str)
    for x in found[:200]:
        if x.suffix.lower() in code and x != f:
            try:
                h.update(x.name.encode() + b"\0" + x.read_bytes())
            except OSError:
                pass
    return h.hexdigest()[:24]


def play_day():
    """What each person played today, by the box's own clock: who -> {all: seconds of games, more: minutes the admin gave, games: {mark: seconds},
    learn: seconds of what is to learn with, pages: {address: [title, kind, seconds]}}."""
    found = kept("play.json")
    return found if found.get("day") == str(today()) else {}


def played(who):
    return {"all": 0, "more": 0, "games": {}, "learn": 0, "pages": {}, **(play_day().get(who) or {})}


def minutes_played(who):
    return int(played(who)["all"] // 60)


@contextlib.contextmanager
def playing(who):
    """A person's playing of today, to change."""
    with small("play.json") as c:
        if c.get("day") != str(today()):
            past = days_past(c)
            c.clear()
            c.update(day=str(today()), past={k: past[k] for k in sorted(past)[-PAST:]})
        yield c.setdefault(who, played(who))


def days_past(c):
    """The days before today: day -> who -> [seconds played, seconds learned]. The last one on which somebody played may still stand in the record as its day."""
    past = dict(c.get("past") or {})
    if c.get("day") and c["day"] != str(today()):
        past[c["day"]] = {who: [round(x.get("all", 0)), round(x.get("learn", 0))] for who, x in c.items() if who not in ("day", "past")}
    return past


def spent(who):
    """How long a person played and learned with what Mates made, in seconds: today, with the pages, and in seven days with today."""
    mine, first = played(who), str(today() - datetime.timedelta(days=6))
    past = [x[who] for day_, x in days_past(kept("play.json")).items() if first <= day_ < str(today()) and who in x]
    return {"play": round(mine["all"]), "learn": round(mine["learn"]), "week": {"play": round(mine["all"]) + sum(x[0] for x in past), "learn": round(mine["learn"]) + sum(x[1] for x in past)},
            "pages": [{"mate": a.rpartition("/work/")[0], "title": t, "kind": k, "secs": round(n)} for a, (t, k, n) in sorted(mine["pages"].items(), key=lambda x: -x[1][2])[:12]]}


def play_left(who, print_):
    """How long this person can still play this game today, in seconds, and what ends it: the day or the game. None: nothing does."""
    p, mine = persons()[who], played(who)
    ends = [(max(0, 60 * (p[key] + mine["more"]) - used_), by) for key, used_, by in (("play", mine["all"], "day"), ("play_each", mine["games"].get(print_, 0), "game")) if p[key]]
    return {"left": round(min(ends)[0]), "by": min(ends)[1]} if ends else {"left": None, "by": None}   # both over: the day, since no better version helps then


def play_more(who, given):
    """The admin gives a person more minutes for today: for the day, and for each game."""
    if type(given.get("minutes")) is not int or not 0 < given["minutes"] <= 240:
        raise No("what")
    one_of(persons(), who)
    with playing(who) as mine:
        mine["more"] = min(1440, mine["more"] + given["minutes"])


def page_at(path):
    """The Mate's page an address below /m/ names: (its Mate, its folder, the file, the file's name below work/, what is in it)."""
    path = urlparse(path if isinstance(path, str) else "").path
    parts = [x for x in path.split("/") if x]
    name, n = named(parts) if parts[:1] == ["m"] else ("", 0)
    d = agent_dir(name) if name else None
    f = mate_file(d, unquote("/".join(parts[n:]))) if d and "\0" not in unquote(path) else None
    if f is not None and f.is_dir():
        f = f / "index.html"
    if f is None or not f.is_file() or not is_page(f):
        raise No("not found", 404)
    return name, d, f, f.relative_to((d / "work").resolve()).as_posix(), f.read_bytes()


def opened_at(path):
    """What an address below /m/ or /s/ names: (its Mate, its name in the list of that Mate, its title, what it counts as, a way to get its mark, whether it can
    be opened now)."""
    way = [x for x in urlparse(path if isinstance(path, str) else "").path.split("/") if x]
    if way[:1] != ["s"]:
        name, d, f, rel, b = page_at(path)
        return name, rel, page_title(f) or f.parent.name, kind_of(name, rel, b), lambda: print_of(d, f, b), True
    name, n = named(way)
    short = unquote(way[n]) if len(way) > n else ""
    key = f"{name}/{short}"
    x, s = small_programs(name).get(key) if agent_dir(name) else None, SERVED.get(key)
    if not x:
        raise No("not found", 404)
    return name, f"/{short}", x.get("title") or short, kind_program(key, x), lambda: s.mark if s else "", serve_state(key, x) == "runs"


def play_open(who, device, path):
    """Somebody opens a game: what the page needs to show it and to count. `src` is missing when there is no time left."""
    name, rel, title, kind, mark, open_ = opened_at(path)
    if not may(who, "pages", name):
        raise No("not found", 404)
    p, mark = persons()[who], mark()
    said = {"mate": name, "file": rel, "title": title, "kind": kind, "mine": may(who, "write", name), "each": p["play_each"], "day": p["play"], **(play_left(who, mark) if kind == "game" else {"left": None, "by": None})}
    if not watched(p, kind):
        return dict(said, left=None, by=None)
    if not open_:
        raise No("stopped", 409)       # a small program that does not run now
    if said["left"] != 0:
        for old in [k for k, v in list(SITTING.items()) if time.monotonic() - v[0] > 86400]:
            SITTING.pop(old, None)
        SITTING[device, name, rel] = time.monotonic(), mark, kind
        said["src"] = f"/s/~{program_key(device, name + rel)}/{quote(name + rel)}/" if rel[0] == "/" else f"/m/~{page_key(device, name)}/{quote(name)}/{quote(rel)}"
    return said


def play_on(who, device, path, secs):
    """The page says how many seconds a game could be seen since it last said so. No more than went by counts; after a restart
    of the box, when nothing is known of it, half a minute at most."""
    if isinstance(secs, bool) or not isinstance(secs, (int, float)) or not 0 <= secs <= 86400:
        raise No("what")
    name, rel, title, kind_, mark, _ = opened_at(path)
    if not may(who, "pages", name):
        raise No("not found", 404)
    at = time.monotonic()
    last, mark, kind = SITTING.get((device, name, rel)) or (at - 28, mark(), kind_)
    if not watched(persons()[who], kind):
        return {"left": None, "by": None}
    with playing(who) as mine:
        add = min(secs, at - last + 2)
        if kind == "game":
            mine["all"] = round(mine["all"] + add, 1)
            mine["games"][mark] = round(mine["games"].get(mark, 0) + add, 1)
        else:
            mine["learn"] = round(mine["learn"] + add, 1)
        page = mine["pages"].setdefault(f"{name}/work/{rel}", ["", kind, 0])
        page[:] = title, kind, round(page[2] + add, 1)
    left_ = play_left(who, mark) if kind == "game" else {"left": None, "by": None}
    if left_["left"] == 0:
        SITTING.pop((device, name, rel), None)
    else:
        SITTING[device, name, rel] = at, mark, kind
    return left_


def plays(device, name, rel):
    return time.monotonic() - (SITTING.get((device, name, rel)) or (-1e9,))[0] < SITS


def pages_for(who, d):
    """The list of a Mate's pages for this person: what each counts as, and for a game how long this person can still play it."""
    name, list_ = address(d), pages(d)
    work = (d / "work").resolve()
    for x in list_ if who else ():
        if x["kind"] == "page":
            try:
                f = work / x["file"]
                b = f.read_bytes()
                x["as"] = kind_of(name, x["file"], b)
                if persons()[who]["admin"]:
                    x["marked"] = kind_marked(name, b)
                if x["as"] == "game" and limited(persons()[who]):
                    x.update(play_left(who, print_of(d, f, b)))
            except OSError:
                pass
    return list_


def programs_for(who, d):
    """The small programs of a Mate as the page shows them; in a family also what each counts as, as with its pages."""
    out, name = [], address(d)
    for key, x in small_programs(name).items():
        s, short = SERVED.get(key), key.rpartition("/")[2]
        out.append({"name": short, "what": x["what"], "title": x.get("title") or short, "url": serve_url(key), "file": f"/{short}", "path": f"work/{x['folder']}/{x['file']}", "state": serve_state(key, x)})
        if who:
            out[-1]["as"] = kind_program(key, x)
            if persons()[who]["admin"]:
                out[-1]["marked"] = x.get("kind") or "other"
            if out[-1]["as"] == "game" and limited(persons()[who]) and s:
                out[-1].update(play_left(who, s.mark))
    return out


def program_view(name, d, given):
    """One small program for the person whose Mate it is: with its last output."""
    key = f"{name}/{given}"
    if key not in small_programs(name):
        raise No("not found", 404)
    return dict(next(x for x in programs_for("", d) if x["name"] == given), out=serve_said(key))


def program_change(name, given):
    """The person starts a small program, or stops it: (answer, http code)."""
    d, key = None if moving(name) else agent_dir(name), f"{name}/{given.get('name')}"
    if not d:
        return not_here(name)
    if key not in small_programs(name):
        return {"error": "not found"}, 404
    if given.get("do") not in ("start", "stop"):
        return {"error": "what"}, 400
    if not serve_set(key, given["do"] == "start", told=False):
        return {"error": "running"}, 503
    return {"ok": True, "program": program_view(name, d, given["name"])}, 200


def made(who):
    """All there is to open here, for this person: of each Mate whose pages it may open its small programs and its pages, the Mates that have none left out."""
    all_of = mate_folders() + [agent_dir(n) for n in (rooms() if who else ()) if n.endswith(GUEST + who)]
    return [x for d in all_of if d and (not who or may(who, "pages", address(d))) and (x := {"mate": address(d), "programs": programs_for(who, d), "pages": pages_for(who, d)}) and (x["programs"] or x["pages"])]


# A page that a Mate made runs scripts, and a Mate can be a child's: on the box's own address such a script could drive the box
# as whoever opens the page. So in a family it is shown in a sandbox, without an address of its own. The browser then keeps
# nothing for it (localStorage: STAND_IN holds it in the page's own address, behind "#~", so that it outlives a reload but not
# the closing of the page; `shortLived` tells the page so) and sends no cookie with what it asks
# for, not even its own pictures and its links to the Mate's other pages. So the address says who asks: /m/~<key>/<Mate>/...,
# a key for this device and the pages of this one Mate, given when the device opens /m/<Mate>/... with its cookie.

SANDBOX = "; sandbox allow-scripts allow-modals allow-popups"
STAND_IN = (b'<script>["localStorage","sessionStorage"].forEach(function(n,i){try{window[n]}catch(e){var m=Object.create(null),a="#~";'
            b'if(!i&&location.hash.slice(0,2)===a)try{var o=JSON.parse(decodeURIComponent(location.hash.slice(2)));for(var k in o)m[k]=String(o[k])}catch(e){}'
            b'function put(){if(!i&&(!location.hash||location.hash.slice(0,2)===a))try{var t=a+encodeURIComponent(JSON.stringify(m));if(t.length<60000){location.replace(t);if(parent!==window)parent.postMessage({den:"keep",hash:t},"*")}}catch(e){}}'
            b'Object.defineProperty(window,n,{value:{shortLived:true,getItem:function(k){return k in m?m[k]:null},setItem:function(k,v){m[k]=String(v);put()},'
            b'removeItem:function(k){delete m[k];put()},clear:function(){m=Object.create(null);put()}}})}})</script>')
DOCTYPE = re.compile(rb"\A(?:\xef\xbb\xbf)?\s*<!doctype[^>]*>", re.I)
PAGE_SECRET, OPENED = os.urandom(32), {}   # OPENED: key -> (the device, the Mate)


def page_key(device, name):
    key = hmac.new(PAGE_SECRET, f"{device} {name}".encode(), "sha256").hexdigest()[:32]
    OPENED[key] = device, name
    return key


# A small program is shown in that sandbox everywhere, also in a box with one person, and may send a form. It asks its own address and no other: its rules
# name it. The key stands for this device, this Mate and this one program, and for one person who lives alone also for the page's password: who has
# opened it with that need not give it with every line the program's page sends, which the browser does not do for a page without an address of its own.
# A key ends with the box's process. A page that is still open then is told so (401), and SERVE_AGAIN loads it anew.

PROGRAM_KEYS = {}       # key -> (the device, the Mate and the program, how the page was locked then)
SERVE_AGAIN = (b'<script>(function(f){if(f)window.fetch=function(){return f.apply(this,arguments).then(function(r){if(r.status===401&&r.headers.get("X-Den-Again")){'
               b'if(parent!==window)parent.postMessage({den:"again"},"*");else location.reload()}return r})}})(window.fetch)</script>')
SERVE_ON = ("accept", "accept-language", "content-type", "range", "if-match", "if-none-match", "if-modified-since", "if-unmodified-since", "if-range", "last-event-id", "user-agent")     # what of a request goes to the program
SERVE_BACK = ("content-type", "cache-control", "etag", "last-modified", "content-disposition", "accept-ranges", "content-range", "retry-after")     # and of its answer to the browser
SERVE_METHODS = ("GET", "HEAD", "POST", "PUT", "PATCH", "DELETE")


def lock_now():
    """A mark that changes with the page's password."""
    return hashlib.sha256(f"{PASSWORD} {settings().get('password_hash') or ''}".encode()).hexdigest()[:16]


def program_key(device, at):
    lock = lock_now()
    key = hmac.new(PAGE_SECRET, f"program {device} {at} {lock}".encode(), "sha256").hexdigest()[:32]
    PROGRAM_KEYS[key] = device, at, lock
    return key


def program_rules(hosts, at, ctype):
    """What the browser lets this answer do: load, ask and send at the program's own address, and nowhere else."""
    if ctype.startswith("application/pdf"):       # the browser's own viewer shows none in a sandbox
        return "frame-ancestors 'self'"
    own = " ".join(h + at for h in hosts)
    return f"default-src {own} 'unsafe-inline' data: blob:; connect-src {own}; form-action {own}; base-uri {own}; frame-ancestors 'self'" + SANDBOX + " allow-forms"


def named(parts):
    """The Mate a request's address names, and what stands behind it: /api/agents/<Mate>/<what>, /m/<Mate>/<path>, /s/<Mate>/<program>/<path>."""
    if parts[:1] in (["m"], ["s"]):
        first = unquote(parts[1]) if len(parts) > 1 else ""
        two = first.startswith(MARK) and "/" not in first and len(parts) > 2   # /m/@Tom/schule/...
        return (f"{first}/{unquote(parts[2])}" if two else first), 3 if two else 2
    return unquote("/".join(parts[2:-1])), parts[-1]


# ---------- http ----------

UNREADABLE = "The box cannot read its settings (the file settings.json). Until that file is repaired, the page stays closed."  # the page has this sentence in its languages
REFUSED = {  # for a browser that asks for the page while the settings cannot be read
    "en": "Denmates cannot read its settings (the file settings.json). Until that file is repaired, the page stays closed.",
    "de": "Denmates kann seine Einstellungen nicht lesen (die Datei settings.json). Bis die Datei repariert ist, bleibt die Seite zu.",
    "fr": "Denmates ne peut pas lire ses réglages (le fichier settings.json). Tant que ce fichier n'est pas réparé, la page reste fermée.",
    "es": "Denmates no puede leer sus ajustes (el archivo settings.json). Hasta que se repare ese archivo, la página sigue cerrada.",
    "it": "Denmates non riesce a leggere le sue impostazioni (il file settings.json). Finché il file non è riparato, la pagina resta chiusa.",
}
OWN_PAGE = {"Content-Security-Policy": "frame-ancestors 'none'", "X-Frame-Options": "DENY"}  # the box's page is in no frame


class H(BaseHTTPRequestHandler):
    server_version = "den/0.1"
    who = word = device = key = ""   # in a family: the person who asks, the word in the device's cookie and its fingerprint, the key in a page's address (_family)

    def log_message(self, fmt, *args):
        pass

    def _own(self, code, ctype, b, more=None):
        """An answer of the box itself: the page, a file of the page, an answer of the API."""
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        for k, v in {**OWN_PAGE, **(more or {})}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)

    def _refuse(self, code, why):
        self.close_connection = True  # what the request still carries is not read
        self._json({"error": why}, code)
        return False

    def _door(self, post=False):
        """Who may come in. A known name of the box (S1); settings that can be read (D2); for a request that
        changes something: JSON, the page's own header, and an origin that is the box itself; the password, if
        one is set. False when the request was answered here."""
        if not host_ok(self.headers.get("Host")):
            return self._refuse(403, "This is not an address the box answers to. It answers to localhost, 127.0.0.1, "
                                     "its Tailscale name, and the names in DEN_HOSTS.")
        try:
            all_of, locked = persons(), password_set()
        except Unreadable:
            return self._unreadable()
        if post:
            if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json":
                return self._refuse(415, "A request that changes something must be JSON.")
            if self.headers.get("X-Den") != "1":
                return self._refuse(403, "A request that changes something needs the header X-Den: 1.")
            origin = self.headers.get("Origin")
            if origin is not None:
                # the page's own origin is the host the request names. Behind Tailscale's serve that is the node's
                # name; should a proxy name itself as the host, the name it says it was asked under counts when
                # it is a name of the box.
                o, via = urlparse(origin).netloc.lower(), (self.headers.get("X-Forwarded-Host") or "").strip().lower()
                if o != (self.headers.get("Host") or "").strip().lower() and not (via and o == via and host_ok(via)):
                    return self._refuse(403, "A request that changes something must come from the box's own page.")
        if all_of:
            try:
                return self._family()
            except Unreadable:
                return self._unreadable()
        if not locked:
            return True
        h = self.headers.get("Authorization", "")
        if h.startswith("Basic "):
            try:
                if password_ok(base64.b64decode(h[6:]).decode().split(":", 1)[1]):
                    return True
            except Unreadable:
                return self._unreadable()
            except Exception:
                pass
        self.close_connection = True
        self._own(401, "text/plain; charset=utf-8", b"", {"WWW-Authenticate": 'Basic realm="den"'})
        return False

    def _family(self):
        """In a family: who asks, and may that person use this address (MAY)? The one place that answers it, for every request
        and before anything else is done. Where a request comes from says nothing: a run with internet can come back to the
        box from outside. False when the request was answered here."""
        parts = [p for p in urlparse(self.path).path.split("/") if p]
        found = re.search(rf"(?:^|;\s*){COOKIE}=([0-9a-f]{{64}})(?:;|$)", self.headers.get("Cookie") or "")
        if found:
            self.word, self.device = found[1], fingerprint(found[1])
        self.who = signed_in_as(self.device)
        if parts[:1] == ["m"] and len(parts) > 1 and parts[1].startswith("~"):   # a page's own address: read without the key from here on
            key = parts.pop(1)
            self.path = self.path.replace("/" + key, "", 1)
            device, mate = OPENED.get(key[1:]) or ("", "")
            if who := signed_in_as(device) if mate == named(parts)[0] else "":
                self.key, self.who = key, who
        asked = f"{self.command} /" + "/".join(parts)
        right = next((r for r, rows in MAY.items() if any(fnmatch.fnmatchcase(asked, row) for row in rows)), None)
        if right is None:
            return self._refuse(404, "not found")
        if len(self.headers.get("Content-Length") or "") > (4 if right == "all" else 7):
            return self._refuse(413, "large")   # ten thousand letters where nobody has to have signed in, else ten million
        if may(self.who, right, named(parts)[0] if right in ("mate", "read", "write", "anew", "pages") else ""):
            return True
        if not self.who:
            if parts[0] in ("m", "s"):   # somebody opens a link: the page asks who it is, and then goes there
                self.close_connection = True
                return self._redirect("/?then=" + quote(self.path)) or False
            return self._refuse(401, "signin")
        return self._refuse(403, "admin") if right == "admin" else self._refuse(404, "not found" if parts[0] in ("m", "s") else "no such agent")

    def _whose(self):
        """The folder of the person who asks, where it sees no more than its own; None for the admin and in a box with one person."""
        p = persons().get(self.who)
        return p["place"] if p and not p["admin"] else None

    def _meant(self, who):
        """Whose notes and shared things are asked for: each person's own; the admin can name another person."""
        if not who or who == self.who:
            return self.who
        if not persons()[self.who]["admin"]:
            raise No("admin", 403)
        one_of(persons(), who if isinstance(who, str) else "")
        return who

    def _signed(self, word):
        """The header that hands a device its word, and renews the cookie."""
        safe = "; Secure" if (self.headers.get("X-Forwarded-Proto") or "").lower() == "https" else ""
        return {"Set-Cookie": f"{COOKIE}={word}; Path=/; Max-Age={KEEPS}; HttpOnly; SameSite=Strict{safe}"}

    def _unreadable(self):
        """The settings file is there and cannot be read: nothing is served, in place of serving without a password."""
        self.close_connection = True
        if urlparse(self.path).path.startswith("/api/"):
            self._json({"error": UNREADABLE}, 503)
        else:
            self._own(503, "text/plain; charset=utf-8", ("\n\n".join(REFUSED.values()) + "\n").encode(), {"Cache-Control": "no-store"})
        return False

    def _json(self, obj, code=200, more=None):
        self._own(code, "application/json", json.dumps(obj).encode(), {"Cache-Control": "no-store", **(more or {})})

    def _page(self, b, ctype, own=False):
        """Something a Mate made: shown under the page rules, never kept by the browser without asking again. In a family also in
        a sandbox, but for the list of the pages, which the box itself writes (own) and which runs nothing."""
        rules = PAGE_RULES if not self.who else "default-src 'none'; style-src 'unsafe-inline'" if own else PAGE_RULES + SANDBOX
        if self.who and not own and ctype.startswith("text/html"):
            at = (DOCTYPE.match(b) or re.match(b"", b)).end()
            b = b[:at] + STAND_IN + b[at:]
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        if ctype.startswith(("text/html", "image/svg")):  # what can run a script; a PDF opens in the browser's own viewer
            self.send_header("Content-Security-Policy", rules)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(b)

    def _redirect(self, to):
        if self.key:
            to = f"/m/{self.key}{to[2:]}"
        self.send_response(302)
        self.send_header("Location", to)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if not n:
            return {}
        try:
            return json.loads(self.rfile.read(n))
        except Exception:
            return {}

    # What is asked at /s/ goes to a small program, whatever the method; every other address takes GET and POST only.

    def _other(self):
        if self.path.startswith("/s/"):
            return self._small()
        self.close_connection = True
        self.send_error(501, f"Unsupported method ({self.command!r})")

    do_HEAD = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = _other

    def _small_no(self, code, why, **more):
        """An answer of the box in the place of a program: that one's page, which has no address of its own, may read it."""
        self.close_connection = True      # what the request still carries is not read
        self._json({"error": why}, code, {"Access-Control-Allow-Origin": "null", "Access-Control-Expose-Headers": "X-Den-Again, Retry-After", **{k.replace("_", "-"): v for k, v in more.items()}})

    def _small(self):
        """A request for a small program that a Mate made: /s/<Mate>/<name>/... leads to its address with a key, /s/~<key>/<Mate>/<name>/..., and there
        what is asked goes to the program and what it says comes back, each with the lines that are named above and no others."""
        if not host_ok(self.headers.get("Host")):
            return self._refuse(403, "This is not an address the box answers to.")
        raw, _, query = self.path.partition("?")
        way, key = raw.split("/")[2:], ""
        if way[0].startswith("~"):
            key = way.pop(0)[1:]
        dest = self.headers.get("Sec-Fetch-Dest")
        opens = dest in ("document", "iframe", "frame") if dest else "text/html" in (self.headers.get("Accept") or "")     # somebody opens it, and no script of its page asks
        if self.command == "OPTIONS":     # a browser asks first whether a page without an address may ask
            self.send_response(204)
            for k, v in (("Origin", "null"), ("Methods", ", ".join(SERVE_METHODS)), ("Headers", ", ".join(SERVE_ON)), ("Expose-Headers", "X-Den-Again, Retry-After")):
                self.send_header(f"Access-Control-Allow-{k}" if "-" not in k else f"Access-Control-{k}", v)
            self.send_header("Access-Control-Max-Age", "600")
            return self.end_headers()
        try:
            mate, n = named(["s", *way]) if way and way[0] else ("", 1)
            at, rest = f"{mate}/{unquote(way[n - 1]) if len(way) >= n else ''}", way[n:]
            device, own, lock = PROGRAM_KEYS.get(key) or ("", "", "")
            all_of = persons()
            who = "" if own != at or not own else signed_in_as(device) if all_of else "" if device or lock != lock_now() else ONE
            if key and not who and not (opens and self.command == "GET"):
                if not SETTLED.is_set():      # the box has just begun: loaded anew now, the page would find that its program does not run yet. It says nothing of any one program
                    return self._small_no(503, "stopped", Retry_After="1")
                return self._small_no(401, "key", X_Den_Again="1")
            if not who:           # without a key: whoever may come in gets one
                if self.command != "GET":
                    return self._small_no(401, "key")
                self.path = "/s/" + "/".join(way) + ("?" + query if query else "")
                if not self._door():
                    return
                who = self.who or ONE
            elif all_of and not may(who, "pages", mate):
                return self._small_no(404, "not found")
            x, s, p = small_programs(mate).get(at), SERVED.get(at), all_of.get(who) or ALONE_RECORD
            if not x or not agent_dir(mate):
                return self._small_no(404, "not found")
            if opens and all_of and watched(p, kind_program(at, x)) and not (own and plays(device, mate, "/" + at.rpartition("/")[2]) and (dest or "iframe") == "iframe"):
                return self._redirect("/?play=" + quote(serve_url(at), safe=""))    # it is opened inside the box's page, which counts (play_open)
            if not s or not s.ready or not s.runs():
                return self._redirect("/?view=gemacht") if opens and dest in (None, "document") else self._small_no(503, "stopped", Retry_After="5")
            if not own or own != at or len(way) == n:      # the last: so that the page's own links start in its folder
                return self._redirect(f"/s/~{key if own == at else program_key(self.device, at)}/{quote(at)}/" + quote("/".join(rest), safe=string.punctuation) + ("?" + quote(query, safe=string.punctuation) if query else ""))
            size = self.headers.get("Content-Length") or "0"
            if self.headers.get("Transfer-Encoding") or not re.fullmatch(r"[0-9]{1,18}", size):
                return self._small_no(411, "length")
            if int(size) > SERVE_IN:
                return self._small_no(413, "large")
            if not s.places.acquire(blocking=False):
                return self._small_no(503, "busy", Retry_After="1")
            try:
                self.connection.settimeout(SERVE_SILENT)
                body = self.rfile.read(int(size))
                if len(body) < int(size):
                    self.close_connection = True
                    return
                self._hand_on(s, x["port"], at, key, "/" + quote("/".join(rest), safe=string.punctuation) + ("?" + quote(query, safe=string.punctuation) if query else ""), body, serve_who(who, p))
            finally:
                s.places.release()
        except Unreadable:
            self._unreadable()
        except (OSError, http.client.HTTPException):     # whoever asked has gone
            self.close_connection = True

    def _hand_on(self, s, port, at, key, path, body, who):
        """Ask the program, and hand its answer on while it comes."""
        self.close_connection = True
        try:
            c, r = serve_ask(s, port, self.command, path, {**{k: v for k in SERVE_ON if (v := self.headers.get(k))}, **who, **({"Content-Length": str(len(body))} if body or self.command in ("POST", "PUT", "PATCH") else {})}, body)
        except (OSError, http.client.HTTPException, UnicodeError):
            return self._small_no(503, "silent", Retry_After="5")
        with contextlib.closing(c):
            ctype, size, own = r.headers.get("Content-Type") or "", r.headers.get("Content-Length") or "", f"/s/~{key}/{quote(at)}/"
            if not 200 <= r.status < 600:
                return self._small_no(502, "answer")
            bare = self.command == "HEAD" or r.status in (204, 304)
            lay = STAND_IN + SERVE_AGAIN if ctype.lower().startswith("text/html") and r.status != 206 else b""
            first = b"" if bare else r.read1(65536)
            while lay and not bare and len(first) < 1024 and (more := r.read1(65536)):      # the line that says what kind of page it is stands in there
                first += more
            if lay and not bare:
                end = (DOCTYPE.match(first) or re.match(b"", first)).end()
                first = first[:end] + lay + first[end:]
            self.send_response(r.status)
            for k in SERVE_BACK:
                if v := r.headers.get(k):
                    self.send_header(k, re.sub(r"[\r\n]+", " ", v))
            if size.isdigit() and not (bare and lay):
                self.send_header("Content-Length", str(int(size) + (len(lay) if not bare else 0)))
            if (to := r.headers.get("Location")) and (to := serve_inside(to, path, port, serve_url(at))) is not None:
                self.send_header("Location", own + to)
            hosts = {h for h in ((self.headers.get(k) or "").strip().lower() for k in ("Host", "X-Forwarded-Host")) if re.fullmatch(r"[a-z0-9.-]+(:\d+)?", h) and host_ok(h)}
            for k, v in {"Content-Security-Policy": program_rules(sorted(hosts), own, ctype.lower()), "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Access-Control-Allow-Origin": "null",
                         "Access-Control-Expose-Headers": "X-Den-Again, Retry-After, ETag, Content-Range, Content-Disposition", **({} if r.headers.get("Cache-Control") else {"Cache-Control": "no-cache"})}.items():
                self.send_header(k, v)
            self.end_headers()
            out = 0
            while first and out < SERVE_OUT:
                self.wfile.write(first)
                out += len(first)
                first = r.read1(65536)

    def do_GET(self):
        if self.path.startswith("/s/"):
            return self._small()
        if not self._door():
            return
        u = urlparse(self.path)
        q = parse_qs(u.query)
        parts = [p for p in u.path.split("/") if p]
        try:
            if u.path in ("/", "/index.html"):
                self._own(200, "text/html; charset=utf-8", (APP / "server" / "static" / "index.html").read_bytes(), self._signed(self.word) if self.who else None)
            elif u.path.startswith("/design/"):
                # design directions for the owner to look at (mockups, not part of the product)
                base = (APP / "design").resolve()
                f = (base / (u.path[len("/design/"):] or "index.html")).resolve()
                if base not in f.parents or not f.is_file():
                    return self._json({"error": "not found"}, 404)
                ctype = {".html": "text/html; charset=utf-8", ".png": "image/png", ".svg": "image/svg+xml",
                         ".css": "text/css", ".js": "text/javascript", ".md": "text/plain; charset=utf-8"}.get(f.suffix, "application/octet-stream")
                self._own(200, ctype, f.read_bytes())
            elif u.path.startswith("/fonts/"):
                # the page's typefaces: only a font file that stands in this one folder, found by its name in the
                # folder's listing. A changed file gets a new name, so a browser may keep each one for a year.
                base = APP / "server" / "static" / "fonts"
                name = u.path.rsplit("/", 1)[-1]
                if not name.endswith(".woff2") or not base.is_dir() or name not in os.listdir(base) or not (base / name).is_file():
                    return self._json({"error": "not found"}, 404)
                self._own(200, "font/woff2", (base / name).read_bytes(), {"Cache-Control": "max-age=31536000, immutable"})
            elif u.path in ("/icon.svg", "/favicon.ico"):
                self._own(200, "image/svg+xml", (APP / "server" / "static" / "icon.svg").read_bytes())
            elif parts and parts[0] == "m":
                name, n = named(parts)
                d = agent_dir(name)
                if not d:
                    return self._json({"error": "not found"}, 404)
                rel = unquote("/".join(u.path.split("/")[n + 1:]))
                if not rel.strip("/"):
                    if not u.path.endswith("/"):
                        return self._redirect(u.path + "/")
                    return self._page(pages_index(d), "text/html; charset=utf-8", own=True)
                f = mate_file(d, rel)
                if f is not None and f.is_dir():
                    if not u.path.endswith("/"):
                        return self._redirect(u.path + "/")   # so that the page's own links start in its folder
                    f = f / "index.html"
                if f is None or not f.is_file():
                    return self._json({"error": "not found"}, 404)
                b = f.read_bytes()
                if self.who and is_page(f) and watched(persons()[self.who], kind_of(name, rel := f.relative_to((d / "work").resolve()).as_posix(), b)) and not \
                        (self.key and plays(OPENED[self.key[1:]][0], name, rel) and self.headers.get("Sec-Fetch-Dest", "iframe") == "iframe"):
                    self.key = ""   # it is opened inside the box's page, which counts (play_open)
                    return self._redirect("/?play=" + quote(f"/m/{quote(name)}/{quote(rel)}", safe=""))
                if self.who and not self.key:
                    self.key = "~" + page_key(self.device, name)
                    return self._redirect(u.path + ("?" + u.query if u.query else ""))
                self._page(b, PAGE_TYPES.get(f.suffix.lower(), "application/octet-stream"))
            elif u.path == "/api/play" and self.who:
                self._json(play_open(self.who, self.device, q.get("page", [""])[0]))
            elif u.path == "/api/who" and persons():   # the names at the doors, for somebody who has not signed in
                self._json({"persons": [{"who": w, "name": p["name"], "kind": p["kind"]} for w, p in persons().items() if p["kind"] != "family"]})
            elif u.path == "/api/family" and self.who:
                self._json(family_view())
            elif u.path == "/api/state" and self._whose():
                self._json(state_of(self.who))
            elif u.path == "/api/state":
                keys = read_keys()
                hs = {h: {"title": v["title"], "help": v["help"], "installed": installed(h),
                          "signed_in": signed_in(h), "test": TESTS.get(h),
                          "login_running": bool(TERMS.get(h) and TERMS[h].alive)}
                      for h, v in HARNESSES.items()}
                st = {k: v for k, v in settings().items() if not k.startswith("password_")}
                st["password"] = password_set()
                if self.who:
                    st.update(own_settings(self.who, st))
                mates = agents()
                self._json({"harnesses": hs, "agents": mates, "settings": st, "version": box_version(),
                            # the Mates the person retired (they rest in the archive, are no Mates of the list above and
                            # count for nothing), where the archive lies in the person's folder, and the one Mate that
                            # is never retired or deleted
                            "retired": [dict(x, earlier=len(earlier(x["name"]))) for x in retired()] if self.who else retired(), "archive": [AWAY.ARCHIVE], "keeper": AWAY.KEEPER,
                            "know": {"count": len(KNOW.entries(BEASTS)), "stamp": KNOW.stamp(BEASTS)},  # what all Mates know about the person: how much, and a mark that changes with the file
                            # the skills every Mate has from the start (the one list: the page's mark and the help use
                            # it), where the folder lies in which the Mates' shared skills and fields are, and a mark
                            # that changes when something is shared or taken back
                            "skills": {"box": SKILLS.box(APP), "shared": [SKILLS.FOLDER], "stamp": shared_stamp(self.who) if self.who else SKILLS.stamp(BEASTS)},
                            # what the Mates write to each other: a mark that changes with their messages, and those
                            # on their way right now, for the picture
                            "grapevine": grapevine_now(),
                            # web search for Mates on OpenCode: the setting, and why OpenCode's file could not be set to it
                            "websearch": {"on": bool(st.get("opencode_websearch")), "problem": OC_SEARCH["problem"]},
                            # the services whose runs cost money, for a Mate with a model of its own by that model
                            "costs": dict(costs(), counted=[h for h in HARNESSES if costs_money(h) or any(a["paid"] and a["harness"] == h for a in mates)]),
                            "network": ts_status(),
                            "keys": {k: k in keys for k in KEY_NAMES}, "install": install_status(),
                            "update": UPDATE, "box": box_view(),
                            # one person: why its Mates' runs are not kept apart from the sign-ins and keys (part); "" where they are, and in a family
                            "apart": "" if self.who else APART["why"],
                            "models": {
                                "claude": {"list": [m["value"] for m in claude_models(False)],
                                           "names": {m["value"]: m["name"] for m in claude_models(False)},
                                           "chosen": settings().get("claude_model") or "",
                                           "auto": seen_models().get("claude") or "", "fixed": bool(os.environ.get("DEN_CLAUDE_MODEL"))},
                                "vibe": {"list": vibe_models(), "chosen": settings().get("vibe_model") or "",
                                         "auto": seen_models().get("vibe") or "", "fixed": bool(os.environ.get("DEN_VIBE_MODEL"))},
                                **{h: {"list": [m["value"] for m in service_models(h) if not too_small(h, m["value"])], "names": {m["value"]: m["name"] for m in service_models(h)},
                                       "chosen": settings().get(h + "_model") or "", "auto": seen_models().get(h) or _LISTS[h]["auto"],
                                       "fixed": bool(os.environ.get(f"DEN_{h.upper()}_MODEL"))} for h in _LISTS}},
                            "free": {"wait_until": (lambda w: datetime.datetime.fromtimestamp(w, datetime.timezone.utc).isoformat(timespec="seconds") if w else None)(free_wait_until()),
                                     "blocked": sorted(free_blocked())},
                            "min_window": MIN_WINDOW,
                            "opencode": {"models": [m for m in opencode_models(False) if not too_small("opencode", m)
                                                    or m == settings().get("opencode_model")],
                                         "small": sum(1 for m in opencode_models(False) if too_small("opencode", m)),
                                         "chosen": settings().get("opencode_model") or "",
                                         "chosen_small": too_small("opencode", settings().get("opencode_model") or ""),
                                         "data": {m: free_data(m) for m in opencode_models(False) if free_data(m)},
                                         "before": [x for x in opencode_signed(False) if x["service"] != "opencode"],   # connected in an earlier version (opencode_signed)
                                         "auto": opencode_model(False), "preferred": opencode_model(False) in FREE_PREF,
                                         "fixed": bool(os.environ.get("DEN_OPENCODE_MODEL"))},
                            **({"me": me(self.who), "reads": [], "persons": signs(self.who), "others": [], "wishes": wishes(self.who), "asked": asked_of(self.who),
                                "know": know_now(self.who)} if self.who else {})})
            elif u.path == "/api/made":        # every page and small program there is to open
                self._json({"made": made(self.who)})
            elif u.path == "/api/report":
                self._json({"text": report()})
            elif u.path == "/api/know":
                self._json(know_levels(self.who, self._meant(q.get("who", [""])[0])) if self.who else know_view())
            elif u.path == "/api/shared":
                self._json(shared_view(self.who, self.who and self._meant(q.get("who", [""])[0])))
            elif u.path == "/api/grapevine":   # what the Mates write to each other
                few = q.get("n", [""])[0]
                self._json(grapevine(int(few) if re.fullmatch(r"\d{1,4}", few) else None, self._whose()))
            elif len(parts) == 3 and parts[:2] == ["api", "login"]:
                t = TERMS.get(parts[2])
                view = t.view() if t else {"alive": False, "screen": "", "urls": []}
                if t and not view["alive"] and not t.told:   # it has just ended, perhaps with somebody signed in
                    t.told = True
                    lists_anew()
                self._json(view)
            elif len(parts) >= 4 and parts[:2] == ["api", "agents"]:
                name, what = unquote("/".join(parts[2:-1])), parts[-1]
                d = agent_dir(name)
                if not d and GUEST in name and what in ("talk", "pages") and agent_dir(the_mate(name)):     # nothing was written there yet
                    return self._json({"pages": [], "programs": []} if what == "pages" else {"talk": [], "sent": [], "open": [], "mate": {k: v for k, v in guest_view(*name.split(GUEST)).items() if k in ("state", "hold", "busy", "open", "now", "question", "routines", "until", "eyes")}, "anew": False})
                if not d:
                    return self._json(*not_here(name))   # also says when the person retired or deleted that Mate
                if what == "talk":
                    items = talk(d, who=self.who)
                    self._json({"talk": items, "sent": asked_others(d, items), "open": open_messages(d), "mate": mate_now(d), "anew": address(d) in kept(ANEW),
                                **({"earlier": old} if self.who and not self._whose() and (old := earlier(name)) else {})})
                elif what == "earlier" and self.who:   # what stood in a child's window before the child emptied it: the admin's
                    id_, file = (q.get(k, [""])[0] for k in ("id", "picture"))
                    if file:
                        data, ctype = earlier_picture(name, id_, file)
                        if data:   # kept by no browser: a child may be the next to sign in on this device
                            return self._own(200, ctype, data, {"Content-Security-Policy": PICTURE_RULES, "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})
                    found = None if file else earlier_one(name, id_)
                    self._json(*((found, 200) if found else ({"error": "not found"}, 404)))
                elif what == "picture":   # one that came with a message, or that an answer names
                    data, ctype = picture(d, q.get("path", [""])[0])
                    if not data:
                        return self._json({"error": "not found"}, 404)
                    self._own(200, ctype, data, {"Content-Security-Policy": PICTURE_RULES, "X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=86400"})
                elif what == "files":
                    self._json(files(d, q.get("path", [""])[0]))
                elif what == "pages":
                    self._json({"pages": pages_for(self.who, d), "programs": programs_for(self.who, d)})
                elif what == "program":   # one of its small programs, with its last output
                    self._json(program_view(name, d, q.get("name", [""])[0]))
                elif what == "skills":
                    self._json(dict(skills_view(d), routines=ROUTINE.view(d)))   # what it can do and knows: read from its files at this look
                elif what == "routines":
                    self._json({"routines": ROUTINE.view(d)})
                else:
                    self._json({"error": "?"}, 404)
            else:
                self._json({"error": "not found"}, 404)
        except No as e:
            self._json(e.said, e.status)
        except Unreadable:
            self._unreadable()
        except Exception as e:
            log_exc("GET " + u.path[:60])
            self._json({"error": str(e)}, 500)

    def do_POST(self):
        if self.path.startswith("/s/"):
            return self._small()
        if not self._door(post=True):
            return
        parts = [p for p in urlparse(self.path).path.split("/") if p]
        body = self._body()
        given = body if isinstance(body, dict) else {}
        try:
            if parts == ["api", "family", "add"]:   # the first one makes a family of the box: then who asked is its admin, and signed in
                who, left = add_person(given, self.who)
                self._json({"ok": True, "who": who, "left": left}, 200, None if self.who else self._signed(remember("p1", "", persons()["p1"]["pin"])))
            elif parts == ["api", "family", "wish"] and self.who:
                answer_wish(given)
                self._json({"ok": True})
            elif len(parts) == 4 and parts[:2] == ["api", "family"] and parts[3] in ("change", "pin", "remove", "more") and self.who:
                {"change": change_person, "more": play_more, "pin": lambda who, given: set_pin(who, given.get("pin")), "remove": lambda who, given: take_out(who)}[parts[3]](parts[2], given)
                more = self._signed(remember(self.who, self.device, persons()[self.who]["pin"])) if parts[2:] == [self.who, "pin"] else None   # its own new PIN: this device goes on
                self._json({"ok": True, **family_view()}, 200, more)
            elif parts == ["api", "signin"] and persons():
                self._json({"ok": True}, 200, self._signed(sign_in(given.get("who"), given.get("pin"), self.device)))
            elif parts == ["api", "signout"] and persons():
                sign_out(self.device)
                self._json({"ok": True})
            elif parts == ["api", "asked"] and self.who:
                answer_asked(self.who, given)
                self._json({"ok": True})
            elif parts == ["api", "play"] and self.who:
                self._json(play_on(self.who, self.device, given.get("page"), given.get("secs")))
            elif parts == ["api", "me"] and self.who:
                set_own(self.who, given)
                self._json({"ok": True})
            elif len(parts) >= 3 and parts[:2] == ["api", "login"] and parts[2] == "tailscale" and \
                    (len(parts) == 3 or parts[3] == "start"):
                name = re.sub(r"[^a-z0-9-]", "", (body.get("hostname") or "den").lower())[:30] or "den"
                if not ts_daemon():
                    return self._json({"error": "Tailscale is not in this box."}, 400)
                if TERMS.get("tailscale"):
                    TERMS["tailscale"].stop()
                TERMS["tailscale"] = Term("tailscale", ["tailscale", "--socket", str(TS_SOCK), "up", f"--hostname={name}",
                                                        "--accept-routes=false", "--accept-dns=false"])
                threading.Thread(target=ts_serve, daemon=True).start()
                self._json({"ok": True})
            elif parts == ["api", "network", "tailscale", "https"]:
                if ts_status().get("state") != "on":
                    return self._json({"error": "Connect Tailscale first."}, 400)
                if not TERMS.get("tailscale-https"):
                    threading.Thread(target=ts_serve, args=(True,), daemon=True).start()
                self._json({"ok": True})
            elif parts == ["api", "network", "tailscale", "off"]:
                if TERMS.get("tailscale"):
                    TERMS["tailscale"].stop()
                ts_off()
                self._json({"ok": True})
            elif parts == ["api", "password"]:
                set_password(str(body.get("password") or ""))
                self._json({"ok": True})
            elif len(parts) >= 3 and parts[:2] == ["api", "login"] and parts[2] in (*HARNESSES, "tailscale"):
                h = parts[2]
                action = parts[3] if len(parts) > 3 else "start"
                if action == "start":
                    if TERMS.get(h):
                        TERMS[h].stop()
                    argv = HARNESSES[h]["login"]
                    if h == "claude" and body.get("mode") == "token":
                        argv = ["claude", "setup-token"]
                    TERMS[h] = Term(h, argv)
                    self._json({"ok": True})
                elif action == "input":
                    t = TERMS.get(h)
                    if t and body.get("key"):
                        t.key(body["key"])
                    elif t:
                        t.write(body.get("text", ""))
                    self._json({"ok": bool(t)})
                elif action == "stop":
                    if TERMS.get(h):
                        TERMS[h].stop()
                    lists_anew()
                    self._json({"ok": True})
                elif action == "part" and h == "opencode":   # take away what was connected through OpenCode before
                    self._json({"ok": opencode_part(str(body.get("id") or ""))})
            elif parts == ["api", "keys"]:
                write_keys(body)
                lists_anew()
                self._json({"ok": True})
            elif parts == ["api", "update"]:
                threading.Thread(target=run_update, args=(True,), daemon=True).start()
                self._json({"ok": True})
            elif parts == ["api", "box", "look"]:
                look_for_box()
                self._json({"ok": not BOX["problem"], "box": box_view()})
            elif parts == ["api", "box", "renew"]:
                self._json(*renew_box(given))
            elif parts == ["api", "know"]:
                self._json(*(know_give(given, self.who, self._meant(given.get("who"))) if self.who else know_change(body)))
            elif parts == ["api", "shared"]:
                self._json(*shared_change(body, self.who, self.who and self._meant(given.get("who"))))   # the person takes a shared skill or field back
            elif parts == ["api", "settings"]:
                self._json({k: v for k, v in save_settings(body).items() if not k.startswith("password_")})
            elif len(parts) == 3 and parts[:2] == ["api", "test"] and parts[2] in HARNESSES:
                start_test(parts[2])
                self._json({"ok": True})
            elif len(parts) >= 4 and parts[:2] == ["api", "agents"] and parts[-1] == "delete" and self.who and (p := persons()[self.who])["kind"] == "child" and not p["admin"]:
                self._json({"error": "admin"}, 403)   # its conversations would go with the Mate, and the admin could not read them any more (anew)
            elif len(parts) >= 4 and parts[:2] == ["api", "agents"] and parts[-1] in ("retire", "restore", "delete"):
                self._json(*mate_away(parts[-1], unquote("/".join(parts[2:-1])), body))   # the Mate goes into the archive, comes back, or is deleted for good
            elif len(parts) >= 4 and parts[:2] == ["api", "agents"] and parts[-1] == "anew":
                self._json(*anew(unquote("/".join(parts[2:-1])), body, self.who))   # the window is emptied, and the Mate begins anew
            elif len(parts) >= 4 and parts[:2] == ["api", "agents"] and parts[-1] == "kind" and self.who:
                set_kind(unquote("/".join(parts[2:-1])), given)   # what a page or a small program counts as: a game, learning or something else
                d = agent_dir(unquote("/".join(parts[2:-1])))
                self._json({"ok": True, "pages": pages_for(self.who, d), "programs": programs_for(self.who, d)})
            elif len(parts) >= 4 and parts[:2] == ["api", "agents"] and parts[-1] == "program":
                self._json(*program_change(unquote("/".join(parts[2:-1])), given))   # the person starts or stops a small program
            elif len(parts) >= 4 and parts[:2] == ["api", "agents"] and parts[-1] == "give" and self.who:
                self._json(*give(unquote("/".join(parts[2:-1])), self.who))   # one of the admin's own becomes the whole family's
            elif len(parts) >= 4 and parts[:2] == ["api", "agents"] and parts[-1] == "halt":
                self._json(*halt(unquote("/".join(parts[2:-1]))))   # ends the run that is going; "stop" below is the pause
            elif len(parts) >= 4 and parts[:2] == ["api", "agents"]:
                self._json(*mate_change(unquote("/".join(parts[2:-1])), parts[-1], body, self.who))   # a message to the Mate, its program, its model, start and pause
            else:
                self._json({"error": "not found"}, 404)
        except No as e:
            self._json(e.said, e.status)
        except NotKept as e:
            log("a family:", e)
            self._json({"error": "keeper"}, 500)
        except Unreadable:
            self._unreadable()
        except Exception as e:
            log_exc("POST " + "/".join(parts)[:60])
            self._json({"error": str(e)}, 500)


# The page's door in a family. A run of a person's Mate reaches the box itself, also without the internet: it needs that
# for the gate and for its own programs. So it reaches the page, by every address the box has, and the page is not for it:
# a connection that begins in the box is taken only when den or root holds its other end, as Tailscale's program does.
# Where it begins its address tells: outside the box nobody has one of the box's.

def caller(peer, here):
    """The user of the box that holds the other end of this connection, from the system's own list; None when nobody does
    (any more): of an end that is closed the list says user 0 and file 0."""
    hexed = lambda a: "%08X:%04X" % (struct.unpack("=I", socket.inet_aton(a[0]))[0], a[1])
    for table, before in (("tcp", ""), ("tcp6", "0000000000000000FFFF0000")):   # the second: a program may say 127.0.0.1 in the way of IPv6
        with open(f"/proc/net/{table}") as f:
            row = re.search(f" {before}{hexed(peer)} {before}{hexed(here)} .*", f.read())
        if row:
            user, _, inode = row.group().split()[6:9]
            return int(user) if int(inode) else None
    return None


class Page(ThreadingHTTPServer):
    request_queue_size = 128   # a run that knocks without end does not crowd the others out

    def verify_request(self, request, peer):
        """Asked for each connection the moment it is taken; what cannot be told is refused. The list is read first and then
        that this end still sees the other one open: so the end in the list is this connection's, and not that of a later
        one with the same numbers."""
        try:
            if not family() and not apart():
                return True
            with socket.socket() as probe:
                try:
                    probe.bind((peer[0], 0))
                except OSError as e:
                    if e.errno == errno.EADDRNOTAVAIL:   # no address of the box
                        return True
            return caller(peer, request.getsockname()) in (0, os.getuid()) \
                and request.getsockopt(socket.IPPROTO_TCP, socket.TCP_INFO, 1)[0] == 1     # 1: open on both sides
        except Exception:
            return False


def ts_boot():
    """At the box's start: a box that was in a tailnet goes back into it. tailscaled keeps its sign-in and what
    it serves in its state folder; if it serves nothing (the box stopped before that was set up), set it up."""
    if not (TS_DIR / "state").exists() or not shutil.which("tailscaled") or not ts_daemon():
        return
    for _ in range(60):
        if ts_status().get("state") == "on":
            break
        time.sleep(2)
    else:
        return
    try:
        serving = bool(json.loads(ts("serve", "status", "--json").stdout or "{}").get("TCP"))
    except Exception:
        serving = False
    TS["serving"] = serving
    log("tailscale back in the tailnet; serving:", serving)
    if not serving:
        ts_serve()


def main():
    CONF.mkdir(parents=True, exist_ok=True)
    BEASTS.mkdir(parents=True, exist_ok=True)
    try:
        for _ in range(100 if FAMILY.exists() else 0):   # the keeper starts beside this program (image/entrypoint.sh)
            if os.path.exists(KEEPER):
                break
            time.sleep(0.1)
        settle()   # a step to a family that was cut off
        part()
    except Exception:
        log_exc("family")
    try:
        for rest in [x for top in tops() for x in AWAY.sweep(top)]:   # what a deletion left behind that was cut off, or could not remove
            log("left from a deleted Mate, not removed:", rest)
    except Unreadable as e:
        log("the persons cannot be read:", e)
    try:
        opencode_search(settings().get("opencode_websearch"))   # OpenCode's settings file says what the setting says, before any run
    except Unreadable:
        pass
    threading.Thread(target=ts_boot, daemon=True).start()
    threading.Thread(target=loop_thread, daemon=True).start()
    threading.Thread(target=serve_thread, daemon=True).start()
    threading.Thread(target=update_thread, daemon=True).start()
    log(f"den: http://{BIND}:{PORT}/  beasts={BEASTS}")
    Page((BIND, PORT), H).serve_forever()


if __name__ == "__main__":
    main()
