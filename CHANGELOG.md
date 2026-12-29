# Changelog

What changed in each version of Denmates, the newest first. One entry per version, in plain words.
`pack.sh` and `build-image.sh` refuse a number in `VERSION` that has no entry here. An entry begins with a
line `## <number>`.

## 0.9.1 (2026-12-29)

In a family: a model you take away from a person is gone at once, and the microphone can be switched off.

- When you take a model away from a person, their Mates go on by themselves with one that is allowed: the model set for the service, or else the first in its list. Nothing has to be changed at each Mate. When you allow the model again, a Mate that was set to it uses it again.
- The page names the model a Mate really runs on. Before, it went on showing the one that was no longer allowed, and what really ran stood in a small line below.
- Under Family, a service's own choice now says which model that is at the moment.
- Under Family you switch the microphone in the chat off or on for each person. The microphone on the keyboard of a phone or tablet belongs to the device; you switch it off there.

## 0.9.0 (2026-12-28)

A Mate goes through a routine with you: a job of several steps, over hours or days.

- Some steps are the Mate's, some are yours: it asks you something, waits for your yes, or waits until you have done your part. Above the conversation you see which step it is at and whose turn it is, and you say yes with a button.
- The box keeps the place, not the Mate. So no step is skipped, also with a small model, after a new conversation, or when days go by. A Mate that stops halfway is sent on.
- Nutrition's week is the first: your wishes, a draft, your yes, recipes and shopping list, cooking, and a look back.
- You get your own from any Mate: tell it the steps, or write "Make a routine of this". It shows you the steps and waits for your yes. From then on the routine stands in its view with a button to start it.

A Mate can make you a small program.

- A small program remembers what you enter, and it is the same on every phone and tablet: a shopping list you all tick, a quiz that keeps your points, a game for two. While it runs it needs no AI and costs nothing.
- The week's shopping list from Nutrition is one, and an example of what is possible: whoever opens it sees what the others have ticked, also the ticks from before a restart. In a shop without reception the ticks wait on the phone and go out later. Nutrition can see what was ticked off.
- Ask any Mate for one. It writes the program, the box runs it, and you open it at the box's own address, on the phone through Tailscale too.
- When the box or the computer starts again, so do the small programs. One that crashes is started anew; one that keeps crashing stays off, and its Mate is told.
- In a Mate's view you see whether it runs, start and stop it, and read its last lines.
- "What the Mates have made" on Home lists every page, PDF and small program there is to open, by Mate.
- A small program may use the internet. It reaches neither your home network nor your sign-ins and keys. In a family the admin can switch its internet off for each person.
- A small program can be a game or something to learn with, as a page can: the time for playing holds for it too.
- In a family a Mate's view shows who can open what it made: at first you alone. One click further you open it to the whole family.
- A Mate no longer reaches the computer your box runs on over the network. Before, it could get to the box's own page that way when you live there alone and without a password.

## 0.8.0 (2026-12-27)

A Mate of your own, opened to others in the family.

- For each of your Mates you say who may write to it: only you, as before; anybody who asks you first; or anybody. For the whole family or for single persons.
- Who asks first waits for your yes: you see the message on the page and say yes, no, or "from now on always". Nothing runs and nothing is counted before that.
- Each who writes has a conversation of its own there. The Mate brings along what it is, has learned and has made, and not what you and it said to each other, its notes, or your mail, calendar and files. You can read these conversations.
- In them the Mate may do no more than what both of you may: no internet for a child that has none.
- What others change stays in their copy. What you make together belongs into a Mate of the family.
- The same holds when the Mate of another person asks yours something.
- You can have a new Mate made for the whole family, or give one of your own to it. Your conversation with it and its notes are deleted first.

Two more AI services: Grok and Antigravity.

- Sign in with a Grok subscription or a Google account under Settings, as with Claude and Mistral. The box fetches both programs at its first start and keeps them up to date, as the others.
- Your Mates run on them as on the others, and in a family you choose the models for each person in the same list.
- Settings says once, for all AI services, what their makers may do with what you write, and where you switch that off.
- OpenCode has one sign-in now, the one to its own account. ChatGPT and GitHub Copilot are no longer offered there. What you connected before goes on working until you disconnect it on OpenCode's card.

Pictures in the chat are larger.

- One picture alone stands there in its own form, no longer small and narrow. Several stand side by side as tiles. Each still opens large.
- A picture that a Mate has just made no longer stays empty until you load the page again.
- On Grok a Mate can paint pictures.

## 0.7.0 (2026-12-27)

Your Mates no longer get at your sign-ins and keys, also when you use Denmates alone.

- Each Mate gets only the sign-in or key of the program it runs on. In a family it was so already.
- Your Mates keep everything they have and know. Each begins its conversation anew once, from its notes.
- If your computer does not allow this, Settings says so, and your Mates work as before.
- A long job on Vibe is no longer cut off after 15 minutes. Not tried with a real account yet.
- The help answers "Is it safe?", and `README.md` says how to open the page in your home network without Tailscale.

A time for playing, for the games children have their Mates build.

- Under Family you set for each person how many minutes a day it plays games that Mates made, and how many each game has. A child begins with 30 and 3, a grown-up without a limit. "10 more minutes today" gives more for one day.
- When a game's time is up it closes, and the page asks what the next version should be able to do. The answer goes to the Mate. A new version has fresh minutes, until the day is used up.
- Learning does not count. A Mate marks each page it makes as a game, as learning or as something else. You can change the mark in the view of a child's Mate, beside the page, and your word holds. A page with a program in it that a child's Mate made earlier, without a mark, counts as a game.
- You see how long a child played and how long it learned: today, page by page, and in the last seven days.
- The time runs only while the page can be seen. Games on other websites are not counted.

A new conversation for a child, and the microphone on an iPhone.

- A child can begin a new conversation too. Its window is empty and its Mate begins fresh. In the view of that Mate, above the conversation, you can go on reading for 60 days what stood there. The page tells the child so before. The Mate's notes stay, only you can delete them, and the messages and minutes of the day do not begin anew.
- When you empty that window yourself or delete the Mate, the earlier conversations go too. A child cannot delete a Mate for good.
- On an iPhone and an iPad the microphone stays open when you pause, and after Send too, until you tap it again. Where answers are read aloud, Send ends it. It goes off after two minutes of silence.
- On an iPhone it can happen that the microphone hears nothing when you open it a second time. That is a fault in Apple's browser engine (WebKit bug 321436). The page says so after 15 seconds. The microphone on the iPhone's own keyboard works: tap the field and use that one.
- When the microphone stops by itself, the page says so.

The three AI programs are tried before your Mates work with a new version.

- A new version of Claude Code, Vibe or OpenCode has to pass a trial in your box first. The trial costs nothing and uses neither your sign-in nor your allowance. Your Mates go on working meanwhile.
- When a version does not pass, your Mates stay with the one they have. The page says so, and the box tries the next one by itself.
- A new box starts with the versions of the three programs that Denmates was tried with.

## 0.6.2 (2026-12-27)

A Mate says what it waits for.

- Before a Mate starts, the box now and then has to renew the sign-in at the AI service. Until now the page said "Working" meanwhile. Now it says that the Mate is signing in and at which service: in the picture, on its card and in the conversation. There is nothing you need to do.
- "Stop" works at once while a Mate waits for a sign-in that is being renewed for another one.
- French and Spanish: when a run fails the message says "la boîte" and "la caja", as everywhere else.

## 0.6.1 (2026-12-27)

Your Mates' answers read aloud, and a page that follows when you turn the screen.

- The page reads each new answer of a Mate out by itself, and nothing else: not what you wrote, not what the Mates write to each other, and in a family not what somebody else asked. On for children from the start and off for everybody else. In a family you set it for each person under Family, else under Settings.
- The loudspeaker at the top of the chat turns the sound off and on, on this device. The small one at an answer reads that answer again. Where reading aloud is off, the chat shows none of this.
- The voice comes from the browser, in the language of the page. Some browsers send the text to their maker for it. A device without a voice for your language says so.
- The page follows when you turn a tablet or a phone. On a tablet that stands on its side a child sees its burrow on the left and the conversation beside it, with the field to write in always on the screen; upright, one stands above the other. On a phone on its side the conversation has the screen to itself. A keyboard on the glass or a real one: both are fine.
- A box with 0.6.0 brings this version in from its own page: under Settings, "Version".

## 0.6.0 (2026-12-27)

Pictures in the chat, a new conversation by a button, and new versions with one click.

- Send your Mate pictures: choose them, paste them or drag them into the chat, up to four at a time. The page makes large ones smaller and leaves out what the camera wrote beside a photo, as the place. A Mate can cut a picture, turn it, brighten it, write on it, blur a part or put two together, and it draws plans and charts. What it made stands under its answer and opens large. It does not make photos or paintings.
- When a Mate's model cannot see pictures the page says so before you send. Of the free models the box takes one that can.
- "Stop" ends what a Mate is working on, at once. The Mate stays there and takes your next message.
- "New conversation" empties the window: the messages are deleted, and the Mate begins fresh. Its notes go too if you want that. What it has made stays. In a family only the admin does it for a child.
- Short, simple answers: at most three short sentences and one question at a time, more when asked. On for children from the start; under Family you set it for each person.
- A Mate no longer tells what stands in its notes when it begins fresh, unless you ask.
- New versions with one click: under Settings, "Version", the box says whether there is a newer one, what is new in it, and fetches it. The Mates, what they know, the sign-ins and the settings stay. If the new version does not come up, the one before runs again. Once a day the box asks GitHub. For this version itself you still need the installer once.
- When a subscription is used up for now, the Mate says so, with the day and the hour from which it goes on, and not only that the run stopped.
- On a phone the field to write in has a row of its own while you write.
- Two messages sent in the same second keep their order.

## 0.5.2 (2026-12-26)

Vibe answers a family at once again.

- In a family that uses Vibe with a Mistral subscription, a message sent after a pause could wait 15 minutes before the Mate began. The box renewed the sign-in, took the new one for an old one and waited for its end. It begins at once now.
- Not touched by it were a box for one person, Claude Code, the free models and API keys.

## 0.5.1 (2026-12-26)

Easier to install on Windows.

- Docker needs WSL, a part of Windows made by Microsoft. If it is missing or too old, the installer for Windows now says so and installs it on your yes, without Ubuntu, which Docker does not need. Then it asks you to restart Windows and to start it once more. Before, one had to type a command as administrator.
- The guides say so too, in the five languages.
- Whoever has 0.5.0 running needs nothing of this: the Mates and the page are the same.

## 0.5.0 (2026-12-26)

A home for the whole family.

- Denmates can hold a family: each person has an entrance of their own with a PIN, a concierge of their own and Mates of their own. One person, the admin, chooses for the others the models, whether they look things up on the internet, how many messages a day and what is allowed, and can read along. Every page of the others says so.
- Who may write to whom: two Mates of different persons write to each other when both sides allow it. The picture shows it, in both looks: a tunnel, a tunnel with a door, or none.
- The planner belongs to all: everybody tells it what they would like, and it knows who said what.
- What the Mates know has three levels: all, only mine, only one Mate.
- The box itself keeps the persons apart: every Mate runs as a user of its person and reaches that person's folder alone.
- A child asks for a new Mate, the admin says yes or no.
- A box for one person alone stays as it was. Setting up a family is in Settings.
- Italian, in every place that spoke four languages. The order: Deutsch, Français, Italiano, English, Español.
- The network page says first what one gains by Tailscale, with two pictures.
- Denmates is under the AGPL, version 3 or later. At the foot of every page a line leads to the source of this very version.
- Installed over an older version, the installer asks: keep what is there, or start anew? Kept, everything stays: the Mates, the sign-ins, the settings. Anew, Denmates is as on its first day, and the old folder stays on the computer with the date in its name.
- On a Mac, a compose.override.yml of your own is no longer overwritten.
- The box's start no longer looks for the system's programs in a folder the Mates can write to.
- That no Mate on Claude sends mail now holds for more than Gmail: whatever a connection calls its tool, one with send, reply or forward in its name is closed, for messages as in Slack too.
- Nor does a Mate on Claude invite anybody to an appointment, or answer an invitation. It enters appointments of your own; one with guests it proposes, and you enter it.
- Nor does it share a file, from Google Drive for example, or ask others for access to one. It proposes that too.

## 0.4.1 (2026-12-26)

- A Mate on Claude can no longer send mail. If your mailbox is connected to your Claude account, the Mate writes a
  draft there and you send it yourself. The rule is part of the box and no Mate can change it.

## 0.4.0 (2026-12-26)

The Mates' talk among themselves.

- A new view, reached from Home: what the Mates write to each other, each message in its own words with the
  answer below it. In German it is called Flurfunk, in English The grapevine.
- The picture shows a note on its way from one Mate's room to the other's while it is new.
- A Mate's chat shows what it asked other Mates and what they asked it.
- The help has a part on how Mates talk to each other: left alone they stay quiet, and three sentences to type
  that get them talking.
- The concierge chooses a new Mate's name, job and program itself and takes it on at once. It asks only when it
  cannot tell what the Mate is for.
- A Mate can be asked for by a name with a capital letter.
- Asked to become the expert for a field, a Mate no longer asks for what the message already says.

## 0.3.2 (2026-12-25)

- In a fresh box the first message could fail with "Model unavailable", when the free models the box prefers were
  at their limit: OpenCode's first list still names a model that is gone. The box now goes on to the next free
  model and reads the list again.

## 0.3.1 (2026-12-25)

From the first look at 0.3.0 on a phone.

- Speaking goes on through pauses until the person taps stop or presses Send, which waits for the last words.
  Two minutes without a word end it.
- Retiring or deleting a Mate stands on its card, under the model, as "Retire or delete". The concierge's card
  says that the concierge always stays.
- The choice of program names the program alone. The service's model is the first entry of the list of models,
  by name.
- "Vibe (Mistral)" is called Vibe.

## 0.3.0 (2026-12-25)

Skills, and what a Mate learns.

- A Mate's own view shows what it can do and knows: its skills and its fields of knowledge, each marked as
  from the box, its own, or for all.
- The help has a part on skills and what a Mate learns, with sentences to type as they stand.
- Three new skills of the box: `research`, `skill`, `learn-from`. A skill from elsewhere is read whole and
  summed up, and waits for the person's yes.
- Skills and knowledge for all Mates: `DENMATES/_shared`; taken back on the page under what all Mates know.
- A Mate on OpenCode searches the web, through one of five search services; a switch in Settings turns it off.
- An OpenCode run that could not answer a form is no longer shown as failed when it answered.
- An open page no longer starts OpenCode every few seconds.
- New: `bin/den-skills`. Template 5: at the first start of this version every Mate gets the box's new files; what
  a Mate changed is kept.

Known: when OpenCode's free models are at their limit, the box goes on with a slower one; an answer can then
take more than ten minutes.

## 0.2.1 (2026-12-25)

From the first install on a real computer: two things the person missed.

- A Mate can be retired, brought back and deleted for good. In its own view, folded under its files: retired,
  its folder moves with everything in it to `DENMATES/_archive`, and it does nothing and costs nothing. The
  start page lists the retired with "bring back" and "delete for good". Deleting asks once and names the
  Mate. The concierge can be neither retired nor deleted.
- What the person retired or deleted stays so. The box no longer makes the meal planner anew when its folder
  is missing; it notes what the person removed in `DENMATES/_removed.txt`. A new Mate cannot take a retired
  Mate's name; a deleted one's is free.
- After deleting the planner the concierge makes a fresh one: `den-spawn --shipped` lists what the box brings,
  and the concierge's skill looks there first.
- `den-send` to a retired or deleted Mate says so and writes nothing; an answer for a Mate that rests waits
  for it.
- Where an installer starts Docker Desktop or tells the person to open it, it now says that Docker Desktop's
  sign-in can be skipped and that Denmates needs no account at Docker. `README.txt` and the download page say
  the same.
- New: `bin/den-away`, `den-upgrade-beasts --one <dir>`. `den-team` lists only folders with a Mate's name.
- The download page's folder can be made anew for a version that is built already (`web/make.sh --version`).

Known: deleting a Mate for good removes its folder and Claude Code's conversations for it; what OpenCode and
Vibe keep of the conversations in their own stores stays.

## 0.2.0 (2026-12-25)

The image is built once and shipped. Nothing is built on the person's computer any more.

- `build-image.sh` builds a version's image from pinned parts, writes it to a file, loads that file again,
  starts it and asks for the page and a PDF. Only then the image counts as built. It builds for Intel and AMD
  computers, and for ARM computers on a build computer that can run ARM programs.
- The archive is small: the installers, `compose.yml`, the version, the image's name and checksums, the icon,
  a README for the person in four languages, the licence and the notices. It no longer carries the code, the
  mockups or the developer's notes.
- The image carries the licence and the notices for every part of others. The mockups are no longer in it.
- The archive and the image carry one number. An archive made between two numbers carries its commit too.
- The installers take the image in place of building it: from Docker when it is there already, else from its
  file in the unpacked folder or in one of the two folders above it, checked against its checksum, else by its
  name. When none of these works they say which file is missing and where to put it, and change nothing. An
  ARM computer takes the image for Intel and AMD while there is no other; Docker then runs it through its
  translation, more slowly.
- `pack.sh --with-image` also makes one archive per system that carries its image, so that a person downloads
  one file, unpacks it and starts the installer. The image's file is packed with gzip, which every Docker reads.
- An update is the installer of a newer version run over the installed one. The volume and the folder DENMATES
  stay. The image before is removed only when the new page answers; when it does not, the version before is
  started again and the installer says so. The same version run again changes nothing.
- `.env` keeps the lines a person added. The installers write only their own five.
- The uninstallers remove every image of the box, older versions too, and the one for Linux lists what it
  leaves, as the other two do.
- A loaded image counts under its name. Its id is compared only when the image was in Docker already or was
  fetched by its name: another Docker may know the same image by another id.
- The installers wait for the page by the clock, 120 seconds at most. The icon's file waits for the page too
  before it opens it.
- The same version run again makes the icon when a run before did not get that far.
- When the new version does not start, `.env` and the icon's file come back with the other files of the
  version before, and that version answers on its own port.
- Windows and macOS: when Docker Desktop is missing, the installer asks. On a yes it fetches Docker Desktop
  from Docker's own server for the computer's chip, lets the system check that the file is Docker's, and starts
  Docker's own installer: the Mac asks for the password, Windows asks for permission. Then it opens Docker
  Desktop, waits until Docker answers, ten minutes at most, and goes on. On a no, or when a step fails, it
  names Docker's page as before, and nothing of the fetch stays.
- The installers never accept Docker's terms for the person: that happens in Docker Desktop's own window.
  Before the question they say who may use Docker Desktop free of charge. The installer for Windows no longer
  uses `winget`. Docker Desktop is not in the archive and not in the image.
- Windows: Docker Desktop's program is looked for in both folders Docker installs itself to, and after a
  fresh install the installer finds the `docker` command without a new window.
- Windows: the icon's file finds its folder by itself, so a user name with a letter outside ASCII does no harm.
  When Docker Desktop cannot be installed or started, or the shortcut cannot be saved, the installer says that
  and not the opposite.
- macOS and Windows: a folder `image` that a version before 0.2.0 left in the program folder goes before the
  new files are copied. On these systems its name is the name of the new file `IMAGE`, which now stays.
- The uninstallers stop when Docker does not answer or the box stays in Docker. They say so, remove nothing
  more, and no longer say that Denmates is removed. Sign-ins that could not be deleted are named as such.
- `README.txt` says what to click in the blue window of Windows, and what to do when macOS offers the trash or
  does not open the uninstaller.
- The help says that a Mate can work for as long as the person likes, and in a folded part for the
  technically curious how: it writes its state into its files, and the box starts a fresh conversation at the
  size set in the settings. The settings say that what a Mate has noted stays.
- The source code of the parts of others in the image lies beside the download of each version, in the file
  `den-box-<version>-sources.tar`, made by `build-sources.sh` from the image itself.
- A download page in the four languages, made with the folder it lies in by `web/make.sh`: what Denmates is,
  the three downloads, the steps, Docker, the checksums, the notices, who offers it, and what happens to a
  visitor's request.

## 0.1.0 (2026-12-24)

The first box: the page, the Mates, the three AI programs fetched at the first start, the installers for
Linux, Windows and macOS. Each installer built the image on the person's computer.
