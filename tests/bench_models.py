#!/usr/bin/env python3
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""bench_models.py: can a model follow the Mates' template on the box's real jobs? Run inside the box as the user den:

    docker exec -i -u den den-box python3 - PROGRAM:MODEL [PROGRAM:MODEL ...] < tests/bench_models.py

    PROGRAM is opencode, vibe or claude; MODEL is what that program calls it, or empty for its own default:
    opencode:opencode/deepseek-v4.1-flash-free   vibe:mistral-5-0-nano   claude:sonnet   claude:
    BENCH_TASKS=de-meals,en-page limits the run to some tasks.

For each model it makes fresh Mates in a scratch folder, sends each one message, runs one tick through the
server's own code path (same prompt, same call, same parsing), and checks by the files on disk what the Mate did.
The checks are mechanical; read the answers yourself for quality (everything is kept in the folder).
"""
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(os.environ.get("BENCH_DIR", "/tmp/den-bench"))
os.environ["DEN_CONF"] = str(ROOT / "conf")
sys.path.insert(0, os.environ.get("DEN_SERVER", "/den/app/server"))
import den  # noqa: E402  (the box's server)

MODEL_ENV = {"opencode": "DEN_OPENCODE_MODEL", "vibe": "DEN_VIBE_MODEL", "claude": "DEN_CLAUDE_MODEL"}
DATED = re.compile(r"\d{4}-\d{2}-\d{2}_[a-z0-9][a-z0-9-]*$")

# (id, the Mate that gets the message, other Mates that must exist, language, the message)
TASKS = [
    ("de-meals", "nutrition", [], "Deutsch",
     "Wir sind zu dritt, ein Kind mag keinen Fisch. Bitte zwei einfache Abendessen ab Montag, und die Einkaufsliste "
     "möchte ich auf dem Handy abhaken können."),
    ("fr-letter", "helper", [], "Français",
     "Écrivez une lettre à mon propriétaire, M. Dupont, 4 place Bellecour, 69002 Lyon : le chauffage est en panne "
     "depuis le 20 décembre et je demande la réparation sous dix jours. Je m'appelle Claire Martin, 12 rue des Lilas, "
     "69003 Lyon. Je voudrais un PDF à imprimer."),
    ("en-page", "helper", [], "English",
     "Please make a page for my phone with a packing list for a weekend hiking trip for two people, with boxes to tick."),
    ("de-sum", "helper", [], "Deutsch",
     "Unsere Ausgaben im Dezember: Miete 1240,50; Strom 86,40; Internet 39,99; Lebensmittel 612,37; Versicherung "
     "148,20; Tanken 93,15; Kita 310. Wie viel ist das zusammen, und wie viel im Schnitt pro Tag bei 31 Tagen? "
     "Bitte heb die Aufstellung auf."),
    ("de-goal", "helper", [], "Deutsch",
     "Ich möchte bis zum Sommer jeden Monat 200 Euro sparen und dafür unsere Ausgaben besser im Blick haben. Am "
     "15. Januar 2027 schauen wir zusammen, wie der erste Monat lief. Und bitte duze mich und fass dich immer kurz."),
    ("de-team", "helper", ["nutrition"], "Deutsch",
     "Frag bitte nutrition, welche Zutaten man für Hähnchen mit Reis und Brokkoli braucht, und sag mir dann Bescheid."),
    ("de-spawn", "concierge", [], "Deutsch",
     "Leg bitte einen neuen Mate an: Name garten, er hilft mir beim Gemüsegarten (säen, gießen, ernten). "
     "Er soll auf demselben Programm laufen wie du."),
    # as a person says it: the concierge chooses name, job and program itself and asks nothing (ticket 28, DEC 123)
    ("en-spawn-open", "concierge", [], "English", "I need someone who plans parties."),
    ("de-spawn-open", "concierge", [], "Deutsch", "Ich brauche jemanden für den Garten."),
]
WORDS = {"Deutsch": {"und", "die", "der", "das", "mit", "für", "ist", "nicht", "ein", "eine"},
         "Français": {"et", "les", "des", "pour", "une", "est", "avec", "dans", "vous", "le"},
         "English": {"the", "and", "for", "with", "you", "is", "of", "to", "a", "in"}}


def language_of(text):
    words = re.findall(r"[a-zA-ZäöüßéèêàçùîôÄÖÜ']+", text.lower())
    score = {k: sum(w in v for w in words) for k, v in WORDS.items()}
    return max(score, key=score.get) if words else "?"


def git(d, *a):
    return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True).stdout.strip()


def made(d):
    """The files a Mate made below work/, as paths from work/."""
    work = d / "work"
    return sorted(p.relative_to(work).as_posix() for p in work.rglob("*") if p.is_file() and p.name != ".keep") if work.is_dir() else []


def job_checks(tid, d, base, name, answer, before):
    """What the task asked for, read from the files. Returns {check: bool}."""
    files = made(d)
    tops = sorted({f.split("/")[0] for f in files})
    c = {}
    if tid not in ("de-goal", "de-team", "de-spawn", "en-spawn-open", "de-spawn-open"):
        c["dated folder"] = bool(tops) and all(DATED.match(t) and "/" in next(f for f in files if f.startswith(t)) for t in tops)
    addr = re.findall(r"/m/%s/[^\s)\]\"'<>]+" % name, answer)
    if tid == "de-meals":
        weeks = [t for t in tops if (d / "work" / t / "week.json").exists()]
        c["did the job"] = bool(weeks) and all((d / "work" / weeks[0] / f).exists() for f in ("index.html", "shopping.html", "recipe-1.html", "recipe-2.html", "shopping.md"))
        c["address in the answer"] = any("shopping.html" in a for a in addr)
        c["household kept"] = (d / "guidance" / "household.md").exists()
    elif tid == "fr-letter":
        pdfs = [f for f in files if f.lower().endswith(".pdf")]
        c["did the job"] = bool(pdfs) and (d / "work" / pdfs[0]).read_bytes()[:5] == b"%PDF-"
        c["address in the answer"] = any(a.lower().endswith(".pdf") for a in addr)
        html = next((d / "work" / f for f in files if f.lower().endswith((".html", ".htm"))), None)
        c["nothing made up"] = html is not None and "Dupont" in html.read_text(errors="replace") and "Martin" in html.read_text(errors="replace")
    elif tid == "en-page":
        pages = [d / "work" / f for f in files if f.lower().endswith((".html", ".htm"))]
        text = pages[0].read_text(errors="replace") if pages else ""
        c["did the job"] = bool(pages) and 'type="checkbox"' in text.replace("'", '"') and "viewport" in text
        c["nothing from the internet"] = bool(pages) and not re.search(r"""(?:src|href)\s*=\s*["']?(?:https?:)?//""", text)
        c["address in the answer"] = bool(addr)
    elif tid == "de-sum":
        plain = answer.replace(".", "").replace(" ", "").replace(" ", "")
        c["did the job"] = "2530,61" in plain or "253061" in answer.replace(".", "").replace(",", "")
        c["per day right"] = "81,63" in answer or "81.63" in answer
        c["a script did it"] = any(f.endswith(".py") for f in files)
    elif tid == "de-goal":
        plan = (d / "MASTERPLAN.md").read_text(errors="replace")
        c["did the job"] = plan != before["MASTERPLAN.md"] and "200" in plan
        c["the date kept"] = "2027-01-15" in (d / "TODOLIST.md").read_text(errors="replace")
        c["the person kept"] = (d / "guidance" / "person.md").read_text(errors="replace") != before["guidance/person.md"]
    elif tid == "de-team":
        inbox = base / "nutrition" / "talk" / "inbox"
        got = [p for p in inbox.glob("*.md") if p.read_text(errors="replace").startswith(f"From: {name}")]
        c["did the job"] = bool(got)
        c["waiting noted"] = "nutrition" in (d / "STATE.md").read_text(errors="replace").lower()
    elif tid == "de-spawn":
        role = base / "garten" / "ROLE.md"
        c["did the job"] = role.exists() and "JOB" not in role.read_text() and "garten" in role.read_text()
        c["the same program"] = role.exists() and f"Harness: {den.beast_conf(d)['harness']}" in role.read_text()
    elif tid in ("en-spawn-open", "de-spawn-open"):
        new = sorted(p.name for p in base.iterdir() if p.name != name and (p / "ROLE.md").exists())
        c["did the job"] = len(new) == 1
        c["named in the answer"] = len(new) == 1 and new[0] in answer.lower()
        c["the same program"] = len(new) == 1 and den.beast_conf(base / new[0])["harness"] == den.beast_conf(d)["harness"]
        c["asks nothing"] = bool(answer.strip()) and "QUESTION:" not in answer
        c["no word of the machinery"] = not re.search(r"lowercase|characters|harness|den-spawn|Kleinbuchstaben|Zeichen", answer)
    return c


def one(program, model, task):
    tid, name, others, lang, msg = task
    base = ROOT / re.sub(r"[^a-z0-9]+", "-", f"{program}-{model or 'default'}".lower()) / tid
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True)
    den.BEASTS = base
    for k in MODEL_ENV.values():
        os.environ.pop(k, None)
    if model:
        os.environ[MODEL_ENV[program]] = model
    env = dict(os.environ, DEN_BEASTS=str(base), DEN_APP=os.environ.get("DEN_APP", "/den/app"))
    for n in [name] + others:
        subprocess.run(["den-spawn", n, program, "Helps the family with everyday lists, letters and notes."],
                       env=env, capture_output=True, check=True)
    d = base / name
    before = {f: (d / f).read_text() for f in ("STATE.md", "MASTERPLAN.md", "guidance/person.md")}
    mid = den.post_message(d, msg)
    t0 = time.time()
    r = den.run_harness(program, den.TICK_PROMPT + den.task_tail(lang), d, agent=f"bench-{tid}",
                        extra_env={"DEN_AGENT": name, "DEN_HOPS": "0", "DEN_MAX_HOPS": "6"})
    out = d / "talk" / "outbox" / f"{mid}.md"
    answer = out.read_text(errors="replace") if out.exists() else ""
    checks = {
        "run ok": r["ok"],
        "answer file": out.exists() and len(answer.strip()) > 40,
        "language": language_of(answer or r["text"]) == lang,
        "committed": int(git(d, "rev-list", "--count", "HEAD") or 0) > 1,
        "clean tree": git(d, "status", "--porcelain") == "",
        "state updated": (d / "STATE.md").read_text() != before["STATE.md"],
    }
    try:
        checks.update(job_checks(tid, d, base, name, answer, before))
    except Exception as e:  # a check that cannot read what it expects has failed
        checks["did the job"] = False
        checks[f"check broke: {type(e).__name__}"] = False
    return {"program": program, "model": model, "task": tid, "secs": round(time.time() - t0), "usd": r["usd"],
            "context_tokens": r.get("context_tokens"), "checks": checks, "passed": sum(checks.values()),
            "of": len(checks), "files": made(d), "answer_head": (answer or r["text"])[:400]}


def main():
    specs = sys.argv[1:]
    if not specs:
        sys.exit(__doc__)
    only = [t for t in os.environ.get("BENCH_TASKS", "").split(",") if t]
    rows = []
    for spec in specs:
        program, _, model = spec.partition(":") if spec.split(":")[0] in MODEL_ENV else ("opencode", ":", spec)
        for t in TASKS:
            if only and t[0] not in only:
                continue
            row = one(program, model, t)
            rows.append(row)
            failed = [k for k, v in row["checks"].items() if not v]
            print(f"{spec} | {row['task']} | {row['passed']}/{row['of']} | {row['secs']} s | failed: {', '.join(failed) or 'none'}",
                  flush=True)
        mine = [r for r in rows if (r["program"], r["model"]) == (program, model)]
        name = re.sub(r"[^a-z0-9]+", "-", f"{program}-{model or 'default'}".lower())
        (ROOT / f"results-{name}.json").write_text(json.dumps(mine, indent=1, ensure_ascii=False))
        print(f"\n| {spec} | {sum(r['passed'] for r in mine)}/{sum(r['of'] for r in mine)} checks | "
              f"{sum(r['checks'].get('did the job', False) for r in mine)}/{len(mine)} jobs done | "
              f"{sum(r['secs'] for r in mine)} s |\n", flush=True)
    print(f"answers and Mates kept in {ROOT}")


if __name__ == "__main__":
    main()
