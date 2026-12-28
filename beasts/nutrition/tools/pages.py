"""pages.py: the week as pages for the phone. Called by portions.py; it only shows numbers that script worked out.

Writes, beside week.json: index.html (the week), recipe-<n>.html (one per dish) and shopping.html (the list by
aisle, with boxes to tick; the ticks stay on the device). Every page is complete in itself: no file from the
internet, no call to any server. The same list with the ticks of all phones is a small program (tools/share.py,
tools/shopping_app.py): it shows this very page. Made for a phone first; a computer gets a grid for the week and two columns for
a recipe. Dark when the device asks for it. Standard library only.
"""
import datetime, html, json, re

MONTHS = {
    "de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split(),
    "en": "January February March April May June July August September October November December".split(),
    "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split(),
    "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(),
    "it": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(),
}
WEEKDAYS = {
    "de": "Montag Dienstag Mittwoch Donnerstag Freitag Samstag Sonntag".split(),
    "en": "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split(),
    "fr": "lundi mardi mercredi jeudi vendredi samedi dimanche".split(),
    "es": "lunes martes miércoles jueves viernes sábado domingo".split(),
    "it": "lunedì martedì mercoledì giovedì venerdì sabato domenica".split(),
}
# Words that count something are (one, several).
TEXT = {
    "de": {"plan": "Wochenplan", "week": "Woche ab {d}", "for": "Für {names}", "and": "und",
           "dinners": ("{n} Abendessen", "{n} Abendessen"), "shop_at": "Einkauf: {shop}",
           "shopping": "Einkaufsliste", "things": ("{n} Ding", "{n} Dinge"), "home_n": "{n} schon zu Hause",
           "per_adult": "Pro Erwachsenem", "protein": "Eiweiß", "carbs": "Kohlenhydrate", "carbs_short": "Kohlenh.",
           "fat": "Fett", "target": "Richtwert für ein Abendessen: {kcal} kcal, {p} g Eiweiß.",
           "ingredients": "Zutaten", "steps": "So geht es", "to_week": "Zur Woche", "to_list": "Zur Einkaufsliste", "shared": "Zur gemeinsamen Liste",
           "of": "{a} von {b} im Wagen", "clear": "Alle Haken entfernen", "stay": "Die Haken bleiben auf diesem Gerät.", "stay_open": "Die Haken bleiben, solange diese Seite offen ist.",
           "each": "pro Erw.", "about": "ca.", "nothing": "Es ist alles im Haus.",
           "veg": "vegetarisch", "with": "mit {names}", "guests": ("{n} Gast", "{n} Gäste"), "without": "ohne {names}",
           "off": "Es wird nicht gekocht", "home": "Schon zu Hause",
           "home_hint": "Das nimmst du von zu Hause. Sieh kurz nach, ob es noch da ist.",
           "enough": "genug da", "have": "{a} da", "rest": "Der Rest steht auf der Liste.",
           "pack_each": "je {a}", "needed": "gebraucht: {a}",
           "share_intro": "„pro Erw.“ ist die Menge für einen Erwachsenen.", "share_one": "{name} isst etwa {pct} % davon."},
    "en": {"plan": "Week plan", "week": "Week from {d}", "for": "For {names}", "and": "and",
           "dinners": ("{n} dinner", "{n} dinners"), "shop_at": "Shop: {shop}",
           "shopping": "Shopping list", "things": ("{n} thing", "{n} things"), "home_n": "{n} already at home",
           "per_adult": "Per adult", "protein": "protein", "carbs": "carbohydrates", "carbs_short": "carbs",
           "fat": "fat", "target": "Guide for one dinner: {kcal} kcal, {p} g protein.",
           "ingredients": "Ingredients", "steps": "How to cook it", "to_week": "To the week",
           "to_list": "To the shopping list", "shared": "To the shared list", "of": "{a} of {b} in the trolley", "clear": "Clear all ticks",
           "stay": "The ticks stay on this device.", "stay_open": "The ticks stay as long as this page is open.", "each": "per adult", "about": "about",
           "nothing": "Everything is in the house.",
           "veg": "vegetarian", "with": "with {names}", "guests": ("{n} guest", "{n} guests"), "without": "without {names}",
           "off": "No cooking", "home": "Already at home",
           "home_hint": "You take this from home. Check that it is still there.",
           "enough": "enough at home", "have": "{a} at home", "rest": "The rest is on the list.",
           "pack_each": "{a} each", "needed": "needed: {a}",
           "share_intro": "“per adult” is the amount for one adult.", "share_one": "{name} eats about {pct}% of it."},
    "fr": {"plan": "Menu de la semaine", "week": "Semaine du {d}", "for": "Pour {names}", "and": "et",
           "dinners": ("{n} dîner", "{n} dîners"), "shop_at": "Magasin : {shop}",
           "shopping": "Liste de courses", "things": ("{n} article", "{n} articles"), "home_n": "{n} déjà à la maison",
           "per_adult": "Par adulte", "protein": "protéines", "carbs": "glucides", "carbs_short": "glucides",
           "fat": "lipides", "target": "Repère pour un dîner : {kcal} kcal, {p} g de protéines.",
           "ingredients": "Ingrédients", "steps": "Préparation", "to_week": "Vers la semaine",
           "to_list": "Vers la liste de courses", "shared": "Vers la liste commune", "of": "{a} sur {b} dans le chariot", "clear": "Tout décocher",
           "stay": "Les coches restent sur cet appareil.", "stay_open": "Les coches restent tant que cette page est ouverte.", "each": "par adulte", "about": "env.",
           "nothing": "Tout est déjà à la maison.",
           "veg": "végétarien", "with": "avec {names}", "guests": ("{n} invité", "{n} invités"), "without": "sans {names}",
           "off": "On ne cuisine pas", "home": "Déjà à la maison",
           "home_hint": "Vous le prenez à la maison. Vérifiez que c'est encore là.",
           "enough": "il y en a assez", "have": "{a} à la maison", "rest": "Le reste est sur la liste.",
           "pack_each": "de {a}", "needed": "besoin : {a}",
           "share_intro": "« par adulte » est la quantité pour un adulte.", "share_one": "{name} en mange environ {pct} %."},
    "es": {"plan": "Menú de la semana", "week": "Semana del {d}", "for": "Para {names}", "and": "y",
           "dinners": ("{n} cena", "{n} cenas"), "shop_at": "Tienda: {shop}",
           "shopping": "Lista de la compra", "things": ("{n} cosa", "{n} cosas"), "home_n": "{n} ya en casa",
           "per_adult": "Por adulto", "protein": "proteínas", "carbs": "hidratos de carbono", "carbs_short": "hidratos",
           "fat": "grasas", "target": "Referencia para una cena: {kcal} kcal, {p} g de proteínas.",
           "ingredients": "Ingredientes", "steps": "Preparación", "to_week": "A la semana",
           "to_list": "A la lista de la compra", "shared": "A la lista común", "of": "{a} de {b} en el carro", "clear": "Quitar todas las marcas",
           "stay": "Las marcas se quedan en este dispositivo.", "stay_open": "Las marcas se quedan mientras esta página esté abierta.", "each": "por adulto", "about": "aprox.",
           "nothing": "Todo está ya en casa.",
           "veg": "vegetariano", "with": "con {names}", "guests": ("{n} invitado", "{n} invitados"), "without": "sin {names}",
           "off": "No se cocina", "home": "Ya en casa",
           "home_hint": "Esto lo coges de casa. Mira si sigue ahí.",
           "enough": "hay suficiente", "have": "{a} en casa", "rest": "El resto está en la lista.",
           "pack_each": "de {a}", "needed": "hacen falta {a}",
           "share_intro": "«por adulto» es la cantidad para un adulto.", "share_one": "{name} come más o menos el {pct} %."},
    "it": {"plan": "Menu della settimana", "week": "Settimana del {d}", "for": "Per {names}", "and": "e",
           "dinners": ("{n} cena", "{n} cene"), "shop_at": "Negozio: {shop}",
           "shopping": "Lista della spesa", "things": ("{n} cosa", "{n} cose"), "home_n": "{n} già in casa",
           "per_adult": "Per adulto", "protein": "proteine", "carbs": "carboidrati", "carbs_short": "carboidr.",
           "fat": "grassi", "target": "Riferimento per una cena: {kcal} kcal, {p} g di proteine.",
           "ingredients": "Ingredienti", "steps": "Come si fa", "to_week": "Alla settimana",
           "to_list": "Alla lista della spesa", "shared": "Alla lista comune", "of": "{a} su {b} nel carrello", "clear": "Togli tutte le spunte",
           "stay": "Le spunte restano su questo dispositivo.", "stay_open": "Le spunte restano finché questa pagina è aperta.", "each": "per adulto", "about": "circa",
           "nothing": "In casa c'è già tutto.",
           "veg": "vegetariano", "with": "con {names}", "guests": ("{n} ospite", "{n} ospiti"), "without": "senza {names}",
           "off": "Non si cucina", "home": "Già in casa",
           "home_hint": "Questo lo prendi da casa. Guarda se c'è ancora.",
           "enough": "ce n'è abbastanza", "have": "{a} in casa", "rest": "Il resto è nella lista.",
           "pack_each": "da {a}", "needed": "da usare: {a}",
           "share_intro": "«per adulto» è la quantità per un adulto.", "share_one": "Porzione di {name}: circa {pct}%."},
}
# The aisles in the usual walking order. "other" is for things to buy that are no food of the catalog.
AISLES = {
    "produce": ("Obst und Gemüse", "Produce", "Fruits et légumes", "Fruta y verdura", "Frutta e verdura"),
    "meat_fish": ("Fleisch und Fisch", "Meat and fish", "Viande et poisson", "Carne y pescado", "Carne e pesce"),
    "chilled": ("Kühlregal", "Chilled", "Rayon frais", "Refrigerados", "Banco frigo"),
    "bakery": ("Brot", "Bakery", "Boulangerie", "Panadería", "Pane"),
    "dry_goods": ("Trockenwaren", "Dry goods", "Épicerie", "Despensa", "Dispensa"),
    "canned": ("Konserven", "Canned", "Conserves", "Conservas", "Scatolame"),
    "frozen": ("Tiefkühl", "Frozen", "Surgelés", "Congelados", "Surgelati"),
    "oils_spices": ("Öl und Gewürze", "Oils and spices", "Huiles et épices", "Aceites y especias", "Olio e spezie"),
    "other": ("Sonstiges", "Other", "Divers", "Otros", "Altro"),
}
ORDER = ("de", "en", "fr", "es", "it")
# What things are counted in: one, several, in each language. The catalog names a piece in German; a pack's word
# in week.json may be any of these in any of the five languages. A word that is not here stays as written.
UNITS = [
    {"de": ("Stück", "Stück"), "en": ("piece", "pieces"), "fr": ("pièce", "pièces"), "es": ("unidad", "unidades"), "it": ("pezzo", "pezzi")},
    {"de": ("Scheibe", "Scheiben"), "en": ("slice", "slices"), "fr": ("tranche", "tranches"), "es": ("rebanada", "rebanadas"), "it": ("fetta", "fette")},
    {"de": ("Zehe", "Zehen"), "en": ("clove", "cloves"), "fr": ("gousse", "gousses"), "es": ("diente", "dientes"), "it": ("spicchio", "spicchi")},
    {"de": ("Stange", "Stangen"), "en": ("stalk", "stalks"), "fr": ("branche", "branches"), "es": ("tallo", "tallos"), "it": ("gambo", "gambi")},
    {"de": ("Zitrone", "Zitronen"), "en": ("lemon", "lemons"), "fr": ("citron", "citrons"), "es": ("limón", "limones"), "it": ("limone", "limoni")},
    {"de": ("Packung", "Packungen"), "en": ("pack", "packs"), "fr": ("paquet", "paquets"), "es": ("paquete", "paquetes"), "it": ("confezione", "confezioni")},
    {"de": ("Dose", "Dosen"), "en": ("can", "cans"), "fr": ("boîte", "boîtes"), "es": ("lata", "latas"), "it": ("barattolo", "barattoli")},
    {"de": ("Glas", "Gläser"), "en": ("jar", "jars"), "fr": ("bocal", "bocaux"), "es": ("tarro", "tarros"), "it": ("vasetto", "vasetti")},
    {"de": ("Flasche", "Flaschen"), "en": ("bottle", "bottles"), "fr": ("bouteille", "bouteilles"), "es": ("botella", "botellas"), "it": ("bottiglia", "bottiglie")},
    {"de": ("Beutel", "Beutel"), "en": ("bag", "bags"), "fr": ("sachet", "sachets"), "es": ("bolsa", "bolsas"), "it": ("busta", "buste")},
    {"de": ("Becher", "Becher"), "en": ("tub", "tubs"), "fr": ("pot", "pots"), "es": ("tarrina", "tarrinas"), "it": ("vaschetta", "vaschette")},
    {"de": ("Netz", "Netze"), "en": ("net", "nets"), "fr": ("filet", "filets"), "es": ("malla", "mallas"), "it": ("retina", "retine")},
    {"de": ("Knolle", "Knollen"), "en": ("bulb", "bulbs"), "fr": ("tête", "têtes"), "es": ("cabeza", "cabezas"), "it": ("testa", "teste")},
    {"de": ("Bund", "Bund"), "en": ("bunch", "bunches"), "fr": ("botte", "bottes"), "es": ("manojo", "manojos"), "it": ("mazzo", "mazzi")},
]
UNIT_OF = {}
for _u in UNITS:
    for _l in ORDER:
        for _w in _u[_l]:
            UNIT_OF.setdefault(_w.lower(), _u)

CSS = """
:root{color-scheme:light dark;--bg:#f6f1e8;--card:#fffdf9;--ink:#221b15;--soft:#665a4e;--line:#e2d8c8;--go:#2c6a4a;--go-ink:#fff;--done:#a1978b;--veg-bg:#dfeedd;--veg-ink:#1e5236;--guest-bg:#fbe8c2;--guest-ink:#694300;--off-bg:#ebe4d7;--off-ink:#5a5046}
@media(prefers-color-scheme:dark){:root{--bg:#191613;--card:#24201c;--ink:#f3ebe0;--soft:#b9ad9e;--line:#3b342d;--go:#6cc79a;--go-ink:#0d1a13;--done:#7c7369;--veg-bg:#1d3a2a;--veg-ink:#a8e2c2;--guest-bg:#40300f;--guest-ink:#f6d08a;--off-bg:#2e2924;--off-ink:#c3b7a8}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0 auto;max-width:640px;padding:16px 16px 48px;background:var(--bg);color:var(--ink);font:17px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
h1{font-size:28px;line-height:1.15;font-weight:750;letter-spacing:-.01em;margin:2px 0 10px;text-wrap:balance;overflow-wrap:anywhere}
h2{font-size:13px;line-height:1.3;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:var(--soft);margin:28px 2px 8px}
p{margin:6px 0}a{color:inherit}
.soft{color:var(--soft);font-size:15px}
.top{display:inline-block;padding:6px 0 10px;color:var(--soft);text-decoration:none;font-size:16px}
.eyebrow{margin:0;font-size:13px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:var(--soft)}
.eyebrow b{color:var(--ink);font-weight:800;margin-right:8px}
.facts{margin:0;color:var(--soft);font-size:16px}
.facts span{display:inline-block;margin-right:6px}
.facts span+span+span:before{content:"·";margin-right:6px}
.facts span:first-child{display:block;color:var(--ink)}
.facts a{text-decoration:underline;text-underline-offset:3px}
.go{display:flex;justify-content:space-between;align-items:center;gap:12px;margin:18px 0 8px;padding:16px 18px;background:var(--go);color:var(--go-ink);border-radius:14px;text-decoration:none;font-weight:700;font-size:19px}
.go small{font-weight:500;font-size:15px;white-space:nowrap}.go[hidden]{display:none}
.days{display:grid;gap:10px;margin-top:16px}
.day{position:relative;display:block;padding:14px 40px 15px 16px;background:var(--card);border:1px solid var(--line);border-radius:14px;text-decoration:none}
a.day:after{content:"›";position:absolute;right:16px;top:50%;transform:translateY(-50%);font-size:26px;line-height:1;color:var(--done)}
.when{display:block;font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:var(--soft)}
.when b{color:var(--ink);font-weight:800;margin-right:8px}
.dish{display:block;font-size:20px;line-height:1.25;font-weight:650;margin:4px 0 2px;overflow-wrap:anywhere}
.marks{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 0}
.m{font-style:normal;font-size:13px;line-height:1.2;font-weight:650;padding:4px 9px;border-radius:99px;background:var(--off-bg);color:var(--off-ink)}
.m.veg{background:var(--veg-bg);color:var(--veg-ink)}.m.guest{background:var(--guest-bg);color:var(--guest-ink)}
.day.off{background:none;border-style:dashed;padding-right:16px}
.day.off .dish{color:var(--soft);font-weight:500;font-size:18px}
.note{display:block;color:var(--soft);font-size:15px}
.head .marks{margin:0 0 10px}
ul.rows,ul.shop{list-style:none;margin:0;padding:0;background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden}
ul.rows li,ul.shop label{display:flex;align-items:center;justify-content:space-between;gap:14px;padding:11px 16px}
ul.rows li,ul.shop li{border-top:1px solid var(--line)}ul.rows li:first-child,ul.shop li:first-child{border-top:0}
.what{flex:1 1 0;min-width:30%;font-size:18px;line-height:1.3;overflow-wrap:break-word;hyphens:auto}
.much{flex:0 1 auto;text-align:right;font-variant-numeric:tabular-nums}
.much b{display:block;font-size:19px;line-height:1.3;font-weight:750}
.what small,.much small{display:block;color:var(--soft);font-size:13.5px;line-height:1.4;font-weight:400}
.much small span{white-space:nowrap}
ul.shop label{min-height:60px;padding:9px 14px;cursor:pointer}
ul.shop input{flex:none;width:28px;height:28px;margin:0;accent-color:var(--go)}
ul.shop input:checked~.what,ul.shop input:checked~.what small,ul.shop input:checked~.much b,ul.shop input:checked~.much small{color:var(--done);text-decoration:line-through}
ol.steps{margin:0;padding:0;list-style:none;counter-reset:s}
ol.steps li{counter-increment:s;position:relative;margin:0 0 10px;padding:14px 16px 14px 56px;background:var(--card);border:1px solid var(--line);border-radius:14px;font-size:18px;line-height:1.4}
ol.steps li:before{content:counter(s);position:absolute;left:14px;top:13px;width:30px;height:30px;border-radius:50%;background:var(--go);color:var(--go-ink);font-weight:750;font-size:16px;display:flex;align-items:center;justify-content:center}
.vals{margin-top:34px;padding-top:4px;border-top:1px solid var(--line);color:var(--soft);font-size:14px}
.vals h2{margin-top:16px}
.vals table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
.vals th,.vals td{padding:5px 4px;text-align:right;font-weight:400;border-bottom:1px solid var(--line)}
.vals th{font-size:12.5px}.vals th:first-child,.vals td:first-child{text-align:left;padding-left:2px}
.vals p{font-size:14px;margin:10px 2px 0}
.bar{position:sticky;top:0;z-index:2;margin:14px -16px 0;padding:10px 16px 0;background:var(--bg);border-bottom:1px solid var(--line);font-weight:700}
.bar i{display:block;height:4px;margin:8px -16px 0;background:linear-gradient(var(--go),var(--go)) no-repeat left/var(--w,0%) 100%}
.aisles section{margin:0}
.home{margin-top:36px}.home h2{margin-bottom:2px}.home .soft{margin:0 2px 10px}
.home ul.rows{background:none;border-style:dashed}
button{font:inherit;font-weight:600;display:block;width:100%;margin:28px 0 8px;padding:14px 16px;border:1px solid var(--line);border-radius:12px;background:var(--card);color:var(--ink);cursor:pointer}
@media(min-width:860px){
body{max-width:1120px;padding:28px 32px 64px}
h1{font-size:38px}
.head{display:flex;align-items:flex-end;justify-content:space-between;gap:36px;margin-bottom:6px}
.head .go{flex:none;min-width:320px;margin:0 0 8px}
.days{grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px;margin-top:22px}
.day{padding-top:16px;padding-bottom:18px}
.cols{display:grid;grid-template-columns:minmax(340px,5fr) 7fr;gap:8px 40px;align-items:start}
.aisles{columns:3;column-gap:28px;margin-top:22px}
.aisles section{break-inside:avoid;padding-bottom:22px}.aisles h2{margin-top:0}
.bar{margin:14px 0 0;padding:10px 0 0;border:0}.bar i{margin:8px 0 0;border-radius:2px;background-color:var(--line)}
.vals,.home,.end{max-width:640px}
button{width:auto;padding:12px 20px}
}
"""


def e(t):
    return html.escape(str(t), quote=True)


def js(text):
    return json.dumps(str(text)).replace("</", "<\\/")


def lang_of(word):
    w = str(word or "de").strip().lower()
    for code, starts in (("de", ("de", "ger")), ("fr", ("fr",)), ("es", ("es", "sp")), ("it", ("it",)), ("en", ("en",))):
        if w.startswith(starts):
            return code
    return "en"


FIRST = {"fr": "1er", "it": "1º"}   # how the first of a month is written, where it is no plain 1


def elide(text):
    """Italian: "dal", "del" and "al" lose their end before 8 (otto) and 11 (undici): dall'8 all'11 gennaio."""
    return re.sub(r"\b([Dd]a|[Dd]e|[Aa])l (?=(?:8|11)\b)", r"\1ll'", text)


def day_date(iso, lang, year=False):
    """A date as the person reads it: 28. Dezember, 28 December, 28 décembre, 28 de diciembre, 28 dicembre; with the year on request."""
    try:
        d = iso if isinstance(iso, datetime.date) else datetime.date.fromisoformat(str(iso))
    except ValueError:
        return "" if iso is None else str(iso)
    mon, n = MONTHS[lang][d.month - 1], (FIRST[lang] if lang in FIRST and d.day == 1 else str(d.day))
    text = {"de": f"{n}. {mon}", "en": f"{n} {mon}", "fr": f"{n} {mon}", "es": f"{n} de {mon}", "it": f"{n} {mon}"}[lang]
    return text + ((" de " if lang == "es" else " ") + str(d.year) if year else "")


def long_date(iso, lang):
    return day_date(iso, lang, year=True)


def weekday(date, lang):
    return WEEKDAYS[lang][date.weekday()]


def aisle(key, lang):
    return AISLES[key][ORDER.index(lang)]


def some(forms, n):
    """One of (one, several) for a count."""
    return forms[0 if n == 1 else 1].format(n=n)


def join(names, lang):
    names = [str(n) for n in names]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + f' {TEXT[lang]["and"]} ' + names[-1] if names else ""


def count(x):
    """A count as a cook reads it: 2, ½, 1½."""
    whole, half = int(x), x - int(x) >= 0.25
    return (str(whole) if whole or not half else "") + ("½" if half else "")


def unit(word, n, lang):
    """The word for what a thing is counted in, in the person's language, for one or for several."""
    rec = UNIT_OF.get(str(word or "Stück").strip().lower())
    if not rec:
        return str(word)
    return rec[lang][0 if (n < 2 if lang == "fr" else n <= 1) else 1]


def in_pieces(grams, r, lang):
    """Grams as pieces where they make whole or half pieces, else as grams."""
    if r.get("piece_g"):
        k = grams / r["piece_g"]
        if k >= 0.5 and abs(k * 2 - round(k * 2)) < 0.02:
            return f'{count(round(k * 2) / 2)} {unit(r.get("piece_name"), k, lang)}'
    return f"{grams} g"


def cook(r, lang, each=True):
    """A recipe's row: (the amount for everyone at the table, [the small words beside it])."""
    T = TEXT[lang]
    small = [f'{T["each"]} {r["per_adult_g"]} g'] if each else []
    if r["pieces"]:
        return f'{count(r["pieces"])} {unit(r["piece_name"], r["pieces"], lang)}', [f'{T["about"]} {r["household_g"]} g'] + small
    return f'{r["household_g"]} g', small


def buy(s, lang):
    """A row of the shopping list: (what to take, [the small words beside it]). Whole packs or pieces first,
    the grams the week needs small beside them."""
    T = TEXT[lang]
    big, small = [], []
    if s.get("grams"):
        if s.get("packs"):
            big.append(f'{s["packs"]} {unit(s.get("pack_name") or "Packung", s["packs"], lang)}')
            small += [T["pack_each"].format(a=in_pieces(s["pack_g"], s, lang)), T["needed"].format(a=in_pieces(s["grams"], s, lang))]
        elif s.get("pieces"):
            big.append(f'{s["pieces"]} {unit(s.get("piece_name"), s["pieces"], lang)}')
            small.append(f'{T["about"]} {s["grams"]} g')
        else:
            big.append(f'{s["grams"]} g')
    if s.get("text"):
        big.append(s["text"])
    return " + ".join(big), small


def home(s, lang):
    """A row of what is at home: (what the week takes of it, [the words that say how far it goes])."""
    T = TEXT[lang]
    big = in_pieces(s["used_g"], s, lang)
    if s["have_g"] is None:
        return big, [T["enough"]]
    if not s["covers"]:
        return big, [T["rest"]]
    return big, ([T["have"].format(a=in_pieces(s["have_g"], s, lang))] if s["have_g"] != s["used_g"] else [])


def line(name, pair, note=None):
    """A row as one line of text, for plan.md and shopping.md."""
    big, small = pair[0], list(pair[1]) + ([note] if note else [])
    return name + (f": {big}" if big else "") + (f' ({", ".join(small)})' if small else "")


def macros(a, lang):
    T = TEXT[lang]
    return (f'{T["per_adult"]}: {a["kcal"]:.0f} kcal, {a["protein_g"]:.0f} g {T["protein"]}, '
            f'{a["carbs_g"]:.0f} g {T["carbs"]}, {a["fat_g"]:.0f} g {T["fat"]}.')


def span_of(result, lang):
    """The days the plan covers, first to last: "4. bis 10. Januar 2027". Without dates: "Woche ab ..."."""
    days = sorted(datetime.date.fromisoformat(m["date"]) for m in result["meals"] if m.get("date"))
    if len(days) < 2 or days[0] == days[-1]:
        week = TEXT[lang]["week"].format(d=long_date(days[0] if days else result["week_of"], lang))
        return elide(week) if lang == "it" else week
    a, b = days[0], days[-1]
    first = day_date(a, lang, year=a.year != b.year)
    if (a.year, a.month) == (b.year, b.month):
        first = {"de": f"{a.day}.", "fr": "1er" if a.day == 1 else str(a.day), "it": "1º" if a.day == 1 else str(a.day)}.get(lang, str(a.day))
    last = long_date(b, lang)
    return {"de": f"{first} bis {last}", "en": f"{first} to {last}", "fr": f"Du {first} au {last}",
            "es": f"Del {first} al {last}", "it": elide(f"Dal {first} al {last}")}[lang]


def facts(result, lang):
    """The short head of the week: who eats, how many dinners, the shop."""
    T = TEXT[lang]
    dinners = sum(1 for m in result["meals"] if not m.get("off"))
    return ([T["for"].format(names=join(result["people"], lang)), some(T["dinners"], dinners)]
            + ([T["shop_at"].format(shop=result["shop"])] if result.get("shop") else []))


def marks(m, lang):
    """The small marks of a dish: [(kind, words)] for vegetarian, guests, someone away."""
    T = TEXT[lang]
    out = [("veg", T["veg"])] if m.get("vegetarian") else []
    g = m.get("guests") or {}
    if g.get("count"):
        named = g["names"] if 0 < len(g["names"]) == g["count"] <= 3 else None
        out.append(("guest", T["with"].format(names=join(named, lang)) if named else some(T["guests"], g["count"])))
    if m.get("away"):
        out.append(("away", T["without"].format(names=join(m["away"], lang))))
    return out


def eaters(m, lang):
    """Who sits at the table for this dish, as words."""
    T, g = TEXT[lang], m.get("guests") or {}
    unnamed = (g.get("count") or 0) - len(g.get("names") or [])
    return T["for"].format(names=join(m["people"] + (g.get("names") or []) + ([some(T["guests"], unnamed)] if unnamed else []), lang))


def page(title, body, lang, script=""):
    return (f'<!doctype html>\n<html lang="{lang}"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<meta name="color-scheme" content="light dark"><meta name="den-kind" content="other"><title>{e(title)}</title><style>{CSS}</style></head><body>\n{body}\n'
            + (f"<script>\n{script}\n</script>" if script else "") + "</body></html>\n")


def chips(found):
    if not found:
        return ""
    return '<p class="marks">' + "".join('<i class="m %s">%s</i>' % (k, e(t)) for k, t in found) + "</p>"


def row(name, big, small=(), under=(), tick=None, stack=False):
    """One row: the name, the amount large, the small words below the amount (`stack`: a line each) and below
    the name. With `tick` it is a row to tick off."""
    under = "".join("<small>%s</small>" % e(x) for x in under if x)
    small = [x for x in small if x]
    if stack:
        small = "".join("<small>%s</small>" % e(x) for x in small)
    else:   # one line where it fits; a line breaks between two amounts, never inside one
        small = "<small>%s</small>" % " · ".join("<span>%s</span>" % e(x) for x in small) if small else ""
    much = ("<b>%s</b>" % e(big) if big else "") + small
    inner = '<span class="what">%s%s</span>' % (e(name), under) + ('<span class="much">%s</span>' % much if much else "")
    if tick:
        return '<li><label><input type="checkbox" id="%s">%s</label></li>' % (e(tick), inner)
    return "<li>%s</li>" % inner


def write(out, result, lang, shared=""):
    """Write the pages into the folder `out` from the script's result. Returns the file names. `shared`: the name of the small
    program that shows this list with the ticks of all phones, while the box runs it: the page shows the way there."""
    T = TEXT[lang]
    span = span_of(result, lang)
    cooked = [m for m in result["meals"] if not m.get("off")]
    made = []
    for old in out.glob("recipe-*.html"):   # a week planned again has no pages of dishes that are gone
        old.unlink()

    # one page per dish
    for m in cooked:
        rows = "".join(row(r["name"], *cook(r, lang)) for r in m["ingredients"])
        steps = "".join(f"<li>{e(s)}</li>" for s in m["steps"])
        shares = " ".join([T["share_intro"]] + [T["share_one"].format(name=s["name"], pct=round(s["share"] * 100))
                                                 for s in m["shares"]]) if m["shares"] else ""
        when = f'<b>{e(m["day"])}</b>{e(day_date(m["date"], lang))}'
        body = (f'<a class="top" href="./">&larr; {e(T["to_week"])}</a>'
                f'<header class="head"><div><p class="eyebrow">{when}</p><h1>{e(m["title"])}</h1>{chips(marks(m, lang))}'
                f'<p class="facts"><span>{e(eaters(m, lang))}</span></p></div></header>'
                f'<div class="cols"><section><h2>{e(T["ingredients"])}</h2><ul class="rows">{rows}</ul>'
                + (f'<p class="soft">{e(shares)}</p>' if shares else "") + "</section>"
                + (f'<section><h2>{e(T["steps"])}</h2><ol class="steps">{steps}</ol></section>' if steps else "") + "</div>"
                + f'<div class="end"><p class="vals">{e(macros(m["per_adult"], lang))}</p>'
                f'<a class="go" href="shopping.html"><span>{e(T["to_list"])}</span><small>&rarr;</small></a></div>')
        (out / f'recipe-{m["n"]}.html').write_text(page(m["title"], body, lang), encoding="utf-8")
        made.append(f'recipe-{m["n"]}.html')

    # the week
    cards = []
    for m in result["meals"]:
        when = f'<span class="when"><b>{e(m["day"])}</b>{e(day_date(m["date"], lang))}</span>'
        if m.get("off"):
            cards.append(f'<div class="day off">{when}<span class="dish">{e(T["off"])}</span>'
                         + (f'<span class="note">{e(m["note"])}</span>' if m["note"] else "") + "</div>")
        else:
            cards.append(f'<a class="day" href="recipe-{m["n"]}.html">{when}<span class="dish">{e(m["title"])}</span>'
                         f'{chips(marks(m, lang))}</a>')
    things = some(T["things"], len(result["shopping"]))
    target = result["target_per_adult_per_meal"]
    values = "".join(
        f'<tr><td>{e(m["day"])}</td><td>{m["per_adult"]["kcal"]:.0f}</td><td>{m["per_adult"]["protein_g"]:.0f} g</td>'
        f'<td>{m["per_adult"]["carbs_g"]:.0f} g</td><td>{m["per_adult"]["fat_g"]:.0f} g</td></tr>' for m in cooked)
    body = (f'<header class="head"><div><p class="eyebrow">{e(T["plan"])}</p><h1>{e(span)}</h1>'
            f'<p class="facts">{"".join(f"<span>{e(x)}</span>" for x in facts(result, lang))}</p></div>'
            f'<a class="go" href="shopping.html"><span>{e(T["shopping"])}</span><small>{e(things)} &rarr;</small></a></header>'
            f'<div class="days">{"".join(cards)}</div>'
            f'<section class="vals"><h2>{e(T["per_adult"])}</h2><table><tr><th></th><th>kcal</th><th>{e(T["protein"])}</th>'
            f'<th>{e(T["carbs_short"])}</th><th>{e(T["fat"])}</th></tr>{values}</table>'
            f'<p>{e(T["target"].format(kcal=round(target["kcal"]), p=round(target["protein_g"])))}</p></section>')
    (out / "index.html").write_text(page(f'{T["plan"]}, {span}', body, lang), encoding="utf-8")

    # the shopping list: the shop's aisles in walking order, then what is at home
    parts = []
    for key in result.get("aisle_order") or AISLES:
        rows = [s for s in result["shopping"] if s["aisle"] == key]
        if rows:
            parts.append(f'<section><h2>{e(aisle(key, lang))}</h2><ul class="shop">'
                         + "".join(row(s["name"], *buy(s, lang), under=[s.get("note")], tick=s["id"], stack=True) for s in rows)
                         + "</ul></section>")
    at_home = result.get("at_home") or []
    shop = '<p class="eyebrow">%s</p>' % e(result["shop"]) if result.get("shop") else ""
    head = "".join("<span>%s</span>" % e(x) for x in (span, some(T["things"], len(result["shopping"]))))
    if at_home:
        head += '<span><a href="#home">%s</a></span>' % e(T["home_n"].format(n=len(at_home)))
    body = (f'<a class="top" href="./">&larr; {e(T["to_week"])}</a>'
            f'<header class="head"><div>{shop}'
            f'<h1>{e(T["shopping"])}</h1><p class="facts">{head}</p></div>'
            + (f'<a class="go" id="shared" hidden><span>{e(T["shared"])}</span><small>&rarr;</small></a>' if shared else "") + "</header>"
            + (f'<p class="bar" aria-live="polite"><span id="bar"></span><i id="fill"></i></p>'
               f'<div class="aisles">{"".join(parts)}</div>' if parts else f'<p>{e(T["nothing"])}</p>')
            + (f'<section class="home" id="home"><h2>{e(T["home"])}</h2><p class="soft">{e(T["home_hint"])}</p><ul class="rows">'
               + "".join(row(s["name"], home(s, lang)[0], under=home(s, lang)[1]) for s in at_home) + "</ul></section>"
               if at_home else "")
            + (f'<div class="end"><button type="button" id="clear">{e(T["clear"])}</button>'
               f'<p class="soft" id="stay" data-open="{e(T["stay_open"])}">{e(T["stay"])}</p></div>' if parts else ""))
    script = ("""
var KEY = "shopping:" + %s, OF = %s, ticks = {};
try { ticks = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (err) {}
try { var st = document.getElementById("stay"); if (st && localStorage.shortLived) st.textContent = st.dataset.open; } catch (err) {}   // in a family the browser keeps nothing for a Mate's page
var boxes = [].slice.call(document.querySelectorAll("ul.shop input"));
function show() {
  var n = boxes.filter(function (b) { return b.checked; }).length;
  document.getElementById("bar").textContent = OF.replace("{a}", n).replace("{b}", boxes.length);
  document.getElementById("fill").style.setProperty("--w", (boxes.length ? 100 * n / boxes.length : 0) + "%%");
}
function keep() { try { localStorage.setItem(KEY, JSON.stringify(ticks)); } catch (err) {} }
boxes.forEach(function (b) {
  b.checked = !!ticks[b.id];
  b.addEventListener("change", function () { ticks[b.id] = b.checked; keep(); show(); });
});
document.getElementById("clear").addEventListener("click", function () {
  ticks = {}; boxes.forEach(function (b) { b.checked = false; }); keep(); show();
});
show();
""" % (js(result["week_of"]), js(T["of"]))) if parts else ""
    if shared:   # the address of this page names the Mate: /m/<key>/<Mate>/<week>/shopping.html. In the shared list itself there is nothing to show
        script += """
var to = document.getElementById("shared"), at = location.pathname.match(/^\\/m\\/(?:~[^\\/]+\\/)?([^~]+)\\/([^\\/]+)\\/shopping\\.html$/);
if (at) { to.href = "/s/" + at[1] + "/" + %s + "/" + at[2] + "/shopping.html"; to.hidden = false; }
""" % js(shared)
    (out / "shopping.html").write_text(page(f'{T["shopping"]}, {span}', body, lang, script), encoding="utf-8")
    return ["index.html"] + made + ["shopping.html"]
