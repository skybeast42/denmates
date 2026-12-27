# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""A family for tests/page_stub.py (--family=...): the pretend box's persons and Mates, how it answers for them, and the
exercise of all that the page has for a family (ticket 29, part 3).

  --family=admin   Tom, who looks after the box: he sees everything
  --family=grown   Anna, a grown-up who sees the whole burrow
  --family=child   Mia, a child: her own burrow and the family's planner, the picture and the conversation on one page
  --family=door    nobody has signed in on this device: "who are you?"
  --family=new     a box with one person that becomes a family
  --family-old     beside one of them: the box answers as before part 2b (server/API.md alone): no wishes, no word on who talks
                   to whom or who wrote, and what the Mates know has one level and is the admin's

The Mates of the family are the first of MATES, as many as asked for (0 to 11, default 9). The pretend box answers as
server/API.md and server/API.md say, and notes it as a fault when the page asks for something that the person at this
device may not have. shot=<name> and the views of the page's own (?view=familie, ?view=tuer&h=@Anna/reisen) as in page_stub.py;
shots of its own: pin (the PIN half typed), pinwrong, pinwait, setup, moving, famadd, newpin, famout, wish (also ?view=familie),
note (a note of what the Mates know, open), notemore (one about to go to one Mate), planner, inmia (the admin in somebody
else's conversation), who=p3 on ?view=familie the person shown.
"""
L4 = ("de", "en", "fr", "es")

# who, name, kind, place, admin
PERSONS = {"p0": {"name": {"de": "Familie", "en": "Family", "fr": "Famille", "es": "Familia"}, "kind": "family", "place": "@Familie"},
           "p1": {"name": "Tom", "kind": "adult", "place": "@Tom", "admin": True, "pin": "1111"},
           "p2": {"name": "Anna", "kind": "adult", "place": "@Anna", "pin": "2222"},
           "p3": {"name": "Mia", "kind": "child", "place": "@Mia", "pin": "333333", "models": ["claude:sonnet", "vibe:mistral-5-0-flash"], "new": "ask",
                  "words": {"de": "Hilf bei den Hausaufgaben, aber löse sie nicht für sie. Keine Gruselgeschichten. Geht es um Krankheit oder Streit, sag ihr, sie soll zu uns kommen.",
                            "en": "Help with homework, but do not solve it for her. No scary stories. If it is about illness or a quarrel, tell her to come to us.",
                            "fr": "Aide pour les devoirs, mais ne les fais pas à sa place. Pas d'histoires qui font peur. S'il est question de maladie ou de dispute, dis-lui de venir nous voir.",
                            "es": "Ayuda con los deberes, pero no se los hagas. Nada de historias de miedo. Si se trata de una enfermedad o de una pelea, dile que venga a vernos."}},
           "p4": {"name": "Ben", "kind": "child", "place": "@Ben", "pin": "4444", "new": 3, "doors": "none"}}
FRAME = {"models": ([], []), "internet": (True, False), "signin": ("box", "box"), "sees": ("all", "own"), "doors": ("all", "mine"), "new": ("ask", "ask"), "messages": (0, 40), "words": ("", ""), "short": (False, True), "aloud": (False, True), "play": (0, 30), "play_each": (0, 3)}
# address, door, seen, pages, what else
MATES = [("@Tom/concierge", "all", True, "me", {}), ("@Tom/garten", "all", True, "me", {}), ("@Familie/nutrition", "all", True, "family", {"busy": True, "open": 1, "harness": "vibe"}),
         ("@Anna/reisen", "all", True, "family", {"busy": True, "open": 1, "harness": "claude"}), ("@Mia/schule", "mine", True, "me", {"harness": "claude"}),
         ("@Mia/geschichten", "mine", True, "me", {"harness": "vibe"}), ("@Tom/finanzen", "mine", False, "me", {"busy": True, "open": 1}),
         ("@Ben/tiere", "mine", True, "me", {"busy": True, "open": 1}), ("@Mia/concierge", "mine", True, "me", {}), ("@Anna/concierge", "mine", False, "me", {}), ("@Ben/concierge", "mine", True, "me", {})]
JOBS = {"garten": ("Führt den Kalender für den Gemüsegarten.", "Keeps the calendar for the vegetable garden.", "Tient le calendrier du potager.", "Lleva el calendario del huerto."),
        "reisen": ("Plant Reisen und Ausflüge.", "Plans trips and outings.", "Prépare les voyages et les sorties.", "Planifica viajes y excursiones."),
        "schule": ("Übt mit dir für die Schule.", "Practises with you for school.", "S'exerce avec vous pour l'école.", "Practica contigo para la escuela."),
        "geschichten": ("Erzählt dir Geschichten.", "Tells you stories.", "Vous raconte des histoires.", "Te cuenta historias."),
        "finanzen": ("Behält Rechnungen und Fristen im Blick.", "Keeps an eye on bills and deadlines.", "Surveille les factures et les échéances.", "Vigila las facturas y los plazos."),
        "tiere": ("Weiß alles über Tiere.", "Knows everything about animals.", "Sait tout sur les animaux.", "Lo sabe todo sobre los animales.")}
WISH = {"de": "Einen, der mit mir Englisch übt.", "en": "One that practises English with me.", "fr": "Un qui s'exerce en anglais avec moi.", "es": "Uno que practique inglés conmigo."}
TALK = {"de": [("Was ist 7 mal 8? Ich vergesse das immer.", "Das ist auch die gemeinste Aufgabe im ganzen Einmaleins. Du weißt bestimmt, was 7 mal 7 ist. Und dann noch eine 7 dazu?"), ("49 ... 56!", "Genau. Und ein Trick zum Merken: 5, 6, 7, 8. Denn 56 ist 7 mal 8.")],
        "en": [("What is 7 times 8? I always forget.", "That is the meanest one in the whole table. You surely know what 7 times 7 is. And then one more 7?"), ("49 ... 56!", "Exactly. And a trick to remember it: 5, 6, 7, 8. Because 56 is 7 times 8.")],
        "fr": [("Combien font 7 fois 8 ? J'oublie toujours.", "C'est aussi la plus vache de toute la table. Tu sais sûrement combien font 7 fois 7. Et encore un 7 de plus ?"), ("49 ... 56 !", "Exactement. Et une astuce : 5, 6, 7, 8. Car 56, c'est 7 fois 8.")],
        "es": [("¿Cuánto es 7 por 8? Siempre se me olvida.", "Es la más traicionera de toda la tabla. Seguro que sabes cuánto es 7 por 7. ¿Y otro 7 más?"), ("49 ... ¡56!", "Exacto. Y un truco: 5, 6, 7, 8. Porque 56 es 7 por 8.")]}
PLAN = {"de": [("Mia", "Ich hätte gern Pfannkuchen.", "Pfannkuchen gibt es am Mittwoch, Mia."), ("Anna", "Donnerstag bitte ohne Fleisch.", "Notiert. Donnerstag gibt es Linsensuppe."), ("Tom", "Wer kauft am Samstag ein?", None)],
        "en": [("Mia", "I would like pancakes.", "Pancakes are on Wednesday, Mia."), ("Anna", "No meat on Thursday, please.", "Noted. On Thursday there is lentil soup."), ("Tom", "Who does the shopping on Saturday?", None)],
        "fr": [("Mia", "J'aimerais des crêpes.", "Les crêpes, c'est mercredi, Mia."), ("Anna", "Jeudi sans viande, s'il te plaît.", "C'est noté. Jeudi, soupe de lentilles."), ("Tom", "Qui fait les courses samedi ?", None)],
        "es": [("Mia", "Me gustaría comer tortitas.", "Las tortitas son el miércoles, Mia."), ("Anna", "El jueves sin carne, por favor.", "Apuntado. El jueves hay sopa de lentejas."), ("Tom", "¿Quién hace la compra el sábado?", None)]}
NOTES = {"de": [("all", "@Tom", "Wir sind vier: Tom, Anna, Mia (9) und Ben (6)."), ("all", "@Tom", "Der Hund heißt Bello."), ("all", "@Mia", "Mia isst keinen Fisch."), ("@Anna", "reisen", "Ich arbeite dienstags und donnerstags lang."), ("@Anna", "", "Ich plane eine Überraschung für Mias Geburtstag."), ("@Anna/reisen", "reisen", "Im Flugzeug sitze ich gern am Gang."), ("@Mia", "schule", "Mathe ist am Montag und am Mittwoch."), ("@Mia/geschichten", "", "Igel sind meine Lieblingstiere.")],
         "en": [("all", "@Tom", "There are four of us: Tom, Anna, Mia (9) and Ben (6)."), ("all", "@Tom", "The dog is called Bello."), ("all", "@Mia", "Mia does not eat fish."), ("@Anna", "reisen", "I work late on Tuesdays and Thursdays."), ("@Anna", "", "I am planning a surprise for Mia's birthday."), ("@Anna/reisen", "reisen", "On a plane I like the aisle seat."), ("@Mia", "schule", "Maths is on Monday and Wednesday."), ("@Mia/geschichten", "", "Hedgehogs are my favourite animals.")],
         "fr": [("all", "@Tom", "Nous sommes quatre : Tom, Anna, Mia (9 ans) et Ben (6 ans)."), ("all", "@Tom", "Le chien s'appelle Bello."), ("all", "@Mia", "Mia ne mange pas de poisson."), ("@Anna", "reisen", "Je travaille tard le mardi et le jeudi."), ("@Anna", "", "Je prépare une surprise pour l'anniversaire de Mia."), ("@Anna/reisen", "reisen", "En avion, j'aime être côté couloir."), ("@Mia", "schule", "Les maths, c'est lundi et mercredi."), ("@Mia/geschichten", "", "Les hérissons sont mes animaux préférés.")],
         "es": [("all", "@Tom", "Somos cuatro: Tom, Anna, Mia (9) y Ben (6)."), ("all", "@Tom", "El perro se llama Bello."), ("all", "@Mia", "Mia no come pescado."), ("@Anna", "reisen", "Los martes y jueves trabajo hasta tarde."), ("@Anna", "", "Preparo una sorpresa para el cumpleaños de Mia."), ("@Anna/reisen", "reisen", "En el avión me gusta el pasillo."), ("@Mia", "schule", "Las mates son el lunes y el miércoles."), ("@Mia/geschichten", "", "Los erizos son mis animales favoritos.")]}


def family(mode, code, count, old, state, look):
    code = code if code in ("en", "de", "fr", "es") else "en"     # what people wrote is made up in four languages
    """The facts of the pretend family box; the script below answers from them."""
    pick = lambda v: v.get(code, v["en"]) if isinstance(v, dict) else v     # what people wrote: made up in four languages, English for a further one
    persons = {}
    for who, p in PERSONS.items():
        persons[who] = {"admin": False, **{k: v[p["kind"] == "child"] for k, v in FRAME.items()}, **{k: pick(v) for k, v in p.items()}, "used": {"p3": 12, "p4": 7}.get(who, 0)}
    agents = []
    for name, door, seen, pages, more in MATES[:count]:
        base = name.split("/")[1]
        agents.append({"name": name, "job": JOBS[base][L4.index(code)] if base in JOBS else "First.", "busy": False, "loop": True, "harness": "opencode", "open": 0, "last": None, "mine": None,
                       "session": {"context_tokens": None, "window": None, "limit": None, "runs": None}, "door": door, "seen": seen, "pages": pages, **more})
    talk = {"@Mia/schule": [{"id": f"s{i}", "q": q, "a": a, "ask": None, "from": None, "re": None, "at": 1000 + i, "done": 1001 + i} for i, (q, a) in enumerate(TALK[code])],
            "@Familie/nutrition": [{"id": f"n{i}", "q": q, "a": a, "ask": None, "from": None, "re": None, "at": 1000 + i, "done": a and 1001 + i, **({} if old else {"by": by})} for i, (by, q, a) in enumerate(PLAN[code])]}
    if not old:
        talk["@Mia/concierge"] = [{"id": "w1", "q": WISH[code], "a": "Ich frage Tom.", "ask": None, "from": None, "re": None, "at": 900, "done": 901},
                                  {"id": "w2", "q": "Tom has said no: there is no new Mate kino.", "a": None, "ask": None, "from": "box", "re": None, "at": 902, "done": None, "wish": "kino", "yes": False}]
    wishes = [] if old else [{"id": "a1b2", "who": "p3", "name": "englisch", "harness": "opencode", "job": WISH[code], "at": "2026-12-26T09:00:00+00:00"}]
    notes = [{"id": f"k{i}", "level": lv, "who": by, "text": text, "when": f"2026-12-{20 + i}"} for i, (lv, by, text) in enumerate(NOTES[code])]
    if old:
        notes = [n for n in notes if n["level"] == "all"]
    return {"mode": mode, "old": old, "me": {"admin": "p1", "grown": "p2", "child": "p3"}.get(mode, ""), "persons": persons, "agents": agents, "talk": talk, "wishes": wishes, "notes": notes, "stamp": 1, "out": [], "left": [], "look": look,
            "tries": {}, "single": mode == "new", "own": {who: {"language": state["settings"]["language"], "look": look} for who in persons}, "resting": []}


BOX = r"""
<script>
// The pretend box of a family: it answers before the one for a single person, and only what the person at this device may have.
(function () {
  var B = window.__box, F = B.family, single = window.fetch; if (!F) return;
  var S0 = B.state, json = function (x, code) { return {code: code || 200, body: x}; }, no = function (e, code, more) { return json(Object.assign({error: e}, more || {}), code || 400); };
  var place = function (n) { return n.split("/")[0]; }, who = function (pl) { return Object.keys(F.persons).find(function (w) { return F.persons[w].place === pl; }); };
  var D = ["none", "mine", "all"], live = function () { return Object.keys(F.persons).filter(function (w) { return !F.persons[w].gone; }); };
  F.earlier = {}; var kept = function (n) { return F.earlier[n] || []; };   // what stood in a child's window before
  F.find = function (n) { return F.agents.find(function (a) { return a.name === n; }); };
  F.door = function (a) { return D[Math.min(D.indexOf(a.door), D.indexOf(F.persons[who(place(a.name))].doors))]; };
  F.common = function (n) { return place(n) === F.persons.p0.place; };
  F.talks = function (a) { var d = F.door(a); return F.agents.filter(function (b) { var e = F.door(b), same = place(b.name) === place(a.name);
    return b !== a && d !== "none" && e !== "none" && (same || d === "all" && e === "all") && (same || F.common(b.name) || b.seen || e === "all"); }).map(function (b) { return b.name; }); };
  var fault = function (x) { window.__err.push("in a family: " + x); };
  var frameKeys = ["models", "internet", "signin", "sees", "doors", "new", "messages", "words", "short", "aloud", "play", "play_each"];
  var fits = {models: function (v) { return Array.isArray(v) && v.every(function (m) { return /^(claude|vibe|opencode):[^\s]*$/.test(m); }); }, internet: function (v) { return typeof v === "boolean"; }, "short": function (v) { return typeof v === "boolean"; }, aloud: function (v) { return typeof v === "boolean"; }, play: function (v) { return Number.isInteger(v) && v >= 0 && v <= 1440; }, play_each: function (v) { return Number.isInteger(v) && v >= 0 && v <= 1440; }, signin: function (v) { return v === "box" || v === "own"; }, sees: function (v) { return v === "all" || v === "own"; },
    doors: function (v) { return D.indexOf(v) >= 0; }, "new": function (v) { return v === "no" || v === "ask" || Number.isInteger(v) && v > 0 && v <= 100; }, messages: function (v) { return Number.isInteger(v) && v >= 0 && v <= 10000; }, words: function (v) { return typeof v === "string" && v.length <= 4000; }};
  var view = function (more) { var P = {}; live().forEach(function (w) { var p = F.persons[w]; P[w] = {name: p.name, kind: p.kind, admin: !!p.admin, place: p.place, pin: !!p.pin}; frameKeys.forEach(function (k) { P[w][k] = p[k]; }); if (!F.old) P[w].used = p.used; });
    return Object.assign({persons: P, out: F.out, left: F.left}, more || {}); };
  F.state = function () {   // as state_of in server/den.py, and for the admin the whole of the box
    var p = F.persons[F.me], own = p.place, common = F.persons.p0.place, keepA = S0.agents; S0.agents = F.agents; B.rule(); S0.agents = keepA;
    F.agents.forEach(function (a) { if (!F.old) { a.common = F.common(a.name); a.instead = null; a.talks = F.talks(a); } });
    var me = {who: F.me, name: p.name, kind: p.kind, admin: !!p.admin, place: own}; ["models", "internet", "sees", "doors", "new", "messages", "aloud", "play", "play_each"].forEach(function (k) { me[k] = p[k]; }); me.keeps = 60; if (!F.old) me.used = p.used;
    var signs = live().filter(function (w) { return w === F.me || p.admin || p.sees === "all" || !F.old && F.persons[w].kind === "family"; }).map(function (w) { var q = F.persons[w]; return {who: w, name: q.name, kind: q.kind, place: q.place}; });
    var sets = F.own[F.me], wishes = F.wishes.filter(function (w) { return p.admin || w.who === F.me; }), more = F.old ? {} : {wishes: wishes, know: {stamp: String(F.stamp)}};
    if (p.admin) return Object.assign({}, S0, {agents: F.agents.filter(function (a) { return !!who(place(a.name)) && !F.persons[who(place(a.name))].gone; }), retired: F.resting, settings: Object.assign({}, S0.settings, sets), me: me, reads: [], persons: signs, others: [], grapevine: {stamp: "1", fresh: F.fresh || [], max_hops: 6}}, F.old ? {know: {count: F.notes.length, stamp: String(F.stamp)}} : more);
    var some = F.agents.filter(function (a) { return place(a.name) === own || !F.old && place(a.name) === common; }).map(function (a) { var x = {}; ["name", "harness", "loop", "job", "moving", "open", "busy", "state", "hold", "until", "model", "mine", "question", "now", "session", "door", "seen", "pages", "common", "instead", "talks"].forEach(function (k) { if (k in a) x[k] = a[k]; }); if (a.common) x.talks = []; x.last = a.last; return x; });
    var others = p.sees !== "all" ? [] : F.agents.filter(function (a) { return place(a.name) !== own && (F.old || !F.common(a.name)) && (a.seen || F.door(a) === "all"); }).map(function (a) { return {name: a.name, works: !!a.busy}; });
    var may = function (h, m) { return !p.models.length || p.models.indexOf(h + ":" + m) >= 0; }, M = {}, lists = {claude: S0.models.claude.list, vibe: S0.models.vibe.list, opencode: S0.opencode.models};
    Object.keys(lists).forEach(function (h) { M[h] = {title: S0.harnesses[h].title, list: [""].concat(lists[h]).filter(function (m) { return may(h, m); })}; if (h === "claude") M[h].names = S0.models.claude.names; });
    return Object.assign({me: me, reads: live().filter(function (w) { return F.persons[w].admin; }).map(function (w) { return F.persons[w].name; }), persons: signs, others: others, settings: sets, version: S0.version, keeper: "concierge", min_window: 200000,
      skills: {box: S0.skills.box}, agents: some, retired: F.resting.filter(function (r) { return place(r.name) === own; }), grapevine: {stamp: "1", fresh: F.fresh || [], max_hops: 6}, models: M}, more);
  };
  var noted = function (whose, more) { var p = F.persons[whose], asks = F.persons[F.me], mates = F.agents.filter(function (a) { return place(a.name) === p.place; }).map(function (a) { return a.name; });
    if (F.old) return Object.assign({entries: F.notes.map(function (e) { return {id: e.id, when: e.when, who: e.who[0] === "@" ? "" : e.who, text: e.text}; }), left_out: 0, where: ["_household", "about.md"], max: 300, stamp: String(F.stamp)}, more || {});
    return Object.assign({entries: F.notes.filter(function (e) { return e.level === "all" || e.level === p.place || mates.indexOf(e.level) >= 0; }).map(function (e) { var lv = e.level === p.place ? "mine" : e.level;
      return {id: lv + "/" + e.id, level: lv, who: e.who, text: e.text, when: e.when, can: lv !== "all" || !!asks.admin || e.who === asks.place}; }), left_out: 0, where: [p.place, "_household", "about.md"], max: 300, stamp: String(F.stamp), who: whose}, more || {}); };
  function route(method, path, query, body) {
    var m, me = F.persons[F.me], admin = me && me.admin;
    if (path === "/api/who") return json({persons: live().filter(function (w) { return w !== "p0"; }).map(function (w) { return {who: w, name: F.persons[w].name, kind: F.persons[w].kind}; })});
    if (path === "/api/signin") { var t = F.tries[body.who] || {n: 0, until: 0}, p = F.persons[body.who], wait = Math.ceil((t.until - Date.now()) / 1000);
      if (Object.keys(body).sort().join() !== "pin,who") fault("signing in takes who and pin: " + JSON.stringify(Object.keys(body)));
      if (wait > 0) return no("wait", 429, {secs: wait});
      if (!p || p.pin !== body.pin) { t.n++; t.secs = t.n >= 5 ? F.wait || 30 : 0; t.until = Date.now() + t.secs * 1000; F.tries[body.who] = t; return no("pin", 403, {left: Math.max(0, 5 - t.n), secs: t.secs}); }
      F.tries[body.who] = null; F.me = body.who; return json({ok: true}); }
    if (path === "/api/signout") { F.me = ""; return json({ok: true}); }
    if (!me) return no("signin", 401);
    if (path === "/api/state") return json(F.state());
    if (path === "/api/me") { if (Object.keys(body).some(function (k) { return k !== "language" && k !== "look"; })) fault("/api/me takes a language and a look: " + JSON.stringify(body)); Object.assign(F.own[F.me], body); return json({ok: true}); }
    if (path === "/api/settings" && ("language" in body || "look" in body)) fault("in a family language and look go to /api/me");
    if (path.indexOf("/api/family") === 0) {
      if (!admin) { fault("the page asked for the family's page as " + me.name); return no("admin", 403); }
      if (path === "/api/family") return json(view());
      if (path === "/api/family/add") { if (!body.name) return no("name"); if (!/^[0-9]{4,6}$/.test(body.pin || "")) return no("pin"); if (["adult", "child"].indexOf(body.kind) < 0) return no("kind");
        if (live().some(function (w) { return F.persons[w].name.toLowerCase() === body.name.toLowerCase(); })) return no("taken", 409);
        var back = Object.keys(F.persons).find(function (w) { return F.persons[w].gone && F.persons[w].name === body.name; }), id = back || "p" + Object.keys(F.persons).length, child = body.kind === "child";
        if (back) { delete F.persons[back].gone; F.out = F.out.filter(function (o) { return o.who !== back; }); Object.assign(F.persons[back], {kind: body.kind, pin: body.pin}); }
        else { F.persons[id] = {name: body.name, kind: body.kind, place: "@" + body.name, admin: false, pin: body.pin, models: [], internet: !child, signin: "box", sees: child ? "own" : "all", doors: child ? "mine" : "all", "new": "ask", messages: child ? 40 : 0, words: "", used: 0}; F.own[id] = {language: B.want, look: F.look}; }
        return json({ok: true, who: id, left: []}); }
      if (path === "/api/family/wish") { var i = F.wishes.findIndex(function (w) { return w.id === body.id; }); if (F.old) fault("a wish before part 2b"); if (typeof body.yes !== "boolean") return no("what"); if (i < 0) return no("wish", 404); if (F.wishTaken) { F.wishTaken = false; return no("taken", 409); }
        var w = F.wishes.splice(i, 1)[0]; if (body.yes) F.agents.push({name: F.persons[w.who].place + "/" + w.name, job: w.job, busy: false, loop: true, harness: w.harness, open: 0, last: null, mine: null, session: {}, door: "mine", seen: true, pages: "me"}); return json({ok: true}); }
      if ((m = path.match(/^\/api\/family\/(p\d+)\/(change|pin|remove)$/))) { var q = F.persons[m[1]]; if (!q || q.gone) return no("who", 404);
        if (m[2] === "pin") { if (!/^[0-9]{4,6}$/.test(body.pin || "")) return no("pin"); q.pin = body.pin; return json(view({ok: true})); }
        if (m[2] === "remove") { if (q.admin || q.kind === "family") return no("stays", 403); q.gone = true; F.out.push({who: m[1], name: q.name}); return json(view({ok: true})); }
        for (var k in body) { if (k === "name") { if (!body.name) return no("name"); q.name = body.name; continue; } if (k === "kind") { q.kind = body.kind; continue; } if (!fits[k] || !fits[k](body[k])) { fault("a value the frame does not take: " + k + " " + JSON.stringify(body[k])); return no("frame", 400, {which: k}); } q[k] = body[k]; }
        return json(view({ok: true})); }
      return no("not found", 404); }
    if (path === "/api/know") { if (F.old && !admin) return no("admin", 403);
      var whose = method === "GET" ? query.get("who") || F.me : body.who || F.me; if (whose !== F.me && !admin) { fault("somebody else's notes"); return no("admin", 403); }
      if (method === "GET") return json(noted(whose));
      var pl = F.persons[whose].place, real = function (lv) { return lv === "mine" ? pl : lv; }, said = String(body.text || body.add || "").trim(), secret = /sk-[A-Za-z0-9_-]{16,}/.test(said);
      if (F.old && ("level" in body || "to" in body)) fault("a level before part 2b");
      if (secret) return json(noted(whose, {error: "secret"}), 400);
      if ("add" in body) { if (!said) return json(noted(whose, {error: "empty"}), 400); if (!F.old && !body.level) fault("a new note says who knows it"); F.notes.push({id: "x" + F.stamp, level: F.old ? "all" : real(body.level), who: body.level === "all" ? me.place : "", text: said, when: "2026-12-26"}); F.stamp++; return json(noted(whose, {ok: true, added: true})); }
      var id2 = String(body.id).split("/").pop(), e = F.notes.find(function (x) { return x.id === id2; }); if (!e) return json(noted(whose, {error: "gone"}), 409); if (e.level === "all" && !admin && e.who !== me.place) return json(noted(whose, {error: "admin"}), 403);
      if (body.remove) F.notes.splice(F.notes.indexOf(e), 1); else if ("to" in body) { if (body.to !== "all" && body.to !== "mine" && !F.find(body.to)) fault("a note goes to a level that is none: " + body.to); e.level = real(body.to); if (body.to === "all") e.who = me.place; } else e.text = said;
      F.stamp++; return json(noted(whose, {ok: true})); }
    if (path === "/api/shared") { if (F.old && !admin) return no("admin", 403);
      if (method === "GET") return json(F.old ? {items: B.shared.items, where: ["_shared"]} : {items: [{kind: "skill", name: "wochenrueckblick", what: "Fasst die Woche zusammen.", by: "reisen", on: "2026-12-24", level: "mine", can: true}, {kind: "field", name: "balkon", what: "Welche Pflanzen überstehen Frost?", by: "", on: "2026-12-25", level: "all", can: !!admin}], where: [me.place, "_shared"], who: F.me});
      if (!F.old && body.level !== "mine" && body.level !== "all") fault("taking back says from where"); return json({items: [], where: ["_shared"], ok: true}); }
    if (path === "/api/grapevine") return json({exchanges: F.vine || [], more: false, max_hops: 6, stamp: "1"});
    if ((m = path.match(/^\/api\/agents\/(.+)\/(\w+)$/))) { var n = decodeURIComponent(m[1]), a = F.find(n), rest = F.resting.find(function (x) { return x.name === n; }), mine = admin || place(n) === me.place, all = !F.old && F.common(n), act = m[2];
      if (!mine && !(all && (act === "talk" || act === "message")) && !(act === "pages" && a && a.pages === "family")) { fault("the page asked for " + act + " of " + n + " as " + me.name); return no("no such agent", 404); }
      if (act === "restore" && rest) { F.resting.splice(F.resting.indexOf(rest), 1); F.agents.push(rest.was); return json({ok: true}); }
      if (!a) return no("no such agent", 404);
      if (act === "talk") { F.state(); return json(Object.assign({talk: F.talk[n] || [], sent: [], open: [], mate: {state: a.state, hold: a.hold, until: a.until, busy: !!a.busy, open: a.open, now: a.now, question: a.question}}, admin && kept(n).length ? {earlier: kept(n).map(function (x) { return {id: x.id, at: x.at, n: x.n}; })} : {})); }
      if (act === "earlier") { if (!admin) { fault("the page asked for an earlier conversation as " + me.name); return no("admin", 403); } var one = kept(n).find(function (x) { return x.id === query.get("id"); }); return one ? json(one) : no("not found", 404); }
      if (act === "message") { if (!body.text) return no("empty"); if (F.day) { F.day = false; return no("day", 429); } var msg = {id: "m" + window.__calls.length, q: body.text, a: null, ask: null, from: null, re: null, at: Date.now() / 1000}; if (!F.old && F.persons[who(place(n))].place !== me.place) msg.by = me.name; if (F.held) msg.held = true; else a.open++; (F.talk[n] = F.talk[n] || []).push(msg); return json(Object.assign({ok: true, id: msg.id}, F.held ? {held: true} : {})); }
      if (act === "settings") { var f = F.persons[who(place(n))]; if ("door" in body && D.indexOf(body.door) > D.indexOf(f.doors)) { fault("a door further than the frame"); return no("frame", 403, {which: "doors"}); } var nd = body.door || F.door(a); if (body.seen === false && nd === "all") { fault("hiding a Mate that talks to everybody"); return no("seen", 409); }
        if (body.door === "all") a.seen = true; ["door", "seen", "pages"].forEach(function (k) { if (k in body) a[k] = body[k]; }); return json({ok: true, door: a.door, seen: a.seen, pages: a.pages}); }
      if (act === "harness" || act === "model") { var fr = F.persons[who(place(n))].models, h = act === "harness" ? body.harness : a.harness, k2 = h + ":" + (act === "model" ? body.model || "" : ""); if (fr.length && !fr.some(function (x) { return x === k2 || act === "harness" && x.indexOf(h + ":") === 0; })) { fault("a model outside the frame: " + k2); return no("frame", 403, {which: "models"}); } if (act === "harness") { a.harness = h; a.mine = null; } else a.mine = body.model ? {model: body.model, lost: false, small: false} : null; return json({ok: true}); }
      if (act === "start" || act === "stop") { a.loop = act === "start"; return json({ok: true}); }
      if (act === "anew") { if (typeof body.notes !== "boolean") fault("a new conversation says whether the notes go"); if (!admin && me.kind === "child") { if (body.notes) { fault("a child clears its Mate's notes"); return no("admin", 403); } if ((F.talk[n] || []).length) F.earlier[n] = [{id: "20261227T10000" + kept(n).length + "Z-00aa-" + F.talk[n].length, at: 1798365600, n: F.talk[n].length, talk: F.talk[n], sent: []}].concat(kept(n)); }
        if (admin) F.earlier[n] = []; F.talk[n] = []; a.open = 0; a.busy = false; return json({ok: true}); }
      if (act === "retire") { F.agents.splice(F.agents.indexOf(a), 1); F.resting.push(Object.assign({name: n, job: a.job, since: "2026-12-26", moving: null, was: a}, admin ? {earlier: kept(n).length} : {})); return json({ok: true}); }
      if (act === "delete") { if (body.name !== n) { fault("deleting names the Mate by its address"); return no("unsure"); } F.agents.splice(F.agents.indexOf(a), 1); return json({ok: true}); }
      if (act === "files") return json({path: "work", entries: []}); if (act === "pages") return json({pages: n === "@Anna/reisen" || F.common(n) ? [{file: "plan/index.html", folder: "plan", first: true, kind: "page", url: "/m/" + n + "/plan/", title: "Plan"}] : []}); if (act === "skills") return json({skills: S0.skills.box.map(function (x) { return {name: x, from: "box"}; }), fields: []});
      return no("not found", 404); }
    if (!admin && !/^\/api\/(state|who|me)/.test(path)) { fault("the page asked for " + method + " " + path + " as " + me.name); return no("admin", 403); }
    return null; }
  window.fetch = async function (u, opt) {
    var method = (opt && opt.method) || "GET", body = opt && opt.body ? JSON.parse(opt.body) : {}, at = String(u).split("?");
    if (F.single) {   // still a box with one person: the one address of a family is there, and the rest is as in any other
      if (at[0] === "/api/who") { __calls.push("GET " + u); return {ok: false, status: 404, json: async function () { return {error: "not found"}; }}; }
      if (at[0] !== "/api/family/add") return single(u, opt);
      __calls.push("POST " + u + " " + JSON.stringify(body)); if (F.hold) await new Promise(function (r) { setTimeout(r, F.hold); });
      if (F.refuse) { var r0 = F.refuse; F.refuse = null; return {ok: false, status: 409, json: async function () { return r0; }}; }
      F.single = false; F.me = "p1"; ["p2", "p3", "p4"].forEach(function (w) { delete F.persons[w]; }); F.persons.p1.name = body.admin.name; F.persons.p1.place = "@" + body.admin.name; F.persons.p1.pin = body.admin.pin;
      F.persons.p2 = {name: body.name, kind: body.kind, place: "@" + body.name, admin: false, pin: body.pin, models: [], internet: body.kind !== "child", signin: "box", sees: body.kind === "child" ? "own" : "all", doors: body.kind === "child" ? "mine" : "all", "new": "ask", messages: body.kind === "child" ? 40 : 0, words: "", used: 0};
      F.agents = B.state.agents.map(function (a) { return Object.assign({}, a, {name: (a.name === "nutrition" ? "@Familie/" : "@" + body.admin.name + "/") + a.name, door: "all", seen: true, pages: a.name === "nutrition" ? "family" : "me"}); }); F.talk = {}; F.notes = []; F.wishes = [];
      return {ok: true, status: 200, json: async function () { return {ok: true, who: "p2", left: F.leftNow || []}; }}; }
    __calls.push(method + " " + u + (opt && opt.body ? " " + opt.body : ""));
    var hd = (opt && opt.headers) || {}; if (method !== "GET" && (hd["Content-Type"] !== "application/json" || hd["X-Den"] !== "1")) fault("a request the box would refuse: " + method + " " + u);
    var r = route(method, at[0], new URLSearchParams(at[1] || ""), body); if (!r) { __calls.pop(); return single(u, opt); }
    return {ok: r.code < 400, status: r.code, json: async function () { return JSON.parse(JSON.stringify(r.body)); }};
  };
  if (F.mode === "door" || F.mode === "new") F.me = "";
  if (F.mode === "door") try { localStorage.setItem("den-lang", B.code); localStorage.setItem("den-look", B.look); document.documentElement.dataset.look = new URLSearchParams(location.search).get("look") || B.look; } catch (e) {}   // as this device was left
})();
</script>
"""

SHOTS = r"""
      if (B.family) {   // the family's own (tests/page_family.py)
        var F = B.family, viewS = q.get("view"), hS = q.get("h"); await document.fonts.ready;
        if (F.mode === "door") { await wait(120); if (shot !== "1") { click($('#who [data-door="p3"]'), "a door"); await wait(30); ["3", "3"].forEach(function (d) { click($('#who [data-digit="' + d + '"]'), d); });
          if (shot === "pinwrong" || shot === "pinwait") { if (shot === "pinwait") F.tries.p3 = {n: 4, until: 0}; ["1", "1"].forEach(function (d) { click($('#who [data-digit="' + d + '"]'), d); }); click($('#who [data-act="pingo"]'), "done"); await wait(80); } } }
        if (q.get("set")) { q.get("set").split(",").forEach(function (x) { var y = x.split(":"); F.find(y[0])[y[1]] = y[2] === "false" ? false : y[2]; }); await refresh(); await wait(80); }   // set=@Mia/schule:door:none
        if (shot === "setup" || shot === "moving") { go("einrichten", null, false); await wait(60); $("#su-you").value = "Tom"; $("#su-name").value = "Mia"; $("#su-youpin").value = "1111"; $("#su-pin").value = "3333"; if (shot === "moving") { F.hold = 1e7; $("#su-form").requestSubmit(); await wait(80); } }
        if (viewS === "familie" && F.me === "p1") { await wait(60); if (q.get("who")) { famPick(q.get("who")); await wait(30); } if (shot === "famadd") famAddForm("Ben"); if (shot === "newpin") askPin(); if (shot === "famout") askOut(); if (shot === "famdone") { FV.done = {who: FV.who, left: []}; renderFamilie(true); } await wait(40); if (document.activeElement) document.activeElement.blur(); }
        if (viewS === "tuer") { go("tuer", hS, false); await wait(60); }
        if (shot === "note" || shot === "notemore") { go("wissen", null, false); await wait(120); var nS = $$("#know3 [data-fkopen]").filter(function (e) { return e.dataset.fkopen.indexOf("mine/") === 0; }).pop(); click(nS, "a note"); await wait(30); if (shot === "notemore") click($('#know3 [data-fkto="one"]'), "only one"); if (document.activeElement) document.activeElement.blur(); }
        if (shot === "planner") { await showAgent("@Familie/nutrition", "talk"); await wait(120); }
        if (shot === "inmia") { await showAgent("@Mia/schule", "talk"); await wait(120); }
        if (shot === "wishtalk") { await showAgent("@Mia/concierge", "talk"); await wait(120); }
        if (shot === "memenu") { click($("#fam-chip .mechip"), "who is here"); await wait(40); }
        if (shot === "famhelp") { go("hilfe", null, false); await wait(60); }
        if (viewS === "helfer" && hS) { await showAgent(hS, "talk"); await wait(120); }
        await wait(60);
      }
"""

RUN = r"""
    if (B.family) {
      var F = B.family, T0 = function (e) { return e ? e.textContent.replace(/\s+/g, " ").trim() : ""; }, seenAll = function (s) { return $$(s).filter(seen); }, lookIs = function () { return document.documentElement.dataset.look; };
      var said = function (method, path) { var c = __calls.filter(function (x) { return x.indexOf(method + " " + path) === 0; }).pop(); return c ? c.slice(c.indexOf(" {") + 1) : ""; };
      var kept39 = function (n) { return F.earlier[n] || []; };
      var press = function (s, what) { var e = typeof s === "string" ? $(s) : s; ok(!!e && !e.disabled, "there to press: " + (what || s)); if (e) e.click(); return wait(70); };
      var names_ = function (what) {   // every control that can be seen has a name, and shows when the keyboard is on it
        $$("header button, header a, main button, main a, #who button, #nav-bottom a, .dlg button, main input, main select, main textarea, .dlg input").filter(seen).forEach(function (e) { n++;
          var name = e.getAttribute("aria-label") || e.textContent.trim() || (e.id && $('label[for="' + e.id + '"]') ? T0($('label[for="' + e.id + '"]')) : "") || (e.closest("label") ? T0(e.closest("label")) : "");
          if (!name) E.push(what + ": a control without a name: " + e.outerHTML.slice(0, 110)); });
        var bad = (words() + " " + T0($("#who"))).match(/.{0,24}\{\w+\}|\bfm_\w+|undefined|\bNaN\b|\[object/); ok(!bad, what + ": a gap or a key shows: " + bad);
        ok(!/@(Tom|Mia|Anna|Ben|Familie)/.test(["header", "main", "#who"].map(function (s) { return T0($(s)); }).join(" ").replace(/DENMATES ›[^.]*/g, "")), what + ": an address shows as it is");
        ok(!/child-?safe|kindersicher|\bfilter|\bsandbox|wächter|wacht über/i.test(words()), what + ": says what it is not");
      };
      var both = async function (what, more) {   // in both looks, measured
        for (var i = 0; i < 2; i++) { fits(what + ", look " + lookIs()); names_(what + ", look " + lookIs()); if (more) await more(); if (!i) { F.own[F.me] = Object.assign({}, F.own[F.me], {look: lookIs() === "c" ? "d" : "c"}); await refresh(); await wait(80); } }
        F.own[F.me].look = B.look; await refresh(); await wait(60); };
      var signedIn = async function (who_, pin) { await press('#who [data-door="' + who_ + '"]', "the door of " + who_); for (var i = 0; i < pin.length; i++) await press('#who [data-digit="' + pin[i] + '"]', "key " + pin[i]); await press('#who [data-act="pingo"]', "done"); await wait(150); };
      var pic = function () { return seenAll(".scene")[0]; };
      // the picture: every Mate this person sees has a room, the own ones and the family's are ways, the others' are closed; words do not cover each other
      var picture = function (what) {
        var P = pic(), open = $$('.scene:not([hidden]) a[data-h]').filter(function (a) { return P.contains(a) && !a.classList.contains("empty"); }), shut = [].slice.call(P.querySelectorAll(".shut"));
        ok(open.length === S.agents.length && shut.length === S.others.length, what + ": " + S.agents.length + " open rooms and " + S.others.length + " closed doors, found " + open.length + " and " + shut.length);
        ok(shut.every(function (e) { return e.tagName === "SPAN" && !!e.getAttribute("aria-label") && !e.querySelector(".c-memo, .bubble"); }), what + ": a closed door says a name and whether it works, nothing more, and leads nowhere");
        S.others.forEach(function (o) { var e = shut.filter(function (x) { return x.getAttribute("aria-label").indexOf(disp(o.name)) >= 0 && x.getAttribute("aria-label").indexOf(personAt(placeOf(o.name)).name) >= 0; })[0]; ok(!!e, what + ": the closed door of " + o.name); });
        var R = P.getBoundingClientRect(), L = [].slice.call(P.querySelectorAll(".plaque, .c-cap, .c-nm, .c-lab, .c-free")).filter(seen).map(function (e) { return [e.closest(".room, .tile"), e.getBoundingClientRect(), T0(e)]; });
        L.forEach(function (a, i) { n++; if (a[1].left < R.left - 1 || a[1].right > R.right + 1 || a[1].bottom > R.bottom + 1) E.push(what + ": words stick out of the picture: " + a[2]); L.slice(i + 1).forEach(function (b) { if (a[0] !== b[0] && over(a[1], b[1])) E.push(what + ": the words of two rooms cover each other: " + a[2] + " / " + b[2]); }); });
        // a note finds its way between every two that write to each other, and none between two that do not
        S.agents.forEach(function (a, i) { S.agents.forEach(function (b, j) { if (i === j) return; var w = P._way(i, j), t = F.old ? talksOf(a) : F.talks(F.find(a.name)); n++;
          if (!w.pts && t.indexOf(b.name) >= 0 || w.pts && !F.old && (F.door(F.find(a.name)) === "none" || F.door(F.find(b.name)) === "none")) E.push(what + ": the way from " + a.name + " to " + b.name + " is " + (w.pts ? "drawn" : "missing")); if (w.pts && !w.pts.every(function (q) { return isFinite(q[0]) && isFinite(q[1]); })) E.push(what + ": a way with a hole"); }); });
      };
      var readsHere = function (what) { var e = seenAll("#fam-reads, .liest").filter(function (x) { return T0(x).indexOf(t("fm_reads", {name: F.persons.p1.name})) >= 0; })[0]; ok(!!e && parseFloat(getComputedStyle(e).fontSize) >= 15, what + ": it says who can read along, in plain size"); };

      if (F.mode === "new") {
        ok(!S.me && !document.documentElement.classList.contains("fam") && $("#fam-chip").hidden && $("#fam-reads").hidden && $("#fam-wish").hidden && $("#fam-legend").hidden, "a box with one person shows nothing of a family");
        ok($$("#nav-top a").length === 5 && !$('#nav-top [data-go="familie"]') && !$("#help-family"), "its navigation and its help are as before");
        go("hilfe", null, true); await wait(60); ok($$("#help .qa h2").filter(function (h) { return h.textContent === t("q31"); }).length === 1, "its help says that a family can join in");
        go("einstellungen", null, true); await wait(40); ok(!$("#fam-way").hidden && $("#fam-me").hidden && $$("#fam-way button").length === 1, "one quiet way in on the settings page"); fits("the settings with the way in");
        ok(["start", "helfer", "hilfe", "netzwerk", "wissen", "flurfunk"].every(function (v) { return $("#v-" + v).textContent.indexOf(t("fm_setup_h")) < 0; }), "and nowhere else");
        go("familie", null, false); await wait(20); ok(view === "start", "the family's page is not there yet"); go("tuer", null, false); ok(view === "start", "nor a Mate's door");
        go("einstellungen", null, true); await press('#fam-way [data-go="einrichten"]', "set up for the family"); ok(shown() === "v-einrichten" && $("#su-you") && $("#su-name"), "it leads to the page that sets it up"); fits("becoming a family"); names_("becoming a family");
        var P0 = T0($("#v-einrichten")); ["fm_setup_noway", "fm_setup_w1", "fm_setup_w6", "fm_words_1", "fm_words_2"].forEach(function (k) { ok(P0.indexOf(t(k)) >= 0, "it says " + k); }); ok(P0.indexOf(t("fm_setup_w3", {name: "Nutrition"})) >= 0 === S.agents.some(function (a) { return a.name === "nutrition"; }), "and what becomes of the planner");
        var tryIt = async function (you, p1, name, p2, want, what) { $("#su-you").value = you; $("#su-youpin").value = p1; $("#su-name").value = name; $("#su-pin").value = p2; $("#su-form").requestSubmit(); await wait(60); ok(T0($("#su-err")).indexOf(want) >= 0 && !!T0($("#su-err")), what + ": " + T0($("#su-err"))); };
        await tryIt("", "1111", "Mia", "3333", t("fm_err_name"), "no name"); await tryIt("Tom", "11", "Mia", "3333", t("fm_err_pin"), "a short PIN"); await tryIt("Tom", "1111", "tom", "3333", t("fm_err_taken"), "the same name twice"); ok(!called("POST /api/family/add"), "nothing of that goes to the box");
        for (var code_ in {none: 1, closed: 1, link: 1, busy: 1, keeper: 1, running: 1, taken: 1}) { F.refuse = {error: code_, mate: "garten", whose: code_ === "taken" ? "p2" : undefined}; await tryIt("Tom", "1111", "Mia", "3333", code_ === "link" ? t("fm_err_link", {name: "Garten"}) : code_ === "running" ? t("away_busy", {name: "Garten"}) : t("fm_err_" + code_), "refused: " + code_); ok(!$(".dlg") && $("main").inert === false && !S.me, "after " + code_ + " the page is as it was"); }
        await press('[data-act="pinshow"][data-for="su-pin"]', "show the PIN"); ok($("#su-pin").type === "text", "the PIN can be shown"); await press('[data-act="pinshow"][data-for="su-pin"]', "hide it"); ok($("#su-pin").type === "password", "and hidden");
        await press('#su-kind [data-sukind="adult"]', "a grown-up"); ok(setup.kind === "adult", "grown-up chosen"); await press('#su-kind [data-sukind="child"]', "a child");
        F.hold = 300; F.leftNow = []; $("#su-you").value = "Paul"; $("#su-youpin").value = "1111"; $("#su-name").value = "Mia"; $("#su-pin").value = "3333"; $("#su-form").requestSubmit(); await wait(60);
        ok(!!$("#movedlg") && $("main").inert === true && T0($("#movedlg")).indexOf(t("fm_moving_h")) >= 0, "while the box moves house the page waits and says so"); fits("the move"); await refresh(); ok(!!$("#movedlg") && !whoAt, "a look at the box meanwhile changes nothing"); document.dispatchEvent(new KeyboardEvent("keydown", {key: "Escape", bubbles: true})); ok(!!$("#movedlg"), "it is not closed by Escape");
        await wait(500); var sentN = JSON.parse(said("POST", "/api/family/add")); ok(sentN.name === "Mia" && sentN.kind === "child" && sentN.pin === "3333" && sentN.admin.name === "Paul" && sentN.admin.pin === "1111" && Object.keys(sentN).length === 4, "the box is told both names, both PINs and child or grown-up");
        ok(!!S.me && S.me.admin && view === "familie" && !$(".dlg") && document.documentElement.classList.contains("fam"), "then it is a family, this device is the admin's, and its page opens"); ok(T0($("#v-familie .fest.good")).indexOf("Mia") >= 0, "with what the new person does next"); fits("the family's page after the move"); names_("after the move");
        ok($$("#v-einrichten input").every(function (i) { return i.type !== "password" || !i.value; }), "no PIN stays in the page"); go("start", null, true); await wait(80); picture("the new family"); ok(T0($("#hello-h")) === t("fm_hello", {name: "Paul"}), "it greets by name");
        return finish();
      }

      if (F.mode === "door") {
        ok(whoAt && !$("#who").hidden && !seenAll("header, main, #nav-bottom, .chat").length && $$("#who .door").length === 4 && !/Familie|Family|Famille|Familia/.test($$("#who .door").map(T0).join()), "nobody has signed in: a door for each person, not for the family, and nothing else"); fits("who are you"); names_("who are you");
        ok(!called("GET /api/family") && !called("GET /api/agents"), "nothing is asked for that nobody may have");
        await press('#who [data-door="p3"]', "the door of Mia"); ok(!!$("#who .pad") && $('#who [data-door="p3"]').getAttribute("aria-pressed") === "true", "then the PIN by large keys"); fits("the PIN"); names_("the PIN");
        ok($$("#who .pad button").every(function (b) { var r = b.getBoundingClientRect(); return r.height >= 56 && r.width >= 72; }), "each key is large enough for a finger");
        ok($('#who [data-act="pingo"]').disabled, "with no digits it cannot be sent"); for (var d_ = 0; d_ < 7; d_++) { var kd = $('#who [data-digit="1"]'); if (!kd.disabled) kd.click(); } await wait(20); document.dispatchEvent(new KeyboardEvent("keydown", {key: "1", bubbles: true})); ok(whoPin.length === 6 && $$("#pin-dots i.f").length === 6 && $('#who [data-digit="1"]').disabled, "at most six digits, a dot for each"); ok(!/1/.test(T0($("#pin-n")).replace("6", "")) && T0($("#who")).indexOf("111111") < 0, "the digits are not shown");
        await press('#who [data-act="pindel"]', "delete"); ok(whoPin.length === 5, "one taken back"); document.dispatchEvent(new KeyboardEvent("keydown", {key: "Backspace", bubbles: true})); document.dispatchEvent(new KeyboardEvent("keydown", {key: "7", bubbles: true})); ok(whoPin === "11117", "the keys of a keyboard do the same");
        await press('#who [data-act="pingo"]', "done"); ok(whoAt && T0($("#pin-say")) === t("fm_pin_wrong_n", {n: 4}) && whoPin === "", "wrong: how many tries are left, and the field is empty again: " + T0($("#pin-say")));
        F.wait = 2; F.tries.p3 = {n: 4, until: 0}; ["1", "1", "1", "1"].forEach(pinKey); await pinGo(); ok(whoUntil > Date.now() && /\d/.test(T0($("#pin-say"))) && $$("#who .pad button").every(function (b) { return b.disabled; }), "after the fifth the box makes wait: the keys are shut, and it says how long: " + T0($("#pin-say"))); fits("the wait"); pinKey("3"); ok(whoPin === "", "no key counts meanwhile");
        await wait(2600); ok(!whoUntil && !$('#who [data-digit="1"]').disabled, "then they open again"); await refresh(); ok(whoAt && whoPick === "p3", "the look at the box every few seconds leaves the door as it is");
        if (innerWidth < 700) { await press('#who [data-act="pinother"]', "somebody else"); ok(!whoPick && $$("#who .door").filter(seen).length === 4, "back to all doors"); }
        var went = null; leaveTo = function (u) { went = u; }; await signedIn("p3", "333333"); ok(!whoAt && !!S && S.me.who === "p3" && $("#who").hidden && $("#who").innerHTML === "", "the right PIN opens the page"); ok(went === (THEN || null), "and leads to the page that was asked for, only below /m/: " + went);
        ok(kid(), "as that person"); await signOut(); await wait(80); ok(whoAt && !S && T0($("#pin-say")) === t("fm_out_done") && !$("#hlist").innerHTML && !$("#v-helfer").innerHTML && !$("#scene-wide").innerHTML, "signed out: the doors again, and nothing of that person stays in the page");
        await signedIn("p2", "2222"); ok(S.me.who === "p2" && !document.documentElement.classList.contains("kid"), "the next one signs in and is somebody else"); F.me = ""; await refresh(); await wait(120); ok(whoAt && T0($("#pin-say")) === t("fm_out_now"), "a new PIN signs a device out: it says so"); fits("signed out");
        return finish();
      }

      // ----- a person has signed in -----
      ok(!!S.me && S.me.who === F.me && document.documentElement.classList.contains("fam") && !whoAt, "the page knows who is at this device"); go("start", null, true); await wait(80);
      var wide_ = innerWidth >= 700, isKid = F.mode === "child", isBoss = F.mode === "admin", mates = function (pl) { return S.agents.filter(function (a) { return placeOf(a.name) === pl; }); };
      ok(T0($("#hello-h")).indexOf("{") < 0 && T0($("#hello-h")).indexOf(S.me.name) >= 0, "it greets by name: " + T0($("#hello-h")));
      await both("the start page of " + S.me.name, async function () { picture("the picture for " + S.me.name + ", look " + lookIs()); if (!isBoss) readsHere("the start page, look " + lookIs()); });
      if (isKid) {
        ok(document.documentElement.classList.contains("together") === wide_ && (wide_ ? shown() === "v-start,v-helfer" && !!seenAll(".chat").length && !seenAll("header, #nav-bottom").length : shown() === "v-start"), "a child's page: the picture and the conversation on one page where there is room, on a phone one after the other: " + shown());
        ok(document.documentElement.classList.contains("beside") === (wide_ && innerWidth > innerHeight), "side by side where the window is wider than high");
        if (wide_) { var cb = $("#composer").getBoundingClientRect(); ok(scrollY > 0 || cb.bottom <= innerHeight, "a child's field to write in is on the screen without scrolling: " + Math.round(cb.bottom) + " of " + innerHeight); }
        ok(S.persons.every(function (p) { return p.who === F.me || p.kind === "family"; }) && S.others.length === 0 && !seenAll(".hlist, #chips, #fam-legend, .steps, .newcard").length, "only what is theirs"); ok(!!seenAll('#fam-kid [data-act="signout"]').length, "the way out is there");
        await press(pic().querySelector('a[data-h="@Mia/schule"]'), "a room"); ok(cur === "@Mia/schule" && !!seenAll("#msgs").length, "a tap on a room opens its conversation"); readsHere("the conversation of a child"); ok(!seenAll("#hv-info, #files, #skills, #hv-away, #hv-switch").length, "beside it no switches of the box"); fits("a child's conversation"); names_("a child's conversation");
        // read aloud (ticket 42): on for a child. At the planner everybody writes to only the answer to its own message is read
        var L_ = [], say_ = window.aloudSay; ok(!$("#hv-aloud").hidden && $$("#msgs .again").length === LIVE.talk.filter(function (m) { return m.a != null && !(m.from && !m.re && m.from !== "box"); }).length, "a child's conversation has the loudspeakers");
        window.aloudSay = function (n, list) { L_.push(list.map(function (x) { return x.text; }).join()); }; ALOUD.open = true; var LV = LIVE, m_ = function (id, by, from, a) { return {id: id, q: "?", by: by, from: from, a: a, ask: null}; }, P_ = S.persons.find(function (p) { return p.kind === "family"; }).place + "/nutrition", me_ = S.me.name;
        LIVE = {n: P_, mate: null, sent: [], talk: [m_("a", me_, null, "old"), m_("b", "Tom", null, null), m_("c", me_, null, null), m_("d", null, "@Tom/reisen", null)]}; aloudHear(P_); ok(!L_.length, "what stood there is not read");
        LIVE.talk.forEach(function (m) { if (m.a == null) m.a = "new " + m.id; }); aloudHear(P_); aloudHear(P_); ok(L_.join("|") === "new c", "only the answer to its own message, once: " + L_.join("|")); LIVE = LV; window.aloudSay = say_; delete ALOUD.known[P_]; S.me.aloud = false; paintTalk(cur, false); ok($("#hv-aloud").hidden && !$("#msgs .again"), "switched off, the chat shows nothing of it"); S.me.aloud = true; paintTalk(cur, false);
      } else {
        ok(S.me.aloud === false, "a grown-up begins without reading aloud");
        ok($$("#nav-top a").map(function (a) { return a.dataset.go; }).join() === (isBoss ? "start,helfer,familie,einstellungen,hilfe,netzwerk" : "start,helfer,einstellungen,hilfe") && $$("#nav-bottom a").length === (isBoss ? 5 : 4), "the navigation has what this person may open");
        ok($$("#hlist .hcard").length === S.agents.length && $$("#fam-legend .legend3 > div > svg").length === 3, "each Mate has its card, and the picture its legend"); ok(!!$('#fam-legend .hidline') === S.agents.some(function (a) { return a.seen === false; }), "the mark of a Mate the others do not see is explained");
        await press("#fam-chip .mechip", "who is here"); ok(!!$('#fam-chip [data-act="signout"]') && $("#fam-chip .mechip").getAttribute("aria-expanded") === "true", "under the name is the way out"); names_("the menu"); fits("the menu"); document.activeElement.dispatchEvent(new KeyboardEvent("keydown", {key: "Escape", bubbles: true})); await wait(20); ok(!$("#fam-chip .memenu"), "Escape closes it");
      }
      // language and look are this person's own
      await setLook(B.look === "c" ? "d" : "c"); ok(F.own[F.me].look !== B.look && lookIs() !== B.look && F.own.p4.look === B.look, "the look is this person's own"); await setLook(B.look); await setLang(S.settings.language); ok(called('POST /api/me {"language"'), "so is the language");
      // the planner is everybody's
      await showAgent("@Familie/nutrition", "talk"); await wait(80);
      if (F.old && !isBoss) ok(cur !== "@Familie/nutrition", "before part 2b only the admin has it");
      else { ok(T0($("#hv-read")) === t("fm_reads_all"), "the planner says that everybody reads along"); if (!F.old) { var who_ = $$("#msgs .msg.me .who, #msgs .msg.kin .who").map(T0); ok(who_.join() === ["Mia", "Anna", "Tom"].map(function (x) { return x === S.me.name ? t("you") : x; }).join(), "beside each message stands who wrote it: " + who_); }
        $("#say").value = "Suppe?"; await say(cur); await wait(60); ok(T0($$("#msgs .msg.me .who").pop()) === t("you") && T0($$("#msgs .msg.me .txt").pop()) === "Suppe?", "and one's own as one's own"); ok(isBoss || !seenAll("#hv-info select, #hv-info .hactions, #files, #skills, #hv-away").length, "who is not the admin sets nothing for it"); ok(seenAll("#hv-new").length === (isBoss ? 1 : 0), "what everybody writes only the admin can empty"); fits("the planner"); }
      // the day is full
      if (!F.old) { var own_ = mates(S.me.place)[0].name; await showAgent(own_, "talk"); F.held = true; $("#say").value = "Noch eine"; await say(own_); await wait(40); ok(T0($("#msgs .msg.held")).indexOf(t("fm_held")) >= 0, "a message over the day's number waits, and it says so"); F.held = false; F.day = true; $("#say").value = "Und noch eine"; await say(own_); await wait(40); ok(T0($("#saynote")) === t("fm_too_many") && $("#say").value === "Und noch eine", "when no more can wait it says so and keeps the words"); $("#say").value = ""; F.agents.forEach(function (a) { if (a.name === own_) F.talk[own_] = []; }); }
      // a new conversation (ticket 39): for one's own Mate, and for the admin everywhere; what a child empties the admin can read on
      if (!F.old) { var mine39 = mates(S.me.place)[0].name, at39 = Date.now() / 1000, way39 = "POST /api/agents/" + pathOf(mine39) + "/anew"; F.talk[mine39] = [{id: "x39", q: "Hallo", a: "Hallo!", ask: null, from: null, re: null, at: at39}]; F.agents.forEach(function (x) { if (x.name === mine39) x.open = 0; });
        await showAgent(mine39, "talk"); await wait(60); ok(seenAll("#hv-new").length === 1 && $$("#msgs .msg").length === 2, "a new conversation: a button for everybody, for a child too"); fits("a conversation of one's own"); await press("#hv-new", "a new conversation");
        var d39 = $("#newdlg"), p39 = T0($("#newdlg-p")); ok(!!d39 && !!$("#newdlg-notes") === !isKid, "the notes are not a child's to clear, and it is not asked"); ok(isKid ? p39 === t("nt_p_kid", {boss: "Tom", n: 60}) && p39.indexOf("Tom") >= 0 && p39.indexOf("60") >= 0 : p39.indexOf(t("nt_p")) === 0 && p39.indexOf("60") < 0, "a child is told that the admin can still read it, and how long: " + p39); fits("the question before a new conversation"); names_("the question before a new conversation");
        await press('#newdlg [data-act="delcancel"]', "cancel"); ok(!$("#newdlg") && F.talk[mine39].length === 1 && !called(way39), "cancel: nothing happened"); await press("#hv-new", "a new conversation"); await press('#newdlg [data-act="newgo"]', "start anew"); await wait(120);
        ok(said("POST", "/api/agents/" + pathOf(mine39) + "/anew") === '{"notes":false}' && !$("#newdlg") && !$$("#msgs .msg").length, "the window is empty"); ok(kept39(mine39).length === (isKid ? 1 : 0) && !seenAll("#hv-old").length && !LIVE.earlier.length, "the box keeps what stood in a child's, and tells nobody but the admin");
        await showAgent("@Mia/schule", "talk"); await showAgent(mine39, "talk"); await wait(60); ok(T0($("#msgs .empty")) === t("chat_hello", {name: F.persons[F.me].name}), "one's own empty conversation begins with one line of the page: " + T0($("#msgs .empty")));
        if (isBoss) { var M39 = "@Mia/schule", hers = F.talk[M39], old39 = [{id: "o1", q: "Was ist eine Primzahl?", a: "Eine **Zahl**.\n\nwork/bild/a.png", ask: "Willst du mehr?", from: null, re: null, at: 1798000000, done: 1798000010, pics: [{path: "1.png", mark: 1}, {path: null, mark: 1}], shows: [{path: "2.svg", named: "work/bild/a.png", mark: 1}]},
            {id: "o2", q: "Wer mag Suppe?", a: "Ich.", ask: null, from: "@Mia/concierge", re: null, at: 1798000020, done: 1798000030}, {id: "o3", q: "<img src=x onerror=window.__bad=1>", a: null, ask: null, from: null, re: null, at: 1798000040, held: true}, {id: "o4", q: "Mia, wie geht es?", by: "Tom", a: "<b onclick=1>Gut", ask: null, from: null, re: null, at: 1798000050, done: 1798000060}];
          F.earlier[M39] = [{id: "20261227T090000Z-00ab-4", at: 1798362000, n: 4, talk: old39, sent: [{id: "s1", to: "@Mia/concierge", at: 1798000005, q: "Weißt du es?", cut: false, answered: true, hops: 1}]}, {id: "20261220T090000Z-00ac-1", at: 1797757200, n: 1, talk: [], sent: []}];
          F.talk[M39] = []; await showAgent(M39, "talk"); await wait(60); ok(seenAll("#hv-old summary").length === 1 && T0($("#hv-old summary")) === t("old_n", {n: 2}), "above a child's conversation one line for the admin: what stood there before"); ok(seenAll("#hv-new").length === 1, "also an empty window can be emptied of it");
          $("#old-fold").open = true; await wait(60); var rows39 = seenAll('#hv-old [data-act="readold"]').map(T0); ok(rows39.length === 2 && rows39[0].indexOf(when(1798362000000)) === 0 && rows39[0].indexOf(t("old_msg_n", {n: 4})) > 0 && rows39[1].indexOf(t("old_msg_1")) > 0, "when, and how many messages: " + rows39); ok(T0($("#hv-old")).indexOf(t("old_p", {who: "Mia", n: 60})) >= 0, "and how long"); await both("the list of the earlier conversations"); names_("the list of the earlier conversations");
          await refresh(); await wait(80); ok($("#old-fold").open, "it stays open when the page looks again"); await press('#hv-old [data-act="readold"]', "an earlier conversation"); await wait(60); var o39 = $("#olddlg"), m39 = o39 ? [...o39.querySelectorAll(".msg")] : [];
          ok(!!o39 && T0($("#olddlg-h")) === t("old_h", {name: "Schule"}) && T0($("#olddlg-p")) === rows39[0] && m39.length === 9, "one opened: whose, when, and all of it, with what the Mate asked: " + m39.length); ok([...o39.querySelectorAll(".msg .who")].map(T0).join("|") === ["Mia", "Schule → Concierge (Mia)", "Schule", "Concierge (Mia) → Schule", "Schule → Concierge (Mia) (" + t("answer") + ")", "Mia", "Schule", t("you"), "Schule"].join("|"), "each by whom: " + [...o39.querySelectorAll(".msg .who")].map(T0).join("|"));
          ok(!!o39.querySelector(".md strong") && !o39.querySelector("img[onerror],[onclick]") && !window.__bad && T0(o39).indexOf("<img src=x") > 0 && T0(o39).indexOf("a.png") < 0, "words are words, and a Mate's marks are shown as ever"); ok(T0(m39[6]).indexOf(t("old_open")) > 0 && T0(o39).indexOf(t("old_pic")) > 0, "what had no answer, and a picture that was not kept, say so"); ok([...o39.querySelectorAll("a.pic")].map(function (e) { return e.getAttribute("href"); }).join() === ["1.png", "2.svg"].map(function (x) { return "/api/agents/" + pathOf(M39) + "/earlier?id=20261227T090000Z-00ab-4&picture=" + x; }).join(), "the pictures come from what was kept");
          ok(!o39.querySelector("textarea,input,form,[data-act=again],[data-halt],[data-run],.ask") && [...o39.querySelectorAll("button")].filter(seen).length === 1 && document.activeElement === o39.querySelector('[data-act="langclose"]') && $("main").inert, "to read and no more"); fits("an earlier conversation"); names_("an earlier conversation"); await setLook(B.look === "c" ? "d" : "c"); fits("an earlier conversation in the other look"); await setLook(B.look);
          await press('#olddlg [data-act="langclose"]', "close"); ok(!$(".dlg") && document.activeElement && document.activeElement.dataset.act === "readold", "closed, the keyboard is back at its row"); await press($$('#hv-old [data-act="readold"]')[1], "the other"); await wait(50); ok(!!$("#olddlg .msgs"), "the other opens too"); closeDialog(); var gone39 = F.earlier[M39]; F.earlier[M39] = []; await press('#hv-old [data-act="readold"]', "one that is gone meanwhile"); await wait(50); ok(T0($("#olddlg .err")) === t("files_err"), "one that has gone meanwhile: it says so"); closeDialog(); F.earlier[M39] = gone39;
          F.talk[M39] = [{id: "y39", q: "Und die nächste?", a: "Elf.", ask: null, from: null, re: null, at: at39}]; await loadTalk(true); $("#hv-away").open = true; await press('#hv-away [data-act="askdelete"]', "delete"); ok(T0($("#deldlg-p")) === t("del_p", {name: "Schule"}) + " " + t("old_gone"), "the question before deleting says that they go too"); closeDialog(); $("#hv-away").open = false;
          await press("#hv-new", "a new conversation in a child's Mate"); ok(T0($("#newdlg-p")) === t("nt_p") + " " + t("old_gone") && !!$("#newdlg-notes"), "and so does the one before emptying"); fits("the admin's question"); await press('#newdlg [data-act="newgo"]', "start anew"); await wait(120);
          ok(called("POST /api/agents/" + pathOf(M39) + "/anew") && !$("#newdlg") && !$$("#msgs .msg").length && F.talk[M39].length === 0, "the admin empties a child's conversation"); ok(!seenAll("#hv-old, #hv-new").length, "and with it what stood there before"); ok(T0($("#msgs .empty")) === t("chat_empty"), "whoever looks into another's conversation is not greeted"); fits("a child's conversation, emptied"); F.talk[M39] = hers; } }
      // a Mate's door
      var M_ = isKid ? "@Mia/schule" : isBoss ? "@Tom/garten" : "@Anna/reisen"; await showAgent(M_, "talk"); await wait(60); await press(seenAll('[data-go="tuer"]')[0], "whom it talks to"); ok(shown() === "v-tuer" && $$("#v-tuer .opt").length === 3, "its door: three choices, each a picture");
      await both("a Mate's door"); if (!isBoss) readsHere("a Mate's door");
      if (isKid) { ok($('#v-tuer [data-door-to="all"]').disabled && T0($('#v-tuer [data-door-to="all"]')).indexOf(t("fm_door_most", {boss: "Tom"})) >= 0, "no further than the frame, and it says whose word that is"); }
      else { var nowT = $$("#v-tuer .nowtalk .tag.on").map(T0), wantT = (F.old ? talksOf(S.agents.find(function (a) { return a.name === M_; })) : F.talks(F.find(M_))).length; ok(nowT.length === wantT, "with whom it really talks now: " + nowT.join()); ok(!isBoss || $$("#v-tuer .nowtalk .tag:not(.on)").map(T0).join().indexOf("Mia") >= 0, "and whose door is closed"); ok($('#v-tuer [data-mset="seen"]').disabled, "one that talks to all cannot be hidden"); ok(!!$("#v-tuer .passon"), "it says that such a one can pass on what it hears"); }
      await press('#v-tuer [data-door-to="' + (isKid ? "none" : "mine") + '"]', "another door"); await wait(60); ok(F.find(M_).door === (isKid ? "none" : "mine") && $('#v-tuer [data-door-to="' + (isKid ? "none" : "mine") + '"]').getAttribute("aria-pressed") === "true", "it is kept at once"); await press('#v-tuer [data-mset="seen"][data-v="false"]', "the others do not see it"); ok(F.find(M_).seen === false, "now it can be hidden"); await press('#v-tuer [data-mset="pages"][data-v="' + (F.find(M_).pages === "me" ? "family" : "me") + '"]', "who opens its pages");
      go("start", null, true); await wait(80); picture("the picture after the change"); F.find(M_).door = isKid ? "mine" : "all"; F.find(M_).seen = true; await refresh(); await wait(60);
      // what the Mates know
      go("wissen", null, true); await wait(150);
      if (F.old && !isBoss) ok(T0($("#know3")).indexOf(t("fm_know_later")) >= 0 && !$("#hlist .kcard[data-go=wissen]"), "before part 2b nobody but the admin has it, and the page holds");
      else {
        ok($$("#know3 .know3 > .card").length === (F.old ? 1 : 3) && $$("#know3 .nopen").length > 2, "three levels, before part 2b one"); await both("what the Mates know"); if (!isBoss) readsHere("what the Mates know");
        if (!F.old) {
          ok(isBoss || $$("#know3 .know3 > .card")[0].querySelectorAll("div.nopen").length > 0, "a note somebody else wrote for all is not this person's to change"); var note_ = F.notes.filter(function (x) { return x.level.indexOf(S.me.place) === 0; })[0]; if (!note_) { F.notes.push({id: "kz", level: S.me.place, who: "", text: "Probe", when: "2026-12-26"}); F.stamp++; await loadKnow(); await wait(60); note_ = F.notes[F.notes.length - 1]; }
          var row_ = function () { return $$("#know3 [data-fkopen]").filter(function (e) { return e.dataset.fkopen.split("/").pop() === note_.id; })[0]; }; await press(row_(), "a note"); ok($$('#know3 .offen [data-fkto]').length === 3, "it asks who knows this"); fits("a note open"); names_("a note open"); F.stamp++; await refresh(); ok(!!$("#know3 .offen"), "nothing moves under the fingers");
          await press('#know3 [data-fkto="one"]', "only one"); $("#fk-mate").value = mates(S.me.place)[0].name; await press('#know3 [data-act="fkone"]', "pass on"); ok(note_.level === mates(S.me.place)[0].name && T0($("#know3 .fsay")) === t("fm_k_now_one", {name: disp(note_.level)}), "it goes to one Mate alone"); await press(row_(), "the note"); await press('#know3 [data-fkto="all"]', "all"); ok(note_.level === "all" && /"to":"all"/.test(said("POST", "/api/know")), "and to all, which only a person does");
          await press(row_(), "the note"); await press('#know3 [data-act="fkedit"]', "change"); $("#fk-text").value = "sk-abcdefghijklmnop1234"; await press('#know3 [data-act="fksave"]', "save"); ok(T0($("#know3 .offen .err")) === t("know_err_secret") && $("#fk-text").value.indexOf("sk-") === 0, "what looks like a key is refused, the words stay"); $("#fk-text").value = "Probe zwei"; await press('#know3 [data-act="fksave"]', "save"); ok(note_.text === "Probe zwei", "it is changed");
          await press(row_(), "the note"); await press('#know3 [data-act="fkremove"]', "remove"); await press('#know3 [data-act="fkclose"]', "cancel"); ok(F.notes.indexOf(note_) >= 0, "asked once, not removed"); await press(row_(), "the note"); await press('#know3 [data-act="fkremove"]', "remove"); await press('#know3 [data-act="fkgo"]', "remove"); ok(F.notes.indexOf(note_) < 0, "removed");
          await press('#know3 [data-fklevel="mine"]', "mine"); $("#fk-new").value = "Neue Notiz"; $("#fk-add").requestSubmit(); await wait(90); ok(F.notes.some(function (x) { return x.text === "Neue Notiz" && x.level === S.me.place; }) && $("#fk-new").value === "", "a note of one's own, with who knows it");
          if (isBoss) { await press('#know3 [data-fkwho="p3"]', "Mia's"); await wait(80); ok(KNOWN.who === "p3" && T0($("#know3 .know3")).indexOf(t("fm_k_of_h", {of: ofName("Mia")})) >= 0, "the admin sees each person's"); fits("Mia's notes"); await press('#know3 [data-fkwho="p1"]', "one's own"); }
        } }
      // the settings and the help: what is theirs
      go("einstellungen", null, true); await wait(60); ok(!!seenAll('#fam-me [data-act="signout"]').length && $("#fam-way").hidden, "the settings say who one is and have the way out"); ok(isBoss === !!seenAll("#harnesses, #cap, #refresh, #versions").length, "the box's own settings are the admin's alone"); if (!isBoss) readsHere("the settings"); fits("the settings"); names_("the settings");
      go("hilfe", null, true); await wait(60); ok(!!$("#help-family") && isBoss === (T0($("#help-family")).indexOf("den-family") >= 0) && isBoss === !!seenAll("#rep").length && !$$("#help .qa h2").some(function (h) { return h.textContent === t("q31"); }), "the help has a part on the family, and no longer says that one can join in"); fits("the help"); names_("the help");
      if (!isBoss) { ["familie", "netzwerk", "einrichten"].forEach(function (v) { go(v, null, false); ok(view !== v, "there is no way to " + v); }); if (!F.old && !isKid) { go("start", null, true); ok(T0($("#hlist")).indexOf(t("fm_wish_one")) >= 0, "one more Mate is a wish"); }
        var wishR = $$("[data-wish]").filter(seen)[0]; if (!isKid || !wide_) { go("start", null, true); await wait(60); wishR = $$("[data-wish]").filter(seen)[0]; } await press(wishR, "wish for one more"); await wait(120); ok(window.base(cur) === "concierge" || !F.find(S.me.place + "/concierge"), "it leads to the own concierge"); ok(!$("#say") || $("#say").value.indexOf(t("fm_wish_start")) === 0, "with the sentence begun"); if ($("#say")) $("#say").value = ""; }
      if (isKid && !F.old) { go("start", null, true); await wait(60); ok(T0($("#fam-wish")).indexOf(t("fm_wish_wait", {name: "Englisch", boss: "Tom"})) >= 0 && T0(pic()).indexOf(t("fm_wish_mine", {name: "Englisch"})) >= 0, "a wish that waits stands above the picture and in it"); await showAgent("@Mia/concierge", "talk"); await wait(60); ok(T0($("#msgs")).indexOf(t("fm_wish_said_no", {boss: "Tom", name: "Kino"})) >= 0 && T0($("#msgs")).indexOf("Tom has said") < 0, "the answer to one is said in this person's language"); }

      if (isBoss) {
        // somebody else's conversation
        await showAgent("@Mia/schule", "talk"); await wait(80); ok(T0($("#hv-read")).indexOf(t("fm_in_of", {of: ofName("Mia")})) >= 0 && T0($("#hv-read")).indexOf(t("fm_in_by", {name: "Mia"})) >= 0, "in somebody else's it says whose it is and how the admin's words arrive"); ok($$("#msgs .msg.kin .who").every(function (e) { return T0(e) === "Mia"; }) && $$("#msgs .msg.kin").length === 2, "and her words are hers");
        $("#say").value = "Gut gemacht"; await say(cur); await wait(60); ok(T0($$("#msgs .msg .who").filter(function (e) { return e.parentNode.classList.contains(F.old ? "kin" : "me"); }).pop()) === (F.old ? "Mia" : t("you")), "the admin's own words as the box tells them"); ok($$("#hv-info select[data-harness] option").every(function (o) { return ["claude", "vibe"].indexOf(o.value) >= 0; }), "only the programs the frame names"); fits("Mia's conversation for the admin");
        ok($$("#hv-info select[data-mmodel] option").every(function (o) { return !o.value || F.persons.p3.models.indexOf("claude:" + o.value) >= 0; }) && !$('#hv-info select[data-mmodel] option[value=""]') || !F.find("@Mia/schule").mine, "and only its models");
        // wishes
        go("start", null, true); await wait(60);
        if (!F.old) { var W0 = $("#fam-wish .wish"); ok(!!W0 && T0(W0).indexOf("Mia") >= 0 && T0(pic()).indexOf(t("fm_wish_of", {of: ofName("Mia"), name: "Englisch"})) >= 0, "a wish stands above the picture and in it"); fits("a wish"); F.wishTaken = true; await press('#fam-wish [data-act="wishyes"]', "yes"); await wait(80); ok(T0($("#fam-wish .err")) === t("fm_wish_taken"), "what went wrong stands beside it"); await press('#fam-wish [data-act="wishyes"]', "yes"); await wait(100); ok(!!F.find("@Mia/englisch") && !$("#fam-wish .wish"), "yes: the Mate is there"); picture("with the new Mate"); }
        else ok(!$("#fam-wish .wish"), "before part 2b there are no wishes");
        // what the Mates write to each other, by their addresses; a note on its way in the picture
        F.vine = [{id: "@Familie/nutrition/e2", from: "@Mia/concierge", to: "@Mia/schule", at: "2026-12-26T09:10:00+00:00", q: "Wer hilft?", q_cut: false, a: "Ich.", ask: null, a_cut: false, answered: "2026-12-26T09:11:00+00:00", hops: 1, chain: "x2"},
          {id: "@Familie/nutrition/e1", from: "@Anna/reisen", to: "@Familie/nutrition", at: "2026-12-26T09:00:00+00:00", q: "Was essen wir im Zug?", q_cut: false, a: "Brote.", ask: null, a_cut: false, answered: "2026-12-26T09:01:00+00:00", hops: 1, chain: "x1", closed: true}];
        go("flurfunk", null, true); await wait(120); ok(T0($("#vine")).indexOf("Reisen (Anna)") >= 0 && T0($("#vine")).indexOf("Concierge (Mia)") >= 0 && T0($("#vine")).indexOf(t("fm_gv_closed")) >= 0, "what the Mates write to each other names each with its person, and an answer that did not go back"); fits("what the Mates write to each other"); names_("what the Mates write to each other");
        F.fresh = [{id: "@Familie/nutrition/e9", kind: "question", from: "@Tom/garten", to: "@Familie/nutrition", at: "", age: 1}]; go("start", null, true); await refresh(); await wait(120); ok($$(".post .p-go").length === 1 && $$(".post .p-step").length > 0, "a message on its way travels through the picture"); F.fresh = []; POST.clear(); await refresh();
        // somebody whose name looks like a page: it is shown as written
        var old_ = F.persons.p4.name; F.persons.p4.name = '<i onx="1">&"Ben'; await refresh(); await loadFam(); await wait(60);
        for (var v_ of ["start", "familie", "helfer", "wissen", "flurfunk", "hilfe"]) { go(v_, null, true); await wait(90); ok(!$$("[onx]").length, "a name is a name, in " + v_); if (v_ === "familie") ok($$("#v-familie .person b").some(function (e) { return e.textContent === '<i onx="1">&"Ben'; }), "and stands as it was written"); }
        F.persons.p4.name = old_; await refresh(); await loadFam();
        // the page of the family
        go("familie", null, true); await wait(120); await press('#v-familie [data-person="p3"]', "Mia"); await both("the page of the family"); var R3 = F.persons.p3;
        ok($$("#v-familie .person[data-person]").length === 5 && !!$('#v-familie [data-act="famadd"]') && T0($("#v-familie")).indexOf(t("fm_fest_b")) >= 0 && T0($("#v-familie")).indexOf(t("fm_words_1")) >= 0, "who lives here; what the box holds and what the model only follows, and that it can be wrong");
        await press('#v-familie [data-fmodel="opencode:"]', "one more model"); ok(R3.models.indexOf("opencode:") >= 0, "a model more"); await press('#v-familie [data-fmodel=""]', "every model"); ok(R3.models.length === 0, "every model"); await press('#v-familie [data-fmodel="claude:sonnet"]', "one"); ok(R3.models.join() === "claude:sonnet", "one alone"); await press('#v-familie [data-fmodel="claude:sonnet"]', "none"); ok(R3.models.join() === "claude:sonnet" && T0($("#fv-err")) === t("fm_models_one"), "the last one stays, since none would mean every one");
        await press('#v-familie [data-fset="internet"][data-v="true"]', "internet"); ok(R3.internet === true, "internet"); await press('#v-familie [data-fset="sees"][data-v="all"]', "sees all"); ok(R3.sees === "all", "sees the whole"); await press('#v-familie [data-fset="doors"][data-v="none"]', "no doors"); ok(R3.doors === "none", "the doors at most"); await press('#v-familie [data-fset="new"][data-v="n"]', "up to a number"); ok(R3["new"] === 3, "new Mates up to a number"); await press('#v-familie [data-fstep="new"][data-d="1"]', "one more"); ok(R3["new"] === 4, "one more"); await press('#v-familie [data-fset="new"][data-v="no"]', "no new ones"); ok(R3["new"] === "no", "none");
        for (var s_ = 0; s_ < 12; s_++) { var b_ = $('#v-familie [data-fstep="messages"][data-d="-1"]'); if (b_.disabled) break; await press(b_, "fewer"); } ok(R3.messages === 0 && T0($("#v-familie")).indexOf(t("fm_msgs_0")) >= 0, "down to no limit"); await press('#v-familie [data-fstep="messages"][data-d="1"]', "more"); ok(R3.messages === 5, "and up again");
        ok(R3.short === true && T0($("#v-familie")).indexOf(t("fm_short_p", {name: "Mia"})) >= 0, "a child begins with short answers"); await press('#v-familie [data-fset="short"][data-v="false"]', "answers of any length"); ok(R3.short === false && T0($("#v-familie")).indexOf(t("fm_short_p", {name: "Mia"})) < 0, "off"); await press('#v-familie [data-fset="short"][data-v="true"]', "short answers"); ok(R3.short === true, "and on again");
        ok(R3.aloud === true && T0($("#v-familie")).indexOf(t("fm_aloud_p", {name: "Mia"})) >= 0, "to a child answers are read aloud from the start"); await press('#v-familie [data-fset="aloud"][data-v="false"]', "not read aloud"); ok(R3.aloud === false && T0($("#v-familie")).indexOf(t("fm_aloud_p", {name: "Mia"})) < 0, "off"); await press('#v-familie [data-fset="aloud"][data-v="true"]', "read aloud"); ok(R3.aloud === true, "and on again");
        $("#fv-words").value = "Keine Gruselgeschichten."; await press('#v-familie [data-act="famwords"]', "the words"); ok(R3.words === "Keine Gruselgeschichten." && T0($("#fv-say")) === t("saved"), "the admin's own words"); $("#fv-rename").value = "Mia Maria"; await press('#v-familie [data-act="famname"]', "the name"); ok(R3.name === "Mia Maria" && T0($("#v-familie .rh h2")) === "Mia Maria", "another name"); $("#fv-rename").value = "Mia"; await press('#v-familie [data-act="famname"]', "the name");
        await press('#v-familie [data-act="fampin"]', "a new PIN"); ok(!!$("#pindlg") && $("main").inert === true, "a new PIN is asked for by itself"); fits("a new PIN"); $("#np-pin").value = "12"; $("#pindlg form, form.dlg-box").requestSubmit(); await wait(40); ok(T0($("#pindlg-err")) === t("fm_err_pin"), "four to six digits"); $("#np-pin").value = "9999"; $("form.dlg-box").requestSubmit(); await wait(80); ok(R3.pin === "9999" && !$(".dlg"), "kept");
        await press('#v-familie [data-person="p1"]', "the admin"); ok(!$('#v-familie [data-act="famout"]') && !$('#v-familie [data-fset="sees"]') && !$("#fv-words"), "the admin has no limits to set for himself and is not taken out"); fits("the admin's own"); await press('#v-familie [data-person="p0"]', "the family"); ok(!$('#v-familie [data-act="fampin"]') && !$('#v-familie [data-act="famout"]'), "the family itself has no PIN"); fits("the family itself");
        await press('#v-familie [data-act="famadd"]', "add somebody"); fits("adding somebody"); names_("adding somebody"); $("#fv-name").value = "Ben"; $("#fv-pin").value = "5555"; $("#fv-new").requestSubmit(); await wait(60); ok(T0($("#fv-err")) === t("fm_err_taken"), "somebody has that name"); $("#fv-name").value = "Oma"; await press('[data-fvkind="adult"]', "a grown-up"); ok($("#fv-pin").value === "5555" && $("#fv-name").value === "Oma", "what was typed stays"); $("#fv-new").requestSubmit(); await wait(120); ok(Object.keys(F.persons).some(function (w) { return F.persons[w].name === "Oma"; }) && T0($("#v-familie .rh h2")) === "Oma", "somebody new is there");
        await press('#v-familie [data-person="p4"]', "Ben"); await press('#v-familie [data-act="famout"]', "take out"); ok(!!$("#outdlg") && document.activeElement === $("#outdlg [data-act=langclose]"), "asked once, the way back under the finger"); fits("taking somebody out"); $("form.dlg-box").requestSubmit(); await wait(100); ok(F.persons.p4.gone && T0($("#v-familie .person.gone")).indexOf("Ben") >= 0, "taken out, and named as gone"); await press('#v-familie [data-act="famback"]', "bring back"); ok($("#fv-name").value === "Ben", "and brought back under the same name");
        go("start", null, true); await wait(80); picture("the picture with five persons"); fits("five persons");
        // the box's own pages still work; there is no password any more
        go("netzwerk", null, true); await wait(40); ok(!seenAll("#pw").length, "no password for the page in a family"); fits("the network");
        await showAgent("@Tom/garten", "talk"); await wait(60); $("#hv-away").open = true; await press('#hv-away [data-act="retire"]', "retire"); await wait(120); ok(F.resting.length === 1 && T0($("#retired")).indexOf("Garten") >= 0, "a Mate goes into retirement by its address"); await press('#retired [data-act="bringback"]', "bring back"); await wait(100); ok(!F.resting.length, "and comes back");
      }
      ok(__calls.filter(function (c) { return /^POST /.test(c) && !/ \{/.test(c); }).length === 0, "each request that changes something carries its words"); ok(performance.getEntriesByType("resource").every(function (r) { return !/^https?:/.test(r.name); }), "nothing is loaded from another host");
      return finish();
    }
"""
