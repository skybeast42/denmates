#!/usr/bin/env python3
"""share.py: where the person opens a planned week, with a shopping list that shows the same ticks on every phone.

    python3 tools/share.py work/<first day>_week            print the addresses of the week and of its list, and who can open them
    python3 tools/share.py bought [work/<first day>_week]   print what was ticked off of a list (without a folder: of the newest)

The list is a small program that the box keeps running: tools/shopping_app.py. This script lays a copy of it into
work/shopping-list/ and tells the box (den-serve), once for all weeks. Where the box can keep none, or the person stopped it,
the addresses are those of the pages themselves, and each phone keeps its own ticks. Standard library only.
"""
import hashlib, json, os, re, subprocess, sys
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ in the Mate's folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pages  # noqa: E402  (beside this file)

HERE = Path(__file__).resolve().parent.parent
WORK, SOURCE = HERE / "work", HERE / "tools" / "shopping_app.py"
FOLDER = "shopping-list"
APP, LAID = WORK / FOLDER / "app.py", WORK / FOLDER / ".laid"     # the copy the box runs, and the fingerprint of what was laid there
IN_LIST = re.compile(r"([a-z][a-z0-9-]*): (.+?), (/s/\S+/), work/(.+?\.py): .*")     # a line of den-serve list


def stop(text):
    print("STOP: " + text, file=sys.stderr)
    sys.exit(2)


def run(*words):
    try:
        r = subprocess.run(words, cwd=HERE, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
        return r.returncode, r.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""


def lay():
    """Lay the program where it is missing or older. One that was changed there by hand stays. Is there a new one now?"""
    new, old = SOURCE.read_bytes(), APP.read_bytes() if APP.is_file() else None
    if old == new or old is not None and (not LAID.is_file() or LAID.read_text().strip() != hashlib.sha256(old).hexdigest()):
        return False
    APP.parent.mkdir(parents=True, exist_ok=True)
    beside = APP.with_name("app.py.new")
    beside.write_bytes(new)
    os.replace(beside, APP)
    LAID.write_text(hashlib.sha256(new).hexdigest() + "\n")
    return True


def program(lang):
    """See to it that the box runs the list. The program's name, its address and who can open it; ("", "", "") when it does not run."""
    code, said = run("den-serve", "list")
    if code:
        return "", "", ""
    new, mine = lay(), {m[4]: m for m in map(IN_LIST.fullmatch, said.splitlines()) if m}
    at = mine.get(f"{FOLDER}/app.py")
    if at and at[2] == "stopped":     # the person did that
        return "", "", ""
    if not at:
        name = "shopping" if "shopping" not in {m[1] for m in mine.values()} else FOLDER
        code, _ = run("den-serve", "add", name, pages.TEXT[lang]["shopping"], f"work/{FOLDER}/app.py")
    elif new or "again and again" in at[2]:
        code, _ = run("den-serve", "start", at[1])
    if code:
        return "", "", ""
    lines = run("den-serve", "list")[1].splitlines()
    at = next((m for m in map(IN_LIST.fullmatch, lines) if m and m[4] == f"{FOLDER}/app.py"), None)
    return (at[1], at[3], " ".join(x for x in lines if not IN_LIST.fullmatch(x))) if at else ("", "", "")


def newest():
    """The folders of the weeks that have a list, the newest first."""
    return sorted((d.name for d in WORK.glob("????-??-??_*") if (d / "shopping.html").is_file()), reverse=True)


def share(folder):
    result = json.loads((folder / "result.json").read_text(encoding="utf-8"))
    lang = pages.lang_of(result.get("language"))
    name, at, who = program(lang)
    page = (folder / "shopping.html").read_text(encoding="utf-8")
    if (f'"/" + {pages.js(name)} + "/"' not in page) if at else 'id="shared"' in page:     # the page itself shows the way to the list of all, while there is one
        try:
            pages.write(folder, result, lang, shared=name)
        except TypeError:      # tools/pages.py is this Mate's own and knows nothing of it
            pass
    if at:
        print(f"The week with its recipes: {at}{folder.name}/")
        print(f"The shopping list: {at}" + ("" if newest()[0] == folder.name else f"{folder.name}/shopping.html"))
        print("Whoever opens the list sees what the others have ticked off." + (f" {who}" if who else ""))
        return
    for what, name in (("The week with its recipes", "index.html"), ("The shopping list", "shopping.html")):
        code, address = run("den-link", f"work/{folder.name}/{name}")
        print(f"{what}: {address if not code and address else f'work/{folder.name}/{name}'}")
    print("Each phone has its own ticks there.")


def bought(folder):
    """What was ticked off of this week's list, and what was not."""
    result = json.loads((folder / "result.json").read_text(encoding="utf-8"))
    lang = pages.lang_of(result.get("language"))
    try:
        ticks = json.loads((WORK / FOLDER / "data" / f"{folder.name}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        ticks = {}
    row = lambda s: pages.line(s["name"], pages.buy(s, lang), s.get("note"))
    is_in = lambda s: (ticks.get(s["id"]) or {}).get("name") == s["name"]
    done, open_ = [s for s in result["shopping"] if is_in(s)], [s for s in result["shopping"] if not is_in(s)]
    if not done:
        print(f"Nothing was ticked off of the list in work/{folder.name}: it does not say what was bought.")
        return
    last = max(ticks[s["id"]]["at"] for s in done)
    print(f"The list in work/{folder.name}: {len(done)} of {len(done) + len(open_)} ticked off, the last one on {last}.")
    print("Ticked off:\n" + "\n".join("- " + row(s) for s in done))
    print("Not ticked off:\n" + "\n".join("- " + row(s) for s in open_) if open_ else "Everything on it was ticked off.")


def main():
    words = sys.argv[1:]
    wants = words[:1] == ["bought"]
    words = words[wants:]
    if len(words) > 1 or not words and not wants:
        stop("say which week: python3 tools/share.py work/<first day>_week")
    if not words and not newest():
        print("There is no list from an earlier week.")
        return
    folder = WORK / (Path(words[0]).resolve().name if words else newest()[0])
    if not (folder / "result.json").is_file() or not (folder / "shopping.html").is_file():
        stop(f"{folder.name} has no list yet. Run python3 tools/portions.py work/{folder.name}/week.json first.")
    bought(folder) if wants else share(folder)


if __name__ == "__main__":
    main()
