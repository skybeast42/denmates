# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""Try the planner's tools the way a Mate runs them: the example week, and a family's week with guests on two
days, a day without cooking, things at home and things to buy that belong to no dish. Checks the numbers and
the files, the ones `bench_models.py` (task de-meals) looks for among them. Then the list as a small program (tools/share.py,
tools/shopping_app.py), with a stand-in for den-serve; in a browser and with the box's own server: check_serve_page.py.
usage: check_planner.py <apps/den folder> <empty scratch folder>
The weeks stay in <scratch folder>/nutrition/work/, so the pages can be opened and looked at.
"""
import csv, hashlib, http.client, json, math, os, re, shutil, socket, subprocess, sys, time
from pathlib import Path

app, scratch = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
src = app / "beasts" / "nutrition"
mate = scratch / "nutrition"
shutil.rmtree(mate, ignore_errors=True)
shutil.copytree(src, mate)  # as den-spawn lays the planner's files into the Mate's folder

bad, count = [], 0


def ok(cond, what):
    global count
    count += 1
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        bad.append(what)


def run(folder, week):
    """Write week.json into work/<folder>/ and run the script on it, from the Mate's folder."""
    d = mate / "work" / folder
    d.mkdir(parents=True, exist_ok=True)
    (d / "week.json").write_text(json.dumps(week, ensure_ascii=False, indent=1), encoding="utf-8")
    r = subprocess.run([sys.executable, "tools/portions.py", f"work/{folder}/week.json"], cwd=mate, capture_output=True, text=True)
    res = json.loads((d / "result.json").read_text(encoding="utf-8")) if r.returncode == 0 else None
    return d, r, res


def text(d, name):
    return (d / name).read_text(encoding="utf-8")


def by_id(rows):
    return {r["id"]: r for r in rows}


def dish(res, day):
    return next(m for m in res["meals"] if m["day"] == day)


def heads_of(md):
    return [h[3:] for h in md.splitlines() if h.startswith("## ")]


cat = {r["id"]: r for r in csv.DictReader(open(src / "ref" / "catalog.csv", encoding="utf-8"))}
piece = {i: float(r["piece_g"]) for i, r in cat.items() if r["piece_g"]}
FILES = ("index.html", "shopping.html", "plan.md", "shopping.md", "check.md", "result.json")
DATED = re.compile(r"\d{4}-\d{2}-\d{2}_[a-z0-9][a-z0-9-]*$")   # the folder name bench_models.py asks for
FROM_THE_NET = re.compile(r"""(?:src|href)\s*=\s*["']?(?:https?:)?//|@import|url\(|<link|<script[^>]+src""")

# ---------- the two weeks ----------
example = json.loads(text(src / "ref", "week.example.json"))
family = {
    "week_of": "2027-01-04", "language": "de",
    "people": [{"name": "Anna", "share": 1.0}, {"name": "Ben", "share": 1.0}, {"name": "Mia (8 Jahre)", "share": 0.6},
               {"name": "Leo (5 Jahre)", "share": 0.5}],
    "meal_share": 0.35,
    "shop": {"name": "Aldi Süd", "aisle_order": ["bakery", "produce", "chilled", "meat_fish", "dry_goods", "canned", "oils_spices", "frozen"]},
    "packs": {"pasta_dry": {"g": 500, "name": "Packung"}, "tomatoes_crushed_canned": {"g": 400, "name": "Dose"},
              "milk_whole": {"g": 1000, "name": "Flasche"}, "butter": {"g": 250, "name": "Stück"},
              "egg_whole": {"g": 500, "name": "Packung"}, "wheat_flour": 1000},
    "at_home": {"potatoes": 1000, "pasta_dry": 250, "egg_whole": {"pieces": 6}, "tomatoes_crushed_canned": {"packs": 2},
                "olive_oil": "enough", "rice_white_raw": "enough", "chicken_breast_raw": "400 g", "sugar": 500},
    "also_buy": [{"id": "milk_whole", "packs": 2, "note": "Frühstück"}, {"id": "butter", "packs": 1, "note": "Frühstück"},
                 {"name": "Brötchen", "amount": "8 Stück", "aisle": "bakery"}, {"name": "Spülmittel", "amount": "1 Flasche"}],
    "meals": [
        {"day": "Montag", "title": "Spaghetti mit Tomatensoße, dazu Möhren- und Gurkensticks",
         "ingredients": [{"id": "pasta_dry"}, {"id": "tomatoes_crushed_canned"}, {"id": "onions"}, {"id": "garlic", "fixed_g": 3},
                         {"id": "olive_oil"}, {"id": "parmesan", "fixed_g": 15}, {"id": "carrots", "fixed_g": 40}, {"id": "cucumber"}],
         "steps": ["Zwiebel und Knoblauch fein hacken und im Olivenöl glasig anschwitzen.",
                   "Gehackte Tomaten dazugeben, 15 Minuten leise köcheln lassen und mit Salz und Pfeffer würzen.",
                   "In der Zeit die Spaghetti nach Packungsangabe kochen. Möhren und Gurke in Sticks schneiden.",
                   "Spaghetti mit der Soße mischen, Parmesan darüber reiben und die Gemüsesticks dazu auf den Tisch stellen."]},
        {"day": "Dienstag", "title": "Pfannkuchen mit Apfel",
         "ingredients": [{"id": "wheat_flour"}, {"id": "egg_whole"}, {"id": "milk_whole"}, {"id": "butter"}, {"id": "apples"},
                         {"id": "sugar", "fixed_g": 8}],
         "steps": ["Mehl, Eier, Milch und eine Prise Salz zu einem glatten Teig verrühren und 10 Minuten stehen lassen.",
                   "Äpfel in dünne Spalten schneiden.",
                   "Etwas Butter in der Pfanne schmelzen, eine Kelle Teig hineingeben, Apfelspalten darauf verteilen und von beiden Seiten goldbraun backen.",
                   "Mit Zucker bestreuen und warm servieren."]},
        {"day": "Mittwoch", "title": "Risotto mit Schweinefilet, Erbsen und Möhren", "away": ["Ben"],
         "ingredients": [{"id": "rice_white_raw"}, {"id": "pork_tenderloin_raw"}, {"id": "green_peas_frozen"}, {"id": "carrots", "fixed_g": 70},
                         {"id": "onions"}, {"id": "olive_oil"}, {"id": "butter"}, {"id": "parmesan", "fixed_g": 15}],
         "steps": ["Zwiebel fein hacken, Möhren klein würfeln. Beides im Olivenöl anschwitzen, den Reis dazugeben und 1 Minute mitrühren.",
                   "Nach und nach heißes Wasser angießen und 18 Minuten leise köcheln lassen. Die Erbsen in den letzten 5 Minuten dazugeben.",
                   "Das Schweinefilet in Streifen schneiden, salzen und in einer Pfanne 3 bis 4 Minuten braten.",
                   "Butter und Parmesan unter den Reis rühren und das Fleisch darauf verteilen."]},
        {"day": "Donnerstag", "off": "Bei Freunden eingeladen"},
        {"day": "Freitag", "title": "Couscous mit Kichererbsen, Zucchini und Feta",
         "ingredients": [{"id": "couscous_dry"}, {"id": "chickpeas_canned_drained"}, {"id": "zucchini"}, {"id": "carrots", "fixed_g": 50},
                         {"id": "feta"}, {"id": "olive_oil"}, {"id": "lemon_juice", "fixed_g": 10}],
         "steps": ["Couscous mit kochendem Wasser übergießen und zugedeckt 5 Minuten quellen lassen.",
                   "Zucchini und Möhren würfeln und im Olivenöl 8 Minuten braten. Kichererbsen dazugeben und heiß werden lassen.",
                   "Alles mischen, mit Zitronensaft abschmecken, Feta darüber bröseln und mit Brokkoli servieren."]},
        {"day": "Samstag", "title": "Hähnchen aus dem Ofen mit Kartoffeln, Zucchini und Möhren",
         "guests": [{"name": "Oma", "share": 1.0}, {"name": "Opa", "share": 1.0}],
         "ingredients": [{"id": "chicken_breast_raw"}, {"id": "potatoes"}, {"id": "zucchini"}, {"id": "carrots", "fixed_g": 60},
                         {"id": "onions"}, {"id": "garlic", "fixed_g": 3}, {"id": "olive_oil"}, {"id": "lemon_juice", "fixed_g": 10}],
         "steps": ["Backofen auf 200 Grad vorheizen. Kartoffeln in Spalten, Möhren und Zwiebeln in Stücke schneiden, Zucchini in dicke Scheiben.",
                   "Kartoffeln, Möhren und Zwiebeln auf einem Blech mit der Hälfte des Olivenöls mischen und 20 Minuten backen.",
                   "Hähnchenbrust mit dem restlichen Öl, gehacktem Knoblauch und Zitronensaft einreiben.",
                   "Zucchini unter das Gemüse mischen, Hähnchen darauflegen und alles weitere 20 bis 25 Minuten backen."]},
        {"day": "Sonntag", "title": "Nudelauflauf mit Hackfleisch, Tomaten und Mozzarella",
         "guests": [{"name": "Oma", "share": 1.0}, {"name": "Opa", "share": 1.0}],
         "ingredients": [{"id": "pasta_dry"}, {"id": "ground_beef_10_fat_raw"}, {"id": "tomatoes_crushed_canned"}, {"id": "carrots", "fixed_g": 30},
                         {"id": "onions"}, {"id": "garlic", "fixed_g": 3}, {"id": "olive_oil"}, {"id": "mozzarella"}, {"id": "parmesan", "fixed_g": 10}],
         "steps": ["Backofen auf 200 Grad vorheizen. Kurze Nudeln knapp bissfest kochen.",
                   "Zwiebel und Knoblauch hacken, Möhren fein reiben. Alles im Olivenöl anschwitzen, das Hackfleisch dazugeben und krümelig braten.",
                   "Gehackte Tomaten dazugeben, 10 Minuten köcheln lassen und würzen.",
                   "Nudeln und Soße in einer Auflaufform mischen, Mozzarella und Parmesan darüber verteilen und 20 Minuten backen."]},
    ],
}


def part(fn):
    """Run one part. If the result is so wrong that the check itself stops, that is a failed check, and the
    next part still runs."""
    try:
        fn()
    except Exception as err:
        ok(False, f"{fn.__doc__}: the check stopped at {type(err).__name__}: {err}")


def part_1():
    """the example week, as shipped"""
    global d1
    d1, r1, res1 = run("2026-12-28_week", example)
    ok(r1.returncode == 0 and r1.stdout.startswith("done: 2 meals, 10 things to buy, 3 taken from home"), "the example week runs: " + (r1.stdout or r1.stderr).strip()[:118])
    ok(all((d1 / f).exists() for f in FILES + ("recipe-1.html", "recipe-2.html")) and not (d1 / "recipe-3.html").exists(),
       "its files: the week, two recipes, the list, plan.md, shopping.md, check.md, result.json; no page for the day off")
    ok(DATED.match(d1.name) is not None and (d1 / "week.json").exists()
       and all((d1 / f).exists() for f in ("index.html", "shopping.html", "recipe-1.html", "recipe-2.html", "shopping.md")),
       "what bench_models.py (de-meals) looks for is there: a dated folder with week.json, index.html, shopping.html, recipe-1.html, recipe-2.html, shopping.md")
    mon, tue = dish(res1, "Montag"), dish(res1, "Dienstag")
    m_ing, t_ing = by_id(mon["ingredients"]), by_id(tue["ingredients"])
    ok(m_ing["pasta_dry"]["household_g"] == 175 and m_ing["onions"]["pieces"] == 1 and mon["heads"] == 2.6,
       "Monday for two adults and a child (2.6 portions): 175 g pasta, one onion")
    ok(m_ing["garlic"]["pieces"] == 3 and "3 Zehen" in text(d1, "plan.md") and "2,5" not in text(d1, "plan.md"),
       "garlic is 3 whole cloves (2,5 before)")
    _, _, plain = run("2026-12-21_week", {**example, "meals": [{k: v for k, v in m.items() if k != "guests"} for m in example["meals"]]})
    chicken, alone = t_ing["chicken_breast_raw"]["household_g"], by_id(dish(plain, "Dienstag")["ingredients"])["chicken_breast_raw"]["household_g"]
    # the same amount per portion with and without the guests; each amount for the table is rounded to 5 g
    ok(tue["heads"] == 4.1 and alone == 365 and chicken == 580 and abs(chicken / 4.1 - alone / 2.6) <= 2.5 / 4.1 + 2.5 / 2.6,
       f"Tuesday's guests are counted: an adult and a child of 0.5 make 4.1 portions, chicken {alone} g becomes {chicken} g")
    ok(tue["guests"] == {"names": ["Oma", "Tim (6 Jahre)"], "count": 2} and mon["vegetarian"] and not tue["vegetarian"],
       "Tuesday knows its guests; Monday is marked vegetarian, Tuesday is not")
    ok([(m["day"], m["date"]) for m in res1["meals"]] == [("Montag", "2026-12-28"), ("Dienstag", "2026-12-29"), ("Mittwoch", "2026-12-30")]
       and res1["meals"][2].get("off") and res1["meals"][2]["note"] == "Bei Freunden eingeladen",
       "each day has its date, worked out from week_of; Wednesday is a day without cooking, with its reason")
    shop1 = by_id(res1["shopping"])
    ok((shop1["pasta_dry"]["packs"], shop1["pasta_dry"]["pack_g"], shop1["pasta_dry"]["grams"]) == (1, 500, 175)
       and shop1["tomatoes_crushed_canned"]["packs"] == 1 and "- [ ] Tomaten gehackt (Dose): 1 Dose (je 400 g, gebraucht: 305 g)" in text(d1, "shopping.md"),
       "whole packs where week.json names the pack: 1 Packung pasta, 1 Dose tomatoes, the grams needed beside it")
    ok(shop1["egg_whole"]["pieces"] == 6 and shop1["egg_whole"]["note"] == "Frühstück" and shop1["also-1"]["text"] == "1 Packung"
       and shop1["also-1"]["aisle"] == "dry_goods", "things that belong to no dish are on the list: 6 eggs for breakfast, the coffee in the person's words")
    home1 = by_id(res1["at_home"])
    ok(set(home1) == {"olive_oil", "rice_white_raw", "onions"} and not set(home1) & set(shop1) and home1["olive_oil"]["have_g"] is None
       and home1["rice_white_raw"]["used_g"] == 410 and "## Schon zu Hause" in text(d1, "shopping.md"),
       'what is at home is off the list and in its own block: oil ("enough"), 410 g of 500 g rice, the one onion')
    ok(heads_of(text(d1, "shopping.md")) == ["Obst und Gemüse", "Kühlregal", "Fleisch und Fisch", "Trockenwaren", "Konserven", "Öl und Gewürze", "Schon zu Hause"],
       "the list follows the shop's aisle order from week.json")
    week1 = text(d1, "index.html")
    ok(all(w in week1 for w in ("28. bis 30. Dezember 2026", "Für Anna, Ben und Mia (8 Jahre)", "2 Abendessen", "Einkauf: Markthalle",
                                "vegetarisch", "mit Oma und Tim (6 Jahre)", "Es wird nicht gekocht", "Bei Freunden eingeladen")),
       "the week's page has the short head (dates, who eats, how many dinners, the shop) and the marks")
    ok("Nothing to note." in text(d1, "check.md") and "WARNING" not in text(d1, "check.md"), "check.md has no warning for the example")


def part_2():
    """a family's week: guests on two days, a day off, someone away, things at home, extra things"""
    d2, r2, res2 = run("2027-01-04_week", family)
    ok(r2.returncode == 0 and r2.stdout.startswith("done: 6 meals"), "the family's week runs: " + (r2.stdout or r2.stderr).strip()[:128])
    cooked = [m for m in res2["meals"] if not m.get("off")]
    ok(all((d2 / f).exists() for f in FILES) and sorted(p.name for p in d2.glob("recipe-*.html")) == [f"recipe-{n}.html" for n in range(1, 7)],
       "its files: the week, six recipes (none for Thursday), the list, plan.md, shopping.md, check.md, result.json")
    ok({m["day"]: m["heads"] for m in cooked} == {"Montag": 3.1, "Dienstag": 3.1, "Mittwoch": 2.1, "Freitag": 3.1, "Samstag": 5.1, "Sonntag": 5.1},
       "portions per evening: 3.1 for the four of them, 2.1 on Wednesday without Ben, 5.1 on Saturday and Sunday with Oma and Opa")
    scaled = all(abs(r["household_g"] - r["per_adult_g"] * m["heads"]) <= 0.5 * m["heads"] + 2.5
                 for m in cooked for r in m["ingredients"] if not r["pieces"])
    ok(scaled, "every amount in grams is the amount per adult times the portions at the table that evening")
    pieces_fit = all(r["household_g"] == round(r["pieces"] * piece[r["id"]]) and (r["pieces"] * 2).is_integer()
                     and (piece[r["id"]] >= 100 or float(r["pieces"]).is_integer())
                     for m in cooked for r in m["ingredients"] if r["pieces"])
    eggs = by_id(dish(res2, "Dienstag")["ingredients"])["egg_whole"]
    ok(pieces_fit and float(eggs["pieces"]).is_integer() and not re.search(r"\d[.,]5 (Stück|Zehe|Scheibe|Stange)", text(d2, "plan.md") + "".join(text(d2, f"recipe-{n}.html") for n in range(1, 7))),
       f'a recipe names whole pieces, halves only of a big one: {eggs["pieces"]:g} eggs on Tuesday, no "2,5 Stück" anywhere')
    lemon = by_id(dish(res2, "Freitag")["ingredients"])["lemon_juice"]
    ok(lemon["pieces"] is None and lemon["household_g"] == 30, "where a whole piece does not fit, the recipe says grams: 30 g lemon juice, not 1 lemon")
    ok([(m["day"], m["date"]) for m in res2["meals"]][3:5] == [("Donnerstag", "2027-01-07"), ("Freitag", "2027-01-08")] and res2["meals"][3].get("off")
       and dish(res2, "Mittwoch")["away"] == ["Ben"] and "Ben" not in dish(res2, "Mittwoch")["people"],
       "Thursday is the day off between Wednesday and Friday; Ben is away on Wednesday")

    # the list against the recipes, worked out here again
    need = {}
    for m in cooked:
        for r in m["ingredients"]:
            need[r["id"]] = need.get(r["id"], 0) + r["household_g"]
    need["milk_whole"] += 2 * 1000
    need["butter"] += 1 * 250
    have = {"potatoes": 1000, "pasta_dry": 250, "egg_whole": 300, "tomatoes_crushed_canned": 800, "chicken_breast_raw": 400, "sugar": 500}
    shop2, home2 = by_id(res2["shopping"]), by_id(res2["at_home"])
    sums = all(abs((shop2[i]["grams"] if i in shop2 else 0) + (home2[i]["used_g"] if i in home2 else 0) - g) <= 1 for i, g in need.items())
    ok(sums and set(need) == (set(shop2) | set(home2)) - {"also-1", "also-2"},
       "for every item: what the list buys plus what is taken from home is what the recipes and the extra things need")
    ok(all(abs(shop2[i]["grams"] - (need[i] - g)) <= 1 and home2[i]["used_g"] == g and not home2[i]["covers"] for i, g in have.items() if need[i] > g)
       and all(i not in shop2 and home2[i]["covers"] for i, g in have.items() if need[i] <= g)
       and "olive_oil" not in shop2 and "rice_white_raw" not in shop2 and home2["olive_oil"]["have_g"] is None,
       f'what is at home comes off: potatoes {need["potatoes"]} g needed, 1000 g there, {shop2["potatoes"]["grams"]} g to buy; oil and rice ("enough") are not on the list')
    whole = all(isinstance(s["pieces"], int) and (s["pieces"] - 1) * piece[s["id"]] < s["grams"] <= s["pieces"] * piece[s["id"]] + 1e-6
                for s in res2["shopping"] if s.get("pieces"))
    packed = all(isinstance(s["packs"], int) and (s["packs"] - 1) * s["pack_g"] < s["grams"] <= s["packs"] * s["pack_g"]
                 for s in res2["shopping"] if s.get("packs"))
    both = [s["id"] for s in res2["shopping"] if s.get("pieces") or s.get("packs")]
    ok(whole and packed and len(both) >= 8 and all(s.get("pieces") or s.get("packs") for s in res2["shopping"] if s["id"] in piece and s["grams"]),
       f'the list buys whole pieces and whole packs, rounded up ({len(both)} rows): {shop2["carrots"]["pieces"]} carrots for {shop2["carrots"]["grams"]} g, '
       f'{shop2["pasta_dry"]["packs"]} packs of pasta for {shop2["pasta_dry"]["grams"]} g')
    list_md = text(d2, "shopping.md")
    aisles_md = list_md.split("## Schon zu Hause")[0]
    ok(not re.search(r"\d[.,]\d", aisles_md) and "½" not in aisles_md, "no fraction in any row to buy")
    ids = [s["id"] for s in res2["shopping"]]
    milk = shop2["milk_whole"]
    ok(len(ids) == len(set(ids)) and aisles_md.count("Vollmilch") == 1 and milk["need_g"] == need["milk_whole"] and milk["packs"] == math.ceil(need["milk_whole"] / 1000)
       and milk["note"] == "Frühstück" and aisles_md.count("Butter") == 1,
       f'one row per item: the milk of the pancakes and the 2 bottles for breakfast are one row, {milk["packs"]} bottles for {milk["need_g"]} g')
    ok(heads_of(list_md) == ["Brot", "Obst und Gemüse", "Kühlregal", "Fleisch und Fisch", "Trockenwaren", "Konserven", "Tiefkühl", "Sonstiges", "Schon zu Hause"]
       and "- [ ] Brötchen: 8 Stück" in list_md and "- [ ] Spülmittel: 1 Flasche" in list_md,
       "the aisles in the shop's order (bread first, frozen last), then things that are no food, then what is at home")
    list_html = text(d2, "shopping.html")
    order_html = re.findall(r"<h2>(.*?)</h2>", list_html)
    ok(list_html.count('type="checkbox"') == len(res2["shopping"]) and order_html == heads_of(list_md) and "Aldi Süd" in list_html
       and list_html.count("<li>") == len(res2["shopping"]) + len(res2["at_home"]) and 'id="milk_whole"' in list_html,
       f'the list to tick has a box per row to buy ({len(res2["shopping"])}), the same order, and the block of what is at home ({len(res2["at_home"])} rows, no boxes)')
    ok(re.search(r'<span class="what">Karotten</span><span class="much"><b>\d+ Stück</b><small>ca\. \d+ g</small>', list_html) is not None,
       "in a row to buy the amount stands large, the grams small after it")
    week2 = text(d2, "index.html")
    cards = re.findall(r'<(?:a|div) class="day.*?</(?:a|div)>', week2, re.S)
    ok(len(cards) == 7 and "vegetarisch" in cards[0] and "vegetarisch" in cards[1] and "vegetarisch" not in cards[2] and "ohne Ben" in cards[2]
       and "Es wird nicht gekocht" in cards[3] and "href" not in cards[3] and "vegetarisch" in cards[4]
       and "mit Oma und Opa" in cards[5] and "mit Oma und Opa" in cards[6] and "9. Januar" in cards[5],
       "the week's cards: day, date, dish and the marks (vegetarian, guests, someone away, the day off)")
    ok(all(w in week2 for w in ("4. bis 10. Januar 2027", "Für Anna, Ben, Mia (8 Jahre) und Leo (5 Jahre)", "6 Abendessen", "Einkauf: Aldi Süd"))
       and week2.index('class="vals"') > week2.index(cards[-1]), "the week's head, and the values per adult at the end")
    rec5 = text(d2, "recipe-5.html")
    ok(rec5.count("<li>") == 8 + 4 and "Für Anna, Ben, Mia (8 Jahre), Leo (5 Jahre), Oma und Opa" in rec5
       and re.search(r'<span class="what">Hähnchenbrust</span><span class="much"><b>\d+ g</b><small><span>pro Erw\. \d+ g</span></small>', rec5) is not None
       and "Mia (8 Jahre) isst etwa 60 % davon" in rec5,
       "a recipe: one row per ingredient (name, the total in bold, per adult small), who eats, what a share means")
    chk2 = text(d2, "check.md")
    ok("WARNING: Karotten (carrots) is in 5 of 6 dinners" in chk2 and "2 warnings" in r2.stdout,
       "check.md warns that carrots are in 5 of 6 dinners (more than three)")
    ok('step 3 names "Brokkoli"' in chk2 and chk2.count("WARNING") == 2,
       "check.md warns of the one step that names a food its dish does not hold; salt and pepper raise nothing")
    pages2 = [p for d in (d1, d2) for p in sorted(d.glob("*.html"))]
    ok(len(pages2) == 4 + 8 and not any(FROM_THE_NET.search(text(p.parent, p.name)) for p in pages2)
       and all("prefers-color-scheme:dark" in text(p.parent, p.name) and "width=device-width" in text(p.parent, p.name) for p in pages2),
       "every page loads nothing from the internet, fits a phone and follows the device's dark mode")
    made = "".join(text(d, f) for d in (d1, d2) for f in ("plan.md", "shopping.md")) + "".join(text(p.parent, p.name) for p in pages2)
    ok("\u2014" not in made and "\u2013" not in made and "beast" not in made.lower(), 'no dash as punctuation and no "beast" in anything the person reads')


def part_3():
    """other ways to say it, the languages, a week planned again"""
    small = {"week_of": "2027-02-01", "language": "de", "people": [{"name": "Kim", "share": 1.0}],
             "meals": [{"day": "Montag", "title": "Lachs mit Kartoffeln", "guests": 2,
                        "ingredients": [{"id": "salmon_farmed_raw"}, {"id": "potatoes"}, {"id": "spinach"}, {"id": "butter"}], "steps": ["Alles garen."]},
                       {"day": "Dienstag", "title": "Lachs mit Reis",
                        "ingredients": [{"id": "salmon_farmed_raw"}, {"id": "rice_white_raw"}, {"id": "spinach"}, {"id": "olive_oil"}]}]}
    d3, r3, res3 = run("2027-02-01_week", small)
    ok(r3.returncode == 0 and res3["meals"][0]["heads"] == 3.0 and "2 Gäste" in text(d3, "index.html"), 'guests as a bare number: "guests": 2 makes three portions and the mark "2 Gäste"')
    ok("Montag and Dienstag both have Lachs" in text(d3, "check.md"), "check.md warns of the same main protein on two days in a row")
    ok(all((d3 / f).exists() for f in FILES) and "Woche ab" not in text(d3, "index.html") and "1. bis 2. Februar 2027" in text(d3, "index.html"),
       "a week with only the fields that are needed (no shop, nothing at home) runs")
    _, r3b, _ = run("2027-02-01_week", {**small, "meals": small["meals"][:1]})
    ok(r3b.returncode == 0 and (d3 / "recipe-1.html").exists() and not (d3 / "recipe-2.html").exists(), "a week planned again with one dish less has no page of the dish that is gone")
    old = {"week_of": "2027-01-04", "language": "de", "people": family["people"], "meal_share": 0.35,
           "in_stock": {"potatoes": 1000, "olive_oil": 500},
           "aisle_order": ["bakery", "produce", "chilled", "meat_fish", "dry_goods", "canned", "oils_spices", "frozen"],
           "also_buy": [{"name": "Vollmilch fürs Frühstück", "aisle": "chilled", "amount": "2 Liter"}],
           "meals": [family["meals"][5]]}
    d4, r4, res4 = run("2027-01-09_week", old)
    ok(r4.returncode == 0 and res4["meals"][0]["heads"] == 5.1 and "- [ ] Vollmilch fürs Frühstück: 2 Liter" in text(d4, "shopping.md")
       and by_id(res4["at_home"])["potatoes"]["have_g"] == 1000 and res4["aisle_order"][0] == "bakery",
       "the fields the test box's Mate made up for itself (guests, in_stock, aisle_order, also_buy with words) are read as they are")
    langs = {}
    for code, words in (("en", ("Week plan", "2 dinners", "Shop: Markthalle", "vegetarian", "No cooking", "1 can", "Already at home", "3 cloves")),
                        ("fr", ("Menu de la semaine", "2 dîners", "Magasin : Markthalle", "végétarien", "On ne cuisine pas", "1 boîte", "Déjà à la maison", "3 gousses")),
                        ("es", ("Menú de la semana", "2 cenas", "Tienda: Markthalle", "vegetariano", "No se cocina", "1 lata", "Ya en casa", "3 dientes")),
                        ("it", ("Menu della settimana", "2 cene", "Negozio: Markthalle", "vegetariano", "Non si cucina", "1 barattolo", "Già in casa", "3 spicchi"))):
        d, r, _ = run(f"2026-12-28_week-{code}", {**example, "language": code})
        got = "".join(text(d, f) for f in ("index.html", "recipe-1.html", "shopping.html")) if r.returncode == 0 else ""
        langs[code] = f'<html lang="{code}">' in got and all(w in got for w in words)
    ok(all(langs.values()), "the example in English, French, Spanish and Italian: the pages' own words are in that language (" + ", ".join(k for k, v in langs.items() if v) + ")")
    sys.path.insert(0, str(mate / "tools"))
    sys.dont_write_bytecode = True
    import pages  # noqa: E402  (the planner's own)
    keys = {code: set(t) for code, t in pages.TEXT.items()}
    ok(set(keys) == {"de", "en", "fr", "es", "it"} and all(k == keys["de"] for k in keys.values()) and all(len(a) == 5 for a in pages.AISLES.values())
       and all(set(u) == {"de", "en", "fr", "es", "it"} for u in pages.UNITS),
       f'every text of the pages exists in five languages ({len(keys["de"])} keys, {len(pages.AISLES)} aisles, {len(pages.UNITS)} words for pieces and packs)')
    week = lambda a, b: pages.span_of({"week_of": a, "meals": [{"date": a}, {"date": b}]}, "it")
    ok((week("2027-01-04", "2027-01-10"), week("2027-01-08", "2027-01-11"), week("2027-03-01", "2027-03-08"), week("2026-12-28", "2027-01-03"), week("2027-02-11", "2027-02-11"), week("2027-02-18", "2027-02-18"))
       == ("Dal 4 al 10 gennaio 2027", "Dall'8 all'11 gennaio 2027", "Dal 1º all'8 marzo 2027", "Dal 28 dicembre 2026 al 3 gennaio 2027", "Settimana dell'11 febbraio 2027", "Settimana del 18 febbraio 2027"),
       "Italian dates read as an Italian writes them, also before 8 and 11 and on the first of a month")


def part_4():
    """what stops the run, with a sentence that says what to fix"""
    one = {"week_of": "2027-03-01", "language": "de", "people": [{"name": "Kim", "share": 1.0}],
           "meals": [{"day": "Montag", "title": "Hähnchen mit Reis", "ingredients": [{"id": "chicken_breast_raw"}, {"id": "rice_white_raw"}]}]}


    def stops(n, change, phrase):
        week = json.loads(json.dumps(one))
        change(week)
        d, r, _ = run(f"2027-03-0{n}_week", week)
        return r.returncode == 2 and r.stderr.startswith("STOP: ") and phrase in r.stderr and sorted(p.name for p in d.iterdir()) == ["week.json"]


    ok(stops(1, lambda w: w["meals"][0]["ingredients"].append({"id": "gnocchi_potato"}), "not in the catalog: gnocchi_potato"),
       "an ingredient that is not in the catalog stops the run and is named; nothing is written")
    ok(stops(2, lambda w: w["meals"][0].update(vegetarian=True), "marked vegetarian but holds Hähnchenbrust"), "a dish with chicken cannot be marked vegetarian")
    ok(stops(3, lambda w: w["meals"][0].update(away=["Tom"]), 'names tom as away, but "people" has no such name'), "someone away must be one of the people")
    ok(stops(4, lambda w: w.update(at_home={"rice_white_raw": {"packs": 1}}), "no pack size is known for it"), "packs at home need a pack size")
    ok(stops(5, lambda w: w.update(shop={"name": "X", "aisle_order": ["bread"]}), "The aisles are: produce"), "an aisle the list does not have is refused, with the aisles' names")
    ok(stops(6, lambda w: w["meals"][0].update(away=["Kim"]), "nobody eats the meal"), "a meal nobody eats is refused")
    ok(stops(7, lambda w: w.update(also_buy=[{"id": "milk_whole"}]), "needs an amount"), "an extra thing from the catalog needs an amount")


def part_5():
    """the Mate's own files"""
    ok(not list(mate.rglob("__pycache__")) and not list(src.rglob("__pycache__")), "the runs leave nothing in the tools folder")
    ok(all(k in example for k in ("shop", "packs", "at_home", "also_buy")) and any("guests" in m for m in example["meals"])
       and any(m.get("off") for m in example["meals"]) and example["people"][2]["share"] == 0.6,
       "ref/week.example.json shows the inputs: the shop and its order, packs, what is at home, extra things, guests, a day off, shares")
    inputs = text(src / "ref", "inputs.md")
    ok(all(f"`{k}`" in inputs for k in ("people", "guests", "away", "off", "at_home", "also_buy", "shop", "packs", "vegetarian", "meal_share", "targets_per_day", "week_of", "language")),
       "ref/inputs.md names every field of week.json")
    role, rules = text(src, "ROLE.md"), text(src / "ref", "rules.md")
    skills = {p.parent.name: p.read_text(encoding="utf-8") for p in (src / ".agents" / "skills").glob("*/SKILL.md")}
    ok("ref/inputs.md" in role and "ref/inputs.md" in rules and "ref/inputs.md" in skills["plan-week"] and "ref/inputs.md" in skills["shopping-list"]
       and "Do not change the tools" in skills["plan-week"] and "Do not change the tools" in skills["shopping-list"] and "not a change to the tools" in rules
       and "at most three dinners" in rules and "A step names only what the dish holds" in rules,
       "the role, the rules and the skills name the inputs, say the tools are not changed for them, and say to vary")
    shipped = [p for p in src.rglob("*") if p.is_file() and p.suffix in (".md", ".py", ".json")]
    ok(len(shipped) >= 11 and not any("\u2014" in p.read_text(encoding="utf-8") for p in shipped), f"no em dash in the planner's {len(shipped)} text files")


def part_6():
    """the solver's amounts: the converged ones, for every dinner of the two weeks"""
    sys.path.insert(0, str(mate / "tools"))
    sys.dont_write_bytecode = True
    import portions  # noqa: E402  (the planner's own)
    foods, phi = portions.load_catalog(), (math.sqrt(5) - 1) / 2

    def sweeps(n, items, lo, hi, usual, fixed, target):
        """The descent of solve(), written again here with no rule for stopping early: exactly n sweeps. A check
        that asked solve() itself for more sweeps would share its rule, and a wrong rule is what it looks for:
        solve() once ended every run after the first sweep, whatever its limit."""
        x = [u if f is None else f for u, f in zip(usual, fixed)]
        for _ in range(n):
            for i in (i for i, f in enumerate(fixed) if f is None):
                a, b = lo[i], hi[i]
                for _ in range(40):
                    c1, c2 = b - phi * (b - a), a + phi * (b - a)
                    x[i] = c1
                    f1 = portions.cost(x, items, usual, target)
                    x[i] = c2
                    f2 = portions.cost(x, items, usual, target)
                    if f1 < f2:
                        b = c2
                    else:
                        a = c1
                x[i] = (a + b) / 2
        return x

    far, dearer, differ, dinners = (0.0, "none"), [], [], 0
    for folder, week in (("2026-12-28_week", example), ("2027-01-04_week", family)):   # as part 1 and part 2 ran them
        wrote = json.loads(text(mate / "work" / folder, "result.json"))
        target = wrote["target_per_adult_per_meal"]
        for m in (m for m in week["meals"] if not m.get("off")):
            dinners += 1
            items = [foods[i["id"]] for i in m["ingredients"]]
            lo, usual, hi = zip(*(portions.BOUNDS[it["kind"]] for it in items))
            fixed = [None if i.get("fixed_g") is None else float(i["fixed_g"]) for i in m["ingredients"]]
            args = (items, lo, hi, usual, fixed, target)
            x, once, twice = portions.solve(*args), sweeps(1, *args), sweeps(120, *args)   # solve()'s limit is 60 sweeps
            for g, t, it in zip(x, twice, items):
                if abs(g - t) > far[0]:
                    far = (abs(g - t), f'{it["id"]} on {m["day"]}, {g:.2f} g against {t:.2f} g')
            if portions.cost(x, items, usual, target) > portions.cost(once, items, usual, target) + 1e-9:
                dearer.append(m["day"])
            if [round(g) for g in x] != [r["per_adult_g"] for r in dish(wrote, m["day"])["ingredients"]]:
                differ.append(m["day"])
    ok(dinners == 8 and far[0] <= 0.5 and not dearer and not differ,
       f"the solver ends at the converged amounts: in the {dinners} dinners of both weeks no amount is more than 0.5 g from the one after "
       f"120 sweeps, twice solve()'s limit and none cut short (largest difference {far[0]:.2f} g: {far[1]}); no dinner costs more "
       "than after one sweep" + (f' (but: {", ".join(dearer)})' if dearer else "") + "; the tool wrote these amounts"
       + (f' (but not on: {", ".join(differ)})' if differ else ""))


def part_7():
    """the list as a small program"""
    stub, state = scratch / "bin", scratch / "serve.json"
    stub.mkdir(exist_ok=True)
    # what den-serve says, by the box's own words (server/den.py, at_serve); "mode" none: this computer can keep no program, full: the Mate has three
    (stub / "den-serve").write_text(f"""#!{sys.executable}
import json, sys
f, w = {str(state)!r}, sys.argv[1:]
s = json.load(open(f)); s["calls"].append(w[0]); out, code = "", 0
if s["mode"] == "none": out, code = "", 3
elif w[0] == "list": out = "\\n".join([f"{{n}}: {{x['state']}}, /s/%40Familie/nutrition/{{n}}/, {{x['path']}}: {{x['what']}}" for n, x in s["programs"].items()] + ["The whole family can open it."]) if s["programs"] else "You have no small program yet."
elif w[0] == "add" and s["mode"] == "full": code = 3
elif w[0] == "add": s["programs"][w[1]] = {{"state": "it runs", "what": w[2], "path": w[3]}}; out = "ready: " + w[1]
elif w[0] == "start": s["programs"][w[1]]["state"] = "it runs"; out = "begun anew: " + w[1]
json.dump(s, open(f, "w")); print(out); sys.exit(code)
""")
    (stub / "den-serve").chmod(0o755)

    def box(mode="", **programs):
        state.write_text(json.dumps({"mode": mode, "programs": programs, "calls": []}))

    def calls():
        return json.loads(state.read_text())["calls"]

    def tool(*words):
        r = subprocess.run([sys.executable, "tools/share.py", *words], cwd=mate, capture_output=True, text=True, env={**os.environ, "PATH": f"{stub}:{app / 'bin'}:{os.environ['PATH']}", "DEN_AGENT": "@Familie/nutrition"})
        return r.returncode, r.stdout + r.stderr

    laid, week, S = mate / "work/shopping-list/app.py", "2026-12-28_week", "/s/%40Familie/nutrition/shopping/"
    for d in (mate / "work").iterdir():        # of the other parts' weeks the two real ones stay
        if d.name not in (week, "2027-01-04_week"):
            shutil.rmtree(d)
    before = {p.name: p.read_bytes() for p in (mate / "work" / week).iterdir()}
    box("none")
    code, said = tool(f"work/{week}")
    ok(code == 0 and "The shopping list: /m/%40Familie/nutrition/2026-12-28_week/shopping.html".replace("%40", "@") in said.replace("%40", "@") and "Each phone has its own ticks there." in said and not laid.exists()
       and {p.name: p.read_bytes() for p in (mate / "work" / week).iterdir()} == before, "where the box can keep no program: the addresses of the pages, which stay as they are: " + " ".join(said.split())[:200])
    box("full")
    code, said = tool(f"work/{week}/")
    ok(code == 0 and "/shopping.html" in said and "/s/" not in said, "the same when the Mate has three programs already")
    box()
    code, said = tool(f"work/{week}")
    newest = "2027-01-04_week"
    ok(code == 0 and f"The shopping list: {S}{week}/shopping.html" in said and f"{S}{week}/\n" in said and "The whole family can open it." in said and laid.read_bytes() == (src / "tools/shopping_app.py").read_bytes(),
       "else the box runs the list, and the script says its address and who can open it: " + " ".join(said.split())[:260])
    code, said = tool(f"work/{newest}")
    ok(f"The shopping list: {S}\n" in said and calls().count("add") == 1 and "start" not in calls(), "the newest week has the address without a week; a second week adds no program and begins none anew")
    page = text(mate / "work" / week, "shopping.html")
    ok('id="shared" hidden' in page and "Zur gemeinsamen Liste" in page and {n: b for n, b in before.items() if n != "shopping.html"} == {p.name: p.read_bytes() for p in (mate / "work" / week).iterdir() if p.name != "shopping.html"},
       "the page of the list shows the way there, and nothing else of the week has changed")
    st = json.loads(state.read_text())
    box(shopping=dict(st["programs"]["shopping"], state="stopped"))
    code, said = tool(f"work/{week}")
    ok("/m/" in said and calls() == ["list"] and text(mate / "work" / week, "shopping.html").encode() == before["shopping.html"], "stopped by the person it stays stopped, and the page is the one from before")
    box(shopping={"state": "it fell again and again, and is not begun any more", "what": "x", "path": "work/shopping-list/app.py"})
    code, said = tool(f"work/{week}")
    ok(calls()[:2] == ["list", "start"] and S in said, "one that fell is begun once more")
    (mate / "tools/shopping_app.py").write_text((src / "tools/shopping_app.py").read_text() + "# a newer one\n")
    box(**st["programs"])
    tool(f"work/{week}")
    ok(calls()[:2] == ["list", "start"] and laid.read_text().endswith("# a newer one\n"), "a changed tool, by the box's update or by the Mate, is laid and begun anew")
    laid.write_text(laid.read_text() + "# by hand\n")
    (mate / "tools/shopping_app.py").write_bytes((src / "tools/shopping_app.py").read_bytes())
    box(**st["programs"])
    tool(f"work/{week}")
    ok(calls() == ["list", "list"] and laid.read_text().endswith("# by hand\n"), "what was changed by hand where it runs stays")
    box(shopping={"state": "it runs", "what": "their own list", "path": "work/2026-12-01_ours/app.py"})
    laid.write_bytes((src / "tools/shopping_app.py").read_bytes())
    code, said = tool(f"work/{week}")
    ok("/s/%40Familie/nutrition/shopping-list/" in said and json.loads(state.read_text())["programs"]["shopping"]["what"] == "their own list" and '"/" + "shopping-list" + "/"' in text(mate / "work" / week, "shopping.html"),
       "a list the Mate made for itself under that name stays, this one gets another")
    own = (mate / "tools/pages.py").read_text()
    (mate / "tools/pages.py").write_text(own.replace(', shared=""):', "):"))
    box(**st["programs"])
    code, said = tool(f"work/{newest}")
    ok(code == 0 and S in said, "a planner that has changed tools/pages.py and knows no such list gets it all the same")
    (mate / "tools/pages.py").write_text(own)
    ok(tool()[0] == 2 and tool("work/2030-01-01_week")[0] == 2, "no week, or one that is not there, stops with a sentence")

    # the program itself, as the box begins it
    with socket.create_server(("127.0.0.1", 0)) as s:
        port = s.getsockname()[1]
    data = laid.parent / "data"
    data.mkdir()
    p = subprocess.Popen([sys.executable, "-I", "-B", "-u", "app.py"], cwd=laid.parent, env={"PORT": str(port), "DEN_DATA": str(data), "BASE_PATH": S, "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"})
    try:
        def ask(path, body=None, method=None, **head):
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            c.request(method or ("GET" if body is None else "POST"), path, body if body is None or isinstance(body, str) else json.dumps(body), head)
            r = c.getresponse()
            return r.status, r.read().decode(), r.headers
        for _ in range(100):
            try:
                ask("/")
                break
            except OSError:
                time.sleep(0.05)
        r = ask("/")
        ok(r[0] == 302 and r[2]["Location"] == f"{newest}/shopping.html", "its first address leads to the newest week's list")
        r = ask("/", **{"X-Den-Who": "p0"})
        ok(r[0] == 200 and "<title>Einkaufsliste</title>" in r[1] and 'name="den-kind" content="other"' in r[1], "to the box it says its name without a week, and what it counts as")
        r = ask(f"/{week}/shopping.html")
        ok(r[1].replace("\r", "").startswith(text(mate / "work" / week, "shopping.html")[:3000]) and f'href="../{newest}/shopping.html"' in r[1] and "sehen dieselben Haken" in r[1], "it shows the page as it lies there, with the ticks of all and the way to the other weeks")
        ok(ask(f"/{week}/")[1] == text(mate / "work" / week, "index.html") and ask(f"/{week}/recipe-1.html")[0] == 200, "and the week and its recipes")
        gone = ("/ticks", f"/{week}/week.json", f"/{week}/../../ROLE.md", "/..%2F..%2FROLE.md", f"/{week}%2F..%2F..%2FROLE.md", f"/{week}/recipe-99.html", "/2030-01-01_week/shopping.html", "/shopping-list/app.py")
        ok([ask(x)[0] for x in gone] == [404] * len(gone), "and nothing else of the Mate's")
        ids = [x["id"] for x in json.loads(text(mate / "work" / week, "result.json"))["shopping"]]
        r = ask(f"/{week}/ticks", {ids[0]: True, ids[1]: True, "nothing": True}, **{"X-Den-Name": "J%C3%BCrg"})
        ok(sorted(json.loads(r[1])) == sorted(ids[:2]) and json.loads(ask(f"/{week}/ticks")[1]) == json.loads(r[1]) and json.loads(ask(f"/{newest}/ticks")[1]) == [], "ticked off, it holds for everybody and for this week alone; what is not on the list cannot be ticked")
        r = ask(f"/{week}/ticks", {ids[1]: False, ids[2]: True})
        kept = json.loads((data / f"{week}.json").read_text(encoding="utf-8"))
        ok(sorted(kept) == sorted([ids[0], ids[2]]) and kept[ids[0]]["by"] == "Jürg" and re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d", kept[ids[0]]["at"]) is not None, "a tick taken back is gone, the others stay, with who and when")
        ok([ask(f"/{week}/ticks", x)[0] for x in ("[1]", "{", '"x"')] == [400] * 3 and ask("/x", {"a": True})[0] == 404 and sorted(json.loads(ask(f"/{week}/ticks")[1])) == sorted(kept), "nonsense changes nothing")
        names = [json.loads(text(mate / "work" / week, "result.json"))["shopping"][k]["name"] for k in (0, 2)]
        code, said = tool("bought", f"work/{week}")
        head, _, rest = said.partition("Not ticked off:")
        ok(code == 0 and f"2 of {len(ids)} ticked off" in said and all(n in head for n in names) and rest.count("\n- ") == len(ids) - 2, "the planner reads what was ticked off and what was not: " + said.splitlines()[0])
        ok("Nothing was ticked off" in tool("bought")[1] and newest in tool("bought")[1], "and of a list nobody used, that it says nothing about what was bought")
        res = json.loads(text(mate / "work" / week, "result.json"))
        res["shopping"][0]["name"] = "Something else"
        (mate / "work" / week / "result.json").write_text(json.dumps(res), encoding="utf-8")
        ok(json.loads(ask(f"/{week}/ticks")[1]) == [ids[2]] and "1 of" in tool("bought", f"work/{week}")[1], "a week planned again, with another thing under the same id: its old tick does not count")
        # a week from before there was this program: its page knows nothing of it
        old = mate / "work/2026-12-14_week"
        old.mkdir()
        (old / "shopping.html").write_text('<!doctype html>\n<html lang="fr"><head><title>Liste de courses, 14 au 20</title></head><body><ul class="shop"><li><label><input type="checkbox" id="a"></label></li></ul></body></html>', encoding="utf-8")
        r = ask("/2026-12-14_week/shopping.html")
        ok("voient les mêmes coches" in r[1] and 'content="other"' in r[1] and json.loads(ask("/2026-12-14_week/ticks", {"a": True})[1]) == ["a"], "a week from before opens there too, in its language, with ticks for all")
    finally:
        p.kill()
        p.wait()
    app_words = re.search(r"WORDS = (\{.*?\n\})", (src / "tools/shopping_app.py").read_text(encoding="utf-8"), re.S)[1]
    words = eval(re.sub(r"(?m)^(WORDS = \{).*", r"\1", app_words))     # the program's own table
    ok(set(words) == {"de", "en", "fr", "es", "it"} and all(len(w) == 2 for w in words.values()), "its words exist in five languages")
    role, skills = text(src, "ROLE.md"), {n: text(src / ".agents/skills" / n, "SKILL.md") for n in ("plan-week", "shopping-list")}
    ok("tools/shopping_app.py" in role and "skill `server`" in role and all("tools/share.py work/<first day>_week" in x for x in skills.values()) and "share.py bought" in skills["plan-week"] and "den-link" not in "".join(skills.values()),
       "the role names it as the example, and the skills run the script")


for fn in (part_1, part_2, part_3, part_4, part_5, part_6, part_7):
    part(fn)

print(f"\nchecks: {count}  problems: {len(bad)}")
sys.exit(1 if bad else 0)
