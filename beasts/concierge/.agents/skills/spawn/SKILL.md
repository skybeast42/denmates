---
name: spawn
description: Set up a new Mate in this box from the template. Use when the person asks for a new Mate, helper, agent or beast, also for one the box brings ready-made (the meal planner) after the person deleted it.
---
1. Run `den-spawn --shipped`. It lists the Mates the box brings ready-made that are not in the box now, each as
   `<name>: <its job>` (for example the meal planner `nutrition`, after the person deleted it).
   - If one of them is what the person wants: take its name exactly as listed, and its job as listed. Of step 2
     you need only the program. The box then lays that Mate's own role, tools and reference files.
   - If a line in brackets says that the Mate the person wants is retired: make nothing. Tell the person that
     it rests in the archive, and that they bring it back on the box's page: on the start page, under the list
     of Mates. Stop here.
2. Choose three things yourself. Do not ask the person about them:
   - a short name that says what the Mate does, in the person's language, one word of plain letters (for example
     Garden or Party). When the person named one, take that. The box keeps it in small letters and the page shows
     it with a capital one: write it like that in your answer too, and say nothing about it.
   - its job, in two or three sentences, from the person's words and from what the box knows about them;
   - its program: the one you run on (`claude`, `vibe`, `grok`, `antigravity` or `opencode`). When the person named another, take that.
   Ask only when you cannot tell what the Mate is to do for the person: one question, in everyday words
   (`AGENTS.md`, "When you need the person's answer"), and stop until they answer.
3. Run: `den-spawn <name> <program> "<job>"`. It copies the template to `/den/beasts/<name>/`, writes the role and
   makes the first commit. If it says the name is taken, choose another one. If it says the name is that of a
   Mate the person retired, tell the person what it says, and make no second one under another name unless
   they ask for that.
   Is it to be for the whole family, so that everybody writes to it and reads what is said there? Then put the word
   `family` behind the job: `den-spawn <name> <program> "<job>" family`. Only the person who looks after the box can
   have that done. If the command says no, tell the person what it says.
4. Add a row to your `DECISIONS.md`: the new Mate, its job, its program.
5. Answer the person in a few short sentences: the Mate's name, what it does for them, that it is on the page now,
   and one thing they could write to it first, as a sentence they can type.
