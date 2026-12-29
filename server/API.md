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

An address below `/m/` or `/s/` that is opened without having signed in leads to `/?then=<address>`. Sign in, or find that `/api/state` answers
(a link from another program brings no cookie the first time), then go to `then`, only if it begins with `/m/` or `/s/`.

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
| `others` | `[{name, works}]`: the Mates of the others that this person sees, and whether they work. The animal follows from the name. `[]` where the frame says `sees: "own"`, and for the admin, who has every Mate in `agents`. One that is open to this person stands in `agents` and not here |
| `asked` | `[{id, who, mate, name, q, pics, at}]`: messages that wait for this person's yes, the oldest first: who wrote, to which Mate, in which conversation it stands (`name`), the words and the pictures (as `pics` in `talk`, below `name`) |
| `wishes` | `[{id, who, name, harness, job, at}]`: new Mates that Mates asked for and that wait for the admin's word: for the admin all, else the person's own |
| `know` | `{count, stamp}`: how many notes this person's Mates have between them; `know.stamp` and `skills.stamp` change when something changed that `/api/know`, `/api/shared` give this person |
| `settings.language`, `settings.look` | the person's own, else the box's |
| `agents[]` | as before, with `door`, `seen`, `pages`, `common`, `instead`, `talks` in each |

| In `agents[]` | What |
|---|---|
| `lets`, `whole`, `guests`; `how`, `of`, `asked` | who else may write to it, and what of that it is to this person: "A Mate opened to others", below |
| `common` | true: one of the family's own Mates (the planner). Everybody writes to it and reads what is said there: the page says so. Everybody has it in `agents`; only its talk, and its pages where `pages` is `family`, are open to others than the admin |
| `talks` | the addresses of the Mates it writes to now and that write to it, of those this person may know. One that is seen and not in it has a door that is closed, or this one has. `[]` for others than the admin in a `common` one |
| `instead` | null, or `{harness, model}`: what it runs on, since what it is set to (`harness`, `mine`) is not in its person's frame: on its own program if it can be, the model set for the service first, then the first of the service's list. Worked out anew for each run; what the Mate is set to stays, and holds again when the frame names it. `model: ""`: the service's own choice |
| `state` | two more: `frame`: nothing that its frame names is offered here, so it does not run; `day`: a message waits, since the person's messages of today are used up. Tomorrow, by the box's clock, it goes on by itself, or at once when the admin gives more |

The admin gets the whole state as before; in `retired` also `earlier`, how many conversations are kept of that Mate. **Another person gets only** `me`, `reads`, `persons`, `others`, `wishes`, `asked`, `settings` (these two), `version`,
`keeper`, `min_window`, `skills`, `know`, `agents`, `retired` and `grapevine` of its own Mates (in `agents` also those of others that are open to it), and
`models: {claude, vibe, grok, antigravity, opencode: {title, list, names}}`: what it may choose for a Mate (`""`: the service's own choice); Grok and Antigravity once somebody has signed in there. Its `agents` have no
`paid`, no `waits_free` and no `last.usd`. There are no `harnesses`, `costs`, `keys`, `network`, `update`.

## A time for playing (ticket 45)

What a page counts as is `game`, `learn` or `other`. Its Mate says it in the page's head, `<meta name="den-kind" content="game">`; a page without that
mark counts as a game when it has a script and a child's Mate made it, else as `other`. The admin's word for a page stands above the mark. Only a
game has a time that ends, that of whoever plays it. What a child learns with is counted too, without an end, so that the admin sees how long it was.

| Address | Who | Request | Answer |
|---|---|---|---|
| `GET /m/<Mate>/<game>` | whoever may open the page | | a game for somebody with a time for playing, and what a child plays or learns with: 302 to `/?play=<that address>`; the page then shows the game in a frame. Else as before |
| `GET /api/play?page=<address>` | the same | | `{mate, file, title, kind, mine, each, day, left, by, src}`. `left`: seconds, null: nothing ends it. `by`: what ends it, `game` or `day`. `src`: the frame's address, missing when nothing is left; with `left` null too, nothing is counted: open the address itself. `mine`: this person can write to that Mate |
| both, for a small program | | its address, `/s/<Mate>/<name>/` | the same; `file` is `/<name>`. 409 `stopped`: it does not run now, so there is no `src` |
| `POST /api/play` | the same | `{page, secs}`: so many seconds it could be seen since the last time, every ten seconds and when it goes out of sight | `{left, by}`. No more is counted than went by |
| `POST /api/agents/<Mate>/kind` | the admin | `{file, kind}`, as in `pages` or in `programs` (`/liste`); `kind` null: as its Mate marked it | `{ok, pages, programs}`; 400 `kind`; 404 |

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
| `POST /api/agents/<Mate>/settings` | any of `door` (`all`, `mine`, `none`), `seen` (true, false), `pages` (`me`, `family`), `lets`, `whole` (the next part) | `{ok, door, seen, pages, lets, whole}`. 403 `frame`, `which: "doors"`: further than the frame; 409 `seen`: a Mate that talks to every other one cannot be hidden; 400 `what` |

What counts is the narrower of `door` and `me.doors` (for the admin: the person's `doors` in `/api/family`). Two Mates write to each other when neither door is `none`, and those of two persons when both are `all`.
With both doors open a Mate can be written to by one whose person `sees` only its own: that one's list does not name it, but whoever knows its name reaches it.

## A Mate opened to others (ticket 46)

A person's own Mate is that person's alone, and a Mate of the family is everybody's: so it is until somebody says otherwise. Who may write to it says `lets`, in `/settings`: an object of `all` and of
persons (`p3`), each `no`, `ask` (each message waits for a yes) or `write`; what is said for a person holds above `all`, and `null` for a person takes it back. Of a `common` Mate `ask` and `write` only, and the admin sets it. The admin
and the person whose Mate it is need no leave (400 `what`). Everybody may open a Mate of their own, whatever the frame. What waited when it changes goes to the Mate where they may write now, and has a no where they may not any more.

**A room.** Whoever writes to somebody else's Mate does it in a room of its own there. Its address is the Mate's with the writer's sign behind it, `@Tom/garten~p3`, and it is used wherever a Mate's address is: `talk`, `picture`, `message`, `halt`, `anew`, `pages`, `/m/@Tom/garten~p3/...`.
For whom it is, these six; the person whose Mate it is, and the admin, `talk`, `picture` and `pages`, and the admin also `earlier` and `kind`; nobody anything else. Every other name and every other person: 404, in the same words.
In a room lies what the Mate is, has learned and has made (its role, `.agents/`, `guidance/` without `person.md`, `work/`, and for the planner its tools), brought up to date before each run; not what its person and it said to each other, its history, its notes (`STATE.md`, `MASTERPLAN.md`,
`TODOLIST.md`, `DECISIONS.md`), what it alone was told or what its person's Mates know. What the Mate changes in the room stays in the room. Files over 5 MB, and more than 50 MB or 3,000 files, do not come along; the Mate is told.
Why a conversation of its own for each who writes: one that ran with the connections of the owner's account, or in a wider frame, holds what this person is not to be told, and a run that goes on with it, or reads it in the folder, can be talked into telling it. And what
a run for somebody else could write into the Mate's own folder, the next run of its owner would read, with the owner's connections.

| In `agents[]` | For whom | What |
|---|---|---|
| `lets`, `whole` | whose Mate it is, and the admin | as set. `{}` and false for the others |
| `guests` | the same | the persons who have a room there: `["p3"]` |
| `how` | the others | `write` or `ask`; also in a `common` Mate |
| `of`, `whole` | for whom the room is | whose Mate it is; true: this person may read the Mate's whole conversation with `GET /api/agents/<Mate>/talk`, and write nothing into it |
| `asked` | the others | how many of this person's messages wait there for a yes |

The entry of a room has the room's address as `name` and what goes on in the room (`state`, `now`, `question`, `open`, `busy`); of the Mate itself only its `job`, its program and whether it is paused. `persons` has the one whose Mate it is, also for somebody who `sees` only its own.

| Address | Who | Request | Answer |
|---|---|---|---|
| `POST .../message` to one that asks | the others | as ever | `{ok, id, asked: true}`: it waits, no run begins and nothing is counted. 429 `asked`: five of this person wait there already; 413 `large`: more than 10,000 letters, for somebody has to read it |
| `POST /api/asked` | whose Mate it is; of a `common` one the admin | `{id, yes}`, with a yes also `always: true`: this person may write from now on, and all that waits of it goes | `{ok}`. With the yes it is as if the message had been written then: it has a new `id`, counts for its writer's day, and waits (`held`) where that is used up. 404 `asked`: there is none, or it is somebody else's to answer; 409 `busy` |
| `POST /api/agents/<Mate>/give` | the admin | `{}`: one of the admin's own becomes the whole family's | `{ok, name}`, its new address. Its conversation, its history, its notes, what it alone was told and the rooms there are gone. 404: not one of the admin's own; 403 `keeper`: a concierge; 409 `taken`: the family has one of that name; 409 `busy`; 503 `running` |

In `talk`: `asked`: `waits` or `no`, with `a` null. In a room everybody who reads it sees that, in a `common` Mate only whoever wrote it and the admin. The Mate never sees a message that got a no; the last ten of them stand there. In a room `by` is always there.
A new Mate for the whole family: the admin tells the concierge so (`den-spawn <name> <program> "<job>" family`, which is refused to every other person's Mates).

**What another person's Mate asks** (`den-send`, both doors open) is answered in such a room too, in that of the person whose Mate asks, also where the Mate is not open to that person. The answer goes back in the Mate's own name, and `/api/grapevine` shows both as from Mate to Mate.
The person whose Mate was asked, and the admin, read it in the room (`guests`); whoever's Mate asked only when the Mate is open to them. What a Mate of the family asks has a room of the family's, `@Tom/garten~p0`, which is in `guests` as `p0`. Closed doors: no run begins for what waits there.
Without a room, in the conversation itself: what the admin's Mates ask, since the admin reads and writes there anyway, and what a Mate of the family is asked.

**In which frame a run in a room goes** (`NARROWER` in `den.py`, for every part of the frame below):

| Part | Of the owner's and the writer's holds | So |
|---|---|---|
| `models` | what stands in both; where one of the two has every one, the other's. The Mate's own model if it is in it, else the first that is offered | nothing in both: no run, `state` says `frame` |
| `internet` | true only when both have it | the room has a user of its own in the system, so it takes the internet from no other run and gets it from none |
| `programs_internet` | false | no small program runs in a room |
| `signin` | `box` only when both have `box` | nobody's own sign-in is lent, and the box's not to somebody who is to have its own: else no run |
| `sees`, `doors`, `new` | `own`, `none`, `no` | from a room the Mate sees no other, writes to none, learns from none, makes none, and notes nothing for the others |
| `messages` | the writer's | its messages, and the runs for them, count for its day alone |
| `words` | both | the Mate is told the admin's words on the one and on the other |
| `short`, `aloud`, `speak` | the writer's | for that is who reads and hears it |
| `play`, `play_each` | the writer's | they hold for whoever plays, whoever's Mate made the game. A page with a script that is made in a child's room counts as a game |
| the connections of an account (mail, calendar, files) | never | they are in no frame: only the admin's Mates have them, in the admin's own conversation |

A Mate of the family has one conversation, which everybody reads, and runs in the family's own frame (`p0`), as before: the admin sets it, and nobody's connections are in it. What the admin writes to somebody else's Mate stands in that person's own conversation, as before.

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
| `models` | a list of `"<claude, vibe, grok, antigravity or opencode>:<model>"`; nothing behind the colon: the service's own choice; an empty list: every one | `[]` | `[]` |
| `internet` | true, false | true | false |
| `programs_internet` | true, false: do the small programs that this person's Mates made reach the internet. By itself, whatever `internet` says of the Mates. When it changes, the running ones of this person end and begin anew | true | true |
| `signin` | `box` (the sign-in the box holds), `own` | `box` | `box` |
| `sees` | `all`, `own` | `all` | `own` |
| `doors` | `all`, `mine`, `none`: how far its Mates' doors open at most | `all` | `mine` |
| `new` | new Mates made by its Mates: `no`; `ask` (a wish; the admin's own need not ask); or a number from 1 to 100: so many the person can have, its concierge and the retired ones among them | `ask` | `ask` |
| `messages` | a day; 0: no limit. It holds for the messages and for the runs, each by itself: a question to another Mate and its answer are up to two more runs | 0 | 40 |
| `words` | the admin's words, at most 4000 letters: handed to each of its Mates at a fresh start and when they change | | |
| `short` | true, false: its Mates answer in at most three short, simple sentences. Told like `words`. A Mate of the whole family answers those so for whom it is set | false | true |
| `aloud` | true, false: the page reads the new answers of its Mates out, with the browser's voice. Also in the person's own `me` of `/api/state`. Nothing of it reaches a Mate | false | true |
| `speak` | true, false: the page shows the microphone for speaking in place of typing. Also in the person's own `me`. Nothing of it reaches a Mate | true | true |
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

## Small programs that a Mate made (`/s/<Mate>/<name>/...`, ticket 18)

A Mate writes one and tells the box (`den-serve`); the box keeps it running and hands on to it what is asked at its address. All of this is there in a box with one person too.

| Address | Who | Request | Answer |
|---|---|---|---|
| `GET /api/agents/<Mate>/pages` | whoever may open the pages | | beside `pages` also `programs: [{name, what, title, url, file, path, state}]`. `what`: what it is for, in the Mate's words. `url`: link to it as it is. `path`: its file, for the Mate's person. `file`: its name for `/kind`. In a family also `as`, for the admin `marked`, and of a game `left` and `by`, as for a page. In a room: `[]` |
| `GET /api/agents/<Mate>/program?name=` | the person whose Mate it is, and the admin | | one of them, with `out`: its last output, up to 20,000 letters, for a program that runs or stands as failed; `""`: it printed nothing. 404 |
| `POST /api/agents/<Mate>/program` | the same | `{name, do: "start"` or `"stop"}`; `start` begins a running one anew | `{ok, program}`, as `GET` has it. It ends before the answer comes, which takes up to a few seconds; begun it is `starts`: ask again. 400 `what`; 404; 503 `running`: it did not end in time |
| `GET /api/made` | everybody who has signed in | | `{made: [{mate, programs, pages}]}`: all there is to open for this person, by Mate, those that have nothing left out. A room of this person's (`@Tom/garten~p3`) stands there by itself. It looks through every folder: ask when somebody opens that view, not with the state |

| `state` | What |
|---|---|
| `runs` | it answers |
| `starts` | it was begun and does not listen yet |
| `waits` | it fell, and is begun again after 5, 30 and 120 seconds |
| `failed` | it fell once more after that: it stays so, also when the box starts again, until its Mate or the person starts it. Its Mate got a message |
| `stopped` | its Mate or its person stopped it |

In `talk` that message to the Mate has `from: "box"` and `program`, its name; `q` is written for the Mate, in English: the page says it in its own words.

**Its address.** `GET /s/<Mate>/<name>/...` leads to `/s/~<key>/<Mate>/<name>/...`, a key for this device, this Mate and this one program, and there every method goes to the program: link to `/s/<Mate>/<name>/`, never to the address with the key. Somebody who opens it while it does not run is sent to `/?view=gemacht`:
the view of all there is to open (`/api/made`). A game, and what a child learns with, leads to `/?play=<that address>`, as with a page; `/api/play` gives the frame's address.
It is shown in a sandbox, may send forms, and reaches its own address and no other. After a restart of the box its key is dead: what it asks is answered with 503 until the small programs had their time to begin, then with 401 and `X-Den-Again: 1`, and a line that the box lays into its page then loads it anew; in a frame it says `postMessage({den: "again"})` to the page around it, which has to ask `/api/play` for a new `src`.
What the box itself answers there: 401 `key`; 404 `not found`; 411 `length`, 413 `large` (over 10 MB); 503 `stopped`, `silent` (it runs and does not answer), `busy` (24 requests at once), with `Retry-After`; 502 `answer`.

**What the program gets**: the path below its address, the body, what the browser says of the kind of answer and content it wants (`SERVE_ON` in `den.py`), and four lines that only the box writes: `X-Den-Who` (`p2`; in a box with one person `p1`; `p0`: nobody, the box looks at the first page itself),
`X-Den-Name` (as in an address: `M%C3%AFa`), `X-Den-Admin`, `X-Den-Child` (`1` or `0`). No cookie, no password, no key. Of its answer `SERVE_BACK` comes back, and `Location` when it stays within its address.

## The rest, as in a box with one person

One person's `/api/state` has `apart`: `""` where the Mates' runs are kept from the sign-ins and keys; else why not: `closed`, `keeper`.

In a family all of these are the admin's, but for the first row and what is named above; `/api/know` and `/api/shared` are there as above. `{ok}`: `{"ok": true}`.

| Address | Request | Answer |
|---|---|---|
| `GET /`, `/index.html`, `/icon.svg`, `/favicon.ico`, `/fonts/<file>` | | the page and its parts; everybody |
| `GET /api/agents/<Mate>/talk` | | `{talk: [{id, q, a, ask, from, re, at, done, pics, shows}], sent, open, mate}`. `pics`: the pictures that came with the message, `shows`: those below `work/` that its answer names, each `{path, mark}`; left out where there is none, and one that the box cannot show (yet: until the run has ended a program may keep it to itself). `mate.eyes`: can its model see a picture (true, false, null: not known) |
| `GET /api/agents/<Mate>/picture?path=` | | the picture itself, from `talk/pictures/` or `work/`; 404 for anything else. `mark` behind it (`&v=`) lets the browser keep it |
| `GET /api/agents/<Mate>/files?path=` | | `{path, entries}` or `{path, text}`; `error`: `outside`, `not found` |
| `GET /api/agents/<Mate>/pages`, `/skills` | | `{pages: [{file, folder, first, kind, url, title}], programs}` (the part before this one), `{skills, fields, routines}` (routines: the part on them) |
| `POST /api/agents/<Mate>/message`, `/harness`, `/model`, `/start`, `/stop` | `{text, pictures}`, `{harness}`, `{model}` (`""`: its service's), `{}` | `{ok}`, for a message with `id`. `pictures`: up to four in base64, PNG, JPEG, WebP or GIF, 1.8 MB each; one of the two may be missing. `pictures` as `error`: 400 or 413, `why` (`many`, `large`, `kind`) and `n`, which one. A Mate that is away: `away` (`moving`, `retired`, `deleted`) |
| `POST /api/box/look`, `/renew` | `{}`, `{now}` | the box's own version. `{ok, box}`; `{ok}` and it begins, or 409 with `error`: `working` (`names`: the Mates at work; with `now: true` their runs are ended), `none`, `busy`. `box`, also in `/api/state`: `{version, own, looked, step, problem, failed, newer, way, news}`. `step`: `look`, `fetch`, `start`; `way`: `button` or `installer`; `failed`: a version that did not come up; `problem`: `look`, `net`, `sum`, `broken`, `disk`, `image`, `none`, `start` |
| `GET /api/agents/<Mate>/routines`, `POST /api/agents/<Mate>/routine` | the part on routines | |
| `POST /api/agents/<Mate>/halt` | `{}` | `{ok, was}`: ends the run that is going; its messages, and what the person wrote meanwhile, are answered with one line of the box, so nothing of it begins again. Between two runs the message that waits is answered so. `was`: there was something to stop. `still`: it has not ended yet, and will. Whoever may write to the Mate may do it. `/stop` is something else, the pause |
| `POST /api/agents/<Mate>/anew` | `{notes: true or false}` | `{ok}`: a new conversation. The messages and answers are gone, with them the history of the Mate's folder and the records of its runs, and with `notes` what the Mate noted for itself; what it made stays, and so does another Mate's question that waits for its answer. A run that goes is ended first. Else `code`: `running`, `busy`, `left`. What stood in a child's window is kept for the admin when the child empties it (see "A person's own Mates"); 403 `admin` for a child that says `notes: true` |
| `POST /api/agents/<Mate>/retire`, `/restore`, `/delete` | `{}`; to delete `{name, where: "here"` or `"archive"}` | `{ok}`, with `already` when it was done before; else `code` |
| `GET /api/grapevine?n=` | | `{exchanges, more, max_hops, stamp}` |
| `GET`, `POST /api/know` | `{add}`, `{id, text}` or `{id, remove}` | `{entries, left_out, where, max, stamp}` |
| `GET`, `POST /api/shared` | `{kind, name, remove}` | `{items, where}` |
| `GET /api/report` | | `{text}` |
| `POST /api/settings` | any of `daily_cap_usd`, `language`, `look`, `aloud` (new answers are read out; a family has it in each frame), `refresh_tokens`, `opencode_websearch`, `claude_model`, `vibe_model`, `opencode_model` | the settings |
| `POST /api/keys`, `/api/update`, `/api/test/<program>` | `{<key's name>: value}`, `{}`, `{}` | `{ok}`; what came of it stands in the state |
| `GET /api/login/<program>`; `POST` there, and `/input`, `/stop` | `{mode}`; `{text}` or `{key}`; `{}` | `{screen, urls, alive, code}`; `{ok}`. `<program>`: also `tailscale`, with `{hostname}` |
| `POST /api/login/opencode/part` | `{id}` of `opencode.before` | `{ok}`: a connection of an earlier version is taken away |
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

## Routines: jobs of several steps

A routine is a file of the Mate, `.agents/routines/<name>/ROUTINE.md`; where one stands lies in `talk/routines.json` of its folder. `bin/den-routine` holds the form of both and says what each step is; a Mate reports a step with it. The page calls it "Ablauf" in German. Whoever may write to the Mate may use the addresses, in a room too; whoever has to ask first may not (403, `ask`).

| | | |
|---|---|---|
| `GET /api/agents/<Mate>/routines` | | `{routines: [{name, title, what, ready, last, steps: [{title, kind}]}]}`: those the Mate has. `ready`: its file can be used. `last`: when one of it ended last, in seconds. `kind`: whose turn a step is: `""` the Mate's; `ask`, `yes`, `person` the person's (an answer in words; a yes, or a change; it does something itself) |
| `POST /api/agents/<Mate>/routine` | `{do: "start", name, text}` | begins one. `text`: what then stands in the conversation as the person's words |
| | `{do: "yes", name, at, text}` | the step `at`, which is the person's, is done. 409, `step`: it does not stand there (any more) |
| | `{do: "go", name}` | sends a Mate on that stands still at a step of its own |
| | `{do: "stop", name}` | ends it. What was made stays |

The answer: `{ok, routines}`, else `error`: `missing` 404; `file`, `going` (it goes already), `many` (five go), `step` 409; `what` 400; for a message also what `/message` says.

`routines` of a Mate in `/api/state` and in `mate` of `/talk`: those that are going: `{name, title, at, steps, kind, since, began, stands}`. `at`: the step, from 1; `kind`: whose turn it is; `since`: when this step began, in seconds; `stands`: a step of the Mate's own is open and nothing is under way that goes on with it. `question.routine`: the Mate wrote no question, and this routine waits for the person. A message of the box that sends the Mate on has `routine: {title, at, of}` in `talk`.
