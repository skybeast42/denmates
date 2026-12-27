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
| `me` | `{who, name, kind, admin, place, models, internet, sees, doors, new, messages, used}`: the person at this device and its frame. `used`: how many of today's `messages` are used up: what it wrote and what its Mates asked other persons' Mates, or how often its Mates ran, whichever is more. `keeps`: for how many days the admin can read what stood in a window that a child emptied |
| `reads` | the names of those who can read everything here (the admin): for the line "... can read along". `[]` for the admin |
| `persons` | `[{who, name, kind, place}]`: the signs in the picture. A Mate's address begins with its person's `place`: `@Mia/schule` |
| `others` | `[{name, works}]`: the Mates of the others that this person sees, and whether they work. The animal follows from the name. `[]` where the frame says `sees: "own"`, and for the admin, who has every Mate in `agents` |
| `wishes` | `[{id, who, name, harness, job, at}]`: new Mates that Mates asked for and that wait for the admin's word: for the admin all, else the person's own |
| `know` | `{count, stamp}`: how many notes this person's Mates have between them; `know.stamp` and `skills.stamp` change when something changed that `/api/know`, `/api/shared` give this person |
| `settings.language`, `settings.look` | the person's own, else the box's |
| `agents[]` | as before, with `door`, `seen`, `pages`, `common`, `instead`, `talks` in each |

| In `agents[]` | What |
|---|---|
| `common` | true: one of the family's own Mates (the planner). Everybody writes to it and reads what is said there: the page says so. Everybody has it in `agents`; only its talk, and its pages where `pages` is `family`, are open to others than the admin |
| `talks` | the addresses of the Mates it writes to now and that write to it, of those this person may know. One that is seen and not in it has a door that is closed, or this one has. `[]` for others than the admin in a `common` one |
| `instead` | null, or `{harness, model}`: what it runs on, since what it is set to (`harness`, `mine`) is not in its person's frame. `model: ""`: the service's own choice |
| `state` | two more: `frame`: nothing that its frame names is offered here, so it does not run; `day`: a message waits, since the person's messages of today are used up. Tomorrow, by the box's clock, it goes on by itself, or at once when the admin gives more |

The admin gets the whole state as before; in `retired` also `earlier`, how many conversations are kept of that Mate. **Another person gets only** `me`, `reads`, `persons`, `others`, `wishes`, `settings` (these two), `version`,
`keeper`, `min_window`, `skills`, `know`, `agents`, `retired` and `grapevine` of its own Mates, and
`models: {claude, vibe, opencode: {title, list, names}}`: what it may choose for a Mate (`""`: the service's own choice). Its `agents` have no
`paid`, no `waits_free` and no `last.usd`. There are no `harnesses`, `costs`, `keys`, `network`, `update`.

## A time for playing (ticket 45)

What a page counts as is `game`, `learn` or `other`. Its Mate says it in the page's head, `<meta name="den-kind" content="game">`; a page without that
mark counts as a game when it has a script and a child's Mate made it, else as `other`. The admin's word for a page stands above the mark. Only a
game has a time that ends, that of whoever plays it. What a child learns with is counted too, without an end, so that the admin sees how long it was.

| Address | Who | Request | Answer |
|---|---|---|---|
| `GET /m/<Mate>/<game>` | whoever may open the page | | a game for somebody with a time for playing, and what a child plays or learns with: 302 to `/?play=<that address>`; the page then shows the game in a frame. Else as before |
| `GET /api/play?page=<address>` | the same | | `{mate, file, title, kind, mine, each, day, left, by, src}`. `left`: seconds, null: nothing ends it. `by`: what ends it, `game` or `day`. `src`: the frame's address, missing when nothing is left; with `left` null too, nothing is counted: open the address itself. `mine`: this person can write to that Mate |
| `POST /api/play` | the same | `{page, secs}`: so many seconds it could be seen since the last time, every ten seconds and when it goes out of sight | `{left, by}`. No more is counted than went by |
| `POST /api/agents/<Mate>/kind` | the admin | `{file, kind}`, as in `pages`; `kind` null: as its Mate marked it | `{ok, pages}`; 400 `kind`; 404 |

In a family `GET /api/agents/<Mate>/pages` says of each page `as`, what it counts as; for the admin `marked`, what it would count as without the admin's word; and of a game,
for somebody with a time for playing, `left` and `by`. A game's address answers in a frame only, and only while the page around it says that it is played.
What a game keeps with `localStorage` it also hands to the page around it, `postMessage({den: "keep", hash})`, which lays it behind the address the next time.

## A person's own Mates

`/api/agents/<Mate>/talk`, `files`, `skills`, `message`, `harness`, `model`, `start`, `stop`, `retire`, `restore`, `delete` as at the end, for the
person whose Mate it is and for the admin; `talk` and `message` of a `common` Mate for everybody who has signed in. Each person has a concierge of its own, made with the person. `harness` and `model` outside the person's frame: 403 `frame`, `which: "models"`.
`GET /api/grapevine`: what the person's own Mates asked and were asked, also by other persons' Mates; the admin gets all. `closed: true`: the answer did not go back, since the two do not write to each other any more; the person whose Mate asked gets no word of it here either.
In `skills`, `from: "all"` are the things that this person's Mates share, and `from: "family"` those of the whole family. `GET /api/agents/<Mate>/pages`: also for the others when `pages` is `family`.

`POST .../message` answers `{ok, id}`; with `held: true` the day is used up and the message waits outside of the Mate's folder (its pictures lie there already); 429 `day`: 20 of this person wait already, this one is not taken; 413 `large`: too long to wait.

In `talk`, beside what is named at the end:

| Key | What |
|---|---|
| `by` | the name of who wrote it, when that is not the person the Mate belongs to: in a `common` Mate always, else the admin. For everybody who reads the talk. The box puts it there, and above the message as the Mate reads it, whatever was typed: nothing is sent in somebody else's name |
| `held` | true: it waits for the next day |
| `wish`, `yes` | with `from: "box"`: the admin's answer to the wish for a new Mate of this name. `q` is written for the Mate, in English: the page says it in its own words |

A child that begins a new conversation (`.../anew`) empties its window as a grown-up does, and the box keeps what stood there for `me.keeps` days, for the admin alone.
It goes earlier when the admin empties that window or the Mate is deleted, which a child cannot do for good (403, `admin`). For the admin `talk` then has `earlier`: `[{id, at, n}]`, the newest first: when the window was
emptied, in seconds, and how many messages stood in it.

| Address | Who | Request | Answer |
|---|---|---|---|
| `GET /api/agents/<Mate>/earlier?id=` | the admin | | `{id, at, n, talk, sent}`, as `talk` had it. Of each picture `path` is its name here (null: it was not kept) and `named` the path it had; 404 |
| `GET /api/agents/<Mate>/earlier?id=&picture=<path>` | the admin | | the picture itself; 404 |

| Address | Request | Answer |
|---|---|---|
| `POST /api/agents/<Mate>/settings` | any of `door` (`all`, `mine`, `none`), `seen` (true, false), `pages` (`me`, `family`) | `{ok, door, seen, pages}`. 403 `frame`, `which: "doors"`: further than the frame; 409 `seen`: a Mate that talks to every other one cannot be hidden; 400 `what` |

What counts is the narrower of `door` and `me.doors` (for the admin: the person's `doors` in `/api/family`). Two Mates write to each other when neither door is `none`, and those of two persons when both are `all`.
With both doors open a Mate can be written to by one whose person `sees` only its own: that one's list does not name it, but whoever knows its name reaches it.

## What the Mates know

| Address | Request | Answer |
|---|---|---|
| `GET /api/know` | the admin: `?who=<who>` for another person, or `p0` for the family's own Mates | `{entries: [{id, when, who, text, level, can}], left_out, where, max, stamp, who}` |
| `POST /api/know` | `{add, level}`; `{id, text}`; `{id, remove: true}`; `{id, to: <level>}`: from now on those know it. The admin: also `who` | the same with `ok`, for `add` also `added`; or with `error`: `gone` 409, `what` 400, `admin` 403 (not this person's to change), `long`, `secret`, `empty` 400, `busy` 503, `write` 500 |
| `GET /api/shared` | the admin: `?who=` | `{items: [{kind, name, what, by, on, level, can}], where, who}` |
| `POST /api/shared` | `{kind, name, remove: true, level}`. The admin: also `who` | the same with `ok` or `error` |

`level`: `all` (every Mate of the family), `mine` (the Mates of one person; where a note of a Mate goes, and one that is added without a level), or a Mate's address (that one alone). In `/api/shared` only the first two.
`can`: may this person change it: of what is known to all only what it gave there itself, the admin everything. `who` of an entry: the bare name of the Mate that noted it; a person's `place` for what a person gave to all, or the admin wrote for somebody
else's Mates; "" for the person's own word (and at `all` for what the box does not name: it is from before the family).

## The family (the admin)

| Address | Request | Answer |
|---|---|---|
| `GET /api/family` | | `{persons: {p1: {name, kind, admin, place, pin, used, <frame>}}, out: [{who, name}], left: [names]}`. `pin`: has it one. `left`: Mates that could not be moved to their person yet; tried again at each start |
| `POST /api/family/add` | `{name, kind, pin, <frame>}`; the first time also `admin: {name, pin}` | `{ok, who, left}`; the first time also the cookie: whoever adds the first person is the admin and is signed in. It can take half a minute: runs that go are ended first |
| `POST /api/family/<who>/change` | any of `name`, `kind`, `<frame>` | `{ok}` and what `GET` answers |
| `POST /api/family/<who>/pin` | `{pin}` | the same. Signs out every device of that person; the admin's own device goes on |
| `POST /api/family/<who>/remove` | `{}` | the same. Its folder stays, its Mates rest; added again under its name it is back with them |
| `POST /api/family/<who>/more` | `{minutes}`, 1 to 240 | the same. So many more minutes for playing, today: for the day, and for each game. `GET` says in `play_more` how many were given today, in `played` how many were played (minutes). `spent`, in seconds: `{play, learn, pages: [{mate, title, kind, secs}], week: {play, learn}}`, today and in seven days with today |
| `POST /api/family/wish` | `{id, yes}` | `{ok}`: the Mate is made (it takes a second or two), or not; the one that asked is told. 404 `wish`: not there any more; 409 `taken`: the person has one of that name meanwhile, only no is left; 500 `keeper` |

`<frame>`, each part by itself; what is not sent begins as the table says (`FRAME` in `den.py`):

| Part | Values | Grown-up | Child |
|---|---|---|---|
| `models` | a list of `"<claude, vibe or opencode>:<model>"`; nothing behind the colon: the service's own choice; an empty list: every one | `[]` | `[]` |
| `internet` | true, false | true | false |
| `signin` | `box` (the sign-in the box holds), `own` | `box` | `box` |
| `sees` | `all`, `own` | `all` | `own` |
| `doors` | `all`, `mine`, `none`: how far its Mates' doors open at most | `all` | `mine` |
| `new` | new Mates made by its Mates: `no`; `ask` (a wish; the admin's own need not ask); or a number from 1 to 100: so many the person can have, its concierge and the retired ones among them | `ask` | `ask` |
| `messages` | a day; 0: no limit. It holds for the messages and for the runs, each by itself: a question to another Mate and its answer are up to two more runs | 0 | 40 |
| `words` | the admin's words, at most 4000 letters: handed to each of its Mates at a fresh start and when they change | | |
| `short` | true, false: its Mates answer in at most three short, simple sentences. Told like `words`. A Mate of the whole family answers those so for whom it is set | false | true |
| `aloud` | true, false: the page reads the new answers of its Mates out, with the browser's voice. Also in the person's own `me` of `/api/state`. Nothing of it reaches a Mate | false | true |
| `play` | minutes a day for all games that Mates made, 0 to 1440; 0: no limit. Also in the person's own `me`, with `played` (minutes of today) | 0 | 30 |
| `play_each` | minutes for each game, and anew for each version of it; 0: no limit. Also in `me` | 0 | 3 |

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

One person's `/api/state` has `apart`: `""` where the Mates' runs are kept from the sign-ins and keys; else why not: `closed`, `keeper`.

In a family all of these are the admin's, but for the first row and what is named above; `/api/know` and `/api/shared` are there as above. `{ok}`: `{"ok": true}`.

| Address | Request | Answer |
|---|---|---|
| `GET /`, `/index.html`, `/icon.svg`, `/favicon.ico`, `/fonts/<file>` | | the page and its parts; everybody |
| `GET /api/agents/<Mate>/talk` | | `{talk: [{id, q, a, ask, from, re, at, done, pics, shows}], sent, open, mate}`. `pics`: the pictures that came with the message, `shows`: those below `work/` that its answer names, each `{path, mark}`; left out where there is none. `mate.eyes`: can its model see a picture (true, false, null: not known) |
| `GET /api/agents/<Mate>/picture?path=` | | the picture itself, from `talk/pictures/` or `work/`; 404 for anything else. `mark` behind it (`&v=`) lets the browser keep it |
| `GET /api/agents/<Mate>/files?path=` | | `{path, entries}` or `{path, text}`; `error`: `outside`, `not found` |
| `GET /api/agents/<Mate>/pages`, `/skills` | | `{pages: [{file, folder, first, kind, url, title}]}`, `{skills, fields}` |
| `POST /api/agents/<Mate>/message`, `/harness`, `/model`, `/start`, `/stop` | `{text, pictures}`, `{harness}`, `{model}` (`""`: its service's), `{}` | `{ok}`, for a message with `id`. `pictures`: up to four in base64, PNG, JPEG, WebP or GIF, 1.8 MB each; one of the two may be missing. `pictures` as `error`: 400 or 413, `why` (`many`, `large`, `kind`) and `n`, which one. A Mate that is away: `away` (`moving`, `retired`, `deleted`) |
| `POST /api/box/look`, `/renew` | `{}`, `{now}` | the box's own version. `{ok, box}`; `{ok}` and it begins, or 409 with `error`: `working` (`names`: the Mates at work; with `now: true` their runs are ended), `none`, `busy`. `box`, also in `/api/state`: `{version, own, looked, step, problem, failed, newer, way, news}`. `step`: `look`, `fetch`, `start`; `way`: `button` or `installer`; `failed`: a version that did not come up; `problem`: `look`, `net`, `sum`, `broken`, `disk`, `image`, `none`, `start` |
| `POST /api/agents/<Mate>/halt` | `{}` | `{ok, was}`: ends the run that is going; its messages, and what the person wrote meanwhile, are answered with one line of the box, so nothing of it begins again. Between two runs the message that waits is answered so. `was`: there was something to stop. `still`: it has not ended yet, and will. Whoever may write to the Mate may do it. `/stop` is something else, the pause |
| `POST /api/agents/<Mate>/anew` | `{notes: true or false}` | `{ok}`: a new conversation. The messages and answers are gone, with them the history of the Mate's folder and the records of its runs, and with `notes` what the Mate noted for itself; what it made stays, and so does another Mate's question that waits for its answer. A run that goes is ended first. Else `code`: `running`, `busy`, `left`. What stood in a child's window is kept for the admin when the child empties it (see "A person's own Mates"); 403 `admin` for a child that says `notes: true` |
| `POST /api/agents/<Mate>/retire`, `/restore`, `/delete` | `{}`; to delete `{name, where: "here"` or `"archive"}` | `{ok}`, with `already` when it was done before; else `code` |
| `GET /api/grapevine?n=` | | `{exchanges, more, max_hops, stamp}` |
| `GET`, `POST /api/know` | `{add}`, `{id, text}` or `{id, remove}` | `{entries, left_out, where, max, stamp}` |
| `GET`, `POST /api/shared` | `{kind, name, remove}` | `{items, where}` |
| `GET /api/report` | | `{text}` |
| `POST /api/settings` | any of `daily_cap_usd`, `language`, `look`, `aloud` (new answers are read out; a family has it in each frame), `refresh_tokens`, `opencode_websearch`, `claude_model`, `vibe_model`, `opencode_model` | the settings |
| `POST /api/keys`, `/api/update`, `/api/test/<program>` | `{<key's name>: value}`, `{}`, `{}` | `{ok}`; what came of it stands in the state |
| `GET /api/login/<program>`; `POST` there, and `/input`, `/stop` | `{mode, provider}`; `{text}` or `{key}`; `{}` | `{screen, urls, alive, code}`; `{ok}`. `<program>`: also `tailscale`, with `{hostname}` |
| `POST /api/network/tailscale/https`, `/off` | `{}` | `{ok}` |
| `GET /design/<file>` | | the mockups; not in the image |

## What the page would still like

| Wish | Why |
|---|---|
| The language of a refusal | the page has words for every code in `API.md`; a code it does not know reads "that did not work". New codes: name them here |
| A sign-in of a person's own (`signin: "own"`) | nothing on the page sets it: there is no way yet to sign in for somebody (`/api/login/<program>` is the box's own). With `?who=p3` there the row could come |
| `GET /api/who` with `last` | the person this device was signed in as before, so that its door stands first. Only when the cookie says it; without a cookie nothing |
| The doors of the others | `others[]` says nothing about how far a door is open. The page draws a tunnel only where `talks` of one's own Mates names the other, and else a closed door without any |
| A wish written on the page | the page leads to one's own concierge with the sentence begun; the Mate asks for it (`den-spawn`). An address of its own is not needed |
