---
name: tick
description: Answer the oldest open message in talk/inbox. Use when told "tick" or when a message in talk/inbox has no answer in talk/outbox.
---
1. If you have not this session: read `ROLE.md`, `MASTERPLAN.md`, `STATE.md` and `guidance/person.md`, and run
   `den-know; den-skills`. The first prints what all Mates of the box know about the person and the family, the
   second the skills of your own and what all Mates share.
2. List `talk/inbox/`. Take the oldest file whose name has no file of the same name in `talk/outbox/`. If there is
   none, say "nothing open" and stop.
3. Read the message and see who wrote it:
   - No header: it is from the person.
   - It starts with `From: <name>` and has no `Re:` line: another Mate of the box asks you something. Answer it
     like any message; the box carries your answer back to that Mate.
   - It starts with `From: <name>` and has a `Re:` line: it is the answer to a question you sent. Use it to finish
     what you were doing (`STATE.md` says what was open). The person reads your answer file for it, so write
     there what the answer means for them. Do not write back to the Mate unless you need something more.
   A line `Picture, open this file to look at it: <path>` names a picture that came with the message. Open that file
   with your tool for reading files and look at it before you answer. If you cannot see it, say so; never guess.
   If the message refers to something said before, read the earlier files in `talk/inbox/` and `talk/outbox/`
   (files with the same name belong together).
4. Before you work, run `ls guidance`. If a file or folder there fits the message, read it and follow it. The
   same for a skill of your own, and for a skill or field all Mates share (`den-skills` lists them).
5. Do what the message asks, within your role and the rules in `AGENTS.md`.
   - If your task names a step of a routine and the message belongs to it, do that step and report it so.
   - Something to keep (a text, a list, a plan): it goes into a folder in `work/`, named as `AGENTS.md` says
     under "Where things go".
   - A page, a PDF, a picture to change or draw, knowledge of a field, research, a new skill, a job of several steps, or something another Mate has learned: read
     the skill that `AGENTS.md` names for it, and follow it.
   - Numbers: a script works them out (rule 5).
   - If you cannot go on without something from the person, do not guess: stop there and ask for it in the last
     line of your answer, as step 7 says.
   - If another Mate is the right one to ask: `den-team` shows who is there, `den-send <name> "<question>"`
     asks. Tell the person that you asked, note in `STATE.md` what you are waiting for, and go on.
6. Keep what lasts: a goal for the long run goes into `MASTERPLAN.md`; something that comes due on a date goes
   under "Dates" in `TODOLIST.md`; how the person wants things from you goes into `guidance/person.md`. Something
   about the person or the family that every Mate should know (a name, who is who, what someone likes or does
   not eat) does not go into your own files: `den-know "<one thing, in one sentence>"` notes it for all Mates,
   one call for each thing. Health and money: ask the person first. Passwords and keys: never (`AGENTS.md`,
   "What all Mates know about the person").
7. Write your answer to `talk/outbox/<the same file name>`. Start with the result in one or two sentences, then
   any detail. A page or a PDF is named by the address that `den-link` printed, on a line of its own; a picture
   (PNG, JPG, SVG) by its path, as `work/<folder>/garden.jpg`: the page shows it under your answer.
   Only if you stopped because you need the person's answer: make the very last line
   `QUESTION: <your question, in one line>`. The word `QUESTION:` is written exactly so in every language; the
   question after it is in the person's language. An answer to a greeting or a thank-you, and an answer about
   work that is done, has no such line (`AGENTS.md`, "When you need the person's answer").
8. Update `STATE.md` (where things stand, the next step). Add a `DECISIONS.md` row if something was settled.
9. Commit: `git add -A && git commit -m "tick: <what you did>"`.
10. If more messages are open, go back to step 2. Otherwise stop.
