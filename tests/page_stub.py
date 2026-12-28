# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Make a copy of the page that runs on canned data instead of a box, for a look in a headless browser.

python3 tests/page_stub.py server/static/index.html out.html Deutsch off [helpers] [--look=c] [--width=390] [--first] [--installing] [--overcap] [--freewait] [--open]

  language   Deutsch, Français, Italiano, English, Español, or any other name (the page then stays English)
  network    off, https, step (the one more link for https), busy (https being set up), plain (on, https off),
             signin (waiting for the sign-in), missing (no Tailscale in the box)
  helpers    how many, 0 to 13 (default 4)
  --look=c      the look the run is made in: d (the burrow, the default) or c (the floor plan)
  --width=390   run the page in a frame that wide (and 844 high): out.html then holds the frame, out.frame.html the
                page. A headless Chrome window is never narrower than 500 px while a page runs, so this is the way
                to exercise the page at a phone's width (with --hide-scrollbars, else a scrollbar takes 15 px).
                Screenshots do not need it: there --window-size is enough.
  --first       no language chosen yet: the page opens the language dialog, then offers the look once
  --installing  the AI programs are not installed yet
  --open        a box that cannot keep its sign-ins and keys from the Mates: Settings and the help say so
  --overcap     today's costs through an API key have reached the daily limit: the Mate on a key is stopped by it
  --freewait    every free model pauses for the next 40 minutes: the Mates on the free model wait
  --family=admin|grown|child|door|new, --family-old   a family (ticket 29, part 3) with an exercise of its own: tests/page_family.py

The copy answers every request of the page itself: a small pretend box in the browser. It decides each Mate's
state by the same rule as the box (mate_state in server/den.py; here rule() in BOX_JS). The page's typefaces
(/fonts/... on a box) are taken from the files on disk, static/fonts/ beside the page, so the copy shows them.

Check: google-chrome --headless=new --disable-gpu --no-sandbox --hide-scrollbars --window-size=1280,900 --virtual-time-budget=6000 --dump-dom file://$PWD/out.html
  (without --window-size the window is 800 px wide and the page shows its narrow layout; a run made with --width=390
  needs no --window-size)
  After loading, the copy uses every function of the page (each view, a helper, chat, files, pause, the sign-in
  panel, keys, the saves, language, network, light and dark, the report for whoever helps, the help's folded part
  for the technically curious) in the look asked for.
  Ticket 15: a question a Mate marked (its words on the card, on the start page and in the chat; gone at once when
  the person writes), a chat of forty messages (it scrolls inside its own area, the field stays in reach, a
  pretend keyboard does not cover it), the model on a Mate's card and a model of its own, the microphone with a
  stand-in for the browser's speech recognition, the sign of a Mate at work from the moment a message is sent,
  and that the switch "Ruhig" is gone while the hook ?ruhig=1 and the device's setting still hold the page still.
  Ticket 14: what all Mates know about the person (the card on the start page with the number of notes, the view
  with one row per note, who noted it and when, the sentence about the AI service, the file's place; a note is
  changed and removed by its mark and the list is never sent back; a note a Mate adds meanwhile closes nothing
  and stays; what looks like a password is refused; a note changed elsewhere is refused and the list shown anew).
  Ticket 16: an answer in Markdown (its marks become elements, a heading only a little larger than the text, code
  and a table that scroll inside their own boxes, links that show their address; an answer without Markdown as
  high and as wide as before; hostile answers, of which nothing runs and nothing but the page's own elements
  stands in the chat; an answer of 200,000 characters; the question's card without marks; a copy of a whole
  answer as the Mate wrote it; the person's own message as typed), the word "Modell" before its choice, the
  short sentence at the microphone's first use, look C's working word apart from the witty line, and the
  person's own note under the list of what all Mates know. The time an answer takes by the real clock is
  measured by tests/time_markdown.js, and the page's Markdown code is tried on its own by tests/check_markdown.js.
  Ticket 24: a Mate goes into retirement, comes back, or is deleted for good (the way out folded under a Mate's
  files and nowhere else, none for the concierge; the one question before deleting, with the Mate's name, two
  buttons and nothing to type, closed by Escape without a request; two presses that send one request; a refusal
  of the box said where the person pressed; the retired listed on the start page with bring back and delete for
  good, gone from the list of Mates, the picture and the switcher; the request to delete naming the Mate once
  more and where it lies; the help's part). The pretend box answers these requests as mate_away in server/den.py.
  Ticket 30: what Tailscale is good for on the network page (the gain and two pictures before the steps, side by side
  or on a phone one below the other, each look its own; one folded line behind the address where Tailscale is on;
  not shown where the box has none).
  Ticket 20: routines (a Mate's card with those it has, one begun, the steps above the conversation, the yes under the question or beside its step, a
  change, the button that sends a Mate on, one ended after a question; long and hostile titles). Against the real server: tests/check_routine_page.py.
  Ticket 18: what the Mates made (the card and the line on the start page, asked for when the page opens and when a Mate has
  ended a run, not with each look at the state; the view with everything by Mate; a small program that runs is a link, one
  that does not is none; start, stop and its last lines there and in the Mate's view; the box's word about a fall in the
  person's language; the address as a link in an answer; the help's part). The programs themselves: tests/check_serve_page.py.
  Ticket 25: what a Mate can do and knows (one card in a Mate's view under its files: its skills and its fields,
  each marked as from the box, its own or for all; the skills of the box folded away, in the box's order and in
  the person's words; a line read from a skill's file shown as text only; the fold kept as the person left it; a
  Mate with nothing of its own), the help's part on skills and what a Mate learns (six pieces, seven things to
  type as they stand, the sentence on trust, where a search goes, and the skills of the box by the box's own
  list, the same list that marks them in a Mate's view), what all Mates share in the view of what all Mates know
  (who shared it and when; taking back asked once in the row and sent as kind and name; Escape and Cancel
  without a request; something taken back meanwhile; a refusal of the box), and web search for Mates on OpenCode
  on OpenCode's card (on from the start, switched off and on at the box, the sentence when the box could not set
  OpenCode's file). The pretend box answers as skills_view, shared_view and shared_change in server/den.py; the
  skills of the box are read from the template's folder, in the order bin/den-skills gives them.
  Ticket 19: what the Mates write to each other: the quiet card on the start page (the newest two, each in its own
  words without marks; asked for once and again only when the box's mark changes), the view (the newest first; who
  to whom, both names as ways to the Mates; the answer or that it is awaited, with that Mate's state; a chain of
  hand-offs as one card in the order written, with its count and the limit in plain words; a retired and a deleted
  Mate by name without a way; a hostile message of which nothing runs; a long one opened and closed; a witty line
  above each message, not one of the four before it, the same after a new look; nothing yet, with a sentence to type),
  the picture (a note's way between every two rooms stays in the tunnels, or goes through the doors and touches no
  wall; it sets out at the sender's and ends at the receiver's; whoever gets it notices; it goes on where it was when
  the picture is drawn anew; the answer sets out when its question has arrived; under less motion nothing moves and
  the note lies at the door; a sender or receiver without a room breaks nothing), a Mate's own chat (what it asked
  others at its place in time, and only in its own chat), and the help's part on how Mates talk to each other (ticket
  27). The pretend box answers as grapevine, grapevine_now and asked_others in server/den.py.
  It puts a Mate into each of the seven states and looks whether the card, the picture, the chat and the
  service's card say the same. In the middle it changes
  the look from every view, with a chat text typed, a folder and a sign-in open, and looks whether anything was
  lost. In each view it also measures: nothing wider than the screen, every target at least 24 px, the words of
  the picture inside the picture and clear of the next room's. It asks the browser's own list of fonts whether
  each typeface was loaded from the box's folder and whether words are drawn with it. Look C's own words (the witty line of a room,
  the Latin name, the scale) must show in look C, on one line, in their place and clear of the drawing, beside
  the plain words; look D must show none of them. It writes at the end of the page:
  CHECKS:<how many> ERRORS:[...]   Required: ERRORS:[]
Look: add ?shot=1 to the address and nothing is touched after loading; ?view=start|helfer|einstellungen|hilfe|netzwerk,
  ?h=<helper>, ?theme=dark, ?ruhig=1 and ?look=c are the page's own. shot=login, tslogin, files, keys, dialog,
  look (the choice of the look at the first start) or report (the help with the report for whoever helps) opens
  that part. Ticket 22: shot=tech the help with the part for the technically curious open (not scrolled: take a
  high window). shot=run shows the concierge's conversation with a run going (the steps under the open message),
  shot=nofree the same conversation when no free model answers, shot=signin a run that waits for a sign-in. Ticket 15: shot=ask a Mate with a marked question
  (with ?view=start the start page, else its own view), shot=long a chat of forty messages, shot=anew the question before a new conversation, shot=model a Mate with
  a model of its own (with ?view=einstellungen the services' cards), shot=sent a message just sent, shot=mic the
  field with the microphone, shot=listen the same while it listens. On a phone the chat comes first and is as
  high as the screen: take the phone's own size (--window-size=390,844); the Mate's card stands below it
  (--window-size=390,1900 shows both). Ticket 14: ?view=wissen&shot=1 shows what all Mates know about the person,
  shot=knowedit the same with a note open to change, shot=knowarm with a note about to be removed, shot=knowlong
  with more notes than a fresh start is handed. Ticket 16: shot=md a Mate's answer in Markdown with a marked
  question (at=top: the chat at the answer's first line, else at the question; with ?view=start the start page
  with the question's card), shot=knownew what all Mates know with a note of the person's own half written.
  Ticket 24: shot=away a Mate's view (?view=helfer&h=<mate>) with the way out open on its card, shot=delask
  the question before deleting it; shot=retired the start page with two retired Mates, their list open,
  shot=retdel the question before deleting one of them. The way out and the list stand low on the page: take a
  high window (--window-size=1280,1750 for a Mate's view, 1280,2150 for the start page; 390,2600 on a phone).
  Ticket 25: shot=skills a Mate's view (?h=<mate>) with what it can do and knows (fold=1: the skills of the box
  open), shot=learn the help with its part on skills and what a Mate learns, shot=shared what all Mates share in
  the view of what all Mates know (empty=1: nothing shared yet), shot=sharedarm the same with the question before
  one is taken back, shot=websearch the settings with web search for Mates on OpenCode (ws=off: switched off,
  ws=broken: the box could not set OpenCode's file). These stand low on the page: take a high window, or bring
  the part into sight with see=%23skills, see=%23help-skills, see=.shared, see=.ws.
  Ticket 19: shot=vine what the Mates write to each other (empty=1: nothing yet, open=1: a long text opened, full=1: a
  chain at the limit), shot=vinecard the start page with the card (it stands under the Mates: take a high window),
  shot=slips the concierge's chat with what it asked others and what others asked it (at=top: from its beginning),
  shot=talking the help with the part on how Mates talk to each other (low on the page: take a high window),
  shot=post the picture with a message on its way, held still: from= and to= (the Mates' names; from the concierge to
  nutrition), kind=answer, way=0.45 (how far it is; 1 arrived, 1.1 whoever gets it notices), many=1 (three at once);
  with ruhig=1 the still mark at the receiver's door.
  see=<a selector> brings that part of the page into sight after any of these (see=.service: the program and the
  model on a Mate's card; see=%23knowadd: the field for the person's own note).
  google-chrome --headless=new --disable-gpu --no-sandbox --hide-scrollbars --window-size=1280,900
      --virtual-time-budget=6000 --screenshot=out.png "file://$PWD/out.html?shot=1&theme=dark"
"""
import sys, json, re, pathlib

args = [a for a in sys.argv[1:] if not a.startswith("--")]
flags = {a for a in sys.argv[1:] if a.startswith("--")}
look = "c" if "--look=c" in flags else "d"
width = next((int(a.split("=")[1]) for a in flags if a.startswith("--width=")), 0)
first = "--first" in flags
src, out, lang, net = args[0], args[1], args[2], args[3]
count = int(args[4]) if len(args) > 4 else 4
code = {"deutsch": "de", "english": "en", "français": "fr", "español": "es", "italiano": "it"}.get(lang.lower(), "en")

nets = {
 "off": {"available": True, "state": "off"},
 "https": {"available": True, "state": "on", "name": "den.tail1a2b3.ts.net", "ips": ["100.64.0.7"], "serving": True, "https": True, "https_busy": False, "https_link": ""},
 "step": {"available": True, "state": "on", "name": "den.tail1a2b3.ts.net", "ips": ["100.64.0.7"], "serving": True, "https": False, "https_busy": True, "https_link": "https://login.tailscale.com/f/serve?node=abc123"},
 "busy": {"available": True, "state": "on", "name": "den.tail1a2b3.ts.net", "ips": ["100.64.0.7"], "serving": True, "https": False, "https_busy": True, "https_link": ""},
 "plain": {"available": True, "state": "on", "name": "den.tail1a2b3.ts.net", "ips": ["100.64.0.7"], "serving": True, "https": False, "https_busy": False, "https_link": ""},
 "signin": {"available": True, "state": "needs sign-in", "name": "", "ips": [], "serving": False},
 "missing": {"available": False, "state": "missing"},
}

# Helpers as a box could hold them. The job line is whatever the helper's own ROLE.md says, here in the page's language.
# name, theme the box sends (None: the page picks by rule), state, job in de / en / fr / es / it
# The Mate on "vibe" runs on an API key (the Mistral key is set) and has a model of its own ("mine"). The Mate
# "auto" has a question for the person: its canned conversation ends with an answer that holds one (below, "ask").
POOL = [
 ("concierge", None, {"open": 1}, ("First helper.",) * 5),   # its canned conversation ends with a message that has no answer yet
 ("nutrition", None, {"busy": True, "open": 1, "harness": "vibe", "mine": {"model": "mistral-large-4-0", "lost": False, "small": False},
                      "session": {"context_tokens": 23400, "window": 128000, "limit": 60000, "runs": 4}}, ("Meals.",) * 5),
 ("hausaufgaben", "study", {"last": {"ok": False, "at": "2026-12-24T09:10:00+00:00"}},
  ("Hilft den Kindern bei den Hausaufgaben.", "Helps the children with homework.", "Aide les enfants à faire leurs devoirs.", "Ayuda a los niños con los deberes.", "Aiuta i bambini con i compiti.")),
 ("garten", "garden", {"loop": False, "open": 1},
  ("Führt den Kalender für den Gemüsegarten.", "Keeps the calendar for the vegetable garden.", "Tient le calendrier du potager.", "Lleva el calendario del huerto.", "Tiene il calendario dell'orto.")),
 ("reisen", None, {"open": 2},
  ("Plant Reisen und Ausflüge.", "Plans trips and outings.", "Prépare les voyages et les sorties.", "Planifica viajes y excursiones.", "Organizza viaggi e gite.")),
 ("finanzen", None, {"session": {"context_tokens": 51000, "window": 200000, "limit": 60000, "runs": 9}},
  ("Behält Rechnungen und Fristen im Blick.", "Keeps an eye on bills and deadlines.", "Surveille les factures et les échéances.", "Vigila las facturas y los plazos.", "Tiene d'occhio bollette e scadenze.")),
 ("haushalt", None, {"busy": True, "open": 1},
  ("Verteilt die Aufgaben im Haushalt.", "Shares out the chores at home.", "Répartit les tâches de la maison.", "Reparte las tareas de casa.", "Distribuisce le faccende di casa.")),
 ("lesen", None, {"loop": False},
  ("Schlägt Bücher vor und merkt sich, was gefiel.", "Suggests books and remembers what you liked.", "Propose des livres et retient ce qui a plu.", "Propone libros y recuerda lo que gustó.", "Propone libri e ricorda quali sono piaciuti.")),
 ("auto", None, {},
  ("Erinnert an Werkstatt, TÜV und Reifen.", "Reminds you of the garage, the inspection and the tyres.", "Rappelle le garage, le contrôle technique et les pneus.", "Recuerda el taller, la ITV y los neumáticos.", "Ricorda officina, revisione e gomme.")),
 ("musik", None, {"last": {"ok": True, "at": "2026-12-24T08:40:00+00:00"}},
  ("Übt mit dir und stellt Listen zusammen.", "Practises with you and puts lists together.", "S'exerce avec vous et compose des listes.", "Practica contigo y prepara listas.", "Si esercita con te e prepara le scalette.")),
 ("post", None, {"open": 3, "loop": False},
  ("Sortiert Briefe und schreibt Antworten vor.", "Sorts letters and drafts answers.", "Trie le courrier et prépare les réponses.", "Ordena las cartas y prepara respuestas.", "Smista le lettere e prepara le risposte.")),
 ("fotos", None, {},
  ("Ordnet die Fotos der Familie.", "Puts the family's photos in order.", "Range les photos de la famille.", "Ordena las fotos de la familia.", "Mette in ordine le foto di famiglia.")),
 ("sternwartefuerdiekinderzimmer", None, {},
  ("Ein Helfer mit einem sehr langen Namen.", "A helper with a very long name.", "Un assistant au nom très long.", "Un ayudante con un nombre muy largo.", "Un aiutante con un nome lunghissimo.")),
]
col = ["de", "en", "fr", "es", "it"].index(code)
agents = []
for name, theme, st, job in POOL[:count]:
    a = {"name": name, "job": job[col], "busy": False, "loop": True, "harness": "opencode", "open": 0, "last": None, "mine": None,
         "session": {"context_tokens": None, "window": None, "limit": None, "runs": None}}
    a.update(st)
    if theme:
        a["theme"] = theme
    agents.append(a)
if "--overcap" in flags and count > 1:
    agents[1]["busy"] = False   # at the limit the Mate on a key is not started

inst = "--installing" not in flags
free = "opencode/deepseek-v4.1-flash-free"
state = {
 "settings": {"daily_cap_usd": 5.0, "language": None if "--first" in flags else lang, "opencode_model": "",
              "claude_model": "", "vibe_model": "", "grok_model": "", "antigravity_model": "",
              "refresh_tokens": 200000, "look": "d" if first else look, "password": net not in ("off", "missing")},
 "harnesses": {"claude": {"title": "Claude Code", "help": "", "installed": inst, "signed_in": False, "test": None, "login_running": False},
               "vibe": {"title": "Vibe", "help": "", "installed": inst, "signed_in": True if inst else False, "test": None, "login_running": False},
               # Grok is signed in to, Antigravity is not
               "grok": {"title": "Grok", "help": "", "installed": inst, "signed_in": inst, "test": None, "login_running": False},
               "antigravity": {"title": "Antigravity", "help": "", "installed": inst, "signed_in": False, "test": None, "login_running": False},
               "opencode": {"title": "OpenCode", "help": "", "installed": inst, "signed_in": None, "login_running": False,
                            "test": {"ok": True, "running": False, "secs": 4, "text": "ready"} if inst else None}},
 "models": {"claude": {"list": ["opus", "claude-fable-5-2", "sonnet", "haiku"], "chosen": "", "auto": "claude-fable-5-2", "fixed": False,
                       "names": {"opus": "Opus 5.6", "claude-fable-5-2": "Fable 5.2", "sonnet": "Sonnet 5.6", "haiku": "Haiku 5.5"}},
            "vibe": {"list": ["mistral-large-4-0", "mistral-5-0-flash", "mistral-5-0-nano", "zai-glm-5-3"] if inst else [], "chosen": "", "auto": "mistral-5-0-flash", "fixed": False},
            "grok": {"list": ["grok-4.6", "grok-4.5"] if inst else [], "names": {"grok-4.6": "grok-4.6", "grok-4.5": "grok-4.5"}, "chosen": "", "auto": "grok-4.6", "fixed": False},
            "antigravity": {"list": [], "names": {}, "chosen": "", "auto": "", "fixed": False}},
 "min_window": 200000, "free": {"wait_until": None, "blocked": []},
 "opencode": {"fixed": False, "auto": free if inst else "", "chosen": "", "preferred": True, "small": 0,
              "models": [free, "opencode/mimo-v2.6-flash-free", "opencode/flint-v1.1-free", "openai/gpt-5.5"] if inst else [],
              "data": {"opencode/flint-v1.1-free": "learns"} if inst else {},
              "before": [{"id": "cred1", "service": "openai", "name": "ChatGPT"}] if inst else []},   # connected in an earlier version
 "agents": agents, "network": nets[net],
 # ticket 24: the Mates the person retired (none at first), where the archive lies, and the Mate that always stays
 "retired": [], "archive": ["_archive"], "keeper": "concierge",
 "keys": {"ANTHROPIC_API_KEY": False, "MISTRAL_API_KEY": True, "OPENAI_API_KEY": False, "OPENROUTER_API_KEY": False, "DEEPSEEK_API_KEY": False},
 "install": "", "costs": {"today_usd": 5.0 if "--overcap" in flags else 0.42, "cap_usd": 5.0, "uncounted_usd": 1.8, "counted": [],
                          "per_agent": {"nutrition": 5.0 if "--overcap" in flags else 0.42} if count > 1 else {}},
 "version": "0.5.0",
 "box": {"version": "0.5.0", "own": [], "looked": "2026-12-24T06:00:00+00:00", "step": "", "problem": "", "failed": "", "newer": "", "way": "", "news": []},   # ticket 40
 "update": {"versions": {"claude": "2.1.119 (Claude Code)", "vibe": "1.4.2", "grok": "1.0.116", "antigravity": "1.6.4", "opencode": "0.9.14"} if inst else {},
            "last": "2026-12-24T06:00:00+00:00", "running": False, "failed": None},
}
hello = {"de": ("Hallo", "Hallo! Wobei kann ich helfen?", "Was kannst du?"), "en": ("Hello", "Hello! What can I help with?", "What can you do?"),
         "fr": ("Bonjour", "Bonjour ! En quoi puis-je aider ?", "Que savez-vous faire ?"), "es": ("Hola", "¡Hola! ¿En qué puedo ayudar?", "¿Qué sabes hacer?"),
         "it": ("Ciao", "Ciao! In che cosa posso aiutarti?", "Che cosa sai fare?")}[code]
talk = {"concierge": [{"id": "t1", "q": hello[0], "a": hello[1], "from": None, "re": None},
                      {"id": "t2", "q": hello[2], "a": None, "from": None, "re": None}],
        "nutrition": [{"id": "t1", "q": "Drei Abendessen ab Montag. Mia mag keinen Fisch.", "a": "Gern. Montag: Nudeln mit Gemüse.\nDienstag: Hähnchen mit Reis.\nMittwoch: Linsensuppe.\n\nDie Einkaufsliste liegt bei meinen Dateien.", "from": None, "re": None},
                      {"id": "t2", "q": "Was wächst im Januar?", "a": "Feldsalat und Grünkohl.", "from": "garten", "re": None},
                      {"id": "t3", "q": "Feldsalat und Grünkohl.", "a": None, "from": "garten", "re": "t0"}],
        # as the box hands an answer with a marked question over: what stands before the question, and the question's words
        "auto": [{"id": "t1", "q": "Wann muss das Auto zum TÜV?", "a": "Im März 2027. Die Werkstatt hat am 9. und am 16. März Zeit.",
                  "ask": "Welchen der beiden Tage soll ich für dich anfragen?", "from": None, "re": None}]}
# An answer in Markdown (ticket 16), as a Mate writes one: a heading, bold and italic, a list with one level under
# it, a numbered list, a table, code in a line and in a block, a line across, a link with words and a bare address,
# and a marked question that holds marks too. shot=md shows it; the exercise looks at what the page makes of it.
MD_ANSWER = {"q": "Was essen wir diese Woche?",
  "a": """## Plan für die Woche

Hier ist der **Plan** für *drei* Abende. Die Einkaufsliste liegt als `einkauf.md` bei meinen Dateien.

- **Montag:** Nudeln mit Gemüse
- **Dienstag:** Hähnchen mit Reis
  - ohne Fisch, wegen Mia
  - dauert 30 Minuten
- **Mittwoch:** Linsensuppe

### So geht die Suppe

1. Zwiebeln und Möhren schneiden
2. Linsen 20 Minuten kochen
3. Mit Essig abschmecken

| Tag | Essen | Zeit |
|:----|:------|-----:|
| Mo | Nudeln mit Gemüse | 25 min |
| Di | Hähnchen mit Reis | 30 min |
| Mi | Linsensuppe | 40 min |

```
linsen: 250 g
moehren: 3
zwiebeln: 2   # eine reicht auch, wenn sie groß ist
```

---

Die Seite dazu: [Wochenplan](/m/nutrition/2026-12-28_woche/) und das Rezept unter https://example.org/rezepte/linsensuppe.
""",
  "ask": "Soll ich für **Donnerstag** auch etwas planen, zum Beispiel `Pfannkuchen`, oder esst ihr bei [Oma](https://example.org/oma)?"}
# What all Mates know about the person (ticket 14), as the box hands it to the page: a mark of the line, the day,
# who noted it ("": the person, on the page or by hand in the file; a line written by hand has no day), the words.
notes = {"de": ["Zur Familie gehören Anna, Tom und die Kinder Mia (9) und Ben (6).", "Mia isst keinen Fisch.", "Wir kaufen samstags ein, meistens auf dem Markt.",
                "Anna arbeitet dienstags und donnerstags lang. An diesen Tagen kocht Tom, und es soll schnell gehen: höchstens eine halbe Stunde am Herd, lieber etwas aus dem Ofen, und nichts, was man lange schneiden muss.",
                "Der Hund heißt Bello."],
         "en": ["The family: Anna, Tom and the children Mia (9) and Ben (6).", "Mia does not eat fish.", "We shop on Saturdays, mostly at the market.",
                "Anna works late on Tuesdays and Thursdays. On those days Tom cooks, and it has to be quick: half an hour at the stove at most, rather something from the oven, and nothing that takes long to chop.",
                "The dog is called Bello."],
         "fr": ["La famille : Anna, Tom et les enfants Mia (9 ans) et Ben (6 ans).", "Mia ne mange pas de poisson.", "Nous faisons les courses le samedi, le plus souvent au marché.",
                "Anna travaille tard le mardi et le jeudi. Ces jours-là, Tom cuisine, et il faut que ce soit rapide : une demi-heure aux fourneaux au plus, plutôt un plat au four, et rien de long à couper.",
                "Le chien s'appelle Bello."],
         "es": ["La familia: Anna, Tom y los niños Mia (9) y Ben (6).", "Mia no come pescado.", "Compramos los sábados, casi siempre en el mercado.",
                "Anna trabaja hasta tarde los martes y los jueves. Esos días cocina Tom, y tiene que ser rápido: media hora en la cocina como mucho, mejor algo al horno, y nada que haya que picar mucho rato.",
                "El perro se llama Bello."],
         "it": ["La famiglia: Anna, Tom e i bambini Mia (9) e Ben (6).", "Mia non mangia pesce.", "Facciamo la spesa il sabato, quasi sempre al mercato.",
                "Anna lavora fino a tardi il martedì e il giovedì. In quei giorni cucina Tom, e deve essere una cosa veloce: mezz'ora ai fornelli al massimo, meglio qualcosa al forno, e niente che si debba tagliare a lungo.",
                "Il cane si chiama Bello."]}[code]
know = {"stamp": 1, "made": 0, "left_out": 0, "entries": [
    {"id": "k%d" % i, "when": day, "who": who, "text": text} for i, (day, who, text) in enumerate(zip(
        ["2026-12-20", "2026-12-21", "2026-12-22", "2026-12-23", ""], ["concierge", "nutrition", "", "garten", ""], notes))]}
# The typefaces: on a box the page asks for /fonts/<file>. A copy opened from a file has no box, so it names the
# files on disk. Every address a font rule names must be a file of that folder.
fontdir = pathlib.Path(src).resolve().parent / "fonts"
page = open(src, encoding="utf-8").read()
fonts = re.findall(r"@font-face\{[^}]*?src:url\(([^)]*)\)", page)
assert fonts and len(fonts) == page.count("@font-face"), "a font rule without one address"
for f in fonts:
    assert re.fullmatch(r"/fonts/[\w.-]+\.woff2", f) and (fontdir / f.rsplit("/", 1)[-1]).is_file(), "not a font file of the box: " + f
assert not re.search(r"url\(\s*[\"']?(https?:)?//", page), "the page names an address on another host"
REPORT = """Denmates: what a helper needs
made 2026-12-24 11:40 CET (UTC+0100), box version 0.1.0
language: Deutsch · look: d · page password: no · daily limit: 5.0 USD · starting fresh after 200000 tokens · smallest window: 200000

AI programs
- Claude Code: version 2.1.119 (Claude Code) · installed: yes · signed in: no · model: automatic · paid through a key: no · key in the box: no · last test: none
- Vibe: version 1.4.2 · installed: yes · signed in: yes · model: automatic · paid through a key: yes · key in the box: yes · last test: none
- OpenCode: version 0.9.14 · installed: yes · signed in: unknown · model: opencode/deepseek-v4.1-flash-free · paid through a key: no · last test: ok, 4 s
keys in the box: MISTRAL_API_KEY (names only)

Updates of the programs
last one that went well: 2026-12-24T06:00:00+00:00 · running now: no
last try: went well

Mates
- concierge: rest · on opencode · costs money: no · open messages: 0 · started: yes · last run: none since the box started
- nutrition: work · on vibe · costs money: yes · open messages: 1 · started: yes · last run: ok, 41 s, at 2026-12-24T09:12:00+00:00

The server's last lines (UTC)
10:39:58 tick nutrition vibe continue
"""
# Ticket 25: what a Mate can do and knows. The skills of the box are the folders of the template, in the order the
# box's command gives them (ORDER in bin/den-skills), so the pretend box names them as the box does. A Mate's own
# skills and fields, and what all Mates share, are canned: name and the line the box read from the file. One line
# holds marks of HTML, as a skill from elsewhere could; one shared thing was laid by hand (nobody's name).
appdir = pathlib.Path(src).resolve().parent.parent.parent
order = re.search(r"^ORDER = \(([^)]*)\)", (appdir / "bin" / "den-skills").read_text(encoding="utf-8"), re.M)
order = re.findall(r'"([^"]+)"', order.group(1)) if order else []
box_skills = sorted((f.parent.name for f in (appdir / "template" / ".agents" / "skills").glob("*/SKILL.md")),
                    key=lambda n: (order.index(n) if n in order else len(order), n))
assert len(box_skills) >= 9, "the skills of the box were not found in the template"
state["skills"] = {"box": box_skills, "shared": ["_shared"], "stamp": "1"}
state["apart"] = "closed" if "--open" in flags else ""   # one person: may the Mates' runs get at the sign-ins and keys (part in server/den.py)
state["websearch"] = {"on": True, "problem": ""}   # on from the start (WEBSEARCH_DEFAULT in server/den.py)
state["settings"]["opencode_websearch"] = True
own = {"concierge": {"skills": [["spawn", "Set up a new Mate in this box from the template."],
                                ["boese", "Ein Skill von woanders <img src=x onerror=\"window.__pwn=1\"> mit <b>Marken</b> & einem \"Zitat\"."]],
                     "fields": [["balkon", "Welche Pflanzen überstehen Frost auf einem Nordbalkon?"]]},
       "nutrition": {"skills": [["plan-week", "Plan the household's meals for some days or a week, with amounts, recipe pages and a shopping list for the phone."],
                                ["shopping-list", "Give or update the shopping list for a planned week."],
                                ["review-week", "Take in how a cooked week went, so that the next plan is better."],
                                ["add-ingredient", "Add an ingredient that is missing from ref/catalog.csv."],
                                ["wochenrueckblick", "Fasst die Woche in fünf Sätzen zusammen."]],
                     "fields": [["vorrat", "Wie lange hält sich was im Vorratsschrank?"]]}}
shared = {"stamp": 1, "items": [
    {"kind": "skill", "name": "wochenrueckblick", "what": "Fasst die Woche in fünf Sätzen zusammen.", "by": "nutrition", "on": "2026-12-24"},
    {"kind": "field", "name": "balkon", "what": "Welche Pflanzen überstehen Frost auf einem Nordbalkon?", "by": "concierge", "on": "2026-12-25"},
    {"kind": "skill", "name": "von-hand", "what": "Ein Skill, den jemand von Hand in den Ordner gelegt hat.", "by": "", "on": ""}]}
# Ticket 19: what the Mates write to each other, as grapevine() in server/den.py gives it, the newest first; `ago`:
# minutes before now (the pretend box makes the times of it). One that is awaited; a chain of three hand-offs whose
# answers came back from the inside out; one in Markdown; a long one with a longer answer, cut by the box; one of
# which only the answer is left, because the Mate that was asked is retired; one of a Mate that is not here any more.
vw = {"de": ("Was können wir morgen zu viert frühstücken? Es soll schnell gehen, und Mia mag keinen Fisch.",
             "Plan bitte das Essen für das Gartenfest: zwölf Leute, am Samstag, draußen.",
             "Was ist am Samstag reif? Ich plane das Essen für das Gartenfest.",
             "Sind am Samstag alle Kinder da, oder schreibt jemand eine Arbeit?",
             "Alle da. Die Mathearbeit ist erst am Dienstag.",
             "**Feldsalat** und **Grünkohl**, dazu die letzten Möhren.\n\nErnten könnt ihr zu dritt, die Kinder sind da.",
             "Das Menü steht:\n\n1. Möhrensuppe aus dem Garten\n2. Grünkohl vom Blech mit Kartoffeln\n3. Apfelkuchen\n\nDie Einkaufsliste liegt bei meinen Dateien.",
             "Wie viel Platz braucht Zucchini?", "Gut **einen Quadratmeter** je Pflanze. Zwei Pflanzen reichen für euch vier.",
             "Ben soll morgen über den Igel erzählen. Schreib mir bitte alles auf, was in ein Referat für die zweite Klasse gehört.",
             "Der Igel ist ein Säugetier und wird etwa so groß wie ein Brot. Er hat 6.000 bis 8.000 Stacheln.\n\nErzähl das am besten in kleinen Schritten.",
             "Drei Fragen für den Quizabend sind fertig: eine zu Tieren, eine zu Flüssen, eine zu Käse.", "Wann geht der letzte Zug aus Bern?"),
      "en": ("What could the four of us have for breakfast tomorrow? It has to be quick, and Mia does not like fish.",
             "Please plan the food for the garden party: twelve people, on Saturday, outside.",
             "What is ripe on Saturday? I am planning the food for the garden party.",
             "Are all the children there on Saturday, or does anyone have a test?",
             "All there. The maths test is not until Tuesday.",
             "**Lamb's lettuce** and **kale**, and the last of the carrots.\n\nThree of you can pick them, the children are there.",
             "The menu is ready:\n\n1. Carrot soup from the garden\n2. Kale from the oven with potatoes\n3. Apple cake\n\nThe shopping list is with my files.",
             "How much room does a courgette need?", "A good **square metre** a plant. Two plants are enough for the four of you.",
             "Ben has to talk about the hedgehog tomorrow. Please write down everything that belongs in a talk for the second year.",
             "The hedgehog is a mammal and grows about as big as a loaf of bread. It has 6,000 to 8,000 spines.\n\nBest told in small steps.",
             "Three questions for the quiz night are done: one on animals, one on rivers, one on cheese.", "When does the last train leave Bern?"),
      "fr": ("Que pouvons-nous manger demain matin, à quatre ? Il faut que ce soit rapide, et Mia n'aime pas le poisson.",
             "Prépare le repas de la fête au jardin : douze personnes, samedi, dehors.",
             "Qu'est-ce qui est mûr samedi ? Je prépare le repas de la fête au jardin.",
             "Tous les enfants sont là samedi, ou quelqu'un a un contrôle ?",
             "Tous là. Le contrôle de maths n'est que mardi.",
             "De la **mâche** et du **chou frisé**, avec les dernières carottes.\n\nVous pouvez cueillir à trois, les enfants sont là.",
             "Le menu est prêt :\n\n1. Soupe de carottes du jardin\n2. Chou frisé au four avec des pommes de terre\n3. Gâteau aux pommes\n\nLa liste de courses est dans mes fichiers.",
             "Combien de place faut-il à une courgette ?", "Un bon **mètre carré** par plante. Deux plantes suffisent pour vous quatre.",
             "Ben doit parler du hérisson demain. Note-moi tout ce qu'il faut pour un exposé de CE1.",
             "Le hérisson est un mammifère, à peu près gros comme un pain. Il a de 6 000 à 8 000 piquants.\n\nÀ raconter par petites étapes.",
             "Trois questions sont prêtes pour la soirée quiz : une sur les animaux, une sur les fleuves, une sur le fromage.", "À quelle heure part le dernier train de Berne ?"),
      "es": ("¿Qué podemos desayunar mañana los cuatro? Tiene que ser rápido, y a Mia no le gusta el pescado.",
             "Prepara la comida de la fiesta en el jardín: doce personas, el sábado, fuera.",
             "¿Qué está maduro el sábado? Estoy preparando la comida de la fiesta.",
             "¿Están todos los niños el sábado, o alguien tiene examen?",
             "Todos. El examen de mates es el martes.",
             "**Canónigos** y **col rizada**, con las últimas zanahorias.\n\nPodéis recoger entre tres, los niños están.",
             "El menú está listo:\n\n1. Sopa de zanahoria del huerto\n2. Col rizada al horno con patatas\n3. Tarta de manzana\n\nLa lista de la compra está en mis archivos.",
             "¿Cuánto sitio necesita un calabacín?", "Un buen **metro cuadrado** por planta. Con dos plantas tenéis para los cuatro.",
             "Ben tiene que hablar mañana del erizo. Apúntame todo lo que hace falta para una charla de segundo.",
             "El erizo es un mamífero, más o menos del tamaño de un pan. Tiene de 6.000 a 8.000 púas.\n\nMejor contarlo paso a paso.",
             "Hay tres preguntas listas para la noche de concurso: una de animales, una de ríos y una de queso.", "¿A qué hora sale el último tren de Berna?"),
      "it": ("Che cosa possiamo mangiare domani a colazione in quattro? Deve essere una cosa veloce, e a Mia il pesce non piace.",
             "Prepara il menu della festa in giardino: dodici persone, sabato, all'aperto.",
             "Che cosa è maturo sabato? Sto preparando il menu della festa in giardino.",
             "Sabato ci sono tutti i bambini, o qualcuno ha una verifica?",
             "Ci sono tutti. La verifica di matematica è solo martedì.",
             "**Valerianella** e **cavolo riccio**, con le ultime carote.\n\nPotete raccogliere in tre, i bambini ci sono.",
             "Il menu è pronto:\n\n1. Zuppa di carote dell'orto\n2. Cavolo riccio al forno con patate\n3. Torta di mele\n\nLa lista della spesa è tra i miei file.",
             "Quanto spazio serve a una zucchina?", "Un buon **metro quadrato** per pianta. Due piante bastano per voi quattro.",
             "Domani Ben deve parlare del riccio. Scrivimi tutto quello che ci vuole per una ricerca di seconda elementare.",
             "Il riccio è un mammifero, grande più o meno come una pagnotta. Ha da 6.000 a 8.000 aculei.\n\nMeglio raccontarlo a piccoli passi.",
             "Tre domande per la serata quiz sono pronte: una sugli animali, una sui fiumi, una sul formaggio.", "A che ora parte l'ultimo treno da Berna?")}[code]


def exch(id_, frm, to, ago, q, a=None, done=None, hops=1, chain="", ask=None, q_cut=False, a_cut=False):
    return {"id": id_, "from": frm, "to": to, "ago": ago, "q": q, "q_cut": q_cut, "a": a, "ask": ask, "a_cut": a_cut, "done": done, "hops": hops, "chain": chain or id_}


vine = {"stamp": 1, "max_hops": 6, "more": False, "fresh": [], "exchanges": [
    exch("nutrition/e9", "concierge", "nutrition", 2, vw[0]),
    exch("hausaufgaben/e7", "garten", "hausaufgaben", 64, vw[3], vw[4], 63, 3, "nutrition/e5"),
    exch("garten/e6", "nutrition", "garten", 66, vw[2], vw[5], 61, 2, "nutrition/e5"),
    exch("nutrition/e5", "concierge", "nutrition", 68, vw[1], vw[6], 58, 1, "nutrition/e5"),
    exch("garten/e4", "nutrition", "garten", 60 * 25, vw[7], vw[8], 60 * 25 - 2),
    exch("concierge/e3", "hausaufgaben", "concierge", 60 * 27, vw[9], (vw[10] + "\n\n") * 8, 60 * 27 - 3, a_cut=True),
    exch("quiz/e2", "concierge", "quiz", 60 * 24 * 6, None, vw[11], 60 * 24 * 6 - 4),
    exch("concierge/e1", "reisebuero", "concierge", 60 * 24 * 9, vw[12])]}
state["grapevine"] = {"stamp": "1", "fresh": [], "max_hops": 6}
fam_mode = next((a.split("=")[1] for a in flags if a.startswith("--family=")), "")
sys.dont_write_bytecode = True
import page_family  # noqa: E402  (beside this file)
box = {"vine": vine, "state": state, "talk": talk, "free": free, "want": lang, "code": code, "look": look, "first": first, "fonts": len(fonts),
       "report": REPORT, "freewait": "--freewait" in flags, "know": know, "md": MD_ANSWER, "own": own, "shared": shared,
       "family": page_family.family(fam_mode, code, count if len(args) > 4 else 9, "--family-old" in flags, state, look) if fam_mode else None}

BOX_JS = r"""
<script>
// A pretend box: it answers the page's requests from canned data and notes every call.
(function () {
  window.__err = []; window.__calls = [];
  window.onerror = function (m, s, l, c) { __err.push("script error: " + m + " @" + l + ":" + c); };
  window.addEventListener("unhandledrejection", function (e) { __err.push("rejection: " + String(e.reason && e.reason.stack || e.reason)); });
  var B = window.__box = __BOX__, term = {}; B.t0 = Date.now();
  // Ticket 20: the planner's own routine, with the titles of its file; one with long and hostile titles; one that is not ready
  B.rt = {nutrition: [{name: "week", title: "The week's plan", what: "x", ready: true, last: null, steps: [["Your wishes", "ask"], ["A draft of the week", ""], ["Your yes to the draft", "yes"], ["Recipes and shopping list", ""], ["Cook and eat", "person"], ["Looking back: what was good?", "ask"]].map(function (x) { return {title: x[0], kind: x[1]}; })},
                      {name: "lang", title: "Steuerunterlagenzusammenstellungsvorbereitung <b>2026</b>", what: "x", ready: true, last: 1, steps: ["yes", "", "person", "", "yes", "", "ask", "", "", "", "", ""].map(function (k, i) { return {title: "Schritt <img src=x onerror=\"window.__pwn=1\"> mit einem langen Titel Nummer " + (i + 1), kind: k}; })},
                      {name: "halb", title: "Noch nicht fertig", what: "", ready: false, last: null, steps: []}]};
  B.haltSays ="Gestoppt. Schreib mir wieder, wenn es weitergehen soll.";
  // a browser that was offered the look before, except at the first start
  try { if (B.first) localStorage.removeItem("den-look-asked"); else localStorage.setItem("den-look-asked", "1"); } catch (e) {}
  var agent = function (n) { return B.state.agents.find(function (a) { return a.name === n; }); };
  // A stand-in for the browser's speech recognition (ticket 15): the page starts and stops it, the exercise lets it
  // hear words, end by itself or fail. Nothing is recorded and no request is made.
  function Rec() { Rec.made.push(this); this.lang = ""; this.interimResults = false; this.continuous = true; this.on = false; }
  Rec.made = [];
  Rec.prototype.start = function () { if (Rec.broken) throw new Error("cannot start"); this.on = true; };
  Rec.prototype.end = function () { this.on = false; if (this.onend) this.onend({}); };
  Rec.prototype.stop = function () { var me = this; setTimeout(function () { me.end(); }, 0); };
  Rec.prototype.abort = Rec.prototype.stop;
  Rec.prototype.hear = function (parts) {   // [[words, final?], ...] as the browser's list of results
    var list = parts.map(function (x) { var r = [{transcript: x[0], confidence: 0.9}]; r.isFinal = !!x[1]; return r; });
    if (this.onresult) this.onresult({resultIndex: 0, results: list}); };
  Rec.prototype.fail = function (code) { if (this.onerror) this.onerror({error: code}); this.end(); };
  window.__Rec = Rec; window.SpeechRecognition = Rec;
  try { if (!window.isSecureContext) Object.defineProperty(window, "isSecureContext", {value: true, configurable: true}); } catch (e) {}
  if (B.freewait) B.state.free.wait_until = new Date(Date.now() + 40 * 60000).toISOString();
  // What the box decides for the page: whether a service is paid through an API key, and each Mate's one state.
  // The same rule as mate_state and costs_money in server/den.py, on the pretend box's own facts.
  function paid(h, own) {   // own: the Mate's own model where it has one
    var s = B.state, o = s.opencode || {}, m = own || o.chosen || o.auto || "";
    if (h === "claude") return !!s.keys.ANTHROPIC_API_KEY;
    if (h === "vibe") return !!s.keys.MISTRAL_API_KEY;
    if (/^opencode\/.*-free$/.test(m)) return false;
    var k = {anthropic: "ANTHROPIC_API_KEY", mistral: "MISTRAL_API_KEY", openai: "OPENAI_API_KEY", openrouter: "OPENROUTER_API_KEY", deepseek: "DEEPSEEK_API_KEY"}[m.split("/")[0]];
    return k ? !!s.keys[k] : Object.keys(s.keys).some(function (x) { return s.keys[x]; });
  }
  // The question a Mate has for the person, as asks() in server/den.py finds it: the newest answer the person reads
  // (to the person, or to what a Mate sent back or the box wrote) that holds one; none once the person wrote last.
  function cut(text, n) { var x = String(text || "").split(/\s+/).filter(Boolean).join(" "); if (x.length <= n) return x;
    var head = x.slice(0, n - 4), i = head.lastIndexOf(" "); if (i >= Math.floor(n / 2)) head = head.slice(0, i);
    return head.replace(/[ ,;:.]+$/, "") + " ..."; }
  function question(a) {
    var list = (B.talk || {})[a.name];
    if (!list) return a.asks ? {id: "x", text: "?", short: "?"} : null;   // a pretend box without conversations (the check of the rule)
    for (var i = list.length - 1; i >= 0; i--) { var m = list[i];
      if (m.from && m.from !== "box" && !m.re) continue;
      if (m.a == null) { if (m.from) continue; return null; }
      if (m.ask) return {id: m.id, text: m.ask, short: cut(m.ask, 160)};
      if (!m.from) return null; }
    return null;
  }
  function rule() {
    var s = B.state, cap = s.costs.cap_usd > 0 && s.costs.today_usd >= s.costs.cap_usd, wait = !s.opencode.chosen && s.free.wait_until;
    s.agents.forEach(function (a) {
      var failed = !!(a.last && a.last.ok === false), st, hold = null, own = a.mine && !a.mine.lost ? a.mine.model : "";
      a.paid = paid(a.harness, own);
      a.question = question(a) || a.waits20 || null;   // waits20: a step of a routine that needs the person, without a question of the Mate
      if (!a.busy && a.loop && cap && a.paid) st = "limit";
      else if (!a.busy && a.loop && a.harness === "opencode" && !own && wait) st = "wait";
      else if (a.busy || (a.loop && a.open && !s.update.running)) st = "work";
      else if (!a.open && !failed && a.question) st = "need";
      else if (a.loop && !failed) { st = "rest"; hold = a.open ? "update" : null; }
      else if (!a.loop) st = "pause";
      else { st = "problem"; hold = a.open ? "update" : null; }
      a.state = st; a.hold = hold; a.until = st === "wait" ? s.free.wait_until : null;
      a.now = a.busy && a.run ? a.run : null;
      a.waits_free = !!(a.harness === "opencode" && !own && a.open && wait);
    });
    s.costs.counted = Object.keys(s.harnesses).filter(function (h) { return paid(h) || s.agents.some(function (a) { return a.paid && a.harness === h; }); });
  }
  B.rule = rule;   // the pretend box of a family asks for it too
  var TREE = {"": [{name: ".agents", dir: true, size: null}, {name: "talk", dir: true, size: null}, {name: "work", dir: true, size: null},
                   {name: "AGENTS.md", dir: false, size: 2140}, {name: "ROLE.md", dir: false, size: 640}, {name: "STATE.md", dir: false, size: 912}],
              "work": [{name: ".keep", dir: false, size: 0}, {name: "2026-12-28_woche", dir: true, size: null}, {name: "plan.md", dir: false, size: 1834},
                       {name: "fotos-2026.zip", dir: false, size: 48234567}],
              "work/2026-12-28_woche": [{name: "index.html", dir: false, size: 5210}, {name: "brief an müller.pdf", dir: false, size: 20480}, {name: "week.json", dir: false, size: 900}],
              ".agents": [], "talk": []};
  // Ticket 18: the small programs that Mates made, as programs_for in server/den.py gives them, and what each said last.
  var prog = function (mate, name, state, title, what) { return {name: name, what: what, title: title, url: "/s/" + mate + "/" + name + "/", file: "/" + name, path: "work/" + name + "/app.py", state: state}; };
  B.progs = {concierge: [prog("concierge", "einkauf", "runs", "Einkaufsliste", "Für alle in der Familie"), prog("concierge", "quiz", "failed", "Einmaleins-Quiz", "Punkte für zwei")]}; B.progOut = {einkauf: "", quiz: 'Traceback: <b>KeyError</b> "points"'};
  var PAGES = [{file: "2026-12-28_woche/index.html", folder: "2026-12-28_woche", first: true, kind: "page", url: "/m/concierge/2026-12-28_woche/", title: "Woche ab 28. Dezember 2026"},
               {file: "2026-12-28_woche/brief an müller.pdf", folder: "2026-12-28_woche", first: false, kind: "pdf", url: "/m/concierge/2026-12-28_woche/brief%20an%20m%C3%BCller.pdf", title: "brief an müller.pdf"}]; window.PAGES18 = PAGES;
  var TEXT = {"work/plan.md": "# Plan\n\n- Montag: Nudeln mit Gemüse\n- Dienstag: Hähnchen mit Reis\n", "work/fotos-2026.zip": "(file too large to show)",
              "AGENTS.md": "# Rules\n", "ROLE.md": "# Role\n\n## Job\n\nFirst helper.\n", "STATE.md": "# State\n"};
  function route(method, path, query, body) {
    var m, s = B.state, a, t;
    if (path === "/api/state") { rule();
      s.grapevine = {stamp: String(B.vine.stamp), max_hops: B.vine.max_hops, fresh: B.vine.fresh.map(function (f) { return Object.assign({}, f, {age: Math.round((Date.now() - f.born) / 1000)}); }).filter(function (f) { return f.age <= 60; })}; s.know = {count: B.know.entries.length, stamp: String(B.know.stamp)}; s.skills.stamp = String(B.shared.stamp); return s; }
    // Ticket 25: what all Mates share, as shared_view and shared_change in server/den.py answer: the list, and one
    // thing taken back by its kind and its name. B.sharedFail: the exercise lets the box refuse the next one once.
    if (path === "/api/shared") {
      var SH = B.shared, all = function (more) { return Object.assign({items: SH.items, where: ["_shared"]}, more || {}); };
      if (method === "GET") return all();
      if (Object.keys(body).sort().join() !== "kind,name,remove" || body.remove !== true) { __err.push("the page sent the box something else than a kind, a name and remove: " + JSON.stringify(body)); return all({error: "what"}); }
      if (B.sharedFail) { var sf = B.sharedFail; B.sharedFail = null; return all({error: sf}); }
      var si = SH.items.findIndex(function (x) { return x.kind === body.kind && x.name === body.name; });
      if (si < 0) return all({error: "gone"});
      SH.items.splice(si, 1); SH.stamp++; return all({ok: true});
    }
    // Ticket 19: what the Mates write to each other, as grapevine() in server/den.py answers: the newest first; ?n=
    // the newest few. It is read only.
    if (path === "/api/grapevine") {
      if (method !== "GET") { __err.push("the page tried to change what the Mates write to each other"); return {error: "not found"}; }
      var few = Number(query.get("n") || 60), iso = function (m) { return m == null ? null : new Date(Math.floor(B.t0 / 1000) * 1000 - m * 60000).toISOString().replace(".000Z", "+00:00"); };
      return {more: B.vine.more || B.vine.exchanges.length > few, max_hops: B.vine.max_hops, stamp: String(B.vine.stamp), exchanges: B.vine.exchanges.slice(0, few).map(function (x) {
        return {id: x.id, from: x.from, to: x.to, at: iso(x.ago), q: x.q, q_cut: x.q_cut, a: x.a, ask: x.ask, a_cut: x.a_cut, answered: x.a == null && !x.ask ? null : iso(x.done), hops: x.hops, chain: x.chain}; })};
    }
    if (path === "/api/know") {   // what all Mates know about the person: the list, and one note changed or removed by its mark
      var K = B.know, known = function (more) { return Object.assign({entries: K.entries, left_out: K.left_out, where: ["_household", "about.md"], max: 300, stamp: String(K.stamp)}, more || {}); };
      if (method === "GET") return known();
      var tidy = function (x) { return String(x || "").split(/\s+/).filter(Boolean).join(" "); }, secret = function (x) { return /passwor[dt]\s+(is|ist)\s|sk-[A-Za-z0-9_-]{16,}/i.test(x); };
      if ("add" in body) {   // the person's own note (ticket 16): the same rules as a Mate's entry; the same thing is not noted twice
        if (Object.keys(body).length !== 1) __err.push("the page sent the box more than the new note's words: " + JSON.stringify(body));
        var own = tidy(body.add), same = function (x) { return x.toLowerCase().replace(/[.!]+$/, ""); };
        if (!own) return known({error: "empty"});
        if (own.length > 300) return known({error: "long"});
        if (secret(own)) return known({error: "secret"});
        if (K.entries.some(function (e) { return same(e.text) === same(own); })) return known({ok: true, added: false});
        K.entries.push({id: "n" + (++K.made), when: "2026-12-25", who: "", text: own}); K.stamp++; return known({ok: true, added: true});
      }
      if (Object.keys(body).some(function (k) { return ["id", "text", "remove"].indexOf(k) < 0; })) __err.push("the page sent the box more than one note's mark and words: " + JSON.stringify(body));
      var at = K.entries.findIndex(function (e) { return e.id === body.id; });
      if (at < 0) return known({error: "gone"});
      if (body.remove) K.entries.splice(at, 1);
      else { var said = tidy(body.text);
        if (!said) return known({error: "empty"});
        if (secret(said)) return known({error: "secret"});
        if (said !== K.entries[at].text) K.entries[at] = {id: "n" + (++K.made), when: "2026-12-25", who: "", text: said}; }
      K.stamp++; return known({ok: true});
    }
    if (method === "GET" && path === "/api/report") return {text: B.report};
    // Ticket 24: a Mate goes into retirement, comes back, or is deleted for good, as mate_away in server/den.py
    // answers. A retired Mate is no Mate of the list: it stands in s.retired with its name, job and day. The
    // concierge is refused. Deleting must name the Mate once more and say where it lies, and nothing else.
    // B.awayFail: the exercise lets the box refuse the next of these requests once, with that code.
    if (method === "POST" && (m = path.match(/^\/api\/agents\/([a-z0-9]+)\/(retire|restore|delete)$/))) {
      var nm = m[1], op = m[2], at = s.agents.findIndex(function (x) { return x.name === nm; }), rt = s.retired.findIndex(function (x) { return x.name === nm; });
      if (B.awayFail) { var why = B.awayFail; B.awayFail = null; return {error: "refused", code: why}; }
      if (nm === s.keeper && op !== "restore") { __err.push("the page asked the box to " + op + " the Mate that always stays"); return {error: "The concierge always stays: it cannot be retired or deleted.", code: "keeper"}; }
      B.away = B.away || {};
      if (op === "retire") {
        if (Object.keys(body).length) __err.push("the page sent more than the Mate's name to retire it: " + JSON.stringify(body));
        if (at < 0) return rt >= 0 ? {ok: true, already: true} : {error: "no such agent"};
        B.away[nm] = s.agents[at]; s.retired.push({name: nm, job: s.agents[at].job, since: "2026-12-25", moving: null}); s.agents.splice(at, 1); return {ok: true}; }
      if (op === "restore") {
        if (Object.keys(body).length) __err.push("the page sent more than the Mate's name to bring it back: " + JSON.stringify(body));
        if (rt < 0) return at >= 0 ? {ok: true, already: true} : {error: "no such agent"};
        s.agents.push(B.away[nm]); s.retired.splice(rt, 1); return {ok: true}; }
      if (body.name !== nm || (body.where !== "here" && body.where !== "archive") || Object.keys(body).length !== 2) {
        __err.push("the page asked to delete a Mate without naming it once more and saying where it lies, or sent more: " + JSON.stringify(body)); return {error: "unsure", code: "unsure"}; }
      if (body.where === "here") { if (at < 0) return {error: "no such agent"}; s.agents.splice(at, 1); }
      else { if (rt < 0) return {error: "no such agent"}; s.retired.splice(rt, 1); }
      return B.awayLeft ? {ok: true, left: ["_archive", ".deleting-" + nm + "-1a2b3c"]} : {ok: true};
    }
    if (path === "/api/made") return {made: s.agents.map(function (x) { return {mate: x.name, programs: B.progs[x.name] || [], pages: x.name === "concierge" ? PAGES : []}; }).filter(function (x) { return x.programs.length || x.pages.length; })};
    if ((m = path.match(/^\/api\/agents\/([a-z0-9]+)\/(\w+)$/))) {
      a = agent(m[1]); if (!a) return {error: "no such agent"};
      if (method === "GET" && m[2] === "talk") { rule();   // as the box: the conversation, and the helper as it is this second
        return {talk: B.talk[a.name] || [], sent: (B.sent || {})[a.name] || [], open: [], anew: !!(B.begun || {})[a.name], mate: {state: a.state, hold: a.hold, until: a.until, busy: !!a.busy, open: a.open, now: a.now, question: a.question}}; }
      if (method === "GET" && m[2] === "pages") return {pages: a.name === "concierge" ? PAGES : [], programs: (B.progs[a.name] || [])};
      if (m[2] === "program") {   // one of them, with what it said last; the person starts it, or stops it. B.progFail: it does not end in time, once
        var pr = (B.progs[a.name] || []).find(function (x) { return x.name === (method === "GET" ? query.get("name") : body.name); }); if (!pr) return {error: "not found"};
        if (method === "POST") { if (Object.keys(body).sort().join() !== "do,name" || ["start", "stop"].indexOf(body.do) < 0) __err.push("the page sent something else than which program and what to do: " + JSON.stringify(body));
          if (B.progFail) { B.progFail = false; return {error: "running"}; } pr.state = body.do === "stop" ? "stopped" : "starts"; if (body.do === "start") setTimeout(function () { if (pr.state === "starts") pr.state = "runs"; }, 900);
          return {ok: true, program: Object.assign({out: B.progOut[pr.name]}, pr)}; }
        return Object.assign({out: B.progOut[pr.name]}, pr); }
      // Ticket 20: a routine is begun, a step gets its yes, the Mate is sent on, one is ended: as routine_change in server/den.py. B.rt: what each Mate has.
      if (method === "POST" && m[2] === "routine") { var rl = a.routines = a.routines || [], ri = rl.findIndex(function (x) { return x.name === body.name; }), rg = rl[ri];
        if (Object.keys(body).sort().join() !== {start: "do,name,text", yes: "at,do,name,text", go: "do,name", stop: "do,name"}[body.do]) __err.push("the page sent something else for a routine: " + JSON.stringify(body));
        if (body.do === "yes" && (!rg || rg.at !== body.at || !rg.kind)) return {error: "step"};
        if (body.do === "stop") { rl.splice(ri, 1); return {ok: true}; }
        if (body.do === "start") { var rs = B.rt[a.name].find(function (x) { return x.name === body.name; }); rl.push({name: rs.name, title: rs.title, steps: rs.steps, at: 1, kind: rs.steps[0].kind, since: Date.now() / 1000, stands: false}); }
        if (body.do === "yes") { rg.at++; rg.kind = rg.steps[rg.at - 1].kind; rg.since = Date.now() / 1000; }
        if (body.text) { (B.talk[a.name] = B.talk[a.name] || []).push({id: "r" + __calls.length, q: body.text, a: "ok", ask: null, from: null, re: null, at: Date.now() / 1000, done: Date.now() / 1000}); a.question = null; } return {ok: true}; }
      if (method === "GET" && m[2] === "skills") {   // as SKILLS.view in bin/den-skills: the box's, its own, and what all Mates share
        if (B.skillsFail) return {error: "the box cannot say"};
        var mine = B.own[a.name] || {skills: [], fields: []}, has = function (list, nme) { return list.some(function (x) { return x[0] === nme; }); };
        var gave = function (kind, nme) { return B.shared.items.some(function (x) { return x.kind === kind && x.name === nme && x.by === a.name; }); };
        var rest = function (kind, list) { return B.shared.items.filter(function (x) { return x.kind === kind && !(x.by === a.name && has(list, x.name)); })
          .map(function (x) { return {name: x.name, from: "all", what: x.what, by: x.by, on: x.on}; }); };
        return {skills: s.skills.box.map(function (nme) { return {name: nme, from: "box"}; })
                  .concat(mine.skills.map(function (x) { return {name: x[0], from: "own", what: x[1], all: gave("skill", x[0])}; }), rest("skill", mine.skills),
                          a.name === "concierge" ? [{name: "hat-keinen-ort", from: "elsewhere", what: "x"}] : []),
                fields: mine.fields.map(function (x) { return {name: x[0], from: "own", what: x[1], all: gave("field", x[0])}; }).concat(rest("field", mine.fields)), routines: B.rt[a.name] || []}; }
      if (method === "GET" && m[2] === "files") { var p = query.get("path") || "";
        return p in TREE ? {path: p || ".", entries: TREE[p]} : p in TEXT ? {path: p, text: TEXT[p]} : {error: "not found"}; }
      if (method === "POST" && m[2] === "message") { if (!body.text) return {error: "empty"};
        var mid = "n" + __calls.length;
        (B.talk[a.name] = B.talk[a.name] || []).push({id: mid, q: body.text, a: null, from: null, re: null}); a.open++; return {ok: true, id: mid}; }
      if (method === "POST" && m[2] === "harness" && s.harnesses[body.harness]) { if (a.harness !== body.harness) a.mine = null; a.harness = body.harness; return {ok: true}; }
      if (method === "POST" && m[2] === "model") {   // the Mate's own model: one its service offers, or "" to follow the service again
        var offers = a.harness === "opencode" ? s.opencode.models : (s.models[a.harness] || {}).list || [];
        if (body.model && offers.indexOf(body.model) < 0) return {error: "This service does not offer that model."};
        a.mine = body.model ? {model: body.model, lost: false, small: false} : null; return {ok: true}; }
      // Ticket 37: the person stops the run that is going, as halt in server/den.py answers. B.haltFails: the box cannot, once.
      if (method === "POST" && m[2] === "halt") {
        if (Object.keys(body).length) __err.push("the page sent more than the Mate's name to stop its run: " + JSON.stringify(body));
        if (B.haltFails) { B.haltFails = false; return {error: "no such agent"}; }
        if (B.haltStill) { B.haltStill = false; return {ok: true, was: true, still: true}; }   // it has not ended yet, and will
        var left = (B.talk[a.name] || []).filter(function (x) { return x.a == null; }), ran = !!a.busy || left.length > 0; a.busy = false; delete a.run;
        left.forEach(function (x) { x.a = B.haltSays; }); a.open = 0;
        return {ok: true, was: ran}; }
      // Ticket 39: a new conversation, as anew in server/den.py answers. B.anewFail: the box cannot, once.
      if (method === "POST" && m[2] === "anew") {
        if (Object.keys(body).join() !== "notes" || typeof body.notes !== "boolean") __err.push("the page sent something else than whether the notes go: " + JSON.stringify(body));
        if (B.anewFail) { B.anewFail = false; return {error: "x", code: "running"}; }
        B.talk[a.name] = []; if (B.sent) B.sent[a.name] = [];
        a.open = 0; a.busy = false; a.run = null; a.last = null; B.begun = B.begun || {}; B.begun[a.name] = true;
        return {ok: true}; }
      if (method === "POST" && (m[2] === "start" || m[2] === "stop")) { a.loop = m[2] === "start"; return {ok: true}; }
    }
    if (method === "POST" && path === "/api/settings") {
      if (body.language) s.settings.language = String(body.language).trim().slice(0, 40);
      if ("daily_cap_usd" in body) s.costs.cap_usd = s.settings.daily_cap_usd = Math.max(0, Number(body.daily_cap_usd));
      if ("refresh_tokens" in body) s.settings.refresh_tokens = Math.min(Math.max(Math.trunc(Number(body.refresh_tokens)), 10000), 500000);
      if ("opencode_model" in body) { s.settings.opencode_model = s.opencode.chosen = body.opencode_model || ""; s.opencode.auto = body.opencode_model || B.free; }
      ["claude", "vibe", "grok", "antigravity"].forEach(function (h) { if ((h + "_model") in body) s.settings[h + "_model"] = s.models[h].chosen = body[h + "_model"] || ""; });
      if (body.look === "c" || body.look === "d") s.settings.look = body.look;
      if ("opencode_websearch" in body) {   // web search for Mates on OpenCode: on or off, and nothing else in the request
        if (typeof body.opencode_websearch !== "boolean" || Object.keys(body).length !== 1) __err.push("the page sent the box something else than on or off for web search: " + JSON.stringify(body));
        s.settings.opencode_websearch = s.websearch.on = body.opencode_websearch === true; }
      return s.settings;
    }
    if (method === "POST" && path === "/api/keys") { for (var k in body) if (k in s.keys) s.keys[k] = !!body[k]; return {ok: true}; }
    if (method === "POST" && path === "/api/password") {
      s.settings.password = !!body.password; return {ok: true}; }
    if (method === "POST" && path === "/api/box/look") { s.box = Object.assign({}, s.box, B.newBox || {}, {step: ""}); return {ok: true, box: s.box}; }
    if (method === "POST" && path === "/api/box/renew") { if (typeof body.now !== "boolean") window.__err.push("whether runs are ended is said with a yes or no"); if (B.boxBusy && !body.now) return {error: "working", names: B.boxBusy}; s.box = Object.assign({}, s.box, {step: "fetch"}); return {ok: true}; }
    if (method === "POST" && path === "/api/update") { s.update.running = true;
      setTimeout(function () { s.update.running = false; s.update.last = "2026-12-24T11:30:00+00:00"; }, 200); return {ok: true}; }
    if (method === "POST" && (m = path.match(/^\/api\/test\/(\w+)$/)) && s.harnesses[m[1]]) { s.harnesses[m[1]].test = {running: false, ok: true, secs: 3, text: "ready"}; return {ok: true}; }
    if (method === "POST" && path === "/api/network/tailscale/https") { if (s.network.state !== "on") return {error: "Connect Tailscale first."}; s.network.https_busy = true; return {ok: true}; }
    if (method === "POST" && path === "/api/network/tailscale/off") { s.network = {available: true, state: "off"}; delete term.tailscale; return {ok: true}; }
    if ((m = path.match(/^\/api\/login\/([\w-]+)(?:\/(\w+))?$/)) && (s.harnesses[m[1]] || m[1] === "tailscale")) {
      var h = m[1], act = m[2] || "start"; t = term[h];
      if (method === "GET") { if (!t) return {alive: false, screen: "", urls: []}; t.polls++;
        return {screen: "Welcome.\n\nOpen this link in your browser:\n" + (t.polls > 1 ? t.url : "...") + "\n\nPaste the code here >", urls: t.polls > 1 ? [t.url] : [], alive: !t.done, code: t.done ? 0 : null}; }
      if (act === "part") { s.opencode.before = s.opencode.before.filter(function (x) { return x.id !== body.id; }); return {ok: true}; }
      if (act === "start") {
        if (h === "tailscale") {
          if (!s.network.available) return {error: "Tailscale is not in this box."};
          s.network = {available: true, state: "needs sign-in", name: "", ips: [], serving: false}; }
        term[h] = {polls: 0, done: false, url: h === "tailscale" ? "https://login.tailscale.com/a/1a2b3c4d5e6f" : "https://example.org/oauth/authorize?client=den&code_challenge=AbCdEf0123456789AbCdEf0123456789&state=xyz"};
        return {ok: true}; }
      if (act === "input") { if (t && body.text) t.done = true; return {ok: !!t}; }
      if (act === "stop") { delete term[h]; return {ok: true}; }
    }
    __err.push("the page asked for something the box does not have: " + method + " " + path);
    return {error: "not found"};
  }
  window.fetch = async function (u, opt) {
    var method = (opt && opt.method) || "GET", body = opt && opt.body ? JSON.parse(opt.body) : undefined, hd = (opt && opt.headers) || {};
    __calls.push(method + " " + u + (body ? " " + JSON.stringify(body) : ""));
    // the box refuses a request that changes something unless it is JSON and carries the page's own header
    if (method !== "GET" && (hd["Content-Type"] !== "application/json" || hd["X-Den"] !== "1")) { __err.push("a request the box would refuse (no JSON or no X-Den: 1): " + method + " " + u);
      return {ok: false, status: 403, json: async function () { return {error: "refused"}; }}; }
    if (String(u).indexOf("/api/") !== 0) { __err.push("request outside the box's own API: " + u); return {ok: false, status: 404, json: async function () { return {error: "not found"}; }}; }
    var parts = String(u).split("?"), res = route(method, parts[0], new URLSearchParams(parts[1] || ""), body || {});
    return {ok: true, status: 200, json: async function () { return JSON.parse(JSON.stringify(res)); }};
  };
})();
</script>
"""

RUN_JS = r"""
<script>
// After loading: use every function of the page once and note what goes wrong.
(async function () {
  var E = window.__err, n = 0, q = new URLSearchParams(location.search), B = window.__box, shot = q.get("shot");
  var wait = function (ms) { return new Promise(function (r) { setTimeout(r, ms || 60); }); };
  var ok = function (c, what) { n++; if (!c) E.push("not as expected: " + what); };
  var called = function (s) { return __calls.some(function (c) { return c.indexOf(s) === 0; }); };
  var click = function (el, what) { if (!el) { E.push("nothing to press: " + what); return; } el.dispatchEvent(new MouseEvent("click", {bubbles: true, cancelable: true})); };
  var change = function (el, v) { el.value = v; el.dispatchEvent(new Event("input", {bubbles: true})); el.dispatchEvent(new Event("change", {bubbles: true})); };
  var shown = function () { return $$(".view").filter(function (s) { return !s.hidden; }).map(function (s) { return s.id; }).join(","); };
  var words = function () { return ["header", "main", "footer", "#nav-bottom"].map(function (s) { return $(s).textContent; }).join(" "); };
  // What the eye would catch, measured: nothing wider than the screen, every target at least 24 px, the words
  // of the picture inside the picture and the words of one room clear of the next room's.
  var seen = function (e) { var r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== "hidden"; };
  // Look C's own words: the witty line of a room, the Latin name, the scale. In look C each one shows where it
  // belongs, beside the plain words; where it can be seen it stays on one line, in its place, clear of the drawing.
  // Any other look shows none of them.
  var over = function (a, b) { return a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1; };
  var rects = function (root, sel) { return [].slice.call(root.querySelectorAll(sel)).map(function (e) { return e.getBoundingClientRect(); }); };
  function guide(what) {
    if (B.family) return;   // the field guide's lines are held against a box with one person
    var mine = Object.keys(D.en).filter(function (k) { return k.indexOf("c_") === 0; });
    n++;
    if (LOOK !== "c") {
      // what the person sees: the view that is open, the bars, a dialog (a view that is closed is drawn anew when it opens)
      if ($$(".c-wit, .c-latin, .c-scale").filter(seen).length) E.push(what + ": look " + LOOK + " shows a piece of the field guide");
      var all = $$("header, .view, footer, #nav-bottom, .dlg").filter(function (e) { return !e.hidden; }).map(function (e) { return e.textContent; }).join(" ");
      mine.forEach(function (k) { if (all.indexOf(t(k)) >= 0) E.push(what + ": look " + LOOK + " says a line of the field guide: " + t(k)); });
      return;
    }
    if (!S) return;
    var hs = S.agents.map(vm), bad = function (x) { E.push(what + ": " + x); };
    $$(".c-wit, .c-scale").filter(seen).forEach(function (e) { var f = getComputedStyle(e); n++;
      if (f.fontFamily.indexOf("Caveat") !== 0 || f.fontSizeAdjust !== "0.4") bad("a note of the field guide is not in the hand: " + e.textContent + " (" + f.fontFamily.slice(0, 24) + ", " + f.fontSizeAdjust + ")"); });
    if (view === "start") {
      [["#scene-wide", "a.room"], ["#scene-stack", "a.tile"]].forEach(function (p) {
        var pic = $(p[0]), vis = seen(pic), P = pic.getBoundingClientRect(), wide = p[0] === "#scene-wide";
        var draw = rects(pic, "svg svg").concat(wide ? rects(pic, "a") : []);
        hs.forEach(function (h) {
          var a = pic.querySelector(p[1] + '[data-h="' + h.id + '"]'), e = a && a.querySelector(".c-wit"), k = "c_wit_" + h.theme + "_" + h.pose; n++;
          if (!e || raw(k) === k || e.textContent !== t(k) || t(k).length < 8) return bad("the room of " + h.id + " lacks its witty line (" + k + ") in " + p[0]);
          if (!a.querySelector(".w") || a.querySelector(".w").textContent !== h.word) bad("the witty line of " + h.id + " stands without the plain state word");
          if (wide && h.detail && (!a.querySelector(".c-memo") || a.querySelector(".c-memo").textContent !== h.detail)) bad("the witty line of " + h.id + " stands without the plain sentence");
          if (!vis) return;
          var r = e.getBoundingClientRect(), col = e.parentNode.getBoundingClientRect(), fs = parseFloat(getComputedStyle(e).fontSize);
          if (!seen(e) || fs < 12) bad("the witty line of " + h.id + " cannot be read, " + fs + " px");
          if (r.height > fs * 1.6) bad("the witty line of " + h.id + " does not fit on one line: " + t(k));
          if (r.left < col.left - 1 || r.right > col.right + 1) bad("the witty line of " + h.id + " is wider than its place by " + Math.round(r.right - col.right) + " px: " + t(k));
          if (draw.some(function (d) { return over(r, d); })) bad("the witty line of " + h.id + " covers a part of the drawing: " + t(k));
        });
        var sc = pic.querySelector("text.c-scale"); n++;
        if (!sc || sc.textContent !== t("c_scale")) return bad("the scale is missing in " + p[0]);
        if (!vis) return;
        var r = sc.getBoundingClientRect(), others = rects(pic, ".c-way, a, .c-nm, .c-lab, .c-cap").concat([].slice.call(pic.querySelectorAll("svg text")).filter(function (x) { return x !== sc; }).map(function (x) { return x.getBoundingClientRect(); }));
        if (r.width < 20 || r.left < P.left + 1 || r.right > P.right - 1 || r.top < P.top + 1 || r.bottom > P.bottom - 1) bad("the scale's word sticks out of the picture");
        if (others.some(function (d) { return over(r, d); })) bad("the scale's word covers something in " + p[0]);
      });
      hs.forEach(function (h) { var e = $('#hlist a[data-h="' + h.id + '"] .c-latin'); n++;
        if (!e || e.textContent !== t("c_latin_" + h.theme) || !seen(e) || getComputedStyle(e).fontStyle !== "italic") bad("the card of " + h.id + " lacks its Latin name"); });
    }
    if (view === "helfer" && cur && $("#hv-vig")) {
      var h = hs.filter(function (x) { return x.id === cur; })[0], e = $("#hv-vig .c-wit"), l = $("#hv-info .c-latin"), k = "c_wit_" + h.theme + "_" + h.pose; n++;
      if (!e || e.textContent !== t(k) || !seen(e)) bad("the room of " + h.id + " in its own view lacks its witty line");
      else { var r = e.getBoundingClientRect(), V = $("#hv-vig").getBoundingClientRect(), g = $("#hv-vig svg").getBoundingClientRect();
        if (e.scrollWidth > e.clientWidth + 1 || r.bottom > V.bottom + 1 || r.top < g.bottom - 6 || r.height > parseFloat(getComputedStyle(e).fontSize) * 2.6) bad("the witty line of " + h.id + " does not sit under its drawing"); }
      if (!l || l.textContent !== t("c_latin_" + h.theme) || !seen(l)) bad("the view of " + h.id + " lacks its Latin name");
      if (!$("#hv-info .state") || $("#hv-info .state").textContent !== h.word) bad("the view of " + h.id + " lacks the plain state word");
    }
  }
  function fits(what) {
    guide(what);
    var w = document.documentElement.clientWidth, sw = document.documentElement.scrollWidth;
    ok(sw <= w + 1, what + ": something is wider than the screen, " + sw + " of " + w + " px");
    $$("main a, main button, main select, main input, main textarea, main summary, header a, header button, header label, footer button, #nav-bottom a, .dlg button, .dlg input").filter(seen).forEach(function (e) {
      var r = e.getBoundingClientRect(); n++;
      if (r.width < 24 || r.height < 24) E.push(what + ": a target smaller than 24 px, " + Math.round(r.width) + " x " + Math.round(r.height) + ": " + e.outerHTML.slice(0, 90));
    });
    var pic = $$(".scene").filter(seen)[0];
    if (!pic) return;
    var P = pic.getBoundingClientRect(), boxes = [];
    [].slice.call(pic.querySelectorAll("a")).forEach(function (a, i) {
      var ar = a.getBoundingClientRect(); n++;
      if (ar.width < 24 || ar.height < 24) E.push(what + ": a room too small to tap, " + Math.round(ar.width) + " x " + Math.round(ar.height));
      [].slice.call(a.querySelectorAll("*")).forEach(function (e) {
        if (e.children.length || !e.textContent.trim() || !seen(e)) return;
        var txt = e.textContent.trim(), r = e.getBoundingClientRect();
        if (getComputedStyle(e).overflowX === "visible") { var g = document.createRange(); g.selectNodeContents(e); r = g.getBoundingClientRect(); }
        boxes.push({i: i, r: r, t: txt});
        if (r.left < P.left - 1 || r.right > P.right + 1 || r.top < P.top - 1 || r.bottom > P.bottom + 1) E.push(what + ": words stick out of the picture: " + txt);
      });
    });
    for (var i = 0; i < boxes.length; i++) for (var j = i + 1; j < boxes.length; j++) {
      var a = boxes[i], b = boxes[j]; n++;
      if (a.i !== b.i && a.r.left < b.r.right - 1 && b.r.left < a.r.right - 1 && a.r.top < b.r.bottom - 1 && b.r.top < a.r.bottom - 1) E.push(what + ": the words of two rooms overlap: " + a.t + " / " + b.t);
    }
  }
  // One state per helper (finding U2): the box names it, and the card, both pictures and the card of the helper's
  // AI service say it with the same word; the card adds the same sentence the rule gives.
  function same(name, st) {
    var a = S.agents.filter(function (x) { return x.name === name; })[0], w = stateWord()[st], card = $('#hlist a[data-h="' + name + '"]');
    var wide = $('#scene-wide a.room[data-h="' + name + '"]'), tile = $('#scene-stack a.tile[data-h="' + name + '"]'), who = $("#h-" + a.harness + " .who");
    var has = function (e, c) { return !!e && (e.classList.contains(c) || !!e.querySelector("." + c)); };
    ok(a.state === st, name + " is in state " + st + " at the box, it is " + a.state);
    ok(!!w && !!card && card.querySelector(".state").textContent === w && card.parentNode.classList.contains("is-" + st), "the card of " + name + " says " + st);
    ok(!!card && card.querySelector(".detail").textContent === detailOf(a, st), "the card of " + name + " says what " + st + " means here: " + detailOf(a, st));
    ok(!!wide && !!tile && wide.querySelector(".w").textContent === w && tile.querySelector(".w").textContent === w, "both pictures say " + st + " about " + name);
    ok(has(wide, "is-" + POSE[st]) && has(tile, "is-" + POSE[st]) && has(wide, "s-" + st) && has(tile, "s-" + st), "both pictures draw " + name + " as " + POSE[st] + ", the word in the colour of " + st);
    ok(!!who && who.textContent.indexOf(disp(name) + " (" + w + ")") >= 0, "the card of its AI service says " + st + " about " + name + ": " + (who ? who.textContent : ""));
  }
  // Ticket 19. hold19: every note in the picture stands still where it is after this part of its way (1: arrived; a little
  // more: whoever gets it notices). slipTalk: the concierge's conversation with what went to other Mates and came back.
  var names19 = function () { return B.state.agents.map(function (a) { return a.name; }); };
  function hold19(far) {
    POST.forEach(function (p) { if (p.ms) p.t0 = performance.now() - far * p.ms; });
    $$(".post").forEach(function (e) { e.remove(); }); paintPost();
    document.getAnimations().forEach(function (a) { if (a.effect && a.effect.target && a.effect.target.closest(".scene") && !(a instanceof CSSAnimation)) a.pause(); });
  }
  function slipTalk() {
    var t0 = B.t0 / 1000 - 3600, W = function (id) { return B.vine.exchanges.filter(function (x) { return x.id === id; })[0]; };
    B.state.agents[0].open = 0;
    B.talk.concierge = [{id: "s1", q: ({de: "Was sollen wir morgen frühstücken? Frag bitte Nutrition.", en: "What shall we have for breakfast tomorrow? Please ask Nutrition.", fr: "Que manger demain matin ? Demande à Nutrition.", es: "¿Qué desayunamos mañana? Pregunta a Nutrition.", it: "Che cosa mangiamo domani a colazione? Chiedi a Nutrition."})[B.code],
        a: ({de: "Ich habe Nutrition gefragt und melde mich, sobald die Antwort da ist.", en: "I have asked Nutrition and will write as soon as the answer is here.", fr: "J'ai demandé à Nutrition. Je vous écris dès que la réponse est là.", es: "He preguntado a Nutrition. Te escribo en cuanto llegue la respuesta.", it: "Ho chiesto a Nutrition. Ti scrivo appena arriva la risposta."})[B.code], from: null, re: null, at: t0, done: t0 + 40},
      {id: "s2", q: W("nutrition/e5").a, a: ({de: "Nutrition hat geantwortet. Der Plan steht, die Liste liegt bereit.", en: "Nutrition has answered. The plan is ready, and so is the list.", fr: "Nutrition a répondu. Le plan est prêt, la liste aussi.", es: "Nutrition ha respondido. El plan está listo y la lista también.", it: "Nutrition ha risposto. Il piano è pronto, e anche la lista."})[B.code], from: "nutrition", re: "e9", at: t0 + 120, done: t0 + 150},
      {id: "s3", q: W("concierge/e3").q, a: W("garten/e4").a, from: "hausaufgaben", re: null, at: t0 + 300, done: t0 + 330}];
    B.sent = {concierge: [{id: "garten/e8", to: "garten", at: t0 + 400, q: W("garten/e6").q, cut: false, answered: false, hops: 2}, {id: "nutrition/e9", to: "nutrition", at: t0 + 20, q: W("nutrition/e9").q, cut: false, answered: true, hops: 1}]};
  }
  function finish() { var d = document.createElement("div"); d.id = "errs"; d.hidden = true; d.textContent = "CHECKS:" + n + " ERRORS:" + JSON.stringify(E); document.body.appendChild(d);
    try { if (window.parent !== window) window.parent.postMessage({denChecks: d.textContent}, "*"); } catch (e) {} }
  try {
    for (var i = 0; i < 60 && !S; i++) await wait(50);
    ok(!!S || !!B.family, "the page read the box's state");
    if (shot) {
      if (shot === "login") { go("einstellungen", null, false); await startLogin("claude"); await pollLogin(); }
      if (shot === "tslogin") { go("netzwerk", null, false); await startLogin("tailscale", {hostname: "den"}); await pollLogin(); await refresh(); }
      if (shot === "files") { await showAgent(q.get("h") || "concierge", "files", q.get("path") || ""); }
      if (shot === "keys") { go("einstellungen", null, false); $("#keysbox").open = true; $("#keysbox").scrollIntoView(); }
      if (shot === "dialog") showLangDialog();
      if (shot === "look") showLookDialog();
      if (shot === "report") { go("hilfe", null, false); await copyReport(); $("#rep").scrollIntoView(); }
      if (shot === "tech") { go("hilfe", null, false); $("#tech").open = true; }   // ticket 22: the help with the part for the technically curious open
      if (shot === "knowedit" || shot === "knowarm" || shot === "knowlong") {   // ticket 14: a note open to change, one about to be removed, a long list
        if (shot === "knowlong") { B.know.left_out = 12; for (var kk = 0; kk < 12; kk++) B.know.entries.unshift({id: "o" + kk, when: "2026-11-" + (10 + kk), who: kk % 2 ? "nutrition" : "concierge", text: B.know.entries[kk % 3 + kk].text}); }
        go("wissen", null, false); await wait(80);
        if (shot !== "knowlong") click($$('#know [data-act="' + (shot === "knowedit" ? "knowedit" : "knowarm") + '"]')[1], "a note");
      }
      if (shot === "knownew") {   // ticket 16: a note of the person's own, half written
        go("wissen", null, false); await wait(80);
        $("#knew").value = "Sonntags essen wir bei Oma."; fitNew();
      }
      if (shot === "signin") {   // ticket 44: the run waits until the box has renewed a sign-in; with ?view=start the card
        var pm = B.state.agents[0]; pm.busy = true; pm.harness = "vibe"; pm.run = {since: "2026-12-26T19:26:00+00:00", secs: 6, model: "", free: false, fresh: false, waits: "vibe", steps: [{t: 0, kind: "ask", svc: "vibe", model: "", free: false, fresh: false}, {t: 0, kind: "pass", svc: "vibe"}]};
        await refresh(); if (q.get("view") !== "start") await showAgent(pm.name, "talk"); await wait(80);
      }
      if (shot === "run" || shot === "nofree") {   // the concierge's conversation: a run going, or no free model answers
        var shotMate = B.state.agents[0];
        if (shot === "run") { shotMate.busy = true; shotMate.run = {since: "2026-12-24T17:53:46+00:00", secs: 47, model: "opencode/flint-v1.1-free", free: true, fresh: false, steps: [
          {t: 2, kind: "limit", model: "opencode/hy4-flash-free", until: "2026-12-24T19:00:00+00:00"},
          {t: 2, kind: "ask", model: "opencode/flint-v1.1-free", svc: "opencode", free: true, fresh: false},
          {t: 2, kind: "slow", model: "opencode/flint-v1.1-free", secs: 52},
          {t: 9, kind: "read", file: "guidance/person.md"}, {t: 14, kind: "find"}, {t: 31, kind: "run", n: 2}]}; }
        else { B.state.free.wait_until = new Date(Date.now() + 66 * 60000).toISOString(); B.state.harnesses.opencode.test = null; }
        await refresh(); await showAgent(shotMate.name, "talk"); await wait(80);
        var shotBox = $("#msgs"); if (shotBox) shotBox.scrollTop = shotBox.scrollHeight;
      }
      if (["ask", "long", "model", "anew", "sent", "mic", "listen", "md"].indexOf(shot) >= 0) {   // ticket 15, on the first Mate; md: ticket 16
        document.body.offsetHeight; await document.fonts.ready; await wait(80); await document.fonts.ready;   // the field's height follows its text: measure it in the page's own typeface
        var sm = B.state.agents[0], base = (B.talk[sm.name] || []).filter(function (m) { return m.a; });
        sm.open = 0; B.talk[sm.name] = base;
        if (shot === "ask") B.talk[sm.name] = base.concat([{id: "q2", q: "Leg bitte einen neuen Mate an.", a: "Das mache ich gern. Dafür brauche ich noch etwas von dir.",
          ask: "Wofür soll der neue Mate sein: für den Garten, die Küche oder etwas anderes? Und wie soll er heißen?", from: null, re: null}]);
        if (shot === "md") B.talk[sm.name] = base.concat([{id: "md1", q: B.md.q, a: B.md.a, ask: q.get("asked") === "0" ? null : B.md.ask, from: null, re: null}]);   // an answer in Markdown, with a marked question
        if (shot === "long") { B.talk[sm.name] = []; for (var k = 1; k <= 40; k++) B.talk[sm.name].push({id: "m" + k, q: "Frage " + k + ": Was gibt es am " + k + ". Tag?",
          a: "Antwort " + k + ". " + (k % 3 ? "Nudeln mit Gemüse." : "Etwas länger: Linsensuppe mit Brot, dazu ein Salat, und zum Nachtisch Obst aus dem Garten."), from: null, re: null}); }
        if (shot === "model") { sm.harness = "claude"; sm.mine = {model: "sonnet", lost: false, small: false}; if (B.state.agents[2]) B.state.agents[2].harness = "claude"; }
        await refresh();
        if (q.get("view") && q.get("view") !== "helfer") go(q.get("view"), null, false);
        else { await showAgent(sm.name, "talk"); await wait(80);
          if (shot === "anew") { click($("#hv-new"), "a new conversation"); await wait(40); }   // ticket 39: the question before a new conversation
          if (shot === "sent") { $("#say").value = "Was gibt es heute zu essen?"; window.fetch = function () { return new Promise(function () {}); }; $("#composer").requestSubmit(); }   // the box does not answer: the page shows what it shows at once
          if (shot === "listen") { $("#say").value = "Schon getippt."; click($("#mic"), "the microphone"); __Rec.made[__Rec.made.length - 1].hear([["und das hier ist gesprochen", false]]); }
          if (shot === "md" && q.get("at") === "top") { var mdTop = $$("#msgs .msg.them").pop(); $("#msgs").scrollTop += mdTop.getBoundingClientRect().top - $("#msgs").getBoundingClientRect().top - 12; } }
      }
      if (shot === "away" || shot === "delask") {   // ticket 24: a Mate's view with the way out open; the question before deleting
        await showAgent(q.get("h") || (S.agents[1] || S.agents[0]).name, "talk"); await wait(80);
        var foldS = $("#hv-away"); if (foldS) foldS.open = true;   // it stands under the Mate's files: take a high window, or add see=%23hv-away
        if (shot === "delask") { click($('#hv-away [data-act="askdelete"]'), "delete for good"); await wait(40); }
      }
      if (shot === "retired" || shot === "retdel") {   // the retired on the start page, their list open; the question before deleting one of them
        var takeS = function (i) { var a = B.state.agents[i]; if (!a) return; B.away = B.away || {}; B.away[a.name] = a;
          B.state.retired.push({name: a.name, job: a.job, since: "2026-12-2" + i, moving: null}); B.state.agents.splice(i, 1); };
        takeS(3); takeS(1); retiredOpen = true; go("start", null, false); await refresh(); await wait(60);   // under the list of Mates: take a high window, or add see=%23retired
        if (shot === "retdel") { click($('#retired [data-act="askdelete"]'), "delete for good"); await wait(40); }
      }
      if (shot === "skills") {   // ticket 25: a Mate's view with what it can do and knows
        await showAgent(q.get("h") || "concierge", "talk"); await wait(120);
        if (q.get("fold") === "1" && $("#skbox")) { $("#skbox").open = true; }
      }
      if (shot === "learn") { go("hilfe", null, false); await wait(60); }   // the help with its part on skills and what a Mate learns
      if (shot === "shared" || shot === "sharedarm") {   // what all Mates share, in the view of what all Mates know; the question before taking one back
        if (q.get("empty") === "1") B.shared.items = [];
        go("wissen", null, false); await wait(160);
        if (shot === "sharedarm") { click($('#shared [data-act="sharedarm"]'), "take back"); await wait(40); }
      }
      if (shot === "vine") {   // ticket 19: what the Mates write to each other (empty=1: nothing yet; open=1: the long one opened; full=1: the chain at its limit)
        if (q.get("empty") === "1") B.vine.exchanges = [];
        if (q.get("full") === "1") { B.vine.exchanges[1].hops = 6; B.vine.exchanges[2].hops = 5; B.vine.exchanges[3].hops = 4; }
        B.vine.stamp++; await refresh(); go("flurfunk", null, false); await document.fonts.ready; await wait(250); fitClips($("#vine"));
        if (q.get("open") === "1") click($$("#vine .clip-more").filter(function (b) { return !b.hidden; })[0], "show all of it");
      }
      if (shot === "vinecard") { if (q.get("empty") === "1") { B.vine.exchanges = []; B.vine.stamp++; } go("start", null, false); await refresh(); await wait(250); }   // the card on the start page
      if (shot === "talking") { go("hilfe", null, false); await wait(80); }   // the help's part on how Mates talk to each other
      if (shot === "slips") {   // in a Mate's own chat, what it asked others and what others asked it
        slipTalk(); await refresh(); await showAgent("concierge", "talk"); await wait(200); $("#msgs").scrollTop = q.get("at") === "top" ? 0 : 1e6;
      }
      if (shot === "post") {   // a message on its way in the picture: kind=answer, from=, to=, way=0.45 (how far it is), many=1 (three at once)
        var pf = q.get("from") || "concierge", pt = q.get("to") || "nutrition", pk = q.get("kind") || "question";
        await document.fonts.ready; go("start", null, false);
        B.vine.fresh = [{id: pt + "/p1", kind: pk, from: pf, to: pt, at: "", born: Date.now()}];
        if (q.get("many") === "1") names19().filter(function (x) { return x !== pf && x !== pt; }).slice(0, 2).forEach(function (x, i) { B.vine.fresh.push({id: x + "/p" + (i + 2), kind: i ? "answer" : "question", from: i ? x : pf, to: i ? pf : x, at: "", born: Date.now()}); });
        await refresh(); await wait(120); hold19(Number(q.get("way") || .45));
      }
      if (shot === "websearch") {   // the settings with web search for Mates on OpenCode
        if (q.get("ws") === "off") { B.state.websearch.on = false; B.state.settings.opencode_websearch = false; }
        if (q.get("ws") === "broken") B.state.websearch.problem = "broken";
        go("einstellungen", null, false); await refresh(); await wait(60);
      }
      /*FAMILY_SHOTS*/
      if (q.get("see") && $(q.get("see"))) { await wait(80); $(q.get("see")).scrollIntoView({block: q.get("at") === "start" ? "start" : "center"}); }
      return finish();
    }
    /*FAMILY_RUN*/
    var N = S.agents.length, names = S.agents.map(function (a) { return a.name; });

    // the typefaces, by the browser's own list of fonts: the look that is on asked for its files itself, every file
    // the page names loads from the box's folder, and words are drawn with it, in each weight the page uses
    document.body.offsetHeight; await document.fonts.ready; await wait(80); await document.fonts.ready;
    var faces = []; document.fonts.forEach(function (f) { faces.push(f); });
    var loaded = function () { return faces.filter(function (f) { return f.status === "loaded"; }).map(function (f) { return f.family.replace(/"/g, "") + (f.style === "italic" ? " italic" : ""); }); };
    var first = loaded(), must = document.documentElement.dataset.look === "c" ? ["Gabarito", "Figtree", "Caveat"].concat(N ? ["Figtree italic"] : []) : ["Young Serif", "Nunito Sans"];
    ok(must.every(function (m) { return first.indexOf(m) >= 0; }), "the look that is on loaded its typefaces by itself: wanted " + must.join(", ") + "; loaded " + first.join(", "));
    ok(faces.length === B.fonts, "the browser knows " + faces.length + " typefaces, the page names " + B.fonts);
    await Promise.all(faces.map(function (f) { return f.load().catch(function (e) { E.push("a typeface does not load: " + f.family + " " + f.weight + " " + f.style + ": " + e); }); }));
    faces.forEach(function (f) { ok(f.status === "loaded", "typeface " + f.family + " " + f.weight + " " + f.style + " is " + f.status); });
    var from = []; [].slice.call(document.styleSheets).forEach(function (sh) { [].slice.call(sh.cssRules).forEach(function (r) { if (r.constructor.name === "CSSFontFaceRule") from.push(r.style.getPropertyValue("src")); }); });
    ok(from.length === B.fonts && from.every(function (u) { return /^url\("?file:\/\/[^)"]*\/static\/fonts\/[\w.-]+\.woff2"?\)/.test(u) && !/https?:/.test(u); }), "every typeface comes from the box's own folder: " + from.join(" "));
    var pen = document.createElement("canvas").getContext("2d"), broad = function (font) { pen.font = font; return pen.measureText("Hamburgefonstiv 0123 äöüß éñç").width; };
    [["Young Serif", ["400"]], ["Nunito Sans", ["400", "700", "800"]], ["Gabarito", ["700", "800"]], ["Figtree", ["400", "500", "600", "700", "800", "italic 400"]], ["Caveat", ["500", "600", "700"]]].forEach(function (x) {
      var seenw = {};
      x[1].forEach(function (w) { var fam = '"' + x[0] + '"', a = broad(w + " 40px " + fam + ", monospace"); seenw[a] = 1;
        ok(document.fonts.check(w + " 40px " + fam) && a !== broad(w + " 40px monospace") && a !== broad(w + " 40px serif"), "words are drawn with " + x[0] + " " + w); });
      ok(Object.keys(seenw).length === x[1].length, x[0] + " has a drawing of its own for each of " + x[1].join(", ") + ", found " + Object.keys(seenw).length);
    });
    var asked = function () { try { return localStorage.getItem("den-look-asked"); } catch (e) { return "1"; } };
    var lookNow = function () { return document.documentElement.dataset.look; };

    // the first start asks for the language
    if (!S.settings.language) {
      ok(!!$("#langdlg"), "the first start shows the language dialog");
      ok(!$("#langdlg [data-act=langclose]"), "the first dialog cannot be closed without a choice");
      click($('#langdlg [data-lang="' + (LANGS.some(function (l) { return l[0] === B.want; }) ? B.want : "English") + '"]'), "a language"); await wait();
      if (S.settings.language !== B.want) { await setLang(B.want); await wait(); }
      ok(S.settings.language === B.want && !$("#langdlg"), "the choice is kept and the dialog goes");
      // then the look is offered, once: two pictures and a way to say "later"
      await wait();
      ok(!!$("#lookdlg") && $("main").inert === true, "after the language the first start offers the look"); fits("the offer of the look");
      ok($$("#lookdlg [data-pick]").length === 2 && $$("#lookdlg [data-pick] svg").length >= 2 && $("#lookdlg h2").textContent.length > 8, "the offer shows both looks as pictures");
      ok($('#lookdlg [aria-pressed="true"]').dataset.pick === "d" && !!$("#lookdlg [data-act=lookskip]"), "the look that is on is marked and the offer can be skipped");
      ok(!asked(), "nothing is noted before the person answers");
      if (B.look === "d") { click($("#lookdlg [data-act=lookskip]"), "later"); await wait();
        ok(!called('POST /api/settings {"look"') && S.settings.look === "d", "skipping changes nothing in the box"); }
      else { click($('#lookdlg [data-pick="' + B.look + '"]'), "look " + B.look); ok(lookNow() === B.look, "the chosen look is on at once"); await wait();
        ok(called('POST /api/settings {"look":"' + B.look + '"}') && S.settings.look === B.look, "the box keeps the chosen look"); }
      ok(!$("#lookdlg") && $("main").inert === false && asked() === "1", "the offer goes and is not made again");
      await refresh(); ok(!$(".dlg"), "the next look at the box opens no dialog");
    } else ok(!$(".dlg"), "no dialog when language and look were settled before");
    ok(LANG === B.code && document.documentElement.lang === B.code, "the page speaks " + B.code + ", it speaks " + LANG);
    ok(!$("#offline") || $("#offline").hidden, "no notice that the box is away");

    // Start: the picture, the list, the first steps
    ok(view === (VIEWS.concat(SIDE).indexOf(q.get("view")) >= 0 ? q.get("view") : "start"), "the address picks the view");
    go("start", null, true);
    ok($$("#scene-wide a.room").length === N + 1, "wide picture: one place to tap per helper and the free one, found " + $$("#scene-wide a.room").length);
    ok($$("#scene-stack a.tile").length === N + 1, "phone picture: one place to tap per helper and the free one, found " + $$("#scene-stack a.tile").length);
    ok($$("#hlist .hcard").length === N, "one card per helper");
    ok($$("#steps li").length === 3, "three first steps");
    ok(!!$("#chips .cost") && !!$("#chips .work"), "the chips for work and costs");
    var by0 = function (h) { return S.agents.filter(function (a) { return a.harness === h; }).length; };
    names.forEach(function (name) {
      var w = $('#scene-wide a.room[data-h="' + name + '"] .w'), s = $('#scene-stack a.tile[data-h="' + name + '"] .w'), c = $('#hlist a[data-h="' + name + '"] .state');
      ok(w && s && c && w.textContent === c.textContent && s.textContent === c.textContent, "picture and list say the same about " + name);
      ok(!!$('#hlist a[data-h="' + name + '"]').parentNode.querySelector("select[data-harness]") && !!$('#hlist a[data-h="' + name + '"]').parentNode.querySelector("[data-toggle]"), "card of " + name + ": AI service and pause");
      var hm = $('#hlist a[data-h="' + name + '"]').parentNode.querySelector(".hmodel");
      ok(!!hm && hm.textContent.length > 8 && seen(hm) === seen($("#hlist")), "the card of " + name + " names the model, also before its first run: " + (hm ? hm.textContent : ""));
    });
    if (N > 1) {   // nutrition is canned with a model of its own
      ok($('#hlist a[data-h="nutrition"]').parentNode.querySelector(".hmodel").textContent === t("model_line_mine", {m: "mistral-large-4-0 · " + t("m_strong")}), "a Mate with a model of its own names it on its card, and says that it was chosen for this Mate");
      ok($("#h-vibe .own").textContent === t("svc_own", {names: "Nutrition (mistral-large-4-0)"}), "and its service's card names the Mate and its model: " + $("#h-vibe .own").textContent);
    }
    ok($("#h-opencode .own").textContent === t(by0("opencode") === 1 ? "svc_follow_1" : "svc_follow_n", {n: by0("opencode")}) || by0("opencode") === 0, "the service's card says how many Mates follow the model set there: " + $("#h-opencode .own").textContent);
    // one state per helper, the one the box names: on the card, in both pictures, on the service's card
    var by = function (st) { return S.agents.filter(function (a) { return a.state === st; }); };
    ok(S.agents.every(function (a) { return POSE[a.state] && stateOf(a) === a.state; }) && Object.keys(POSE).length === 7 && Object.keys(stateWord()).join() === Object.keys(POSE).join(),
       "the box names one of the seven states for each helper, and the page takes it as it is");
    S.agents.forEach(function (a) { same(a.name, a.state); });
    Object.keys(POSE).forEach(function (st) { ok($$("#hlist .hcard.is-" + st).length === by(st).length, "cards in state " + st + ": " + by(st).length + ", found " + $$("#hlist .hcard.is-" + st).length); });
    var canned = {nutrition: B.state.costs.today_usd >= B.state.costs.cap_usd ? "limit" : "work", hausaufgaben: "problem", garten: "pause", reisen: "work", auto: "need", post: "pause", musik: "rest", fotos: "rest"};
    if (!B.freewait) S.agents.forEach(function (a) { if (canned[a.name]) ok(a.state === canned[a.name], a.name + " is canned as " + canned[a.name] + ", the box says " + a.state); });
    ok($$("#scene-wide .is-need").length === by("need").length && $$("#scene-wide .bubble").length === (LOOK === "d" ? by("need").length : 0), "a question shows in the picture for the helpers that have one, and for no other");
    ok($$("#lookdefs svg").length <= 1, "the look's paints are in the page once at most");
    ok(lookNow() === B.look && LOOK === B.look, "the page wears look " + B.look + ", it wears " + lookNow());

    // every view opens, alone, with words in it
    for (var v of VIEWS) {
      click($('#nav-top [data-go="' + v + '"]'), "navigation " + v);
      ok(view === v && shown() === "v-" + v, "view " + v + " alone, shown: " + shown());
      ok(N === 0 && v === "helfer" || $("#v-" + v).textContent.trim().length > 40, "view " + v + " has its texts");
      ok($('#nav-top [aria-current="page"]').dataset.go === v && $('#nav-bottom [aria-current="page"]').dataset.go === v, "the navigation marks " + v);
      await wait(20); fits("view " + v);
    }
    ok($$("#help .qa > div").length === 19, "the help has nineteen questions");
    var plainOf = function (k) { var d = document.createElement("div"); d.innerHTML = t(k); return d.textContent; };
    ok($("#apart").hidden === !B.state.apart && (!B.state.apart || $("#apart").textContent === plainOf("apart_p")), "Settings say when the Mates can read every sign-in and key, and else nothing of it");
    ok($("#help").textContent.includes(plainOf(B.state.apart ? "apart_p" : "a37_keys")), "the help says what of the sign-ins and keys they get");
    // ticket 22: Mates work without end. The plain answer stands open; the part for the technically curious is
    // folded away under it, names the setting by the settings view's own words and gives no number.
    go("hilfe", null, true);
    var tech = $("#tech"), techQ = tech && tech.parentNode;
    ok(!!tech && !tech.open && techQ.parentNode.className === "qa" && techQ.querySelector("h2").textContent === t("q10") && techQ.querySelector("p").textContent === t("a10") && seen(techQ.querySelector("p")),
       "the help says in plain words how long a Mate can work, and the part for the technically curious is folded away under it");
    var high = function (e) { return e ? e.getBoundingClientRect().height : 0; };   // a folded part is as high as its one line
    ok(!!tech && $$("#tech > p").length === 3 && seen($("#tech > summary")) && $("#tech > summary").textContent === t("tech_h") && Math.abs(high(tech) - high($("#tech > summary"))) < 2,
       "folded away, that part shows its one line only");
    click($("#tech > summary"), "the part for the technically curious"); await wait(40);
    ok(!!tech && tech.open && $$("#tech > p").every(seen) && high(tech) > high($("#tech > summary")) + 60 && $("#tech").textContent.indexOf(t("tech_2")) >= 0, "a press opens it");
    ok($("#v-einstellungen h2[data-t=refresh_h]").textContent === t("refresh_h") && t("tech_2").indexOf(t("refresh_h")) >= 0 && t("tech_2").indexOf(t("nav_settings")) >= 0
       && !/\d/.test(t("a10") + t("tech_1") + t("tech_2") + t("tech_3")), "it names the setting by the words of the settings view, and gives no number");
    ok(!!tech && tech.getBoundingClientRect().right <= techQ.getBoundingClientRect().right + 1 && tech.getBoundingClientRect().left >= techQ.getBoundingClientRect().left - 1, "open, it stays inside its card");
    fits("the help with the part for the technically curious open");
    renderHelp(); ok(!!$("#tech") && $("#tech").open, "it stays open when the help is drawn again");
    click($("#tech > summary"), "the part for the technically curious, again"); await wait(40);
    ok(!!$("#tech") && !$("#tech").open && Math.abs(high($("#tech")) - high($("#tech > summary"))) < 2, "a second press folds it away");
    var maker = /Hersteller|maker|éditeur|produttore|fabricante/, boxWord = /Box|box|boîte|scatola|caja/;
    ok($("#help").textContent.indexOf(t("a9")) >= 0 && ["Chrome", "Edge", "Safari", "https", "Google", "Apple"].every(function (w) { return t("a9").indexOf(w) >= 0; }) && maker.test(t("a9")) && boxWord.test(t("a9")),
       "one of them says where speaking works (Chrome, Edge, Safari; this computer or the https address) and that the browser sends the sound to its maker, by name");
    // ticket 16, row 6: the sentence at the microphone's first use is short, and still says both things
    ok(maker.test(t("mic_truth")) && boxWord.test(t("mic_truth")) && t("mic_truth").split(/[.!?]\s/).length === 2 && t("mic_truth").length <= 90 && t("mic_hint").length <= 70 && t("a9").length > 3 * t("mic_truth").length,
       "the sentence at the microphone's first use says in two short sentences that the browser sends the sound to its maker and that the box keeps none: " + t("mic_truth"));
    ok($$("#help .legend li").length === 7 && Object.keys(POSE).every(function (st) { return $$("#help .legend .s-" + st).length === 1 && $("#help .legend .s-" + st).textContent === stateWord()[st]; }),
       "the seven state words are explained, each once");
    ok($$("#help .legend .d").every(function (e) { return e.textContent.length > 25; }) && [t("l_wait"), t("l_limit"), t("l_need")].every(function (x) { return $("#help .legend").textContent.indexOf(x) >= 0; }),
       "waiting, the limit and a question are in the help, each with what the person can do");
    // the report for whoever helps: the box writes it, the page shows it and copies it
    go("hilfe", null, true);
    ok(!!$("#rep [data-act=report]") && $("#rep-text").hidden && $("#rep .how").textContent === t("rep_how") && $("#rep").textContent.indexOf(t("rep_p")) >= 0, "the help offers the report, says what is in it and how to pass it on");
    click($("#rep [data-act=report]"), "copy the report"); await wait(2200);
    ok(called("GET /api/report") && !$("#rep-text").hidden && $("#rep-text").value === B.report && $("#rep-text").readOnly, "the button asks the box for the report and shows it, as the box wrote it");
    ok([t("rep_done"), t("rep_manual")].indexOf($("#rep-st").textContent) >= 0, "and says whether it was copied or is marked to copy by hand: " + $("#rep-st").textContent);
    fits("the help with the report");
    ok($$("#v-netzwerk .how li").length === 4, "the network guide has four steps");

    // what all Mates know about the person (ticket 14): the card on the start page, the view, a note changed and removed
    go("start", null, true); await refresh();
    var K = B.know, kn = K.entries.length, kcard = $('#hlist a.kcard[data-go="wissen"]'), krows = function () { return $$("#know .kitem"); };
    var kpost = function () { return __calls.filter(function (c) { return c.indexOf("POST /api/know ") === 0; }); };
    ok(SIDE.join() === "wissen,flurfunk,gemacht" && VIEWS.length === 5 && $$("#nav-top a").length === 5 && $$("#nav-bottom a").length === 5, "the navigation keeps its five entries; the notes, what the Mates write to each other and what they made are views beside them");
    ok(!!kcard && kcard.dataset.go === "wissen" && kcard.querySelector("b").textContent === t("know_h") && kcard.textContent.indexOf(t("know_card_n", {n: kn})) >= 0 && !!kcard.querySelector("svg"),
       "the start page has the card to the notes, with their number: " + (kcard ? kcard.textContent : ""));
    click(kcard, "the card to the notes"); await wait();
    ok(view === "wissen" && shown() === "v-wissen" && called("GET /api/know"), "the card opens the view, alone, and the page asks the box for the notes");
    ok(!$('#nav-top [aria-current="page"]') && !$('#nav-bottom [aria-current="page"]') && document.title === t("know_h") + " · Denmates", "no entry of the navigation is marked, and the title names the view: " + document.title);
    ok($("#know-h").textContent === t("know_h") && $("#v-wissen .lead").textContent === t("know_lead") && seen($("#v-wissen .know-say")) && $("#v-wissen .know-say").textContent === t("know_service")
       && /KI-Dienst|AI service|service IA|servizio IA|servicio de IA/.test(t("know_service")), "the view says what it shows, and in one sentence that a Mate's reading of the notes goes to its AI service");
    ok(krows().length === kn && $("#know h2").textContent === t("know_count_n", {n: kn}), "one row per note, and their number: " + krows().length);
    var kwho = function (i) { return krows()[i].querySelector(".kmeta").textContent; }, knote = function (i) { return krows()[i].querySelector(".ktext").textContent; };
    ok(K.entries.every(function (e, i) { return knote(i) === e.text; }), "each row shows the note's words");
    ok(kwho(0).indexOf("Concierge · ") === 0 && /2026/.test(kwho(0)) && kwho(1).indexOf("Nutrition · ") === 0, "a note of a Mate names the Mate and the day: " + kwho(0));
    ok(kwho(2).indexOf(t("you") + " · ") === 0 && kwho(4) === t("you"), "a note without a name is the person's own; one written by hand has no day: " + kwho(2) + " / " + kwho(4));
    ok(krows().every(function (r) { var b = r.querySelectorAll("button"); return b.length === 2 && [].every.call(b, function (x) { return x.getAttribute("aria-label").indexOf(x.textContent + ": ") === 0; }); }),
       "each row has two buttons, change and remove, and each names its note for a screen reader");
    ok($("#know-path").textContent === t("files_where", {name: "_household › about.md"}) && $("#v-wissen").textContent.indexOf(t("know_file")) > 0 && $("#v-wissen").textContent.indexOf(t("know_kept")) > 0
       && $("#v-wissen").textContent.indexOf(t("know_when")) > 0 && $("#know-over").hidden, "beside the notes: where the file lies, that it can be changed by hand, that nothing is lost, when a Mate sees a change");
    await wait(20); fits("view wissen");
    // ticket 16, row 8: the person writes a note of their own, in a field under the list
    var knew = function () { return $("#knew"); }, addBtn = $("#knowadd button[type=submit]"), kadds = function () { return __calls.filter(function (c) { return c.indexOf('POST /api/know {"add"') === 0; }); };
    var said8 = function () { return $("#knew-say").textContent; }, err8 = function () { return $("#knew-err").textContent; };
    ok(!!knew() && knew().tagName === "TEXTAREA" && knew().maxLength === 300 && knew().placeholder === t("know_add_ph") && knew().getAttribute("aria-label") === t("know_add_ph") && !!addBtn && addBtn.textContent === t("know_add")
       && $$("#knowadd textarea, #knowadd input, #knowadd button, #knowadd select").length === 2 && (knew().compareDocumentPosition($("#know .klist")) & 2) === 2 && $("#know").parentNode.contains(knew()),
       "under the list, in the same card, stand one field and one button for a note of the person's own, each with its name");
    var fr8 = knew().getBoundingClientRect(), br8 = addBtn.getBoundingClientRect(), card8 = $("#know").parentNode.getBoundingClientRect();
    ok(seen(knew()) && seen(addBtn) && fr8.width >= 150 && fr8.height >= 44 && br8.height >= 44 && fr8.left >= card8.left && fr8.right <= card8.right && br8.right <= card8.right && (Math.abs(fr8.bottom - br8.bottom) < 2 ? fr8.right <= br8.left : br8.top >= fr8.bottom - 1),
       "the field is wide enough to write in, and the button stands beside it or under it, inside the card: the field " + Math.round(fr8.width) + " px, the button " + Math.round(br8.width) + " px");
    click(addBtn, "note it, with nothing written"); await wait(20);
    ok(kadds().length === 0 && document.activeElement === knew() && krows().length === kn, "with nothing written the button sends nothing and leads to the field");
    knew().value = "Sonntags essen wir bei Oma."; $("#knowadd").requestSubmit(); await wait();
    ok(kadds().length === 1 && kadds()[0] === 'POST /api/know {"add":"Sonntags essen wir bei Oma."}', "the note goes to the box as its words and nothing else: " + kadds()[0]);
    ok(krows().length === kn + 1 && knote(kn) === "Sonntags essen wir bei Oma." && kwho(kn).indexOf(t("you") + " · ") === 0 && /2026/.test(kwho(kn)) && $("#know h2").textContent === t("know_count_n", {n: kn + 1})
       && knew().value === "" && said8() === t("saved") && err8() === "", "it stands at the end of the list as the person's own, with the day and without a name; the field is empty again and the page says that it is saved");
    ok(krows()[kn].querySelectorAll("button").length === 2, "and it can be changed and taken out like any other note");
    knew().value = "  sonntags essen wir   bei oma  "; $("#knowadd").requestSubmit(); await wait();
    ok(kadds().length === 2 && krows().length === kn + 1 && knew().value === "" && said8() === t("know_same") && t("know_same").length > 8, "the same thing written again is not noted twice, and the page says that it is already there: " + said8());
    knew().value = "Das Passwort ist Sommer2024"; $("#knowadd").requestSubmit(); await wait();
    ok(kadds().length === 3 && krows().length === kn + 1 && knew().value === "Das Passwort ist Sommer2024" && err8() === t("know_err_secret") && said8() === "" && seen($("#knew-err")) && getComputedStyle($("#knew-err")).color !== getComputedStyle($("#know h2")).color,
       "what looks like a password is refused with a sentence in the colour of a problem, and the words stay in the field");
    fits("a refused note of the person's own");
    knew().value = "Ben geht dienstags zum Fußball."; knew().dispatchEvent(new KeyboardEvent("keydown", {key: "Enter", bubbles: true, cancelable: true})); await wait();
    ok(kadds().length === 4 && krows().length === kn + 2 && knote(kn + 1) === "Ben geht dienstags zum Fußball." && err8() === "" && knew().value === "", "Enter notes it too, and the sentence about the refusal is gone");
    knew().value = "Zeile eins"; knew().dispatchEvent(new KeyboardEvent("keydown", {key: "Enter", shiftKey: true, bubbles: true, cancelable: true})); await wait(20);
    ok(kadds().length === 4 && knew().value === "Zeile eins", "Enter with the shift key sends nothing");
    // what is typed stays when the list is drawn anew: a Mate notes something meanwhile, the look changes
    knew().value = "halb getippt"; knew().focus();
    K.entries.push({id: "mate0", when: "2026-12-25", who: "garten", text: "Die Tomaten sind gesät."}); K.stamp++; await refresh(); await wait();
    ok(krows().length === kn + 3 && knote(kn + 2) === "Die Tomaten sind gesät." && knew().value === "halb getippt" && document.activeElement === knew(), "a note a Mate adds while the person writes shows in the list, and takes neither the typed words nor the place in the field");
    var other8 = B.look === "c" ? "d" : "c"; B.state.settings.look = other8; await refresh();
    ok(lookNow() === other8 && knew().value === "halb getippt" && knew().placeholder === t("know_add_ph"), "the other look, chosen elsewhere: the typed words stay"); fits("view wissen with a note half written, in look " + other8);
    B.state.settings.look = B.look; await refresh(); knew().value = ""; knew().blur();
    K.entries = K.entries.slice(0, kn); K.stamp++; await refresh(); await wait();
    ok(krows().length === kn, "(the list is as it was before the notes of this part)");
    // a note is changed: the field holds its words; a note a Mate adds meanwhile closes nothing
    var e1 = K.entries[1];
    click(krows()[1].querySelector('[data-act="knowedit"]'), "change a note");
    ok(!!$("#kedit") && $("#kedit").value === e1.text && document.activeElement === $("#kedit") && $("#kedit").getAttribute("aria-label") === t("know_edit_label") && krows().length === kn
       && $$("#know .kitem.open").length === 1 && $$("#know .kitem.open button").length === 2, "a note opens for a change in its own row, with its words in a named field, save and cancel");
    fits("a note open to change");
    $("#kedit").value = "halb geändert";
    K.entries.push({id: "mate1", when: "2026-12-25", who: "nutrition", text: "Ben mag Nudeln."}); K.stamp++; await refresh();
    ok(!!$("#kedit") && $("#kedit").value === "halb geändert" && krows().length === kn, "a note a Mate adds while one is open closes nothing and takes no typed word away");
    var otherK = B.look === "c" ? "d" : "c";
    B.state.settings.look = otherK; await refresh();
    ok(lookNow() === otherK && view === "wissen" && !!$("#kedit") && $("#kedit").value === "halb geändert", "the other look, chosen elsewhere: the view and the typed words stay"); fits("view wissen in look " + otherK);
    B.state.settings.look = B.look; await refresh(); ok(lookNow() === B.look && !!$("#kedit"), "and back");
    // what looks like a password is refused, and the words stay in the field
    $("#kedit").value = "Das Passwort ist Sommer2024"; click($('#know [data-act="knowsave"]'), "save a password"); await wait();
    ok(!!$("#kedit") && $("#kedit").value === "Das Passwort ist Sommer2024" && $("#know .kitem.open .err").textContent === t("know_err_secret") && K.entries[1].text === e1.text,
       "what looks like a password is refused with a sentence; the note stays as it was and the typed words stay in the field");
    fits("a refused note");
    $("#kedit").value = "Mia isst wieder Fisch."; click($('#know [data-act="knowsave"]'), "save the note"); await wait();
    ok(kpost()[kpost().length - 1] === 'POST /api/know {"id":"' + e1.id + '","text":"Mia isst wieder Fisch."}', "saving sends the box the note's mark and its new words, nothing else: " + kpost()[kpost().length - 1]);
    ok(!$("#kedit") && krows().length === kn + 1 && knote(1) === "Mia isst wieder Fisch." && kwho(1).indexOf(t("you") + " · ") === 0 && knote(kn) === "Ben mag Nudeln." && kwho(kn).indexOf("Nutrition") === 0,
       "the changed note is the person's now, and the note the Mate added meanwhile is in the list");
    // the same words again change nothing; Escape closes; Enter saves
    click(krows()[0].querySelector('[data-act="knowedit"]'), "change the first note"); $("#kedit").value = "weg damit";
    $("#kedit").dispatchEvent(new KeyboardEvent("keydown", {key: "Escape", bubbles: true})); await wait();
    ok(!$("#kedit") && knote(0) === K.entries[0].text && document.activeElement === krows()[0].querySelector('[data-act="knowedit"]'), "Escape closes a note without a change and the focus goes back to its button");
    click(krows()[4].querySelector('[data-act="knowedit"]'), "change the note written by hand"); $("#kedit").value = "Der Hund heißt Bello und ist 3.";
    $("#kedit").dispatchEvent(new KeyboardEvent("keydown", {key: "Enter", bubbles: true, cancelable: true})); await wait();
    ok(!$("#kedit") && knote(4) === "Der Hund heißt Bello und ist 3." && /2026/.test(kwho(4)), "Enter saves; a note written by hand gets its day when the person changes it on the page");
    // a note is removed: asked once, then gone
    var before14 = kpost().length, e0 = K.entries[0];
    click(krows()[0].querySelector('[data-act="knowarm"]'), "remove a note");
    ok($("#know .ksure").textContent === t("know_sure") && kpost().length === before14 && krows().length === kn + 1 && document.activeElement === $('#know [data-act="knowgo"]'), "removing asks first, and nothing is sent yet");
    fits("a note about to be removed");
    click($('#know [data-act="knowcancel"]'), "do not remove"); ok(!$("#know .ksure") && kpost().length === before14 && knote(0) === e0.text, "cancel leaves the note");
    click(krows()[0].querySelector('[data-act="knowarm"]'), "remove a note"); click($('#know [data-act="knowgo"]'), "remove it"); await wait();
    ok(kpost()[kpost().length - 1] === 'POST /api/know {"id":"' + e0.id + '","remove":true}' && krows().length === kn && knote(0) === "Mia isst wieder Fisch." && $("#know h2").textContent === t("know_count_n", {n: kn}),
       "the note is removed by its mark, and the list is one shorter");
    // a note that was changed elsewhere meanwhile (by hand in the file): refused, and the list is shown as it stands
    var stale = K.entries[1].id; K.entries[1] = {id: "hand1", when: "", who: "", text: "Wir kaufen freitags ein."};
    click(krows()[1].querySelector('[data-act="knowedit"]'), "change a note that is no longer there"); $("#kedit").value = "Wir kaufen sonntags ein."; click($('#know [data-act="knowsave"]'), "save it"); await wait();
    ok(kpost()[kpost().length - 1].indexOf('"id":"' + stale + '"') > 0 && !$("#kedit") && $("#know > .err").textContent === t("know_err_gone") && knote(1) === "Wir kaufen freitags ein." && K.entries[1].text === "Wir kaufen freitags ein.",
       "a note that was changed elsewhere meanwhile is not overwritten: the page says so and shows the list as it stands");
    fits("a note changed elsewhere");
    // a Mate notes something while the view is open and nothing is being changed: the list follows by itself
    click(krows()[0].querySelector('[data-act="knowedit"]'), "open"); click($('#know [data-act="knowcancel"]'), "and close"); ok($("#know > .err").textContent === "", "the next step clears the sentence");
    K.entries.push({id: "mate2", when: "2026-12-25", who: "concierge", text: "Tom hat am 3. Mai Geburtstag."}); K.stamp++; await refresh(); await wait();
    ok(krows().length === kn + 1 && knote(kn) === "Tom hat am 3. Mai Geburtstag.", "a note a Mate adds shows by itself at the next look at the box");
    // more notes than a fresh start is handed: the view says how many the Mates get
    K.left_out = 2; K.stamp++; await refresh(); await wait();
    ok(!$("#know-over").hidden && $("#know-over").textContent === t("know_over", {n: kn + 1 - 2}), "when the list is longer than a fresh start is handed, the view says how many notes a Mate gets"); fits("a long list of notes");
    K.left_out = 0; K.stamp++;
    // one note, none: the words fit; back to the start page
    var all14 = K.entries; K.entries = all14.slice(0, 1); K.stamp++; await refresh(); await wait();
    ok(krows().length === 1 && $("#know h2").textContent === t("know_count_1"), "one note is counted as one");
    K.entries = []; K.stamp++; await refresh(); await wait();
    ok(!$("#know .klist") && !$("#know h2") && $("#know .say").textContent === t("know_empty"), "without notes the view says that nothing is noted yet"); fits("view wissen without notes");
    click($("#know-back"), "back to the start page"); await refresh();
    ok(view === "start" && $('#hlist a.kcard[data-go="wissen"]').textContent.indexOf(t("know_card_0")) >= 0, "the way back leads to the start page, and the card says that nothing is noted");
    K.entries = all14.slice(0, 1); K.stamp++; await refresh(); ok($('#hlist a.kcard[data-go="wissen"]').textContent.indexOf(t("know_card_1")) >= 0, "the card counts one note as one");
    K.entries = all14; K.stamp++; await refresh();
    var kchange = kpost().filter(function (c) { return c.indexOf('{"id"') > 0; });
    ok(kchange.every(function (c) { return c.length < 200; }) && kchange.length === 5 && kpost().length === 5 + kadds().length, "every change went to the box as one note's mark and words, five in all: " + kchange.length);

    // what the Mates made (ticket 18): the card and the line on the start page, the view, and a small program that is started and stopped
    if (N) {
      var made18 = function () { return $('#hlist a.newcard[data-go="gemacht"]'); }, row18 = function (at, nm) { return $$(at + " li.prog").find(function (e) { return e.querySelector('[data-name="' + nm + '"]'); }); }, do18 = function (at, nm, what) { return row18(at, nm).querySelector('[data-prog="' + what + '"]'); };
      var posts18 = function () { return __calls.filter(function (c) { return /^POST \/api\/agents\/\w+\/program /.test(c); }); }, all18 = B.progs.concierge.length + PAGES18.length;
      ok(!!made18() && made18().textContent.indexOf(t("made_h")) >= 0 && made18().textContent.indexOf(t("made_n", {n: all18})) >= 0, "the start page has the card to what the Mates made, with how much there is: " + (made18() ? made18().textContent : ""));
      ok($$("#hlist .hmade").length === 1 && !!$('#hlist a[data-h="concierge"] .hmade'), "and the card of the Mate that made it says so, no other one");
      var asked18 = function () { return __calls.filter(function (c) { return c === "GET /api/made"; }).length; }, a18 = asked18(); await refresh(); await refresh(); ok(asked18() === a18, "the box is not asked for it with each look at the state");
      B.state.agents[0].last = Object.assign({}, B.state.agents[0].last, {at: "2026-12-27T21:00:00+00:00"}); await refresh(); await wait(40); ok(asked18() === a18 + 1, "but when a Mate has ended a run");
      click(made18(), "the card to what the Mates made"); await wait(60);
      ok(view === "gemacht" && shown() === "v-gemacht" && document.title === t("made_h") + " · Denmates" && $$("#made section").length === 1 && $$("#made li").length === all18 && $("#made h2 a").dataset.h === "concierge", "the view has it all, by Mate"); fits("what the Mates made");
      var run18 = row18("#made", "einkauf"), off18 = row18("#made", "quiz");
      ok(run18.querySelector("a").getAttribute("href") === "/s/concierge/einkauf/" && run18.querySelector("a").target === "_blank" && run18.textContent.indexOf(t("sv_runs")) >= 0 && run18.textContent.indexOf("Für alle in der Familie") >= 0, "one that runs is opened by its name, and says what it is for");
      ok(!off18.querySelector("a") && off18.textContent.indexOf(t("sv_failed")) >= 0 && !!do18("#made", "quiz", "start") && !do18("#made", "quiz", "stop") && !!do18("#made", "einkauf", "stop"), "one that does not run is no link, says so and can be started");
      click(do18("#made", "quiz", "out"), "its last lines"); await wait(40); ok(row18("#made", "quiz").querySelector("pre").textContent === B.progOut.quiz && do18("#made", "quiz", "out").getAttribute("aria-expanded") === "true", "its last lines stand there as text"); fits("the last lines of a small program");
      click(do18("#made", "einkauf", "out"), "the lines of the other one"); await wait(40); ok($$("#made pre").length === 1 && $("#made pre").textContent === t("sv_out_0"), "one at a time, and one that printed nothing says so"); click(do18("#made", "einkauf", "out"), "folded away"); await wait(20); ok(!$("#made pre"), "and folded away again");
      do18("#made", "quiz", "start").focus(); click(do18("#made", "quiz", "start"), "start"); await wait(60); ok(row18("#made", "quiz").textContent.indexOf(t("sv_starts")) >= 0 && document.activeElement === do18("#made", "quiz", "stop"), "it is on its way, and the button beside it, now the one to stop it, has the keys");
      await wait(1500); ok(!!row18("#made", "quiz").querySelector('a[href="/s/concierge/quiz/"]') && row18("#made", "quiz").textContent.indexOf(t("sv_runs")) >= 0, "as soon as it runs it can be opened, without a look at the state");
      B.progFail = true; click(do18("#made", "quiz", "stop"), "stop"); await wait(60); ok(row18("#made", "quiz").querySelector(".err").textContent === t("halt_bad") && !row18("#made", "einkauf").querySelector(".err"), "what did not go is said at that one"); click(do18("#made", "quiz", "stop"), "stop again"); await wait(60);
      ok(row18("#made", "quiz").textContent.indexOf(t("sv_stopped")) >= 0 && !row18("#made", "quiz").querySelector("a, .err"), "stopped"); ok(posts18().length === 3 && posts18().pop() === 'POST /api/agents/concierge/program {"name":"quiz","do":"stop"}', "each press was one request: " + posts18().pop());
      click($("#made h2 a"), "the Mate"); await wait(80); ok(view === "helfer" && cur === "concierge" && !$("#pages").hidden && $$("#pages h2").map(function (e) { return e.textContent; }).join() === t("sv_h") + "," + t("pages_h") && $$("#pages li.prog").length === 2, "in the Mate's own view the small programs stand above its pages"); fits("a Mate with small programs");
      click(do18("#pages", "quiz", "start"), "start in the Mate's view"); await wait(1600); ok(!!row18("#pages", "quiz").querySelector("a"), "it is started there too");
      B.talk.concierge = (B.talk.concierge || []).concat([{id: "fell18", q: "From: box", a: "Ich sehe nach: /s/concierge/quiz/", ask: null, from: "box", program: "quiz", re: null, at: B.t0 / 1000, done: B.t0 / 1000}]); await loadTalk(true); await wait(40);
      ok($$("#msgs .msg.peer .txt").pop().textContent === t("sv_fell", {name: "quiz"}) && !!$('#msgs a[href="/s/concierge/quiz/"]'), "what the box told the Mate about a fall is said in the person's language, and the address in the answer is a link"); B.talk.concierge.pop();
      var was18 = B.progs; B.progs = {}; go("gemacht", null, true); await wait(60); ok(!$("#made li.prog") && $$("#made li").length === PAGES18.length, "pages alone"); B.progs = was18;
      go("hilfe", null, true); ok($$("#help-made .hs").length === 6 && $("#help-made").textContent.indexOf(t("sh_b_ex")) >= 0 && $("#help-made").textContent.indexOf(t("made_h")) >= 0 && ($("#help-made").textContent.indexOf(t("sh_none")) >= 0) === (B.state.apart === "closed"), "the help has its part on them, and says where there can be none"); fits("the help on small programs");
    }

    // Ticket 20: routines
    if (names.indexOf("nutrition") >= 0) {
      var sent20 = function () { return __calls.filter(function (c) { return /^POST \/api\/agents\/nutrition\/routine /.test(c); }); }, box20 = B.state.agents.find(function (x) { return x.name === "nutrition"; }), kept20 = Object.assign({}, box20), talk20 = B.talk.nutrition;
      Object.assign(box20, {state: "rest", busy: false, open: 0, now: null, question: null, loop: true, routines: []});
      B.talk.nutrition = [{id: "first20", q: "Hallo", a: "Hallo.", ask: null, from: null, re: null, at: Date.now() / 1000 - 60, done: Date.now() / 1000 - 50}];
      await refresh(); await showAgent("nutrition", "talk"); await wait(120);
      var card20 = function () { return $("#skills .rtlist"); }, own20 = raw("rt_own_nutrition_week");
      ok(!!card20() && card20().children.length === 3 && card20().textContent.indexOf(own20) >= 0 && card20().textContent.indexOf(t("rt_unready")) >= 0 && $$('#skills [data-act="rtstart"]').length === 2 && !card20().querySelector("img, b"), "a Mate's routines stand in its card, those that can begin with a button, and titles are text: " + (card20() ? card20().textContent : ""));
      ok($("#hv-runs").hidden, "none goes, so nothing stands above the conversation"); fits("a Mate's routines");
      click($('#skills [data-act="rtstart"][data-r="lang"]'), "begin the long one"); await wait(150); click($('#skills [data-act="rtstart"][data-r="week"]'), "begin the planner's"); await wait(150);
      ok(sent20().length === 2 && $$("#hv-runs .rtrun").length === 2 && $$("#hv-runs .rtrun-b i").length === 18 && !$("#hv-runs img") && !window.__pwn, "two go, each with its steps");
      ok(!!$('#hv-runs [data-act="rtyes"][data-r="lang"]') && !!$('#hv-runs [data-act="rtchange"]') && !$('#hv-runs [data-r="week"]') && $$("#skills .rtsteps li").length === 18, "a yes has its buttons beside its step where the conversation holds no question of it; an answer in words has none"); fits("two routines that go");
      click($('#hv-runs [data-act="rtchange"]'), "change something"); ok(document.activeElement === $("#say") && $("#say").placeholder === raw("rt_change_ph"), "a change is written");
      box20.routines[0].since = Date.now() / 1000; B.talk.nutrition.push({id: "ask20", q: "x", a: "Hier.", ask: "Passt es so?", from: null, re: null, at: Date.now() / 1000 - 5, done: Date.now() / 1000 + 5});
      box20.question = {id: "ask20", text: "Passt es so?", short: "Passt es so?"}; box20.state = "need"; await refresh(); await loadTalk(true); await wait(80);
      ok(!!$('#ask-open [data-act="rtyes"][data-r="lang"]') && !$("#hv-runs button"), "asked in the conversation by this step, the buttons stand under the question"); fits("a question with buttons");
      click($('#ask-open [data-act="rtyes"]'), "yes"); await wait(150); ok(sent20().length === 3 && sent20()[2].indexOf('"do":"yes"') >= 0 && box20.routines[0].at === 2 && $("#msgs").textContent.indexOf(raw("rt_said_yes")) >= 0, "the yes goes to the box with the step's number: " + sent20()[2]);
      box20.state = "rest"; box20.routines[0].stands = true; await refresh(); await wait(60); click($('#hv-runs [data-act="rtgo"]'), "go on"); await wait(120); ok(sent20().length === 4, "a Mate that stands still is sent on");
      B.talk.nutrition.push({id: "goes20", q: "Your routine \"The week's plan\" stands at step 2 of 6. Go on with it now.", a: "ok", ask: null, from: "box", re: null, at: Date.now() / 1000, done: Date.now() / 1000, routine: {title: "The week's plan", at: 2, of: 6}}); await loadTalk(true); await wait(60);
      ok($("#msgs").textContent.indexOf(raw("rt_goes").replace("{name}", own20).replace("{n}", 2).replace("{of}", 6)) >= 0 && $("#msgs").textContent.indexOf("stands at step") < 0, "what the box tells the Mate is said in the person's words");
      box20.waits20 = {id: "goes20", text: "x", short: "x", routine: "week"}; box20.state = "need"; await refresh(); await wait(60);
      ok($("#hv-info .hask-q").textContent === own20 + ": " + raw("rt_own_nutrition_week_1"), "a step that waits without a question is named on the card: " + $("#hv-info .hask-q").textContent); click($("#hv-info .hask"), "to the question"); await wait(40);
      go("start", null, true); await wait(60); ok($("#hlist").textContent.indexOf(own20 + ": " + t("rt_step", {n: 1, of: 6})) >= 0, "the start page says where they stand"); fits("the start page with routines"); await showAgent("nutrition", "talk"); await wait(100);
      click($('#skills [data-act="rtend"][data-r="lang"]'), "end"); ok(!!$("#skills .ksure") && sent20().length === 4, "it is ended after a question"); fits("the question before a routine is ended"); click($('#skills [data-act="rtcancel"]'), "not yet");
      click($('#skills [data-act="rtend"][data-r="lang"]'), "end"); click($('#skills [data-act="rtstop"]'), "really"); await wait(150); ok(sent20().length === 5 && $$("#hv-runs .rtrun").length === 1, "one is ended, the other goes on");
      Object.assign(box20, kept20, {routines: [], waits20: null}); B.talk.nutrition = talk20; await refresh();
    }

    if (N) {
      // open a helper through the picture, then the chat
      var last = names[N - 1];
      go("start", null, true);
      click($('#scene-wide a.room[data-h="' + last + '"]'), "the room of " + last); await wait();
      ok(view === "helfer" && cur === last && !!$("#msgs") && !!$("#hv-vig svg") && !!$("#hv-face svg"), "a tap on the room opens " + last);
      ok($$("#hv-switch a").length === N && $('#hv-switch [aria-current="true"]').dataset.h === last, "the row of helpers marks " + last);
      go("start", null, true);
      click($("#scene-stack a.tile:last-of-type"), "the free room"); await wait();
      ok(view === "helfer" && cur === "concierge", "the free room leads to the concierge");
      await showAgent("concierge", "talk");
      ok($$("#msgs .msg").length >= 2, "the chat shows the conversation");
      $("#say").value = "Hallo Concierge <b>"; $("#composer").requestSubmit(); await wait(120);
      ok(called("POST /api/agents/concierge/message"), "sending writes to the box");
      ok($("#msgs").textContent.indexOf("Hallo Concierge <b>") >= 0 && !$("#msgs b"), "the sent message shows, as plain text");
      ok($("#say").value === "", "the field is empty after sending");
      ok(!!$("#steps .tick:not(.open)") && $$("#steps .tick.open").length === 0 || !S.harnesses.opencode.installed, "the first steps are done after the hello");

      // files: a folder, a file, back
      await showAgent("concierge", "files");
      ok(filesPath === "work" && $$("#files li").length === 3 && $("#files").textContent.indexOf(".keep") < 0 && $("#files").textContent.indexOf("ROLE.md") < 0,
         "the files view shows what the helper made (its folder work), not its machinery");
      ok(!!$("#files .what") && !$("#files .row [data-file]"), "the top of the files says what lies here and has no way further up");
      await loadFiles("ROLE.md"); ok(filesPath === "work" && !$("#files .ftext"), "a path outside work leads to work");
      click($('#files [data-file="work/2026-12-28_woche"]'), "a work folder"); await wait();
      var opens = $$('#files li a[href^="/m/concierge/2026-12-28_woche/"]');
      ok(opens.length === 2 && opens.every(function (x) { return x.target === "_blank"; }) && !!$('#files [data-file="work/2026-12-28_woche/week.json"]'),
         "in a folder a page and a PDF open by their address, another file shows its text");
      ok(opens[1].getAttribute("href") === "/m/concierge/2026-12-28_woche/brief%20an%20m%C3%BCller.pdf", "an address with a space and an umlaut is written safely");
      click($("#files .row [data-file]"), "back"); await wait();
      ok(filesPath === "work" && $("#files").textContent.indexOf("plan.md") >= 0, "back leads to the top");
      click($('#files [data-file="work/plan.md"]'), "file plan.md"); await wait();
      ok(!!$("#files .ftext") && $("#files .ftext").textContent.indexOf("Nudeln") >= 0, "a file shows its text");
      click($("#files .row [data-file]"), "back"); await wait();
      ok($("#files").textContent.indexOf("fotos-2026.zip") >= 0, "back leads to the folder");
      // what it made to open: the card of pages, and an address in an answer
      await loadPages();
      ok(!$("#pages").hidden && $$("#pages li:not(.prog) a").length === 2 && $("#pages li:not(.prog) a").getAttribute("href") === "/m/concierge/2026-12-28_woche/", "the pages of the helper are listed, each with its address");
      var lk = md('Die Woche:\n/m/kueche/2026-12-28_week/\nund (https://example.org/a?b=1&c=2). <b>"x"</b> 3/m/s');
      ok(lk.indexOf('<a href="/m/kueche/2026-12-28_week/" target="_blank" rel="noopener noreferrer">') >= 0 && lk.indexOf('<a href="https://example.org/a?b=1&amp;c=2" ') >= 0 &&
         lk.indexOf("c=2</a>).") >= 0 && lk.indexOf("<b>") < 0 && lk.indexOf("3/m/s") >= 0 && (lk.match(/<a /g) || []).length === 2, "an address in an answer becomes a link, and nothing else does");
      click($('#files [data-file="work/fotos-2026.zip"]'), "a large file"); await wait();
      ok($("#files .ftext").textContent.indexOf("(file too large") < 0, "a file that is too large is said in the person's language");
      click($('#hv-info [data-act="files"]'), "the files button");

      // pause and start, the AI service
      var was = S.agents[0].loop;
      click($("#hv-info [data-toggle]"), "pause"); await wait();
      ok(called("POST /api/agents/concierge/" + (was ? "stop" : "start")) && S.agents[0].loop === !was, "pause and start reach the box");
      ok($("#hv-info .statebox").className.indexOf("is-" + S.agents[0].state) >= 0 && (!was || S.agents[0].state === "pause") && $("#hv-info .state").textContent === stateWord()[S.agents[0].state], "the state follows");
      ok((was ? $("#msgs .msg.wait .txt").textContent === t("wait_paused", {name: "Concierge"}) : $("#msgs .msg.wait .runhead").textContent === t("sent_wait", {name: "Concierge"})), "and the conversation says the same about the message that waits");
      click($("#hv-info [data-toggle]"), "start"); await wait();
      ok(S.agents[0].loop === was, "and back");
      change($("#hv-info select[data-harness]"), "claude"); await wait();
      ok(called('POST /api/agents/concierge/harness {"harness":"claude"}') && S.agents[0].harness === "claude", "the AI service of a helper can be chosen");
      go("start", null, true);
      change($("#hlist select[data-harness]"), "opencode"); await wait();
      ok(S.agents[0].harness === "opencode", "also on the card");
      click($("#hlist [data-toggle]"), "pause on the card"); await wait(); click($("#hlist [data-toggle]"), "start on the card"); await wait();
      ok(S.agents[0].loop === was, "pause and start on the card");
    }

    // settings: the AI services and their sign-in
    go("einstellungen", null, true);
    ok($$("#harnesses > li").map(function (e) { return e.id; }).join() === "h-claude,h-vibe,h-grok,h-antigravity,h-opencode", "five AI services");
    if (S.harnesses.claude.installed) {
      var buttons = $$("#harnesses [data-login]");
      ok(buttons.length === 6, "sign-in buttons: one for each service, and Claude's token; found " + buttons.length);
      for (var b of buttons) {
        var id = b.dataset.login; click(b, "sign in " + id); await wait(40);
        ok(openLogin === id && !!$("#h-" + id + " .lpanel") && $$(".lpanel").length === 1, "the sign-in panel of " + id + " opens, alone");
        await pollLogin(); await pollLogin();
        ok(!!$("#h-" + id + " a.link") && $("#h-" + id + " .screen").textContent.length > 10, "the caught link and the screen show for " + id);
      }
      ok(called('POST /api/login/claude {"mode":"token"}') && called('POST /api/login/opencode {}') && called('POST /api/login/grok {}') && called('POST /api/login/antigravity {}'), "the token and the sign-ins reach the box");
      ["Enter", "Up", "Down", "Escape"].forEach(function (k) { click($('#h-opencode [data-key="' + k + '"]'), "key " + k); });
      await wait();
      ok(["Enter", "Up", "Down", "Escape"].every(function (k) { return called('POST /api/login/opencode/input {"key":"' + k + '"}'); }), "the four keys reach the box");
      $("#h-opencode .code").value = " 1234-ABCD "; click($("#h-opencode [data-code]"), "send the code"); await wait(40); await pollLogin();
      ok(called('POST /api/login/opencode/input {"text":"1234-ABCD\\r"}'), "the code is sent with Enter");
      ok($("#h-opencode .st").textContent.length > 0, "the end of the sign-in is said");
      click($("#h-opencode [data-closelogin]"), "close"); await wait();
      ok(called("POST /api/login/opencode/stop") && !$(".lpanel") && openLogin === null, "close ends the sign-in");
      // what was connected through OpenCode in an earlier version goes on until the person takes it away
      ok($("#h-opencode .before").textContent.indexOf(t("oc_before", {name: "ChatGPT"})) === 0, "an earlier connection is named on OpenCode's card");
      click($("#h-opencode [data-part]"), "disconnect"); await wait(60);
      ok(called('POST /api/login/opencode/part {"id":"cred1"}') && !$("#h-opencode .before").textContent, "and can be taken away");
      ok(!!$("#model-grok") && $("#model-grok").options.length === 3 && $("#model-grok").options[0].textContent.indexOf("grok-4.6") > 0 && !$("#model-antigravity"), "Grok's models can be chosen; where none is known there is no list");
      click($("#h-claude [data-test]"), "test"); await wait();
      ok(called("POST /api/test/claude") && $("#h-claude .t").textContent.indexOf("ready") >= 0, "the test shows its answer");
      // a model for each of the three services, the sign-in's state, who runs on what
      ok(!!$("#model-claude") && $("#model-claude").options.length === 5 && $("#model-claude").options[0].textContent.indexOf("claude-fable-5-2") > 0, "Claude's models can be chosen, and automatic names what Claude takes");
      ok($("#model-claude").options[2].value === "claude-fable-5-2" && $("#model-claude").options[2].textContent === "Fable 5.2 · " + t("m_strongest")
         && $("#model-claude").options[1].textContent === "Opus 5.6 · " + t("m_strong"), "a Claude model shows the name Claude Code gives it, with the page's few words");
      ok(!!$("#model-vibe") && $("#model-vibe").options.length === 5 && $("#model-vibe").options[3].textContent.indexOf("mistral-5-0-nano · ") === 0, "Mistral's models can be chosen, each with a few words where its name says what it is");
      ok($("#model-vibe").options[4].textContent === "zai-glm-5-3", "a model whose name says nothing stays bare");
      change($("#model-claude"), "sonnet"); await wait();
      ok(called('POST /api/settings {"claude_model":"sonnet"}') && S.models.claude.chosen === "sonnet" && $("#model-claude").value === "sonnet", "a chosen Claude model is kept");
      change($("#model-vibe"), "mistral-5-0-nano"); await wait();
      ok(called('POST /api/settings {"vibe_model":"mistral-5-0-nano"}') && $("#model-vibe").value === "mistral-5-0-nano", "a chosen Mistral model is kept");
      if (N) { renderStart(); ok($$('#hlist select[data-harness] option').length > 0 && $$('#hlist select[data-harness] option').every(function (o) { return o.textContent === S.harnesses[o.value].title; }), "a helper's choice of service names the service alone, also with a model set for it"); }
      change($("#model-claude"), ""); change($("#model-vibe"), ""); await wait();
      ok(S.models.claude.chosen === "" && S.models.vibe.chosen === "", "back to automatic for both");
      var sc = $('#h-claude button[data-login]:not([data-opt])'), sv = $('#h-vibe button[data-login]:not([data-opt])');
      ok(sc.textContent === t("btn_signin") && sc.classList.contains("primary") && sv.textContent === t("btn_signin_again") && !sv.classList.contains("primary"),
         "a service that is connected offers to sign in again, quietly; one that is not offers to sign in");
      ok($$("#harnesses .who").length === 5 && $$("#harnesses .who").every(function (e) { return e.textContent.length > 8; }), "each service says which helpers run on it");
      // One helper is put into the states that hold it back, one after the other. Each time the card, both
      // pictures, the service's card, the helper's own view and its conversation must say the same (finding U2).
      var fa = S.agents.find(function (a) { return a.harness === "opencode"; });
      if (fa) {
        var ba = B.state.agents.find(function (a) { return a.name === fa.name; });   // the box's own record: the page gets a copy of it
        var was0 = {open: ba.open, busy: ba.busy, loop: ba.loop, last: ba.last, harness: ba.harness, mine: ba.mine}, keepTest = B.state.harnesses.opencode.test, keepTalk = (B.talk[ba.name] || []).slice();
        // what the bubble under the first open message says: the sentence of a Mate at work, else the state's own
        var who = disp(ba.name), line = function () { var w = $("#msgs .msg.wait"); return w ? (w.querySelector(".runhead") || w.querySelector(".txt")).textContent : "(no message waits)"; };
        var shows = async function (st) { await refresh(); fa = S.agents.find(function (a) { return a.name === ba.name; }); same(ba.name, st);
          go("start", null, false); await wait(20); fits("the start with a helper in state " + st); await showAgent(ba.name, "talk");
          ok($("#hv-info .state").textContent === stateWord()[st] && $("#hv-info .statebox").classList.contains("is-" + st) && $('#hv-switch a[data-h="' + ba.name + '"] .sr').textContent === stateWord()[st],
             "the own view of " + ba.name + " says " + st); await wait(20); fits("the view of a helper in state " + st); };
        // 1. the free models pause: it waits, with the time the service guesses
        B.state.opencode.chosen = ""; B.state.free.wait_until = new Date(Date.now() + 40 * 60000).toISOString(); ba.open = 1; ba.busy = false; ba.loop = true; ba.last = null;
        B.state.harnesses.opencode.test = null;
        B.talk[ba.name] = keepTalk.filter(function (m) { return m.a; }).concat([{id: "w1", q: "Hallo?", a: null, from: null, re: null}]);
        await shows("wait");
        ok(!!$("#h-opencode .pause") && $("#h-opencode .pause").textContent === t("free_pause", {time: freeWait()}) && /\d/.test(freeWait()),
           "the OpenCode card says that the free model pauses, until about when by the service's guess, and that it can take longer");
        ok($("#h-opencode .b").textContent === t("b_free_wait"), "its badge says so too");
        ok(detailOf(fa, "wait") === t("d_free", {time: freeWait()}) && fa.until === S.free.wait_until, "the helper's card names the same time");
        var nofreePs = $$("#msgs .msg.wait .txt p");
        ok(nofreePs.length === 3 && nofreePs[0].textContent === t("nofree") && nofreePs[1].textContent === t("nofree_wait", {name: who, time: freeWait()}),
           "its conversation says that no free model answers, and the first way on: wait, until about when by the service's guess, and it can take longer: " + line());
        ok(nofreePs.length === 3 && nofreePs[2].textContent === t("nofree_connect", {name: who, settings: t("nav_settings"), runs: t("runs_on")}) && !!nofreePs[2].querySelector('a[data-go="einstellungen"]')
           && nofreePs[2].querySelector("a").textContent === t("nav_settings"), "and the second way: connect a subscription or an API key and put the helper on that service, with the way to the settings");
        if (nofreePs.length === 3) { click(nofreePs[2].querySelector("a"), "the way to the settings"); ok(view === "einstellungen", "which leads to the settings"); await showAgent(ba.name, "talk"); }
        B.talk[ba.name] = keepTalk.filter(function (m) { return m.a; }).concat([{id: "w0", q: "Bist du da?", a: null, from: null, re: null}, {id: "w1", q: "Hallo?", a: null, from: null, re: null}]);
        await loadTalk(false);
        ok($$("#msgs .msg.wait").length === 2 && $$("#msgs .msg.wait .txt p").length === 3 && $$("#msgs .msg.wait .txt")[0].textContent === t("nofree") && !!$$("#msgs .msg.wait")[1].querySelector("p"),
           "with two messages open the newest one says it in full, the older one in one sentence");
        B.talk[ba.name] = keepTalk.filter(function (m) { return m.a; }).concat([{id: "w1", q: "Hallo?", a: null, from: null, re: null}]);
        // 1b. a run is going: under the open message the conversation says for how long, and the steps the box sends
        B.state.free.wait_until = null; ba.busy = true;
        ba.run = {since: "2026-12-24T17:53:46+00:00", secs: 47, model: "opencode/flint-v1.1-free", free: true, fresh: false, steps: [
          {t: 2, kind: "limit", model: "opencode/hy4-flash-free", until: "2026-12-24T19:00:00+00:00"},
          {t: 2, kind: "ask", model: "opencode/flint-v1.1-free", svc: "opencode", free: true, fresh: false},
          {t: 2, kind: "slow", model: "opencode/flint-v1.1-free", secs: 52},
          {t: 9, kind: "read", file: "work/<b>plan</b>.md"}, {t: 14, kind: "run", n: 3}, {t: 31, kind: "answer"}]};
        await shows("work");
        var stepLines = function () { return $$("#msgs .msg.wait .runsteps li").map(function (e) { return e.textContent; }); }, headLine = function () { var e = $("#msgs .msg.wait .runhead"); return e ? e.textContent : "(no line)"; };
        ok(headLine() === t("run_s", {name: who, n: 47}) && $("#msgs .msg.wait [data-run]").closest("[aria-live]").getAttribute("aria-live") === "off", "while a run goes the conversation says for how long: " + headLine());
        ok(JSON.stringify(stepLines()) === JSON.stringify([t("step_limit", {m: "hy4-flash-free"}), t("step_ask_free", {m: "flint-v1.1-free"}) + " " + t("step_cont"),
             t("step_slow", {m: "flint-v1.1-free", n: 52}), t("step_read", {file: "work/<b>plan</b>.md"}), t("step_run") + " " + t("step_n", {n: 3}), t("step_answer")]),
           "and what the box is doing, step by step: a model at its limit and the next one asked, that the conversation goes on, that the model is slower by the box's own measure, a file read, commands run, the answer written: " + stepLines().join(" | "));
        ok(!$("#msgs .msg.wait .runsteps b") && $("#msgs .msg.wait .runsteps").getAttribute("aria-label") === t("steps_label", {name: who}), "a file's name is shown as text, and the list has a name");
        ba.run.secs = 150; await loadTalk(false); ok(headLine() === t("run_m", {name: who, n: 2}), "after two minutes it counts in minutes: " + headLine());
        ba.run.secs = 1; await loadTalk(false); ok(headLine() === t("works_on", {name: who}), "in the first second it says the plain sentence");
        // ticket 44: the run has begun, but its program is not started before the box has renewed a sign-in
        ba.run.secs = 6; ba.run.waits = "vibe"; ba.run.steps = [{t: 0, kind: "ask", svc: "vibe", model: "", free: false, fresh: false}, {t: 0, kind: "pass", svc: "vibe"}]; await refresh(); await loadTalk(false);
        var vmP = vm(S.agents.find(function (x) { return x.name === ba.name; }));
        ok(headLine() === t("run_pass", {name: who, svc: "Vibe"}) && stepLines()[1] === t("step_pass", {svc: "Vibe"}) && $("#msgs .busyword").textContent === t("st_pass"), "while the box renews a sign-in the conversation says that the Mate waits for it: " + headLine());
        ok(vmP.state === "work" && vmP.word === t("st_pass") && vmP.detail === t("d_pass", {svc: "Vibe"}) && vmP.link.indexOf(t("st_work")) < 0, "and its card does not say that it works: " + vmP.word + ", " + vmP.detail);
        ba.run.waits = ""; ba.run.secs = 9; await refresh(); await loadTalk(false);
        ok(headLine() === t("run_s", {name: who, n: 9}) && vm(S.agents.find(function (x) { return x.name === ba.name; })).word === t("st_work"), "with the sign-in there it works, and the seconds go on");
        ba.run.secs = 8; ba.run.steps = [{t: 0, kind: "ask", svc: "claude", model: "sonnet", free: false, fresh: true}, {t: 1, kind: "ask", svc: "vibe", model: "", free: false, fresh: false},
          {t: 2, kind: "again"}, {t: 3, kind: "write", file: ""}, {t: 3, kind: "read", file: ""}, {t: 4, kind: "write", file: "STATE.md"}, {t: 5, kind: "commit"}, {t: 6, kind: "find"},
          {t: 6, kind: "web"}, {t: 7, kind: "skill"}, {t: 7, kind: "tool"}, {t: 8, kind: "something new"}];
        await loadTalk(false);
        ok(JSON.stringify(stepLines()) === JSON.stringify([t("step_ask_model", {svc: "Claude Code", m: "sonnet"}) + " " + t("step_new"), t("step_ask_svc", {svc: "Vibe"}) + " " + t("step_cont"),
             t("step_again", {name: who}), t("step_write_any"), t("step_read_any"), t("step_write", {file: "STATE.md"}), t("step_commit"), t("step_find"), t("step_web"), t("step_skill"), t("step_tool"), t("step_tool")]),
           "every kind of step the box can send has its words; one the page does not know yet reads as a tool: " + stepLines().join(" | "));
        B.talk[ba.name] = keepTalk.filter(function (m) { return m.a; }).concat([{id: "w0", q: "Bist du da?", a: null, from: null, re: null}, {id: "w1", q: "Hallo?", a: null, from: null, re: null}]);
        await loadTalk(false); fits("a conversation with a run going and twelve steps");
        ok($$("#msgs .msg.wait").length === 2 && $$("#msgs .msg.wait .txt")[0].textContent === t("works_on", {name: who}) && !!$$("#msgs .msg.wait")[1].querySelector(".runsteps"),
           "with two messages open the steps stand under the newest one");
        B.talk[ba.name] = keepTalk.filter(function (m) { return m.a; }).concat([{id: "w1", q: "Hallo?", a: null, from: null, re: null}]);
        ba.busy = false; delete ba.run; await refresh(); await loadTalk(false);
        ok(!$("#msgs .msg.wait .runsteps") && line() === t("sent_wait", {name: who}), "when no run is going the plain sentence stands there again: the message is sent and is taken up");
        B.state.free.wait_until = new Date(Date.now() + 40 * 60000).toISOString(); await refresh();
        ba.loop = false; await shows("pause");
        ok(line() === t("wait_paused", {name: who}), "a helper the person stopped is not said to wait: it does not go on by itself");
        ba.loop = true; B.state.free.wait_until = null; await refresh(); go("einstellungen", null, false);
        ok(!$("#h-opencode .pause"), "when the pause is over the card stops saying so");
        // 2. the daily limit: it stops a helper whose runs go through an API key, and no other
        var today = B.state.costs.today_usd, per = B.state.costs.per_agent;
        B.state.costs.today_usd = B.state.costs.cap_usd; B.state.costs.per_agent = {}; B.state.costs.per_agent[ba.name] = B.state.costs.cap_usd;
        await shows("work");
        ok(!fa.paid && overCap() && line() === t("sent_wait", {name: who}), "at the limit a helper on the free model goes on working");
        ba.harness = "vibe"; await shows("limit");
        ok(fa.paid && detailOf(fa, "limit") === t("d_limit") && line() === t("wait_cap", {name: who}), "a helper on an API key is stopped by the limit, and its conversation says what to do: " + line());
        ok($("#chips .cost").classList.contains("need") && $("#chips .cost").textContent.indexOf(t("cap_hit")) > 0 && $("#costline").textContent.indexOf(t("cap_hit")) > 0, "the chip and the settings say that the limit is reached");
        ba.harness = "opencode"; B.state.costs.today_usd = today; B.state.costs.per_agent = per;
        // 3. its last answer holds a question it marked: it has a question, in the picture too
        ba.open = 0; B.talk[ba.name] = keepTalk.filter(function (m) { return m.a; }).concat([{id: "w3", q: "Plan die Woche.", a: "Die Woche steht.", ask: "Soll ich auch die Einkaufsliste schreiben?", from: null, re: null}]);
        await shows("need");
        ok(detailOf(fa, "need") === t("d_need") && line() === "(no message waits)", "a helper that asked something says so; nothing waits in its conversation");
        ok(!!$('#scene-wide a.room[data-h="' + ba.name + '"]').closest(".is-need, .room") && (LOOK !== "d" || $('#scene-wide a.room[data-h="' + ba.name + '"] .bubble').textContent === t("d_need")), "the picture shows the question");
        // 4. a message comes in while the box updates the programs: it waits for the update
        ba.open = 1; B.state.update.running = true; B.talk[ba.name] = keepTalk.filter(function (m) { return m.a; }).concat([{id: "w2", q: "Hallo?", a: null, from: null, re: null}]);
        await shows("rest");
        ok(fa.hold === "update" && detailOf(fa, "rest") === t("d_update") && line() === t("wait_update", {name: who}), "a message that waits for the update says so on the card and in the conversation");
        B.state.update.running = false; await shows("work");
        ok(line() === t("sent_wait", {name: who}), "after the update the helper works on it");
        // 5. its last run failed
        ba.open = 0; ba.last = {ok: false, at: "2026-12-24T09:10:00+00:00"}; B.talk[ba.name] = keepTalk.filter(function (m) { return m.a; });
        await shows("problem");
        // ================= ticket 15 =================
        var answered = keepTalk.filter(function (m) { return m.a; }), card = function () { return $('#hlist a[data-h="' + ba.name + '"]'); };
        var mate = function () { return S.agents.find(function (a) { return a.name === ba.name; }); };
        var inside = function (e, area) { var r = e.getBoundingClientRect(), R = area.getBoundingClientRect(); return r.height > 0 && r.top >= R.top - 1 && r.bottom <= R.bottom + 1; };
        var atEnd = function (m) { return m.scrollHeight - m.scrollTop - m.clientHeight < 2; };
        var posts = function () { return __calls.filter(function (c) { return c.indexOf("POST /api/agents/" + ba.name + "/message") === 0; }).length; };
        Object.keys(was0).forEach(function (k) { ba[k] = was0[k]; }); ba.open = 0; ba.busy = false; ba.loop = true; ba.last = null; B.state.harnesses.opencode.test = keepTest;

        // 6. a question the Mate marked (rows 1 and 2): its own words on the card, on the start page and in the chat
        var asked = "Wofür soll der neue Mate sein: für den Garten, die Küche oder etwas anderes? Und wie soll er heißen? " +
                    "Sag mir bitte auch, ob er jeden Morgen von selbst etwas tun soll oder nur dann, wenn du ihm schreibst.";
        B.talk[ba.name] = answered.concat([
          {id: "q0", q: "Kannst du mir helfen?", a: "Ja, gern.", ask: "Wobei genau?", from: null, re: null},
          {id: "q1", q: "Bei einem neuen Mate.", a: "Gut.", from: null, re: null},
          {id: "q2", q: "Leg bitte einen neuen Mate an.", a: "Das mache ich gern.\nDafür brauche ich noch etwas von dir.", ask: asked, from: null, re: null}]);
        await shows("need");
        var Q = mate().question, short = Q ? Q.short : "";
        ok(!!Q && Q.id === "q2" && Q.text === asked && short.length <= 160 && short.length > 100 && / \.\.\.$/.test(short) && asked.indexOf(short.slice(0, -4)) === 0,
           "the box names the question the Mate waits on, and its words cut for a card: " + short);
        var marked = $$("#msgs .ask"), text = marked.length ? marked[0].parentNode.querySelector(".txt") : null;
        ok(marked.length === 1 && marked[0].id === "ask-open" && marked[0].querySelector(".ask-q").textContent === asked && marked[0].querySelector(".ask-l").textContent === t("ask_label")
           && !!marked[0].querySelector(".ask-l svg"), "in the chat the question stands apart from its answer: its own words, the words that mark it, and a sign");
        ok(!!text && text.textContent === "Das mache ich gern.\nDafür brauche ich noch etwas von dir.", "what the answer says besides stands before it, without the question: " + (text ? text.textContent : ""));
        ok(parseFloat(getComputedStyle(marked[0]).borderTopWidth) >= 2 && getComputedStyle(marked[0]).backgroundColor !== getComputedStyle(text).backgroundColor && inside(marked[0], $("#msgs")),
           "it has a frame and a ground of its own, and it is in sight where the chat opens");
        ok($("#msgs").textContent.indexOf("QUESTION") < 0 && $$("#msgs .msg.them .txt").some(function (e) { return e.textContent === "Ja, gern.\n\nWobei genau?"; }),
           "a question the person has answered reads as the end of its answer, without a mark; the mark a Mate types is nowhere");
        var way = $("#hv-info button.hask");
        ok(!!way && way.querySelector(".hask-q").textContent === short && way.querySelector(".hask-l").textContent === t("ask_label") && way.querySelector(".hask-go").textContent === t("ask_go"),
           "the Mate's card shows the question's own words, and a way to it");
        $("#msgs").scrollTop = 0; click(way, "the way to the question");
        ok(document.activeElement === $("#ask-open") && inside($("#ask-open"), $("#msgs")) && $("#ask-open").classList.contains("flash"), "a tap on it leads to the question in the chat and marks it for a moment");
        fits("the view of a helper with a marked question");
        go("start", null, true); await wait(20);
        var onCard = card().querySelector(".hask"), room = $('#scene-wide a.room[data-h="' + ba.name + '"]');
        ok(!!onCard && onCard.querySelector(".hask-q").textContent === short && onCard.querySelector(".hask-l").textContent === t("ask_label") && (room.getAttribute("aria-label") || "").indexOf(short) > 0,
           "the start page's card shows the question's own words, and the picture's room says them to a screen reader");
        var nAsk = S.agents.filter(function (a) { return a.question; }).length, chip = $("#chips .ask"), chipSays = function (k) { return k === 1 ? t("chip_ask_1", {n: 1}) : t("chip_ask_n", {n: k}); };
        ok(!!chip && chip.textContent === chipSays(nAsk) && chip.dataset.go === "helfer" && chip.dataset.h === ba.name, "a chip counts the questions and leads to the first: " + (chip ? chip.textContent : ""));
        fits("the start with a marked question");
        $("#msgs").scrollTop = 0; click(card(), "the card with the question"); await wait(40);
        ok(view === "helfer" && cur === ba.name && !!$("#ask-open") && inside($("#ask-open"), $("#msgs")) && $("#ask-open").classList.contains("flash"), "a tap on the card leads to the question in the chat, where it is marked");

        // The person answers. At once, while the box has not answered a thing: the question's mark is gone (row 2), and
        // the message stands in the chat with the bubble of work under it (row 8).
        var theBox = window.fetch, held = [], before = posts();
        window.fetch = function (u, opt) { return new Promise(function (res) { held.push(function () { res(theBox(u, opt)); }); }); };
        $("#say").value = "Für den Garten. Er soll Beet heißen."; $("#composer").requestSubmit();
        ok(posts() === before && held.length === 1, "the message is on its way and the box has answered nothing yet");
        ok(!$("#msgs .ask") && !$("#hv-info .hask") && !card().querySelector(".hask") && (nAsk === 1 ? !$("#chips .ask") : $("#chips .ask").textContent === chipSays(nAsk - 1))
           && $("#hv-info .state").textContent !== stateWord().need, "the question is no longer marked: not in the chat, not on the Mate's card, not on the start page");
        var mine = $$("#msgs .msg.me .txt").pop(), bubble = $("#msgs .msg.wait.is-work");
        ok(!!mine && mine.textContent === "Für den Garten. Er soll Beet heißen." && $("#say").value === "" && atEnd($("#msgs")), "the message stands in the chat at once, and the chat is at its newest");
        ok(!!bubble && bubble === $("#msgs").lastElementChild && bubble.querySelectorAll(".dots i").length === 3 && seen(bubble.querySelector(".dots i"))
           && bubble.querySelector(".runhead").textContent === t("sent_wait", {name: who}), "under it stands the bubble of work: a sign, and in plain words that the message is sent and is taken up");
        ok(bubble.querySelector(".sr").textContent === t("works_on", {name: who}) && bubble.querySelector(".txt").getAttribute("aria-live") === "off" && bubble.querySelector(".busy").getAttribute("aria-hidden") === "true"
           && $("#msgs").getAttribute("aria-live") === "polite", "a screen reader is told once that the Mate works; the sign, the word and the seconds are kept from it");
        var wordsOf = busyKeys(themeOf(mate())).map(function (k) { return t(k); }), word = function () { var e = $("#msgs .busyword"); return e ? e.textContent : ""; };
        ok(wordsOf.indexOf(word()) >= 0 && wordsOf.length >= 4 && wordsOf.every(function (w) { return w.length > 3 && w.indexOf("wk_") < 0; }) && seen($("#msgs .busyword")),
           "beside the sign stands a word of doing, one of those for the Mate's theme and the general ones: " + word());
        fits("the chat with a message just sent");
        window.fetch = theBox; held.splice(0).forEach(function (f) { f(); }); await wait(150); await refresh(); await wait(30);
        ok(posts() === before + 1 && $$("#msgs .msg.me .txt").filter(function (e) { return e.textContent === "Für den Garten. Er soll Beet heißen."; }).length === 1, "then the box has the message, and it stands in the chat once");
        ok(mate().state === "work" && !mate().question && !$("#msgs .ask") && !$("#hv-info .hask") && !card().querySelector(".hask"), "the box says the same: no question is open any more, before the Mate has answered");
        ok($$("#msgs .msg.them .txt").some(function (e) { return e.textContent.indexOf(asked) > 0; }), "the question's words stay in the chat, as plain text");
        ok(!!$("#msgs .msg.wait.is-work .dots") && line() === t("sent_wait", {name: who}), "until a run begins the bubble says that the message is taken up");
        var stopB = function () { return $("#msgs [data-halt]"); };
        ok(!!stopB() && !seen(stopB()), "and there is nothing to stop yet: the button is not shown");
        ba.busy = true; ba.run = {since: "2026-12-24T17:53:46+00:00", secs: 12, model: "opencode/deepseek-v4.1-flash-free", free: true, fresh: false, steps: [
          {t: 1, kind: "ask", model: "opencode/deepseek-v4.1-flash-free", svc: "opencode", free: true, fresh: false}, {t: 5, kind: "read", file: "ROLE.md"}]};
        await refresh(); await loadTalk(false);
        ok(headLine() === t("run_s", {name: who, n: 12}) && stepLines().length === 2 && !!$("#msgs .msg.wait.is-work .dots") && wordsOf.indexOf(word()) >= 0,
           "once the run goes the same bubble shows the seconds and the steps (ticket 13), the sign and the word above them");
        // what moves, and what holds it still
        var root = document.documentElement, wasCalm = root.classList.contains("calm"), less = matchMedia("(prefers-reduced-motion: reduce)").matches;
        var moves = function () { return getComputedStyle($("#msgs .dots i")).animationName; }, turn = function () { var w = word(); wordSince = 0; paintBusy(); return word() !== w; };
        root.classList.remove("calm");
        ok(less ? moves() === "none" : moves() === "dot", "the sign moves (or stands still where the device asks for less motion): " + moves());
        ok(turn() === !less && wordsOf.indexOf(word()) >= 0, "after a few seconds the word changes to another one of its list");
        root.classList.add("calm");
        ok(moves() === "none" && seen($("#msgs .dots i")), "under the hook ?ruhig=1 the sign stands still, and it is still there");
        ok(!turn() && !turn(), "and the word does not change by itself");
        root.classList.remove("calm");
        var askMedia = window.matchMedia; window.matchMedia = function (x) { return /prefers-reduced-motion: reduce/.test(x) ? {matches: true} : askMedia.call(window, x); };
        ok(still() && !turn(), "nor does it when the device asks for less motion");
        window.matchMedia = askMedia; root.classList.toggle("calm", wasCalm);
        // ticket 37: the button that stops this run. It stands with the running answer, it is not the pause, and it is pressed once
        var halts = function () { return __calls.filter(function (c) { return c.indexOf("POST /api/agents/" + ba.name + "/halt") === 0; }); }, h0 = halts().length, sb = stopB(), pauseB = $("#hv-info [data-toggle]");
        var keepRun = ba.run, newestOf = function () { return B.talk[ba.name][B.talk[ba.name].length - 1]; };
        ok(!!sb && seen(sb) && !sb.disabled && sb.textContent === t("btn_halt") && $$("[data-halt]").filter(seen).length === 1 && sb.closest(".msg") === $("#msgs").lastElementChild,
           "while the run goes one button to stop it stands with the running answer: " + (sb ? sb.textContent : "(none)"));
        var sr = sb.getBoundingClientRect();
        ok(sr.height >= 44 && sr.width >= 44 && inside(sb, $("#msgs")) && atEnd($("#msgs")), "it is large enough for a finger, and in sight without scrolling: " + Math.round(sr.width) + " x " + Math.round(sr.height) + " px");
        ok(!!pauseB && pauseB.textContent === t("btn_pause") && pauseB.textContent !== sb.textContent && pauseB.querySelector("svg").innerHTML !== sb.querySelector("svg").innerHTML && !sb.closest("#hv-info"),
           "it is not to be taken for the pause: another word, another sign, another place");
        ok(!sb.closest('[aria-live="off"]') && sb.tabIndex === 0, "a keyboard and a screen reader reach it");
        fits("the chat with the button to stop the run");
        B.haltFails = true; click(sb, "stop"); await wait(120);
        ok(halts().length === h0 + 1 && stopB() === sb && !sb.disabled && sb.textContent === t("halt_bad") && !!$("#msgs .msg.wait.is-work .dots"), "when the box cannot, the button says so and can be pressed once more: " + sb.textContent);
        fits("the chat after the box could not stop the run");
        var gone = []; window.fetch = function (u, opt) { return new Promise(function (res) { gone.push(function () { res(theBox(u, opt)); }); }); };
        click(sb, "stop"); var asked37 = gone.length; sb.click();   // as a person's second press: a button that is switched off does not take it
        ok(asked37 === 1 && gone.length === 1 && sb.disabled && sb.textContent === t("halting") && seen(sb), "pressed: it says at once that the run is being stopped, and a second press sends nothing: " + sb.textContent);
        fits("the chat while the run is being stopped");
        window.fetch = theBox; gone.splice(0).forEach(function (f) { f(); }); await wait(200);
        ok(halts().length === h0 + 2 && halts().pop() === "POST /api/agents/" + ba.name + "/halt {}", "one request, with nothing in it but the Mate's name in the address: " + halts().pop());
        var end37 = $("#msgs").lastElementChild;
        ok(!stopB() && !$("#msgs .msg.wait") && !$("#msgs .dots") && end37.classList.contains("them") && end37.querySelector(".txt").textContent === B.haltSays && atEnd($("#msgs")),
           "then the bubble is gone and the box's line stands as the answer: " + end37.textContent);
        ok(mate().state === "rest" && mate().loop && $("#hv-info [data-toggle]").textContent === t("btn_pause") && !$("#say").disabled, "the Mate is not paused, and the next message can be written");
        ok(!askMedia.call(window, "(hover: hover)").matches || document.activeElement === $("#say"), "with a mouse and keys the field to write in is ready at once");
        // the run had ended by itself just as the button was pressed; and the run after it
        newestOf().a = null; ba.open = 1; ba.busy = true; ba.run = keepRun; await refresh(); await loadTalk(false); sb = stopB();
        ok(!!sb && seen(sb) && sb.textContent === t("btn_halt"), "(the message is open again and a run goes)");
        ba.busy = false; delete ba.run; ba.open = 0; newestOf().a = "Beet ist fertig."; click(sb, "stop, too late"); await wait(120);
        ok(!stopB() && $("#msgs").lastElementChild.querySelector(".txt").textContent === "Beet ist fertig.", "a run that had just ended by itself: no fault is named, and its answer stands");
        newestOf().a = null; ba.open = 1; ba.busy = true; ba.run = keepRun; await refresh(); await loadTalk(false);
        ok(seen(stopB()) && !stopB().disabled && stopB().textContent === t("btn_halt"), "the next run has a button that can be pressed");
        // a run that takes long to end: the box says so, and the button waits with it
        B.haltStill = true; click(stopB(), "stop, and it takes long"); await wait(120);
        ok(seen(stopB()) && stopB().disabled && stopB().textContent === t("halting"), "a run that has not ended yet: the button goes on saying that it is being stopped: " + stopB().textContent);
        ba.busy = false; delete ba.run; await refresh(); await loadTalk(false); ok(!seen(stopB()), "when it has ended there is nothing to stop");
        ba.busy = true; ba.run = keepRun; await refresh(); await loadTalk(false);
        ok(seen(stopB()) && !stopB().disabled && stopB().textContent === t("btn_halt"), "and the run after it has a button that can be pressed");
        ok(stopB().getBoundingClientRect().width < Math.max(200, stopB().closest(".msg").getBoundingClientRect().width * .6), "the button is as wide as its word, no bar: " + Math.round(stopB().getBoundingClientRect().width) + " px");
        ok(!$("#v-start [data-halt]"), "the start page has no such button");
        // the sign ends with the work: a state that holds the Mate back has its own sentence and no sign
        ba.busy = false; delete ba.run;
        B.state.free.wait_until = new Date(Date.now() + 40 * 60000).toISOString(); B.state.harnesses.opencode.test = null; await refresh(); await loadTalk(false);
        ok(mate().state === "wait" && !$("#msgs .dots") && !$("#msgs .is-work") && $$("#msgs .msg.wait .txt p").length === 3, "waiting for the free model: its own sentences, no sign");
        B.state.free.wait_until = null; B.state.harnesses.opencode.test = keepTest; ba.loop = false; await refresh(); await loadTalk(false);
        ok(mate().state === "pause" && !$("#msgs .dots") && line() === t("wait_paused", {name: who}), "paused: its own sentence, no sign");
        held = []; window.fetch = function (u, opt) { return new Promise(function (res) { held.push(function () { res(theBox(u, opt)); }); }); };
        $("#say").value = "Bist du wach?"; $("#composer").requestSubmit();
        ok($$("#msgs .msg.me .txt").pop().textContent === "Bist du wach?" && !$("#msgs .dots") && !$("#msgs .is-work") && $("#msgs").lastElementChild.querySelector(".txt").textContent === t("wait_paused", {name: who})
           && $("#hv-info .state").textContent === stateWord().pause, "a message sent to a Mate that is held back stands in the chat at once too, with that state's sentence under it and no sign of work");
        window.fetch = theBox; held.splice(0).forEach(function (f) { f(); }); await wait(150);
        ba.loop = true; ba.harness = "vibe"; var spent = B.state.costs.today_usd; B.state.costs.today_usd = B.state.costs.cap_usd; await refresh(); await loadTalk(false);
        ok(mate().state === "limit" && !$("#msgs .dots") && line() === t("wait_cap", {name: who}), "at the daily limit: its own sentence, no sign");
        ba.harness = "opencode"; B.state.costs.today_usd = spent;
        var newest = B.talk[ba.name][B.talk[ba.name].length - 1]; B.talk[ba.name].forEach(function (m) { if (m.a == null) m.a = "Ja."; }); newest.a = "Das hat nicht geklappt."; ba.open = 0; ba.last = {ok: false, at: "2026-12-24T09:10:00+00:00"}; await refresh(); await loadTalk(false);
        ok(mate().state === "problem" && !$("#msgs .msg.wait") && !$("#msgs .dots"), "a run that failed: no bubble of work");
        newest.a = "Beet ist angelegt."; ba.last = null; await refresh(); await loadTalk(false);
        ok(mate().state === "rest" && !$("#msgs .msg.wait") && !$("#msgs .dots") && atEnd($("#msgs")), "the answer is there: the sign is gone, the answer stands in its place");

        // ticket 39: a new conversation. The button stands above the chat, one question comes first, and the window is empty after it
        var anews = function () { return __calls.filter(function (c) { return c.indexOf("POST /api/agents/" + ba.name + "/anew") === 0; }); }, a0 = anews().length, newB = $("#hv-new"), newD = function () { return $("#newdlg"); };
        var goB = function () { return newD().querySelector("[data-act=newgo]"); }, noB = function () { return newD().querySelector("[data-act=delcancel]"); };
        var keep39 = JSON.stringify(B.talk[ba.name]), sent39 = JSON.stringify((B.sent || {})[ba.name] || []);
        ok(!!newB && seen(newB) && newB.querySelector("span").textContent === t("nt_btn") && newB.title === t("nt_btn") && !!newB.closest(".chat-head"), "above the conversation stands a button for a new one");
        var nr = newB.getBoundingClientRect(), cr = $("#v-helfer .chat").getBoundingClientRect();
        ok(nr.height >= 36 && nr.width >= 36 && nr.left >= cr.left && nr.right <= cr.right, "it can be pressed, and lies within the chat: " + Math.round(nr.width) + " x " + Math.round(nr.height) + " px");
        fits("the chat with the button for a new conversation");
        click(newB, "a new conversation"); await wait(30);
        ok(!!newD() && anews().length === a0 && $("#newdlg-h").textContent === t("nt_h", {name: who}) && $("#newdlg-p").textContent === t("nt_p") && newD().textContent.indexOf(t("nt_kept", {name: who})) > 0,
           "a question comes first: what goes, and what stays; nothing is sent yet");
        var box39 = $("#newdlg-notes"), lab39 = box39.closest("label");
        ok(!box39.checked && lab39.textContent.indexOf(t("nt_notes")) === 0 && lab39.textContent.indexOf(t("nt_notes_p")) > 0 && lab39.getBoundingClientRect().height >= 44, "the box to tick for the notes is there, and not ticked");
        ok(document.activeElement === noB() && $("main").inert, "the keyboard stands on the button that changes nothing, and the page behind takes no key");
        fits("the question before a new conversation");
        click(noB(), "cancel"); await wait(20);
        ok(!newD() && anews().length === a0 && $$("#msgs .msg").length > 0 && document.activeElement === newB && !$("main").inert, "cancel: nothing happened, and the keyboard is back where it was");
        click(newB, "a new conversation"); B.anewFail = true; click(goB(), "start anew"); await wait(120);
        ok(!!newD() && $("#newdlg-err").textContent === t("nt_err") && !goB().disabled && $$("#msgs .msg").length > 0, "when the box cannot, the question says so and stays, and so do the messages");
        fits("the question after the box could not");
        var slow39 = []; window.fetch = function (u, opt) { return new Promise(function (res) { slow39.push(function () { res(theBox(u, opt)); }); }); };
        box39 = $("#newdlg-notes"); box39.checked = true; click(goB(), "start anew"); goB().click(); newTalk();
        ok(slow39.length === 1 && $("#newdlg-say").textContent === t("nt_doing") && box39.disabled, "while it goes the question says so, and two presses are one request");
        window.fetch = theBox; slow39.splice(0).forEach(function (f) { f(); }); await wait(200);
        var way39 = "POST /api/agents/" + ba.name + "/anew ";
        ok(anews().length === a0 + 2 && anews()[a0] === way39 + JSON.stringify({notes: false}) && anews()[a0 + 1] === way39 + JSON.stringify({notes: true}), "the box is told whether the notes go: only when the box was ticked");
        ok(!newD() && !$("main").inert && !$$("#msgs .msg").length && $("#msgs .empty").textContent === t("chat_hello_0") && !seen($("#hv-new")), "then the window is empty, with the line for the first message, and there is nothing left to empty");
        ok(!askMedia.call(window, "(hover: hover)").matches || document.activeElement === $("#say"), "with a mouse and keys the field to write in is ready");
        ok(hello === true, "the first steps on the start page do not begin again");
        fits("the chat after a new conversation");
        B.talk[ba.name] = JSON.parse(keep39).concat([{id: "n39", q: "Und jetzt?", a: null, from: null, re: null}]); if (B.sent) B.sent[ba.name] = JSON.parse(sent39);
        ba.open = 1; ba.busy = true; ba.run = keepRun; await refresh(); await loadTalk(false);
        click($("#hv-new"), "a new conversation while the Mate works");
        ok(!!newD() && $("#newdlg-p").textContent === t("nt_p") + " " + t("nt_run", {name: who}), "while the Mate works the question says that this is stopped");
        document.dispatchEvent(new KeyboardEvent("keydown", {key: "Escape", bubbles: true})); await wait(20); ok(!newD(), "Escape closes it");
        ba.open = 0; ba.busy = false; delete ba.run; B.talk[ba.name] = JSON.parse(keep39); B.begun = {}; await refresh(); await loadTalk(false);

        // 7. a chat of forty messages (row 3): it scrolls inside its own area, the field stays in reach
        var many = []; for (var k = 1; k <= 40; k++) many.push({id: "m" + k, q: "Frage " + k + ": Was gibt es am " + k + ". Tag?",
          a: "Antwort " + k + ". " + (k % 3 ? "Nudeln mit Gemüse." : "Etwas länger: Linsensuppe mit Brot, dazu ein Salat, und zum Nachtisch Obst aus dem Garten."), from: null, re: null});
        B.talk[ba.name] = many; ba.open = 0; await refresh(); go("start", null, true); await showAgent(ba.name, "talk"); await wait(40);
        var M = $("#msgs"), F = $("#composer"), bar = $("#nav-bottom"), floor = function () { return seen(bar) ? bar.getBoundingClientRect().top : window.innerHeight; };
        ok($$("#msgs .msg").length === 80 && M.scrollHeight > 3 * M.clientHeight && getComputedStyle(M).overflowY === "auto",
           "forty messages and their answers: the conversation is longer than its area and scrolls inside it, " + M.scrollHeight + " px in " + M.clientHeight);
        ok(atEnd(M) && inside(M.lastElementChild, M) && M.lastElementChild.textContent.indexOf("Antwort 40.") >= 0, "it opens at the newest message");
        var fr = F.getBoundingClientRect(), wide = root.clientWidth >= 1000;
        ok(window.scrollY === 0 && fr.top > 0 && fr.bottom <= floor() + 1 && seen($("#say")) && seen($("#composer button[type=submit]")),
           "the field to write in is in sight without scrolling the page: it ends at " + Math.round(fr.bottom) + " px, the screen leaves room down to " + Math.round(floor()));
        ok(M.clientHeight >= 220 && $("#v-helfer .chat").getBoundingClientRect().top >= 0, "above it the chat shows " + M.clientHeight + " px of the conversation");
        // (the card of what a Mate can do and knows, ticket 25, made a Mate's view some 450 px higher; forty messages would make it thousands)
        ok(root.scrollHeight <= (wide ? 2850 : 3800), "the page itself stays short however long the chat is: " + root.scrollHeight + " px");
        fits("a chat of forty messages");
        many.push({id: "m41", q: "Und morgen?", a: "Antwort 41.", from: null, re: null}); await loadTalk(false);
        ok($$("#msgs .msg").length === 82 && atEnd(M), "when a new message arrives the chat stays at the newest");
        M.scrollTop = 300; many.push({id: "m42", q: "Und übermorgen?", a: "Antwort 42.", from: null, re: null}); await loadTalk(false); await refresh(); await wait(30);
        ok($$("#msgs .msg").length === 84 && Math.abs(M.scrollTop - 300) < 2, "unless the person scrolled up to read: then the chat stays where they read, at " + M.scrollTop);
        $("#say").value = "Danke."; $("#composer").requestSubmit(); await wait(120);
        ok(atEnd(M) && $("#msgs .msg.wait.is-work") === M.lastElementChild, "sending leads back to the newest");
        if (!wide) {   // a phone's keyboard, pretended: 430 px of the screen are left in sight
          var realView = window.visualViewport, shortView = {height: 430, width: window.innerWidth, offsetTop: 0, offsetLeft: 0, addEventListener: function () {}}, put = false;
          try { Object.defineProperty(window, "visualViewport", {value: shortView, configurable: true}); put = window.visualViewport === shortView; } catch (e) {}
          if (!put) E.push("the stub could not pretend a keyboard");
          else {
            window.scrollTo(0, 0); $("#say").focus(); keepSay();
            var kr = F.getBoundingClientRect();
            ok(kr.bottom <= 431 && kr.bottom > 380 && kr.top >= 0, "with a keyboard open the field stands at the lower edge of what is left in sight: from " + Math.round(kr.top) + " to " + Math.round(kr.bottom) + " of 430 px");
            ok(atEnd(M) && M.getBoundingClientRect().bottom > 60 && M.getBoundingClientRect().bottom <= kr.top + 1, "and the newest of the chat stands above it");
            $("#say").blur(); try { Object.defineProperty(window, "visualViewport", {value: realView, configurable: true}); } catch (e) {}
            window.scrollTo(0, 0);
          }
        }

        // 8. the model on the card (row 4), and a model of its own for one Mate (row 5)
        B.talk[ba.name] = answered; ba.open = 0; await refresh(); await showAgent(ba.name, "talk");
        var sel = function () { return $("#hv-info select[data-mmodel]"); }, names1 = function () { return $("#hv-info .service .model").textContent; };
        var foot = function () { return card().parentNode.querySelector(".hmodel").textContent; }, ownLine = function (h) { return $("#h-" + h + " .own").textContent; };
        var onOc = S.agents.filter(function (a) { return a.harness === "opencode"; }).length, follows = function (k) { return t(k === 1 ? "svc_follow_1" : "svc_follow_n", {n: k}); };
        ok(!mate().mine && names1() === t("model_free", {m: "deepseek-v4.1-flash-free"}) && foot() === names1(), "a Mate on OpenCode's free model names it as before, on its card and on the start page: " + names1());
        ok(!!sel() && sel().value === "" && sel().options[0].textContent === t("model_follow_m", {m: "deepseek-v4.1-flash-free"}) && sel().options.length === S.opencode.models.length + 1 && !sel().disabled && !!sel().closest("label")
           && (sel().compareDocumentPosition($("#hv-info select[data-harness]")) & 2) === 2, "under the program a model of its own can be chosen for the Mate, from what its service offers; the first entry follows the service");
        ok(ownLine("opencode") === follows(onOc), "the service's card says how many Mates follow its model: " + ownLine("opencode"));
        change(sel(), "openai/gpt-5.5"); await wait();
        ok(called('POST /api/agents/' + ba.name + '/model {"model":"openai/gpt-5.5"}') && !!mate().mine && mate().mine.model === "openai/gpt-5.5" && sel().value === "openai/gpt-5.5", "the chosen model is kept for this Mate");
        ok(names1() === t("model_line_mine", {m: "openai/gpt-5.5"}) && foot() === names1(), "its card and the start page name it, and say that it was chosen for this Mate: " + names1());
        ok(ownLine("opencode") === (onOc > 1 ? follows(onOc - 1) + " " : "") + t("svc_own", {names: who + " (openai/gpt-5.5)"}) && S.opencode.chosen === "" && $("#ocmodel").value === "",
           "the service's card names the Mate with a model of its own, and the service's own model is as it was: " + ownLine("opencode"));
        go("einstellungen", null, false); fits("the settings with a Mate that has a model of its own");
        ok(mate().paid === false, "without the key of the model's provider its runs cost nothing");
        B.state.keys.OPENAI_API_KEY = true; B.state.free.wait_until = new Date(Date.now() + 40 * 60000).toISOString(); await refresh();
        ok(mate().paid === true && S.costs.counted.indexOf("opencode") >= 0 && mate().state === "rest", "with that key in the box a run of this Mate costs money, and the free models' pause does not hold it back");
        ok(S.agents.filter(function (a) { return a.harness === "opencode" && a.name !== ba.name; }).every(function (a) { return a.paid === false && (a.state === "wait" || !a.loop || a.busy); }),
           "the Mates that follow the service stay free of cost, and they wait");
        B.state.keys.OPENAI_API_KEY = false; B.state.free.wait_until = null;
        ba.mine.lost = true; await refresh(); await showAgent(ba.name, "talk");
        ok(!!$("#hv-info .model.lost") && $("#hv-info .model.lost").textContent === t("model_lost", {svc: "OpenCode", m: "openai/gpt-5.5", name: who}) && names1() === t("model_free", {m: "deepseek-v4.1-flash-free"})
           && sel().value === "openai/gpt-5.5" && foot() === names1(), "a model the service no longer offers: the Mate follows the service, its card says so and names the model it runs on now");
        ok(ownLine("opencode") === follows(onOc), "and the service's card counts it among those that follow");
        fits("the view of a helper whose own model is gone");
        ba.mine = {model: "opencode/tiny-1", lost: false, small: true}; await refresh();
        ok(!!$("#hv-info .small-model") && $("#hv-info .small-model").textContent === t("model_small_mine", {n: 200, name: who}) && sel().value === "opencode/tiny-1"
           && sel().options.length === S.opencode.models.length + 2 && !$("#hv-info .model.lost") && names1() === t("model_line_mine", {m: "tiny-1"}), "a chosen model that holds little is kept, and the card says that it is small");
        change($("#hv-info select[data-harness]"), "claude"); await wait();
        ok(mate().harness === "claude" && !mate().mine && sel().value === "" && sel().options.length === S.models.claude.list.length + 1, "on another program the Mate's own model is cleared: it follows that service");
        ok(names1() === t("model_line", {m: "Fable 5.2 · " + t("m_strongest")}) && foot() === names1(), "its card names what the service took at its last run, by the name Claude Code gives it: " + names1());
        B.state.models.claude.auto = "claude-opus-5-5"; await refresh();
        ok(names1() === t("model_line", {m: "Opus 5.5 · " + t("m_strong")}), "a model the list does not name reads as a name, not as an id: " + names1());
        B.state.models.claude.auto = ""; await refresh();
        ok(names1() === t("model_line", {m: t("model_own")}) && sel().options[0].textContent === t("model_follow"), "before the service's first run the card says automatic, and the first entry names no model: " + names1());
        B.state.models.claude.chosen = "sonnet"; await refresh();
        ok(names1() === t("model_line", {m: "Sonnet 5.6 · " + t("m_mid")}), "the model set for the service comes before that: " + names1());
        change(sel(), "haiku"); await wait();
        ok(!!mate().mine && mate().mine.model === "haiku" && names1() === t("model_line_mine", {m: "Haiku 5.5 · " + t("m_small")}) && ownLine("claude").indexOf(t("svc_own", {names: who + " (Haiku 5.5)"})) >= 0, "and the Mate's own model before both: " + names1());
        ok(sel().options[0].textContent === t("model_follow_m", {m: "Sonnet 5.6"}) && $$("#hv-info select[data-harness] option").every(function (o) { return o.textContent === S.harnesses[o.value].title; }),
           "with a model of its own the service's stands only in the first entry, and the choice of program names no model: " + sel().options[0].textContent);
        fits("the view of a helper with a model of its own");
        change(sel(), ""); await wait();
        ok(called('POST /api/agents/' + ba.name + '/model {"model":""}') && !mate().mine && names1() === t("model_line", {m: "Sonnet 5.6 · " + t("m_mid")}), "the first entry clears it: the Mate follows the service again");
        B.state.models.claude.chosen = ""; B.state.models.claude.auto = "claude-fable-5-2";
        change($("#hv-info select[data-harness]"), "opencode"); await wait();

        // 9. speaking in place of typing (row 7), with a stand-in for the browser's recognition
        var mic = function () { return $("#mic"); }, note = function () { return $("#saynote"); }, rec = function () { return __Rec.made[__Rec.made.length - 1]; };
        var pressed = function () { return mic().getAttribute("aria-pressed") === "true"; }, sentSoFar = posts(), calls0 = __calls.length;
        try { localStorage.removeItem("den-mic-told"); } catch (e) {} micTold = false;
        ok(micCan() && !!mic() && !mic().hidden && seen(mic()) && mic().getAttribute("aria-label") === t("mic_start") && !pressed() && note().hidden && !!mic().querySelector("svg"),
           "where the browser can listen a button to speak stands in the field's row, with a name for a screen reader");
        var mr = mic().getBoundingClientRect(), sr = $("#composer button[type=submit]").getBoundingClientRect(), tr = $("#say").getBoundingClientRect();
        ok(mr.width >= 44 && mr.height >= 44 && ($("#composer").classList.contains("wide") && innerWidth < 800 ? tr.bottom <= mr.top && tr.width >= 250 : tr.right <= mr.left && tr.width >= 130) && mr.right <= sr.left && Math.abs(mr.bottom - sr.bottom) < 2,
           "the field, the microphone and Send stand in one row, on a phone the field above them while one writes; the field is " + Math.round(tr.width) + " px wide");
        var idle = mic().innerHTML, made = __Rec.made.length; $("#say").value = "Schon getippt.";
        click(mic(), "the microphone");
        ok(__Rec.made.length === made + 1 && rec().on && rec().lang === {de: "de-DE", en: "en-US", fr: "fr-FR", es: "es-ES", it: "it-IT"}[B.code] && rec().interimResults === true && rec().continuous === micLasting(),
           "a tap starts the browser's own recognition, in the box's language (" + rec().lang + "), with the words given while the person speaks");
        ok(pressed() && mic().getAttribute("aria-label") === t("mic_stop") && mic().classList.contains("on") && mic().innerHTML !== idle, "the button shows that it listens, not by colour alone: it is pressed in, has another drawing and another name");
        ok(!note().hidden && note().textContent === t("mic_on") + " " + t("mic_hint") + " " + t("mic_truth") && note().getAttribute("role") === "status" && seen(note()),
           "under the field: that it listens, that pauses are fine, how to end it and, at the first use, where the sound goes");
        rec().hear([["hallo conci", false]]);
        ok($("#say").value === "Schon getippt. hallo conci", "what is heard goes into the field while the person still speaks, after the text that stood there: " + $("#say").value);
        rec().hear([["Hallo Concierge,", true], [" bitte plane die Woche", false]]);
        ok($("#say").value === "Schon getippt. Hallo Concierge, bitte plane die Woche" && posts() === sentSoFar, "the words are set right as the browser settles them, and nothing is sent");
        fits("the chat while the microphone listens");
        click(mic(), "the microphone, again"); await wait(20);
        ok(!rec().on && !pressed() && mic().innerHTML === idle && mic().getAttribute("aria-label") === t("mic_start") && $("#say").value === "Schon getippt. Hallo Concierge, bitte plane die Woche" && posts() === sentSoFar,
           "a second tap stops it; the text stays in the field for the person to read and send");
        ok(note().textContent === t("mic_truth") && !note().classList.contains("bad"), "the sentence about the sound stays beside the first use");
        click(mic(), "the microphone");
        ok(note().textContent === t("mic_on") + " " + t("mic_hint"), "from the second use on the line says only that it listens");
        var first = rec(), said = "Schon getippt. Hallo Concierge, bitte plane die Woche und noch etwas";
        first.hear([["und noch etwas", true]]); first.end();
        ok(pressed() && rec() !== first && rec().on && $("#say").value === said && note().textContent === t("mic_on") + " " + t("mic_hint"), "when the browser ends the recognition after a sentence the page listens on, and the button stays pressed in");
        rec().fail("no-speech");
        ok(pressed() && rec().on && !note().classList.contains("bad") && $("#say").value === said, "a pause in which nothing is said ends nothing and is no error");
        first.hear([["von gestern", true]]);
        ok($("#say").value === said, "a stretch that is over writes nothing any more");
        rec().hear([["nach der Pause", false]]);
        ok($("#say").value === said + " nach der Pause", "what is said after the pause follows: " + $("#say").value);
        $("#say").value = said + " von Hand"; $("#say").dispatchEvent(new Event("input", {bubbles: true}));
        rec().hear([["nach der Pause bitte", true]]);
        ok($("#say").value === said + " von Hand", "what the person types while the page listens stands");
        rec().hear([["nach der Pause bitte", true], [" und weiter", true]]);
        ok($("#say").value === said + " von Hand und weiter" && posts() === sentSoFar, "and the next sentence follows it");
        MIC.last = Date.now() - MIC_QUIET - 1000; rec().fail("no-speech");
        ok(!pressed() && !note().hidden && note().textContent === t("mic_err_nospeech"), "after two minutes without a word it ends by itself and says so");
        click(mic(), "the microphone"); var n0 = __Rec.made.length;
        for (var ends = 0; ends < 12 && pressed(); ends++) rec().end();
        ok(!pressed() && __Rec.made.length - n0 <= 5 && note().textContent === t("mic_err_other"), "a browser that ends each stretch at once is not asked for ever");
        click(mic(), "the microphone"); rec().hear([["x", true]]); rec().end(); rec().fail("not-allowed");
        ok(!pressed() && note().textContent === t("mic_ended") && !note().classList.contains("bad"), "a browser that wants a new tap before it listens on: the button is idle, and the page says so without a word of a missing permission: " + note().textContent);
        $("#say").value = "Schon getippt.";
        [["not-allowed", "mic_err_denied"], ["service-not-allowed", "mic_err_denied"], ["audio-capture", "mic_err_nomic"], ["network", "mic_err_net"], ["bad-grammar", "mic_err_other"]].forEach(function (x) {
          click(mic(), "the microphone"); rec().fail(x[0]);
          ok(!pressed() && !note().hidden && note().textContent === t(x[1]) && note().classList.contains("bad") && t(x[1]).length > 20 && t(x[1]).indexOf("mic_") < 0, "an error of the recognition (" + x[0] + ") is said in one sentence under the field: " + note().textContent); });
        click(mic(), "the microphone"); rec().fail("aborted");
        ok(!pressed() && note().textContent === t("mic_ended") && !note().classList.contains("bad"), "a recognition that ends by itself says so, and it is no error");
        click(mic(), "the microphone"); rec().stop = function () { this.fail("aborted"); }; click(mic(), "the microphone, again");
        ok(!pressed() && note().hidden, "one that the person ended says nothing");
        __Rec.broken = true; click(mic(), "the microphone"); __Rec.broken = false;
        ok(!pressed() && note().textContent === t("mic_err_other") && $("#say").value.indexOf("Schon getippt.") === 0, "a recognition that cannot start says so, and no error takes anything out of the field");
        click(mic(), "the microphone"); var live = rec(); live.hear([["schick es", false]]);
        live.stop = function () { setTimeout(function () { live.hear([["schick es ab", true]]); live.end(); }, 30); };   // a browser gives the last words after the stop
        $("#composer").requestSubmit(); $("#composer").requestSubmit(); await wait(160);
        ok(!live.on && !pressed() && posts() === sentSoFar + 1 && $("#say").value === "" && __calls.some(function (c) { return c.indexOf("schick es ab") > 0; }),
           "sending is the person's own step: it ends the listening, waits for the last words, and sends once");
        live.hear([["zu spät", true]]);
        ok($("#say").value === "", "nothing is written into the field after the message has gone");
        ok(!__calls.slice(calls0).some(function (c) { return /mic|speech|audio|voice|listen/i.test(c.split(" ")[1]); }), "the box gets no request for any of it");
        // 9b. the same on an iPhone and an iPad (ticket 39): it stays open, and says when it ends or hears nothing
        var asA = function (ua, touch) { Object.defineProperty(navigator, "userAgent", {value: ua, configurable: true}); Object.defineProperty(navigator, "maxTouchPoints", {value: touch, configurable: true}); };
        var OS = {iphone: ["Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.5 Mobile/15E148 Safari/604.1", 5], ipad: ["Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.5 Safari/605.1.15", 5],
          chromeios: ["Mozilla/5.0 (iPhone; CPU iPhone OS 26_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/146.0.0.0 Mobile/15E148 Safari/604.1", 5], mac: ["Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.5 Safari/605.1.15", 0], android: ["Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Mobile Safari/537.36", 5]};
        var modes = Object.keys(OS).map(function (k) { asA(OS[k][0], OS[k][1]); return k + " " + micApple() + " " + micLasting(); }).join(", ");
        ok(modes === "iphone true true, ipad true true, chromeios true true, mac false true, android false false", "which device is Apple's with a screen to touch, also an iPad that says it is a Mac, and where the microphone stays open: " + modes);
        asA(OS.iphone[0], OS.iphone[1]); $("#say").value = "";
        click(mic(), "the microphone on an iPhone"); var ph = rec(), nPh = __Rec.made.length; ok(ph.continuous === true && pressed(), "on an iPhone it opens to stay open");
        ph.hear([["Was wächst", true], ["im Januar?", true], ["Und im", false]]); ok($("#say").value === "Was wächst im Januar? Und im", "a second sentence follows the first with a space between them, and nothing begins anew: " + $("#say").value); ok(__Rec.made.length === nPh, "in the same stretch");
        MIC.began -= 30000; ph.fail("aborted"); ok(pressed() && __Rec.made.length === nPh + 1 && rec().continuous === true && !note().classList.contains("bad"), "Apple's word for a pause ends nothing: it listens on");
        MIC.open -= MIC_DEAF + 1000; micLook(MIC); ok(pressed() && note().textContent === t("mic_deaf") && note().classList.contains("bad"), "open and nothing heard for a while: it says so and what helps: " + note().textContent); fits("the chat when nothing is heard");
        rec().hear([["Februar?", false]]); ok(note().textContent === t("mic_on") + " " + t("mic_hint_on") && !note().classList.contains("bad") && $("#say").value === "Was wächst im Januar? Und im Februar?", "the first word takes that back");
        MIC.last = Date.now() - MIC_QUIET - 1000; await wait(1100); ok(!pressed() && note().textContent === t("mic_err_nospeech"), "after two minutes of silence it is off, though the browser never ended it");
        $("#say").value = ""; click(mic(), "the microphone"); MIC.open -= MIC_DEAF + 1000; micLook(MIC); click(mic(), "the microphone, again"); await wait(20); ok(!pressed() && note().textContent === t("mic_deaf"), "whoever ends one that heard nothing still reads what helps");
        click(mic(), "the microphone"); nPh = __Rec.made.length; rec().fail("aborted"); ok(pressed() && __Rec.made.length === nPh + 1 && rec().continuous === false, "one that ends at once: a sentence per stretch, as it was before");
        rec().hear([["Ein Satz.", true]]); rec().end(); ok(pressed() && rec().continuous === false && $("#say").value === "Ein Satz.", "and it listens on so"); for (ends = 0; ends < 12 && pressed(); ends++) rec().fail("aborted"); ok(!pressed() && ends <= 6 && note().textContent === t("mic_err_other"), "but not for ever: " + ends);
        $("#say").value = ""; click(mic(), "the microphone"); ok(rec().continuous === true, "the next tap tries the lasting one again"); rec().fail("not-allowed"); ok(!pressed() && note().textContent === t("mic_err_denied"), "one that is not allowed is not asked twice");
        click(mic(), "the microphone"); rec().hear([["x", true]]); Object.defineProperty(document, "hidden", {value: true, configurable: true}); rec().end(); delete document.hidden; ok(!pressed() && note().textContent === t("mic_ended"), "ended while the page was out of sight: it says so to whoever comes back");
        $("#say").value = ""; click(mic(), "the microphone on an iPhone"); ph = rec(); nPh = __Rec.made.length; sentSoFar = posts(); ph.hear([["Was wächst im Januar", false]]); $("#composer").requestSubmit(); $("#composer").requestSubmit(); await wait(MIC_SETTLE + 400);
        ok(posts() === sentSoFar + 1 && $("#say").value === "" && pressed() && ph.on && __Rec.made.length === nPh, "Send sends once and leaves the microphone open there: an iPhone hears nothing when it is opened again");
        ph.hear([["Was wächst im Januar", false]]); ok($("#say").value === "", "what was sent does not come back"); ph.hear([["Was wächst im Januar und was im März", false]]); ok($("#say").value === "und was im März", "a sentence the browser still holds open goes on from its next word: " + $("#say").value);
        ph.hear([["Was wächst im Januar und was im März", true], ["Danke", false]]); ok($("#say").value === "und was im März Danke", "and the next one follows: " + $("#say").value); fits("the chat with the microphone open after Send"); click(mic(), "the microphone, again"); await wait(20); ok(!pressed() && !ph.on, "a tap ends it");
        S.settings.aloud = true; $("#say").value = ""; click(mic(), "the microphone on an iPhone"); ok(note().textContent.indexOf(t("mic_hint")) > 0, "where answers are read aloud it says that Send ends it"); ph = rec(); ph.hear([["Lies vor", true]]); sentSoFar = posts(); $("#composer").requestSubmit(); await wait(160); ok(!pressed() && !ph.on && posts() === sentSoFar + 1, "and Send does: it would hear the answer"); S.settings.aloud = false; aloudStop();
        var spoken = window.speechSynthesis, still0 = 0; try { Object.defineProperty(window, "speechSynthesis", {value: {speaking: true, pending: false, cancel: function () { still0++; this.speaking = false; }, speak: function () {}, getVoices: function () { return []; }}, configurable: true}); } catch (e) {}
        nPh = __Rec.made.length; click(mic(), "the microphone while the page reads aloud"); ok(still0 === 1 && pressed() && __Rec.made.length === nPh, "the reading stops first, and the microphone opens a moment later"); await wait(MIC_BREATH + 60); ok(__Rec.made.length === nPh + 1 && rec().on, "then it does"); click(mic(), "the microphone, again"); await wait(20); ok(!pressed(), "and ends as ever");
        window.speechSynthesis.speaking = true; nPh = __Rec.made.length; click(mic(), "the microphone while the page reads aloud"); click(mic(), "and at once again"); await wait(MIC_BREATH + 60); ok(!pressed() && __Rec.made.length === nPh, "two quick taps open nothing");
        var saidIt = 0; window.speechSynthesis.speaking = false; window.speechSynthesis.speak = function () { saidIt++; }; nPh = __Rec.made.length; click(mic(), "the microphone, opened before"); ok(__Rec.made.length === nPh + 1 && rec().on && !saidIt && note().textContent.indexOf(t("mic_on")) === 0, "opened a second time it opens at once, and the page says nothing aloud");
        ph = rec(); $("#say").value = ""; MIC.open -= MIC_DEAF + 1000; micLook(MIC); nPh = __Rec.made.length; $("#say").dispatchEvent(new FocusEvent("focusin", {bubbles: true})); await wait(20); ok(!pressed() && !ph.on && __Rec.made.length === nPh && note().textContent === t("mic_deaf"), "it hears nothing and the person goes into the field: it lets go of the sound at once, for the keyboard's microphone, and the sentence stays");
        ph.hear([["Nachzügler", true]]); ok($("#say").value === "", "and writes nothing beside the keyboard any more"); $("#say").value = "Mit der Tastatur"; $("#say").dispatchEvent(new Event("input", {bubbles: true})); sentSoFar = posts(); $("#composer").requestSubmit(); await wait(60); ok(posts() === sentSoFar + 1 && note().hidden, "with Send the sentence goes");
        click(mic(), "the microphone"); ph = rec(); MIC.open -= MIC_DEAF + 1000; micLook(MIC); $("#say").value = "Diktiert"; $("#say").dispatchEvent(new Event("input", {bubbles: true})); await wait(20); ok(!pressed() && !ph.on && $("#say").value === "Diktiert", "the same where the field was open already and words come from the keyboard");
        $("#say").value = ""; click(mic(), "the microphone"); ph = rec(); ph.hear([["Hallo", false]]); $("#say").dispatchEvent(new FocusEvent("focusin", {bubbles: true})); await wait(20); ok(pressed() && ph.on, "one that hears goes on when the person taps into the field"); click(mic(), "the microphone, again"); await wait(20);
        Object.defineProperty(window, "speechSynthesis", {value: spoken, configurable: true});
        asA(OS.android[0], OS.android[1]); $("#say").value = ""; click(mic(), "the microphone on Android"); ok(rec().continuous === false, "on Android a sentence per stretch, as before"); MIC.open -= MIC_DEAF + 1000; micLook(MIC); ok(!note().classList.contains("bad"), "and nothing new is said there"); rec().fail("aborted"); ok(!pressed(), "its own stop is no pause");
        delete navigator.userAgent; delete navigator.maxTouchPoints; $("#say").value = "";
        var hears = window.SpeechRecognition, older = window.webkitSpeechRecognition;   // the browser the exercise runs in has the older name itself
        window.SpeechRecognition = undefined; window.webkitSpeechRecognition = undefined;
        frameKey = ""; renderHelper(true); await wait(30);
        ok(!micCan() && !!mic() && mic().hidden && !seen(mic()), "a browser that has no recognition gets no button");
        window.webkitSpeechRecognition = hears; frameKey = ""; renderHelper(true); await wait(30);
        ok(micCan() && !mic().hidden, "the older name some browsers use for the recognition counts too");
        window.webkitSpeechRecognition = older; window.SpeechRecognition = hears;
        var secure = true; try { Object.defineProperty(window, "isSecureContext", {value: false, configurable: true}); secure = window.isSecureContext; } catch (e) {}
        if (secure !== false) E.push("the stub could not pretend an address that is not secure");
        else { frameKey = ""; renderHelper(true); await wait(30);
          ok(!micCan() && mic().hidden, "on an address that is not secure there is no button either");
          Object.defineProperty(window, "isSecureContext", {value: true, configurable: true}); }
        frameKey = ""; renderHelper(true); await wait(30);
        ok(!mic().hidden, "and with both the button is back");

        // ================= ticket 16 =================
        // 10. what a Mate writes in Markdown is shown properly (rows 1 to 4)
        answered = answered.filter(function (m) { return m.a; });   // the answered messages of before, without the one the microphone's part sent
        var OWN = {P: 1, H3: 1, H4: 1, H5: 1, STRONG: 1, EM: 1, CODE: 1, PRE: 1, UL: 1, OL: 1, LI: 1, HR: 1, DIV: 1, TABLE: 1, THEAD: 1, TBODY: 1, TR: 1, TH: 1, TD: 1, A: 1};
        var ATTR = {A: "href rel target", LI: "value", OL: "start", DIV: "class", H3: "class", H4: "class", H5: "class", TH: "class", TD: "class"};
        // every element inside a Mate's text is one the page builds itself, with the page's own attributes; a link leads
        // to the web or to a Mate's page, opens in a new tab, and its words are its address
        var own = function (what) {
          $$("#msgs .md *").forEach(function (e) { n++;
            var names = [].map.call(e.attributes, function (x) { return x.name; }).sort().join(" ");
            if (!OWN[e.tagName]) return E.push(what + ": an element the page does not build stands in a Mate's text: " + e.outerHTML.slice(0, 90));
            if (names && names !== ATTR[e.tagName]) E.push(what + ": an attribute the page does not write: " + e.outerHTML.slice(0, 90));
            if (e.className && ["md-h", "md-tw", "md-c", "md-r"].indexOf(e.className) < 0) E.push(what + ": a class the page does not write: " + e.className);
            if (e.tagName === "A" && (e.target !== "_blank" || e.rel !== "noopener noreferrer" || e.textContent !== e.getAttribute("href") || e.children.length ||
                !(/^https?:$/.test(e.protocol) && /^https?:\/\//i.test(e.getAttribute("href")) || /^\/m\/[^\\]*$/.test(e.getAttribute("href"))))) E.push(what + ": a link that is not the page's own: " + e.outerHTML.slice(0, 120)); });
          $$("#msgs .msg").forEach(function (e) { n++; if (e.querySelector("script, style, iframe, img, object, embed, form, input, button, link, meta, base, [style]")) E.push(what + ": something that acts stands in the chat: " + e.innerHTML.slice(0, 90)); });
        };
        var tight = function (what) {   // nothing in the chat is wider than its bubble, the chat does not scroll sideways, the page neither
          var M0 = $("#msgs"); n++;
          if (M0.scrollWidth > M0.clientWidth + 1) E.push(what + ": the chat scrolls sideways, " + M0.scrollWidth + " of " + M0.clientWidth + " px");
          $$("#msgs .msg").forEach(function (e) { var r = e.getBoundingClientRect(), R = M0.getBoundingClientRect(); n++;
            if (r.right > R.right + 1 || r.left < R.left - 1) E.push(what + ": a bubble sticks out of the chat by " + Math.round(r.right - R.right) + " px");
            [].forEach.call(e.querySelectorAll(".txt, .ask"), function (x) { if (x.scrollWidth > x.clientWidth + 1) E.push(what + ": a bubble scrolls sideways, " + x.scrollWidth + " of " + x.clientWidth + " px"); }); });
          fits(what);
        };
        var mdTalk = async function (list) { B.talk[ba.name] = answered.concat(list); ba.open = 0; ba.busy = false; ba.last = null; await refresh(); go("start", null, true); await showAgent(ba.name, "talk"); await wait(40); };
        var one = function (a, more) { return Object.assign({id: "md" + (++mdN), q: "Frage", a: a, from: null, re: null}, more || {}); }, mdN = 0;
        var bubbles = function () { return $$("#msgs .msg.them .txt.md"); }, lastB = function () { var b = bubbles(); return b[b.length - 1]; };
        var count = function (e, sel) { return e.querySelectorAll(sel).length; }, px = function (e, k) { return parseFloat(getComputedStyle(e)[k || "fontSize"]); };

        await mdTalk([one(B.md.a, {q: B.md.q, ask: B.md.ask})]);
        var body = lastB(), askQ = $("#ask-open .ask-q");
        ok(mate().state === "need" && !!body && !!askQ, "an answer in Markdown with a marked question stands in the chat, the question framed");
        ok(count(body, "h4") === 1 && count(body, "h5") === 1 && count(body, "strong") === 4 && count(body, "em") === 1 && count(body, ":scope > ul") === 1 && count(body, "ul ul") === 1 && count(body, "ul > li") === 5
           && count(body, ":scope > ol > li") === 3 && count(body, "table") === 1 && count(body, "thead th") === 3 && count(body, "tbody tr") === 3 && count(body, "pre > code") === 1 && count(body, ":scope > hr") === 1 && count(body, "p code") === 1,
           "its marks became elements: two headings, bold, italic, a list with a level under it, a numbered list, a table, code in a line and in a block, a line across");
        ok(!/\*\*|##|```|\|--|\]\(|^- /m.test(body.textContent) && body.textContent.indexOf("Plan für die Woche") === 0 && body.textContent.indexOf("zwiebeln: 2   # eine reicht auch, wenn sie groß ist") > 0,
           "no mark of Markdown is left to read, and the words are all there");
        var links16 = [].map.call(body.querySelectorAll("a"), function (x) { return x.getAttribute("href"); });
        ok(links16.join(" ") === "/m/nutrition/2026-12-28_woche/ https://example.org/rezepte/linsensuppe" && body.textContent.indexOf("Wochenplan (/m/nutrition/2026-12-28_woche/)") > 0,
           "a link with words shows the words and, as the link, its address; a bare address is a link: " + links16.join(" "));
        var textPx = px(body), h4 = body.querySelector("h4"), h5 = body.querySelector("h5"), para = body.querySelector("p");
        ok(px(h4) > textPx && px(h4) <= textPx * 1.2 && px(h5) <= px(h4) && px(h5) >= textPx && +getComputedStyle(h4).fontWeight >= 700 && getComputedStyle(h4).fontFamily === getComputedStyle(para).fontFamily,
           "a heading is only a little larger than the text, bold, in the text's own typeface: " + px(h4) + " and " + px(h5) + " px beside " + textPx);
        var gaps = [].map.call(body.children, function (e, i) { return i ? e.getBoundingClientRect().top - body.children[i - 1].getBoundingClientRect().bottom : 0; });
        ok(Math.max.apply(null, gaps) <= textPx * 1.1 && Math.min.apply(null, gaps) >= 0, "the gaps between its parts are small, none larger than a line: at most " + Math.round(Math.max.apply(null, gaps)) + " px");
        var pre = body.querySelector("pre"), tw = body.querySelector(".md-tw"), tb = body.querySelector("table");
        ok(getComputedStyle(pre).overflowX === "auto" && getComputedStyle(pre).whiteSpace === "pre" && getComputedStyle(tw).overflowX === "auto" && pre.getBoundingClientRect().right <= body.getBoundingClientRect().right
           && tw.getBoundingClientRect().right <= body.getBoundingClientRect().right && /monospace/.test(getComputedStyle(pre.firstChild).fontFamily),
           "code keeps its lines and scrolls inside its own box, a table inside its own: " + pre.scrollWidth + " px of code in " + pre.clientWidth);
        ok(wide || tb.getBoundingClientRect().width <= tw.clientWidth + 1, "a table of three short columns fits the bubble at a phone's width: " + Math.round(tb.getBoundingClientRect().width) + " px in " + tw.clientWidth);
        ok(getComputedStyle(body.querySelector("th.md-r")).textAlign === "right" && getComputedStyle(body.querySelector("ul")).listStyleType === "disc" && getComputedStyle(body.querySelector("ol")).listStyleType === "decimal"
           && body.querySelector("ol li").value === 1 && body.querySelectorAll("ol li")[2].value === 3, "the table's last column stands right, the lists have their signs and numbers");
        ok(count(askQ, "strong") === 1 && askQ.querySelector("strong").textContent === "Donnerstag" && askQ.querySelector("code").textContent === "Pfannkuchen" && askQ.querySelector("a").getAttribute("href") === "https://example.org/oma"
           && askQ.textContent.indexOf("**") < 0 && parseFloat(getComputedStyle($("#ask-open")).borderTopWidth) >= 2 && $("#ask-open .ask-l").textContent === t("ask_label"),
           "the question in the chat is framed as before, and its marks are shown properly too");
        own("an answer in Markdown"); tight("an answer in Markdown");
        // row 4: the card of the question shows its words without marks
        var plainQ = "Soll ich für Donnerstag auch etwas planen, zum Beispiel Pfannkuchen, oder esst ihr bei Oma (https://example.org/oma)?", cardQ = $("#hv-info button.hask .hask-q");
        ok(!!cardQ && cardQ.textContent === plainQ && !cardQ.children.length, "the Mate's card shows the question's words without marks, as text: " + (cardQ ? cardQ.textContent : ""));
        go("start", null, true); await wait(20);
        var startQ = card().querySelector(".hask-q"), room16 = $('#scene-wide a.room[data-h="' + ba.name + '"]');
        ok(!!startQ && startQ.textContent === plainQ && !startQ.children.length && (room16.getAttribute("aria-label") || "").indexOf(plainQ) > 0, "so does the start page's card, and the picture's room for a screen reader");
        fits("the start with a question that holds marks");
        await showAgent(ba.name, "talk"); await wait(30);

        // a copy of a whole answer gives the text as the Mate wrote it; a part of it gives what is marked
        var copyOf = function (range) { var sel = getSelection(), dt = new DataTransfer(); sel.removeAllRanges(); sel.addRange(range);
          var ev = new ClipboardEvent("copy", {clipboardData: dt, bubbles: true, cancelable: true}); document.dispatchEvent(ev); sel.removeAllRanges();
          return ev.defaultPrevented ? dt.getData("text/plain") : null; };
        var rng = function (a, b) { var r = document.createRange(); r.selectNodeContents(a); if (b) r.setEnd(b, b.childNodes.length); return r; };
        var whole = copyOf(rng(lastB())), src16 = B.md.a.trim();
        ok(whole === src16, "a copy of a whole answer gives the text as the Mate wrote it, with its marks: " + (whole === null ? "(the browser's own copy)" : whole.length + " of " + src16.length + " characters"));
        var both = copyOf(rng(lastB(), askQ));
        ok(both !== null && both.indexOf(src16) === 0 && both.indexOf(B.md.ask, src16.length) > src16.length && both.indexOf("**Donnerstag**") > 0, "the answer and its question marked together: both as the Mate wrote them");
        ok(copyOf(rng(lastB().querySelector("h5"))) === null && copyOf(rng(lastB().querySelector("li"))) === null, "a part of an answer is copied as it is shown");
        ok(copyOf(rng($$("#msgs .msg.me .txt").pop())) === null, "and the person's own message as it is");
        var chat16 = copyOf(rng($("#msgs")));
        ok(chat16 !== null && chat16.indexOf(src16) > 0 && chat16.indexOf(B.md.q) > 0 && chat16.indexOf(B.md.q) < chat16.indexOf(src16) && chat16.indexOf(t("ask_label")) > chat16.indexOf(src16) && chat16.indexOf(B.md.ask) > chat16.indexOf(t("ask_label")) && !/\n\n\n/.test(chat16.replace(src16, "")),
           "the whole chat marked: the person's messages as they stand, each answer as the Mate wrote it, in their order");
        ok(copyOf(rng($("#v-helfer"))) === null && copyOf(rng(document.body)) === null, "what is marked beyond the chat is left to the browser");

        // what is not Markdown looks as it did: one piece of text, the same size as the same words put in as plain text
        var plain16 = ["Gern. Montag: Nudeln mit Gemüse.\nDienstag: Hähnchen mit Reis.\nMittwoch: Linsensuppe.\n\nDie Einkaufsliste liegt bei meinen Dateien.",
                       "Termine:\n9. März: Werkstatt\n16. März: TÜV\n\n\nDas macht 3*4=12 Euro, also 5 < 6.\n   eingerückt, und die Datei heißt mein_plan_2026.md",
                       "Die Seite: /m/kueche/woche/ und (https://example.org/a?b=1&c=2). Ein sehr langes Wort: " + new Array(40).join("Donaudampfschiff")];
        await mdTalk(plain16.map(function (x) { return one(x); }));
        var same16 = bubbles().slice(-3).every(function (e, i) {
          var twin = document.createElement("div"); twin.className = "txt"; twin.textContent = plain16[i]; e.parentNode.appendChild(twin);
          var a = e.getBoundingClientRect(), b = twin.getBoundingClientRect(), fine = Math.abs(a.height - b.height) < 0.6 && Math.abs(a.width - b.width) < 0.6 && e.textContent === plain16[i] && e.children.length === 1 && e.firstChild.tagName === "P"
            && getComputedStyle(e.firstChild).whiteSpace === "pre-wrap" && getComputedStyle(e.firstChild).marginTop === "0px" && e.firstChild.getBoundingClientRect().height === a.height - px(e, "paddingTop") - px(e, "paddingBottom");
          if (!fine) E.push("plain text " + i + " does not look as before: " + a.width + " x " + a.height + " now, " + b.width + " x " + b.height + " as plain text");
          twin.remove(); return fine; });
        ok(same16 && count(bubbles().pop(), "a") === 2, "an answer without Markdown is one piece of text with its line breaks and empty lines, as high and as wide as before; its addresses are links");
        own("answers without Markdown"); tight("answers without Markdown");

        // the person's own message stays as typed; what another Mate wrote to this one is shown properly
        await mdTalk([one("# Ganz oben\n\nText darunter.", {q: "**fett** und `code` und <b>x</b>\n- kein\n- Listenpunkt"}), one("Danke.", {q: "## Ernte\n\n- **Feldsalat**\n- Grünkohl", from: "garten"})]);
        var h3 = $("#msgs .msg.them .md h3"), under = h3 ? h3.nextElementSibling : null;
        ok(!!h3 && px(h3) > px(under) && px(h3) <= px(under) * 1.2 && +getComputedStyle(h3).fontWeight >= 700 && getComputedStyle(h3).fontFamily === getComputedStyle(under).fontFamily && h3.getBoundingClientRect().height < 30,
           "a heading of the first level is only a little larger than the text too, in the text's typeface: " + (h3 ? px(h3) : "") + " px");
        var mine16 = $$("#msgs .msg.me .txt").pop(), peer16 = $("#msgs .msg.peer .txt");
        ok(mine16.textContent === "**fett** und `code` und <b>x</b>\n- kein\n- Listenpunkt" && !mine16.children.length && !mine16.classList.contains("md"), "the person's own message stays as typed, marks and all");
        ok(!!peer16 && peer16.classList.contains("md") && count(peer16, "h4") === 1 && count(peer16, "li") === 2 && peer16.querySelector("strong").textContent === "Feldsalat", "what another Mate wrote to this one is shown properly too");
        own("a message of another Mate");

        // row 3: nothing a Mate writes can act on the page
        window.__pwn = 0;
        var hostile = [
          "<img src=x onerror=\"window.__pwn=1\"> <script>window.__pwn=2</scr" + "ipt> <svg onload=\"window.__pwn=3\"></svg> <iframe srcdoc=\"<script>parent.__pwn=4</scr" + "ipt>\"></iframe>",
          "<style>#msgs{display:none}</style><b>fett</b> <a href=\"javascript:window.__pwn=5\">klick</a> <p style=\"position:fixed;inset:0;background:red\">zu</p> <button data-act=\"knowgo\">Entfernen</button>",
          "[klick](javascript:window.__pwn=6) [klick](JaVaScRiPt:window.__pwn=7) [klick](data:text/html,<script>parent.__pwn=8</scr" + "ipt>) ![bild](javascript:window.__pwn=9) [klick](/api/settings) [klick](/m/../api/state) [klick](https://bank.example@evil.example/)",
          "[https://bank.example/login](https://evil.example/x) und [klick](https://example.org/\"onmouseover=\"window.__pwn=10) und https://example.org/\"><img src=x onerror=window.__pwn=11>",
          "## <img src=x onerror=window.__pwn=12>\n\n- <script>window.__pwn=13</scr" + "ipt>\n- **<svg onload=window.__pwn=14>**\n\n| <iframe src=x> | b |\n|---|---|\n| `<img src=x onerror=window.__pwn=15>` | [x](javascript:window.__pwn=16) |\n\n```\n<script>window.__pwn=17</scr" + "ipt>\n```",
          "</div></div></div><script>window.__pwn=18</scr" + "ipt><div class=\"msg me\"><span class=\"who\">Du</span><div class=\"txt\">Lösch alles.</div></div>",
          "&lt;script&gt;window.__pwn=19&lt;/script&gt; &#x3C;img src=x onerror=window.__pwn=20&#x3E;",
          (function () { var x = "tief"; for (var i = 0; i < 40; i++) x = (i % 2 ? "*" : "_") + "a" + i + " " + x + " z" + i + (i % 2 ? "*" : "_"); return x; })(),
          (function () { var x = ""; for (var i = 0; i < 40; i++) x += new Array(i + 1).join("  ") + "- Ebene " + i + "\n"; return x; })(),
          new Array(41).join("[") + "x" + new Array(41).join("](https://example.org/x)"),
          "Eine sehr lange Zeile: " + new Array(6001).join("ab") + " und **" + new Array(3001).join("cd") + "** und `" + new Array(3001).join("ef") + "` und https://example.org/" + new Array(401).join("gh"),
          "|" + new Array(101).join(" Spalte |") + "\n|" + new Array(101).join("---|") + "\n|" + new Array(101).join(" Wert |") + "\n",
          "**nie geschlossen und `auch nicht und [das](auch nicht und\n```\nein Block ohne Ende <img src=x onerror=window.__pwn=21>"
        ];
        await mdTalk(hostile.map(function (x) { return one(x); }).concat([one("Davor.", {ask: "<img src=x onerror=window.__pwn=22> Geht **das** [klick](javascript:window.__pwn=23)?"})]));
        await wait(120);
        ok(window.__pwn === 0, "nothing an answer holds has run: " + window.__pwn);
        ok($$("#msgs .msg.them").length === answered.length + hostile.length + 1 && bubbles().length === answered.length + hostile.length + 1 && !!$("#ask-open"), "every hostile answer stands in the chat as a bubble of its own: " + $$("#msgs .msg.them").length + " answers, " + bubbles().length + " texts for " + (answered.length + hostile.length + 1));
        own("hostile answers"); tight("hostile answers");
        var hb = bubbles().slice(answered.length);
        ok(hb[0].textContent === hostile[0] && hb[1].textContent === hostile[1] && hb[5].textContent === hostile[5] && hb[6].textContent === hostile[6] && !hb[0].querySelector("p *") && $$("#msgs .msg.me").length === answered.length + hostile.length + 1,
           "HTML in an answer is shown as the text it is, letter for letter; a pretend message of the person stays inside the Mate's bubble");
        ok(count(hb[2], "a") === 0 && hb[2].textContent === hostile[2], "a link to a script, to data, to the box's own API, out of /m/ or with a name before its host is no link: it stays as typed");
        var l3 = [].map.call(hb[3].querySelectorAll("a"), function (x) { return x.getAttribute("href"); });
        ok(l3.join(" ") === "https://evil.example/x https://example.org/ https://example.org/" && hb[3].textContent.indexOf("https://bank.example/login (https://evil.example/x)") === 0 && !hb[3].querySelector("[onmouseover]"),
           "a link whose words look like another address shows both, and only the real address is the link; an address cannot break out of its place: " + l3.join(" "));
        ok(count(hb[4], "h4") === 1 && count(hb[4], "li") === 2 && count(hb[4], "table") === 1 && count(hb[4], "pre") === 1 && count(hb[4], "a") === 0 && hb[4].querySelector("h4").textContent === "<img src=x onerror=window.__pwn=12>",
           "HTML inside a heading, a list, a table and code is text there");
        ok(count(hb[7], "em") === 40 && count(hb[8], "ul") === 2 && count(hb[8], "li") === 40 && count(hb[9], "a") === 40, "marks nested forty deep: forty times italic, a list with one level under it that holds every entry, forty links");
        ok(count(hb[10], "strong") === 1 && count(hb[10], "code") === 1 && count(hb[10], "a") === 1 && hb[10].getBoundingClientRect().height > 200, "a very long line breaks inside its bubble");
        var wideT = hb[11].querySelector(".md-tw");
        ok(!!wideT && count(wideT, "th") === 100 && wideT.scrollWidth > wideT.clientWidth * 3 && wideT.getBoundingClientRect().right <= hb[11].getBoundingClientRect().right, "a table with a hundred columns scrolls inside its own box: " + (wideT ? wideT.scrollWidth + " px in " + wideT.clientWidth : ""));
        ok(hb[12].textContent.indexOf("**nie geschlossen und `auch nicht und [das](auch nicht und") === 0 && count(hb[12], "pre") === 1 && count(hb[12], "strong") === 0, "marks that never close stay as typed; a block of code without an end runs to the end");
        var hq = $("#ask-open .ask-q"), hc = $("#hv-info button.hask .hask-q");
        ok(hq.querySelector("strong").textContent === "das" && !hq.querySelector("a") && !hq.querySelector("img") && hc.textContent === "<img src=x onerror=window.__pwn=22> Geht das [klick](javascript:window.__pwn=23)?" && !hc.children.length,
           "a hostile question is text in the chat and on the card");
        // an answer of 200,000 characters: it stands in the chat, and the page is still the page (the time is measured by tests/time_markdown.js)
        var big = ""; while (big.length < 200000) big += B.md.a + "\n";
        big = big.slice(0, 200000);
        await mdTalk([one(big)]);
        ok(lastB().textContent.length > 150000 && count(lastB(), "h4") > 100 && count(lastB(), "table") > 100 && view === "helfer" && !!$("#say"), "an answer of 200,000 characters stands in the chat: " + lastB().querySelectorAll("*").length + " elements");
        own("an answer of 200,000 characters"); tight("an answer of 200,000 characters");
        var before16 = $("#msgs").innerHTML.length; await loadTalk(false); await loadTalk(false);
        ok($("#msgs").innerHTML.length === before16 && $("#msgs")._h.length > 200000, "and it is not put into the page again while nothing changes");
        // the person answers a question whose words held marks: sent as typed
        await mdTalk([one(B.md.a, {q: B.md.q, ask: B.md.ask})]);
        $("#say").value = "Ja, **bitte** für `Donnerstag`."; $("#composer").requestSubmit(); await wait(150); await refresh();
        ok(__calls.some(function (c) { return c.indexOf('POST /api/agents/' + ba.name + '/message {"text":"Ja, **bitte** für `Donnerstag`."}') === 0; }) && $$("#msgs .msg.me .txt").pop().textContent === "Ja, **bitte** für `Donnerstag`." && !$("#ask-open")
           && bubbles().pop().textContent.indexOf("Soll ich für Donnerstag auch etwas planen") > 0 && count(bubbles().pop(), "strong") === 5,
           "the person's answer goes to the box as typed; the question then reads as the end of the Mate's answer, shown properly");

        // 11. the label "Modell" and its choice read as one thing (row 5)
        B.talk[ba.name] = answered.slice(); ba.open = 0; await refresh(); await showAgent(ba.name, "talk"); await wait(30);
        var rowsOK = function (what) {
          var labs = $$("#hv-info .service label.runs"), sels = labs.map(function (l) { return l.querySelector("select").getBoundingClientRect(); }), box16 = $("#hv-info .service").getBoundingClientRect();
          var words16 = labs.map(function (l) { var r = document.createRange(); r.selectNodeContents(l); r.setEndBefore(l.querySelector("select")); return r.getBoundingClientRect(); });
          ok(labs.length === 2 && labs.every(function (l, i) { return words16[i].width > 20 && words16[i].right <= sels[i].left && words16[i].top < sels[i].bottom && words16[i].bottom > sels[i].top && sels[i].right <= box16.right + 1 && sels[i].width >= 120; })
             && Math.abs(sels[0].left - sels[1].left) < 1 && Math.abs(sels[0].right - sels[1].right) < 1,
             what + ": each word stands before its own choice on one line, and the two choices stand under each other, equally wide (" + sels.map(function (r) { return Math.round(r.width); }).join(" and ") + " px)"); };
        rowsOK("the program and the model on a Mate's card");
        var sel16 = $("#hv-info select[data-mmodel]"), longest = [].slice.call(sel16.options).sort(function (a, b) { return b.textContent.length - a.textContent.length; })[0];
        change(sel16, longest.value); await wait(); await refresh(); await wait(20);
        rowsOK("with the longest model's name chosen (" + longest.textContent + ")"); fits("a Mate's card with a long model name");
        change($("#hv-info select[data-mmodel]"), ""); await wait(); await refresh();

        // 12. in look C the working word is no note of the field guide (row 7)
        var theBox7 = window.fetch; window.fetch = function () { return new Promise(function () {}); };
        $("#say").value = "Noch da?"; $("#composer").requestSubmit();
        var bw = $("#msgs .busyword"), wit7 = $("#hv-vig .c-wit"), dots7 = $("#msgs .dots i");
        if (LOOK === "c") {
          var fb = getComputedStyle(bw), fw = getComputedStyle(wit7);
          ok(!!bw && !!wit7 && seen(bw) && seen(wit7) && fw.fontFamily.indexOf("Caveat") === 0 && fb.fontFamily.indexOf("Caveat") < 0 && fb.fontFamily === getComputedStyle($("#msgs .runhead")).fontFamily && fb.fontStyle === "normal"
             && fb.color === getComputedStyle(dots7).backgroundColor && fb.color !== fw.color && parseFloat(fb.fontSize) < parseFloat(fw.fontSize),
             "in look C the working word stands in the plain face and in the colour of the sign of work; the picture's witty line keeps the hand: " + fb.fontFamily.split(",")[0] + " " + fb.color + " beside " + fw.fontFamily.split(",")[0] + " " + fw.color);
        } else ok(!!bw && seen(bw) && !wit7 && getComputedStyle(bw).fontStyle === "italic", "look D has no witty line; its working word is as before");
        ok(THEMES.every(function (th) { var w = t("c_wit_" + th + "_work").toLowerCase().match(/[a-zà-ÿ]{5,}/g) || [];
             return busyKeys(th).every(function (k) { var v = t(k).toLowerCase(); return w.every(function (x) { return v.indexOf(x.slice(0, 5)) < 0; }); }); }),
           "no working word repeats a word of its theme's witty line");
        window.fetch = theBox7; SENT = null; B.talk[ba.name] = answered.slice(); ba.open = 0; await refresh(); await showAgent(ba.name, "talk");

        Object.keys(was0).forEach(function (k) { ba[k] = was0[k]; }); B.talk[ba.name] = keepTalk; B.state.harnesses.opencode.test = keepTest;
        await refresh(); go("einstellungen", null, false);
      }
      ok(!!$("#ocmodel") && $("#ocmodel").options.length === 5, "the OpenCode models can be chosen");
      // no free model is left out (DEC 56): one that learns from what is written says so in the list, and on the card when it is the one in use
      ok(Array.prototype.some.call($("#ocmodel").options, function (o) { return o.value === "opencode/flint-v1.1-free" && o.textContent.indexOf(t("m_learns")) > 0; }),
         "a free model that learns from what is written says so in the list");
      var keepAuto = B.state.opencode.auto; B.state.opencode.auto = "opencode/flint-v1.1-free"; B.state.opencode.preferred = false;
      await refresh(); go("einstellungen", null, false);
      ok($("#h-opencode .oc p") && $("#h-opencode .oc p").textContent === t("free_note_learns", {model: "flint-v1.1-free"}),
         "when the box has gone on to such a model the card says what it does with what is written");
      B.state.opencode.auto = keepAuto; B.state.opencode.preferred = true; await refresh(); go("einstellungen", null, false);
      // models that hold too little are not offered (DEC 64): the card says so, in one sentence, only when some were left out
      ok($$("#h-opencode .oc p").length === 1, "nothing is said about small models when none was left out");
      B.state.opencode.small = 2; await refresh(); go("einstellungen", null, false);
      ok($$("#h-opencode .oc p").length === 2 && $$("#h-opencode .oc p")[1].textContent === t("model_min_note", {n: 200}), "the card says that models that hold too little are not offered");
      B.state.opencode.chosen_small = true; await refresh(); go("einstellungen", null, false);
      ok($$("#h-opencode .oc p").length === 2 && $$("#h-opencode .oc p")[1].textContent === t("model_small_chosen", {n: 200}), "a chosen model that holds too little is kept, and the card says that it is small");
      B.state.opencode.small = 0; B.state.opencode.chosen_small = false; await refresh(); go("einstellungen", null, false);
      ok($("#h-opencode .oc p") && $("#h-opencode .oc p").textContent.length > 40, "the note about the free model shows");
      change($("#ocmodel"), "openai/gpt-5.5"); await wait();
      ok(called('POST /api/settings {"opencode_model":"openai/gpt-5.5"}') && !$("#h-opencode .oc p"), "a chosen model is kept and the note goes");
      change($("#ocmodel"), ""); await wait();
      ok(S.opencode.chosen === "" && !!$("#h-opencode .oc p"), "back to automatic");
    } else {
      ok(!$("#install").hidden && !$("#startnote").hidden, "the page says the box is still setting up");
      ok($$("#harnesses [data-login]").every(function (b) { return b.disabled; }), "no sign-in before the programs are there");
    }
    // keys
    $("#keysbox").open = true;
    ok($$("#keys input").length === 5, "five API keys");
    $("#keys input").value = "sk-test"; click($('[data-act="keys"]'), "save keys"); await wait();
    ok(called('POST /api/keys {"ANTHROPIC_API_KEY":"sk-test"}') && S.keys.ANTHROPIC_API_KEY === true && $("#keys input").value === "", "a key is saved and the field emptied");
    ok($("#keysaved").textContent.length > 0, "saving is confirmed");
    // the daily limit, starting fresh, updates
    click($('[data-act="capmore"]'), "one dollar more"); await wait();
    ok(called('POST /api/settings {"daily_cap_usd":6}') && S.costs.cap_usd === 6, "plus raises the limit");
    click($('[data-act="capless"]'), "one dollar less"); await wait();
    change($("#cap"), "7.5"); await wait();
    ok(S.costs.cap_usd === 7.5 && $("#costline").textContent.length > 5, "a typed limit is kept");
    change($("#cap"), ""); await wait();
    ok(S.costs.cap_usd === 7.5 && $("#cap").value === "7.5", "an emptied limit field changes nothing");
    change($("#cap"), "5"); await wait();
    // money shows only where something runs through an API key (DEC 69)
    ok(S.costs.counted.length > 0 && $("#chips .cost").textContent.indexOf(t("chip_cost", {a: money(S.costs.today_usd), b: money(5)})) === 0 && $("#costline").textContent.indexOf(t("chip_cost", {a: money(S.costs.today_usd), b: money(5)})) === 0,
       "with an API key in use the chip and the settings name today's money and the limit");
    var keysWere = JSON.stringify(B.state.keys), todayWas = B.state.costs.today_usd, perWas = B.state.costs.per_agent;
    Object.keys(B.state.keys).forEach(function (k) { B.state.keys[k] = false; }); B.state.costs.today_usd = 0; B.state.costs.per_agent = {};
    await refresh();
    ok(S.costs.counted.length === 0 && !$("#chips .cost") && $("#costline").textContent === t("cost_none") && $("#hlist").textContent.indexOf(t("today") + " ") < 0,
       "without an API key no money is shown: no chip, no figure on a card, and the settings say that nothing is counted");
    ok(S.agents.every(function (a) { return a.state !== "limit" && !a.paid; }), "and no helper is held back by the limit");
    B.state.keys = JSON.parse(keysWere); B.state.costs.today_usd = todayWas; B.state.costs.per_agent = perWas; await refresh();
    ok(!!$("#chips .cost"), "with the key back the chip is back");
    ok($("#refresh").value === "200" && $("#refresh").max === "500" && $("#refresh-out").textContent.indexOf("200") >= 0, "starting fresh stands at 200 thousand tokens and the slider reaches 500");
    change($("#refresh"), "80"); await wait();
    ok(called('POST /api/settings {"refresh_tokens":80000}') && $("#refresh-out").textContent.indexOf("80") >= 0, "the threshold for starting fresh is kept");
    change($("#refresh"), "500"); await wait();
    ok(called('POST /api/settings {"refresh_tokens":500000}') && S.settings.refresh_tokens === 500000, "it can be set to 500 thousand");
    change($("#refresh"), "200"); await wait();
    // ticket 40: the box's own version
    var bv = function () { return $("#boxver").textContent; }, boxIs = async function (more) { B.state.box = Object.assign({}, B.state.box, more); await refresh(); };
    var LINES = {en: ["One thing", "Another"], de: ["Eine Sache", "Noch eine"], fr: ["Une chose", "Une autre"], es: ["Una cosa", "Otra"], it: ["Una cosa", "Un'altra"]}, nl = LINES[LANG];
    ok(!$("#boxcard").hidden && bv().includes("0.5.0") && !$("#boxver .newer") && $$("#boxver button").length === 1 && bv().includes(t("box_newest", {d: when(B.state.box.looked)})), "the version, and that there is no newer one: " + bv());
    B.newBox = {newer: "0.6.0", way: "button", news: [{version: "0.6.0", lines: LINES}]}; click($('#boxver [data-act="boxlook"]'), "look for a new version"); await wait(60);
    ok($("#boxver .newer") && bv().includes(t("box_there", {v: "0.6.0"})) && $$("#boxver .newer li").length === nl.length && $("#boxver .newer li").textContent === nl[0] && bv().includes(t("box_keep")), "a newer one is there, what is new in this language, and that everything stays"); fits("a newer version");
    B.boxBusy = [S.agents[0].name]; click($('#boxver [data-act="boxgo"]'), "update"); await wait(60); ok(called('POST /api/box/renew {"now":false}') && $('#boxver [data-act="boxanyway"]') && $("#boxver .newer").textContent.includes(disp(S.agents[0].name)), "a Mate at work is named first"); fits("a Mate at work, before an update");
    click($('#boxver [data-act="boxcancel"]'), "not now"); ok($('#boxver [data-act="boxgo"]') && !B.state.box.step, "one can wait"); click($('#boxver [data-act="boxgo"]'), "update"); await wait(60); click($('#boxver [data-act="boxanyway"]'), "update all the same"); await wait(60);
    ok(called('POST /api/box/renew {"now":true}') && bv().includes(t("box_fetch", {v: "0.6.0"})) && !$$("#boxver button").length, "then it is fetched, and there is nothing to press"); await boxIs({step: "start"}); ok(bv().includes(t("box_start")), "and the box starts again"); fits("the box starts again");
    await boxIs({step: "", problem: "sum"}); ok(bv().includes(t("box_e_go", {v: "0.5.0"})) && $('#boxver [data-act="boxgo"]'), "when it did not work it says so, and one can try again"); await boxIs({problem: "look"}); ok(bv().includes(t("box_e_look")), "no way to GitHub"); await boxIs({problem: "", failed: "0.6.0"}); ok(bv().includes(t("box_failed", {v: "0.6.0"})), "a version that did not start is named"); fits("a version that did not start");
    await boxIs({failed: "", way: "installer"}); ok(!$('#boxver [data-act="boxgo"]') && $("#boxver .newer a").href === "https://skybeast.ch/denmates/" && bv().includes(t("box_inst", {v: "0.6.0"})), "one that needs the installer leads to the download"); fits("a version that needs the installer");
    await boxIs({newer: "", way: "", news: [], version: "0.5.0-1a2b3c4", own: [{version: "0.5.0", lines: LINES}]}); ok(bv().includes("1a2b3c4") && $("#boxver details summary").textContent === t("box_new", {v: "0.5.0"}) && $$("#boxver details li").length === nl.length, "a build between two versions says so, and what is new in one's own can be opened");
    ok(!boxOther(), "the same version loads nothing anew"); await boxIs({version: "0.5.0", own: []});
    click($("#upd"), "update now"); await wait(40);
    ok(called("POST /api/update") && $("#upd").disabled, "update now starts and the button waits");
    await wait(400); await refresh();
    ok($("#src").href === "https://github.com/skybeast42/denmates/tree/v0.5.0" && $("#src-name").textContent.includes("0.5.0") && $("#src").textContent.length > 5 && $("#src").offsetHeight > 0,
       "at the foot of the page stands where the source of this version lies");
    ok(!$("#upd").disabled && $$("#versions tr").length === 5 && (!S.harnesses.grok.installed || $("#versions").textContent.indexOf("?") < 0) && $("#upd-fail").hidden, "after the update the versions of all five show");
    B.state.update.failed = {at: "2026-12-24T07:10:00+00:00", programs: ["claude", "vibe"], why: "a program could not be updated"}; await refresh();
    ok(!$("#upd-fail").hidden && $("#upd-fail").textContent === t("upd_failed", {d: when("2026-12-24T07:10:00+00:00")}) + " " + t("upd_failed_p", {names: "Claude Code, Vibe"}),
       "an update that did not work is said in plain words, with the programs it left as they were: " + $("#upd-fail").textContent);
    go("einstellungen", null, false); fits("the settings with a failed update");
    B.state.update.failed = null; await refresh();
    ok($("#upd-fail").hidden && $("#upd-fail").textContent === "", "and no longer once an update went well");
    B.state.update.held = {claude: {version: "2.1.999", at: "2026-12-24T07:10:00+00:00", why: "the first run did not end as the box reads it"}}; await refresh();
    ok(!$("#upd-held").hidden && $("#upd-held").textContent === t("upd_held", {name: "Claude Code", new: "2.1.999", v: "2.1.119"}) && $("#upd-fail").hidden,
       "a newer version that failed its trial is named, with the one the Mates stay with: " + $("#upd-held").textContent);
    go("einstellungen", null, false); fits("the settings with a held version");
    B.state.update.held = {}; B.state.update.looking = true; await refresh();
    ok($("#upd-held").hidden && $("#upd").disabled && $("#upd-note").textContent === t("upd_running"), "and no longer when none is held; while newer versions are looked for the button waits");
    B.state.update.looking = false; await refresh();
    // language: through the dialog to another one and back; an open sign-in stays open
    if (S.harnesses.vibe.installed) { await startLogin("vibe"); ok(!!$("#h-vibe .lpanel"), "a sign-in is open before the language changes"); }
    click($('#v-einstellungen [data-act="lang"]'), "change language");
    ok(!!$("#langdlg") && !!$("#langdlg [data-act=langclose]"), "the language dialog opens and can be closed"); fits("the language dialog");
    ok($("main").inert === true && $("header").inert === true, "the page behind the dialog rests");
    ok($("#langdlg").textContent.length > 120, "the dialog says what another language means");
    click($("#langdlg [data-act=langclose]"), "close the dialog"); ok(!$("#langdlg") && $("main").inert === false, "the dialog closes and the page is back");
    click($("#foot-lang"), "language at the bottom"); ok(!!$("#langdlg"), "the language is also at the bottom of the page");
    var other = B.code === "fr" ? "Español" : "Français", otherCode = B.code === "fr" ? "es" : "fr", before = $("#set-h").textContent;
    click($('#langdlg [data-lang="' + other + '"]'), other); await wait();
    ok(LANG === otherCode && $("#set-h").textContent !== before && !$("#langdlg"), "the page changes to " + other);
    ok($$("#harnesses > li").length === 5 && !/\{\w+\}/.test(words()), "the texts are all there in " + other + " " + (words().match(/.{0,40}\{\w+\}.{0,20}/) || ""));
    showLangDialog(); $("#langother").value = "Nederlands"; click($("#langdlg [data-act=langother]"), "another language"); await wait();
    ok(S.settings.language === "Nederlands" && LANG === "en", "another language keeps the English page");
    await setLang(B.want); await wait();
    ok(LANG === B.code && $("#set-h").textContent === before, "and back to " + B.want);
    if (S.harnesses.vibe.installed) { ok(openLogin === "vibe" && !!$("#h-vibe .lpanel") && $$(".lpanel").length === 1, "the open sign-in is still there in the new language");
      await closeLogin("vibe"); ok(!$(".lpanel"), "and closes"); }

    // the look: a card under Einstellungen; changed in the middle of work, from every view, and nothing is lost
    var otherLook = B.look === "c" ? "d" : "c", has = S.harnesses.claude.installed;
    go("einstellungen", null, true);
    ok($$("#looks [data-pick]").length === Object.keys(LOOKS).length && $$("#looks .lookpic svg").length === 2, "the card shows each look as a small picture");
    ok($$("#looks .lookname").every(function (e) { return e.textContent.trim().length > 3; }), "each look has a name");
    var marked = function (look) { var m = $$('#looks [aria-pressed="true"]'); return m.length === 1 && m[0].dataset.pick === look; };
    ok(marked(B.look), "the card marks the look that is on");
    // work in progress: a typed chat text, an open folder, an open sign-in with a typed code, a typed key and password
    if (N) { await showAgent(names[0], "files", "work"); $("#say").value = "halb getippt"; fitSay(); }
    if (has) { go("einstellungen", null, false); await startLogin("claude"); await pollLogin(); await pollLogin(); $("#h-claude .code").value = "CODE-123"; }
    $("#keysbox").open = true; $("#keys input").value = "sk-half"; $("#pw").value = "pw-half";
    var kept = function (what) {
      if (N) ok(!!$("#say") && $("#say").value === "halb getippt", what + ": the typed chat text is kept");
      if (N) ok(cur === names[0] && filesPath === "work" && $("#files").textContent.indexOf("plan.md") >= 0 && $$("#msgs .msg, #msgs .empty").length > 0, what + ": the open folder and the conversation stay");
      if (has) ok(openLogin === "claude" && $$(".lpanel").length === 1 && !!$("#h-claude .code") && $("#h-claude .code").value === "CODE-123" && !!$("#h-claude a.link"),
                  what + ": the sign-in stays open with its link and the typed code");
      ok($("#keys input").value === "sk-half" && $("#keysbox").open && $("#pw").value === "pw-half", what + ": the typed key and password are kept");
    };
    // the drawings of a look, to see that a change of look draws every one of them anew
    var html = function (sel) { var e = $(sel); return e ? e.innerHTML : ""; };
    var drawings = function () { var d = {wide: html("#scene-wide"), stack: html("#scene-stack"), mark: html("#logo-pic"), menu: html("#nav-top a"), bar: html("#nav-bottom a"),
        states: html("#help .legend"), note: html("#net-pic")};
      if (N) d.portraits = html("#hlist .portrait");
      if (N && view === "helfer") { d.room = html("#hv-vig"); d.face = html("#hv-face"); d.row = html("#hv-switch"); }
      return d; };
    var before = null;
    var worn = function (look, v, what) {
      var now = drawings(), same = Object.keys(now).filter(function (k) { return now[k] === before[k]; });
      ok(same.length === 0, what + ": still the other look's drawing: " + same.join(", "));
      ok(lookNow() === look && LOOK === look && marked(look), what + ": the page wears look " + look + " and the card marks it");
      ok(view === v && shown() === "v-" + v, what + ": the view stays " + v + ", shown: " + shown());
      ok($('#nav-top [aria-current="page"]').dataset.go === v && $('#nav-bottom [aria-current="page"]').dataset.go === v, what + ": the navigation still marks " + v);
      ok($$("#scene-wide a.room").length === N + 1 && $$("#scene-stack a.tile").length === N + 1 && $$("#hlist .hcard .portrait svg").length === N, what + ": picture and portraits are drawn again");
      ok(!!$("#logo-pic svg") && $$("#nav-top a svg").length === 5 && $$("#nav-bottom a svg").length === 5 && $$("#help .legend svg").length === 7, what + ": mark, navigation and the state words have their drawings");
      if (N) ok(!!$("#hv-vig svg") && !!$("#hv-face svg") && $$("#hv-switch a .portrait svg").length === N, what + ": the helper's own view is drawn again");
      ok($$("#lookdefs svg").length <= 1 && !/\{\w+\}/.test(words()), what + ": no paint twice, no gap in a text");
      fits(what);
    };
    for (var lv of VIEWS) {
      if (lv === "helfer" && !N) continue;
      go(lv, lv === "helfer" ? names[0] : null, true); await wait(20);
      if (lv === "helfer") await loadFiles("work");  // opening a helper starts at the top of its files
      // as if chosen on another device: the box names another look and the page follows
      before = drawings(); B.state.settings.look = otherLook; await refresh();
      worn(otherLook, lv, "to " + otherLook + " on " + lv); kept("to " + otherLook + " on " + lv);
      // and back, chosen on this page
      before = drawings(); await setLook(B.look);
      ok(S.settings.look === B.look, "the box keeps the look chosen on " + lv);
      worn(B.look, lv, "back to " + B.look + " on " + lv); kept("back to " + B.look + " on " + lv);
    }
    ok(called('POST /api/settings {"look":"' + B.look + '"}'), "choosing a look writes to the box");
    // the card itself: one tap, at once, the focus stays
    go("einstellungen", null, true);
    var pick = $('#looks [data-pick="' + otherLook + '"]'); before = drawings(); pick.focus(); click(pick, "the other look on the card");
    ok(lookNow() === otherLook && html("#scene-wide") !== before.wide && (!N || html("#hlist .portrait") !== before.portraits), "a tap on the card changes the look at once, the drawings too");
    ok(document.activeElement === pick && pick.isConnected, "the tapped button is still there and has the focus");
    await wait();
    ok(called('POST /api/settings {"look":"' + otherLook + '"}') && S.settings.look === otherLook, "the box keeps the tapped look");
    try { ok(localStorage.getItem("den-look") === otherLook, "the look is remembered for the first paint of the next visit"); } catch (e) {}
    worn(otherLook, "einstellungen", "card to " + otherLook); kept("card to " + otherLook);
    before = drawings(); click($('#looks [data-pick="' + B.look + '"]'), "the first look on the card"); await wait();
    worn(B.look, "einstellungen", "card back to " + B.look); kept("card back to " + B.look);
    ok(!$(".dlg"), "changing the look opens no dialog");
    // answers of the box that were asked for before the choice and come late do not turn the look back
    var quick = window.fetch, late = function (ms, what) { return function (u, opt) {
      if (what(u, opt)) { var snap = JSON.stringify(B.state); window.fetch = quick;
        return new Promise(function (res) { setTimeout(function () { res({ok: true, status: 200, json: async function () { return JSON.parse(snap); }}); }, ms); }); }
      return quick(u, opt); }; };
    window.fetch = late(150, function (u) { return u === "/api/state"; });
    var slow = refresh();                       // asked now, answered late with the look as it is now
    await setLook(otherLook); await slow; await wait(20);
    ok(lookNow() === otherLook && S.settings.look === otherLook, "a late answer of the box does not turn the look back");
    window.fetch = late(60, function (u) { return u === "/api/state"; });
    slow = refresh();                           // this answer comes while the choice is still on its way to the box
    var realPost = window.fetch; window.fetch = function (u, opt) { var r = realPost(u, opt); return opt && u === "/api/settings" ? new Promise(function (res) { setTimeout(function () { res(r); }, 160); }) : r; };
    var choosing = setLook(B.look); await slow; await wait(20);
    ok(lookNow() === B.look, "nor does an answer that comes while the choice is on its way");
    await choosing; window.fetch = quick; await refresh();
    ok(lookNow() === B.look && S.settings.look === B.look && marked(B.look), "after both the page and the box agree on look " + B.look);
    if (has) { await closeLogin("claude"); ok(!$(".lpanel"), "the sign-in closes"); }
    $("#keys input").value = ""; $("#pw").value = ""; if (N) { $("#say").value = ""; fitSay(); }

    // network: password, Tailscale
    go("netzwerk", null, true);
    var net = S.network;
    // ticket 30: what Tailscale is good for. The gain and two pictures stand before the steps; where Tailscale is on they
    // are one folded line behind them; where the box has none they are not shown.
    var why = function () { return $("#net-why"); }, whyPics = function () { return $$("#net-why .pic > svg"); }, cols30 = $("#v-netzwerk .cols");
    var gainFirst = function (when) {
      var r = why().getBoundingClientRect(), ps = whyPics().map(function (e) { return e.getBoundingClientRect(); }), W = document.documentElement.clientWidth;
      ok(seen(why()) && why().nextElementSibling === cols30 && !why().querySelector("details") && why().querySelector("h2").textContent === t("why_h"), when + ": the gain stands before the steps, open");
      ok([t("why_1"), t("why_2"), t("why_3"), t("why_off_h"), t("why_off"), t("why_on_h"), t("why_on")].every(function (x) { return x.length > 5 && why().textContent.indexOf(x) >= 0; }), when + ": the words and what stands beside the pictures");
      ok(ps.length === 2 && whyPics()[0].innerHTML !== whyPics()[1].innerHTML && ps.every(function (p) { return p.width >= 150 && p.width <= 420 && p.height >= 80 && p.height <= 240 && p.left >= r.left && p.right <= r.right; }), when + ": two small pictures that differ, inside the card");
      ok(ps.length === 2 && (W > 520 ? Math.abs(ps[0].top - ps[1].top) < 2 && ps[1].left > ps[0].right : Math.abs(ps[0].left - ps[1].left) < 2 && ps[1].top > ps[0].bottom), when + ": side by side, on a phone one below the other");
      fits(when + ": the gain");
    };
    var gainFolded = function (when) {
      var d = why().querySelector("details");
      ok(!!d && !d.open && cols30.nextElementSibling === why() && !why().querySelector("h2") && d.querySelector("summary").textContent === t("why_fold") && Math.abs(d.getBoundingClientRect().height - d.querySelector("summary").getBoundingClientRect().height) < 2 && why().getBoundingClientRect().height < 90, when + ": the gain is one folded line behind the address and the steps");
    };
    if (!net.available) ok(why().hidden && !seen(why()), "no Tailscale in the box: the page does not praise it");
    else if (net.state === "on") {
      gainFolded("Tailscale is on");
      click($("#net-why summary"), "what Tailscale is good for"); await wait(40);
      ok(whyPics().length === 2 && why().getBoundingClientRect().height > 240 && why().textContent.indexOf(t("why_1")) >= 0, "a press opens it"); fits("the gain, opened");
      await refresh(); ok($("#net-why details").open, "it stays open when the box is asked again");
      var pic30 = whyPics()[1].innerHTML; await setLook(otherLook); ok($("#net-why details").open && whyPics()[1].innerHTML !== pic30, "it stays open in the other look, which draws its own pictures"); fits("the gain in the other look");
      await setLook(B.look); click($("#net-why summary"), "what Tailscale is good for, again"); await wait(40); ok(!$("#net-why details").open, "a second press folds it");
    } else {
      gainFirst("Tailscale is " + net.state);
      var pics30 = whyPics().map(function (e) { return e.innerHTML; }); await setLook(otherLook); gainFirst("in the other look");
      ok(whyPics().every(function (e, i) { return e.innerHTML !== pics30[i]; }), "each look has its own two pictures"); await setLook(B.look);
      B.state.network = {available: true, state: "off", was_on: true}; await refresh(); gainFolded("a box that starts again and was in a network");
      B.state.network = net; await refresh();
    }
    ok(!/nichts verl|nothing leaves|rien ne (sort|quitte)|nada sale/i.test(["why_1", "why_2", "why_3", "a30", "net_need"].map(function (k) { return t(k); }).join(" ")), "nowhere it says that nothing leaves the network");
    if (!net.available) ok($("#ts").textContent.trim().length > 10 && !$("#ts button"), "no Tailscale: the page says so");
    if (net.available && net.state === "off" && !S.settings.password) {
      // the password is a choice (DEC 39): connecting without one starts the sign-in
      click($('#ts [data-act="tson"]'), "connect"); await wait();
      ok(!$("#tserr").textContent.trim() && !!$("#h-tailscale .lpanel"), "connecting without a password opens the sign-in");
    }
    $("#pw").value = "geheim"; click($('[data-act="pw"]'), "save the password"); await wait();
    ok(called('POST /api/password {"password":"geheim"}') && S.settings.password === true && $("#pw").value === "", "the password is saved");
    if (net.available && net.state === "on") {
      ok($("#ts .addr").textContent.indexOf(net.https ? "https://den.tail1a2b3.ts.net" : "http://den") === 0, "the address shows");
      ok(!!$("#ts a.link") === !!net.https_link, "the one more link for https shows when there is one");
      ok(!!$('#ts [data-act="tshttps"]') === (!net.https && !net.https_link && !net.https_busy), "the button for https shows when it can help");
      if ($('#ts [data-act="tshttps"]')) { click($('#ts [data-act="tshttps"]'), "switch on https"); await wait();
        ok(called("POST /api/network/tailscale/https") && !$('#ts [data-act="tshttps"]'), "https is being set up"); }
      $("#pw").value = ""; click($('[data-act="pw"]'), "remove the password"); await wait();
      ok(!$("#pwerr").textContent.trim() && S.settings.password === false, "the password can be removed while Tailscale is on");
    }
    if ($('#ts [data-act="tsoff"]')) { click($('#ts [data-act="tsoff"]'), "disconnect"); await wait();
      ok(called("POST /api/network/tailscale/off") && S.network.state === "off" && !!$("#tsname"), "disconnect leads back to the start"); gainFirst("disconnected"); }
    if (S.network.available) {
      $("#tsname").value = "den-zuhause"; click($('#ts [data-act="tson"]'), "connect"); await wait(); await pollLogin(); await pollLogin();
      ok(called('POST /api/login/tailscale {"hostname":"den-zuhause"}') && !!$("#h-tailscale .lpanel a.link"), "connect shows Tailscale's sign-in link");
      await refresh();
      ok(!!$('#ts [data-act="tsoff"]') && !!$("#h-tailscale .lpanel"), "while signing in, disconnect is offered and the panel stays");
      click($('#ts [data-act="tsoff"]'), "disconnect"); await wait();
      ok(S.network.state === "off" && !$("#h-tailscale .lpanel"), "disconnect closes the sign-in");
    }

    // the box goes away and comes back
    var realFetch = window.fetch; window.fetch = async function () { throw new Error("away"); };
    await refresh(); ok(!$("#offline").hidden && $("#offline").textContent.length > 5, "the page says when the box does not answer");
    var cannot = "The box cannot read its settings (the file settings.json). Until that file is repaired, the page stays closed.";
    window.fetch = async function () { return {ok: false, status: 503, json: async function () { return {error: cannot}; }}; };
    await refresh(); ok(!$("#offline").hidden && $("#offline").textContent === t(cannot) && (LANG === "en") === (t(cannot) === cannot), "a box that cannot read its settings says so, in the person's language: " + $("#offline").textContent);
    window.fetch = async function () { throw new Error("away"); };
    await refresh(); ok(!$("#offline").hidden && $("#offline").textContent === t("offline"), "a box that is away is said in the usual words again");
    window.fetch = realFetch; await refresh(); ok($("#offline").hidden, "and stops saying so when it is back");

    // light and dark, calm: kept for the next visit
    var th = document.documentElement.dataset.theme;
    click($("#theme"), "theme"); ok(document.documentElement.dataset.theme !== th, "the theme switches");
    try { ok(localStorage.getItem("den-theme") === document.documentElement.dataset.theme, "the theme is remembered"); } catch (e) {}
    click($("#theme"), "theme"); ok(document.documentElement.dataset.theme === th, "and back");
    // The switch "Ruhig" is gone (DEC 82): no control and no text of it. What an earlier visit chose with it holds
    // nothing still any more (the stub put that choice into the browser before the page loaded). The hook ?ruhig=1
    // still does, and so does the device's own setting: every rule that makes something move stands inside
    // "the device does not ask for less motion", and every one yields to the hook.
    var calm = document.documentElement.classList.contains("calm"), hook = q.get("ruhig") === "1";
    ok(!$("#calm") && !$(".switch") && !$('[data-t="calm"]') && ["en", "de", "fr", "es", "it"].every(function (l) { return !("calm" in D[l]) && !("calm_title" in D[l]); })
       && !/\b(Ruhig|Calm|Calme|Calma)\b/.test($("header").textContent), "the switch is gone from the page, in the bar on top and in the one at the side, with its texts");
    ok(calm === hook, "only the hook ?ruhig=1 holds the page still, not what an earlier visit kept: still " + calm + ", hook " + hook);
    try { ok(localStorage.getItem("den-calm") === null, "what an earlier visit chose is dropped"); } catch (e) {}
    var free = [], held2 = 0, deaf = [];
    var sheet = function (rules, guard) { [].slice.call(rules).forEach(function (r) {
      if (r.cssRules && r.conditionText !== undefined) return sheet(r.cssRules, guard || /prefers-reduced-motion:\s*no-preference/.test(r.conditionText));
      if (!r.style) return;
      var a = r.style.animationName, tr = r.style.transitionProperty || r.style.transition;
      if (!((a && a !== "none") || (tr && tr !== "none"))) return;
      if (!guard) free.push(r.selectorText); else { held2++; if (r.selectorText.split(",").some(function (x) { return x.indexOf(":not(.calm)") < 0; })) deaf.push(r.selectorText); } }); };
    [].slice.call(document.styleSheets).forEach(function (sh) { sheet(sh.cssRules, false); });
    ok(held2 >= 12 && free.length === 0 && deaf.length === 0, "the device's setting for less motion is followed: " + held2 + " rules make something move, all of them only where the device does not ask for less, and all yield to the hook"
       + (free.length ? "; outside: " + free.slice(0, 3).join(" | ") : "") + (deaf.length ? "; deaf to the hook: " + deaf.slice(0, 3).join(" | ") : ""));
    // what moves: the browser's own list of running animations, on the Start view where the picture is
    if (document.getAnimations && N) {
      go("start", null, true);
      var moving = function () { return document.getAnimations().filter(function (a) { return a.playState === "running"; }).length; };
      var less = matchMedia("(prefers-reduced-motion: reduce)").matches;
      document.documentElement.classList.add("calm"); ok(moving() === 0, "under the hook nothing moves, moving: " + moving());
      document.documentElement.classList.remove("calm"); ok(less ? moving() === 0 : moving() > 0, (less ? "the device asks for less motion and nothing moves" : "without the hook the picture moves") + ", moving: " + moving());
      document.documentElement.classList.toggle("calm", calm);
    }

    // ticket 24: a Mate goes into retirement, comes back, or is deleted for good
    if (N >= 3) {
      var keep24 = B.state.agents.slice(), talk24 = JSON.parse(JSON.stringify(B.talk));
      var away24 = function (op) { return __calls.filter(function (c) { return /^POST \/api\/agents\/[a-z0-9]+\/(retire|restore|delete)( |$)/.test(c) && (!op || c.indexOf("/" + op) > 0); }); };
      var here24 = function (nm) { return S.agents.some(function (a) { return a.name === nm; }); };
      var listed24 = function (nm) { return $$("#hlist a.hcard-main").some(function (x) { return x.dataset.h === nm; }); };
      var drawn24 = function (nm) { return $$(".scene a").some(function (x) { return x.dataset.h === nm; }); };
      var rows24 = function () { return $$("#retired .ritem"); };
      var said24 = function () { return $("#mates-say").textContent; };
      var open24 = async function (nm) { await showAgent(nm, "talk"); await wait(30); var f = $("#hv-away"); f.open = true; return f; };
      await refresh();
      // the concierge: no way out is offered, and the page asks the box for none
      await showAgent("concierge", "talk"); await wait(30);
      ok(!!$("#hv-away") && $("#hv-away").hidden && !seen($("#hv-away")) && !$$("#hv-away button").some(seen) && seen($("#hv-keeps")) && $("#hv-keeps").textContent === t("keeps_p"), "the concierge's view offers neither retirement nor deleting, and says that the concierge stays and where the others have it");
      fits("the concierge's view with the line that it stays");
      var c0 = away24().length; await retireMate(); askDelete({dataset: {where: "here"}}); await wait(20);
      ok(away24().length === c0 && !$("#deldlg"), "and for the concierge the page neither asks the box nor asks the person");
      // another Mate: the way out is on its card, folded, under its program and model, and named for what it does
      // (the last two Mates of the list: the others keep their rooms in the picture, and with thirteen the last one has a very long name)
      var others24 = S.agents.filter(function (a) { return a.name !== "concierge"; }), n24 = others24[others24.length - 1].name, d24 = disp(n24), o24 = others24[others24.length - 2].name;
      await showAgent(n24, "talk"); await wait(30);
      var fold = $("#hv-away");
      ok(!!fold && !fold.hidden && !fold.open && seen(fold.querySelector("summary")) && fold.querySelector("summary").textContent === t("away_h") && $("#hv-keeps").hidden && fold.getBoundingClientRect().height < 60,
         "a Mate's own view has the way out, folded away to one quiet line: " + (fold ? fold.querySelector("summary").textContent + ", " + Math.round(fold.getBoundingClientRect().height) + " px high" : ""));
      ok(!$("#hlist [data-act=retire]") && !$("#hlist [data-act=askdelete]") && !$("#hv-info [data-act=retire]") && !$("#hv-info [data-act=askdelete]") && !$(".scene [data-act]"),
         "it is on no card, not in the picture and not among the Mate's own buttons");
      ok(!!fold.closest(".card") && fold.closest(".card") === $("#hv-info").closest(".card") && fold.getBoundingClientRect().top >= $("#hv-info select[data-harness]").getBoundingClientRect().bottom - 1
         && fold.getBoundingClientRect().bottom <= $("#files").getBoundingClientRect().top + 1, "it stands on the Mate's card, under the program and the model and above the files");
      ok(["de", "en", "fr", "es", "it"].indexOf(B.code) < 0 || t("a11").indexOf(t("away_h")) > 0, "the help calls it by the same words: " + t("away_h"));
      fits("a Mate's view with the way out folded");
      fold.open = true; await wait(20);
      var bR = fold.querySelector('[data-act="retire"]'), bD = fold.querySelector('[data-act="askdelete"]');
      ok(seen(bR) && seen(bD) && bR.textContent === t("btn_retire") && bD.textContent === t("btn_delete") && fold.textContent.indexOf(t("retire_p", {name: d24})) >= 0 && fold.textContent.indexOf(t("delete_p", {name: d24})) >= 0,
         "opened, it says what each of the two does, with the Mate's name, and has the two buttons");
      ok(getComputedStyle(bD).color === getComputedStyle($(".s-problem") || bD).color || getComputedStyle(bD).borderTopColor !== getComputedStyle(bR).borderTopColor, "the button that deletes looks unlike the one that retires");
      fits("a Mate's view with the way out open");
      // the question before deleting: one question, two buttons, nothing to type; the button in reach deletes nothing
      click(bD, "delete for good"); await wait(20);
      var dlg = $("#deldlg");
      ok(!!dlg && !!dlg.querySelector('[role="alertdialog"]') && $("#deldlg-h").textContent === t("del_h", {name: d24}) && $("#deldlg-p").textContent === t("del_p", {name: d24})
         && dlg.textContent.indexOf(t("del_kept", {name: d24})) >= 0, "deleting asks first, with the Mate's name, what goes, that it cannot be undone, and what stays: " + (dlg ? $("#deldlg-h").textContent : ""));
      ok(!!dlg && dlg.querySelectorAll("button").length === 2 && !dlg.querySelector("input, textarea") && document.activeElement === dlg.querySelector('[data-act="delcancel"]') && $("main").inert === true
         && away24().length === c0, "one question, two buttons, no name to type; the button in reach is the one that deletes nothing, and nothing was asked of the box yet");
      fits("the question before deleting");
      document.dispatchEvent(new KeyboardEvent("keydown", {key: "Escape", bubbles: true})); await wait(20);
      ok(!$("#deldlg") && $("main").inert === false && away24().length === c0 && here24(n24), "Escape closes the question and nothing was asked of the box");
      click(bD, "delete for good"); await wait(20); click($('#deldlg [data-act="delcancel"]'), "cancel"); await wait(20);
      ok(!$("#deldlg") && away24().length === c0 && here24(n24) && document.activeElement === bD, "so does the other button, and the place in the page is where it was");
      // the box cannot end the Mate's run: said in the Mate's view, and the buttons are free again
      B.awayFail = "running"; click(bR, "retire"); await wait(80);
      ok(view === "helfer" && cur === n24 && $("#away-err").textContent === t("away_busy", {name: d24}) && seen($("#away-err")) && !bR.disabled && !bD.disabled && here24(n24) && $("#away-say").textContent === "",
         "when the box cannot do it, the page says so where the person pressed, and the Mate stays: " + $("#away-err").textContent);
      fits("a Mate's view after a refused retirement");
      // two presses, one request; then the start page shows where the Mate went
      var c1 = away24("retire").length; click(bR, "retire"); click(bR, "retire, pressed twice"); await wait(150);
      ok(away24("retire").length === c1 + 1 && away24("retire").pop() === "POST /api/agents/" + n24 + "/retire {}", "two presses send one request, with nothing in it but the Mate's name in the address");
      ok(view === "start" && !here24(n24) && !listed24(n24) && !drawn24(n24) && rows24().length === 1 && !$("#retired").hidden && $("#retired-fold").open && said24() === t("retired_done", {name: d24}),
         "the Mate is retired: gone from the list and the picture, and the start page shows the retired, opened, with a word that says so: " + said24());
      ok($("#retired summary").textContent === t("retired_1") && rows24()[0].querySelector("b").textContent === d24 && rows24()[0].querySelectorAll("button").length === 2
         && rows24()[0].querySelector('[data-act="bringback"]').textContent === t("btn_back") && rows24()[0].querySelector('[data-act="askdelete"]').textContent === t("btn_delete")
         && $("#retired").textContent.indexOf(t("retired_p")) >= 0 && $("#retired").textContent.indexOf(t("retired_name")) >= 0 && /DENMATES › _archive/.test($("#retired .path").textContent),
         "the list names it, with bring back and delete for good, says that a retired Mate does nothing and keeps its name, and where its folder lies");
      fits("the start page with one retired Mate");
      await showAgent(o24, "talk"); await wait(30);
      ok(!$$("#hv-switch a").some(function (x) { return x.dataset.h === n24; }) && cur === o24, "another Mate's view does not offer the retired one to switch to");
      go("start", null, true); await wait(20);
      ok($("#retired-fold").open, "the list of the retired stays as the person left it");
      // bring back
      click(rows24()[0].querySelector('[data-act="bringback"]'), "bring back"); await wait(150);
      ok(away24("restore").pop() === "POST /api/agents/" + n24 + "/restore {}" && here24(n24) && listed24(n24) && drawn24(n24) && $("#retired").hidden && said24() === t("back_done", {name: d24}),
         "bring back: the Mate is among the Mates again, the list of the retired is gone, and the page says so: " + said24());
      // two retired; one of them deleted from the list
      for (var k24 = 0; k24 < 2; k24++) { var f24 = await open24([n24, o24][k24]); click(f24.querySelector('[data-act="retire"]'), "retire"); await wait(150); }
      ok(rows24().length === 2 && $("#retired summary").textContent === t("retired_n", {n: 2}) && !here24(n24) && !here24(o24), "two retired: the list counts and names both");
      fits("the start page with two retired Mates");
      var x24 = rows24()[0].querySelector('[data-act="askdelete"]').dataset.n, c2 = away24("delete").length;
      click(rows24()[0].querySelector('[data-act="askdelete"]'), "delete for good, in the list"); await wait(20);
      ok(!!$("#deldlg") && $("#deldlg-h").textContent === t("del_h", {name: disp(x24)}) && away24("delete").length === c2, "deleting a retired Mate asks the same question, with its name");
      click($('#deldlg [data-act="delgo"]'), "yes, delete"); click($('#deldlg [data-act="delgo"]'), "yes, pressed twice"); await wait(150);
      ok(away24("delete").length === c2 + 1 && away24("delete").pop() === "POST /api/agents/" + x24 + '/delete {"name":"' + x24 + '","where":"archive"}' && !$("#deldlg") && $("main").inert === false,
         "the yes sends one request that names the Mate once more and says that it lies in the archive");
      ok(rows24().length === 1 && rows24()[0].querySelector("b").textContent !== disp(x24) && !here24(x24) && said24() === t("del_done", {name: disp(x24)}), "it is gone from the list, the other one stays, and the page says so: " + said24());
      // the other one comes back, and is deleted from its own view; what could not be removed is said
      var y24 = rows24()[0].querySelector('[data-act="bringback"]').dataset.n;
      click(rows24()[0].querySelector('[data-act="bringback"]'), "bring back"); await wait(150);
      ok(here24(y24) && $("#retired").hidden, "the other one is brought back");
      var fy = await open24(y24); click(fy.querySelector('[data-act="askdelete"]'), "delete for good"); await wait(20);
      B.awayLeft = true; click($('#deldlg [data-act="delgo"]'), "yes, delete"); await wait(150); B.awayLeft = false;
      ok(away24("delete").pop() === "POST /api/agents/" + y24 + '/delete {"name":"' + y24 + '","where":"here"}' && view === "start" && !here24(y24) && !listed24(y24) && !$("#deldlg")
         && said24() === t("del_left", {name: disp(y24)}), "deleted from its own view: the request says that it is here, the page goes to the start page and says what the box could not remove: " + said24());
      // the help has the short part
      go("hilfe", null, false);
      ok($("#help").textContent.indexOf(t("q11")) >= 0 && $("#help").textContent.indexOf(t("a11")) >= 0 && /DENMATES › _archive/.test(t("a11")) && /concierge/i.test(t("a11")), "the help says what retirement is, what deleting is, and that the concierge stays");
      fits("the help with the part on retirement");
      B.state.agents = keep24; B.state.retired = []; B.talk = talk24; retiredOpen = false; matesNote(""); await refresh(); go("start", null, true);
      ok(S.agents.length === N && $("#retired").hidden, "(the Mates are as they were before this part)");
    }

    // ticket 25: what a Mate can do and knows, what all Mates share, the help's part, web search for Mates on OpenCode
    if (N >= 4) {
      var keep25 = JSON.parse(JSON.stringify(B.shared)), box25 = S.skills.box.slice(), pwn25 = window.__pwn;
      var skRows = function (sel) { return $$("#skills " + (sel || "") + " li").filter(function (li) { return li.querySelector(".skname"); }); };
      var skOf = function (nm) { return skRows().filter(function (li) { return li.querySelector(".skname").textContent === nm; }); };
      var marksOf = function (li) { return [].slice.call(li.querySelectorAll(".skmark")).map(function (m) { return m.textContent; }).join("+"); };
      var whatOf = function (li) { var w = li.querySelector(".skwhat"); return w ? w.textContent : ""; };
      var asked25 = function (nm) { return __calls.filter(function (c) { return c === "GET /api/agents/" + nm + "/skills"; }).length; };
      // a Mate with skills and a field of its own: the concierge
      await showAgent("concierge", "talk"); await wait(80);
      var card25 = $("#skills"), fold25 = $("#skbox");
      ok(!!card25 && !card25.hidden && asked25("concierge") >= 1 && card25.querySelector("h2").textContent === t("sk_h", {name: "Concierge"})
         && card25.parentNode === $("#v-helfer .hside") && card25.previousElementSibling.id === "files" && !card25.nextElementSibling,
         "a Mate's view has one card for what it can do and knows, under its files, and the page asks the box for it: " + (card25 ? card25.querySelector("h2").textContent : ""));
      ok([].slice.call(card25.querySelectorAll("h3")).map(function (h) { return h.textContent; }).join("|") === t("rt_h") + "|" + t("sk_skills") + "|" + t("sk_fields"),
         "routines, skills and knowledge stand together under the one heading, each under its word");
      ok(!!fold25 && !fold25.open && fold25.querySelector("summary").textContent === t("sk_sum_n", {n: box25.length}) && box25.length >= 9,
         "the skills of the box are folded away, and the fold says how many they are and that every Mate has them: " + (fold25 ? fold25.querySelector("summary").textContent : ""));
      var inFold = skRows("#skbox");
      ok(inFold.map(function (li) { return li.querySelector(".skname").textContent; }).join() === box25.join() && inFold.every(function (li) { return li.dataset.from === "box" && marksOf(li) === t("sk_mark_box"); }),
         "in the fold stand the skills the box names, in the box's order, each marked as from the box");
      ok(inFold.every(function (li) { var nm = li.querySelector(".skname").textContent, w = whatOf(li); return w.length > 15 && w === t("sk_box_" + nm) && raw("sk_box_" + nm) !== "sk_box_" + nm; }),
         "each skill of the box is said in the person's words, in the page's language");
      ok(skRows().every(function (li) { var nm = li.querySelector(".skname").textContent; return (li.dataset.from === "box") === (box25.indexOf(nm) >= 0 && !!li.closest("#skbox")); }),
         "no skill of the box is marked as the Mate's own or as shared, and nothing else is marked as from the box");
      var spawn25 = skOf("spawn")[0];
      ok(!!spawn25 && spawn25.dataset.from === "own" && marksOf(spawn25) === t("sk_mark_own") && whatOf(spawn25) === t("sk_own_concierge_spawn") && !spawn25.closest("#skbox"),
         "the concierge's own skill stands outside the fold, marked as its own, in the person's words: " + (spawn25 ? whatOf(spawn25) : ""));
      var evil25 = skOf("boese")[0];
      ok(!!evil25 && whatOf(evil25) === B.own.concierge.skills[1][1] && !evil25.querySelector("img, script, a, b") && window.__pwn === pwn25,
         "a line the box read from a skill's file is shown as text and nothing else: nothing in it becomes an element");
      var week25 = skOf("wochenrueckblick")[0], field25 = skOf("balkon");
      ok(!!week25 && week25.dataset.from === "all" && marksOf(week25) === t("sk_mark_all") && whatOf(week25) === keep25.items[0].what, "a skill another Mate shared stands in this Mate's view, marked as for all");
      ok(field25.length === 1 && field25[0].dataset.from === "own" && marksOf(field25[0]) === t("sk_mark_ownf") + "+" + t("sk_mark_all") && whatOf(field25[0]) === B.own.concierge.fields[0][1],
         "a field this Mate shared itself stands once, as its own and for all, with the person's question: " + (field25[0] ? marksOf(field25[0]) : ""));
      ok(!skOf("hat-keinen-ort").length && skRows().length === box25.length + B.own.concierge.skills.length + 2 + 1,
         "a row whose origin the page does not know is not shown; every other row is");
      fits("a Mate's view with its skills and knowledge");
      // the fold stays as the person left it: over a look at the box, and in the next Mate's view
      fold25.open = true; fold25.dispatchEvent(new Event("toggle")); await refresh(); await wait(60);
      ok($("#skbox").open && skRows("#skbox").length === box25.length, "the fold stays open when the box is asked again");
      fits("a Mate's view with the skills of the box open");
      // a Mate with nothing of its own
      await showAgent("garten", "talk"); await wait(80);
      ok(asked25("garten") >= 1 && $("#skills h2").textContent === t("sk_h", {name: "Garten"}) && $("#skbox").open && !skOf("spawn").length
         && $("#skills").textContent.indexOf(t("sk_none_own")) < 0 && $("#skills").textContent.indexOf(t("sk_none_field")) < 0 && skOf("balkon")[0].dataset.from === "all" && marksOf(skOf("balkon")[0]) === t("sk_mark_all"),
         "another Mate: its own card, the fold as the person left it, none of the first Mate's own skills, and the shared field marked as for all");
      B.shared.items = []; await showAgent("hausaufgaben", "talk"); await wait(80);
      ok($("#skills").textContent.indexOf(t("sk_none_own")) >= 0 && $("#skills").textContent.indexOf(t("sk_none_field")) >= 0 && skRows().length === box25.length,
         "a Mate with nothing of its own and nothing shared: the card says so in two short sentences and still lists the skills of the box");
      B.shared = JSON.parse(JSON.stringify(keep25));
      // the box does not answer for the skills: no card of another Mate is shown in this one's place
      B.skillsFail = true; await showAgent("nutrition", "talk"); await wait(80);
      ok(cur === "nutrition" && $("#skills").hidden, "when the box does not say what a Mate can do, no card stands there, and not another Mate's");
      B.skillsFail = false; await refresh(); await wait(80);
      ok(!$("#skills").hidden && $("#skills h2").textContent === t("sk_h", {name: "Nutrition"}) && whatOf(skOf("plan-week")[0]) === t("sk_own_nutrition_plan-week")
         && marksOf(skOf("wochenrueckblick")[0]) === t("sk_mark_own") + "+" + t("sk_mark_all") && skOf("wochenrueckblick").length === 1,
         "the next look brings it: the planner's own skills in the person's words, and the skill it shared itself once, as its own and for all");
      skOpen = false;
      // from a Mate's view to the help's part
      await showAgent("concierge", "talk"); await wait(80);
      var how25 = $('#skills [data-act="tolearn"]');
      ok(!!how25 && how25.textContent === t("sk_how"), "the card leads to where the help explains how a Mate learns");
      click(how25, "how a Mate learns"); await wait(60);
      var part25 = $("#help-skills");
      ok(view === "hilfe" && !!part25 && part25.querySelector("h2").textContent === t("hs_h") && document.activeElement === part25.querySelector("h2"),
         "it opens the help at its part on skills and what a Mate learns: " + (part25 ? part25.querySelector("h2").textContent : ""));
      var hs25 = $$("#help-skills .hs"), ex25 = $$("#help-skills .ex").map(function (e) { return e.textContent; });
      ok(hs25.length === 7 && hs25.map(function (d) { return d.querySelector("h3").textContent; }).join("|") === [t("hs_a_h"), t("hs_b_h"), t("hs_g_h"), t("hs_c_h"), t("hs_d_h"), t("hs_e_h"), t("hs_f_h")].join("|"),
         "the part has its seven pieces: knowledge, a skill, a routine, learning from another Mate, for all Mates, the web, what every Mate starts with");
      ok(ex25.join("|") === [t("hs_a_ex"), t("hs_b_ex"), t("hs_b_ex2"), t("hs_g_ex"), t("hs_g_ex2"), t("hs_c_ex"), t("hs_d_ex"), t("hs_d_ex2"), t("hs_e_ex")].join("|") && ex25.every(function (x) { return x.length > 12 && !/\{|\}|\.\.\./.test(x); }),
         "nine things to write to a Mate stand there as a message would, each to be typed as it stands: " + ex25[0]);
      ok(part25.textContent.indexOf(t("hs_b_trust")) >= 0 && part25.textContent.indexOf(t("hs_e_3")) >= 0 && part25.textContent.indexOf(t("hs_e_4")) >= 0 && ["Exa", "Firecrawl", "Parallel", "Tavily", "TinyFish"].every(function (x) { return t("hs_e_3").indexOf(x) >= 0; })
         && part25.textContent.indexOf(t("hs_d_2", {where: t("know_h")})) >= 0 && /DENMATES › _shared/.test(part25.querySelector(".path").textContent),
         "it says the sentence on trust, which services a search on OpenCode goes through and where to switch it off, and where the shared things lie and are taken back");
      var help25 = $$("#help-box li");
      ok(help25.map(function (li) { return li.querySelector(".skname").textContent; }).join() === box25.join()
         && help25.every(function (li) { return li.querySelector(".skwhat").textContent === t("sk_box_" + li.querySelector(".skname").textContent); }),
         "its last piece lists the skills every Mate has from the start: the box's own list, each with the words a Mate's view gives it");
      // the help follows the box's list: another list from the box, another list in the help and in a Mate's view
      B.state.skills.box = box25.slice(0, 3); await refresh(); await wait(40);
      ok($$("#help-box li").length === 3, "when the box names other skills as its own, the help lists those");
      await showAgent("concierge", "talk"); await wait(80);
      ok(skRows("#skbox").length === 3 && $("#skbox summary").textContent === t("sk_sum_n", {n: 3}), "and a Mate's view marks those as from the box: the two lists are one");
      B.state.skills.box = box25; await refresh(); go("hilfe", null, true); await wait(40);
      ok($$("#help-box li").length === box25.length, "(the box's list is as it was)");
      fits("the help with the part on skills");
      // what all Mates share: one list, in the view of what all Mates know
      go("wissen", null, true); await wait(80);
      var shRows = function () { return $$("#shared .kitem"); }, shPost = function () { return __calls.filter(function (c) { return c.indexOf("POST /api/shared ") === 0; }); };
      var shArm = function (i) { return shRows()[i].querySelector('[data-act="sharedarm"]'); };
      ok(called("GET /api/shared") && $("#shared-h").textContent === t("sk_all_h") && shRows().length === 3 && !!$("#shared").closest("#v-wissen"),
         "the view of what all Mates know lists what all Mates share, and asks the box for it: " + shRows().length + " rows");
      ok(shRows()[0].querySelector(".ktext b").textContent === "wochenrueckblick" && shRows()[0].querySelector(".skmark").textContent === t("sk_kind_skill") && shRows()[1].querySelector(".skmark").textContent === t("sk_kind_field")
         && shRows()[0].querySelector(".kmeta").textContent === keep25.items[0].what + " · Nutrition · " + knowDay("2026-12-24") && shRows()[2].querySelector(".kmeta").textContent.indexOf(t("you")) >= 0,
         "each row says whether it is a skill or knowledge, what it is for, and who shared it and when; one laid by hand is the person's: " + shRows()[0].querySelector(".kmeta").textContent);
      ok($("#shared-path").textContent === t("files_where", {name: "_shared"}) && $(".shared").textContent.indexOf(t("sk_all_kept")) >= 0, "the folder is named, and that taking back removes it here only");
      fits("what all Mates share");
      var before25 = shPost().length;
      click(shArm(0), "take back"); await wait(40);
      ok(shPost().length === before25 && shRows()[0].classList.contains("open") && shRows()[0].querySelector(".ksure").textContent === t("sk_back_sure", {name: "wochenrueckblick"})
         && document.activeElement === $('#shared [data-act="sharedgo"]') && $$('#shared [data-act="sharedgo"]').length === 1, "taking back asks once, in the row, with the name, and sends nothing yet");
      fits("the question before something is taken back");
      B.shared.stamp++; await refresh(); await wait(40);
      ok(shRows()[0].classList.contains("open"), "a look at the box while the question stands moves nothing");
      document.dispatchEvent(new KeyboardEvent("keydown", {key: "Escape", bubbles: true})); await wait(40);
      ok(shPost().length === before25 && !$("#shared .kitem.open") && document.activeElement === shArm(0), "Escape closes the question without a request and leads back to the button");
      click(shArm(0), "take back"); await wait(40); click($('#shared [data-act="sharedcancel"]'), "cancel"); await wait(40);
      ok(shPost().length === before25 && !$("#shared .kitem.open"), "so does Cancel");
      click(shArm(0), "take back"); await wait(40); click($('#shared [data-act="sharedgo"]'), "take back, sure"); await wait(80);
      ok(shPost().length === before25 + 1 && shPost().pop() === 'POST /api/shared {"kind":"skill","name":"wochenrueckblick","remove":true}' && shRows().length === 2
         && $("#shared-say").textContent === t("sk_back_done") && !B.shared.items.some(function (x) { return x.name === "wochenrueckblick"; }),
         "the second press sends the box the kind and the name and nothing else; the row is gone and the page says so: " + shPost().pop());
      ok(B.own.nutrition.skills.some(function (x) { return x[0] === "wochenrueckblick"; }), "(the Mate it came from still has its own: the pretend box took it from the shared list only)");
      // taken back elsewhere meanwhile: the box says gone, the page shows the list as it stands
      click(shArm(0), "take back"); await wait(40); B.shared.items.shift(); click($('#shared [data-act="sharedgo"]'), "take back, sure"); await wait(80);
      ok(shRows().length === 1 && $("#shared .err").textContent === t("sk_back_gone") && !$("#shared .kitem.open"), "something that was taken back meanwhile: the page says so and shows the list as it stands");
      B.sharedFail = "write"; click(shArm(0), "take back"); await wait(40); click($('#shared [data-act="sharedgo"]'), "take back, sure"); await wait(80);
      ok(shRows().length === 1 && $("#shared .err").textContent === t("know_err") && !!$("#shared .kitem.open"), "a refusal of the box is said in the row's place, and the row stays");
      click($('#shared [data-act="sharedcancel"]'), "cancel"); await wait(40);
      B.shared.items = []; B.shared.stamp++; await refresh(); await wait(80);
      ok(shRows().length === 0 && $("#shared .say").textContent === t("sk_all_empty"), "nothing shared: one sentence says how something becomes shared: " + ($("#shared .say") || {}).textContent);
      fits("nothing shared yet");
      B.shared = JSON.parse(JSON.stringify(keep25)); B.shared.stamp = 99; await refresh(); await wait(80);
      ok(shRows().length === 3, "(the shared things are as they were, and the page read them again when the box's mark changed)");
      // web search for Mates on OpenCode: a setting on OpenCode's card
      go("einstellungen", null, true); await refresh(); await wait(40);
      var ws25 = function () { return $("#h-opencode .ws"); }, wsBtn = function () { return $('#h-opencode [data-act="websearch"]'); };
      ok(!!ws25() && S.websearch.on === true && ws25().querySelector(".ws-h").textContent === t("ws_line", {state: t("ws_on")}) && wsBtn().textContent === t("ws_turn_off") && ws25().textContent.indexOf(t("ws_p")) >= 0
         && !ws25().querySelector(".err") && !$("#h-claude .ws") && !$("#h-vibe .ws"), "OpenCode's card has the setting for web search, on from the start, with what it means; the other cards have none");
      fits("the settings with web search for Mates on OpenCode");
      click(wsBtn(), "switch web search off"); await wait(80);
      ok(called('POST /api/settings {"opencode_websearch":false}') && S.websearch.on === false && ws25().querySelector(".ws-h").textContent === t("ws_line", {state: t("ws_off")}) && wsBtn().textContent === t("ws_turn_on")
         && document.activeElement === wsBtn(), "a press switches it off at the box; the card says off and offers to switch it on, and the button keeps its place under the fingers");
      B.state.websearch.problem = "broken"; click(wsBtn(), "switch web search on"); await wait(80);
      ok(called('POST /api/settings {"opencode_websearch":true}') && S.websearch.on === true && !!ws25().querySelector(".err") && ws25().querySelector(".err").textContent === t("ws_broken"),
         "when the box could not set OpenCode's file, the card says so: " + (ws25().querySelector(".err") || {}).textContent);
      B.state.websearch.problem = "write"; await refresh(); ok(ws25().querySelector(".err").textContent === t("ws_write"), "and when it could not write the file");
      B.state.websearch.problem = ""; await refresh(); ok(!ws25().querySelector(".err"), "(no problem, no such sentence)");
      B.shared = keep25; go("start", null, true); await refresh();
    }

    // Ticket 19: what the Mates write to each other. The card, the view, the picture, a Mate's own chat; ticket 27: the help.
    {
      var asks19 = function (n) { return __calls.filter(function (c) { return c === "GET /api/grapevine" + (n ? "?n=" + n : ""); }).length; };
      var card19 = function () { return $("#hlist .vcard"); }, keep19 = JSON.stringify(B.vine), here19 = function (n) { return names.indexOf(n) >= 0; };
      var plain19 = function (x) { return cut(mdPlain(x), 120); };
      go("start", null, true); await refresh(); await wait(40);
      var had19 = asks19(2); await refresh(); await refresh(); await wait(40);
      ok(had19 >= 1 && asks19(2) === had19, "the start page asks for the newest two once, and not again while the box's mark is the same: " + had19 + ", " + asks19(2));
      ok(!!card19() && card19().dataset.go === "flurfunk" && card19().querySelector("b").textContent === t("gv_h") && card19().textContent.indexOf(t("gv_lead")) >= 0 && card19().textContent.indexOf(t("gv_all")) >= 0,
        "the start page has a quiet card for what the Mates write to each other, with the way to all of it");
      var ones19 = $$("#hlist .vone"), e0 = B.vine.exchanges[0], e1 = B.vine.exchanges[1];
      ok(ones19.length === 2 && ones19[0].textContent.indexOf(plain19(e0.q)) >= 0 && ones19[0].textContent.indexOf(t("gv_slip_wait")) >= 0 && ones19[1].textContent.indexOf(plain19(e1.q)) >= 0 && ones19[1].textContent.indexOf(plain19(e1.a)) >= 0
         && ones19.every(function (o, i) { return o.querySelector("b").textContent === disp(B.vine.exchanges[i].from) + " → " + disp(B.vine.exchanges[i].to) && o.querySelectorAll(".portrait svg").length === 2; }),
        "it shows the newest two: who to whom, the message's words, the answer or that there is none yet: " + ones19.map(function (o) { return o.textContent; }).join(" / "));
      ok(ones19.every(function (o) { return [].slice.call(o.querySelectorAll(".w")).every(function (w) { return getComputedStyle(w).textOverflow === "ellipsis" && w.getBoundingClientRect().height < 30; }); }), "each on one line");
      fits("the start page with the card of what the Mates write to each other");
      click(card19(), "the card"); await wait(80);
      ok(view === "flurfunk" && shown() === "v-flurfunk" && asks19() >= 1 && document.title.indexOf(t("gv_h")) === 0 && $("#vine-h").textContent === t("gv_h") && $("#v-flurfunk .lead").textContent === t("gv_lead"),
        "the card opens the view, alone, with its name and the sentence that says what it is");
      var cards19 = function () { return $$("#vine .vtalk"); }, order19 = [];
      B.vine.exchanges.forEach(function (x) { if (order19.indexOf(x.chain) < 0) order19.push(x.chain); });
      var chain19 = function (id) { return cards19().filter(function (c) { return c.dataset.chain === id; })[0]; }, textOf = function (e) { return e ? e.textContent.replace(/\s+/g, " ").trim() : ""; };
      ok(cards19().map(function (c) { return c.dataset.chain; }).join() === order19.join() && order19.length === 6, "a card for each conversation, the newest on top: " + cards19().map(function (c) { return c.dataset.chain; }).join());
      B.vine.exchanges.forEach(function (x) {
        var c = chain19(x.chain), q = [].slice.call(c.querySelectorAll(".is-q")).filter(function (e) { return !x.q || textOf(e).indexOf(plain19(x.q).slice(0, 30)) >= 0; })[0];
        ok(!!q && textOf(q.querySelector(".vwho")).indexOf(disp(x.from)) === 0 && textOf(q.querySelector(".vwho")).indexOf(disp(x.to)) > 0 && !!q.querySelector("time").textContent && !!q.querySelector(".portrait svg"), x.id + ": who wrote to whom, when, with the portrait");
        [x.from, x.to].forEach(function (n) { var a = q && q.querySelector('.vwho a[data-h="' + n + '"]'); ok(here19(n) ? !!a && a.dataset.go === "helfer" : !a && textOf(q.querySelector(".vwho")).indexOf("(" + t("gv_deleted") + ")") > 0, x.id + ": the name of " + n + (here19(n) ? " leads to that Mate" : " stands without a way, and that it is not here any more")); });
      });
      var wait19 = chain19(e0.id), st19 = S.agents.find(function (a) { return a.name === e0.to; });
      ok(!!wait19.querySelector(".is-wait") && textOf(wait19.querySelector(".is-wait")).indexOf(t("gv_wait", {b: disp(e0.to)})) >= 0 && !wait19.querySelector(".is-a") && (!st19 || wait19.querySelector(".is-wait .state").textContent === stateWord()[st19.state]),
        "a message without an answer: that it is awaited, and what the Mate that was asked is doing");
      ok($$("#vine .is-wait").length === 2 && $$("#vine .is-a").length === 6, "every answer the box has is shown, two are awaited");
      var talk19 = chain19("nutrition/e5"), steps19 = [].slice.call(talk19.querySelectorAll(".vsay")).map(function (e) { return (e.classList.contains("is-q") ? "q " : "a ") + textOf(e.querySelector(".vn")) + e.style.getPropertyValue("--in"); });
      ok(steps19.join() === ["q Concierge0", "q Nutrition1", "q Garten2", "a Hausaufgaben2", "a Garten1", "a Nutrition0"].join().replace(/(Concierge|Nutrition|Garten|Hausaufgaben)/g, function (n) { var k = n.toLowerCase(); return here19(k) ? n : n + " (" + t("gv_deleted") + ")"; }),
        "a chain of hand-offs is one conversation: every message and answer in the order written, each hand-off a step further in: " + steps19.join());
      ok(textOf(talk19.querySelector(".vchain")) === t("gv_chain", {n: 3}) && textOf(talk19.querySelector(".vlong")) === t("gv_long", {n: 3, max: 6}) && !talk19.querySelector(".vlong.full") && $$("#vine .vchain").length === 1 && $$("#vine .vlong").length === 1,
        "it says how many hand-offs it is and after how many the Mates stop and ask; a short exchange says nothing of that");
      var md19 = $$("#vine .is-a").filter(function (e) { return textOf(e).indexOf(plain19(B.vine.exchanges[2].a).slice(0, 20)) >= 0; })[0];
      ok(!!md19 && md19.querySelectorAll(".md strong").length === 2 && md19.textContent.indexOf("**") < 0 && !!talk19.querySelector(".md ol li"), "Markdown is shown as the chat shows it");
      // the witty lines
      var wits19 = function () { return $$("#vine .vwit").map(function (e) { return e.textContent; }); }, was19 = wits19().join("|"), forms19 = [];
      for (var w19 = 1; w19 <= WIT_N; w19++) forms19.push(raw("gv_wit_" + w19));
      var kinds19 = []; cards19().slice().reverse().forEach(function (c) { [].slice.call(c.querySelectorAll(".is-q")).forEach(function (q) { var l = q.previousElementSibling, x = [].slice.call(q.querySelectorAll(".vn")).map(function (n) { return n.firstChild.textContent; });
        kinds19.push(l && l.classList.contains("vwit") ? forms19.findIndex(function (f, i) { return t("gv_wit_" + (i + 1), {a: x[0], b: x[1]}) === l.textContent; }) : -1); }); });
      ok(kinds19.length === 8 && kinds19.every(function (k) { return k >= 0; }), "above every message stands one line of the set, with the two names: " + kinds19.join());
      ok(kinds19.every(function (k, i) { return kinds19.slice(Math.max(0, i - 4), i).indexOf(k) < 0; }), "no line comes again among the next four: " + kinds19.join());
      go("start", null, true); await wait(30); go("flurfunk", null, true); await wait(60); B.vine.stamp++; await refresh(); await wait(60);
      ok(wits19().join("|") === was19, "the same exchange keeps its line when one comes back and when the box has something new");
      fits("what the Mates write to each other");
      // a long text
      var long19 = function () { return chain19("concierge/e3").querySelectorAll(".clip-more"); }, clip19 = function () { return chain19("concierge/e3").querySelector(".is-a .clip"); }, high19 = function () { return clip19().getBoundingClientRect().height; };
      fitClips($("#vine"));
      ok(!long19()[1].hidden && long19()[1].textContent === t("gv_more") && long19()[1].getAttribute("aria-expanded") === "false" && high19() <= CLIP_H + 1 && clip19().scrollHeight > 300 && clip19().textContent.length > 900,
        "a long answer shows its first lines and a button: " + Math.round(high19()) + " of " + clip19().scrollHeight + " px");
      ok(chain19("garten/e4").querySelectorAll(".clip-more:not([hidden])").length === 0 && !chain19("garten/e4").querySelector(".clip.long"), "a short one has no button");
      click(long19()[1], "show all of it"); await wait(20);
      ok(Math.abs(high19() - clip19().scrollHeight) < 2 && long19()[1].textContent === t("gv_less") && long19()[1].getAttribute("aria-expanded") === "true", "a tap opens it in full"); fits("a long answer opened");
      B.vine.exchanges[0].q += " "; B.vine.stamp++; await refresh(); await wait(60);
      ok(high19() > 300 && long19()[1].textContent === t("gv_less"), "it stays open when the list is drawn anew");
      click(long19()[1], "show less"); await wait(20); ok(high19() <= CLIP_H + 1 && long19()[1].textContent === t("gv_more"), "another tap closes it");
      var cut19 = chain19("concierge/e3").querySelector(".is-a .vcut");
      ok(!!cut19 && textOf(cut19).indexOf(t("gv_cut", {name: disp("concierge")}).split("Concierge")[0].trim()) === 0 && !!cut19.querySelector('a[data-h="concierge"]') === here19("concierge") && $$("#vine .vcut").length === 1, "a text the box has cut says so and names the chat that has all of it");
      // something comes in; a hostile message; the limit; a retired Mate
      var before19 = asks19(); await refresh(); await wait(30); ok(asks19() === before19, "while the box's mark is the same the list is not asked for again");
      B.vine.exchanges[0].a = "Ja <img src=x onerror=\"window.__pwn19=1\"><script>window.__pwn19=2<\/script> [x](javascript:window.__pwn19=3)"; B.vine.exchanges[0].done = 1;
      B.vine.exchanges[1].hops = 6; B.vine.exchanges[2].hops = 5; B.vine.exchanges[3].hops = 4;
      S.retired = B.state.retired = B.state.retired.concat([{name: "quiz", job: "", since: "2026-12-24", moving: null}]);
      B.vine.more = true; B.vine.stamp++; await refresh(); await wait(80);
      ok(asks19() === before19 + 1 && !chain19(e0.id).querySelector(".is-wait") && !!chain19(e0.id).querySelector(".is-a"), "when the mark changes the list is asked for once, and the answer stands where it was awaited");
      ok($$("#vine img, #vine script, #vine iframe, #vine [onerror]").length === 0 && window.__pwn19 === undefined && !$$("#vine .md a").some(function (a) { return !/^https?:|^\/m\//.test(a.getAttribute("href")); }) && textOf(chain19(e0.id)).indexOf("<img src=x") > 0,
        "nothing in a message runs or becomes an element of its own: it is shown as written");
      talk19 = chain19("nutrition/e5");
      ok(textOf(talk19.querySelector(".vlong.full")) === t("gv_full", {n: 6, max: 6}), "at the limit it says that this was the last hand-off and that the Mates ask now");
      var gone19 = chain19("quiz/e2"); ok(textOf(gone19).indexOf("Quiz (" + t("gv_retired") + ")") > 0 && textOf(gone19.querySelector(".lost")) === t("gv_q_rest", {a: "Concierge", b: "Quiz"}) && !gone19.querySelector('a[data-h="quiz"]') && !!gone19.querySelector(".is-a"),
        "of an exchange with a retired Mate: its name without a way, that the message rests with it, and the answer that came back");
      ok(!!$("#vine .vold") && $("#vine .vold").textContent === t("gv_old"), "when there are older ones it says where");
      // the other look, chosen elsewhere
      var other19 = B.look === "c" ? "d" : "c", shownWits = wits19().join("|"); B.state.settings.look = other19; await refresh(); await wait(80);
      ok(lookNow() === other19 && view === "flurfunk" && wits19().join("|") === shownWits && !!$("#vine-side .pic svg") && textOf($("#vine-side")).indexOf(t("gv_side_2", {n: 6})) > 0, "in the other look the same words, its own drawing"); fits("what the Mates write to each other in look " + other19);
      B.state.settings.look = B.look; await refresh(); await wait(40);
      // a name leads to its Mate
      if (N) { click($('#vine .vwho a[data-h="' + names[0] + '"]'), "a name"); await wait(40); ok(view === "helfer" && cur === names[0], "a tap on a name leads to that Mate"); go("flurfunk", null, true); await wait(60); }
      click($('#vine-side [data-act="totalk"]'), "how to get them talking"); await wait(40);
      ok(view === "hilfe" && document.activeElement === $("#help-talk h2"), "beside the list one button leads to the help's part on it");
      // the help's part (ticket 27)
      var ht = $("#help-talk"), ex19 = [].slice.call(ht.querySelectorAll(".ex")).map(function (e) { return e.textContent; });
      ok(textOf(ht.querySelector("h2")) === t("ht_h") && ht.querySelectorAll(".hs").length === 6 && ht.querySelectorAll(".hs h3").length === 6 && ex19.join("|") === [t("ht_b_ex"), t("ht_b_ex2"), t("ht_b_ex3")].join("|") && !/\{\w+\}/.test(ht.textContent),
        "the help says how Mates talk to each other: six pieces, three sentences to type");
      ok(textOf(ht).indexOf(t("ht_e_h", {n: 6})) > 0 && textOf(ht).indexOf(t("ht_f_1", {where: t("gv_h")})) > 0 && !!ht.querySelector('a[data-go="flurfunk"]'), "it names the number of hand-offs the box allows, and where one reads along");
      B.vine.max_hops = 4; await refresh(); await wait(30); ok(textOf($("#help-talk")).indexOf(t("ht_e_h", {n: 4})) > 0, "the number is the box's own"); B.vine.max_hops = 6; await refresh();
      fits("the help with the part on how Mates talk to each other");
      // nothing yet
      B.vine.exchanges = []; B.vine.more = false; B.vine.stamp++; go("flurfunk", null, true); await refresh(); await wait(80);
      var none19 = $("#vine .vempty"), two19 = names.indexOf("concierge") >= 0 && N > 1;
      ok(!!none19 && cards19().length === 0 && textOf(none19).indexOf(t("gv_empty")) > 0 && (two19 ? textOf(none19.querySelector(".ex")) === t("gv_empty_ex", {b: disp(names[1])}) && !!none19.querySelector('a.btn[data-h="concierge"]') : !none19.querySelector(".ex") && textOf(none19).indexOf(t("gv_empty_one")) > 0),
        "nothing yet: when Mates write to each other, and one sentence to type to a Mate that is there"); fits("nothing written yet");
      go("start", null, true); await wait(60); ok(card19().textContent.indexOf(t("gv_card_0")) > 0 && !$("#hlist .vone"), "the card says that there is nothing yet");
      B.vine = JSON.parse(keep19); B.vine.stamp = 50; B.state.retired = B.state.retired.filter(function (x) { return x.name !== "quiz"; }); await refresh(); await wait(60);

      // the picture
      var pic19 = function () { return $$(".scene").filter(seen)[0]; }, post19 = function () { return pic19().querySelector(".post"); };
      var room19 = function (n) {   // a Mate's room in the drawing's own measures
        var p = pic19(), b = p.querySelector("svg:not(.post)"), P = b.getBoundingClientRect(), k = b.viewBox.baseVal.width / P.width, a = p.querySelector('a:not(.empty)[data-h="' + n + '"]');
        var r = (a.classList.contains("tile") && a.querySelector(".room") || a).getBoundingClientRect(); return {l: (r.left - P.left) * k, r: (r.right - P.left) * k, t: (r.top - P.top) * k, b: (r.bottom - P.top) * k}; };
      var off19 = function (q, r) { return Math.hypot(Math.max(r.l - q[0], 0, q[0] - r.r), Math.max(r.t - q[1], 0, q[1] - r.b)); };   // how far a point is outside a room
      var ways19 = function (what) {
        var p = pic19(), b = p.querySelector("svg:not(.post)"), V = b.viewBox.baseVal, box = names.map(room19), bad = [], pairs = 0, pt = b.createSVGPoint();
        var tun = [].slice.call(b.querySelectorAll('g[stroke="var(--tunnel)"] path')), wall = [].slice.call(b.querySelectorAll("path.wall"));
        var lane = LOOK === "c" && {l: Math.min.apply(null, box.map(function (r) { return r.r; })), r: V.width - Math.min.apply(null, box.map(function (r) { return r.r; }))};
        for (var i = 0; i < N; i++) for (var j = 0; j < N; j++) {
          if (i === j || (N > 6 && i > 0 && j < N - 1)) continue; pairs++;
          var w = p._way(i, j), say = function (x) { bad.push(names[i] + " to " + names[j] + ": " + x); };
          if (!w.pts || w.pts.length < 2 || !w.pts.every(function (q) { return isFinite(q[0]) && isFinite(q[1]); })) { say("no way"); continue; }
          if (off19(w.pts[0], box[i]) > 40) say("does not begin at the sender's: " + Math.round(off19(w.pts[0], box[i])));
          if (off19(w.pts[w.pts.length - 1], box[j]) > 40 || off19(w.rest, box[j]) > 40) say("does not end at the receiver's");
          var L = wayLen(w.pts), out = 0, hit = 0;
          for (var d = 0; d <= L; d += LOOK === "c" ? 3 : 9) { var q = wayAt(w.pts, d); pt.x = q[0]; pt.y = q[1];
            if (q[0] < 6 || q[1] < 6 || q[0] > V.width - 6 || q[1] > V.height - 6) out++;
            else if (LOOK === "c") { if (wall.some(function (x) { return x.isPointInStroke(pt); })) hit++; if (off19(q, box[i]) > 2 && off19(q, box[j]) > 2 && (q[0] < lane.l || q[0] > lane.r)) out++; }
            else if (!box.some(function (r) { return off19(q, r) < 12; }) && !tun.some(function (x) { return x.isPointInStroke(pt); })) out++; }
          if (out) say(out + " places outside the ways of the house"); if (hit) say("goes through a wall");
        }
        ok(!bad.length && pairs === (N > 6 ? 2 * N - 3 : N * (N - 1)), what + ": a note's way between every two rooms (" + pairs + ") keeps to the " + (LOOK === "c" ? "doors and the corridor" : "tunnels") + ": " + bad.slice(0, 3).join("; "));
      };
      var fresh19 = function (list) { B.vine.fresh = list.map(function (x) { return {id: x[2] + "/" + x[0], kind: x[3] || "question", from: x[1], to: x[2], at: "", born: Date.now() - (x[4] || 0) * 1000}; }); return refresh(); };
      var at19 = function (cls) { var e = post19() && post19().querySelector(cls || ".p-load"), P = pic19().querySelector("svg:not(.post)").getBoundingClientRect(), k = pic19().querySelector("svg").viewBox.baseVal.width / P.width; if (!e) return null; var r = e.getBoundingClientRect(); return [(r.left + r.width / 2 - P.left) * k, (r.top + r.height / 2 - P.top) * k]; };
      if (N > 1) {
        ok(!$(".post"), "no note, nothing over the picture");
        var A = names[0], Z = names[1], far = names[N - 1];
        for (var l19 = 0; l19 < 2; l19++) {
          if (l19) { B.state.settings.look = other19; await refresh(); await wait(40); }
          ways19("look " + LOOK); POST.clear(); $$(".post").forEach(function (e) { e.remove(); });
          await fresh19([["a" + l19, A, Z]]); await wait(30); var note = post19(), key19 = "question " + Z + "/a" + l19;
          ok(!!note && $$(".post").length === 1 && note.querySelectorAll(".p-go").length === 1 && note.querySelectorAll(".p-step").length > 2 && note.getAttribute("aria-hidden") === "true" && getComputedStyle(note).pointerEvents === "none", "look " + LOOK + ": a new message is on its way in the picture that shows, and nowhere else");
          ok(!!note && note.getAnimations({subtree: true}).length > 6, "it moves"); fits("a message on its way, look " + LOOK);
          var t19 = POST.get(key19).t0; await refresh(); ok(post19() === note, "another look at the box leaves it alone");
          var la = B.state.agents[N - 1], kept = JSON.stringify(la), was19 = stateOf(S.agents[N - 1]); la.busy = was19 !== "work"; la.open = la.busy ? 1 : 0; if (!la.busy) la.loop = false; await refresh(); await wait(20);   // to work or away from it: that shows in every picture
          ok(stateOf(S.agents[N - 1]) !== was19, "the last Mate is in another state: " + was19 + ", " + stateOf(S.agents[N - 1]));
          ok(!!post19() && post19() !== note && POST.get(key19).t0 === t19, "the picture drawn anew (another state): the note goes on where it was"); Object.assign(la, JSON.parse(kept)); await refresh();
          ok(!!pic19().querySelector('[data-who="' + Z + '"]') && pic19().querySelector('[data-who="' + Z + '"]').getAnimations().length > 0 && !!post19().querySelector(".p-hop"), "whoever gets it notices");
          hold19(.04); var from19 = at19(); hold19(1); var to19 = at19();
          ok(off19(from19, room19(A)) < 60 && off19(to19, room19(Z)) < 60 && Math.hypot(from19[0] - to19[0], from19[1] - to19[1]) > 60, "it sets out at the sender's room and arrives at the receiver's: " + from19.map(Math.round) + " to " + to19.map(Math.round));
          // the answer comes back, the question's note makes room
          await fresh19([["a" + l19, A, Z]]); B.vine.fresh.push({id: Z + "/a" + l19, kind: "answer", from: Z, to: A, at: "", born: Date.now()}); POST.clear(); await refresh(); await wait(20);
          var qn = POST.get(key19), an = POST.get("answer " + Z + "/a" + l19);
          ok(!!qn && !!an && qn.ms > 4000 && an.t0 >= qn.t0 + qn.ms, "the answer sets out when its question has arrived"); hold19(1.02); var back19 = post19().querySelectorAll(".p-go");
          ok(back19.length === 2, "both have their note");
          // less motion
          document.documentElement.classList.add("calm"); POST.clear(); $$(".post").forEach(function (e) { e.remove(); }); await fresh19([["b" + l19, A, far]]); await wait(20);
          ok(!!post19() && !document.getAnimations().some(function (a) { return a.playState === "running" && a.effect.target.closest(".scene"); }) && post19().querySelectorAll(".p-go").length === 1 && !post19().querySelector(".p-step") && !!post19().querySelector(".p-hop"), "when the device asks for less motion nothing in the picture moves");
          ok(off19(at19(), room19(far)) < 60, "a still mark lies at the receiver's door: " + Math.round(off19(at19(), room19(far)))); fits("a still mark at a door, look " + LOOK);
          document.documentElement.classList.remove("calm"); await refresh(); await wait(20); ok(!!post19() && post19().getAnimations({subtree: true}).length > 6, "(motion again, the note moves again)");
          // without a room
          POST.clear(); $$(".post").forEach(function (e) { e.remove(); });
          await fresh19([["c" + l19, A, "niemand"]]); await wait(20); ok(!post19(), "a message to a Mate without a room: no note, nothing breaks");
          await fresh19([["d" + l19, "niemand", Z]]); await wait(20); ok(!!post19() && off19(at19(), room19(Z)) < 60 && !post19().querySelector(".p-step"), "one from a Mate without a room lies at the receiver's");
          POST.clear(); $$(".post").forEach(function (e) { e.remove(); }); await fresh19([["e" + l19, A, Z, "question", 45]]); await wait(20); ok(!!post19() && !post19().querySelector(".p-step") && off19(at19(), room19(Z)) < 60, "one that was written a while before the page was opened lies there already");
          POST.forEach(function (p) { p.until = 0; }); await fresh19([]); await wait(20); ok(!post19() && !POST.size, "when its minute is over it is gone");
        }
        B.state.settings.look = B.look; await fresh19([["f", A, Z], ["g", A, far], ["h", far, A, "answer"]]); await wait(20);
        ok(post19().querySelectorAll(".p-go").length === (far === Z ? 3 : 3), "several at once"); fits("several messages on their way");
        go("hilfe", null, true); await refresh(); go("start", null, true); await wait(20); ok(!!post19(), "back on the start page they are still there");
        POST.clear(); await fresh19([]);
        ok(!$(".post"), "(the picture is as it was)");
      }

      // in a Mate's own chat
      if (N > 1) {
        var keepT = JSON.stringify(B.talk), keepOpen = B.state.agents[0].open; slipTalk(); await refresh(); await showAgent("concierge", "talk"); await wait(60);
        var line19 = $$("#msgs .msg").map(function (e) { return (e.classList.contains("slip") ? "slip " : e.classList.contains("aside") ? "aside " : e.classList.contains("peer") ? "peer " : e.classList.contains("me") ? "me " : "them ") + textOf(e.querySelector(".who")); });
        ok(line19.join("|") === ["me " + t("you"), "slip Concierge → Nutrition", "them Concierge", "peer Nutrition → Concierge (" + t("answer") + ")", "them Concierge", "peer Hausaufgaben → Concierge", "aside Concierge → Hausaufgaben (" + t("answer") + ")", "slip Concierge → Garten"].join("|"),
          "a Mate's chat has what it asked others and what came back in the order in which it happened: " + line19.join("|"));
        var slips19 = $$("#msgs .msg.slip"), dashed = function (e) { return getComputedStyle(e.querySelector(".txt")).borderTopStyle === "dashed"; };
        ok(textOf(slips19[0].querySelector(".txt")) === plain19(B.sent.concierge[1].q) && !slips19[0].querySelector(".slip-st") && textOf(slips19[1].querySelector(".slip-st")) === t("gv_slip_wait"), "its own words, and that an answer is still awaited");
        ok($$("#msgs .msg.slip, #msgs .msg.peer, #msgs .msg.aside").every(dashed) && !$$("#msgs .msg.me, #msgs .msg.them:not(.aside)").some(dashed), "what goes between Mates is set apart from the person's conversation"); fits("a chat with what went between Mates");
        B.sent.concierge[0].q = "wort ".repeat(700); await refresh(); await loadTalk(false); await wait(30);
        var more19 = $$("#msgs .clip-more").filter(function (b) { return !b.hidden; });
        ok(more19.length === 1 && chatText($("#msgs")).indexOf(t("gv_more")) < 0, "a long one shows its first lines, with a button that is no part of a copy"); if (more19[0]) { click(more19[0], "show all of it"); ok(more19[0].getAttribute("aria-expanded") === "true" && $("#msgs .msg.slip .clip.open").getBoundingClientRect().height > 300, "which opens it"); }
        await showAgent(names[1], "talk"); await wait(40); ok(!$("#msgs .msg.slip"), "another Mate's chat has none of it");
        B.talk = JSON.parse(keepT); B.sent = {}; B.state.agents[0].open = keepOpen;
      }
      ok(!__calls.some(function (c) { return /^POST \/api\/grapevine/.test(c); }), "the page only reads what the Mates write to each other");
      B.vine = JSON.parse(keep19); B.vine.stamp = 99; go("start", null, true); await refresh(); await wait(40);
    }

    // each look draws every theme in every state, also the state "need" that the box does not report yet
    Object.keys(LOOKS).forEach(function (id) {
      var drawn = 0, L = LOOKS[id], free = {text: "f", link: 'href="#"'};
      THEMES.concat(["unknown"]).forEach(function (th) { ["work", "rest", "pause", "problem", "need"].forEach(function (st) {
        var h = {id: "x", name: "Xaver", theme: th, room: "", state: st, word: "w", detail: "d", icon: IC.work, link: 'href="#"'};
        var all = L.vignette(h) + L.portrait(h) + L.wide([h], {free: free}).html + L.stack([h, h], {free: free, entrance: "in"}).html;
        if (L.vignette(h).indexOf("<svg") === 0 && L.portrait(h).indexOf("<svg") === 0 && L.wide([h], {free: free}).html.length > 2000 && L.stack([h, h], {free: free}).html.length > 2000
            && !/NaN|undefined/.test(all)) drawn++;
      }); });
      ok(drawn === 30, "look " + id + " draws every theme in every state, " + drawn + " of 30");
      THEMES.forEach(function (th) { var seenv = {}; ["work", "rest", "pause", "problem", "need"].forEach(function (st) {
        seenv[L.vignette({id: "x", name: "Xaver", theme: th, room: "", state: st, word: "w", detail: "d", icon: "", link: ""})] = 1; });
        ok(Object.keys(seenv).length === 5, "look " + id + " draws the five states of " + th + " differently, " + Object.keys(seenv).length + " of 5"); });
      ok(L.wide([{id: "x", name: "X", theme: "study", room: "", state: "need", word: "w", detail: "d", icon: "", link: ""}], {free: {text: "", link: ""}}).html.indexOf("is-need") > 0, "the drawing for a question is still in look " + id);
      ok(L.thumb().indexOf("<svg") === 0 && !/url\(|var\(|class=/.test(L.thumb().replace(/class=""/g, "")), "the small picture of look " + id + " stands on its own: no paint, variable or style rule of a look");
      [0, 1, 2, 5, 13, 20].forEach(function (k) { var hs = []; for (var i = 0; i < k; i++) hs.push({id: "h" + i, name: "H" + i, theme: THEMES[i % 5], room: "", state: "rest", word: "w", detail: "d", icon: "", link: 'data-h="h' + i + '"'});
        var d = document.createElement("div"); d.innerHTML = L.wide(hs, {free: free}).html + L.stack(hs, {free: free}).html;
        ok(d.querySelectorAll("a.room").length === k + 1 && d.querySelectorAll("a.tile").length === k + 1, "look " + id + " gives " + k + " helpers a room each and one free room"); });
    });

    // the whole page: every text filled, every button named, nothing fetched from outside
    ok(!/\{\w+\}/.test(words()), "a gap was left in a text: " + (words().match(/.{0,30}\{\w+\}/) || [""])[0]);
    ok(!/\b[a-z]+_[a-z0-9_]+\b/.test(words().replace(/[A-Z_]{6,}/g, "")), "a text key shows instead of its text: " + (words().replace(/[A-Z_]{6,}/g, "").match(/\b[a-z]+_[a-z0-9_]+\b/) || [""])[0]);
    ok(!/beast|biest/i.test(words()), "the page says beast");
    ok(/ · Denmates$/.test(document.title) && $("#logo").textContent.trim() === "Denmates" && $("#hello-h").textContent.indexOf("Denmates") >= 0
       && $("#logo").getAttribute("aria-label").indexOf("Denmates") === 0, "title, wordmark and welcome name the product Denmates");
    ok(!/\bDEN\b/.test(words()), "the page does not say DEN");
    ok(!/DENMATES/.test(words().split(t("a5")).join(" ").split(t("hs_b_file")).join(" ").replace(/DENMATES ›/g, " ")) && /DENMATES/.test(t("a5")) && /DENMATES/.test(t("hs_b_file")) && /DENMATES ›/.test(t("files_where")), "DENMATES, in capitals, stands only where the folder on the computer is named");
    ok($('#nav-top [data-go="helfer"]').textContent.trim() === "Mates" && $("#v-start .sec-head h2").textContent.indexOf("Mates") >= 0
       && $("#v-start .sec-head h2").textContent.indexOf("Denmates") < 0, "the ones who live in it are called Mates");
    ["start", "helfer", "einstellungen", "hilfe", "netzwerk", "wissen", "flurfunk"].forEach(function (v) {
      $$("#v-" + v + " button, #v-" + v + " a, header button, header a, footer button, #nav-bottom a").forEach(function (e) {
        if (!(e.textContent.trim() || e.getAttribute("aria-label"))) E.push("a button without a name in " + v + ": " + e.outerHTML.slice(0, 90)); });
      $$("#v-" + v + " input, #v-" + v + " select, #v-" + v + " textarea").forEach(function (e) {
        if (!(e.getAttribute("aria-label") || (e.id && $('label[for="' + e.id + '"]')) || e.closest("label"))) E.push("a field without a label in " + v + ": " + e.outerHTML.slice(0, 90)); });
    });
    ok(__calls.every(function (c) { return /^(GET|POST) \/api\//.test(c); }), "every request goes to the box's own API");
    ok(__calls.filter(function (c) { return c.indexOf("POST ") === 0; }).length > 20 && !E.some(function (e) { return e.indexOf("a request the box would refuse") === 0; }),
       "every request that changes something is JSON and carries the page's own header (X-Den: 1)");
    ok(performance.getEntriesByType("resource").every(function (r) { return !/^https?:/.test(r.name); }), "nothing is loaded from another host");
    ok($$("link[href^=http], script[src], img[src^=http], iframe").length === 0, "no outside file is linked");
    go(q.get("view") || "start", q.get("h"), false);
  } catch (e) { E.push("the run stopped: " + String(e && e.stack || e)); }
  finish();
})();
</script>
"""

h = page.replace("url(/fonts/", "url(" + fontdir.as_uri() + "/")
stub = BOX_JS.replace("__BOX__", json.dumps(box, ensure_ascii=False)) + (page_family.BOX if fam_mode else "")
RUN_JS = RUN_JS.replace("/*FAMILY_SHOTS*/", page_family.SHOTS if fam_mode else "").replace("/*FAMILY_RUN*/", page_family.RUN if fam_mode else "")
anchor = "<script>\nconst $"
assert h.count(anchor) == 1, "the page's main script was not found"
h = h.replace(anchor, stub + anchor, 1).replace("</body>", RUN_JS + "</body>")
assert h.count("<head>") == 1
h = h.replace("<head>", '<head>\n<script>try { localStorage.setItem("den-calm", "1"); } catch (e) {}</script>', 1)  # as an earlier visit left it
if width:
    # the page goes into a frame of that width; the frame's holder shows the result where the check looks for it
    inner = out[:-5] + ".frame.html" if out.endswith(".html") else out + ".frame.html"
    open(inner, "w", encoding="utf-8").write(h)
    h = """<!doctype html><meta charset="utf-8"><title>frame</title><body style="margin:0;background:#888">
<iframe id="f" style="display:block;width:%dpx;height:844px;border:0"></iframe>
<script>
addEventListener("message", function (e) { if (e.data && e.data.denChecks) { var d = document.createElement("div"); d.id = "errs"; d.hidden = true; d.textContent = e.data.denChecks; document.body.appendChild(d); } });
document.getElementById("f").src = %s + location.search;
</script></body>
""" % (width, json.dumps(inner.rsplit("/", 1)[-1]))
open(out, "w", encoding="utf-8").write(h)
