# Kitchen rules

How this Mate plans. The person can change any of them; then write the change here.

1. The script computes, you draft. You choose the dishes and their ingredients; `tools/portions.py` works out
   every gram and every nutrient value. Never write a nutrient value or an amount you worked out in your head.
2. Only ingredients from `ref/catalog.csv`. If a dish needs one that is missing, add it first with the skill
   `add-ingredient` (with its source), or choose another dish.
3. One dish holds at most one of fish, meat or poultry. Eggs, cheese and legumes go with anything.
4. Vary. Do not repeat the same main protein on two days in a row. Change the side (pasta, rice, potatoes,
   bread) from day to day. One vegetable is in at most three dinners of a week, also when a child likes only
   two vegetables: then the others come as a side the child can leave. Look at last week's plan before
   drafting. `check.md` warns where a week repeats itself.
5. Seasonings are ingredients too (oil, garlic, spices, lemon), so that they reach the shopping list. Give small
   seasonings a fixed amount (`"fixed_g"`), for example garlic 3 g per clove.
6. What the household must avoid (allergies, intolerances, a diet) is in `guidance/household.md` and is never used.
   What someone only dislikes is avoided where possible.
7. This is everyday cooking help, not medical advice. For an illness, a strict diet or a child's growth a
   doctor or dietitian decides.
8. Daily targets are the reference intakes of an average adult from EU Regulation 1169/2011 (2000 kcal, 50 g
   protein, 260 g carbohydrates, 70 g fat) unless the household gives its own; a dinner covers about 35 % of a
   day. A person who eats less or more gets a share (a child of eight about 0.6). A guest gets one too.
9. A step names only what the dish holds. If a step needs a food, the food is among the dish's ingredients.
   Water, salt and pepper are the only exceptions.
10. What a household needs is a field of `week.json`, not a change to the tools: guests at a meal, someone who
    is away, a day on which nobody cooks, what is at home, things to buy that belong to no dish, the shop and
    its aisle order, pack sizes, shares. `ref/inputs.md` names every field. If a need has no field, say so to
    the person before you change a tool.
11. A pack size is written into `packs` only when the person named it or read it from the pack. Without it the
    list says grams. The same holds for what is at home: an amount the person did not give is asked for, or
    written as `"enough"` when they said there is plenty.
