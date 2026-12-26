# What week.json can hold

`tools/portions.py` reads everything a household needs from `week.json`. For these needs you change `week.json`
and run the script again. You do not change the tools. `ref/week.example.json` shows the shape. A field the
person said nothing about is left out.

## For the whole week

| Field | What it says | Example |
|---|---|---|
| `week_of` | The first day of the plan. | `"2026-12-28"` |
| `language` | The person's language: `de`, `en`, `fr`, `es` or `it`. | `"de"` |
| `people` | Who eats, each with a share. 1.0 eats like an adult, a child of eight about 0.6. | `[{"name": "Mia (8 Jahre)", "share": 0.6}]` |
| `meal_share` | The part of a day's food this meal covers. A dinner is 0.35. | `0.35` |
| `targets_per_day` | The household's own daily targets, if it has any. | `{"kcal": 2200}` |
| `shop` | The shop's name, and its aisles in the order the person walks through it. Aisles left out follow in the usual order. | `{"name": "Markthalle", "aisle_order": ["bakery", "produce"]}` |
| `packs` | What one pack holds in the person's shop, by ingredient id. The list then says whole packs. | `{"pasta_dry": {"g": 500, "name": "Packung"}}` |
| `at_home` | What is in the house, by ingredient id: grams, pieces, packs, or `"enough"`. | `{"olive_oil": "enough", "egg_whole": {"pieces": 6}, "potatoes": 1000}` |
| `also_buy` | Things for the list that belong to no dish. | see below |

An entry of `also_buy` is one of two kinds:

- A food of the catalog: its `id` with `grams`, `pieces` or `packs`. It joins the row the dishes already have,
  so the list has one row per item. `{"id": "egg_whole", "pieces": 6, "note": "Frühstück"}`
- Anything else: a `name`, the `amount` in the person's words, and an `aisle`.
  `{"name": "Kaffee", "amount": "1 Packung", "aisle": "dry_goods"}`

`note` says what the thing is for. It stands small beside the amount.

## For one entry of `meals`

| Field | What it says | Example |
|---|---|---|
| `day` | The day's name in the person's language. The script works out the date from `week_of`. `date` may stand in its place. | `"Montag"` or `"date": "2026-12-28"` |
| `title`, `ingredients`, `steps` | The dish. An ingredient is an id of the catalog. A seasoning gets `fixed_g`, the grams per adult. | `{"id": "garlic", "fixed_g": 3}` |
| `guests` | Who eats only this meal: a name, and a share if the guest is not an adult. Or only how many. | `[{"name": "Oma"}, {"name": "Tim (6 Jahre)", "share": 0.5}]` or `[{"count": 2}]` |
| `away` | Names from `people` who do not eat this meal. | `["Ben"]` |
| `off` | Nobody cooks on this day. The value says why, in the person's words. The entry needs only `day` and `off`. | `{"day": "Mittwoch", "off": "Bei Freunden eingeladen"}` |
| `vegetarian` | Only where the script cannot tell by itself: `true` or `false`. | `true` |

## The words

- Aisles: `produce`, `meat_fish`, `chilled`, `bakery`, `dry_goods`, `canned`, `frozen`, `oils_spices`, and
  `other` for things that are no food.
- A pack's `name` that the pages put into the person's language: Packung, Dose, Glas, Flasche, Beutel, Becher,
  Netz, Knolle, Bund, Stück. Another word stays as you wrote it.

## What the script does with it

- A recipe's amounts are for everyone at the table that evening: the household without those away, plus the
  guests. A recipe names whole pieces. Only a big piece, like a potato, is cut in half.
- The list says whole pieces and whole packs, rounded up. The grams the week needs stand small beside them.
- What is at home is taken off the list and shown in its own block at the end of the list.
- A dish without meat and fish gets the mark "vegetarian". Guests, someone away and a day without cooking get
  their marks too.
- `check.md` has a line that starts with WARNING when one vegetable is in more than three dinners, when the same
  main protein comes on two days in a row, or when a step names a food the dish does not hold.
