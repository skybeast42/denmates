---
name: ground
description: Become knowledgeable in one field from sources, so that later answers say where they come from. Use when the person asks you to become the expert for a field or to read up on something for good.
---
1. You need to know what the person wants to be able to ask you. When their message says it, go on. When it does
   not, ask this one question and stop until they answer: "What do you want to be able to ask me?"
   Then name the field yourself, one short word in small letters, and tell the person nothing about that name.
   Write what they want to ask, in their words, at the top of `guidance/<field>/README.md`.
2. Find three to five good sources: an office, a law, a standard reference, the maker's manual. Not a forum, not
   a shop. Texts the person gave you come first. For the rest follow steps 2 and 3 of
   `.agents/skills/research/SKILL.md`: they say how you search, and what you do when you cannot search the web.
3. Take one source at a time:
   - read it and save its text as `guidance/<field>/sources/<number>_<name>.txt`;
   - add a row to `guidance/<field>/sources.md`: the number, what it is, where it comes from, the date you read
     it, which part you read;
   - write what it says for the person's goal into `guidance/<field>/notes.md`, one rule per line, each ending
     with its source number like `[2]`;
   - commit.
4. Keep `notes.md` under two pages. End it with a list "Not covered" and, where the field has one, a line "Who
   decides" (a doctor, a lawyer, an office).
5. Check yourself: write three questions the person would ask and answer each from `notes.md` alone, with its
   source. Show them to the person and ask whether they are right.
6. From then on: before you answer a question in this field, read `guidance/<field>/notes.md`. Name the source
   in your answer. If the notes do not cover it, say so and offer to read more.
