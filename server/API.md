<!-- Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later -->
# The server's addresses, for whoever builds the page

What a family (ticket 29) adds, what of the rest behaves otherwise there, and at the end the rest. In a box with one person every
address answers as in 0.4.1; of the new ones only `POST /api/family/add` is there. Who may use which address says the table `MAY` in `den.py`.

**Answers** carry facts and short codes, no sentence: the page has the words. What went wrong is in `error`. Each POST needs
`Content-Type: application/json` and `X-Den: 1`. The cookie `den` is set and read by the box; a script does not see it.

## Who is asking

| Code | `error` | What the page does |
|---|---|---|
| 401 | `signin` | nobody has signed in on this device, or a new PIN signed it out: ask `/api/who`, show the doors |
| 403 | `admin` | the admin alone may do that |
| 413 | `large` | more than ten million letters, or ten thousand at an address for everybody |
| 404 | `no such agent`, `not found` | not there, or not this person's: the box does not say which |

An address below `/m/` that is opened without having signed in leads to `/?then=<address>`. Sign in, or find that `/api/state` answers
(a link from another program brings no cookie the first time), then go to `then`, only if it begins with `/m/`.

| Address | Who | Request | Answer |
|---|---|---|---|
| `GET /api/who` | everybody | | `{persons: [{who, name, kind}]}`, in the order they came. 404 in a box with one person |
| `POST /api/signin` | everybody | `{who, pin}` | `{ok}` and the cookie. 403 `pin` with `left` (tries before the next wait) and `secs` (the wait that begins now, 0: none); 429 `wait` with `secs` |
| `POST /api/signout` | everybody | `{}` | `{ok}` |
| `POST /api/me` | each person | `{language, look}`, one or both | `{ok}`. In a family use this, not `/api/settings`: that sets the box's own, which holds until a person has chosen |

`who` is `p1`, `p2` ...; `p0` is the family itself and stands in no list of doors. `kind`: `adult`, `child`, `family`.

## The state (`GET /api/state`)

Everybody in a family gets, beside what is named below:

| Key | What |
|---|---|
| `me` | `{who, name, kind, admin, place, models, internet, sees, doors, new, messages}`: the person at this device and its frame |
| `reads` | the names of those who can read everything here (the admin): for the line "... can read along". `[]` for the admin |
| `persons` | `[{who, name, kind, place}]`: the signs in the picture. A Mate's address begins with its person's `place`: `@Mia/schule` |
| `others` | `[{name, works}]`: the Mates of the others that this person sees, and whether they work. The animal follows from the name. `[]` where the frame says `sees: "own"`, and for the admin, who has every Mate in `agents` |
| `settings.language`, `settings.look` | the person's own, else the box's |
| `agents[]` | as before, with `door`, `seen`, `pages` in each |

The admin gets the whole state as before. **Another person gets only** `me`, `reads`, `persons`, `others`, `settings` (these two), `version`,
`keeper`, `min_window`, `skills.box`, `agents`, `retired` and `grapevine` of its own Mates, and
`models: {claude, vibe, opencode: {title, list, names}}`: what it may choose for a Mate (`""`: the service's own choice). Its `agents` have no
`paid`, no `waits_free` and no `last.usd`, and `agents/<Mate>/skills` does not say who shared a thing. There are no `harnesses`, `costs`, `keys`, `network`, `update`, `know`.

## A person's own Mates

`/api/agents/<Mate>/talk`, `files`, `skills`, `message`, `harness`, `model`, `start`, `stop`, `retire`, `restore`, `delete` as at the end, for the
person whose Mate it is and for the admin. The family's own Mates (concierge, nutrition) are nobody's but the admin's here. `harness` and `model` outside the person's frame: 403 `frame`, `which: "models"`.
`GET /api/grapevine`: between the person's own Mates; the admin gets all. `GET /api/agents/<Mate>/pages`: also for the others when `pages` is `family`.

| Address | Request | Answer |
|---|---|---|
| `POST /api/agents/<Mate>/settings` | any of `door` (`all`, `mine`, `none`), `seen` (true, false), `pages` (`me`, `family`) | `{ok, door, seen, pages}`. 403 `frame`, `which: "doors"`: further than the frame; 409 `seen`: a Mate that talks to every other one cannot be hidden; 400 `what` |

What counts is the narrower of `door` and `me.doors` (for the admin: the person's `doors` in `/api/family`).

## The family (the admin)

| Address | Request | Answer |
|---|---|---|
| `GET /api/family` | | `{persons: {p1: {name, kind, admin, place, pin, <frame>}}, out: [{who, name}], left: [names]}`. `pin`: has it one. `left`: Mates that could not be moved to their person yet; tried again at each start |
| `POST /api/family/add` | `{name, kind, pin, <frame>}`; the first time also `admin: {name, pin}` | `{ok, who, left}`; the first time also the cookie: whoever adds the first person is the admin and is signed in. It can take half a minute: runs that go are ended first |
| `POST /api/family/<who>/change` | any of `name`, `kind`, `<frame>` | `{ok}` and what `GET` answers |
| `POST /api/family/<who>/pin` | `{pin}` | the same. Signs out every device of that person; the admin's own device goes on |
| `POST /api/family/<who>/remove` | `{}` | the same. Its folder stays, its Mates rest; added again under its name it is back with them |

`<frame>`, each part by itself; what is not sent begins as the table says (`FRAME` in `den.py`):

| Part | Values | Grown-up | Child |
|---|---|---|---|
| `models` | a list of `"<claude, vibe or opencode>:<model>"`; nothing behind the colon: the service's own choice; an empty list: every one | `[]` | `[]` |
| `internet` | true, false | true | false |
| `signin` | `box` (the sign-in the box holds), `own` | `box` | `box` |
| `sees` | `all`, `own` | `all` | `own` |
| `doors` | `all`, `mine`, `none`: how far its Mates' doors open at most | `all` | `mine` |
| `new` | new Mates: `no`, `ask`, or a number from 1 to 100 | `ask` | `ask` |
| `messages` | a day; 0: no limit | 0 | 40 |
| `words` | the admin's words, at most 4000 letters | | |

| `error` | Code | When |
|---|---|---|
| `name`, `pin`, `kind` | 400 | none that can be used; a PIN has 4 to 6 digits. At the first person `whose` says which: `p1` the admin, `p2` the new one |
| `frame` | 400 | `which` part has no value that it can have; nothing was changed |
| `taken` | 409 | somebody here has that name |
| `who` / `stays` | 404 / 403 | there is no such person / the admin and the family itself are not taken out |
| `none`, `closed` | 409 | a family cannot be set up here: this computer has no way to keep the persons apart / nobody but its owner can enter the folder DENMATES |
| `link` | 409 | `mate`: its folder is a link to another place |
| `running` / `busy` | 503 / 409 | `mate`: its run could not be ended / the step is under way, or a Mate is being put away |
| `keeper` | 500 | the part of the box that makes the person refused; the box's log says why |

After every refusal the box is as it was. `POST /api/password` is not there in a family, and an old page password does nothing.

## A Mate's pages (`/m/<Mate>/...`)

In a family the box answers with an address that holds a key for this device and this Mate, `/m/~<key>/<Mate>/...`: link to `/m/<Mate>/...` as
before and let the browser follow. The page runs in a sandbox without an address of its own: ticks and what is typed last until it is closed or
loaded again, scripts of the kind `module` and typefaces from files do not load, and it reaches nothing of the box.

## The rest, as in a box with one person

In a family all of these are the admin's, but for the first row and what is named above. `{ok}`: `{"ok": true}`.

| Address | Request | Answer |
|---|---|---|
| `GET /`, `/index.html`, `/icon.svg`, `/favicon.ico`, `/fonts/<file>` | | the page and its parts; everybody |
| `GET /api/agents/<Mate>/talk` | | `{talk: [{id, q, a, ask, from, re, at, done}], sent, open, mate}` |
| `GET /api/agents/<Mate>/files?path=` | | `{path, entries}` or `{path, text}`; `error`: `outside`, `not found` |
| `GET /api/agents/<Mate>/pages`, `/skills` | | `{pages: [{file, folder, first, kind, url, title}]}`, `{skills, fields}` |
| `POST /api/agents/<Mate>/message`, `/harness`, `/model`, `/start`, `/stop` | `{text}`, `{harness}`, `{model}` (`""`: its service's), `{}` | `{ok}`, for a message with `id`. A Mate that is away: `away` (`moving`, `retired`, `deleted`) |
| `POST /api/agents/<Mate>/retire`, `/restore`, `/delete` | `{}`; to delete `{name, where: "here"` or `"archive"}` | `{ok}`, with `already` when it was done before; else `code` |
| `GET /api/grapevine?n=` | | `{exchanges, more, max_hops, stamp}` |
| `GET`, `POST /api/know` | `{add}`, `{id, text}` or `{id, remove}` | `{entries, left_out, where, max, stamp}` |
| `GET`, `POST /api/shared` | `{kind, name, remove}` | `{items, where}` |
| `GET /api/report` | | `{text}` |
| `POST /api/settings` | any of `daily_cap_usd`, `language`, `look`, `refresh_tokens`, `opencode_websearch`, `claude_model`, `vibe_model`, `opencode_model` | the settings |
| `POST /api/keys`, `/api/update`, `/api/test/<program>` | `{<key's name>: value}`, `{}`, `{}` | `{ok}`; what came of it stands in the state |
| `GET /api/login/<program>`; `POST` there, and `/input`, `/stop` | `{mode, provider}`; `{text}` or `{key}`; `{}` | `{screen, urls, alive, code}`; `{ok}`. `<program>`: also `tailscale`, with `{hostname}` |
| `POST /api/network/tailscale/https`, `/off` | `{}` | `{ok}` |
| `GET /design/<file>` | | the mockups; not in the image |
