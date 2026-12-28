# Working on Denmates

One slim container: the page, the Mates, and five AI programs that the box fetches from their makers at its first start (Claude Code, OpenCode, Vibe, Grok, Antigravity). What Denmates is and how a person installs it: `README.md`. How to take part: `CONTRIBUTING.md`.

Words like "ticket 24" or "DEC 113" point into our own notebook, which is not here. What matters of it stands beside them.

## Install it

| System | How |
|---|---|
| Linux | unpack `den-<version>-linux-amd64.tar.gz`, open the folder `den` in a terminal, `bash install-linux.sh`. Run on the test box |
| Windows | unpack `den-<version>-windows-amd64.zip`, double click `install-windows.bat` (started inside the zip it says to unpack first). First run on a real Windows: 0.5.0, 2026-12-26 |
| macOS | unpack `den-<version>-macos-amd64.tar.gz`, double click `install-macos.command`. A Mac blocks a downloaded `.command` file: System Settings, Privacy & Security, "Open Anyway". Ran on a Mac for the first time on 2026-12-25 |

The image is built once per version and shipped; nothing is built on the person's computer (ticket 17, group
B; DEC 90, 96). Each archive above carries its image. The installer checks Docker. When it is missing it asks,
and on a yes it installs it: on Linux with Docker's own script, on Windows and macOS it fetches Docker Desktop
from Docker's own server, lets the system check that the file is Docker's and starts Docker's installer; it
never accepts Docker's terms for the person, and it uses no `winget` (ticket 21; DEC 104, 105). Docker Desktop's own windows may ask the person to sign in or to make an account at Docker; Denmates needs none. Wherever an installer starts Docker Desktop or tells the person to open it, it says so, once in a run (`docker_no_account`; also the Linux installer, whose sentence on a Docker that does not run names Docker Desktop), and `README.txt` and the download page say it in the same words (ticket 24; DEC 113). The sentence names no button: Docker's pages give no name for the one that skips the sign-in. Then it asks the
language, takes the image (from Docker when it is there, else from its file checked against its checksum,
else by its name), puts the program in `~/.local/share/den` (Windows: `%LOCALAPPDATA%\DEN`), starts the box,
waits until its page answers, opens it and adds an icon. An ARM computer takes the image for Intel and AMD
and says nothing (DEC 106). The Mates live in `~/DENMATES` (an earlier install's `~/DEN` is renamed by the Linux
installer, with everything in it).

Where Mates are there already, the installer asks: keep them, or start anew? Enter, `--yes` and a run without a keyboard keep them. Anew (`2`, or the option `--new`, on Windows `-New`) renames the folder to `DENMATES-<date>`, removes the volume and installs as for the first time.
**From the page (ticket 40).** From 0.6.0 on the box brings itself up to date: Settings, "Version". Once a day, and when somebody presses the button, it asks GitHub for `denmates-app.json` of the latest release. A container cannot exchange its image without a door into Docker, and that door would open the whole computer to the Mates. So the box
exchanges only Denmates itself: in the image it lies in `/den/box`, and `/den/app` is a link to it. `server/renew.py`, run as root by the keeper, fetches `denmates-app.tar.gz` from the one place written in it, checks it against the checksum, lays it beside as `/den/new-<version>`, turns the link and ends the box; Docker starts it again. `image/start.sh` (in the image as
`/den/start.sh`, outside of what is exchanged) gives the new version one start and three minutes to show its page; else it turns the link back, and the page says so. A new container begins with its image's version again, and the page offers the newer one.
**`image/BASE`** is the number of everything else in the image: Ubuntu's packages, the PDF tool, Tailscale, `start.sh`. Raise it when a version needs something there that older boxes do not have; a box with a lower number then leads to the download. `NEWS.json` holds what the page says is new, in five languages; a release without its entry is refused.

An update by hand is the installer of a newer version run over the installed one: the volume and `DENMATES` stay,
`.env` keeps the person's own lines, the image before goes only when the new page answers, and when it does
not, the version before is started again. The same version again changes nothing.
The installer also passes the computer's time zone into the box (`DEN_TZ` in `.env`, `TZ` in the box), so a day
turns at the person's midnight. `uninstall-linux.sh`, `uninstall-windows.bat` and `uninstall-macos.command`
remove the program and every image of the box, never the Mates' folder, and say what they leave.

The box works at once: without any sign-in it runs on a free model of OpenCode's service (see *Models*).

By hand, for work on the box: `mkdir -p ~/DENMATES && docker compose -p den-box -f compose.yml -f compose.dev.yml up -d --build`,
then http://localhost:7300. Without Docker, for development: `DEN_APP=$PWD DEN_BEASTS=/some/folder python3 server/den.py`
(uses the harnesses and sign-ins of the user who runs it).

## Make a version and release it

**Where the download is.** A release on GitHub; the buttons on skybeast.ch/denmates and the links in `README.md` fetch from there. The page of its own on our web server is gone (2026-12-26); `web/`, which made it, and `tests/check_web.sh` have no use any more and go with the next version.

The names of a release's files are the same for every version, so nothing that links to them has to change: `https://github.com/skybeast42/denmates/releases/latest/download/<name>` with `denmates-windows.zip`, `denmates-macos.tar.gz`, `denmates-linux.tar.gz`, `denmates-sources.tar`, `denmates-app.tar.gz`, `denmates-app.json`, `THIRD_PARTY.md` or `SHA256SUMS`. The source code of the
parts of others lies in the same release as the images that hold them: the GPL and the LGPL ask for the same place.

In order, from `apps/den`. Three steps wait for a person's yes: they are marked.

1. **The number.** Write what changed into `CHANGELOG.md` under a line `## <version> (<date>)`, what a person reads of it into `NEWS.json` in five languages, the number into `VERSION`, and commit all three. The number belongs to that commit: any later change in this folder makes the next build a version between two numbers (`0.5.0-1a2b3c4`; `pack.sh --version` names it), and that is not released. So what belongs to
   the version, `README.md` too, goes in before. After a change in `template/` or `beasts/`: `pack.sh --shipped` first (see "Rules and updates").
2. **The build.** `build-image.sh` where Docker is (the image from pinned parts, its file, its list of packages), `build-sources.sh` there (the source code of the parts of others, one bundle per version), `pack.sh --with-image` (one archive per system that carries its image), and the check of each: `tests/check_image.sh`, `tests/check_sources.sh`,
   `tests/check_archive.sh`. Then an install from the archive. For us a script does all of this against our test box; it is not here, because it knows our computers.
3. **The folder of the release.** `bash release.sh` makes `dist/release/`: the eight files under their lasting names, their bytes unchanged, and `dist/release/NOTES.md`, the text of the release. For a version built earlier: `bash release.sh --version <version>`. It ends with `tests/check_release.sh`, and that must say "check_release: 0 problems".
4. **Yes to the version.** A person has installed it from `dist/release/` and used it.
5. **The source, with its tag.** Yes needed: from here on everybody sees it. The next commit of the public repository holds this version's files, and the tag `v<version>` stands on it; the line at the foot of the box's page leads to that tag. For us a script lays the files out, looks through them for what must not be public and prints the git commands
   (it is not here, for the names in it). The tag comes before the files, because GitHub makes a missing tag by itself, from whatever stands there.
6. **The files, as a draft.** One of the two ways below. The yes of step 5 holds for it too, and the sign-in or the token is that person's. Nobody but the account sees a draft.
7. **Publish.** Yes needed; from that moment every box sees the version on its page and can bring it in with a click: a person looks at the draft and clicks "Publish release", or says yes beforehand and step 6 runs with `--publish`. From that moment the lasting addresses lead to this version.
8. **Look at it from outside.** In an empty folder:
   `for f in denmates-windows.zip denmates-macos.tar.gz denmates-linux.tar.gz denmates-sources.tar denmates-app.tar.gz denmates-app.json THIRD_PARTY.md SHA256SUMS; do curl -fsSL -O "https://github.com/skybeast42/denmates/releases/latest/download/$f"; done; sha256sum -c SHA256SUMS`

What is out is not exchanged: a mistake found later gets the next number.

### The files by hand, in the browser

1. Signed in as `skybeast42`, open https://github.com/skybeast42/denmates/releases and click "Draft a new release".
2. "Choose a tag": click `v<version>` in the list. If it is not there, the source is not pushed yet (step 5). Do not make a new tag here.
3. "Release title": `Denmates <version>`.
4. "Describe this release": the whole text of `dist/release/NOTES.md`.
5. Drag the other eight files of `dist/release/` into the box for binaries and wait until each is up. Together they are close to 1 GB.
6. Leave "This is a pre-release" unticked: a pre-release never counts as the latest, and the lasting addresses would go on leading to the version before. "Set as latest release" is ticked.
7. "Save draft". The last click, "Publish release", is step 7 above.

### The files with `release-upload.sh`

A key for git pushes commits and tags and can do no more. A release is made through GitHub's REST API, and that takes a token.

1. **The token.** In the browser as `skybeast42`: profile picture, "Settings", "Developer settings", "Personal access tokens", "Fine-grained tokens", "Generate new token". Expiration: a few days. "Repository access": "Only select repositories", `denmates` alone. "Permissions": "Contents", read and write, and no other. That is the narrowest there is:
   GitHub has no right for releases alone, so whoever holds this token can also push commits. ("Workflows" would be asked for too if the commit changed files under `.github/workflows/`; there are none.)
2. **Into a file outside this folder**, never onto a command line: `( umask 077; cat > ~/denmates-token )`, paste, Enter, Ctrl+D.
3. `bash release-upload.sh <version> --dry-run` says what would be sent. It needs no token and asks nothing of GitHub.
4. `bash release-upload.sh <version> --yes --token-file ~/denmates-token` looks at the folder again, stops when the tag is missing or a release or draft of this version is there, makes the draft, sends the eight files and compares the size and the checksum GitHub names for each. It publishes only with `--publish`, at its end; without it the release stays a draft. When it stops in the middle, delete the draft on its page and
   run it again.
5. Afterwards delete the file, and the token on the page where it was made.

Read on 2026-12-26: https://docs.github.com/en/rest/releases/releases ("Create a release"), https://docs.github.com/en/rest/releases/assets ("Upload a release asset"), https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens (releases stand under "Contents", write),
https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases (a file must be under 2 GiB; no bound on the whole or on what is fetched).

## Layout

| Path | What |
|---|---|
| `server/den.py` | the box's server, Python standard library only: page, sign-in terminals, keys, chat, agent loops, cost cap |
| `server/keeper.py` | the one part of the box that stays root: starts the Mates' runs as another user than the box's own, a family's each as its person's, kept to that person's folder, with or without internet, and ends them; and the small programs that Mates made, as one more user for each person, shut in more narrowly |
| `server/renew.py` | the box brings itself up to date: root's part, run by the keeper. It fetches the newest release's `denmates-app.tar.gz`, checks it, lays it beside the version that runs and turns the link |
| `server/inside.py` | how the server and the tools name a file in a person's folder of a family: a path that is opened step by step, follows no link and reads nothing without a bound. For the Mates of one person too, where their runs are another user's |
| `server/API.md` | the server's addresses with their requests and answers, for whoever builds the page: what a family adds and what is otherwise there |
| `server/static/index.html` | the page: one file, five views (Start, Mates, Einstellungen, Hilfe, Netzwerk) and two reached from Start (what all Mates know about the person; what the Mates write to each other), no request to another host. Looks: see below |
| `template/` | the Mates' template (template 4; tickets 06 and 14): `AGENTS.md` (the keystone, 7 KB, about 1,800 tokens), `CLAUDE.md` imports it, `MASTERPLAN.md`, `STATE.md`, `DECISIONS.md`, `TODOLIST.md`, `guidance/person.md`, `talk/`, `work/`, six skills in `.agents/skills/` (`.claude/skills` links there) |
| `beasts/<name>/` | what the shipped agents add on top of the template: the concierge (skill `spawn`) and nutrition, the weekly planner (kitchen rules, an ingredient catalog in which every number names its source, `tools/portions.py` that computes every amount, `tools/pages.py` that writes the week, a recipe page per dish and the shopping list to tick; `tools/shopping_app.py`, that list as a small program, which `tools/share.py` lays into its `work/shopping-list/` and hands to the box; four skills) |
| `bin/` | `den-spawn` (new Mate from the template), `den-send` and `den-team` (messages between Mates), `den-ask` (in a run these commands ask the box at a door, by it), `den-know` (a note about the person or the family, shared by all Mates), `den-serve` (a small program that the box keeps running), `den-routine` (a job of several steps, of which the box keeps the place), `den-link` (the address of a file a Mate made), `den-pdf` (an A4 PDF from an HTML file), `den-picture` (a changed copy of a picture: cut, turned, brightened, written on and more; Pillow, which comes with the PDF tool), `den-upgrade-beasts` (the box's files in existing Mates kept current, a Mate's own changes kept); `den-away` (where a Mate is that is not here: retired or deleted; the names of the archive and of the record; the moves the server runs for the page); `den-skills` (a Mate's own skills and what all Mates share: list, share, take back, learn from another Mate, whether it can search the web); `den-family` (a new PIN for the admin of a family, called by the person as root) |
| `image/` | `start.sh` (the first program of the box; goes back when a new version does not come up), entrypoint, harness installer, `BASE` (the number of what an update from the page cannot exchange) |
| `NEWS.json` | what is new in each version, in five languages, for the page |
| `Dockerfile`, `image/`, `build-image.sh`, `compose.yml`, `compose.dev.yml`, `compose.mac.yml` | the image, its pinned parts, the script that builds it once per version, and how to start it (the second compose file builds from the folder, for work on the box; the third gives the box on a Mac the right to mount, for a family) |
| `build-sources.sh` | the source code of the parts of others in a built image, as one bundle per version |
| `release.sh`, `release-upload.sh` | the folder `dist/release/` with the files of a version under their lasting names, and the way to put it onto GitHub as a draft |
| `web/index.html`, `web/make.sh` | the download page in five languages and the script that makes the folder `dist/webex/` for the web server |
| `LICENSE`, `THIRD_PARTY.md`, `README.txt`, `CHANGELOG.md` | what goes to the person with the archive: the licence, the parts of others, the README in five languages; and what changed per version |
| `README.md`, `CONTRIBUTING.md`, `docs/` | the front page of the public repository, how to take part, the pictures |
| `LICENSE-MATES` | MIT-0, for the files a Mate starts from (`template/`, `beasts/`) |
| `tests/check_image.sh`, `tests/check_archive.sh`, `tests/check_sources.sh`, `tests/check_release.sh`, `tests/check_web.sh` | a built image (its packages against the notices, no AI program inside), an archive (what a person needs and nothing else), the bundle of source (every installed package has its source in its version), the folder of a release (its files and no other, checksums, one version throughout, the text), the download folder (no script, nothing fetched from elsewhere, every link has its file, four languages alike) |
| `install-linux.sh`, `install-macos.command`, `install-windows.bat`, the three `uninstall-*`, `install/` | the installers and uninstallers |
| `tests/bench_models.py` | can a model follow the template: nine tasks on Claude Code, Vibe or OpenCode, checked by the files (a dated folder, a page, a PDF, a sum from a script, a goal kept, a question to another Mate, a spawn) |
| `server/static/fonts/` | the page's typefaces: six woff2 of five families (SIL OFL 1.1), their licence texts, a README with source and recipe; served at `/fonts/<file>` |
| `server/makers.py`, `tests/check_makers.py`, `tests/probe_makers.sh` | Grok and Antigravity: how a run starts, what it gets of the sign-in, how its output is read; the check without them; both real programs run by a child's Mate in a throwaway box without network |
| `tests/check_server.py`, `tests/check_limit.py` | the server's rules without a box or a port: what counts toward the daily limit, the door of the page, saves at once, a message during a run, the update, the report, the one state per Mate |
| `tests/check_persons.py` | who is asking, without a box or a port: a box with one person shows nothing of it; the step to a family, cut off before each change on the disk; every address of the server, held against its source, as the admin, its person, another, nobody and with a wrong word; what a refusal gives away; the PIN and the wait; the state of a person who is not the admin; frame, door, pages in a sandbox; `den-family` |
| `tests/check_markdown.js`, `tests/time_markdown.js` | what a Mate writes in Markdown, shown properly: the expected elements for every mark and no element brought by a hostile answer; the time a very long answer takes in a real browser |
| `tests/check_installers.sh` | the installers and uninstallers: every text in five languages, a run per language in a scratch home with a stand-in `docker` (Linux and macOS), the language's name written into `.env`, nothing that the Mac's bash 3.2 lacks, and that a run which sends the person to Docker Desktop says once that no account at Docker is needed, in the words `README.txt` and the download page use; this version over the real old ones, 0.2.0-e33e8f2 and 0.3.1, when their small archives lie in `dist/` |
| `tests/check_know.sh` | what the box knows, shared by all Mates: two Mates writing at once, the hand-over at a fresh start and at a resume, the person's change and removal, the limits, what is refused, a file changed by hand, the history |
| `tests/check_mates.py` | in a family: who may write to whom, what a day holds, the model of a run, wishes for new Mates, the three levels, that nobody writes in another's name; with a pretend keeper |
| `tests/check_open.py` | a Mate opened to others: who may write to whose, the room in which that happens and what never comes into it, the narrower of the two frames for each part of it, asking first and its three answers, refusals that give nothing away, one that becomes the whole family's; with a pretend keeper that is handed each run and looks at what a run there could read |
| `tests/check_serve.py`, `tests/check_serve.sh <image>` | a Mate's small program. The first without Docker, with a pretend keeper that starts it as the user of the check: how a Mate adds one, falls and new beginnings, its address and what goes through it both ways, who is let in, kind and time, the switch for the internet, every way a Mate moves or goes. The second in four throwaway boxes, where Docker is: that the keeper keeps it in, with the internet and without, and everybody else from its port |
| `tests/check_routine.py` | a Mate's routines without Docker: how a file is read and what is wrong with one, that no step is skipped and nobody says the person's yes in its place, what each run is told, when the box sends a Mate on and when not, the page's requests, a family and a room, a state that cannot be trusted |
| `tests/check_routine_page.py` | the planner's week on the page as a person goes through it, in a real browser against the real server with its loop; in place of an AI program stands a function. It leaves pictures |
| `tests/check_serve_page.py` | small programs as people use them, in a real browser with several windows against the real server in a program of its own: the example of the skill `server`, copied by the skill's own line, opened from the view of all there is to open; two windows see each other's change; stopped, started, its last lines; a page left open over a start of the box goes on; a child's game in its frame; the admin's switch (`problems: 0`, both looks) |
| `tests/probe_programs.sh <image>` | the trial from which the keeper's part for the small programs was built |
| `tests/check_family.sh` | a family's persons kept apart, in throwaway boxes with stand-in programs (needs Docker): another's files, sign-ins, programs and environment, the internet when it is closed, also after a restart and an update, what a run leaves behind, the keeper's door with bad requests; that the server follows no link a Mate lays, also one that comes and goes, and is held up by no pipe and no huge file; two Mates of one name; the page's door; the step to a family on the page while a Mate works, and killed in the middle; the forgotten PIN as root; imitated too: rights on files that are not kept, a kernel without Landlock; and a box with one person: what its Mates' runs cannot get at, and that they do among themselves what they always did, also where only the other user keeps them apart, without the keeper, and in a box from before |
| `tests/check_anew.py` | a new conversation: the window emptied through the server's handler, what stays, the notes only when asked for, a run that is going, what is refused |
| `tests/check_earlier.py`, `tests/check_earlier_page.py` | a child's new conversation: its window emptied, what stood there kept for the admin and for nobody else, after 60 days, with the Mate or by the admin gone, a full disk. The second with the real page against the real server in a browser, in one language and look per run. That no Mate's run gets at it: `tests/check_family.sh` |
| `tests/check_pictures.py`, `tests/check_picture_page.py` | pictures in the conversation. Without a browser: what is taken and refused, what a run is handed, which model can see, what an answer shows, what the page gets for an address, `den-picture`. With one: the real page against the real server, pasted, chosen, dropped, sent, shown, opened large, in one language and look per run |
| `tests/check_turned.js` | the screen is turned: a child's and a grown-up's page, upright, on its side, with a keyboard that takes room; is the field to write in on the screen? Needs Chrome and Python |
| `tests/check_aloud_page.py` | answers read aloud, on the real page against the real server with a stand-in for the browser's voice: off from the start, what is read and what is not, again, stop, quiet, the first tap, the microphone, a device without a voice. In a family: `tests/page_stub.py --family=child` |
| `tests/check_play_page.py` | the time for playing, on the real page against the real server with a family: a game in its frame, the time, the end and the wish to the Mate, a new version, the day, more minutes, what the admin sees and sets. Who may do what, and the counting: `tests/check_persons.py`, part 10b |
| `tests/check_programs.py` | a newer version of an AI program coming in, with pretend makers and without a network: a good one taken, a bad one held and said, a refusal that holds nothing, that a trial sees nothing of the person and costs nothing, a stop at any moment, no Mate interrupted |
| `tests/check_renew.py`, `tests/check_renew.sh <image>` | the box's own update. The first without a box: what is fetched, what is refused with nothing exchanged, what the page is told. The second in a real box, where Docker is: to a good version, back from one whose server ends at once and from one that never shows its page, a restart, a new container |
| `tests/check_retire.py` | a Mate retired, brought back and deleted through the server's handler on a scratch folder: whole in the archive and as it was on return, the concierge refused, names that are none refused, a run ended first, two requests at once, what the box forgets and keeps, the box's start and `den-upgrade-beasts` leaving it so, `den-spawn`, `den-send` |
| `tests/check_skills.py` | skills and what a Mate learns, and web search for Mates on OpenCode: the one list of the box's skills, what the page reads of a Mate (broken and huge files, links), the shared folder (two at once, its name, no Mate), what a run is handed, learning from another Mate, retiring and deleting, taking back, OpenCode's settings file, a run with a cancelled form |
| `tests/check_grapevine.py` | what the Mates write to each other, as the page reads it: message and answer together, chains of hand-offs, retired and deleted Mates, empty, long and broken files, links, the person's and the box's messages left out, the bounds, the newest ones for the picture, that nothing is stored |
| `tests/fresh_start_size.py` | what a Mate reads before its first word, today and before the template's number last changed |
| `tests/check_upgrade.sh` | an update over Mates made in a scratch folder: unchanged files replaced, changed ones kept with the box's version beside them |
| `tests/check_update.sh <old image> <new image>` | a new version over an old one, where Docker is: a box made from the old image is put to use (settings, keys, sign-ins, five Mates, costs, files of the person's own), the new image takes its volume and folder, and every file and every answer of the page is compared; then the conversations go on, a second start, and the old image once more. With a stand-in for the AI programs. `--fault <name>` plants a loss that it must name |
| `tests/check_planner.py` | the planner's tools on the example week and on a week with guests, a day off, things at home and extra things |
| `tests/check_fonts.js` | the fonts checked: page and folder agree, licences present, every character of every text is in every file |
| `tests/check_keys.js`, `tests/page_stub.py` | the page checks: every text in five languages and the name rules; the page run on canned data in a headless browser, using every function (`ERRORS:[]` required) |
| `tests/page_family.py`, `tests/check_family_page.py` | the page of a family: with `tests/page_run.sh ... --family=admin`, `grown`, `child`, `door` or `new` its exercise on canned data, in both looks (`ERRORS:[]` required); and the real page in a headless browser against the real server with a pretend keeper, from one person to a family and on a child's device (`problems: 0`) |
| `pack.sh`, `VERSION` | the downloadable archives |

## How it works

- Every agent is a git repository in `/den/beasts/<name>/`, its memory. Its harness and on/off switch are in
  `beast.toml`.
- The person writes on the page; the server puts the message in `talk/inbox/`. A loop per agent starts one
  headless harness run (`claude -p`, `vibe -p`, `opencode run`) when a message is open; the agent answers in
  `talk/outbox/` and commits. No harness-specific loop or hook is needed.
- Conversations and refresh: an agent's runs continue one conversation (the harness's session id is kept in
  `~/.config/den/sessions/`), so follow-up questions are understood. Each run reports how many tokens the
  conversation holds; past the limit (a setting on the page: 200,000 tokens by default, up to 500,000, and
  never above half the model's context window) the next run starts fresh from the files. The window comes from
  the run reports of Claude Code and Vibe and from models.dev for OpenCode's models.
- The smallest window (ticket 11, DEC 64, 70): a model whose context window is known to be under 200,000 tokens
  (`MIN_WINDOW`) is not offered, and the box takes none by itself; one whose window the box cannot find out
  stays. A model the person chose before is never replaced: the card says that it is small. Known without a
  run: OpenCode's from models.dev, Vibe's from its catalogue file; Claude's only after a run with that model.
- The template (ticket 06): a Mate holds `ROLE.md` (who it is), `MASTERPLAN.md` (the person's goal with it),
  `STATE.md`, `DECISIONS.md`, `TODOLIST.md` (dated items first), `guidance/` (what it knows: `person.md`, one
  folder per field it learned) and `work/` (what it makes). One rule for filing: every piece of work has a
  folder of its own in `work/` with the date first, `work/2026-03-14_letter-to-landlord/`; every task is told
  today's date. Numbers come from a script kept with the work, never from the model's head. The skills of the
  box: resume, tick, wrap, page, pdf, ground. `tick` names the fitting skill for a page, a PDF or a field, so a
  weak model follows steps and does not have to judge.
- Pages and PDFs: what lies below a Mate's `work/` opens at `/m/<mate>/<path>` on the box's one address, so it
  works wherever the box's page works: on the computer, and on the phone in the person's tailnet. A folder
  shows its `index.html`; `/m/<mate>/` lists a Mate's pages. Nothing else of a Mate is served, no hidden file,
  nothing outside `work/`. `den-link <file>` prints the address, the Mate puts it into its answer, the chat
  shows it as a link, and a Mate's view lists its pages and PDFs. HTML and SVG go out with a content rule
  (`PAGE_RULES` in `server/den.py`): nothing is loaded from another site, no request is sent, no form is
  posted; what the person ticks can stay in the browser's own storage. The page still runs on the box's
  address, so a Mate's page is trusted as far as the Mate is: a separate address for Mates' pages is a step
  before anything public. `den-pdf <file.html>` writes an A4 PDF beside the HTML file with WeasyPrint 70, which
  lives in `/opt/den-pdf` (113 MB of the image); the typefaces are DejaVu Serif, Sans and Sans Mono. A Mate
  cannot run a server of its own yet (ticket 05).
- What the box knows about the person and the family (ticket 14): one file all Mates share, `_household/about.md`
  in the person's folder DENMATES, one entry per line with the day and who noted it. A Mate adds an entry with
  `den-know "<one thing, in one sentence>"`, under a lock, and never edits the file; what looks like a key or a
  password is refused. The box hands the file to a Mate at a fresh start (up to 6,000 characters, the newest
  entries first to stay) and, at a resume, only what changed since that Mate last had it. On the page the
  person reads every entry and changes or removes it; the folder keeps its own git history, never pushed, and
  an update never touches it.
- Team messages: `den-team` lists the helpers, `den-send <name> "<message>"` writes to one; the box carries the
  answer back into the asker's inbox (`From:`, `Re:`, `Hops:` header lines). After six hand-offs `den-send`
  refuses and tells the agent to ask the person.
- What the Mates write to each other, on the page (ticket 19, DEC 95): the view is called Flurfunk, The grapevine,
  Radio couloir or Radio pasillo and is reached from Start. The server reads it from the Mates' `talk/` folders at
  each look (`GET /api/grapevine`, `?n=` for the newest few) and stores nothing. An exchange is a message and its
  answer; exchanges that follow from each other by hand-offs are one card. Bounded: 400 messages per inbox, 60
  exchanges, 8,000 letters per text, plain files only, nothing through a link. The state carries `grapevine`: a mark
  that changes with any new message, and the messages of the last 60 seconds, which the picture shows on their way
  from room to room; where the device asks for less motion they lie still at the door. The lines above a message
  (`gv_wit_1` to `gv_wit_8`) are the page's own wit; a Mate's words are never changed. A Mate's chat shows what it
  asked others and what they asked it, with a dashed edge. The help's part `#help-talk` (ticket 27, DEC 122) says how
  one gets them talking.
- Rules and updates (ticket 12, DEC 67): `AGENTS.md`, `CLAUDE.md` and the box's skills belong to the box, and
  for a Mate that ships with the box also its role, skills, tools and reference files. `den-upgrade-beasts`
  (run at every start) keeps a record per Mate, `.den_files`, of each such file as the box laid it. A file the
  Mate left as it was is replaced when the box's version differs. A file the Mate changed stays; the box's
  version is written beside it as `<file>.box`, and one message marked `From: box` in the Mate's inbox names
  the files. A Mate without a record is read against `beasts/shipped.sha256`, every version in the box's git
  history: run `bash pack.sh --shipped` after a commit that changes `template/` or `beasts/`. A newer
  template still adds the files it brought (`MASTERPLAN.md`, `guidance/person.md`). A Mate's memory is never
  changed.
- Retiring and deleting (ticket 24, DEC 114): in a Mate's own view the person retires it or deletes it for
  good; the concierge can be neither. Retiring ends a run that is going, then moves the folder by one rename
  into `DENMATES/_archive/<name>/`. There it is no Mate: no run, no `/m/<name>/`, not in `den-team`; the page
  and `den-send` say that it is retired. What the box keeps outside the folder stays, so `restore` brings it
  back as it was, and `den-upgrade-beasts --one` gives it today's files. `delete` removes the folder without
  following links, and with it the session, the run records, its entry in `know/` and Claude Code's
  conversations for the folder; the costs' rows and its notes in `_household/about.md` stay. What OpenCode and
  Vibe keep of a deleted Mate's conversations in their own stores is not removed (open).
  `DENMATES/_removed.txt` names what the person removed: the start makes `nutrition` only when `den-away
  nutrition` says `none`. `den-spawn` refuses a retired name and takes a deleted one; `den-spawn --shipped`
  lists the box's ready-made Mates that are not in the box. One request per Mate at a time (409 `busy`); a
  rename that fails moves nothing (500 `move`).
- A new conversation (ticket 39): the window is emptied, and with it go the session, the records of the runs and the history of
  the Mate's folder; what it made stays, its notes too unless they were ticked. When a child does it, the box first lays what
  stood there, words and pictures, into its own folder, `~/.config/den/earlier/<Mate>/<when>-<letters>-<messages>/` (`put_aside`
  in `server/den.py`): no run has a right there, and the page gives it to the admin alone. It goes after 60 days
  (`EARLIER_DAYS`), with the Mate, or when the admin empties that window. Neither the child's day nor its time for playing
  begins anew by it.
- Pictures in the conversation (ticket 38): the page draws each anew, at most 2048 pixels wide or high, so what a
  camera wrote beside a photo stays on the person's device. The box lays it into `talk/pictures/`, named after its
  message, and ends the message with a line that names the file: every program's own tool for reading gives its model
  the picture. OpenCode gets the file with `--file` as well. Which model can see: all of Claude's; Vibe's own
  catalogue and models.dev say it of the others; of the free ones the box takes one that can. A picture below `work/`
  that an answer names by path or address is shown under it, never one from outside the box. `talk/pictures/` is not
  in the Mate's history, and a new conversation empties it.
- Skills and what a Mate learns (ticket 25, DEC 116): a skill is a folder in `.agents/skills/` with a
  `SKILL.md`, a field of knowledge a folder in `guidance/`. The box's eleven skills are the template's
  (`resume`, `tick`, `wrap`, `page`, `server`, `pdf`, `picture`, `ground`, `research`, `skill`, `learn-from`; template 5); every
  other is the Mate's own. `DENMATES/_shared` holds what all Mates share; a Mate puts a copy there with
  `den-skills share`, under a lock, and the person takes it back on the page (`POST /api/shared`) or through
  a Mate. A fresh start on Claude Code is handed the list of the Mate's own and the shared skills; on
  OpenCode and Vibe the skill `tick` runs `den-skills`; a continued conversation gets the list when it
  changed. No program has to find a folder by itself. The page reads a Mate's skills and fields from its
  files at each look (`GET /api/agents/<name>/skills`) and never through a link. A fresh start reads 10 to
  15 % more than with template 4 (`tests/fresh_start_size.py`).
- Web search (ticket 25, row 9; DEC 117): on Claude Code and Vibe a Mate searches with the program's own
  tool. OpenCode asks before its first search through a form that a run without a person cannot answer, so
  the box keeps `websearch.provider = "random"` in `~/.config/opencode/opencode.json` while the setting
  `opencode_websearch` is on (`WEBSEARCH_DEFAULT`, on from the start), touches no other key and leaves a
  file that is not JSON alone. After a change it stops OpenCode's service once while no Mate on OpenCode
  works. An OpenCode run that ends with a cancelled form is no failed run when every open message was
  answered. The study: our notes.
- Sign-in: the page starts the harness's login in a terminal inside the box, shows the link it prints, and sends
  the code the person pastes back. Claude also offers a long-lived token. API keys are kept in
  `~/.config/den/keys.env` (mode 600) in the home volume.
- Updates: the harnesses live in the `den-home` volume, not in the image. `image/programs.txt` names the version of each
  that Denmates was tried with; the first start installs those (`server/programs.py first`). Once a day, and on the page's
  button, the box asks the makers for a newer one and lays it beside the one that runs, with the maker's own installer.
  `server/trial.py` then has it do what a Mate does, with the box's own command line and reader and a pretend service on
  localhost in place of the maker's: no key, sign-in or allowance is used. A version that passes is put in place by turning a
  link, at a moment when no Mate works; the one before stays until the next look. One that fails twice, while the one that
  runs passes, is held: a still newer one is tried, and the page says so. The programs' own updates are off
  (`image/entrypoint.sh`). A new image is only needed for the box's own code.
- Before a release: `python3 server/programs.py newest`, use those versions in a box, then write them into `image/programs.txt`.
- Storage: sign-ins, keys and harness programs in the `den-home` volume; the agents in a host folder (`~/DENMATES`).
  The entrypoint gives the user `den` the owner id of that folder, so the files belong to the person on the host.
- One person (ticket 17, row A5; "One person" in `server/den.py`): the Mates lie right in `DENMATES`, and every run of theirs goes
  through the keeper as the user `p1`, for whom the keeper knows that place as `.`, only while no family is recorded there. So a
  run gets at no sign-in, key, setting or cost, and not at the server or its page (`Page.verify_request`); it is handed the one key or pass
  of its program. OpenCode's connections (its own account; ChatGPT or Copilot from an earlier version) are handed over by its own `auth export` and `auth import`, and
  cleared from its database after the run. Where Landlock or the right to mount is there it writes in its own Mate's folder only;
  it reads the others'. What it wants of the others and of the box it asks at the Mates' door, without a question to the person.
  What the box needs for it is only that another user gets to work in `DENMATES`. Where that fails, or the keeper is not
  there, the runs go as the user `den` as before, and the page says so under Settings (`apart` in `/api/state`).
- A family (ticket 29; `server/keeper.py`, "a family" in `server/den.py`; no page yet): each person is a user of the box, `p0` (the family itself), `p1`, `p2`, with a folder
  `DENMATES/@<name>` and a home in the volume, `/home/den/.homes/<user>`. The `@` keeps `@Tom` from being a Mate's
  folder on a disk that does not tell capitals apart. The persons stand in `DENMATES/_family/persons.json`. Every run
  goes through the keeper, which finds out by trying how a run can be kept in (Linux's Landlock, else a view of its own by
  mounting) and starts none where neither holds. A run gets of the box's sign-in only what runs out. A person without
  internet reaches the box itself and, by its gate, the service of the program that runs.
- From one person to a family: the admin adds the first other person (`POST /api/family/add`), and the box moves the Mates that
  ship with it to the family (`p0`), every other one and the archive to the admin (`p1`). `_family/mates.json` names every Mate
  with its place before anything moves, and `_family/persons.json` then makes it a family: so a step that was cut off is taken
  back or brought to its end at the next start (`settle`). A folder that is not in `mates.json` is no Mate.
- Who is asking: a person signs in with a PIN of 4 to 6 digits; the device keeps a random word in a cookie, the box its
  fingerprint (`devices.json` in the box's own folder). Five wrong tries bring a wait that doubles up to an hour, per person,
  kept over a restart; a device on which the person was signed in before counts for itself. `MAY` in `server/den.py` names for
  each address who may use it, and `H._family` alone holds every request against it: a new address that is not in the table is
  refused in a family. A forgotten PIN of the admin: `docker exec -it den-box den-family`.
- A Mate's pages in a family run in a sandbox (`/m/~<key>/...`): a script in one cannot drive the box as whoever opens it.
- A Mate's address (ticket 29): `schule` in a box with one person, `@Tom/schule` in a family. Everything the server keeps
  of a Mate goes by it, and so do the page's addresses (`/api/agents/@Tom/schule/talk`, `/m/@Tom/schule/`); `lies` in
  `server/den.py` alone turns one into a folder. Each person has an archive and a record of the removed Mates of their own.
- The server among a family's Mates: what lies in a person's folder that person's Mates may have laid. There the server
  and the tools use an `Inside` (`server/inside.py`) in place of a `Path`, and run no git. New code that is handed a Mate's
  folder uses the methods both have; `open()`, `os` and `shutil` refuse an `Inside`. The page takes a connection that begins
  in the box only from the box's own user and root (`Page` in `server/den.py`), so no run reaches it.
- A Mate opened to others (ticket 46; "a Mate opened to others" in `server/den.py`): whoever writes to somebody else's Mate does it
  in a room of its own, `@Tom/schule~p3` for p3, a folder `DENMATES/_rooms/p1p3/schule` with a user of its own (`p1p3`). The box lays
  into it what the Mate is, has learned and has made, before each run (`furnish`), and never the conversation, the notes or the
  history. Its runs go in the narrower of the two frames (`NARROWER`, one line for each part of `FRAME`: a new part needs one
  there and in `API.md`), never with an account's connections. Nothing goes back from a room into the Mate's own folder. What waits for a yes stands in `_family/pleas.json`.
- Language: asked by the installer or, failing that, by the page at the first start; kept in
  `~/.config/den/settings.json`. The page speaks German, English, French and Spanish (other languages get the
  English page) and every agent run is told to answer in that language.
- Texts: every text for the person is in one table in `server/static/index.html` (`D`), under one key, in the
  five languages. How they are written: bare bones and friendly, one thought per sentence, the everyday word. The
  product is "Denmates", those who live in it are "Mates": three entries per language (`w_product`, `w_mate`,
  `w_mates`).
- Looks (ticket 03): a look changes how the page appears, never what it can do. `<html data-look="d">`, the
  look's CSS under `html[data-look="d"]`, its drawings in `LOOKS.d` (the picture wide and on phones, portraits,
  icons, a small picture of itself). Shared code only calls `LOOKS[LOOK]`. The setting `look` is kept by the
  server. Look D is the burrow, look C the floor plan with line figures. The person picks the look under
  Einstellungen and is offered the choice once at the first start (remembered per browser). Look C carries the
  field guide's wit (DEC 41): a witty line per room and state, Latin names, the scale, under `c_` keys. The picture is drawn from the list of helpers for any number of them. A helper's theme (door,
  kitchen, study, garden, plain) comes from `theme` in the state when the server sends one, else from a rule on
  its name.
- A model per service (ticket 04): the settings `claude_model`, `vibe_model` and `opencode_model`, each chosen on
  the service's card; empty means the service's own choice, and the page shows what that was in the last run.
  Claude Code's list is asked from Claude Code itself (`claude_models`: a session opened without a prompt
  answers with the models of the sign-in in use; no model runs), Vibe's is the names its last run accepted,
  OpenCode's what `opencode models` gives. Another model starts that service's conversations fresh. A Mate may have a model
  of its own (ticket 15, DEC 81): the service's model is the default; a Mate's own lives in its `beast.toml`
  (`model`), is set on its card from what the service offers, and is cleared when the Mate's program changes. The bench sets a model through `DEN_CLAUDE_MODEL`,
  `DEN_VIBE_MODEL` and `DEN_OPENCODE_MODEL`.
- The free models' limit (ticket 08): OpenCode's free tier refuses after some use, for about an hour, and for
  most free models at once (our notes). A free model that refuses is remembered with
  its time in `~/.config/den/free_blocked.json` and not asked before; the box takes the next free model it
  accepts. When all refuse, the message stays open, the Mate waits, and the loop goes on by itself when the
  first is due; the page says so with the time. A model the person chose is never replaced.
- Models: OpenCode's model is the person's choice on the page; on "Automatic" the box takes the first free model
  of its preference list that OpenCode still offers (`FREE_PREF` in `server/den.py`), then the other free ones,
  and last those that learn from what is written, keep it, or run under trial terms (`FREE_DATA`; none is left
  out, DEC 56). The page says that messages go to OpenCode's service and, for such a model, what it does with
  them. Claude Code and Vibe use the models of their sign-in.
- The door (ticket 12): the page answers only under its own names: `localhost`, `127.0.0.1`, `[::1]`, the
  box's Tailscale name and addresses, and the names in `DEN_HOSTS` (commas; from `.env` through `compose.yml`).
  A request that changes something must be JSON, carry the header `X-Den: 1` and, when it names an origin,
  come from the box's own page; by hand: `curl -H 'Content-Type: application/json' -H 'X-Den: 1' -d '{...}'`.
  The box's page cannot be put in a frame, and the files view serves nothing under `.git`. A settings file
  that is there and cannot be read closes the page (503) in place of opening it without a password.
- Network: the page is published to this computer only. It has a password of its own (set on the page, kept as
  a salted hash); once set, every request needs it. It is the person's choice, also with Tailscale (DEC 39):
  without one, every device and person of that tailnet can open the page, and the page says so. Tailscale is in the image and off: the page's network
  section starts the box's own node in userspace mode (no privileges), shows the sign-in link, and after the
  person's sign-in serves the one page into their tailnet. No funnel, no routes, no exit node, no ssh.
- HTTPS: on this computer the page needs none (`localhost`). For other devices the box gets it from Tailscale
  and from nowhere else: `tailscale serve --https=443` on the node's own name
  (`https://<name>.<tailnet>.ts.net`), plain http beside it. A tailnet must allow https certificates once; where
  it does not yet, `tailscale serve` prints a link, the box catches it and the page shows it as one more step.
  The machine name is then listed in a public ledger; the page says so. Sources: tailscale.com/kb/1153/enabling-https,
  tailscale.com/kb/1312/serve. Not tested yet (it needs a sign-in to a tailnet).
- Costs (ticket 12, DEC 69): each run writes a row to `~/.config/den/costs.jsonl`. Only a run paid through an
  API key counts toward the daily limit (`paid`, `usd`); what a program names for a run on a subscription or a
  free model is kept as `uncounted_usd` and shown nowhere as money. At the limit only the Mates whose runs
  cost money pause, until the person's own midnight.
- A Mate's question (ticket 15): a Mate that cannot go on without the person ends its answer file with one
  line that begins with `QUESTION:` (the same in every language; `template/AGENTS.md`). Only that line makes
  the state "need". The page gets the answer without the line and the question's words beside it (`talk`,
  `asks`), and shows them on the card, on the start page and framed in the chat.
- The chat (ticket 15): it scrolls in its own area and opens at the newest message; the field to write in
  stays in reach. A microphone beside the send button uses the browser's own speech recognition where the
  browser has one and the address is secure; the words go into the field and the box's server gets nothing.
  It stays open until it is stopped, or for two minutes without a word; where the browser ends a stretch by itself the page
  begins the next one. On Android a stretch is one sentence, since Chrome there gives every sentence twice in its lasting
  mode. On an iPhone or iPad the lasting mode is used (`micApple`), and what ends or stays deaf by itself is said: Apple's
  recognition can be open and hear nothing (WebKit bug 321436), with iOS 27 mostly from the second opening on.
  On send, a working bubble with a moving sign appears at once. The switch "Ruhig" is gone; the device's own
  setting for less motion is followed, and `?ruhig=1` holds the page still for the checks.
- One state per Mate (ticket 12): `mate_state` in `server/den.py` decides it, in this order: limit, wait, work,
  need, rest, pause, problem. The card, the picture, the chat, the service's card and the report use it.
- A run (ticket 13): the box hands a continued run the open message with its task, and a fresh start on
  Claude Code also the Mate's own files (`tick_prompt`; measured). When a free model refuses
  for its limit the next one is asked with the same conversation. The box notes per run when the answer file
  appeared and keeps the last ten times per model (`speeds.json`); among free models of the same kind the
  faster one is asked first from three runs on. While a run goes, the page's chat shows what the box and the
  program are doing (`run_view`): the model asked, a limit, the steps by kind and file name, never a command.
  `tests/time_answer.py` measures the seconds to the answer without a box.
- When something does not work (ticket 12): a failed update of the programs is kept, shown on the page and
  tried again after an hour. The help has a button that copies a report (`GET /api/report`): versions, each
  service's and each Mate's state, the last update, the server's last lines. No key, token, link or word of a
  message is in it.

## Ports

Inside 7300, published to `127.0.0.1:7300` only.
