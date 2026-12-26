// Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
// The page's typefaces, checked. node tests/check_fonts.js server/static/index.html
// 1. Every font rule of the page names one file under /fonts/. The file is in the folder fonts/ beside the page,
//    no font file there is left unused, each family's licence text (SIL Open Font License 1.1) lies beside it,
//    and no address in the page leads to another host.
// 2. Every character of every text in the table D, in all five languages, as written and in capitals, is in every
//    one of these files, so also in each font that draws it. So are the letters and marks of German, French,
//    Italian, English and Spanish, the digits and the signs the page writes itself.
// 3. The files together stay under 400 kB.
// Needs nothing but node: it reads the list of characters (cmap) out of each woff2 file itself.
const fs = require("fs"), path = require("path"), zlib = require("zlib");
const pageFile = process.argv[2];
if (!pageFile) { console.log("usage: node tests/check_fonts.js server/static/index.html"); process.exit(1); }
const page = fs.readFileSync(pageFile, "utf8"), dir = path.join(path.dirname(pageFile), "fonts");
let bad = 0;
const say = (...x) => { console.log(...x); bad++; };

// the table D, read as the page reads it
const a = page.indexOf("const LANGS"), b = page.indexOf("function translateStatic");
if (a < 0 || b < 0) { console.log("text table not found in the page"); process.exit(1); }
const m = {exports: {}}; new Function("module", "$", page.slice(a, b) + "module.exports = {D};")(m, () => ({}));
const D = m.exports.D;

// the known table names of a woff2 file, in the order the format numbers them
const TAGS = ("cmap head hhea hmtx maxp name OS/2 post cvt_ fpgm glyf loca prep CFF_ VORG EBDT EBLC gasp hdmx kern LTSH PCLT VDMX vhea vmtx BASE GDEF GPOS " +
  "GSUB EBSC JSTF MATH CBDT CBLC COLR CPAL SVG_ sbix acnt avar bdat bloc bsln cvar fdsc feat fmtx fvar gvar hsty just lcar mort morx opbd prop trak Zapf " +
  "Silf Glat Gloc Feat Sill").split(" ").map(t => t.replace("_", " "));
// The characters a woff2 file can draw: unpack it, find its cmap table, read the table (format 12 or 4).
function charsOf(buf) {
  if (buf.toString("latin1", 0, 4) !== "wOF2") throw new Error("not a woff2 file");
  const count = buf.readUInt16BE(12), packed = buf.readUInt32BE(20), tables = [];
  let p = 48;
  const num = () => { let v = 0; for (let i = 0; i < 5; i++) { const c = buf[p++]; v = v * 128 + (c & 127); if (!(c & 128)) return v; } throw new Error("bad number"); };
  for (let i = 0; i < count; i++) {
    const flags = buf[p++], known = flags & 63, ver = flags >> 6;
    let tag = TAGS[known];
    if (known === 63) { tag = buf.toString("latin1", p, p + 4); p += 4; }
    const orig = num(), changed = (tag === "glyf" || tag === "loca") ? ver === 0 : ver !== 0;
    tables.push({tag, len: changed ? num() : orig});
  }
  const data = zlib.brotliDecompressSync(buf.subarray(p, p + packed));
  let off = 0, cmap = null;
  for (const t of tables) { if (t.tag === "cmap") cmap = data.subarray(off, off + t.len); off += t.len; }
  if (!cmap) throw new Error("no cmap table");
  let best = null;
  for (let i = 0, n = cmap.readUInt16BE(2); i < n; i++) {
    const pid = cmap.readUInt16BE(4 + 8 * i), eid = cmap.readUInt16BE(6 + 8 * i), o = cmap.readUInt32BE(8 + 8 * i), fmt = cmap.readUInt16BE(o);
    const unicode = pid === 0 || (pid === 3 && (eid === 1 || eid === 10));
    if (unicode && (fmt === 12 || (fmt === 4 && !(best && best.fmt === 12)))) best = {fmt, o};
  }
  if (!best) throw new Error("no Unicode cmap");
  const set = new Set(), o = best.o;
  if (best.fmt === 12) {
    for (let i = 0, n = cmap.readUInt32BE(o + 12); i < n; i++) {
      const s = cmap.readUInt32BE(o + 16 + 12 * i), e = cmap.readUInt32BE(o + 20 + 12 * i);
      for (let c = s; c <= e; c++) set.add(c);
    }
  } else {
    const seg2 = cmap.readUInt16BE(o + 6), ends = o + 14, starts = ends + seg2 + 2, deltas = starts + seg2, ranges = deltas + seg2;
    for (let i = 0; i < seg2; i += 2) {
      const e = cmap.readUInt16BE(ends + i), s = cmap.readUInt16BE(starts + i), d = cmap.readUInt16BE(deltas + i), ro = cmap.readUInt16BE(ranges + i);
      for (let c = s; c <= e && c < 0xFFFF; c++) {
        let g = ro ? cmap.readUInt16BE(ranges + i + ro + 2 * (c - s)) : (c + d) & 0xFFFF;
        if (ro && g) g = (g + d) & 0xFFFF;
        if (g) set.add(c);
      }
    }
  }
  return set;
}

// 1. the page's font rules and the folder
const rules = [...page.matchAll(/@font-face\{([^}]*)\}/g)].map(x => x[1]);
const named = [];
for (const r of rules) {
  const u = [...r.matchAll(/url\(([^)]*)\)/g)].map(x => x[1]);
  if (u.length !== 1 || !/^\/fonts\/[\w.-]+\.woff2$/.test(u[0])) { say("a font rule that does not name one file under /fonts/:", r.slice(0, 80)); continue; }
  if (!/font-display:swap/.test(r)) say("a font rule without font-display:swap:", u[0]);
  named.push(u[0].split("/").pop());
}
if (!rules.length) say("the page has no font rule");
for (const u of page.matchAll(/url\(\s*["']?((?:https?:)?\/\/[^)"']*)/g)) say("an address on another host:", u[1]);
if (/fonts\.googleapis|fonts\.gstatic/.test(page)) say("the page names Google's font service");
const have = fs.existsSync(dir) ? fs.readdirSync(dir) : [];
const files = have.filter(f => f.endsWith(".woff2")).sort();
for (const f of named) if (!files.includes(f)) say("the page names a font file that is not in the folder:", f);
for (const f of files) if (!named.includes(f)) say("a font file the page does not use:", f);
for (const f of files) {
  const lic = f.split("-")[0] + "-OFL.txt";
  if (!have.includes(lic) || !/SIL OPEN FONT LICENSE Version 1\.1/.test(fs.readFileSync(path.join(dir, lic), "utf8"))) say("no licence text (SIL Open Font License 1.1) beside", f, "expected", lic);
}
if (!have.includes("README.md")) say("the folder has no README.md");

// 2. the characters
const need = new Map();  // character -> where it was first seen
const want = (text, where) => { for (const ch of text) if (ch >= " " && !need.has(ch)) need.set(ch, where); };
for (const l of Object.keys(D)) for (const [k, v] of Object.entries(D[l])) { const plain = v.replace(/<[^>]+>/g, ""); want(plain, l + " " + k); want(plain.toUpperCase(), l + " " + k + " in capitals"); }
let ascii = ""; for (let c = 0x20; c < 0x7F; c++) ascii += String.fromCharCode(c);
want(ascii, "plain letters, digits and marks");
want("ÄÖÜäöüß ÀÂÆÇÈÉÊËÎÏÔŒÙÛÜŸàâæçèéêëîïôœùûüÿ ÌÒìò ÁÉÍÑÓÚÜáéíñóúü¿¡ «»„“”‘’‚‹›…·", "the letters and marks of the five languages");
want("€£¥$¢°×÷±−• ", "signs the page or a browser writes (money, minus, the hard space)");
let total = 0;
for (const f of files) {
  const buf = fs.readFileSync(path.join(dir, f)); total += buf.length;
  let set;
  try { set = charsOf(buf); } catch (e) { say(f + ": cannot be read:", e.message); continue; }
  const miss = [...need].filter(([ch]) => !set.has(ch.codePointAt(0)));
  for (const [ch, where] of miss) say(f + ": lacks", JSON.stringify(ch), "U+" + ch.codePointAt(0).toString(16).toUpperCase().padStart(4, "0"), "(" + where + ")");
  // told, not counted: signs the page writes that a font may leave to the device's own font
  const soft = [..."→ẞ "].filter(ch => !set.has(ch.codePointAt(0))).map(ch => "U+" + ch.codePointAt(0).toString(16).toUpperCase());
  console.log(f.padEnd(34), String(buf.length).padStart(6), "bytes,", String(set.size).padStart(3), "characters" + (soft.length ? ", left to the device's font: " + soft.join(" ") : ""));
}

// 3. the size
if (total > 400 * 1024) say("the font files are larger than 400 kB together:", total, "bytes");
console.log("font rules:", rules.length, "| files:", files.length, "|", total, "bytes |", "characters checked:", need.size, "| problems:", bad);
process.exit(bad ? 1 : 0);
