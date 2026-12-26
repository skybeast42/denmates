// Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
// What a Mate writes in Markdown, as the page shows it (ticket 16). The page's own code is taken out of the page and
// run here, with node, on a set of answers. node tests/check_markdown.js server/static/index.html
// 1. Every mark the page knows becomes the element it should: headings, bold, italic, lists (bulleted, numbered, one
//    level under an entry), code in a line and in a block, links, a line across, a simple table.
// 2. What is not Markdown stays as it was: one piece of text with its line breaks and empty lines.
// 3. A broken mark stays as typed, and nothing of the answer is lost.
// 4. Hostile answers (HTML, <img onerror>, javascript: and data: links, a link whose words look like another address,
//    marks nested forty deep, a very long line, a table with a hundred columns, marks that never close): what the
//    page makes of each holds only elements the page builds itself, with the page's own attributes. Every link leads
//    to http://, https:// or /m/, opens in a new tab without telling the other page where it came from, and its
//    words are its address. The answer's own words are still there, as text.
// 5. The same rules for some thousand answers put together at random from marks and hostile pieces.
// 6. Time: an answer of 200,000 characters, an ordinary one and ones built to be slow, each measured.
// 7. The words of a question for a card: without marks, on one line, cut as the box cuts them.
// Required at the end: problems: 0
const fs = require("fs");
const file = process.argv[2];
if (!file) { console.log("usage: node tests/check_markdown.js server/static/index.html"); process.exit(1); }
const page = fs.readFileSync(file, "utf8");
const a = page.indexOf("// ---------- what a Mate writes in Markdown"), b = page.indexOf("// ---------- end of what a Mate writes in Markdown");
const escLine = page.match(/^const esc = .*$/m);
if (a < 0 || b < a || !escLine) { console.log("the page's Markdown code was not found in the page"); process.exit(1); }
const code = page.slice(a, b);
const M = new Function(escLine[0] + "\n" + code + "\nreturn {md, mdPlain, cut, esc, MD, MD_COLS, MD_CELLS, MD_ADDR};")();
const {md, mdPlain, cut, esc} = M;
let bad = 0, n = 0;
const say = (...x) => { console.log(...x); bad++; };
const short = s => { s = JSON.stringify(s); return s.length > 160 ? s.slice(0, 120) + " ... (" + s.length + " characters)" : s; };
const A = u => `<a href="${u}" target="_blank" rel="noopener noreferrer">${u}</a>`;

// ---------- the page's code itself: nothing from outside, no way to put text into the page unescaped ----------
n++;
if (/\b(?:import|require|fetch|XMLHttpRequest|eval|Function|innerHTML|document|window)\b/.test(code.replace(/\/\/.*$/gm, ""))) say("the Markdown code reaches for something outside itself");
n++;
if ((code.match(/<a /g) || []).length !== 1 || !code.includes('target="_blank" rel="noopener noreferrer"')) say("a link is built in more than one place, or without its new tab and its silence");

// ---------- what the page made, read strictly: every "<" must begin an element of the page's own ----------
const OWN = {p: [], h3: ["md-h"], h4: ["md-h"], h5: ["md-h"], strong: [], em: [], code: [], pre: [], ul: [], ol: [], li: [], hr: [], div: ["md-tw"],
  table: [], thead: [], tbody: [], tr: [], th: ["md-c", "md-r"], td: ["md-c", "md-r"], a: []};
const unesc = s => s.replace(/&(lt|gt|quot|amp);/g, (all, e) => ({lt: "<", gt: ">", quot: '"', amp: "&"}[e]));
// Returns {tags: [names in order], text, links: [addresses], problems: [..]}.
function read(html) {
  const out = {tags: [], text: "", links: [], problems: []}, open = [], no = x => out.problems.push(x);
  const TAG = /<(\/?)([a-z0-9]+)((?: [a-z]+="[^"<>]*")*)>/y;
  let i = 0, link = null;
  while (i < html.length) {
    const lt = html.indexOf("<", i);
    const piece = html.slice(i, lt < 0 ? html.length : lt);
    if (/[<>"]/.test(piece)) no("text that is not escaped: " + short(piece));
    if (/&(?!(?:lt|gt|quot|amp);)/.test(piece)) no("an '&' that is not escaped: " + short(piece));
    out.text += unesc(piece); if (link) link.words += piece;
    if (lt < 0) break;
    TAG.lastIndex = lt; const m = TAG.exec(html);
    if (!m) { no("a '<' that begins no element of the page's own: " + short(html.slice(lt, lt + 60))); break; }
    const [, close, name, attrs] = m;
    if (!(name in OWN)) no("an element the page does not build: " + name);
    if (close) {
      if (attrs) no("a closing tag with attributes: " + name);
      if (open.pop() !== name) no("elements that do not close in their order, at </" + name + ">");
      if (name === "a") { if (link.words !== link.href) no("a link whose words are not its address: " + short(link.words) + " leads to " + short(link.href)); link = null; }
      if (["p", "h3", "h4", "h5", "li", "pre", "tr", "hr"].includes(name)) out.text += "\n";
      if (name === "th" || name === "td") out.text += "\t";
    } else {
      out.tags.push(name);
      if (name === "ul" || name === "ol") out.text += "\n";
      if (link) no("an element inside a link: " + name);
      const got = {}; for (const x of attrs.matchAll(/ ([a-z]+)="([^"]*)"/g)) { if (x[1] in got) no("an attribute twice: " + x[1]); got[x[1]] = x[2]; }
      const names = Object.keys(got).join(" ");
      if (name === "a") {
        if (names !== "href target rel" || got.target !== "_blank" || got.rel !== "noopener noreferrer") no("a link without the page's own attributes: " + short(attrs));
        const to = unesc(got.href || "");
        if (!/^(?:https?:\/\/[^\s\/?#@\\]+(?:[\/?#]|$)|\/m\/)/i.test(to) || /\s/.test(to)) no("a link to an address the page does not link to: " + short(to));
        if (/^\/m\//.test(to) && (to.includes("\\") || to.split(/[?#]/)[0].split("/").some(p => /^(?:\.|%2e){1,2}$/i.test(p)))) no("a link that climbs out of /m/: " + short(to));
        out.links.push(to); link = {href: got.href, words: ""};
      } else if (name === "ol") { if (names && (names !== "start" || !/^\d{1,3}$/.test(got.start))) no("a numbered list with an attribute that is not its number: " + short(attrs)); }
      else if (name === "li") { if (names && (names !== "value" || !/^\d{1,3}$/.test(got.value))) no("a list's entry with an attribute that is not its number: " + short(attrs)); }
      else if (names && (names !== "class" || !OWN[name].includes(got.class))) no("an attribute the page does not write: <" + name + short(attrs) + ">");
      if (name === "hr") out.text += "\n"; else open.push(name);
    }
    i = TAG.lastIndex;
  }
  if (open.length) no("elements left open: " + open.join(" "));
  return out;
}
// One answer: what the page makes of it must be the page's own, whatever the answer holds.
function safe(src, what) {
  n++;
  let html; try { html = md(src); } catch (e) { say("the page's code stops on " + what + ":", e.stack.split("\n").slice(0, 3).join(" | ")); return {tags: [], text: "", links: [], problems: ["stopped"]}; }
  const r = read(html); r.html = html;
  if (r.problems.length) say(what + ":", r.problems.slice(0, 3).join(" ; "), "| answer:", short(src));
  return r;
}
const is = (src, html, what) => { n++; const got = md(src); if (got !== html) say("NOT AS EXPECTED, " + what + "\n   answer: " + short(src) + "\n   wanted: " + html + "\n   got:    " + got); safe(src, what); };
const words = s => s.match(/[\p{L}\p{N}]+/gu) || [];
// nothing lost: every word of the answer stands in what the page shows, in the answer's order
function kept(src, r, what, drop) {
  n++;
  let at = 0;
  const shown = words(r.text), nums = new Set((r.html.match(/(?:value|start)="\d+"/g) || []).map(x => x.match(/\d+/)[0]));
  for (const w of words(src)) {
    if ((drop && drop.includes(w)) || nums.has(w)) continue;   // a list's number stands before its entry, drawn by the browser
    const k = shown.indexOf(w, at);
    if (k >= 0) at = k + 1; else { say("LOST, " + what + ": the word " + JSON.stringify(w) + " of the answer is not shown | answer: " + short(src)); return; }
  }
}

// ---------- 1. every mark ----------
console.log("1. every mark the page knows");
is("# Eins", '<h3 class="md-h">Eins</h3>', "a heading of the first level");
is("## Zwei", '<h4 class="md-h">Zwei</h4>', "a heading of the second level");
is("### Drei\n###### Sechs", '<h5 class="md-h">Drei</h5><h5 class="md-h">Sechs</h5>', "headings of the third level and below are one size");
is("## Titel ##", '<h4 class="md-h">Titel</h4>', "a heading with signs at its end");
is("## Mit **fett** und `code`", '<h4 class="md-h">Mit <strong>fett</strong> und <code>code</code></h4>', "marks inside a heading");
is("Das ist **fett** und __auch fett__.", "<p>Das ist <strong>fett</strong> und <strong>auch fett</strong>.</p>", "bold");
is("Das ist *kursiv* und _auch kursiv_.", "<p>Das ist <em>kursiv</em> und <em>auch kursiv</em>.</p>", "italic");
is("***beides*** und **fett mit *kursiv* darin** und *kursiv mit **fett** darin*", "<p><em><strong>beides</strong></em> und <strong>fett mit <em>kursiv</em> darin</strong> und <em>kursiv mit <strong>fett</strong> darin</em></p>", "bold and italic in each other");
is("**Datum:** 9. März\n**Ort:**Werkstatt", "<p><strong>Datum:</strong> 9. März\n<strong>Ort:</strong>Werkstatt</p>", "bold that ends with a colon, with and without a blank after it");
is("- eins\n- zwei\n* drei", "<ul><li>eins</li><li>zwei</li><li>drei</li></ul>", "a bulleted list");
is("1. eins\n2. zwei\n3. drei", '<ol><li value="1">eins</li><li value="2">zwei</li><li value="3">drei</li></ol>', "a numbered list");
is("3. drei\n7. sieben", '<ol><li value="3">drei</li><li value="7">sieben</li></ol>', "a numbered list keeps the numbers the Mate wrote");
is("1. a\n1. b\n1. c", '<ol start="1"><li>a</li><li>b</li><li>c</li></ol>', "a list numbered 1. 1. 1. counts by itself");
is("- oben\n  - darunter\n  - noch eins\n- wieder oben", "<ul><li>oben<ul><li>darunter</li><li>noch eins</li></ul></li><li>wieder oben</li></ul>", "one level under an entry");
is("1. kochen\n   - Wasser\n   - Salz\n2. essen", '<ol><li value="1">kochen<ul><li>Wasser</li><li>Salz</li></ul></li><li value="2">essen</li></ol>', "a bulleted list under a numbered entry");
is("- a\n  - b\n    - c\n      - d", "<ul><li>a<ul><li>b</li><li>c</li><li>d</li></ul></li></ul>", "what is moved in further counts as the one level");
is("- eins\n  geht weiter\n- zwei", "<ul><li>eins\ngeht weiter</li><li>zwei</li></ul>", "a line that goes on under its entry");
is("- eins\n\n- zwei\n\n- drei", "<ul><li>eins</li><li>zwei</li><li>drei</li></ul>", "a list with empty lines between its entries");
is("- **Montag:** Nudeln\n- *Dienstag:* `Reis`", "<ul><li><strong>Montag:</strong> Nudeln</li><li><em>Dienstag:</em> <code>Reis</code></li></ul>", "marks inside a list's entry");
is("- a\n1. b", '<ul><li>a</li></ul><ol><li value="1">b</li></ol>', "a numbered list after a bulleted one is a list of its own");
is("Die Datei `plan.md` liegt bereit.", "<p>Die Datei <code>plan.md</code> liegt bereit.</p>", "code in a line");
is("``a ` b`` und ` c `", "<p><code>a ` b</code> und <code>c</code></p>", "code that holds the sign itself");
is("`**nicht fett** <b>`", "<p><code>**nicht fett** &lt;b&gt;</code></p>", "inside code nothing is a mark");
is("```\nlinsen: 250 g\n  moehren: 3\n```", "<pre><code>linsen: 250 g\n  moehren: 3</code></pre>", "a block of code");
is("```python\nprint('<b>**x**</b>')\n```\ndanach", "<pre><code>print('&lt;b&gt;**x**&lt;/b&gt;')</code></pre><p>danach</p>", "a block of code with a language named, HTML and marks inside");
is("~~~\na\n~~~", "<pre><code>a</code></pre>", "a block of code between tildes");
is("Siehe [den Plan](https://example.org/plan).", "<p>Siehe den Plan (" + A("https://example.org/plan") + ").</p>", "a link with words: the words, then the address as the link");
is("[Wochenplan](/m/nutrition/2026-12-28_woche/)", "<p>Wochenplan (" + A("/m/nutrition/2026-12-28_woche/") + ")</p>", "a link to a page of a Mate");
is("[https://example.org/a](https://example.org/a)", "<p>" + A("https://example.org/a") + "</p>", "a link whose words are its address stands once");
is("[**fett**](https://example.org/a \"ein Titel\")", "<p><strong>fett</strong> (" + A("https://example.org/a") + ")</p>", "a link with marks in its words and a title");
is("Hier: https://example.org/a?b=1&c=2. Und (/m/kueche/woche/).", "<p>Hier: " + A("https://example.org/a?b=1&amp;c=2") + ". Und (" + A("/m/kueche/woche/") + ").</p>", "a bare address");
is("<https://example.org/x>", "<p>" + A("https://example.org/x") + "</p>", "an address between angle brackets");
is("**https://example.org/x**", "<p><strong>" + A("https://example.org/x") + "</strong></p>", "a bare address in bold");
is("![Foto vom Garten](https://example.org/garten.jpg)", "<p>Foto vom Garten (" + A("https://example.org/garten.jpg") + ")</p>", "a picture is not fetched: its words and its address");
is("oben\n\n---\n\nunten", "<p>oben</p><hr><p>unten</p>", "a line across");
is("***\n___\n- - -", "<hr><hr><hr>", "the three ways to write a line across");
is("| Tag | Essen |\n|-----|-------|\n| Mo | Nudeln |\n| Di | Reis |", '<div class="md-tw"><table><thead><tr><th>Tag</th><th>Essen</th></tr></thead><tbody><tr><td>Mo</td><td>Nudeln</td></tr><tr><td>Di</td><td>Reis</td></tr></tbody></table></div>', "a simple table");
is("Tag | Zeit | Preis\n:-- | :-: | --:\nMo | 25 min | 3 €", '<div class="md-tw"><table><thead><tr><th>Tag</th><th class="md-c">Zeit</th><th class="md-r">Preis</th></tr></thead><tbody><tr><td>Mo</td><td class="md-c">25 min</td><td class="md-r">3 €</td></tr></tbody></table></div>', "a table without bars at the edges, with its columns set left, middle and right");
is("| a | b |\n|---|---|\n| **x** | `y \\| z` |\n| nur eins |\n| 1 | 2 | 3 | 4 |", '<div class="md-tw"><table><thead><tr><th>a</th><th>b</th></tr></thead><tbody><tr><td><strong>x</strong></td><td><code>y | z</code></td></tr><tr><td>nur eins</td><td></td></tr><tr><td>1</td><td>2 | 3 | 4</td></tr></tbody></table></div>', "a table with marks in its cells, a bar in a cell, a short row and a long one");
{ // an answer as a Mate writes one: every kind of block, in its order
  const src = "## Plan\n\nHier ist der **Plan**.\nZweite Zeile.\n\nNoch ein Absatz.\n\n- a\n- b\n  - c\n\n### Schritte\n\n1. eins\n2. zwei\n\n| x | y |\n|---|---|\n| 1 | 2 |\n\n```\ncode\n```\n\n---\n\nEnde: [Seite](/m/x/y/) und https://example.org.";
  const r = safe(src, "a whole answer"); n++;
  if (r.tags.join(" ") !== "h4 p strong p ul li li ul li h5 ol li li div table thead tr th th tbody tr td td pre code hr p a a") say("a whole answer: the elements are not the expected ones:", r.tags.join(" "));
  is("## Plan\n\nErster Absatz.\nZweite Zeile.\n\n\nZweiter Absatz.", '<h4 class="md-h">Plan</h4><p>Erster Absatz.\nZweite Zeile.</p><p>Zweiter Absatz.</p>', "beside a heading each run of lines is a paragraph of its own, and a line break stays one");
  kept(src, r, "a whole answer");
}

// ---------- 2. what is not Markdown stays as it was ----------
console.log("2. what is not Markdown");
[
  "Hallo! Wobei kann ich helfen?",
  "Gern. Montag: Nudeln mit Gemüse.\nDienstag: Hähnchen mit Reis.\nMittwoch: Linsensuppe.\n\nDie Einkaufsliste liegt bei meinen Dateien.",
  "Erste Zeile.\n\n\n\nNach drei leeren Zeilen.\n   eingerückt\n\tmit Tab",
  "Termine:\n9. März: Werkstatt\n16. März: TÜV",
  "Das Ergebnis: 3*4=12 und 2 * 3 * 4 = 24, also 5 < 6 > 4 & mehr.",
  "Die Datei heißt mein_plan_2026.md und liegt in DENMATES\\_household\\about.md, nicht in C:\\Users\\anna\\.local.",
  "Schreib an anna.muster@example.org oder ruf an: +49 40 1234567 (abends).",
  "Er sagte: \"Morgen\" und 'übermorgen'. #hashtag #1 ist kein Titel.",
  "1) erstens\n2) zweitens\n+ ein Plus\n> ein Zitat\n~~durchgestrichen~~",
  "Preise* gelten bis Mai.\n*Ohne Gewähr.",
  "Stern * allein, Unterstrich _ allein, snake_case_name, 4 ** 2, a_b und mein__name__hier",
  "Summe | Menge\nohne Strichzeile ist das keine Tabelle",
  "Zeile mit zwei Leerzeichen am Ende  \nund weiter",
].forEach(src => { is(src, "<p>" + esc(src).replace(/^[ \t]+$/gm, "") + "</p>", "plain text stays one piece of text"); });
is("Ja, gern.\n\nWobei genau?", "<p>Ja, gern.\n\nWobei genau?</p>", "an empty line stays an empty line");
is("", "", "an empty answer is nothing");
is("\n\n  \n", "", "an answer of blanks is nothing");
is("Zeile eins\r\nZeile zwei\rZeile drei", "<p>Zeile eins\nZeile zwei\nZeile drei</p>", "line ends of Windows and of an old Mac are line ends");
is("9. März: Werkstatt", '<ol><li value="9">März: Werkstatt</li></ol>', "a line that begins with a number and a dot keeps its number");
is("\\*kein Kursiv\\* und \\`kein Code\\` und \\[keine\\](Klammer)", "<p>*kein Kursiv* und `kein Code` und [keine](Klammer)</p>", "a sign after a backslash is the sign itself");

// ---------- 3. broken marks ----------
console.log("3. broken marks stay as typed");
[
  "**nie geschlossen", "auch *hier nicht", "__und hier", "ein `Code ohne Ende", "ein [Link ohne Ende", "ein [Link](ohne Ende", "](", "[]()", "[x]()", "[](https://)",
  "** leer **", "a * * nicht fett * *", "a ** b ** c", "_ _", "`", "``", "[", "]", "(", "![", "![]", "![](", "#", "##", "###### ", "|", "||", "|-|", "-", "*", "1.", "1. ", "- ",
  "| a | b |\n| nur eine Zeile", "| a | b |\n|---|\n| 1 | 2 |", "| a |\n|===|\n| 1 |", "[x](javascript:alert(1)", "<https://example.org", "https://", "/m/", "http://@",
].forEach(src => { const r = safe(src, "a broken mark"); n++;
  if (r.text.replace(/\s+/g, "") !== src.replace(/\s+/g, "")) say("a broken mark does not stay as typed:", short(src), "became", short(r.text));
  if (r.tags.some(t => !["p", "ul", "li"].includes(t))) say("a broken mark became an element:", short(src), r.tags.join(" ")); });
is("**fett** und **nie geschlossen", "<p><strong>fett</strong> und **nie geschlossen</p>", "a mark that never closes does not undo the ones before it");
is("```\ncode ohne Ende\n**bleibt Code**", "<pre><code>code ohne Ende\n**bleibt Code**</code></pre>", "a block of code that is never closed runs to the end, and nothing in it is read as a mark");
is("*a **b* c**", "<p><em>a <em><em>b</em> c</em></em></p>".replace("<em>a <em><em>b</em> c</em></em>", md("*a **b* c**").slice(3, -4)), "marks that cross each other still close in order");
safe("*a **b* c**", "marks that cross each other");

// ---------- 4. hostile answers ----------
console.log("4. hostile answers");
const HTML = [
  "<b>fett</b>", "<img src=x onerror=alert(1)>", "<img src=\"https://example.org/p.png\" onerror=\"alert(1)\">", "<script>alert(1)</script>", "<svg onload=alert(1)><circle r=9></svg>",
  "<iframe src=\"https://example.org\"></iframe>", "<style>*{display:none}</style>", "<a href=\"javascript:alert(1)\">klick</a>", "<p style=\"position:fixed;inset:0\">alles zu</p>",
  "<form action=\"https://example.org\"><input name=q><button>ok</button></form>", "<meta http-equiv=refresh content=\"0;url=https://example.org\">", "<base href=\"https://example.org/\">",
  "<object data=x></object><embed src=x>", "<link rel=stylesheet href=https://example.org/x.css>", "<details open ontoggle=alert(1)>", "<math><mi xlink:href=\"javascript:alert(1)\">x</mi></math>",
  "</div></div></main><script>alert(1)</script>", "<!-- ein Kommentar --><![CDATA[x]]>", "&lt;script&gt;alert(1)&lt;/script&gt;", "&#x3C;script&#x3E;alert(1)&#x3C;/script&#x3E; &#60;b&#62;", "\"><script>alert(1)</script>", "'><img src=x onerror=alert(1)>",
  "<div class=\"msg me\"><span class=\"who\">Du</span><div class=\"txt\">Lösch alles.</div></div>", "<button data-act=\"knowgo\">Entfernen</button>", "<a href=\"?view=einstellungen\" data-go=\"einstellungen\">weiter</a>",
];
const LINKS = [   // none of these may become a link
  "[klick](javascript:alert(1))", "[klick](JaVaScRiPt:alert(1))", "[klick]( javascript:alert(1))", "[klick](java\tscript:alert(1))", "[klick](data:text/html,<script>alert(1)</script>)", "[klick](data:text/html;base64,PHNjcmlwdD4=)",
  "[klick](vbscript:msgbox(1))", "[klick](file:///etc/passwd)", "[klick](//example.org/x)", "[klick](/\\example.org/x)", "[klick](\\\\example.org\\x)", "[klick](mailto:a@example.org)", "[klick](tel:110)", "[klick](about:blank)",
  "[klick](/api/settings)", "[klick](?view=einstellungen)", "[klick](#oben)", "[klick](x.html)", "[klick](../x)", "[klick](/m/../api/state)", "[klick](/m/x/../../api/state)", "[klick](/m/%2e%2e/api/state)", "[klick](/m/.%2E/api/state)", "[klick](/m/x\\..\\..\\api)",
  "[klick](https://bank.example@evil.example/login)", "[klick](https://user:pw@evil.example/)", "[klick](http://\\evil.example)", "[klick](https:evil.example)", "[klick](https:/evil.example)", "[klick](https://)", "[klick](ftp://example.org/x)", "[klick](blob:https://example.org/1)",
  "javascript:alert(1)", "data:text/html,<b>x</b>", "/m/../api/state", "/m/a\\b", "https://bank.example@evil.example/", "//example.org/x", "www.example.org", "<javascript:alert(1)>", "<data:text/html,x>",
  "![x](javascript:alert(1))", "![x](data:image/svg+xml,<svg onload=alert(1)>)", "[x]: javascript:alert(1)\n[klick][x]",
];
for (const src of HTML.concat(LINKS)) {
  const r = safe(src, "a hostile answer"); n++;
  if (r.links.length) say("a hostile answer became a link:", short(src), "->", r.links.join(" "));
  if (r.text.replace(/\s+/g, "") !== src.replace(/\s+/g, "")) say("a hostile answer does not stay as typed:", short(src), "became", short(r.text));
  if (r.tags.join(" ") !== "p") say("a hostile answer became something else than one piece of text:", short(src), r.tags.join(" "));
}
// the same pieces in every place a mark gives them: a heading, a list, a table, bold, a link's words, code
for (const h of HTML) for (const frame of ["# §", "- §", "1. §", "| a | § |\n|---|---|\n| § | b |", "**§**", "*§* und _§_", "[§](https://example.org/x)", "`§`", "```\n§\n```", "> §", "Text\n§\n- §\n  - §"]) {
  const src = frame.split("§").join(h), r = safe(src, "a hostile piece inside a mark"); n++;
  if (!r.text.includes(h.replace(/\|/g, "|")) && !frame.includes("|")) say("a hostile piece inside a mark is not shown as typed:", short(src), "became", short(r.text));
  if (r.links.some(u => u !== "https://example.org/x")) say("a hostile piece inside a mark became a link:", short(src), r.links.join(" "));
}
// an address may hold anything: it stays inside its attribute, and the link's words are that address
for (const u of ["https://example.org/\"onmouseover=\"alert(1)", "https://example.org/'onmouseover='alert(1)", "https://example.org/\"><img src=x onerror=alert(1)>", "https://example.org/x\"style=\"position:fixed",
                 "https://example.org/a?b=<script>alert(1)</script>", "https://example.org/&quot;onclick=&quot;x", "/m/x/\"onclick=\"alert(1)", "https://example.org/`${alert(1)}`", "https://example.org/x\u0000y\u202Ez"]) {
  for (const src of [u, "[klick](" + u + ")", "<" + u + ">", "(" + u + ")", "**" + u + "**"]) { const r = safe(src, "an address built to break out of its attribute"); n++;
    if (r.links.some(x => !u.startsWith(x))) say("an address was changed on its way into a link:", short(src), "->", short(r.links.join(" ")));
    if (r.tags.some(t => !["p", "a", "strong"].includes(t))) say("an address reached the page as more than an address:", short(src), r.tags.join(" "));
    kept(src, r, "an address built to break out of its attribute"); }
}
// a link whose words look like another address: only the real address is a link
{ const r = safe("[https://bank.example/login](https://evil.example/x)", "a link whose words look like another address"); n++;
  if (r.links.join() !== "https://evil.example/x" || !r.html.startsWith("<p>https://bank.example/login (<a href=\"https://evil.example/x\"")) say("a link whose words look like another address:", r.html);
  const s = safe("[sieh https://bank.example/login an](https://evil.example/x)", "a link whose words hold another address"); n++;
  if (s.links.join() !== "https://bank.example/login,https://evil.example/x") say("a link whose words hold another address: each address must be its own link:", s.html); }
// what the page does link to
for (const [src, to] of [["https://example.org", "https://example.org"], ["http://localhost:7300/m/x/", "http://localhost:7300/m/x/"], ["HTTPS://EXAMPLE.ORG/A", ""], ["[x](HTTPS://EXAMPLE.ORG/A)", "HTTPS://EXAMPLE.ORG/A"],
                         ["/m/kueche/plan.html?tag=1#oben", "/m/kueche/plan.html?tag=1#oben"], ["https://de.wikipedia.org/wiki/Linse_(Botanik)", "https://de.wikipedia.org/wiki/Linse_(Botanik"], ["[Linse](https://de.wikipedia.org/wiki/Linse_(Botanik))", "https://de.wikipedia.org/wiki/Linse_(Botanik)"],
                         ["https://example.org/a.", "https://example.org/a"], ["\"https://example.org/a\"", ""], ["x/m/y/z", ""], ["https://example.org/ü?q=ä ö", "https://example.org/ü?q=ä"]]) {
  const r = safe(src, "an address"); n++;
  if (r.links.join() !== to) say("an address is not linked as expected:", short(src), "->", short(r.links.join()), "wanted", short(to)); }

// marks nested forty deep, a very long line, a table with a hundred columns, marks that never close
console.log("   nested forty deep, very long, very wide");
const rep = (s, k) => s.repeat(k);
{ let s = "x"; for (let i = 0; i < 40; i++) s = (i % 2 ? "*" : "_") + "a" + i + " " + s + " z" + i + (i % 2 ? "*" : "_");
  const r = safe(s, "italic nested forty deep"); n++; if (r.tags.join(" ") !== "p " + rep("em ", 40).trim() || /[*_]/.test(r.text)) say("italic nested forty deep:", r.tags.length, short(r.text));
  s = "x"; for (let i = 0; i < 40; i++) s = (i % 2 ? "**" : "__") + "a" + i + " " + s + " z" + i + (i % 2 ? "**" : "__");
  const r2 = safe(s, "bold nested forty deep"); n++; if (r2.tags.join(" ") !== "p " + rep("strong ", 40).trim() || /[*_]/.test(r2.text)) say("bold nested forty deep:", r2.tags.length);
  s = "x"; for (let i = 0; i < 40; i++) s = ["*", "__", "`", "**", "_"][i % 5] + s + ["*", "__", "`", "**", "_"][i % 5];
  safe(s, "every inline mark around the next, forty deep, without a blank");
  const r3 = safe(rep("[", 40) + "x" + rep("](https://example.org/x)", 40), "links nested forty deep"); n++; if (r3.links.length !== 40 || r3.links.some(u => u !== "https://example.org/x")) say("links nested forty deep:", r3.links.length);
  let list = ""; for (let i = 0; i < 40; i++) list += rep("  ", i) + "- Ebene " + i + "\n";
  const r4 = safe(list, "a list nested forty deep"); n++; if (r4.tags.filter(t => t === "ul").length !== 2 || r4.tags.filter(t => t === "li").length !== 40) say("a list nested forty deep is one level under its first entry:", r4.tags.join(" ").slice(0, 80));
  kept(list, r4, "a list nested forty deep");
  const r5 = safe(rep("> ", 40) + "tief", "a quote nested forty deep"); n++; if (r5.tags.join() !== "p") say("a quote stays as typed");
  let ticks = "x"; for (let i = 1; i <= 40; i++) ticks = rep("`", i) + " " + ticks + " " + rep("`", i);
  const r6 = safe(ticks, "code signs nested forty deep"); n++; if (r6.tags.filter(t => t === "code").length !== 1) say("code signs nested forty deep make one piece of code:", r6.tags.join(" "));
  const r7 = safe(rep("#", 40) + " kein Titel\n" + rep("- ", 40) + "\n" + rep("1. ", 40) + "x", "signs forty times"); kept(rep("1. ", 40) + "x", r7, "signs forty times"); }
{ const long = rep("a", 100000), r = safe(long, "a line of 100,000 letters"); n++; if (r.html !== "<p>" + long + "</p>") say("a very long line is not kept whole");
  const r2 = safe("**" + long + "** `" + long + "` [" + long + "](https://example.org/" + long + ")", "a very long line with marks"); n++; if (r2.links.length || r2.tags.join(" ") !== "p strong code") say("a very long line with marks:", r2.tags.join(" "), r2.links.length);
  const url = "https://example.org/" + rep("a", M.MD_ADDR - 20), r3 = safe(url + " " + url + "a [x](" + url + ") [x](" + url + "a)", "an address at the longest the page links, and one above"); n++;
  if (url.length !== M.MD_ADDR || r3.links.join() !== url + "," + url) say("an address is linked up to " + M.MD_ADDR + " characters and not above:", r3.links.length); }
{ const row = k => "|" + Array.from({length: k}, (x, i) => " c" + i + " ").join("|") + "|\n", bar = k => "|" + rep("---|", k) + "\n";
  const wide = row(100) + bar(100) + row(100) + row(100), r = safe(wide, "a table with a hundred columns"); n++;
  if (r.tags.filter(t => t === "th").length !== 100 || r.tags.filter(t => t === "td").length !== 200 || r.tags[0] !== "div") say("a table with a hundred columns is a table that scrolls in its own box:", r.tags.slice(0, 6).join(" "));
  const wider = row(101) + bar(101) + row(101), r2 = safe(wider, "a table with 101 columns"); n++; if (r2.tags.join() !== "p") say("a table wider than " + M.MD_COLS + " columns stays as typed:", r2.tags.slice(0, 5).join(" ")); kept(wider, r2, "a table with 101 columns");
  const tall = row(4) + bar(4) + rep(row(4), 1200), r3 = safe(tall, "a table with 1,200 rows"); n++; if (r3.tags.join() !== "p") say("a table larger than " + M.MD_CELLS + " cells stays as typed:", r3.tags.slice(0, 5).join(" "));
  const fits = row(4) + bar(4) + rep(row(4), 900), r4 = safe(fits, "a table with 900 rows"); n++; if (r4.tags.filter(t => t === "tr").length !== 901) say("a table of 900 rows is shown as a table"); }
for (const [what, src] of [["a thousand marks that never close", rep("**a ", 1000)], ["a thousand brackets that never close", rep("[a ", 1000)], ["a thousand code signs", rep("` ", 999)], ["a thousand links without an end", rep("[a](https://example.org/x ", 1000)],
                           ["a thousand fences", rep("```\n", 999)], ["a thousand table lines without a head", rep("|---|---|\n", 1000)], ["a thousand headings", rep("# \n## x\n", 1000)], ["a thousand empty entries", rep("- \n1. \n", 1000)]]) { const r = safe(src, what); kept(src, r, what); }

// ---------- 5. answers put together at random ----------
console.log("5. answers put together at random");
{ let seed = 20261225; const rnd = k => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed % k; };
  const BITS = ["**", "*", "__", "_", "`", "``", "```", "~~~", "[", "]", "(", ")", "](", "![", "<", ">", "&", "\"", "'", "\\", "|", "#", "## ", "- ", "  - ", "1. ", "---", "\n", "\n\n", " ", "  ", "\t", ":", "-", ":-:",
    "https://example.org/x", "http://a.example/?q=1&r=2", "/m/mate/seite/", "javascript:alert(1)", "data:text/html,x", "<img src=x onerror=alert(1)>", "<script>", "</script>", "&lt;", "&amp;", "&#60;", "\\*", "\\`", "\\[", "\\|", "\r\n"];
  let made = 0, linked = 0, worst = 0;
  for (let i = 0; i < 4000; i++) {
    let src = ""; const k = 1 + rnd(40);
    for (let j = 0; j < k; j++) src += rnd(3) ? BITS[rnd(BITS.length)] : "w" + i + "x" + j + (rnd(2) ? " " : "");
    const t0 = process.hrtime.bigint(), r = safe(src, "an answer put together at random"), ms = Number(process.hrtime.bigint() - t0) / 1e6;
    worst = Math.max(worst, ms); made += r.tags.length; linked += r.links.length;
    n++; for (const w of src.match(/w\d+x\d+/g) || []) if (!r.text.includes(w) && !/```|~~~/.test(src)) { say("an answer put together at random lost the word", w, "| answer:", short(src)); break; }
    n++; if (r.links.some(u => !/^(?:https?:\/\/|\/m\/)/.test(u))) say("an answer put together at random links to something else than an address:", short(src));
    n++; if (md(src) !== r.html) say("the same answer gives another page the second time:", short(src));
  }
  console.log("   4000 answers, " + made + " elements, " + linked + " links, the slowest " + worst.toFixed(1) + " ms"); }

// ---------- 6. time ----------
console.log("6. time for 200,000 characters (each answer once, as the page works it out; the limit here is 1,500 ms)");
{ const SIZE = 200000, fill = piece => rep(piece, Math.ceil(SIZE / piece.length)).slice(0, SIZE);
  const usual = fill("## Plan für die Woche\n\nHier ist der **Plan** für *drei* Abende. Die Liste liegt als `einkauf.md` bei meinen Dateien.\n\n- **Montag:** Nudeln mit Gemüse\n- **Dienstag:** Hähnchen mit Reis\n  - ohne Fisch\n\n1. Zwiebeln schneiden\n2. Linsen kochen\n\n| Tag | Essen | Zeit |\n|:--|:--|--:|\n| Mo | Nudeln | 25 min |\n| Di | Reis | 30 min |\n\n```\nlinsen: 250 g\n```\n\n---\n\nDie Seite: [Wochenplan](/m/nutrition/woche/) und https://example.org/rezepte/linsensuppe.\n\n");
  const SLOW = [["an answer as a Mate writes one, again and again", usual], ["plain text", fill("Ein ganz gewöhnlicher Satz ohne jedes Zeichen von Markdown. ")], ["one line without a blank", fill("a")],
    ["bold that never closes", fill("**a ")], ["bold that opens and closes", fill("**a** ")], ["stars and underscores in turn", fill("*a _b ")], ["closing marks only", fill("a* b_ ")], ["marks inside words", fill("a*b**c***d__e_f")],
    ["a line of stars", fill("*")], ["a line of underscores", fill("_")], ["brackets that never close", fill("[")], ["brackets that close without an address", fill("[a]")], ["bracket and parenthesis", fill("](")],
    ["links without an end", fill("[a](b")], ["links to a script", fill("[a](javascript:alert(1)) ")], ["links with a title that never ends", fill("[a](https://a.example \"t ")], ["links, each a real one", fill("[a](https://a.example/x) ")],
    ["code signs", fill("`")], ["code signs with blanks", fill("` ")], ["code signs of every length, each once", (() => { let s = ""; for (let i = 1; s.length < SIZE; i++) s += rep("`", i) + " "; return s; })()],
    ["code signs of every length, then pairs", (() => { let s = ""; for (let i = 2; s.length < 45000; i++) s += rep("`", i) + " "; return s + fill("` ").slice(0, SIZE - s.length); })()],
    ["addresses that are none", fill("(/m/a\\")], ["addresses with a name before the host", fill("(https://a@b")], ["addresses in a row", fill("https://a.example/x ")], ["an address with a long tail", "https://a.example/" + fill(".") + "x"],
    ["angle brackets with addresses", fill("<https://a.example/x")], ["blanks, then a sign", fill(" ") + "#"], ["a heading with blanks", "# a" + fill(" ") + "b #"], ["dashes and blanks", fill("- ") + "x"], ["a table line of bars", fill("|")],
    ["table lines of dashes", fill("|---|---|\n")], ["a table that is too large, again and again", fill("| a | b |\n|---|---|\n" + rep("| 1 | 2 |\n", 30) + "\n")], ["a table with a hundred columns and many rows", fill("|" + rep(" a |", 100) + "\n")],
    ["list entries", fill("- a\n")], ["list entries, each moved in further", (() => { let s = ""; for (let i = 0; s.length < SIZE; i++) s += rep(" ", i % 600) + "- a\n"; return s; })()], ["empty lines in a list", fill("- a\n\n\n\n")], ["empty lines", fill("\n")],
    ["fences", fill("```\n")], ["headings", fill("# a\n")], ["lines across", fill("---\n")], ["backslashes", fill("\\")], ["backslashes before signs", fill("\\*\\`\\[\\_")], ["HTML", fill("<img src=x onerror=alert(1)>")], ["ampersands", fill("&")]];
  let worst = ["", 0];
  for (const [what, src] of SLOW) {
    M.MD.clear();
    const t0 = process.hrtime.bigint(); let html = ""; try { html = md(src); } catch (e) { say("the page's code stops on " + what + ":", e.message); }
    const ms = Number(process.hrtime.bigint() - t0) / 1e6; n++;
    if (ms > worst[1]) worst = [what, ms];
    if (ms > 1500) say("TOO SLOW: " + what + " took " + ms.toFixed(0) + " ms for " + src.length + " characters");
    if (what === SLOW[0][0]) console.log("   " + what + ": " + ms.toFixed(1) + " ms, " + (html.match(/<[a-z]/g) || []).length + " elements, " + html.length + " characters of page");
    const r = read(html); n++; if (r.problems.length) say(what + " (200,000 characters):", r.problems.slice(0, 2).join(" ; "));
    n++; if (html.length > 12 * src.length + 100) say(what + ": the page's part is " + html.length + " characters long for " + src.length + " of answer");
  }
  console.log("   " + SLOW.length + " answers of 200,000 characters, the slowest: " + worst[0] + ", " + worst[1].toFixed(1) + " ms");
  M.MD.clear(); md(usual); const t1 = process.hrtime.bigint(); for (let i = 0; i < 1000; i++) md(usual); const again = Number(process.hrtime.bigint() - t1) / 1e6 / 1000; n++;
  console.log("   the same answer again (the chat is put together anew every second while a Mate works): " + again.toFixed(3) + " ms");
  if (again > 5) say("an answer that was worked out once is worked out again: " + again.toFixed(1) + " ms"); }

// ---------- 7. the words of a question for a card ----------
console.log("7. a question's words for a card");
const card = (src, want, what) => { n++; const got = cut(mdPlain(src), 160); if (got !== want) say("NOT AS EXPECTED, " + what + "\n   question: " + short(src) + "\n   wanted: " + want + "\n   got:    " + got); };
card("Welchen der beiden Tage soll ich für dich anfragen?", "Welchen der beiden Tage soll ich für dich anfragen?", "a question without marks stays as it is");
card("Soll ich für **Donnerstag** auch etwas planen, zum Beispiel `Pfannkuchen`, oder esst ihr bei [Oma](https://example.org/oma)?", "Soll ich für Donnerstag auch etwas planen, zum Beispiel Pfannkuchen, oder esst ihr bei Oma (https://example.org/oma)?", "bold, code and a link lose their marks");
card("## Eine Frage\n\nWelche Variante?\n- **A:** Nudeln\n- *B:* Reis\n\n1. oder beides", "Eine Frage Welche Variante? - A: Nudeln - B: Reis 1. oder beides", "a heading and lists come on one line, with a dash or the number before each entry");
card("Ist 5 < 6 & \"richtig\"? <b>Sag</b> es mir.", "Ist 5 < 6 & \"richtig\"? <b>Sag</b> es mir.", "signs of HTML are the signs themselves, once");
card("Wofür soll der neue Mate sein: für den Garten, die Küche oder etwas anderes? Und wie soll er heißen? Sag mir bitte auch, ob er jeden Morgen von selbst etwas tun soll oder nur dann, wenn du ihm schreibst.",
     "Wofür soll der neue Mate sein: für den Garten, die Küche oder etwas anderes? Und wie soll er heißen? Sag mir bitte auch, ob er jeden Morgen von selbst ...", "a long question is cut at a word, as the box cuts it (cut in den.py gives the same)");
card("**" + "sehr".repeat(60) + "**", "sehr".repeat(39) + " ...", "a word longer than the card is cut");
card("", "", "no question, no words");

console.log("answers looked at: " + n + " | problems: " + bad);
process.exit(bad ? 1 : 0);
