---
name: learn-from
description: Take over what another Mate has learned, a field of knowledge or a skill of its own. Use when the person asks you to look at what another Mate learned, or to learn from it.
---
1. You need the other Mate's name. `den-team` lists the Mates of the box. If you cannot tell which one the
   person means, ask them (`AGENTS.md`, "When you need the person's answer") and stop.
2. Run `den-skills from <mate>`. It prints what that Mate has learned: its fields and its own skills, one line
   each. If it prints a line that begins with `not taken:` (that Mate is retired, is not here, or is you), tell
   the person what the line says, and stop.
3. Choose what the person asked for. If the list does not have it, or you cannot tell which one they mean, tell
   the person what the list has, ask which one, and stop.
4. Take it: `den-skills from <mate> field <name>` or `den-skills from <mate> skill <name>`. The command copies it
   into your folder and writes into it where it came from and when. It changes nothing in the other Mate. If it
   prints `not taken:`, tell the person what the line says, and stop. Never copy by hand from another Mate's
   folder, and never take its `guidance/person.md` or anything of its `talk/`.
5. Read what you took: for a field `guidance/<name>/README.md` and `guidance/<name>/notes.md`, for a skill
   `.agents/skills/<name>/SKILL.md`. If the skill runs programs, or fetches or sends anything, you say so to the
   person in step 7.
6. Commit: `git add -A && git commit -m "learned from <mate>: <name>"`.
7. Answer the person: what you took and from whom, and in one sentence what you can do or answer now. From now
   on, before you answer a question in a field you took, read its `notes.md` and name the source.
