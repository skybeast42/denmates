---
name: research
description: Look into a question on the web and answer with the sources. Use when the person asks you to research, look into or find out something, and when the skill ground sends you here.
---
1. Say the question back in one sentence. It is the first line of your answer. If you cannot tell what the
   person wants to know, ask them (`AGENTS.md`, "When you need the person's answer") and stop.
2. Run `den-skills web`. It prints one line that begins with `search: yes` or `search: no`.
   - `search: yes`: search the web with your program's own search tool, for the question's main words.
   - `search: no`, or your search fails or is cancelled: do not try it again, and do not guess. Work from the
     addresses and texts the person gave you. If they gave none, ask them for two or three addresses, as in
     step 1, and stop.
   The second line of your answer says how you worked: "I searched the web." or "I could not search the web
   here. I read the pages you gave me." After `search: no`, add the sentence the command printed for the person.
3. Choose at least three sources that do not copy each other. The office, the law or the maker comes before the
   newspaper. No forum, no shop. Two pages with the same text count as one. If the person's addresses are all
   you have, take those and say how many they were.
4. Choose the work folder (`AGENTS.md`, "Where things go"). Take one source at a time: open its address with
   your program's tool for reading a page (without one: `curl -sL "<address>" | head -c 30000`) and read it.
   Add it to `sources.md` in the work folder: its number, its address, who publishes it, its date ("no date" if
   the page names none), the day you read it (`date +%F`), and in one to three lines what it says about the
   question. A page that does not open: note "could not be read" and take another one.
5. Compare the sources. Write down where they agree and where they disagree: a number, a date, a rule. Never
   choose one of them in silence: say which source is the office or the maker, and which is newer.
6. Write `result.md` in the work folder: the question; how you worked (step 2); the answer in a few sentences,
   each fact with its source's number like `[2]`; "Where the sources disagree"; "Not found"; the sources with
   address and date. Numbers you work out come from a script (rule 5).
7. Answer the person with the same, in short: the question, how you worked, the answer with the sources'
   numbers, where the sources disagree, and the list of sources with address and date. If the person wants to
   keep it as knowledge, follow `.agents/skills/ground/SKILL.md`: its step 3 takes these sources.
