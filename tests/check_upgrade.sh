#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# The update of the Mates (bin/den-spawn, bin/den-upgrade-beasts), tried in a scratch folder.
# The box's parts (bin, template, beasts) are copied into a new folder under the scratch folder and the Mates are
# made there with den-spawn. Nothing in the repository, in ~/DENMATES or in a running box is touched.
# usage: bash tests/check_upgrade.sh <scratch folder>      (from anywhere; the folder is made when missing)
# Its last parts need the repository's history: Mates made by the box as it was before, then today's box (the
# box before the record of the box's files existed; and, for ticket 25, the last box with template 4: a Mate
# that changed the box's files and one with a skill of its own under a name the box now uses).
# Required at the end of the output: "check_upgrade: <n> checks, 0 failed"
set -u
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
[ $# -eq 1 ] || { echo "usage: bash tests/check_upgrade.sh <scratch folder>"; exit 2; }
mkdir -p "$1" || exit 2
scratch="$(cd "$1" && pwd -P)"
repo="$(git -C "$here" rev-parse --show-toplevel 2>/dev/null || echo "$here")"
case "$scratch/" in
  "$repo"/*|"$HOME/DENMATES"/*|"$HOME/.local/share/den"/*)
    echo "the scratch folder must not lie in the repository, in ~/DENMATES or in ~/.local/share/den"; exit 2 ;;
esac
run="$(mktemp -d "$scratch/upgrade.XXXXXX")" || exit 2
app="$run/app"; mates="$run/mates"; conf="$run/conf"
mkdir -p "$app" "$mates" "$conf"
cp -r "$here/bin" "$here/template" "$here/beasts" "$app/"
find "$app" -name __pycache__ -prune -exec rm -rf {} +
# the scratch box. Its git runs without this computer's own settings; the repository is read with them.
export DEN_APP="$app" DEN_BEASTS="$mates" DEN_CONF="$conf" PATH="$app/bin:$PATH"
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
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
mate_commit() { git -C "$mates/$1" add -A && git -C "$mates/$1" -c user.name="$1" -c user.email="$1@den.local" commit -qm "$2"; }
inbox()  { ( cd "$mates/$1/talk/inbox" && ls ./*.md 2>/dev/null | sort ); }
snapshot() {   # every file and link of every Mate, each Mate's last commit and what git sees as changed
  local m
  for m in "$mates"/*/; do
    ( cd "$m" && pwd && find . -path ./.git -prune -o -type f -print0 | sort -z | xargs -0 sha256sum \
      && find . -path ./.git -prune -o -type l -printf '%p -> %l\n' | sort && git rev-parse HEAD && git status --porcelain )
  done
}
memory() {     # what is the Mate's own: never changed by the box
  ( cd "$mates/$1" && find STATE.md MASTERPLAN.md DECISIONS.md TODOLIST.md guidance work talk/outbox \
      talk/inbox/20260101T000000Z-aaaa.md .agents/skills/own -type f ! -name household.md -print0 | sort -z | xargs -0 sha256sum )
}
same_memory() { [ "$(memory "$1")" = "$(cat "$run/memory_$1")" ]; }
new_message() { comm -13 "$run/inbox_$1" <(inbox "$1"); }      # the messages that came since inbox_<mate> was written
update() {     # one start of the box: the lines it prints are shown and kept in $out
  out="$(den-upgrade-beasts 2>&1)"
  if [ -n "$out" ]; then printf '%s\n' "$out" | sed 's/^/      | /'; fi
}
language() { printf '{"language": "%s"}\n' "$1" > "$conf/settings.json"; }

tool="$(cd "$app/beasts/nutrition" 2>/dev/null && find tools -type f -name '*.py' | sort | head -1)"
[ -n "$tool" ] || { echo "FAIL  beasts/nutrition has no tool to try with"; exit 1; }
printf 'id,name\n' > "$app/beasts/nutrition/ref/grown.csv"   # a shipped file that a Mate fills, as the planner its catalog
cp -r "$app/beasts/nutrition" "$app/beasts/twin"      # a second Mate that ships with the same tools
all="concierge garden nutrition twin"

echo "== Mates made with den-spawn"
den-spawn nutrition opencode "meals" >/dev/null
den-spawn twin claude "meals too" >/dev/null
den-spawn concierge opencode "concierge" >/dev/null
den-spawn garden vibe "Plans the garden" >/dev/null
for m in $all; do check "$m is made and has a record of the box's files (.den_files)" has "$mates/$m/.den_files" "  AGENTS.md"; done
f="$mates/nutrition/.den_files"
check "the record of a Mate that ships with the box names its tool ($tool) and its role" \
  holds 'grep -q -x -E "[0-9a-f]{64}  $tool" "$f" && grep -q -x -E "[0-9a-f]{64}  ROLE.md" "$f"'
check "the role of a Mate the person asked for is its own: not in the record" hasnt "$mates/garden/.den_files" "ROLE.md"
f="$mates/garden/ROLE.md"
check "that role has its name, program and job" \
  holds 'grep -q -x "Name: garden" "$f" && grep -q -x "Harness: vibe" "$f" && grep -q -x "Plans the garden" "$f"'
check "a shipped role has the Mate's program" has "$mates/nutrition/ROLE.md" "Harness: opencode"
check "the name box is refused" holds '! den-spawn box claude "x" && [ ! -e "$mates/box" ]'
check "a name with a capital letter, as a person says it, makes the Mate under small letters; the name Box is refused too" \
  holds 'den-spawn Planner claude "Plans parties" && [ -f "$mates/planner/ROLE.md" ] && [ ! -e "$mates/Planner" ] && ! den-spawn Box claude "x" && ! den-spawn Planner claude "x" && rm -rf -- "${mates:?}/planner"'
before="$(snapshot)"; update
check "a start right after the Mates were made does nothing" [ -z "$out" -a "$before" = "$(snapshot)" ]

echo "== the Mates work: memory, and changes to the box's files"
for m in $all; do
  d="$mates/$m"
  echo "state of $m" >> "$d/STATE.md"; echo "plan of $m" >> "$d/MASTERPLAN.md"
  echo "| 1 | 2026-01-01 | own |" >> "$d/DECISIONS.md"; echo "- [ ] own" >> "$d/TODOLIST.md"
  echo "likes tea" >> "$d/guidance/person.md"
  mkdir -p "$d/guidance/field" "$d/work/2026-01-01_thing" "$d/.agents/skills/own"
  echo "knowledge" > "$d/guidance/field/distilled.md"; echo "result" > "$d/work/2026-01-01_thing/result.txt"
  printf -- '---\nname: own\n---\nown skill\n' > "$d/.agents/skills/own/SKILL.md"
  echo "a question" > "$d/talk/inbox/20260101T000000Z-aaaa.md"; echo "an answer" > "$d/talk/outbox/20260101T000000Z-aaaa.md"
  mate_commit "$m" "memory"
done
echo "# twin's own line" >> "$mates/twin/$tool"; mate_commit twin "my own tool"
echo "# twin's line, not yet committed" >> "$mates/twin/$tool"
echo "- concierge's own line" >> "$mates/concierge/ROLE.md"; mate_commit concierge "my own role"
# the person moves the planner to another program, as the page does it: no change to the role
sed -i 's/^Harness: .*/Harness: vibe/' "$mates/nutrition/ROLE.md"
sed -i 's/^harness = .*/harness = "vibe"/' "$mates/nutrition/beast.toml"; mate_commit nutrition "program: vibe"
echo "a draft" > "$mates/garden/work/draft.txt"; echo "- [ ] not yet committed" >> "$mates/garden/TODOLIST.md"
cp "$mates/garden/ROLE.md" "$run/garden_role"
for m in $all; do memory "$m" > "$run/memory_$m"; done

echo "== the box's version changes; the template's number stays"
number="$(cat "$app/template/.den_template")"
for m in nutrition twin; do echo "# box version 2" >> "$app/beasts/$m/$tool"; done
echo "box version 2" >> "$app/template/AGENTS.md"
echo "box version 2" >> "$app/template/.agents/skills/tick/SKILL.md"
echo "- box version 2" >> "$app/beasts/nutrition/ROLE.md"
echo "- box version 2" >> "$app/beasts/concierge/ROLE.md"
mkdir -p "$app/template/.agents/skills/fresh"
printf -- '---\nname: fresh\n---\na new skill of the box\n' > "$app/template/.agents/skills/fresh/SKILL.md"
language Deutsch
for m in $all; do inbox "$m" > "$run/inbox_$m"; done
update
check "the template's number was not raised ($number)" [ "$(cat "$app/template/.den_template")" = "$number" -a "$(cat "$mates/twin/.den_template")" = "$number" ]
check "the unchanged Mate has the new version of the tool" cmp -s "$mates/nutrition/$tool" "$app/beasts/nutrition/$tool"
check "the unchanged Mate has no copy beside it and no message" [ ! -e "$mates/nutrition/$tool.box" -a "$(inbox nutrition)" = "$(cat "$run/inbox_nutrition")" ]
f="$mates/nutrition/ROLE.md"
check "its role is the box's new one, with the program the person chose" \
  holds 'has "$f" "- box version 2" && grep -q -x "Harness: vibe" "$f" && [ ! -e "$f.box" ]'
f="$mates/twin/$tool"
check "the Mate that changed the tool kept its own" \
  holds 'has "$f" "own line" && has "$f" "not yet committed" && hasnt "$f" "box version 2"'
check "the box's version lies beside it ($tool.box)" cmp -s "$f.box" "$app/beasts/twin/$tool"
msg="$mates/twin/talk/inbox/$(new_message twin)"
check "it has one new message in its inbox" [ "$(new_message twin | grep -c .)" = 1 ]
check "the message is marked as from the box (first line: From: box)" [ "$(head -1 "$msg")" = "From: box" ]
check "the message names the file and the box's version" has "$msg" "- $tool (die Fassung der Box: $tool.box)"
check "the message is in the person's language (Deutsch)" has "$msg" "Die Box wurde aktualisiert."
check "what the Mate had not committed is still uncommitted" [ -n "$(git -C "$mates/twin" status --porcelain -- "$tool")" ]
f="$mates/concierge/ROLE.md"
check "a changed role is kept, the box's role lies beside it with the Mate's program" \
  holds 'has "$f" "own line" && hasnt "$f" "box version 2" && has "$f.box" "- box version 2" && grep -q -x "Harness: opencode" "$f.box"'
check "and a message from the box names the role" \
  holds '[ "$(new_message concierge | grep -c .)" = 1 ] && has "$mates/concierge/talk/inbox/$(new_message concierge)" "- ROLE.md ("'
for m in $all; do
  check "$m has the box's new rules and skills (AGENTS.md, tick, the new skill fresh)" \
    holds 'cmp -s "$mates/$m/AGENTS.md" "$app/template/AGENTS.md" && cmp -s "$mates/$m/.agents/skills/tick/SKILL.md" "$app/template/.agents/skills/tick/SKILL.md" && cmp -s "$mates/$m/.claude/skills/fresh/SKILL.md" "$app/template/.agents/skills/fresh/SKILL.md"'
done
for m in $all; do check "$m: the memory is untouched" same_memory "$m"; done
check "the role of a Mate the person asked for is untouched" cmp -s "$mates/garden/ROLE.md" "$run/garden_role"
check "a Mate's uncommitted work is not committed by the box" \
  [ "$(git -C "$mates/garden" status --porcelain | sort | tr -d '\n')" = " M TODOLIST.md?? work/draft.txt" ]
check "the box's changes are committed in the Mate's folder under the name box" \
  [ "$(git -C "$mates/nutrition" log -1 --format=%an)" = "box" -a -z "$(git -C "$mates/nutrition" status --porcelain)" ]
check "the box's version beside a kept file is committed too" git -C "$mates/twin" ls-files --error-unmatch "$tool.box"

echo "== a second run"
before="$(snapshot)"; update
check "a second run prints nothing" [ -z "$out" ]
check "a second run changes no file, writes no message and makes no commit" [ "$before" = "$(snapshot)" ]

echo "== the next versions, and a Mate that takes the box's version over"
for m in nutrition twin; do echo "# box version 3" >> "$app/beasts/$m/$tool"; done
language Français
inbox twin > "$run/inbox_twin"; update
check "version 3: the unchanged Mate has it" cmp -s "$mates/nutrition/$tool" "$app/beasts/nutrition/$tool"
f="$mates/twin/$tool"
check "version 3: the other still has its own, the copy beside it is version 3" \
  holds 'has "$f" "own line" && hasnt "$f" "box version" && cmp -s "$f.box" "$app/beasts/twin/$tool"'
msg="$mates/twin/talk/inbox/$(new_message twin)"
check "version 3: one more message, in the person's language (Français)" \
  holds '[ "$(head -1 "$msg")" = "From: box" ] && has "$msg" "La boîte a été mise à jour."'
cp "$mates/twin/$tool.box" "$mates/twin/$tool"      # the Mate takes the box's version and forgets to delete the copy
inbox twin > "$run/inbox_twin"; update
check "taken over: the copy beside it is cleared away, no new message" [ ! -e "$mates/twin/$tool.box" -a "$(inbox twin)" = "$(cat "$run/inbox_twin")" ]
for m in nutrition twin; do echo "# box version 4" >> "$app/beasts/$m/$tool"; done
update
check "version 4: the Mate that took the box's version over now gets the new one, without a message" \
  holds 'cmp -s "$f" "$app/beasts/twin/$tool" && [ ! -e "$f.box" ] && [ -z "$(new_message twin)" ]'

echo "== a Mate without a record (every Mate made before the record existed)"
for m in garden nutrition twin; do rm "$mates/$m/.den_files"; done
# an old version the box shipped: in the list of shipped versions (here: added to the scratch box's list)
skill=".agents/skills/wrap/SKILL.md"
printf 'an old wrap skill the box once shipped\n' > "$mates/nutrition/$skill"
printf '%s  template/%s\n' "$(sha256sum < "$mates/nutrition/$skill" | cut -d' ' -f1)" "$skill" >> "$app/beasts/shipped.sha256"
printf 'an old role\nHarness: vibe\n' > "$mates/nutrition/ROLE.md"     # an old role, on the program the person chose
printf '%s  beasts/nutrition/ROLE.md\n' "$(printf 'an old role\nHarness: HARNESS\n' | sha256sum | cut -d' ' -f1)" >> "$app/beasts/shipped.sha256"
printf 'a wrap skill the Mate wrote itself\n' > "$mates/twin/$skill"
# a file both Mates filled. For the planner the list knows today's version as the only one ever shipped; for
# the twin the list knows nothing
for m in nutrition twin; do echo "own,row" >> "$mates/$m/ref/grown.csv"; done
printf '%s  beasts/nutrition/ref/grown.csv\n' "$(sha256sum < "$app/beasts/nutrition/ref/grown.csv" | cut -d' ' -f1)" >> "$app/beasts/shipped.sha256"
# a file new in the box, which the list also knows in today's version only: a Mate that lacks it gets it
printf 'new in the box\n' > "$app/beasts/nutrition/ref/new.md"
printf '%s  beasts/nutrition/ref/new.md\n' "$(sha256sum < "$app/beasts/nutrition/ref/new.md" | cut -d' ' -f1)" >> "$app/beasts/shipped.sha256"
# and a file that differs from the box's by its line ends only: no change by the Mate
sed 's/$/\r/' "$app/template/.agents/skills/pdf/SKILL.md" > "$mates/nutrition/.agents/skills/pdf/SKILL.md"
for m in nutrition twin; do mate_commit "$m" "older files"; done
# and the repository's own list, made from git history: the oldest AGENTS.md there is one of its versions
cp "$mates/garden/AGENTS.md" "$run/garden_agents"
oldest="$(repo_env git -C "$here" log --format=%H --diff-filter=A -- template/AGENTS.md 2>/dev/null | tail -1)"
if [ -n "$oldest" ] && repo_env git -C "$here" show "$oldest:./template/AGENTS.md" > "$mates/garden/AGENTS.md" 2>/dev/null \
   && ! cmp -s "$mates/garden/AGENTS.md" "$app/template/AGENTS.md"; then
  history=1; mate_commit garden "an older AGENTS.md"
else
  history=0; cp "$run/garden_agents" "$mates/garden/AGENTS.md"
fi
language Español
for m in $all; do inbox "$m" > "$run/inbox_$m"; done
update
f="$mates/nutrition/$skill"
check "a file equal to a version the box once shipped counts as unchanged: replaced" \
  holds 'cmp -s "$f" "$app/template/$skill" && [ ! -e "$f.box" ]'
f="$mates/nutrition/ROLE.md"
check "the same for an old role on another program: replaced, the program stays" \
  holds 'has "$f" "- box version 2" && grep -q -x "Harness: vibe" "$f" && [ ! -e "$f.box" ]'
f="$mates/nutrition/ref/grown.csv"
check "a file the Mate filled, of which the box only ever shipped today's version: kept, nothing beside it" \
  holds 'has "$f" "own,row" && [ ! -e "$f.box" ]'
check "a file new in the box arrives in a Mate without a record" cmp -s "$mates/nutrition/ref/new.md" "$app/beasts/nutrition/ref/new.md"
check "other line ends are no change: nothing beside that file" [ ! -e "$mates/nutrition/.agents/skills/pdf/SKILL.md.box" ]
check "that Mate gets no message" [ -z "$(new_message nutrition)" ]
f="$mates/twin/ref/grown.csv"
check "the same file where the list knows nothing: kept, the box's version beside it" \
  holds 'has "$f" "own,row" && cmp -s "$f.box" "$app/beasts/twin/ref/grown.csv"'
f="$mates/twin/$skill"
check "a file that is in no list counts as the Mate's own: kept, the box's version beside it" \
  holds 'has "$f" "the Mate wrote itself" && cmp -s "$f.box" "$app/template/$skill"'
msg="$mates/twin/talk/inbox/$(new_message twin)"
check "and a message from the box names it, in the person's language (Español)" \
  holds '[ "$(head -1 "$msg")" = "From: box" ] && has "$msg" "- $skill (" && has "$msg" "La caja se ha actualizado."'
if [ "$history" = 1 ]; then
  f="$mates/garden/AGENTS.md"
  check "the repository's own list: the oldest AGENTS.md in git history (${oldest:0:7}) counts as unchanged, replaced" \
    holds 'cmp -s "$f" "$app/template/AGENTS.md" && [ ! -e "$f.box" ] && [ -z "$(new_message garden)" ]'
else
  echo "note  no older AGENTS.md could be read from git history: the repository's own list was not tried"
fi
for m in garden nutrition twin; do check "$m has a record again" has "$mates/$m/.den_files" "  AGENTS.md"; done
before="$(snapshot)"; update
check "a second run prints nothing and changes nothing" [ -z "$out" -a "$before" = "$(snapshot)" ]
language English
printf 'changed once more by the Mate\n' >> "$mates/twin/$skill"; mate_commit twin "wrap, again"
echo "box version 5" >> "$app/template/$skill"
inbox twin > "$run/inbox_twin"; update
check "the message in English" has "$mates/twin/talk/inbox/$(new_message twin)" "The box was updated."

echo "== a newer template, and a folder that cannot hold links"
echo "$((number + 1))" > "$app/template/.den_template"
echo "who eats" > "$mates/garden/work/household.md"; mate_commit garden "household"
# concierge: .claude/skills as a copy (as on a disk without links); one file of the copy changed by itself
rm "$mates/concierge/.claude/skills"; cp -r "$mates/concierge/.agents/skills" "$mates/concierge/.claude/skills"
echo "changed in the copy only" >> "$mates/concierge/.claude/skills/resume/SKILL.md"; mate_commit concierge "skills as a copy"
echo "box version 6" >> "$app/template/.agents/skills/tick/SKILL.md"
echo "box version 6" >> "$app/template/.agents/skills/resume/SKILL.md"
mkdir -p "$app/template/.agents/skills/fresher"; printf -- '---\nname: fresher\n---\nanother new skill\n' > "$app/template/.agents/skills/fresher/SKILL.md"
update
check "a raised number still arrives and moves the household file as before" \
  [ "$(cat "$mates/garden/.den_template")" = "$((number + 1))" -a -f "$mates/garden/guidance/household.md" -a ! -e "$mates/garden/work/household.md" ]
c="$mates/concierge"; s="$app/template/.agents/skills"
check "the copy of the skills follows: a replaced skill and a new one" \
  holds 'cmp -s "$c/.claude/skills/tick/SKILL.md" "$s/tick/SKILL.md" && cmp -s "$c/.claude/skills/fresher/SKILL.md" "$s/fresher/SKILL.md" && cmp -s "$c/.agents/skills/resume/SKILL.md" "$s/resume/SKILL.md"'
check "a file changed in the copy only is left as it is" has "$mates/concierge/.claude/skills/resume/SKILL.md" "changed in the copy only"
for m in $all; do check "$m: the memory is still untouched at the end" same_memory "$m"; done
before="$(snapshot)"; update
check "a last run prints nothing and changes nothing" [ -z "$out" -a "$before" = "$(snapshot)" ]

echo "== Mates made by the box as it was before the record existed, then one start of today's box"
# the box of that time comes out of git history, with its own den-spawn; today's box is the working tree.
# Another commit to take the old box from: DEN_OLD_BOX=<commit> bash tests/check_upgrade.sh <scratch folder>
intro="$(repo_env git -C "$here" log --format=%H -S--born -- bin/den-spawn 2>/dev/null | tail -1)"
old="${DEN_OLD_BOX:-${intro:+$intro^}}"
old="$(repo_env git -C "$here" rev-parse --short "${old:-HEAD}" 2>/dev/null)"
mkdir -p "$run/old" "$run/today" "$run/oldmates"
if [ -n "$old" ] && repo_env git -C "$here" archive "$old" bin template beasts 2>/dev/null | tar -x -C "$run/old" 2>/dev/null \
   && [ -x "$run/old/bin/den-spawn" ]; then
  cp -r "$here/bin" "$here/template" "$here/beasts" "$run/today/"
  find "$run/today" -name __pycache__ -prune -exec rm -rf {} +
  mates="$run/oldmates"; export DEN_BEASTS="$mates"
  for m in concierge nutrition; do DEN_APP="$run/old" PATH="$run/old/bin:$PATH" den-spawn "$m" opencode "$m" >/dev/null; done
  DEN_APP="$run/old" PATH="$run/old/bin:$PATH" den-spawn garden vibe "Plans the garden" >/dev/null
  cp "$mates/garden/ROLE.md" "$run/garden_role"
  oldtool="$(cd "$mates/nutrition" && find tools -type f -name '*.py' 2>/dev/null | sort | head -1)"
  if [ -n "$oldtool" ]; then echo "# the planner's own line" >> "$mates/nutrition/$oldtool"; mate_commit nutrition "my own tool"; fi
  export DEN_APP="$run/today" PATH="$run/today/bin:$PATH"
  language English; update
  current() {   # is this file of a Mate today's version of the box (line ends apart; the role apart from its program)?
    local src="$run/today/beasts/$1/$2"
    [ -f "$src" ] || src="$run/today/template/$2"
    cmp -s <(sed 's/\r$//; s/^Harness: .*/Harness: HARNESS/' "$mates/$1/$2") <(sed 's/\r$//' "$src")
  }
  stale=""
  for m in concierge garden nutrition; do
    while read -r _ rel; do
      if [ "$m/$rel" != "nutrition/$oldtool" ] && ! current "$m" "$rel"; then stale="$stale $m/$rel"; fi
    done < <(grep -v '^#' "$mates/$m/.den_files")
  done
  check "from the box at $old: every file of the box's that no Mate changed is today's version${stale:+ (not:$stale)}" [ -z "$stale" ]
  beside="$(cd "$mates" && find . -name '*.box' -not -path '*/.git/*' | sort | tr '\n' ' ')"
  check "nothing lies beside a file, except beside the tool the planner changed" [ -z "$beside" -o "$beside" = "./nutrition/$oldtool.box " ]
  if [ -n "$oldtool" ]; then check "the planner's own line is still in its tool" has "$mates/nutrition/$oldtool" "own line"; fi
  check "the role of the Mate the person asked for is untouched" cmp -s "$mates/garden/ROLE.md" "$run/garden_role"
  check "every Mate has a record now and nothing is left uncommitted" \
    holds '[ -f "$mates/concierge/.den_files" -a -f "$mates/garden/.den_files" -a -f "$mates/nutrition/.den_files" ] && [ -z "$(for m in "$mates"/*/; do git -C "$m" status --porcelain; done)" ]'
  before="$(snapshot)"; update
  check "a second start prints nothing and changes nothing" [ -z "$out" -a "$before" = "$(snapshot)" ]
else
  echo "note  the box of before could not be read from git history: this part was not tried"
fi

echo "== a planner that is lived in gets the list as a small program (ticket 18), from the box before it had one"
intro="$(repo_env git -C "$here" log --format=%H --diff-filter=A -- beasts/nutrition/tools/share.py 2>/dev/null | tail -1)"
old="$(repo_env git -C "$here" rev-parse --short "$([ -n "$intro" ] && echo "$intro^" || echo HEAD)" 2>/dev/null)"
mkdir -p "$run/before" "$run/now" "$run/stub"
if [ -n "$old" ] && repo_env git -C "$here" archive "$old" bin template beasts 2>/dev/null | tar -x -C "$run/before" && [ ! -e "$run/before/beasts/nutrition/tools/share.py" ]; then
  cp -r "$here/bin" "$here/template" "$here/beasts" "$run/now/"
  find "$run/now" -name __pycache__ -prune -exec rm -rf {} +
  # what den-serve says once the box runs the list
  printf '#!/bin/sh\ncase "$1" in list) cat "%s/serve" 2>/dev/null || echo "You have no small program yet." ;; add) echo "$2: it runs, /s/nutrition/$2/, $4: $3" > "%s/serve"; echo ready ;; esac\n' "$run" "$run" > "$run/stub/den-serve"
  chmod 755 "$run/stub/den-serve"
  for who in plain own; do
    export DEN_BEASTS="$run/planner_$who"; mates="$DEN_BEASTS"; mkdir -p "$mates"; d="$mates/nutrition"
    DEN_APP="$run/before" PATH="$run/before/bin:$PATH" den-spawn nutrition opencode nutrition >/dev/null
    mkdir -p "$d/work/2026-12-21_week"; cp "$d/ref/week.example.json" "$d/work/2026-12-21_week/week.json"
    ( cd "$d" && python3 tools/portions.py work/2026-12-21_week/week.json >/dev/null )
    if [ "$who" = own ]; then echo "# the planner's own line" >> "$d/tools/pages.py"; printf '\nOn Fridays there is fish.\n' >> "$d/ROLE.md"; fi
    mate_commit nutrition "a week"
    ( cd "$d" && find work -type f -print0 | sort -z | xargs -0 sha256sum ) > "$run/week_$who"
    inbox nutrition > "$run/inbox_nutrition"
    export DEN_APP="$run/now"; PATH="$run/now/bin:$PATH" update
    check "$who: every file of the week is as it was" holds '[ "$(cd "$d" && find work -type f -print0 | sort -z | xargs -0 sha256sum)" = "$(cat "$run/week_$who")" ]'
    check "$who: the two new tools are there" holds 'cmp -s "$d/tools/share.py" "$run/now/beasts/nutrition/tools/share.py" && cmp -s "$d/tools/shopping_app.py" "$run/now/beasts/nutrition/tools/shopping_app.py"'
    rm -f "$run/serve"
    said="$(cd "$d" && DEN_AGENT=nutrition PATH="$run/stub:$run/now/bin:$PATH" python3 tools/share.py work/2026-12-21_week 2>&1)"
    check "$who: the week from before gets the list of all, with the planner's tools as they are now" \
      holds 'grep -q "^The shopping list: /s/nutrition/shopping/$" <<< "$said" && cmp -s "$d/work/shopping-list/app.py" "$run/now/beasts/nutrition/tools/shopping_app.py"'
  done
  d="$run/planner_plain/nutrition"
  check "the planner that changed nothing has today's role, skills and pages, and no message" \
    holds 'grep -q "tools/share.py" "$d/ROLE.md" && grep -q "tools/share.py" "$d/.agents/skills/plan-week/SKILL.md" && cmp -s "$d/tools/pages.py" "$run/now/beasts/nutrition/tools/pages.py" && ! ls "$d"/talk/inbox/*.md >/dev/null 2>&1'
  d="$run/planner_own/nutrition"
  check "the planner that changed its role and its pages kept both, the box's versions lie beside them, one message names them" \
    holds 'grep -q "own line" "$d/tools/pages.py" && grep -q "On Fridays" "$d/ROLE.md" && cmp -s "$d/tools/pages.py.box" "$run/now/beasts/nutrition/tools/pages.py" && grep -q "tools/share.py" "$d/ROLE.md.box" && [ "$(ls "$d"/talk/inbox/*.md | wc -l)" = 1 ] && grep -q "ROLE.md.box" "$d"/talk/inbox/*.md && grep -q "tools/pages.py.box" "$d"/talk/inbox/*.md'
  check "and its new skills run the new tools all the same" has "$d/.agents/skills/plan-week/SKILL.md" "tools/share.py"
else
  echo "note  the box of before could not be read from git history: this part was not tried"
fi

echo "== template 4 to 5 (ticket 25): Mates made by the box with template 4, then one start of today's box"
# The box of before comes out of git history: the newest commit whose template still has the number 4. Three
# Mates are made by it. One stays as the box made it. One changed two of the box's files (the rules and a skill).
# One wrote a skill of its own under a name the box now uses for one of its three new skills (research).
four=""
for c in $(repo_env git -C "$here" log --format=%H -- template/.den_template 2>/dev/null); do      # each change of the number: the commit before it had the one before
  if [ "$(repo_env git -C "$here" show "$c^:./template/.den_template" 2>/dev/null | tr -d '[:space:]')" = 4 ]; then four="$(repo_env git -C "$here" rev-parse "$c^")"; break; fi
done
today_number="$(tr -d '[:space:]' < "$here/template/.den_template")"
mkdir -p "$run/four" "$run/five" "$run/fivemates"
if [ -n "$four" ] && [ "$today_number" = 5 ] && repo_env git -C "$here" archive "$four" bin template beasts 2>/dev/null | tar -x -C "$run/four" 2>/dev/null \
   && [ -x "$run/four/bin/den-spawn" ]; then
  cp -r "$here/bin" "$here/template" "$here/beasts" "$run/five/"
  find "$run/five" -name __pycache__ -prune -exec rm -rf {} +
  mates="$run/fivemates"; export DEN_BEASTS="$mates"
  fours="plain editor searcher concierge"
  DEN_APP="$run/four" PATH="$run/four/bin:$PATH" den-spawn plain opencode "Stays as the box made it" >/dev/null
  DEN_APP="$run/four" PATH="$run/four/bin:$PATH" den-spawn editor claude "Changes the box's rules" >/dev/null
  DEN_APP="$run/four" PATH="$run/four/bin:$PATH" den-spawn searcher vibe "Has a research skill of its own" >/dev/null
  DEN_APP="$run/four" PATH="$run/four/bin:$PATH" den-spawn concierge opencode "concierge" >/dev/null
  check "the Mates of before have template 4, six skills of the box and none of the three new ones" \
    holds '[ "$(cat "$mates/plain/.den_template")" = 4 ] && [ "$(ls "$mates/plain/.agents/skills" | wc -l)" = 6 ] && [ ! -e "$mates/plain/.agents/skills/research" -a ! -e "$mates/plain/.agents/skills/skill" -a ! -e "$mates/plain/.agents/skills/learn-from" ]'
  for m in $fours; do
    d="$mates/$m"
    echo "state of $m" >> "$d/STATE.md"; echo "likes tea" >> "$d/guidance/person.md"
    mkdir -p "$d/guidance/field" "$d/work/2026-01-01_thing" "$d/.agents/skills/own"
    echo "What do I want to ask?" > "$d/guidance/field/README.md"; echo "- a rule [1]" > "$d/guidance/field/notes.md"
    echo "result" > "$d/work/2026-01-01_thing/result.txt"
    printf -- '---\nname: own\ndescription: A skill of its own. Use when asked.\n---\n1. own step\n' > "$d/.agents/skills/own/SKILL.md"
    mate_commit "$m" "memory"
  done
  echo "- the editor's own rule" >> "$mates/editor/AGENTS.md"
  echo "9. the editor's own step" >> "$mates/editor/.agents/skills/ground/SKILL.md"; mate_commit editor "my own rules"
  mkdir -p "$mates/searcher/.agents/skills/research"
  printf -- '---\nname: research\ndescription: My own way to look things up. Use when asked.\n---\n1. my own research\n' > "$mates/searcher/.agents/skills/research/SKILL.md"
  mate_commit searcher "my own research"
  own_of() { ( cd "$mates/$1" && find STATE.md MASTERPLAN.md DECISIONS.md TODOLIST.md guidance work talk/outbox .agents/skills/own -type f -print0 | sort -z | xargs -0 sha256sum ); }
  for m in $fours; do own_of "$m" > "$run/own_$m"; inbox "$m" > "$run/inbox_$m"; done
  export DEN_APP="$run/five" PATH="$run/five/bin:$PATH"
  language English; update
  t="$run/five/template"; k=".agents/skills"
  for m in $fours; do
    check "$m: template 5, and the three new skills of the box are laid (skill, learn-from)" \
      holds '[ "$(cat "$mates/$m/.den_template")" = 5 ] && cmp -s "$mates/$m/$k/skill/SKILL.md" "$t/$k/skill/SKILL.md" && cmp -s "$mates/$m/$k/learn-from/SKILL.md" "$t/$k/learn-from/SKILL.md"'
    check "$m: the skills the box changed are today's (tick, resume), and what is its own is untouched" \
      holds 'cmp -s "$mates/$m/$k/tick/SKILL.md" "$t/$k/tick/SKILL.md" && cmp -s "$mates/$m/$k/resume/SKILL.md" "$t/$k/resume/SKILL.md" && [ "$(own_of "$m")" = "$(cat "$run/own_$m")" ]'
    check "$m: Claude Code's link to the skills is still a link, and a new skill is seen through it" \
      holds '[ -L "$mates/$m/.claude/skills" ] && cmp -s "$mates/$m/.claude/skills/learn-from/SKILL.md" "$t/$k/learn-from/SKILL.md" && [ -f "$mates/$m/.claude/skills/own/SKILL.md" ]'
  done
  check "the Mate that changed nothing has today's rules, research and ground, nothing beside any file, and no message" \
    holds 'cmp -s "$mates/plain/AGENTS.md" "$t/AGENTS.md" && cmp -s "$mates/plain/$k/research/SKILL.md" "$t/$k/research/SKILL.md" && cmp -s "$mates/plain/$k/ground/SKILL.md" "$t/$k/ground/SKILL.md" && [ -z "$(cd "$mates/plain" && find . -name "*.box" -not -path "./.git/*")" ] && [ -z "$(new_message plain)" ]'
  f="$mates/editor/AGENTS.md"; g="$mates/editor/$k/ground/SKILL.md"
  check "the Mate that changed the rules and a skill kept both, and the box's versions lie beside them" \
    holds 'has "$f" "the editor'"'"'s own rule" && cmp -s "$f.box" "$t/AGENTS.md" && has "$g" "the editor'"'"'s own step" && cmp -s "$g.box" "$t/$k/ground/SKILL.md"'
  msg="$mates/editor/talk/inbox/$(new_message editor)"
  check "one message from the box names both files, and its research skill is today's" \
    holds '[ "$(new_message editor | grep -c .)" = 1 ] && [ "$(head -1 "$msg")" = "From: box" ] && has "$msg" "- AGENTS.md (" && has "$msg" "- $k/ground/SKILL.md (" && cmp -s "$mates/editor/$k/research/SKILL.md" "$t/$k/research/SKILL.md"'
  f="$mates/searcher/$k/research/SKILL.md"
  check "a skill of the Mate's own under a name the box now uses (research) stays the Mate's own, and the box's skill lies beside it" \
    holds 'has "$f" "my own research" && hasnt "$f" "den-skills web" && cmp -s "$f.box" "$t/$k/research/SKILL.md"'
  msg="$mates/searcher/talk/inbox/$(new_message searcher)"
  check "one message from the box tells that Mate so, naming the file; its rules are today's" \
    holds '[ "$(new_message searcher | grep -c .)" = 1 ] && [ "$(head -1 "$msg")" = "From: box" ] && has "$msg" "- $k/research/SKILL.md (the box'"'"'s version: $k/research/SKILL.md.box)" && cmp -s "$mates/searcher/AGENTS.md" "$t/AGENTS.md"'
  check "the concierge keeps its own skill spawn beside the box's twelve" \
    holds '[ -f "$mates/concierge/$k/spawn/SKILL.md" ] && [ "$(ls "$mates/concierge/$k" | wc -l)" = 14 ]'
  check "nothing is left uncommitted in any of them" holds '[ -z "$(for m in "$mates"/*/; do git -C "$m" status --porcelain; done)" ]'
  before="$(snapshot)"; update
  check "a second start prints nothing and changes nothing" [ -z "$out" -a "$before" = "$(snapshot)" ]
else
  echo "note  the box with template 4 could not be read from git history, or today's template is not 5: this part was not tried"
fi

echo "== the list of shipped versions in the repository"
if repo_env git -C "$here" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  if DEN_APP="$here" repo_env "$here/bin/den-upgrade-beasts" --shipped 2>/dev/null | cmp -s - "$here/beasts/shipped.sha256"; then
    echo "note  beasts/shipped.sha256 holds every version in git history ($(grep -c -v '^#' "$here/beasts/shipped.sha256") versions)"
  else
    echo "note  beasts/shipped.sha256 is not current with git history. Run: bash apps/den/pack.sh --shipped"
  fi
else
  echo "note  not in a git repository: beasts/shipped.sha256 was not compared with the history"
fi
echo "check_upgrade: $n checks, $failed failed"
[ "$failed" = 0 ]
