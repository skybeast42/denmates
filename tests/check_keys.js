// Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
// The page's text table, checked. node tests/check_keys.js server/static/index.html
// 1. Every text key the page uses exists in German, French, Italian, English and Spanish. A key that is an English
//    sentence comes from the server: it needs the four others, English falls back to the key.
// 2. The names stand only in the w_ entries: the product (Denmates) and the ones who live in it (Mate, Mates);
//    the texts say {Denmates}, {Mate}, {Mates}. The everyday word (helpers, Helfer, assistants, aiutanti, ayudantes)
//    stands only in the welcome line. The folder on the person's computer is named DENMATES, in capitals: that
//    word stands only in the texts that name the folder (a5, a11, files_where). "DEN" alone stands nowhere.
// 3. No "beast", no long dashes, the same {gaps} in every language.
// 4. The words only look C shows (keys c_...): a witty line for each theme in each drawing of a Mate (the table
//    POSE names the drawing for each state the box reports), a Latin name for each theme, the scale. A Latin name
//    is the same in all languages. A witty line is one short sentence without a gap or a name: it decorates
//    and says nothing the person must know.
// 5. Every state the box reports (mate_state in den.py) has its word, its drawing and its line in the help.
// 6. The words beside the sign of a Mate at work (keys wk_<theme>_<n>, ticket 15): as many for each theme as the
//    page's table BUSY_N says, each short, without a gap or a name. They decorate like look C's witty lines.
// 7. The switch "Ruhig" is gone (DEC 82): no text of it is left.
// 8. The help shows every question it has a text for (the numbers in renderHelp's two lists), each once.
// 9. A Mate goes into retirement, comes back, or is deleted for good (ticket 24): the three words on the buttons
//    differ from each other in every language; the question before deleting names the Mate and is a question; what
//    it says goes names the Mate too; the help names the archive as the box names it (ARCHIVE in bin/den-away).
// 10. Skills and what a Mate learns (ticket 25): every skill of the box (the folders of template/.agents/skills)
//    has its line in the person's words in every language (sk_box_<name>), and no such line is left without
//    its skill; the same for the own skills of the Mates that ship with the box (sk_own_<mate>_<skill>). The three
//    marks (from the box, its own, for all) differ from each other in every language. What the help gives to type
//    is a whole sentence that needs nothing filled in. The page names the shared folder as the box does (FOLDER in
//    bin/den-skills). The switch for web search has a word for on, for off and for each of the two presses, and
//    its own text and the help's part on looking things up name the five outside search services.
// 11. What the Mates write to each other (ticket 19, 27): as many witty lines as the page's WIT_N says, each with both
//    Mates' names, short, and no two alike in a language; the view's name is each language's own word for the office
//    grapevine; what the help and the empty view give to type is a whole sentence; the number of hand-offs is never
//    written out but comes from the box.
const fs = require("fs");
const page = fs.readFileSync(process.argv[2], "utf8");
const a = page.indexOf("const LANGS"), b = page.indexOf("function translateStatic");
if (a < 0 || b < 0) { console.log("text table not found in the page"); process.exit(1); }
const block = page.slice(a, b) + "module.exports = {D, LANGS, NAMES};";
const m = {exports: {}}; new Function("module", "$", block)(m, () => ({}));
const D = m.exports.D, NAMES = m.exports.NAMES, ALL = ["de", "fr", "it", "en", "es"];
// a key written twice in one language: the later one takes the place of the first without a word (ticket 39, "new_h")
const twice = [];
for (const l of ALL) {
  const from = block.indexOf("\n" + l + ": {"), ends = ALL.map(x => block.indexOf("\n" + x + ": {")).filter(i => i > from), had = new Set();
  if (from < 0) { console.log("the texts of " + l + " were not found"); process.exit(1); }
  for (const x of block.slice(from, ends.length ? Math.min(...ends) : undefined).matchAll(/"((?:[^"\\]|\\.)*)"(\s*:)?/g)) if (x[2]) { if (had.has(x[1])) twice.push(l + " " + x[1]); had.add(x[1]); }
}
const used = new Set();
for (const r of [/\bt\("((?:[^"\\]|\\.)*)"\s*[,)]/g, /\bt\('((?:[^'\\]|\\.)*)'\s*[,)]/g, /data-t[at]?="([^"]*)"/g]) for (const x of page.matchAll(r)) used.add(x[1]);
// keys the page puts together while it runs, and the sentences the server sends
["help_claude", "help_vibe", "help_opencode", "job_concierge", "job_nutrition", "look_c", "look_d",
 "m_strongest", "m_strong", "m_mid", "m_fast", "m_small",
 "m_learns", "m_keeps", "m_trial", "free_note_learns", "free_note_keeps", "free_note_trial",
 "room_door", "room_kitchen", "room_study", "room_garden",
 "svc_follow_1", "svc_follow_n", "mic_start", "mic_stop",
 "mic_err_denied", "mic_err_nomic", "mic_err_net", "mic_err_nospeech", "mic_err_other",
 "Tailscale is not in this box.", "Connect Tailscale first.",
 "The box cannot read its settings (the file settings.json). Until that file is repaired, the page stays closed."].forEach(k => used.add(k));
// a family (ticket 29), and a Mate opened to others in it (ticket 46): their texts have keys of their own (fm_..., op_...), and each one the page's code names counts, also behind a "?"
for (const x of page.slice(b).matchAll(/"((?:fm|op)_\w+)"/g)) used.add(x[1]);
["story", "travel", "money"].forEach(th => used.add("c_latin_" + th));   // the three figures only a family has
// the skills of the box and the own skills of the Mates that ship with it: the page says each in the person's
// words, under a key it puts together from the names the box sends
const boxRoot = require("path").join(require("path").dirname(process.argv[2]), "..", "..");
const skillsOf = d => fs.existsSync(d) ? fs.readdirSync(d).filter(n => fs.existsSync(require("path").join(d, n, "SKILL.md"))).sort() : [];
const BOX_SKILLS = skillsOf(require("path").join(boxRoot, "template", ".agents", "skills")), SHIPPED_SKILLS = [];
const shippedDir = require("path").join(boxRoot, "beasts");
for (const mate of fs.existsSync(shippedDir) ? fs.readdirSync(shippedDir).sort() : [])
  for (const n of skillsOf(require("path").join(shippedDir, mate, ".agents", "skills"))) SHIPPED_SKILLS.push("sk_own_" + mate + "_" + n);
for (const n of BOX_SKILLS) used.add("sk_box_" + n);
for (const k of SHIPPED_SKILLS) used.add(k);
// look C's own words: one for each theme and each state the page knows
const names = (re, pick, what) => { const x = page.match(re); if (!x) { console.log(what + " not found in the page"); process.exit(1); } return [...x[1].matchAll(pick)].map(y => y[1]); };
const THEMES = names(/const THEMES = \[([^\]]*)\]/, /"(\w+)"/g, "the list of themes");
const STATES = names(/const stateWord = \(\) => \(\{([^}]*)\}/, /(\w+):/g, "the list of states");
const POSE = {}; for (const x of (page.match(/const POSE = \{([^}]*)\}/) || ["", ""])[1].matchAll(/(\w+): "(\w+)"/g)) POSE[x[1]] = x[2];
const DRAWN = ["work", "need", "rest", "pause", "problem"];  // the five drawings both looks know
for (const th of THEMES) { used.add("c_latin_" + th); for (const st of DRAWN) used.add("c_wit_" + th + "_" + st); }
// the help's questions: the numbers the page's two lists name (renderHelp)
const ASKED = [...page.matchAll(/\bqa\(\[([\d, ]+)\]\)/g)].flatMap(x => x[1].split(",").map(y => +y.trim()));
for (const i of ASKED) { used.add("q" + i); used.add("a" + i); }
// the words of a Mate at work: the page's table says how many each theme has
const BUSY = {}; for (const x of (page.match(/const BUSY_N = \{([^}]*)\}/) || ["", ""])[1].matchAll(/(\w+): (\d+)/g)) BUSY[x[1]] = +x[2];
for (const th of Object.keys(BUSY)) for (let i = 1; i <= BUSY[th]; i++) used.add("wk_" + th + "_" + i);
// the witty lines above what the Mates write to each other: the page says how many; and the keys it picks by the case
const WIT_N = +(page.match(/const WIT_N = (\d+)/) || [])[1] || 0;
for (let i = 1; i <= WIT_N; i++) used.add("gv_wit_" + i);
["gv_q_rest", "gv_q_gone", "gv_long", "gv_full"].forEach(k => used.add(k));
Object.values(NAMES).forEach(k => used.add(k));
let bad = 0;
const say = (...x) => { console.log(...x); bad++; };
twice.forEach(x => say("a text has two entries, and the later one hides the first:", x));
const CHOICE = m.exports.LANGS.map(x => x[0]).join(), WANTED = "Deutsch,Français,Italiano,English,Español,Nederlands";
if (CHOICE !== WANTED) say("the languages stand in another order than " + WANTED + ":", CHOICE);
if (Object.keys(D).sort().join() !== ALL.slice().sort().join()) say("the text table holds other languages than", ALL.join(), Object.keys(D).join());
for (const [name, code] of m.exports.LANGS) if (name !== "Nederlands" && !D[code]) say("a language to choose that has no texts:", name);
if (THEMES.slice().sort().join() !== Object.keys(BUSY).sort().join() || !(BUSY.plain >= 3)) say("the words of a Mate at work: BUSY_N must name every theme, and at least three general words (plain):", JSON.stringify(BUSY));
// the states: the seven of the box's one rule, each with a word, a drawing and a line in the help
const RULE = ["limit", "wait", "work", "need", "rest", "pause", "problem"];
if (STATES.join() !== RULE.join()) say("the page's state words are not the box's seven states, in the rule's order:", STATES.join());
for (const st of RULE) {
  if (!DRAWN.includes(POSE[st])) say("a state without a drawing in POSE:", st);
  for (const k of ["st_" + st, "l_" + st]) if (!used.has(k)) say("a state the page does not explain:", k);
}
const server = fs.existsSync(require("path").join(require("path").dirname(process.argv[2]), "..", "den.py")) ? fs.readFileSync(require("path").join(require("path").dirname(process.argv[2]), "..", "den.py"), "utf8") : "";
if (server) for (const st of RULE) if (!new RegExp('return "' + st + '"').test(server)) say("the server's rule does not name the state:", st);
for (const k of [...used].sort()) {
  if (k.includes("${")) continue;
  for (const l of ALL) if (!(k in D[l]) && !(l === "en" && k.includes(" "))) say("MISSING", l, JSON.stringify(k));
}
const gaps = v => [...v.matchAll(/\{(\w+)\}/g)].map(x => x[1]);
for (const l of ALL) for (const [k, v] of Object.entries(D[l])) {
  if (!used.has(k)) console.log("unused", l, JSON.stringify(k));
  if (/[\u2014\u2013]/.test(v)) say("DASH", l, k);
  if (/beast|biest/i.test(v)) say("BEAST", l, k);
  const plain = v.replace(/\{\w+\}/g, "");
  const folder = ["a5", "a11", "files_where", "hs_b_file"].includes(k);  // these name the folder, in capitals
  if (!k.startsWith("w_") && /\b(Denmates?|Mates?)\b/i.test(folder ? plain.replace(/\bDENMATES\b/g, "") : plain)) say("NAME outside the w_ entries", l, k);
  if (k !== "lead" && /helper|helfer|assistant|aiutant|assistent|ayudante/i.test(plain)) say("EVERYDAY WORD outside the welcome", l, k);
  if (/\bDEN\b/.test(plain)) say("DEN in a text (the folder is named DENMATES)", l, k);
  if (!folder && /\bDENMATES\b/.test(plain)) say("DENMATES outside the texts that name the folder", l, k);
  if (folder && !/\bDENMATES\b/.test(plain)) say("the folder is not named DENMATES", l, k);
  for (const g of gaps(v)) if (/^[A-Z]/.test(g) && !NAMES[g]) say("UNKNOWN GAP", l, k, g);
  const low = x => gaps(x).filter(g => !NAMES[g]).sort().join(",");
  if (k in D.en && low(v) !== low(D.en[k])) say("GAPS differ from English", l, k);
}
for (const l of ALL) if (!/helper|helfer|assistant|aiutant|assistent|ayudante/i.test(D[l].lead || "")) say("the welcome does not explain the name", l);
for (const l of ALL) for (const [k, v] of Object.entries(D[l])) {
  if (k.startsWith("c_latin_") && v !== D.en[k]) say("a Latin name differs between the languages", l, k);
  if (k.startsWith("c_wit_") && (v.length > 30 || /[{}<>\n]/.test(v) || !/[.!?]$/.test(v))) say("a witty line is one short sentence, at most 30 letters, without a gap", l, k);
  if (k.startsWith("wk_") && (v.length < 4 || v.length > 32 || /[{}<>\n.!?]/.test(v))) say("a word of a Mate at work is a few words, at most 32 letters, without a gap and without a full stop", l, k);
  if (/^calm/.test(k)) say("a text of the switch that is gone", l, k);
}
if (/id="calm"|data-t="calm"/.test(page)) say("the switch is still in the page");
// the help: every question that has a text is shown, once
if (!ASKED.length || new Set(ASKED).size !== ASKED.length) say("the help's lists of questions were not found, or name one twice:", ASKED.join());
for (const k of Object.keys(D.en)) if (/^q\d+$/.test(k) && !ASKED.includes(+k.slice(1))) say("a question the help does not show:", k);
// retiring a Mate, bringing it back, deleting it for good
const path = require("path"), away = path.join(path.dirname(process.argv[2]), "..", "..", "bin", "den-away");
const ARCHIVE = fs.existsSync(away) ? (fs.readFileSync(away, "utf8").match(/^ARCHIVE = "([^"]+)"/m) || [])[1] : "";
if (fs.existsSync(away) && !ARCHIVE) say("the archive's name was not found in bin/den-away");
for (const l of ALL) {
  const w = ["btn_retire", "btn_back", "btn_delete"].map(k => D[l][k] || "");
  if (w.some(x => !x) || new Set(w.map(x => x.toLowerCase())).size !== 3) say("retire, bring back and delete for good must be three different words", l, JSON.stringify(w));
  if (!/\{name\}/.test(D[l].del_h || "") || !/\?$/.test(D[l].del_h || "")) say("the question before deleting names the Mate and ends with a question mark", l);
  if (!/\{name\}/.test(D[l].del_p || "")) say("what goes when a Mate is deleted names the Mate", l);
  if (ARCHIVE && !(D[l].a11 || "").includes("DENMATES › " + ARCHIVE)) say("the help does not name the archive as the box names it (DENMATES › " + ARCHIVE + ")", l);
}
// skills and what a Mate learns
const skillsCmd = path.join(boxRoot, "bin", "den-skills");
const SHARED = fs.existsSync(skillsCmd) ? (fs.readFileSync(skillsCmd, "utf8").match(/^FOLDER = "([^"]+)"/m) || [])[1] : "";
if (fs.existsSync(skillsCmd) && !SHARED) say("the shared folder's name was not found in bin/den-skills");
if (SHARED && !page.includes('["' + SHARED + '"]')) say("the page does not name the shared folder as the box names it (" + SHARED + ")");
if (fs.existsSync(path.join(boxRoot, "template")) && !BOX_SKILLS.length) say("the skills of the box were not found in template/.agents/skills");
for (const k of Object.keys(D.en)) {
  if (k.startsWith("sk_box_") && !BOX_SKILLS.includes(k.slice(7))) say("a line for a skill the box does not have:", k);
  if (k.startsWith("sk_own_") && !SHIPPED_SKILLS.includes(k)) say("a line for a skill no Mate that ships with the box has:", k);
}
for (const l of ALL) {
  const w = ["sk_mark_box", "sk_mark_own", "sk_mark_all"].map(k => D[l][k] || "");
  if (w.some(x => !x) || new Set(w.map(x => x.toLowerCase())).size !== 3) say("the three marks (from the box, its own, for all) must be three different words", l, JSON.stringify(w));
  const ws = ["ws_on", "ws_off", "ws_turn_on", "ws_turn_off"].map(k => D[l][k] || "");
  if (ws.some(x => !x) || new Set(ws.map(x => x.toLowerCase())).size !== 4) say("web search: on, off, switch on and switch off must be four different words", l, JSON.stringify(ws));
  for (const [k, v] of Object.entries(D[l])) {
    if (!/^hs_\w+_ex\d*$/.test(k)) continue;   // what the help gives to type, as it stands
    if (gaps(v).some(g => !NAMES[g]) || /\.\.\.|[<>\[\]\n]/.test(v) || !/[.?:]$/.test(v) || v.length > 110) say("what the help gives to type is a whole sentence, at most 110 letters, with nothing to fill in", l, k);
  }
  // the setting's own text and the help's part on looking things up both name the five outside services by name
  for (const k of ["ws_p", "hs_e_3"]) for (const svc of ["Exa", "Firecrawl", "Parallel", "Tavily", "TinyFish"]) if (!(D[l][k] || "").includes(svc)) say("the text on web search does not name the search service " + svc, l, k);
}
// what the Mates write to each other
if (WIT_N < 6) say("too few witty lines above what the Mates write to each other (WIT_N):", WIT_N);
const GRAPEVINE = {de: "Flurfunk", en: "The grapevine", fr: "Radio couloir", it: "Radio corridoio", es: "Radio pasillo"};
for (const l of ALL) {
  const wits = Object.entries(D[l]).filter(([k]) => /^gv_wit_/.test(k));
  if (wits.length !== WIT_N || new Set(wits.map(([, v]) => v)).size !== WIT_N) say("the witty lines are not " + WIT_N + " different ones", l, wits.length);
  for (const [k, v] of wits) if (!v.includes("{a}") || !v.includes("{b}") || v.length > 90 || /[<>\n]/.test(v)) say("a witty line names both Mates and is short", l, k);
  if (D[l].gv_h !== GRAPEVINE[l]) say("the view of what the Mates write to each other has not its language's own name", l, D[l].gv_h);
  for (const [k, v] of Object.entries(D[l])) {
    if (/^(ht_\w+_ex\d*|gv_empty_ex)$/.test(k) && (gaps(v).some(g => !NAMES[g] && g !== "b") || /\.\.\.|[<>\[\]\n]/.test(v) || !/[.?]$/.test(v) || v.length > 190)) say("what the page gives to type is a whole sentence, at most 190 letters, with nothing to fill in", l, k);
    if (/^(gv|ht)_/.test(k) && !/_ex\d*$/.test(k) && /\b(6|six|sechs|sei|seis)\b/i.test(v)) say("the number of hand-offs comes from the box, it is not written into a text", l, k);
  }
  for (const k of ["gv_side_2", "ht_e_h", "ht_e_1"]) if (!gaps(D[l][k] || "").includes("n")) say("a text on the limit does not name the number of hand-offs", l, k);
}
console.log("keys used:", used.size, "|", ALL.map(l => l + " " + Object.keys(D[l]).length).join(" "), "| problems:", bad);
process.exit(bad ? 1 : 0);
