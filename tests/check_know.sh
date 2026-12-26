#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# What the box knows about the person and the family, shared by all Mates (ticket 14: bin/den-know, the server's
# part in server/den.py), tried in a scratch folder without a model, a box or a port: the place and its name, two
# Mates that write at the same moment, what a Mate is handed at a fresh start and when it goes on with its
# conversation, the person's change and removal on the page, the person's own note written on the page (ticket 16),
# the limits, what is refused, a file changed by hand, the history, an update of the box.
# The box's parts (bin, template, beasts) are copied into a new folder under the scratch folder, the Mates are
# made there with den-spawn, and the server's functions are called directly; a request of the page goes straight
# into the server's handler through a pretend connection. Nothing in the repository, in ~/DENMATES or in a
# running box is touched.
# usage: bash tests/check_know.sh <scratch folder>      (from anywhere; the folder is made when missing)
# Its last part needs the repository's history: Mates made by the box as it was before, then today's box.
# Required at the end of the output: "check_know: <n> checks, 0 failed"
set -u
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
[ $# -eq 1 ] || { echo "usage: bash tests/check_know.sh <scratch folder>"; exit 2; }
mkdir -p "$1" || exit 2
scratch="$(cd "$1" && pwd -P)"
repo="$(git -C "$here" rev-parse --show-toplevel 2>/dev/null || echo "$here")"
case "$scratch/" in
  "$repo"/*|"$HOME/DENMATES"/*|"$HOME/.local/share/den"/*)
    echo "the scratch folder must not lie in the repository, in ~/DENMATES or in ~/.local/share/den"; exit 2 ;;
esac
run="$(mktemp -d "$scratch/know.XXXXXX")" || exit 2
app="$run/app"; mates="$run/mates"; conf="$run/conf"
mkdir -p "$app" "$mates" "$conf"
cp -r "$here/bin" "$here/template" "$here/beasts" "$app/"
find "$app" -name __pycache__ -prune -exec rm -rf {} +
# the scratch box. Its git runs without this computer's own settings; the repository is read with them.
export DEN_APP="$app" DEN_BEASTS="$mates" DEN_CONF="$conf" PATH="$app/bin:$PATH" TZ=UTC
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
for k in DEN_AGENT DEN_LANGUAGE DEN_PASSWORD DEN_OPENCODE_MODEL DEN_CLAUDE_MODEL DEN_VIBE_MODEL; do unset "$k"; done
repo_env() { env -u GIT_CONFIG_GLOBAL -u GIT_CONFIG_NOSYSTEM "$@"; }
echo "scratch box: $run"

n=0; failed=0
check() {   # check "<what must hold>" <command ...>
  local text="$1"; shift
  n=$((n + 1))
  if "$@" >/dev/null 2>&1; then echo "ok    $text"; else failed=$((failed + 1)); echo "FAIL  $text"; fi
}
holds()  { eval "$1"; }                     # a condition written out, read in this shell
has()    { grep -q -F -- "$2" "$1"; }       # the file holds the text
hasnt()  { [ -f "$1" ] && ! grep -q -F -- "$2" "$1"; }
as()     { ( cd "$mates/$1" && shift && "$@" ); }          # run a command as a Mate does: in its own folder
count()  { grep -c -F -- "$1" "$file" 2>/dev/null; }       # how many lines of the shared file hold the text
chars()  { python3 -c 'import sys; print(len(sys.stdin.buffer.read().decode("utf-8", "replace")))'; }   # characters, as the limit counts
log()    { git -C "$dir" log --format='%an | %s' "$@"; }   # the folder's history: who, and what

# The server's side, as the page and a run meet it. $run/box.py loads server/den.py on the scratch box:
#   box.py get                      the page reads the notes (GET /api/know)                   -> JSON
#   box.py post '<json>' [header]   the page changes or removes one (POST /api/know)           -> "<code> <JSON>"
#   box.py state                    what /api/state says about the notes                       -> JSON
#   box.py fresh <mate> <program>   the task of that Mate's next fresh start with a message    -> the task
#   box.py cont <mate> <program>    the task of a continued conversation                       -> the task
#   box.py run <mate>               a pretend fresh run on Claude Code, through den.tick       -> the task the program got
#   box.py again <mate>             a pretend run that continues that conversation             -> "resumed <session>", the task
#   box.py person <n> <m>           the person changes <n> notes and removes <m> on the page, one after the other,
#                                   each step after one more entry of a Mate has come (they write at the same time)
#   box.py own <n>                  the person writes <n> notes of their own on the page, one after the other, each
#                                   after one more entry of a Mate has come                    -> how many were taken as new
cat > "$run/box.py" <<'PY'
import io, json, os, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, os.environ["DEN_SERVER"])
import den
den.installed = lambda h: False          # no program of this computer is asked anything
den.opencode_models = lambda refresh=True: ["opencode/deepseek-v4.1-flash-free"]
den.model_window = lambda m, fetch=True: None
den.log = lambda *a: None


class Wire:
    def __init__(self, data):
        self.r, self.w = io.BytesIO(data), io.BytesIO()

    def makefile(self, mode, *a, **k):
        return self.r if "r" in mode else self.w

    def sendall(self, b):
        self.w.write(b)


def ask(method, path, body=None, head=None):
    head = {"Host": "localhost:7300", **(head or {})}
    data = b"" if body is None else json.dumps(body).encode()
    if body is not None:
        head["Content-Length"] = len(data)
    w = Wire((f"{method} {path} HTTP/1.1\r\n" + "".join(f"{k}: {v}\r\n" for k, v in head.items()) + "\r\n").encode() + data)
    den.H(w, ("127.0.0.1", 1), None)
    top, _, rest = w.w.getvalue().partition(b"\r\n\r\n")
    try:
        j = json.loads(rest)
    except ValueError:
        j = None
    return int(top.split()[1]), j


PAGE = {"Content-Type": "application/json", "X-Den": "1"}
what, args = sys.argv[1], sys.argv[2:]
if what == "get":
    print(json.dumps(ask("GET", "/api/know")[1], ensure_ascii=False))
elif what == "post":
    head = {"none": {"Content-Type": "application/json"}, "text": {"Content-Type": "text/plain", "X-Den": "1"}}.get(args[1] if len(args) > 1 else "", PAGE)
    code, j = ask("POST", "/api/know", json.loads(args[0]), head)
    print(code, json.dumps(j, ensure_ascii=False))
elif what == "state":
    print(json.dumps(ask("GET", "/api/state")[1]["know"]))
elif what in ("fresh", "cont"):
    d = den.BEASTS / args[0]
    m = den.post_message(d, "Hallo") + ".md"
    print(den.tick_prompt(d, [m], what == "fresh", args[1]))
    (d / "talk" / "inbox" / m).unlink()
elif what in ("run", "again"):
    d, calls, tasks = den.BEASTS / args[0], [], []
    if what == "run":
        den.session_file(args[0]).unlink(missing_ok=True)
    den.post_message(d, "Hallo")

    def program(cmd, cwd, env, timeout, on_line=None, task=""):
        calls.append(cmd)
        tasks.append(task)
        return json.dumps({"result": "done", "total_cost_usd": 0, "is_error": False, "session_id": "s1",
                           "usage": {"input_tokens": 100, "output_tokens": 10}, "num_turns": 1}), "", 0
    den.run_program = program
    den.tick(args[0], "claude", d)
    if not calls or calls[0][0] != "claude":
        print("NO RUN")
    else:
        if what == "again":
            print("resumed " + calls[0][calls[0].index("--resume") + 1] if "--resume" in calls[0] else "not resumed")
        print(tasks[0])
elif what == "person":
    import time
    n, m = int(args[0]), int(args[1])
    seen = ask("GET", "/api/know")[1]["entries"]
    mates = lambda: den.KNOW.path(den.BEASTS).read_bytes().count(b": Meanwhile, ")
    ok, last = 0, -1
    for i, e in enumerate(seen[:n + m]):
        t0 = time.time()
        while mates() <= last and time.time() - t0 < 3:   # between two steps of the person a Mate has written
            time.sleep(0.003)
        last = mates()
        body = {"id": e["id"], "text": f"CHANGED {i}: {e['text']}"} if i < n else {"id": e["id"], "remove": True}
        code, j = ask("POST", "/api/know", body, PAGE)
        ok += code == 200 and j.get("ok") is True
    print(ok)
elif what == "own":
    import time
    mates = lambda: den.KNOW.path(den.BEASTS).read_bytes().count(b": While the person writes, ")
    ok, last = 0, -1
    for i in range(1, int(args[0]) + 1):
        t0 = time.time()
        while mates() <= last and time.time() - t0 < 3:   # between two notes of the person a Mate has written
            time.sleep(0.003)
        last = mates()
        code, j = ask("POST", "/api/know", {"add": f"The person says number {i}."}, PAGE)
        ok += code == 200 and j.get("ok") is True and j.get("added") is True
    print(ok)
PY
box() { DEN_SERVER="$here/server" python3 "$run/box.py" "$@"; }
field() { python3 -c 'import json,sys; j=json.load(sys.stdin); print(eval(sys.argv[1], {"j": j, "len": len}))' "$1"; }

file="$(den-know --where)"; dir="$(dirname "$file")"; folder="$(basename "$dir")"
today="$(date +%F)"

echo "== the place: one folder beside the Mates, with a name no Mate can have"
den-spawn cook opencode "Cooks for the family." >/dev/null
den-spawn planner claude "Plans the week." >/dev/null
check "the file lies in the Mates' folder, in a folder of the box's own ($folder/$(basename "$file"))" [ "$dir" = "$mates/$folder" ]
check "nothing is there before something is known, and den-know says so" holds '[ ! -e "$dir" ] && as cook den-know | grep -q "Nothing is known"'
out="$(den-spawn "$folder" opencode "x" 2>&1)"; code=$?
check "den-spawn refuses the folder's name for a Mate (exit $code: $out)" [ "$code" = 2 -a ! -e "$dir/AGENTS.md" ]
check "den-send knows no Mate of that name" holds '! as cook den-send "$folder" "hello"'
# the name is the owner's to give: another name is one line in den-know, and den-spawn refuses that one then
mkdir -p "$run/renamed"; cp -r "$app/bin" "$app/template" "$app/beasts" "$run/renamed/"
sed -i 's/^FOLDER = "[^"]*"/FOLDER = "family"/; s/^FILE = "[^"]*"/FILE = "notes.txt"/' "$run/renamed/bin/den-know"
out="$(DEN_APP="$run/renamed" "$run/renamed/bin/den-spawn" family opencode "x" 2>&1)"; code=$?
check "with the folder renamed to a plain word in that one line, den-spawn refuses the word (exit $code: $out)" \
  holds '[ "$code" = 2 ] && [ ! -e "$mates/family" ] && [ "$(DEN_APP="$run/renamed" "$run/renamed/bin/den-know" --where)" = "$mates/family/notes.txt" ]'
check "and the server follows the same line" holds '[ "$(DEN_APP="$run/renamed" box get | field "j[\"where\"]")" = "['"'"'family'"'"', '"'"'notes.txt'"'"']" ]'
check "the box's own name of before, box, is still refused" holds '! den-spawn box opencode "x"'

echo "== a Mate notes something; the other Mate has it"
out="$(as cook den-know "Mia does not eat fish.")"
check "a Mate adds an entry with its name and the date: $out" [ "$out" = "noted for all Mates: - $today cook: Mia does not eat fish." ]
check "the file begins with lines that explain it to the person, then holds one entry per line" \
  holds 'head -1 "$file" | grep -q "^# What the box knows about you" && [ "$(grep -c "^- " "$file")" = 1 ] && [ "$(tail -1 "$file")" = "- $today cook: Mia does not eat fish." ]'
check "the other Mate reads it with den-know" holds 'as planner den-know | grep -q -x -- "- $today cook: Mia does not eat fish."'
check "the name comes from the box when it names the Mate (DEN_AGENT), else from the folder the command runs in" \
  holds '( cd "$run" && DEN_AGENT=planner den-know "The family lives in Hamburg." ) | grep -q " planner: " && as cook sh -c "cd work && den-know \"Ben is six.\"" | grep -q " cook: Ben is six."'
check "outside a Mate's folder, and for a name that is no Mate, nothing is noted" \
  holds '! ( cd "$run" && den-know "x y z" ) && ! ( cd "$run" && DEN_AGENT=nobody den-know "x y z" ) && [ "$(count "x y z")" = 0 ]'
check "the same thing said again is not noted twice" holds 'as planner den-know "mia does not eat fish" | grep -q "already known" && [ "$(count "oes not eat fish")" = 1 ]'
check "several lines and many blanks become one line; words without quotes are taken as one entry" \
  holds 'as cook den-know "Tom   cooks
on Tuesdays." >/dev/null && as cook den-know Anna works late on Thursdays >/dev/null && [ "$(count "cook: Tom cooks on Tuesdays.")" = 1 ] && [ "$(count "cook: Anna works late on Thursdays")" = 1 ]'
task="$(box fresh planner claude)"
check "what the planner is handed at its next fresh start (Claude Code) holds the cook's entry, after its own files" \
  holds 'printf "%s" "$task" | grep -q -x -- "- $today cook: Mia does not eat fish." && printf "%s" "$task" | grep -q "===== ../$folder/$(basename "$file"): what the box knows about the person and the family =====" && [ "$(printf "%s" "$task" | grep -n "end of guidance/person.md" | cut -d: -f1)" -lt "$(printf "%s" "$task" | grep -n "cook: Mia does not eat fish" | cut -d: -f1)" ]'
task="$(box run planner)"
check "a fresh run of the planner, started by the box, gets that task" holds 'printf "%s" "$task" | grep -q -x -- "- $today cook: Mia does not eat fish." && printf "%s" "$task" | grep -q "talk/outbox/"'
check "where the box hands no files (OpenCode, Vibe) the task stays the plain one, and the skill tick has the Mate run den-know with its first reading" \
  holds '! box fresh cook opencode | grep -q "Mia" && grep -q "den-know" "$mates/cook/.agents/skills/tick/SKILL.md" && grep -q "den-know" "$mates/cook/.agents/skills/resume/SKILL.md"'
check "the rules a Mate is born with say what goes there, what stays with the Mate, what is asked first and what never goes in" \
  holds 'f="$mates/cook/AGENTS.md"; grep -q "## What all Mates know about the person" "$f" && grep -q "whoever hears it" "$f" && grep -q "what only your job needs" "$f" && grep -q "Health, money and the like: ask the person first" "$f" && grep -q "Passwords, keys and tokens: never" "$f" && grep -q "You only add" "$f" && grep -q "tell the person" "$f" && grep -q "you can read it at any time" "$f"'
check "the planner's role tells it the same for the table, and that an allergy is asked first" \
  holds 'f="$app/beasts/nutrition/ROLE.md"; grep -q "den-know" "$f" && grep -q "matter of health: ask the person before" "$f" && grep -q "What only the planning needs stays with you" "$f"'

echo "== a Mate that goes on with its conversation gets what changed, and nothing when nothing changed"
# The planner has a conversation: its fresh run above. Every look below is a new start of the server (box.py), so
# what the box knows of each Mate comes from its small file ($conf/know/<mate>.json), as after a restart of the box.
nofile() { ! grep -q -e "box knows" -e "$folder" -e "^- "; }   # a task that says nothing of the shared file
plain="$(box cont planner claude)"
check "the box noted what the planner was handed at its fresh start" holds '[ -s "$conf/know/planner.json" ] && grep -q "Mia does not eat fish." "$conf/know/planner.json"'
check "nothing changed since: the task of the planner's next run, in the conversation it has, says nothing of the file" holds 'printf "%s" "$plain" | nofile'
as cook den-know "Lena is vegetarian." >/dev/null
task="$(box cont planner claude)"
extra=$(( $(printf "%s" "$task" | chars) - $(printf "%s" "$plain" | chars) ))
check "the cook notes something after the planner's last run: the planner's next task hands it that one entry, as new ($extra characters more, about $((extra / 4)) tokens)" \
  holds '[ "$(printf "%s" "$task" | grep -c "^- ")" = 1 ] && printf "%s" "$task" | grep -q -x -- "- $today cook: Lena is vegetarian." && printf "%s" "$task" | grep -q "changed since you last had it" && printf "%s" "$task" | grep -q -x "New entries:" && ! printf "%s" "$task" | grep -q "no longer hold" && [ "$extra" -lt 300 ]'
task="$(box again planner)"
check "the run that continues the planner's conversation gets that task ($(printf "%s" "$task" | head -1))" \
  holds '[ "$(printf "%s" "$task" | head -1)" = "resumed s1" ] && printf "%s" "$task" | grep -q -x -- "- $today cook: Lena is vegetarian." && printf "%s" "$task" | grep -q "A new message is open"'
check "after that run the planner has it: its next task says nothing of the file again" holds 'box cont planner claude | nofile && [ "$(box again planner | head -1)" = "resumed s1" ] && box cont planner claude | nofile'
lena="$(box get | field '[e["id"] for e in j["entries"] if e["text"] == "Lena is vegetarian."][0]')"
ben="$(box get | field '[e["id"] for e in j["entries"] if e["text"] == "Ben is six."][0]')"
box post "{\"id\": \"$lena\", \"text\": \"Lena eats fish, but no meat.\"}" >/dev/null
box post "{\"id\": \"$ben\", \"remove\": true}" >/dev/null
task="$(box cont planner claude)"
check "the person changes one entry and removes another on the page: the planner's next task says in a sentence that the two no longer hold, and hands the new words" \
  holds 'printf "%s" "$task" | grep -q -x "These entries no longer hold: the person removed or changed them. Do not use them any more:" && [ "$(printf "%s" "$task" | sed -n "/no longer hold/,/^New entries/p" | grep -c -x -e "- $today cook: Lena is vegetarian." -e "- $today cook: Ben is six.")" = 2 ] && [ "$(printf "%s" "$task" | sed -n "/^New entries, among them the new words of a changed one:\$/,\$p" | grep -c "^- ")" = 1 ] && printf "%s" "$task" | grep -q -x -- "- $today: Lena eats fish, but no meat." && [ "$(printf "%s" "$task" | grep -c "^- ")" = 3 ]'
check "the run gets it, and after it nothing more is said" holds 'box again planner | grep -q -x -- "- $today cook: Ben is six." && box cont planner claude | nofile'
as planner den-know "Tom drinks tea." >/dev/null
check "what a Mate noted itself is not handed back to it as new; the other Mate gets it" \
  holds 'box cont planner claude | nofile && box cont cook opencode | grep -q -x -- "- $today planner: Tom drinks tea."'
as cook den-know >/dev/null
check "on a program where the box hands no files at a fresh start: a Mate that read the file with den-know has it as it stood" holds 'box cont cook opencode | nofile'
as planner den-know "Anna likes long walks." >/dev/null
task="$(box cont cook opencode)"
check "and its continued run is handed what came since, also where the message itself could not be handed over" \
  holds 'printf "%s" "$task" | grep -q -x -- "- $today planner: Anna likes long walks." && [ "$(printf "%s" "$task" | grep -c "^- ")" = 1 ] && DEN_SERVER="$here/server" python3 -c "import os,sys; sys.dont_write_bytecode=True; sys.path.insert(0, os.environ[\"DEN_SERVER\"]); import den; t = den.tick_prompt(den.BEASTS / \"cook\", [\"gone.md\"], False, \"opencode\"); sys.exit(0 if t.startswith(den.CONTINUE_PROMPT) and \"planner: Anna likes long walks.\" in t else 1)"'
rm -f "$conf/know/cook.json"
task="$(box cont cook opencode)"
check "a Mate that was handed nothing since its conversation began is handed the whole file once, as it stands" \
  holds 'printf "%s" "$task" | grep -q "as it stands now. It replaces what you had of it before" && [ "$(printf "%s" "$task" | grep -c "^- ")" = "$(grep -c "^- " "$file")" ] && printf "%s" "$task" | grep -q "^===== end of ../$folder/"'
task="$(box run planner)"
check "a fresh start hands the file whole again, and from then on only what changes" \
  holds '[ "$(printf "%s" "$task" | sed -n "/^===== ..\/$folder\//,/^===== end of ..\/$folder\//p" | grep -c "^- ")" = "$(grep -c "^- " "$file")" ] && box cont planner claude | nofile'

echo "== two Mates write at the same moment, many times"
before="$(grep -c "^- " "$file")"
for i in $(seq 1 25); do
  as cook den-know "At once, cook $i." >/dev/null 2>>"$run/at_once.err" &
  as planner den-know "At once, planner $i." >/dev/null 2>>"$run/at_once.err" &
done
wait
lost=""
for i in $(seq 1 25); do for m in cook planner; do [ "$(count "- $today $m: At once, $m $i.")" = 1 ] || lost="$lost $m/$i"; done; done
check "50 entries added by two Mates at once, each in a process of its own: every one is in the file, once${lost:+ (not:$lost)}" [ -z "$lost" -a ! -s "$run/at_once.err" ]
check "the file holds exactly what was there and the 50, one entry per line" [ "$(grep -c "^- " "$file")" = "$((before + 50))" -a "$(grep -c -v -e "^- $today [a-z]*: " -e "^- $today: " -e "^#" -e "^$" "$file")" = 0 ]
check "each of them is a commit of its own in the folder's history, by the Mate that noted it" \
  [ "$(log | grep -c "^cook | + At once, cook ")" = 25 -a "$(log | grep -c "^planner | + At once, planner ")" = 25 ]
check "nothing is left uncommitted and no temporary file lies in the folder" holds '[ -z "$(git -C "$dir" status --porcelain -- "$(basename "$file")")" ] && [ -z "$(find "$dir" -maxdepth 1 -name "*.tmp")" ]'

echo "== the person changes and removes on the page, while the Mates go on writing"
view="$(box get)"
check "the page gets every entry with a mark, the day, who noted it and the words" \
  holds '[ "$(printf "%s" "$view" | field "len(j[\"entries\"])")" = "$((before + 50))" ] && [ "$(printf "%s" "$view" | field "sorted(j[\"entries\"][0])")" = "['"'"'id'"'"', '"'"'text'"'"', '"'"'when'"'"', '"'"'who'"'"']" ] && [ "$(printf "%s" "$view" | field "j[\"entries\"][0][\"who\"] + \" \" + j[\"entries\"][0][\"text\"]")" = "cook Mia does not eat fish." ]'
check "the box's state names their number for the start page, and a mark that changes with the file" \
  holds '[ "$(box state | field "j[\"count\"]")" = "$((before + 50))" ] && [ "$(box state | field "j[\"stamp\"]")" = "$(printf "%s" "$view" | field "j[\"stamp\"]")" ]'
first="$(sed -n 's/^- [0-9-]*\( [a-z]*\)\{0,1\}: //p' "$file" | head -20)"   # the words of the twenty oldest entries
minus="$(log | grep -c "^person | - ")"; tilde="$(log | grep -c "^person | ~ ")"
for i in $(seq 1 20); do
  as cook den-know "Meanwhile, cook $i." >/dev/null 2>>"$run/meanwhile.err" &
  as planner den-know "Meanwhile, planner $i." >/dev/null 2>>"$run/meanwhile.err" &
done
done_ok="$(box person 10 10)"
wait
check "ten changes and ten removals through the page's requests, each answered ok ($done_ok of 20)" [ "$done_ok" = 20 ]
lost=""
for i in $(seq 1 20); do for m in cook planner; do [ "$(count "- $today $m: Meanwhile, $m $i.")" = 1 ] || lost="$lost $m/$i"; done; done
check "the 40 entries the Mates added in the same moments are all in the file${lost:+ (not:$lost)}" [ -z "$lost" -a ! -s "$run/meanwhile.err" ]
check "the page's requests and the Mates' commands did write in turns: the history has a Mate's entry between two of the person's changes" \
  holds 'log | awk "/^person \\| (~ .* -> CHANGED|- At once)/{p=NR} /^(cook|planner) \\| \\+ Meanwhile/{if (p && !m) m=NR} END{exit !(m && p > m)}"'
check "the count is right: what was there, plus 40, less the ten removed" [ "$(grep -c "^- " "$file")" = "$((before + 50 + 40 - 10))" ]
check "a changed entry is the person's now: today's date, no name, the new words, in the old place" \
  holds '[ "$(grep -c "^- $today: CHANGED [0-9]: " "$file")" = 10 ] && [ "$(grep "^- " "$file" | head -1)" = "- $today: CHANGED 0: Mia does not eat fish." ]'
gone=""; i=0
while IFS= read -r words; do
  i=$((i + 1))
  if [ "$i" -gt 10 ] && grep -q -F -x -- "- $today cook: $words" "$file"; then gone="$gone [$words]"; fi
  if [ "$i" -gt 10 ] && grep -q -F -x -- "- $today planner: $words" "$file"; then gone="$gone [$words]"; fi
done <<<"$first"
check "the ten removed entries are no longer in the file${gone:+ (still there:$gone)}" [ -z "$gone" ]
kept=""; i=0
while IFS= read -r words; do
  i=$((i + 1))
  if [ "$i" -gt 10 ] && ! git -C "$dir" log -p --format= | grep -q -F -- "$words"; then kept="$kept [$words]"; fi
done <<<"$first"
check "the history holds every removed entry, and who removed it${kept:+ (not:$kept)}" [ -z "$kept" -a "$(log | grep -c "^person | - ")" = "$((minus + 10))" -a "$(log | grep -c "^person | ~ ")" = "$((tilde + 10))" ]
task="$(box fresh planner claude)"
check "the file is still under the limit of a fresh start: nothing is left out ($(grep "^- " "$file" | chars) characters)" [ "$(box get | field 'j["left_out"]')" = 0 ]
check "the person's change and removal reach the next fresh start: the new words are handed over, the old and the removed ones are not" \
  holds 'printf "%s" "$task" | grep -q -x -- "- $today: CHANGED 0: Mia does not eat fish." && ! printf "%s" "$task" | grep -q -x -- "- $today cook: Mia does not eat fish." && ! printf "%s" "$task" | grep -q -F -- "$(printf "%s\n" "$first" | sed -n 11p)"'
check "and den-know prints the same to a Mate on any program" holds 'as cook den-know --all | grep -q -x -- "- $today: CHANGED 0: Mia does not eat fish." && as cook den-know | grep -q "An entry without a name is the person.s own word"'
sum="$(sha256sum < "$file")"
out="$(box post '{"id": "000000000000", "text": "never there"}')"
check "an entry that is no longer as the page showed it is refused, and the page gets the list as it stands: ${out:0:60}" \
  holds '[ "${out%% *}" = 409 ] && [ "$(printf "%s" "${out#* }" | field "j[\"error\"]")" = gone ] && [ "$(printf "%s" "${out#* }" | field "len(j[\"entries\"])")" = "$(grep -c "^- " "$file")" ] && [ "$sum" = "$(sha256sum < "$file")" ]'
id="$(box get | field 'j["entries"][0]["id"]')"
out="$(box post "{\"id\": \"$id\", \"text\": \"CHANGED 0: Mia does not eat fish.\"}")"
check "the same words again change nothing, not even the file" [ "${out%% *}" = 200 -a "$sum" = "$(sha256sum < "$file")" ]
check "the request keeps the door's rules: the page's own header, and JSON" \
  holds 'box post "{\"id\": \"$id\", \"remove\": true}" none | grep -q "^403 " && box post "{\"id\": \"$id\", \"remove\": true}" text | grep -q "^415 " && [ "$sum" = "$(sha256sum < "$file")" ]'
check "empty words, and words longer than an entry may be, are refused" \
  holds 'box post "{\"id\": \"$id\", \"text\": \"  \"}" | grep -q "^400 .*\"error\": \"empty\"" && box post "{\"id\": \"$id\", \"text\": \"$(printf "w%.0s" $(seq 1 301))\"}" | grep -q "^400 .*\"error\": \"long\"" && [ "$sum" = "$(sha256sum < "$file")" ]'

echo "== the person writes a note of their own on the page"
lines="$(grep -c "^- " "$file")"; commits="$(log | wc -l)"
out="$(box post '{"add": "Sonntags essen wir bei Oma."}')"
check "the person's own note is taken, and the answer says that it is new: ${out:0:40}" \
  holds '[ "${out%% *}" = 200 ] && [ "$(printf "%s" "${out#* }" | field "(j[\"ok\"], j[\"added\"], len(j[\"entries\"]))")" = "(True, True, $((lines + 1)))" ]'
check "it stands at the end of the file as the person's own word: a line with the day and no name" [ "$(tail -1 "$file")" = "- $today: Sonntags essen wir bei Oma." ]
check "the page gets it in the list without a name, with the day" \
  [ "$(printf "%s" "${out#* }" | field '"|".join([j["entries"][-1]["when"], j["entries"][-1]["who"], j["entries"][-1]["text"]])')" = "$today||Sonntags essen wir bei Oma." ]
check "it is the person's commit in the folder's history" [ "$(log -1)" = "person | + Sonntags essen wir bei Oma." -a "$(log | wc -l)" = "$((commits + 1))" ]
sum="$(sha256sum < "$file")"
out="$(box post '{"add": "  sonntags essen wir   bei OMA "}')"
check "the same thing written again is not added twice: the answer says so, the file and the history stay as they are" \
  holds '[ "${out%% *}" = 200 ] && [ "$(printf "%s" "${out#* }" | field "(j[\"ok\"], j[\"added\"])")" = "(True, False)" ] && [ "$sum" = "$(sha256sum < "$file")" ] && [ "$(log | wc -l)" = "$((commits + 1))" ]'
check "nor does the person add what a Mate has noted, nor a Mate what the person wrote" \
  holds 'box post "{\"add\": \"meanwhile, cook 20\"}" | grep -q "\"added\": false" && as cook den-know "Sonntags essen wir bei Oma" | grep -q "already known" && [ "$sum" = "$(sha256sum < "$file")" ]'
check "several lines, many blanks and a dash in front become one line" \
  holds 'box post "{\"add\": \"- Opa Hans\\n   kommt    mittwochs.\"}" | grep -q "^200 " && [ "$(tail -1 "$file")" = "- $today: Opa Hans kommt mittwochs." ]'
sum="$(sha256sum < "$file")"
check "it is held to what a Mate's entry is held to: a password, 301 characters and nothing at all are refused, and the file stays as it is" \
  holds 'box post "{\"add\": \"The wifi password is Sommer2024\"}" | grep -q "^400 .*\"error\": \"secret\"" && box post "{\"add\": \"$(printf "v%.0s" $(seq 1 301))\"}" | grep -q "^400 .*\"error\": \"long\"" && box post "{\"add\": \"   \"}" | grep -q "^400 .*\"error\": \"empty\"" && [ "$sum" = "$(sha256sum < "$file")" ]'
check "the request keeps the door's rules: the page's own header, and JSON" \
  holds 'box post "{\"add\": \"Without the header.\"}" none | grep -q "^403 " && box post "{\"add\": \"As plain text.\"}" text | grep -q "^415 " && [ "$sum" = "$(sha256sum < "$file")" ]'
task="$(box cont planner claude)"
check "a Mate that goes on with its conversation is handed the person's notes as new entries" \
  holds 'printf "%s" "$task" | grep -q -x -- "- $today: Sonntags essen wir bei Oma." && printf "%s" "$task" | grep -q -x -- "- $today: Opa Hans kommt mittwochs."'
check "and den-know prints them to a Mate, as the person's own word" holds 'as cook den-know --all | grep -q -x -- "- $today: Sonntags essen wir bei Oma."'
lines="$(grep -c "^- " "$file")"; commits="$(log | grep -c "^person | + The person says number ")"
for i in $(seq 1 20); do
  as cook den-know "While the person writes, cook $i." >/dev/null 2>>"$run/own.err" &
  as planner den-know "While the person writes, planner $i." >/dev/null 2>>"$run/own.err" &
done
done_ok="$(box own 20)"
wait
lost=""
for i in $(seq 1 20); do
  [ "$(count "- $today: The person says number $i.")" = 1 ] || lost="$lost person/$i"
  for m in cook planner; do [ "$(count "- $today $m: While the person writes, $m $i.")" = 1 ] || lost="$lost $m/$i"; done
done
check "twenty notes of the person through the page's requests while two Mates add forty: each is taken as new ($done_ok of 20) and every one of the sixty is in the file, once${lost:+ (not:$lost)}" \
  [ "$done_ok" = 20 -a -z "$lost" -a ! -s "$run/own.err" -a "$(grep -c "^- " "$file")" = "$((lines + 60))" ]
check "each of the person's notes is a commit of its own, by the person; the Mates' commits stand between them" \
  holds '[ "$(log | grep -c "^person | + The person says number ")" = "$((commits + 20))" ] && log | awk "/^person \\| \\+ The person says/{p=NR} /^(cook|planner) \\| \\+ While the person writes/{if (p && !m) m=NR} END{exit !(m && p > m)}"'
check "nothing is left uncommitted and no temporary file lies in the folder" holds '[ -z "$(git -C "$dir" status --porcelain -- "$(basename "$file")")" ] && [ -z "$(find "$dir" -maxdepth 1 -name "*.tmp")" ]'

echo "== what looks like a key or a password is refused"
refused=""; taken=""
while IFS= read -r words; do
  as cook den-know "$words" >/dev/null 2>"$run/refused.err"; code=$?
  if [ "$code" != 3 ] || ! grep -q "looks like a password or a key" "$run/refused.err" || grep -q -F -- "$words" "$file"; then refused="$refused [$words]"; fi
done <<'LIST'
The key is sk-ant-api03-AbCdEfGhIjKlMnOpQrStUvWx
Tom's token: ghp_0123456789abcdefghijABCDEFGHIJ012345
The wifi password is Sommer2024
Das WLAN-Passwort ist Sommer2024
Le mot de passe est Soleil2024
La contraseña es Verano2024
Annas PIN: 4711
door code 9f8e7d6c5b4a39281706f5e4d3c2b1a0ffeeddcc
The key of the server: -----BEGIN OPENSSH PRIVATE KEY----- b3BlbnNzaC1rZXk
LIST
check "nine things that look like a key or a password are refused (exit 3, with a sentence), and none is in the file${refused:+ (not:$refused)}" [ -z "$refused" ]
while IFS= read -r words; do
  as cook den-know "$words" >/dev/null 2>&1 || taken="$taken [$words]"
done <<'LIST'
Mia was born on 2017-03-09.
Tom's phone number is +49 40 1234567.
Anna's address for mail is anna.muster1984@example.org.
Anna often forgets her password.
The family's street is Beispielstraße 12, 20095 Hamburg.
Bens Lieblingsessen ist Kartoffelpuffer mit Apfelmus.
LIST
check "a birthday, a phone number, a mail address, a street and a word about a password are taken${taken:+ (not:$taken)}" [ -z "$taken" ]
out="$(box post "{\"id\": \"$id\", \"text\": \"The wifi password is Sommer2024\"}")"
check "the person's change on the page is held to the same: ${out:0:40}" holds '[ "${out%% *}" = 400 ] && [ "$(printf "%s" "${out#* }" | field "j[\"error\"]")" = secret ] && ! grep -q Sommer2024 "$file"'
long="$(printf 'w%.0s' $(seq 1 301))"
check "an entry of 301 characters is refused, one of 300 is taken" holds '! as cook den-know "$long" && as cook den-know "${long:1}" >/dev/null && [ "$(count "$long")" = 0 ] && [ "$(count "${long:1}")" = 1 ]'
check "an empty entry and an unknown option are refused" holds '! as cook den-know "" && ! as cook den-know "   " && ! as cook den-know --delete'

echo "== the size limit of what a fresh start is handed"
limit="$(python3 -c 'import re,sys; print(re.search(r"^HAND_MAX = (\d+)", open(sys.argv[1]).read(), re.M).group(1))' "$app/bin/den-know")"
{ grep "^#" "$file"; echo
  for i in $(seq 1 80); do printf -- '- 2026-10-01 planner: An older thing, number %d, that the family told long ago.\n' "$i"; done
  grep "^- " "$file"; } > "$run/longer"
cp "$run/longer" "$file"   # as if the person had put them in by hand
all="$(as cook den-know --all | grep -c "^- ")"
shown="$(as cook den-know | grep -c "^- ")"
check "the file holds more than the limit ($limit characters): $all entries, $(grep "^- " "$file" | chars) characters" [ "$(grep "^- " "$file" | chars)" -gt "$limit" ]
check "den-know prints the newest entries up to the limit ($shown of $all, $(as cook den-know | grep "^- " | chars) characters) and says how many older ones are left out" \
  holds '[ "$(as cook den-know | grep "^- " | chars)" -le "$limit" ] && [ "$shown" -lt "$all" ] && as cook den-know | tail -1 | grep -q -x "The $((all - shown)) oldest entries are left out here: den-know --all prints every entry."'
check "the newest entry is among them, the oldest is not; the next older one would not have fitted" \
  holds '[ "$(as cook den-know | grep "^- " | tail -1)" = "$(grep "^- " "$file" | tail -1)" ] && ! as cook den-know | grep -q -x -- "$(grep "^- " "$file" | head -1)" && [ "$(grep "^- " "$file" | tail -$((shown + 1)) | chars)" -gt "$limit" ]'
check "den-know --all prints every entry" [ "$all" = "$(grep -c "^- " "$file")" ]
task="$(box fresh planner claude)"
check "a fresh start is handed the same entries, and its last line says how many are left out and how to read them" \
  holds '[ "$(printf "%s" "$task" | sed -n "/^===== ..\/$folder\//,/^===== end of ..\/$folder\//p" | grep -c "^- ")" = "$shown" ] && printf "%s" "$task" | grep -q -x "===== end of ../$folder/$(basename "$file"): the $((all - shown)) oldest entries are left out here, .den-know --all. prints every entry ====="'
check "the page is told how many a fresh start leaves out" [ "$(box get | field 'j["left_out"]')" = "$((all - shown))" ]

echo "== the person changes the file by hand, in ways the box did not expect"
entries="$(grep -c "^- " "$file")"
{ grep -v "^#" "$file" | sed '/^$/d'        # the lines that explain are gone
  printf 'Der Hund heißt Bello.\n\n'         # a line without a dash, a date or a name; an empty line
  printf '* Oma Erika kommt sonntags.\n'     # another sign in front
  printf '   - 2026-11-02: Wir fahren im Sommer an die Ostsee.\n'
  printf '# eine eigene Erklärung\n'
  printf -- '- 2026-11-03 cook\n'            # a line cut short
  printf -- '---\n'                          # a rule, nothing to read
  printf 'Tante Gr\xe4te aus K\xf6ln\n'      # saved in an old Windows character set
} > "$run/by_hand"
sed 's/$/\r/' "$run/by_hand" > "$file"       # and with the line ends of Windows
cp "$file" "$run/by_hand_crlf"
view="$(box get)"
check "every line that says something is an entry: the five written by hand too; the rule and the explanation are none" \
  [ "$(printf "%s" "$view" | field 'len(j["entries"])')" = "$((entries + 5))" ]
check "a line written by hand has no name and no day unless it carries them" \
  holds '[ "$(printf "%s" "$view" | field "[(e[\"when\"], e[\"who\"]) for e in j[\"entries\"] if e[\"text\"] == \"Der Hund heißt Bello.\"]")" = "[('"''"', '"''"')]" ] && [ "$(printf "%s" "$view" | field "[(e[\"when\"], e[\"who\"]) for e in j[\"entries\"] if e[\"text\"].startswith(\"Wir fahren\")]")" = "[('"'"'2026-11-02'"'"', '"''"')]" ] && [ "$(printf "%s" "$view" | field "[e[\"who\"] for e in j[\"entries\"] if e[\"text\"] == \"Oma Erika kommt sonntags.\"]")" = "['"''"']" ]'
check "a Mate reads them with den-know, each as one line" holds 'as planner den-know --all | grep -q -x -- "- Der Hund heißt Bello." && as planner den-know --all | grep -q -x -- "- 2026-11-02: Wir fahren im Sommer an die Ostsee."'
out="$(as cook den-know "Bello is a dachshund.")"
check "a Mate adds an entry to the file as the person left it: every line of theirs is still there, byte for byte" \
  holds '[ "$(head -c "$(stat -c %s "$run/by_hand_crlf")" "$file" | sha256sum)" = "$(sha256sum < "$run/by_hand_crlf")" ] && tail -c 60 "$file" | grep -q "cook: Bello is a dachshund."'
check "the new line has the file's own line ends" holds '[ "$(tail -c 2 "$file" | od -An -c | tr -d " ")" = "\r\n" ] && [ "$(grep -c -v "$(printf "\r")\$" "$file")" = 0 ]'
check "what the person changed by hand is a commit of its own in the history, before the Mate's" \
  holds '[ "$(log -2 | tr "\n" "/")" = "cook | + Bello is a dachshund./by-hand | changed by hand/" ]'
hand="$(box get | field '[e["id"] for e in j["entries"] if e["text"] == "Der Hund heißt Bello."][0]')"
out="$(box post "{\"id\": \"$hand\", \"text\": \"Der Hund heißt Bello und ist drei.\"}")"
check "the person changes a line written by hand on the page: it gets today's date, its line ends stay" \
  holds '[ "${out%% *}" = 200 ] && grep -q -x -- "- $today: Der Hund heißt Bello und ist drei.$(printf "\r")" "$file" && [ "$(grep -c "Der Hund heißt Bello" "$file")" = 1 ]'
check "the line in the old character set is still as it was written" holds 'LC_ALL=C grep -q -a -F "$(printf "Tante Gr\xe4te aus K\xf6ln")" "$file"'
box post '{"add": "Wir haben einen Garten."}' >/dev/null
check "the person's own note keeps the file's line ends, and it is the person's commit" \
  holds 'grep -q -x -- "- $today: Wir haben einen Garten.$(printf "\r")" "$file" && [ "$(grep -c -v "$(printf "\r")\$" "$file")" = 0 ] && [ "$(log -1)" = "person | + Wir haben einen Garten." ]'
: > "$file"
check "an emptied file reads as nothing known, and nothing breaks" holds 'as cook den-know | grep -q "Nothing is known" && [ "$(box get | field "len(j[\"entries\"])")" = 0 ]'
check "the page's look at an empty file lays the explaining lines again" holds 'head -1 "$file" | grep -q "^# What the box knows about you"'
rm -f "$file"
out="$(as planner den-know "The file was gone and is back.")"
check "a file that was deleted is laid anew with the next entry" holds 'head -1 "$file" | grep -q "^# " && [ "$(grep -c "^- " "$file")" = 1 ]'
check "and the history still holds what stood in it" holds 'git -C "$dir" log -p --format= | grep -q -a -F -- "+- $today cook: Bello is a dachshund." && git -C "$dir" log -p --format= | grep -q -a "At once, planner 25."'
rm -f "$file"
box post '{"add": "Nach dem Löschen von der Person."}' >/dev/null
check "the person's own note lays a deleted file anew too, with the lines that explain it" holds 'head -1 "$file" | grep -q "^# " && [ "$(grep -c "^- " "$file")" = 1 ] && [ "$(tail -1 "$file")" = "- $today: Nach dem Löschen von der Person." ]'
printf '\xef\xbb\xbf# mit Zeichen am Anfang, wie ein Editor von Windows sie setzt\r\n- 2026-11-05: Eine Zeile nach dem Zeichen.\r\n' > "$file"
check "a file that begins with a byte order mark is read" [ "$(box get | field '[e["when"] + e["text"] for e in j["entries"]]')" = "['2026-11-05Eine Zeile nach dem Zeichen.']" ]
printf 'Opa Hans hört schlecht.\n- 2026-11-06 cook: Lena ist Vegetarierin.\n' | iconv -f UTF-8 -t UTF-16 > "$file"
check "a file saved as UTF-16 is read" [ "$(as cook den-know --all | grep -c -e "^- Opa Hans hört schlecht.$" -e "^- 2026-11-06 cook: Lena ist Vegetarierin.$")" = 2 ]
as cook den-know "After the other character set." >/dev/null
check "and the next entry writes it as UTF-8 with all its lines" holds '[ "$(grep -c -e "^Opa Hans hört schlecht.$" -e "^- 2026-11-06 cook: Lena ist Vegetarierin.$" -e "cook: After the other character set.$" "$file")" = 3 ]'
language() { printf '{"language": "%s"}\n' "$1" > "$conf/settings.json"; }
for pair in "Deutsch:# Was die Box über dich" "Français:# Ce que la boîte sait de vous" "Español:# Lo que la caja sabe de ti" "Italiano:# Che cosa sa la scatola di te" "Nederlands:# What the box knows about you"; do
  language "${pair%%:*}"; rm -f "$file"; as cook den-know "Eine Zeile." >/dev/null
  check "a new file explains itself in the person's language (${pair%%:*}), and says that a Mate's reading goes to its AI service" \
    holds 'head -1 "$file" | grep -q -F -- "${pair#*:}" && [ "$(grep -c "^# " "$file")" = 4 ] && sed -n 4p "$file" | grep -q -i -e "KI-Dienst" -e "service IA" -e "servicio de IA" -e "servizio IA" -e "AI service"'
done
check "no text of the file's own says beast" holds '! grep -i -q "beast" <(sed -n "/^HEADER = /,/^}/p" "$app/bin/den-know")'

echo "== a folder that cannot hold a real lock"
cat > "$run/nolock.py" <<'PY'
# den-know on a disk where the kernel's lock is refused: every try to take it fails as such a disk makes it fail
import errno, fcntl, importlib.machinery, importlib.util, os, sys
sys.dont_write_bytecode = True
def refused(fd, how):
    raise OSError(errno.ENOLCK, "no locks available")
fcntl.flock = refused
loader = importlib.machinery.SourceFileLoader("den_know", os.path.join(os.environ["DEN_APP"], "bin", "den-know"))
know = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(know)
sys.argv[0] = "den-know"
sys.exit(know.main(sys.argv[1:]))
PY
before="$(grep -c "^- " "$file")"
for i in $(seq 1 20); do
  as cook python3 "$run/nolock.py" "Without a lock, cook says number $i." >/dev/null 2>>"$run/nolock.err" &
  as planner python3 "$run/nolock.py" "Without a lock, planner says number $i." >/dev/null 2>>"$run/nolock.err" &
done
wait
check "40 entries added at once where the kernel's lock is refused: none is lost, and the stand-in lock is gone afterwards" \
  [ "$(grep -c "^- $today [a-z]*: Without a lock, [a-z]* says number [0-9]*\.$" "$file")" = 40 -a "$(grep -c "^- " "$file")" = "$((before + 40))" -a ! -e "$dir/.lock.held" -a ! -s "$run/nolock.err" ]
touch -d "2 minutes ago" "$dir/.lock.held"
check "a stand-in lock left behind by a writer that was cut off is taken over" holds 'as cook python3 "$run/nolock.py" "After a lock was left behind." >/dev/null && [ "$(count "After a lock was left behind.")" = 1 ] && [ ! -e "$dir/.lock.held" ]'

echo "== an update of the box leaves the folder alone"
sum="$(cd "$dir" && find . -path ./.git -prune -o -type f -print0 | sort -z | xargs -0 sha256sum; git -C "$dir" rev-parse HEAD)"
echo "# a new line in the rules" >> "$app/template/AGENTS.md"
out="$(den-upgrade-beasts 2>&1)"
printf '%s\n' "$out" | sed 's/^/      | /'
check "the update reaches the two Mates and says nothing of the folder" holds 'printf "%s" "$out" | grep -q "^cook: " && printf "%s" "$out" | grep -q "^planner: " && ! printf "%s" "$out" | grep -q -F -- "$folder"'
check "the file, the folder and its history are as they were; no file of the box was laid into it" \
  [ "$sum" = "$(cd "$dir" && find . -path ./.git -prune -o -type f -print0 | sort -z | xargs -0 sha256sum; git -C "$dir" rev-parse HEAD)" -a ! -e "$dir/AGENTS.md" -a ! -e "$dir/.den_files" ]
check "den-team lists the Mates and not the folder" holds '[ "$(den-team | cut -d: -f1 | tr "\n" " ")" = "cook planner " ]'
check "the server counts no Mate more" holds '[ "$(DEN_SERVER="$here/server" python3 -c "import os,sys; sys.dont_write_bytecode=True; sys.path.insert(0, os.environ[\"DEN_SERVER\"]); import den; den.installed=lambda h: False; den.opencode_models=lambda refresh=True: []; print(len(den.agents()), den.agent_dir(den.KNOW.FOLDER))")" = "2 None" ]'

echo "== Mates made by the box as it was before, then one start of today's box"
# the box of that time comes out of git history: the commit before bin/den-know came. Today's box is the working tree.
# Another commit to take the old box from: DEN_OLD_BOX=<commit> bash tests/check_know.sh <scratch folder>
intro="$(repo_env git -C "$here" log --format=%H --diff-filter=A -- bin/den-know 2>/dev/null | tail -1)"
old="${DEN_OLD_BOX:-${intro:+$intro^}}"
old="$(repo_env git -C "$here" rev-parse --short "${old:-HEAD}" 2>/dev/null)"
mkdir -p "$run/old" "$run/oldmates"
if [ -n "$old" ] && repo_env git -C "$here" archive "$old" bin template beasts 2>/dev/null | tar -x -C "$run/old" 2>/dev/null \
   && [ -x "$run/old/bin/den-spawn" ] && [ ! -e "$run/old/bin/den-know" ]; then
  cp "$here/template/AGENTS.md" "$app/template/AGENTS.md"   # today's rules again, without the line of the part above
  export DEN_BEASTS="$run/oldmates"
  for m in concierge nutrition; do DEN_APP="$run/old" PATH="$run/old/bin:$PATH" den-spawn "$m" opencode "$m" >/dev/null; done
  DEN_APP="$run/old" PATH="$run/old/bin:$PATH" den-spawn garden vibe "Plans the garden" >/dev/null
  check "a Mate of the box at $old knows nothing of the shared file" holds '! grep -q "den-know" "$run/oldmates/garden/AGENTS.md" && ! grep -q "den-know" "$run/oldmates/nutrition/ROLE.md"'
  echo "- my own row" >> "$run/oldmates/garden/guidance/person.md"
  git -C "$run/oldmates/garden" add -A && git -C "$run/oldmates/garden" -c user.name=garden -c user.email=garden@den.local commit -qm "what I know"
  out="$(den-upgrade-beasts 2>&1)"
  printf '%s\n' "$out" | sed 's/^/      | /'
  stale=""
  for m in concierge garden nutrition; do
    for rel in AGENTS.md .agents/skills/tick/SKILL.md .agents/skills/resume/SKILL.md; do
      grep -q "den-know" "$run/oldmates/$m/$rel" && cmp -s "$run/oldmates/$m/$rel" "$here/template/$rel" || stale="$stale $m/$rel"
    done
  done
  check "after the update every Mate has today's rules and skills, which name den-know${stale:+ (not:$stale)}" [ -z "$stale" ]
  check "the planner has its new role, and each Mate the template's new number ($(cat "$here/template/.den_template"))" \
    holds 'grep -q "den-know" "$run/oldmates/nutrition/ROLE.md" && [ "$(cat "$run/oldmates/garden/.den_template")" = "$(cat "$here/template/.den_template")" ] && [ "$(cat "$run/old/template/.den_template")" -lt "$(cat "$here/template/.den_template")" ]'
  check "what the Mate knew for itself is untouched, and nothing is left uncommitted" \
    holds 'tail -1 "$run/oldmates/garden/guidance/person.md" | grep -q "my own row" && [ -z "$(for m in "$run/oldmates"/*/; do git -C "$m" status --porcelain; done)" ]'
  check "an updated Mate notes something for all" holds '( cd "$run/oldmates/garden" && den-know "The garden faces south." ) | grep -q "garden: The garden faces south."'
else
  echo "note  the box of before could not be read from git history: this part was not tried"
fi

echo "check_know: $n checks, $failed failed"
[ "$failed" = 0 ]
