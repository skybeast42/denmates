---
name: plan-week
description: Plan the household's meals for some days or a week, with amounts, recipe pages and a shopping list for the phone. Use when the person asks for a meal plan, dinners, "was essen wir", or a shopping list for meals.
---
**First:** when the person wants a week or four and more days planned, and your task names no step of the routine `week`:
stop here, run `den-routine start week`, and do what it prints. It sends you to the steps below, some at a time, and
lets the person decide in between. Go through all the steps in one go only for one to three dinners, or for a change.

1. Read `ref/rules.md`, `ref/inputs.md` and `guidance/household.md`. If `guidance/household.md` does not exist,
   write it from what the person said: who eats (a name and a share: 1.0 for an adult, about 0.6 for a child of
   eight), what must be avoided, likes and dislikes. Keep there too, once the person has said them: the shop,
   the order of its aisles, pack sizes, and who comes as a guest. If you do not know who eats or for how many
   days, ask and stop.
2. The week's folder is `work/<first day of the plan, YYYY-MM-DD>_week/`, for example `work/2026-12-28_week/`.
   Run `ls work/`. If an earlier week is there, read its `plan.md` so that this week differs, and run
   `python3 tools/share.py bought`: it prints what the household ticked off of its last shopping list and what not.
   What was not ticked was perhaps not bought. It does not say what is left in the house: only the person knows that.
3. Draft the dishes, one per day asked for. For each: a title, its ingredients and three or four short cooking
   steps in the person's language. Use only ingredient ids from the column `id` of `ref/catalog.csv` (run
   `cut -d, -f1 ref/catalog.csv` to see them). A dish usually has one protein, one side, one or two vegetables,
   a fat and seasonings. Give seasonings a fixed amount per adult with `"fixed_g"` (garlic 3, soy sauce 8,
   spices 2, lemon juice 10). A step names only ingredients of its dish. One vegetable is in at most three
   dinners.
4. Write `week.json` into the week's folder in exactly the shape of `ref/week.example.json` (copy that file and
   change it; its dishes, its names and its shop only show the shape, draft your own). `"language"` is `de`,
   `en`, `fr`, `es` or `it`. Fill a field only with what the person said, and leave out the ones they said nothing
   about: guests at a meal (`guests`), someone who is away (`away`), a day on which nobody cooks (`off`), what
   is in the house (`at_home`), things to buy that belong to no dish (`also_buy`), the shop and the order of
   its aisles (`shop`), pack sizes (`packs`). `ref/inputs.md` says how each is written. Do not change the tools
   for any of these.
5. Run `python3 tools/portions.py work/<first day>_week/week.json`. If it prints STOP, fix what it names in
   `week.json` and run it again.
6. Read `check.md` in that folder. If a meal is "low" in kcal or protein, add or swap one ingredient. If a line
   starts with WARNING, change the dishes or the step it names. Then run the script again; do this at most
   twice, then leave it and tell the person what is left.
7. Run `python3 tools/share.py work/<first day>_week`. It prints two addresses, the week's and the shopping list's, and
   who can open them. It also sees to it that the list shows the same ticks on every phone.
8. Answer the person: the dishes as a short list; then the two addresses, each on a line of its own, exactly as
   printed, saying which is the week with its recipes and which is the shopping list to tick off on the phone, and
   in one sentence what the script printed below them (who sees the ticks, who can open it);
   then the shopping list from `shopping.md` copied as it is. Do not change any number, and do not add amounts
   of your own.
