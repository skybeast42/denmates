---
name: add-ingredient
description: Add an ingredient that is missing from ref/catalog.csv. Use when tools/portions.py stops with "not in the catalog", or when the person wants a food the catalog does not have.
---
1. An ingredient is only added with a source. Two sources count: the nutrition table on the package, read to
   you by the person (per 100 g: energy in kcal, protein, carbohydrates, fat, fibre), or USDA FoodData Central if
   you can look the food up there. Never use values from memory. Without a source, choose another ingredient
   and tell the person why.
2. Add one row to `ref/catalog.csv` with every column filled: `id` (lowercase, words joined by `_`), `name_en`,
   `name_de`, `kind` (one of: protein, legume_dry, legume, liquid, dairy, cheese, fat, carb_dry, carb_fresh, veg,
   aromatic, fruit, flavour, nuts, sweet), `aisle` (one of: meat_fish, canned, chilled, dry_goods, produce,
   bakery, frozen, oils_spices), the five values per 100 g, `fibre_known` yes or no, `kcal_check` empty,
   `piece_g` and `piece_name_de` only if it is bought by the piece, and `source` saying where the numbers come
   from ("label, read by <name> on <date>" or "USDA FoodData Central <id>").
3. Run the script again.
