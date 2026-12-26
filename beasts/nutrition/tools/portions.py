#!/usr/bin/env python3
"""portions.py: work out the grams for a week of meals, the shopping list and a check against the targets.

    python3 tools/portions.py work/<first day>_week/week.json

The Mate drafts the dishes (which ingredients go into which meal); this script does all the arithmetic, from
the catalog `ref/catalog.csv` (values per 100 g, each with its source). It never guesses: an ingredient that is
not in the catalog stops the run with a clear message. Standard library only.

What a household needs is written into week.json, not into this script (`ref/inputs.md` names every field):
who eats and each one's share, guests at a meal, someone away from a meal, a day on which nobody cooks, what is
at home, things to buy that belong to no dish, the shop with its aisle order, and the size of a pack.

It writes, beside week.json: result.json (every number), plan.md, shopping.md and check.md, and the pages for
the phone (tools/pages.py): index.html (the week), recipe-<n>.html (one per dish), shopping.html (to tick).
"""
import csv, datetime, json, math, re, sys, unicodedata
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ in the Mate's folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pages  # noqa: E402  (beside this file)

HERE = Path(__file__).resolve().parent.parent
CATALOG = HERE / "ref" / "catalog.csv"

# Reference intakes of an average adult per day: Regulation (EU) No 1169/2011, Annex XIII, part B.
# A household can set its own in week.json ("targets_per_day").
REFERENCE = {"kcal": 2000.0, "protein_g": 50.0, "carbs_g": 260.0, "fat_g": 70.0}

# Portion bounds per adult per meal, by kind: (least, usual, most) grams. These are kitchen conventions, not
# nutrition facts; they keep the result looking like a meal. Change them here if the household cooks differently.
BOUNDS = {
    "protein": (60, 130, 220), "legume_dry": (30, 70, 110), "legume": (80, 150, 260),
    "carb_dry": (40, 80, 120), "carb_fresh": (100, 220, 400), "veg": (50, 120, 300),
    "cheese": (10, 30, 80), "dairy": (30, 100, 250), "liquid": (20, 80, 200), "fat": (3, 8, 20),
    "nuts": (5, 15, 40), "fruit": (50, 120, 250), "flavour": (1, 4, 15), "sweet": (2, 6, 20),
    "aromatic": (15, 40, 100),
}
# How much a relative miss of the target costs: too little protein or energy weighs most. The protein reference
# is a floor, not a ceiling, so more protein than the target costs almost nothing.
WEIGHTS = {"protein_g": (8.0, 0.02), "kcal": (4.0, 4.0), "carbs_g": (1.0, 1.0), "fat_g": (1.0, 1.0)}  # (under, over)
PULL = 0.5  # how strongly each ingredient is pulled towards its usual amount
PROTEIN_HIGH = 4.0  # protein counts as "high" only above this many times the target
MACROS = ("kcal", "protein_g", "carbs_g", "fat_g")
AISLES = pages.AISLES  # the shop's aisles in the usual walking order, named in five languages

# Amounts a person can cook and buy. A recipe names whole pieces; a piece of HALVES_FROM grams or more (a potato,
# a zucchini) may be cut in half, a lighter one (an egg, a carrot) may not. Where whole pieces would change the
# amount by more than PIECE_FIT (the juice of a quarter lemon), the recipe says grams and the list buys the piece.
HALVES_FROM = 100.0
PIECE_FIT = 0.40
VEG_MAX = 3  # one vegetable (kind "veg") in more dinners of a week than this is a warning in check.md
# The catalog has no column for "meat or fish". A dish counts as vegetarian when nothing in it comes from the
# aisle meat_fish and its only rows of kind "protein" are these:
MEATLESS = {"egg_whole", "tofu_firm"}
PANTRY = {"salt", "black_pepper"}  # a step may name these without the dish listing them
ENOUGH = {"enough", "plenty", "yes", "genug", "reichlich", "ja", "assez", "oui", "suficiente", "bastante", "si", "sí", "abbastanza", "basta", "sì"}
# words of an English catalog name that say nothing about which food it is
EN_SKIP = {"whole", "sweet", "green", "ground", "bell", "black", "greek", "cheese", "sauce", "powder", "juice",
           "breast", "thigh", "with", "from"}
DAYS = (("montag", "monday", "lundi", "lunes", "lunedì", "lunedi"), ("dienstag", "tuesday", "mardi", "martes", "martedì", "martedi"),
        ("mittwoch", "wednesday", "mercredi", "miércoles", "miercoles", "mercoledì", "mercoledi"), ("donnerstag", "thursday", "jeudi", "jueves", "giovedì", "giovedi"),
        ("freitag", "friday", "vendredi", "viernes", "venerdì", "venerdi"), ("samstag", "sonnabend", "saturday", "samedi", "sábado", "sabado", "sabato"),
        ("sonntag", "sunday", "dimanche", "domingo", "domenica"))


def stop(msg):
    print("STOP: " + msg, file=sys.stderr)
    sys.exit(2)


def number(value, what):
    try:
        x = float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        x = float("nan")
    if isinstance(value, bool) or not math.isfinite(x) or x < 0:
        stop(f"{what}: {value!r} is not an amount. Write a number.")
    return x


def load_catalog():
    cat = {}
    for r in csv.DictReader(open(CATALOG, encoding="utf-8")):
        for k in ("kcal", "protein_g", "carbs_g", "fat_g", "fibre_g"):
            r[k] = float(r[k])
        r["piece_g"] = float(r["piece_g"]) if r["piece_g"] else None
        # the shipped catalog has no pack sizes; a catalog that grows the columns pack_g and pack_name_de is read
        r["pack_g"] = float(r["pack_g"]) if r.get("pack_g") else None
        cat[r["id"]] = r
    return cat


def short(name):
    """A name without what stands in brackets, in small letters: "Mia (8 Jahre)" and "mia" are the same person."""
    return re.sub(r"\s*\(.*?\)", "", str(name)).strip().lower()


def guests_of(m):
    """The guests of one meal: [{"name" or None, "count", "share"}]. A bare number means that many adults."""
    g = m.get("guests")
    if not g:
        return []
    if isinstance(g, (str, dict)) or (isinstance(g, (int, float)) and not isinstance(g, bool)):
        g = [g]
    out = []
    for x in g if isinstance(g, list) else [None]:
        if isinstance(x, str):
            x = {"name": x}
        elif isinstance(x, (int, float)) and not isinstance(x, bool):
            x = {"count": x}
        if not isinstance(x, dict):
            stop(f'the guests of "{m.get("title")}" are a list like [{{"name": "Oma"}}, {{"count": 2, "share": 0.5}}].')
        count, share = number(x.get("count", 1), "a guest's count"), number(x.get("share", 1.0), "a guest's share")
        if count < 1 or count != int(count) or share <= 0:
            stop(f'a guest of "{m.get("title")}" needs "count" as a whole number from 1 and "share" above 0 '
                 "(1.0 = eats like an adult, 0.5 = half as much).")
        out.append({"name": str(x["name"]).strip() if x.get("name") else None, "count": int(count), "share": share})
    return out


def at_table(week, m):
    """Who eats this meal: the household without those away, plus the guests. Returns (home, away, guests, heads)."""
    away = m.get("away") or []
    away = {short(a) for a in ([away] if isinstance(away, str) else away)}
    missing = away - {short(p["name"]) for p in week["people"]}
    if missing:
        stop(f'the meal "{m.get("title")}" names {", ".join(sorted(missing))} as away, but "people" has no such name.')
    home = [p for p in week["people"] if short(p["name"]) not in away]
    gone = [str(p["name"]) for p in week["people"] if short(p["name"]) in away]
    guests = guests_of(m)
    heads = sum(float(p["share"]) for p in home) + sum(g["count"] * g["share"] for g in guests)
    if heads <= 0:
        stop(f'nobody eats the meal "{m.get("title")}": everyone is away and there is no guest. Mark the day "off" instead.')
    return home, gone, guests, heads


def check_week(week, cat):
    if not isinstance(week, dict):
        stop("week.json must be an object like ref/week.example.json.")
    for key in ("week_of", "people", "meals"):
        if key not in week:
            stop(f'week.json has no "{key}". See ref/week.example.json.')
    try:
        fine = bool(week["people"]) and all("name" in p and float(p.get("share", 0)) > 0 for p in week["people"])
    except (TypeError, ValueError, AttributeError):
        fine = False
    if not fine:
        stop('every entry of "people" needs "name" and "share" (1.0 = eats like an adult, 0.5 = half as much).')
    if not isinstance(week["meals"], list) or not all(isinstance(m, dict) for m in week["meals"]):
        stop('"meals" is a list of meals. See ref/week.example.json.')
    unknown, cooked = set(), 0
    for m in week["meals"]:
        if not m.get("day") and not m.get("date"):
            stop('a meal has neither "day" nor "date". See ref/week.example.json.')
        if m.get("off"):
            continue
        cooked += 1
        for key in ("title", "ingredients"):
            if key not in m:
                stop(f'a meal has no "{key}". See ref/week.example.json. A day on which nobody cooks is '
                     '{"day": "...", "off": "why"}.')
        if not m["ingredients"] or not all(isinstance(i, dict) for i in m["ingredients"]):
            stop(f'the meal "{m["title"]}" needs ingredients like {{"id": "pasta_dry"}}.')
        for ing in m["ingredients"]:
            if ing.get("id") not in cat:
                unknown.add(str(ing.get("id")))
    if unknown:
        stop("not in the catalog: " + ", ".join(sorted(unknown)) + ". Use only ids from ref/catalog.csv "
             "(column id), or add the ingredient first (skill add-ingredient). Nothing was computed.")
    if not cooked:
        stop('no meal is cooked: every entry of "meals" is marked "off". A plan needs at least one dish.')


def shop_of(week):
    """The shop's name and its aisles in walking order. Aisles the person did not name follow in the usual order."""
    shop = week.get("shop")
    shop = {"name": shop} if isinstance(shop, str) else (shop if isinstance(shop, dict) else {})
    named = shop.get("aisle_order") or week.get("aisle_order") or []
    wrong = [a for a in named if a not in AISLES] if isinstance(named, list) else [str(named)]
    if wrong:
        stop('"aisle_order" names an aisle the list does not have: ' + ", ".join(map(str, wrong))
             + ". The aisles are: " + ", ".join(AISLES) + ".")
    order = list(dict.fromkeys(named)) + [a for a in AISLES if a not in named]
    return (str(shop["name"]).strip() if shop.get("name") else None), order


def pack_sizes(week, cat):
    """What one pack holds, by ingredient id: {"g": grams, "name": the pack's word or None}. From week.json
    ("packs": what the person's shop sells), else from the catalog where it has the column."""
    packs = {i: {"g": it["pack_g"], "name": it.get("pack_name_de") or None} for i, it in cat.items() if it["pack_g"]}
    given = {**((week.get("shop") or {}).get("packs") or {} if isinstance(week.get("shop"), dict) else {}),
             **(week.get("packs") or {})}
    unknown = sorted(str(i) for i in given if i not in cat)
    if unknown:
        stop('"packs" names ids that are not in the catalog: ' + ", ".join(unknown) + ".")
    for i, p in given.items():
        p = p if isinstance(p, dict) else {"g": p}
        g = number(p.get("g", p.get("grams")), f'the pack of "{i}"')
        if g <= 0:
            stop(f'the pack of "{i}" needs its grams, like {{"g": 500, "name": "Packung"}}.')
        packs[i] = {"g": g, "name": str(p["name"]).strip() if p.get("name") else None}
    return packs


def grams_of(spec, it, pack, where, enough_ok=False):
    """An amount from week.json in grams. A number is grams; also {"g": 300}, {"pieces": 6}, {"packs": 2},
    "300 g", "1,5 kg". Where `enough_ok`, the word "enough" returns None: there is as much as the week needs."""
    if isinstance(spec, bool) or (isinstance(spec, str) and spec.strip().lower() in ENOUGH):
        if enough_ok and spec is not False:
            return None
        stop(f'{where}: give an amount for "{it["id"]}".')
    if isinstance(spec, str):
        m = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*(kg|g)?\s*", spec.lower())
        if not m:
            stop(f'{where}: "{spec}" for "{it["id"]}" is not an amount. Write grams as a number, {{"pieces": 6}}, '
                 '{"packs": 2}' + (' or "enough".' if enough_ok else "."))
        return number(m.group(1), where) * (1000.0 if m.group(2) == "kg" else 1.0)
    if isinstance(spec, dict):
        total, seen = 0.0, False
        for key, per in (("g", 1.0), ("grams", 1.0), ("kg", 1000.0), ("pieces", it["piece_g"]), ("packs", pack and pack["g"])):
            if spec.get(key) is None:
                continue
            if not per:
                stop(f'{where}: "{it["id"]}" is given in {key}, but ' + (
                    "the catalog does not count it in pieces." if key == "pieces" else
                    'no pack size is known for it. Add it to "packs" in week.json.') + " Or give grams.")
            total, seen = total + number(spec[key], where) * per, True
        if seen:
            return total
    if isinstance(spec, (int, float)):
        return number(spec, where)
    stop(f'{where}: the amount for "{it["id"]}" must be grams as a number, {{"pieces": 6}} or {{"packs": 2}}'
         + (', or "enough".' if enough_ok else "."))


def dated(week, lang, notes):
    """The entries of "meals" with their day and date, in the order of the dates where every entry has one."""
    try:
        start = datetime.date.fromisoformat(str(week["week_of"]))
    except ValueError:
        start = None
        notes.append(f'"week_of" is not a date like 2026-12-28 ("{week["week_of"]}"), so the pages show no dates.')
    out = []
    for m in week["meals"]:
        date, word = None, str(m.get("day") or "").strip()
        if m.get("date"):
            try:
                date = datetime.date.fromisoformat(str(m["date"]))
            except ValueError:
                notes.append(f'the date "{m["date"]}" is not like 2026-12-28 and was left out.')
        if date is None and start and word:
            hit = [n for n, names in enumerate(DAYS) if word.lower().startswith(names)]
            if hit:
                date = start + datetime.timedelta(days=(hit[0] - start.weekday()) % 7)
        out.append((m, word or (pages.weekday(date, lang) if date else ""), date))
    if all(d for _, _, d in out):
        out.sort(key=lambda x: x[2])
    return out


def plain(text):
    """Small letters without accents, for sorting names and for comparing words."""
    text = str(text).lower().replace("ß", "ss")
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def stem(word):
    w = plain(word)
    for end in ("en", "es", "e", "n", "s"):
        if len(w) > 4 and w.endswith(end):
            return w[:-len(end)]
    return w


def words_of(it):
    """The words a cooking step would use for a catalog row. The catalog names a row in German and English only."""
    out = set()
    de = re.sub(r"\(.*?\)", "", it["name_de"]).split()
    if de:
        out.add(de[1] if len(de) > 1 and de[1][:1].isupper() else de[0])
    for w in re.findall(r"[^\W\d_]+", re.sub(r"\(.*?\)", "", it["name_en"]).split(",")[0].lower()):
        if w not in EN_SKIP:
            out.add(w)
    return {stem(w) for w in out if len(w) > 3}


def strange_steps(steps, items, cat):
    """Steps that name a food of the catalog which the dish does not hold: [(step number, the word)]."""
    mine = set().union(*(words_of(it) for it in items)) if items else set()
    ids = {it["id"] for it in items} | PANTRY
    found = []
    for n, step in enumerate(steps, 1):
        for word in re.findall(r"[^\W\d_]+", str(step)):
            s = stem(word)
            if len(s) < 4 or any(w.endswith(s) for w in mine):
                continue
            named = {i for i, it in cat.items() if s in it["words"]}
            if named and not named & ids and (n, word) not in found:
                found.append((n, word))
    return found


def macros(grams, items):
    out = dict.fromkeys(MACROS, 0.0)
    for g, it in zip(grams, items):
        for k in MACROS:
            out[k] += g * it[k] / 100.0
    return out


def cost(grams, items, usual, target):
    m = macros(grams, items)
    c = 0.0
    for k in MACROS:
        d = (m[k] - target[k]) / target[k]
        c += WEIGHTS[k][0 if d < 0 else 1] * d * d
    for g, u in zip(grams, usual):
        c += PULL * ((g - u) / u) ** 2
    return c


def solve(items, lo, hi, usual, fixed, target):
    """Grams per adult for one meal: coordinate descent with a golden-section search inside each bound."""
    x = [fixed[i] if fixed[i] is not None else usual[i] for i in range(len(items))]
    phi = (math.sqrt(5) - 1) / 2
    for _ in range(60):
        moved = 0.0
        for i in range(len(x)):
            if fixed[i] is not None:
                continue
            a, b, before = lo[i], hi[i], x[i]
            for _ in range(40):
                c1, c2 = b - phi * (b - a), a + phi * (b - a)
                x[i] = c1
                f1 = cost(x, items, usual, target)
                x[i] = c2
                f2 = cost(x, items, usual, target)
                if f1 < f2:
                    b = c2
                else:
                    a = c1
            new = (a + b) / 2
            moved = max(moved, abs(new - before))  # against the amount before this search, not the search's last try
            x[i] = new
        if moved < 0.05:
            break
    return x


def nice(grams, item):
    """Round an amount for cooking: whole pieces (halves only of big ones) where that fits, else grams to fives.
    Returns (grams, pieces or None)."""
    if item["piece_g"]:
        step = 0.5 if item["piece_g"] >= HALVES_FROM else 1.0
        pieces = max(step, math.floor(grams / item["piece_g"] / step + 0.5) * step)
        if abs(pieces * item["piece_g"] - grams) <= PIECE_FIT * grams:
            return pieces * item["piece_g"], pieces
    step = 1 if grams < 20 else 5
    return max(step, round(grams / step) * step), None


def main():
    if len(sys.argv) != 2:
        stop("usage: python3 tools/portions.py work/<first day>_week/week.json")
    path = Path(sys.argv[1])
    try:
        week = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        stop(f"cannot read {path}: {e}")
    cat = load_catalog()
    for it in cat.values():
        it["words"] = words_of(it)
    check_week(week, cat)
    notes = []  # what the Mate should know about its inputs; they go into check.md
    lang = pages.lang_of(week.get("language", "de"))  # de, en, fr, es or it
    name = lambda it: it["name_de"] if lang == "de" else it["name_en"]  # the catalog names things in two languages
    day = {k: float(v) for k, v in {**REFERENCE, **(week.get("targets_per_day") or {})}.items() if k in REFERENCE}
    share_of_day = float(week.get("meal_share", 0.35))  # the part of the day this meal covers
    target = {k: day[k] * share_of_day for k in MACROS}
    shop, order = shop_of(week)
    packs = pack_sizes(week, cat)

    result = {"week_of": week["week_of"], "language": lang, "people": [str(p["name"]) for p in week["people"]],
              "shop": shop, "aisle_order": order, "target_per_adult_per_meal": target, "meals": []}
    need, veg, n = {}, {}, 0
    for m, word, date in dated(week, lang, notes):
        entry = {"day": word, "date": date.isoformat() if date else None}
        if m.get("off"):
            why = m["off"] if isinstance(m["off"], str) else (m.get("note") or "")
            result["meals"].append({**entry, "off": True, "note": str(why).strip()})
            continue
        n += 1
        home, gone, guests, heads = at_table(week, m)
        items = [cat[i["id"]] for i in m["ingredients"]]
        b = [BOUNDS[it["kind"]] for it in items]
        fixed = [number(i["fixed_g"], f'"fixed_g" of {i["id"]}') if i.get("fixed_g") is not None else None
                 for i in m["ingredients"]]
        x = solve(items, [v[0] for v in b], [v[2] for v in b], [v[1] for v in b], fixed, target)
        rows = []
        for g, it in zip(x, items):
            total, pieces = nice(g * heads, it)
            rows.append({"id": it["id"], "name": name(it), "per_adult_g": round(g), "household_g": round(total),
                         "pieces": pieces, "piece_name": it["piece_name_de"] if pieces else None})
            need[it["id"]] = need.get(it["id"], 0.0) + total
        for i in {it["id"] for it in items if it["kind"] == "veg"}:
            veg[i] = veg.get(i, 0) + 1
        got = macros(x, items)
        light = {}
        for k in MACROS:
            d = (got[k] - target[k]) / target[k]
            if k == "protein_g":
                light[k] = "low" if d < -0.15 else ("high" if got[k] > PROTEIN_HIGH * target[k] else "ok")
            else:
                light[k] = "ok" if abs(d) <= 0.15 else ("low" if d < 0 else "high")
        meat = [it for it in items if it["aisle"] == "meat_fish" or (it["kind"] == "protein" and it["id"] not in MEATLESS)]
        if m.get("vegetarian") is True and any(it["aisle"] == "meat_fish" for it in items):
            stop(f'the meal "{m["title"]}" is marked vegetarian but holds '
                 + ", ".join(name(it) for it in items if it["aisle"] == "meat_fish") + ".")
        shares = [{"name": str(p["name"]), "share": float(p["share"])} for p in home if float(p["share"]) != 1.0]
        shares += [{"name": g["name"], "share": g["share"]} for g in guests if g["name"] and g["share"] != 1.0]
        result["meals"].append({
            **entry, "n": n, "title": str(m["title"]), "steps": [str(s) for s in m.get("steps") or []],
            "ingredients": rows, "people": [str(p["name"]) for p in home], "away": gone,
            "guests": {"names": [g["name"] for g in guests if g["name"]], "count": sum(g["count"] for g in guests)},
            "heads": round(heads, 2), "shares": shares,
            "vegetarian": bool(m["vegetarian"]) if isinstance(m.get("vegetarian"), bool) else not meat,
            "mains": sorted(it["id"] for it in items if it["kind"] == "protein"),
            "per_adult": {k: round(v, 1) for k, v in got.items()}, "check": light,
            "strange": strange_steps(m.get("steps") or [], items, cat)})
    cooked = [m for m in result["meals"] if not m.get("off")]

    # what is at home: grams by id, or "enough". The older name "in_stock" is read too.
    stock = {}
    for key in ("in_stock", "at_home", "also_buy"):
        if not isinstance(week.get(key) or ([] if key == "also_buy" else {}), list if key == "also_buy" else dict):
            stop(f'"{key}" has the wrong shape. See ref/inputs.md and ref/week.example.json.')
    for i, spec in {**(week.get("in_stock") or {}), **(week.get("at_home") or {})}.items():
        if i not in cat:
            notes.append(f'at_home: "{i}" is not an id of the catalog and was left out.')
            continue
        stock[i] = grams_of(spec, cat[i], packs.get(i), "at_home", enough_ok=True)

    # things to buy that belong to no dish: a catalog row joins that row's line, anything else is a line of its own
    more, said, free = {}, {}, []
    for x in week.get("also_buy") or []:
        x = {"name": x} if isinstance(x, str) else x
        if not isinstance(x, dict) or not (x.get("id") or x.get("name")):
            stop('every entry of "also_buy" needs an "id" of the catalog with an amount, or a "name" with the amount '
                 'in words: {"id": "milk_whole", "grams": 2000} or {"name": "Kaffee", "amount": "1 Packung"}.')
        note = str(x["note"]).strip() if x.get("note") else None
        if x.get("id"):
            i = x["id"]
            if i not in cat:
                stop(f'also_buy: "{i}" is not an id of the catalog. Give it as a "name" with its "amount" in words.')
            said.setdefault(i, {"text": [], "note": []})
            spec = {k: x[k] for k in ("g", "grams", "kg", "pieces", "packs") if x.get(k) is not None}
            if spec:
                more[i] = more.get(i, 0.0) + grams_of(spec, cat[i], packs.get(i), "also_buy")
            elif x.get("amount"):
                said[i]["text"].append(str(x["amount"]).strip())
            else:
                stop(f'also_buy: "{i}" needs an amount: "grams", "pieces", "packs", or "amount" in words.')
            if note:
                said[i]["note"].append(note)
        else:
            aisle = x.get("aisle") or "other"
            if aisle not in AISLES:
                stop(f'also_buy: "{x["name"]}" names the aisle "{aisle}". The aisles are: ' + ", ".join(AISLES) + ".")
            free.append({"id": f"also-{len(free) + 1}", "name": str(x["name"]).strip(), "aisle": aisle, "grams": 0,
                         "text": str(x["amount"]).strip() if x.get("amount") else None, "note": note})

    shopping, at_home = [], []
    for i in list(dict.fromkeys(list(need) + list(more) + list(said))):
        it, pk = cat[i], packs.get(i)
        total = need.get(i, 0.0) + more.get(i, 0.0)
        have = stock.get(i, 0.0)  # None: enough
        used = total if have is None else min(total, have)
        buy = total - used
        piece = {"piece_g": it["piece_g"], "piece_name": it["piece_name_de"] or None}
        if used >= 0.5:
            at_home.append({"id": i, "name": name(it), "used_g": round(used), "have_g": None if have is None else round(have),
                            "covers": buy < 0.5, **piece})
        text = " + ".join(said.get(i, {}).get("text", [])) or None
        if buy < 0.5 and not text:
            continue
        row = {"id": i, "name": name(it), "aisle": it["aisle"], "grams": round(buy) if buy >= 0.5 else 0,
               "need_g": round(total), "at_home_g": round(used), "pieces": None, "packs": None, "pack_g": None,
               "pack_name": None, "text": text, "note": ", ".join(said.get(i, {}).get("note", [])) or None, **piece}
        if row["grams"] and pk:   # whole packs, rounded up
            row.update(packs=math.ceil(buy / pk["g"] - 1e-9), pack_g=round(pk["g"]), pack_name=pk["name"])
        elif row["grams"] and it["piece_g"]:   # whole pieces, rounded up
            row["pieces"] = math.ceil(buy / it["piece_g"] - 1e-9)
        shopping.append(row)
    shopping += free
    result["shopping"] = sorted(shopping, key=lambda s: (order.index(s["aisle"]), plain(s["name"])))
    result["at_home"] = sorted(at_home, key=lambda s: plain(s["name"]))

    # what to look at again: one vegetable too often, the same main protein on two days in a row, a step's wording
    warn = []
    for i, k in sorted(veg.items(), key=lambda v: -v[1]):
        if k > VEG_MAX:
            warn.append(f'{name(cat[i])} ({i}) is in {k} of {len(cooked)} dinners. One vegetable belongs in at most '
                        f'{VEG_MAX} dinners of a week: swap it in some dishes (ref/rules.md, rule 4).')
    for a, b in zip(cooked, cooked[1:]):
        if a["date"] and b["date"]:
            next_day = (datetime.date.fromisoformat(b["date"]) - datetime.date.fromisoformat(a["date"])).days == 1
        else:
            next_day = True
        both = sorted(set(a["mains"]) & set(b["mains"]))
        if next_day and both:
            warn.append(f'{a["day"]} and {b["day"]} both have {", ".join(name(cat[i]) for i in both)}. Do not repeat '
                        "the main protein on two days in a row (ref/rules.md, rule 4).")
    for m in cooked:
        for k, word in m.pop("strange"):
            warn.append(f'{m["day"]}, "{m["title"]}": step {k} names "{word}", which is not among the dish\'s '
                        "ingredients. Add it to the dish or change the step (ref/rules.md, rule 9).")
    result["warnings"], result["notes"] = warn, notes
    out = path.parent
    (out / "result.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")

    T = pages.TEXT[lang]
    head = pages.span_of(result, lang)
    plan = [f'# {T["plan"]}, {head}', "", " ".join(s + "." for s in pages.facts(result, lang))]
    for m in result["meals"]:
        when = ", ".join(x for x in (m["day"], pages.day_date(m["date"], lang)) if x)
        if m.get("off"):
            plan += ["", f'## {when}: {T["off"]}'] + (["", m["note"]] if m["note"] else [])
            continue
        marks = pages.marks(m, lang)
        plan += ["", f'## {when}: {m["title"]}', ""] + ([" · ".join(text for _, text in marks), ""] if marks else [])
        plan += ["- " + pages.line(r["name"], pages.cook(r, lang, each=False)) for r in m["ingredients"]]
        if m["steps"]:
            plan += [""] + [f"{k}. {s}" for k, s in enumerate(m["steps"], 1)]
        plan += ["", pages.macros(m["per_adult"], lang)]
    (out / "plan.md").write_text("\n".join(plan) + "\n", encoding="utf-8")

    shop_md = [f'# {T["shopping"]}, {head}'] + (["", T["shop_at"].format(shop=shop) + "."] if shop else [])
    for aisle in order:
        rows = [s for s in result["shopping"] if s["aisle"] == aisle]
        if rows:
            shop_md += ["", "## " + pages.aisle(aisle, lang), ""]
            shop_md += ["- [ ] " + pages.line(s["name"], pages.buy(s, lang), s.get("note")) for s in rows]
    if not result["shopping"]:
        shop_md += ["", T["nothing"]]
    if result["at_home"]:
        shop_md += ["", "## " + T["home"], "", T["home_hint"], ""]
        shop_md += ["- " + pages.line(s["name"], pages.home(s, lang)) for s in result["at_home"]]
    (out / "shopping.md").write_text("\n".join(shop_md) + "\n", encoding="utf-8")

    chk = ["# Check against the targets (per adult, per meal)", "",
           f'Target: {target["kcal"]:.0f} kcal, {target["protein_g"]:.0f} g protein, {target["carbs_g"]:.0f} g '
           f'carbohydrates, {target["fat_g"]:.0f} g fat ({share_of_day:.0%} of the day). ok = within 15 %; protein is ok from '
           f'15 % below the target up to {PROTEIN_HIGH:g} times it.', "",
           "| Meal | kcal | protein | carbohydrates | fat |", "|---|---|---|---|---|"]
    for m in cooked:
        a, c = m["per_adult"], m["check"]
        chk.append(f'| {m["day"]}: {m["title"]} | {a["kcal"]:.0f} {c["kcal"]} | {a["protein_g"]:.0f} g {c["protein_g"]} | '
                   f'{a["carbs_g"]:.0f} g {c["carbs_g"]} | {a["fat_g"]:.0f} g {c["fat_g"]} |')
    chk += ["", "## Variety and steps", ""] + ([f"- WARNING: {w}" for w in warn] or ["Nothing to note."])
    if notes:
        chk += ["", "## Inputs", ""] + [f"- {x}" for x in notes]
    (out / "check.md").write_text("\n".join(chk) + "\n", encoding="utf-8")
    bad = sum(1 for m in cooked for v in m["check"].values() if v != "ok")
    made = pages.write(out, result, lang)
    print(f'done: {len(cooked)} meals, {len(result["shopping"])} things to buy, {len(result["at_home"])} taken from '
          f'home, {bad} values outside the targets, {len(warn)} warning{"" if len(warn) == 1 else "s"} (see check.md). Files in {out}: plan.md, '
          f'shopping.md, check.md, result.json, and the pages {made[0]} (the week), {made[-1]} (the list to tick) '
          f'and one recipe page per dish.')


if __name__ == "__main__":
    main()
