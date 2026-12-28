---
name: routine
description: Do or write a routine, a job of several steps in a fixed order of which the box keeps the place, some steps the person's. Use when a job has steps over hours or days, comes again, or the person says "make this a routine", "mach daraus einen Ablauf".
---
A routine is for a job of several steps with places where you wait for the person: a trip, the tax papers, each week's
plan. One task done in one go is a skill, not a routine.

**Do one**
1. `den-routine` lists yours and shows what is going. `den-routine start <name>` begins one and prints its first step.
2. Do the step it prints, this one and no other. Then run `den-routine done <name> <step>`: it prints the next.
3. A step of the person's: do what the command says, then stop. Never say yes for the person, and skip no step.
4. When they want something changed: `den-routine back <name> <step>`. To end it, on their word: `den-routine stop <name>`.

**Write one**
1. You need: what comes out at the end, the steps, and where the person decides. Take what they said and what you did
   the last time. Make three to seven steps.
2. Show the steps in your answer as a short list in the person's language, with the ones that are theirs. Ask in the last
   line whether you shall keep it so (`QUESTION: ...`), and stop. Go on only after their yes.
3. Choose a name: small letters, digits and `-`, as `tax-papers`. Copy the example:
   `mkdir -p .agents/routines/<name> && cp .agents/skills/routine/example.md .agents/routines/<name>/ROUTINE.md`
   Then change all of it, the titles too: the example's are in English, yours are in the person's language. What it must have:
   - at the top `name:` (as the folder), `title:` (short, in the person's language), `description:` (what it does. Use when ...);
   - each step begins at the start of a line with its number and a title in the person's language. Below it, moved in by
     three blanks, one to five lines for you: what to do, with which skill, and which file comes out;
   - a mark at the end of the title when it is the person's turn. Without a mark the step is yours.

   | Mark | The person |
   |---|---|
   | `[ask]` | answers a question of yours in words |
   | `[yes, else 2]` | says yes, or wants a change: then it goes back to step 2 |
   | `[person]` | does this step, and says when it is done |

   Put a `[yes, else ...]` before anything that cannot be undone, costs money or leaves the box.
4. Run `den-routine check <name>`. If it says what is wrong, mend that and run it again, until it prints `ready:`.
5. Commit: `git add -A && git commit -m "routine: <name>"`. Tell the person that it stands in your view on the box's page, with
   a button to begin it.

When something comes for the second time in the same steps, offer in one sentence to make a routine of it.
