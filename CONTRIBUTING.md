# Taking part

Denmates is made by a few people and their AI helpers, for fun. Whoever likes it is welcome to work on it.

## Good first things

- **A Mate for the library.** A folder in `beasts/` with a `ROLE.md`: who it is, what it does, what it needs from the person. `beasts/nutrition/` is the example. Try it in your own box first: ask your concierge for it, and take the folder it made.
- **A language.** Every text of the page stands in `server/static/index.html` under one key in four languages. A fifth is one more table. Write as you would say it to a friend; the jokes are yours, not a translation.
- **An animal.** Each Mate has one, drawn as a small SVG in the page.
- **Your computer.** Tell us how the installation went, above all on a Mac or on Windows: which system, what you saw, what you expected.

For anything larger, open an issue first and say what you have in mind. That saves you work we cannot take.

## How

1. `DEVELOPING.md` says where things lie and how to start the box from this folder.
2. Match what is there: the standard library in Python, no build step for the page, plain words in the texts.
3. `bash tests/run_checks.sh <empty folder>` runs every check that needs no Docker, in about two minutes. All must be without a fault. A new rule gets a check, and the check is seen to fail once without the rule.
4. Sign your commits off: `git commit -s`.

## The sign-off

The line `Signed-off-by: Your Name <you@example.org>` at the end of a commit says that you may give this work under the licence of the file it changes, as the Developer Certificate of Origin puts it: https://developercertificate.org. You keep your rights in it. There is nothing else to sign.

A new source file begins with the line `SPDX-License-Identifier: AGPL-3.0-or-later`. Files in `template/` and `beasts/` are under MIT-0 (`LICENSE-MATES`), so that a Mate's folder belongs to its person without a condition.

## A hole in the box

If you find a way in, or a way for a Mate to reach what it should not, please do not open an issue. Report it on this repository's page under "Security", so that it can be mended before everybody knows it.
