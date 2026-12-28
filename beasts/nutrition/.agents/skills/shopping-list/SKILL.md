---
name: shopping-list
description: Give or update the shopping list for a planned week. Use when the person asks for the shopping list, says what is already in the house, names their shop or its order, or wants something more on the list.
---
1. The list is `shopping.md` in the week's folder (`work/<first day>_week/`), written by the script; the same
   list to tick off on the phone is `shopping.html` beside it. Run `ls work/` and take the newest week unless
   the person names another. What was ticked off already: `python3 tools/share.py bought work/<first day>_week`.
2. What the person says goes into that week's `week.json`, in the field `ref/inputs.md` names for it:
   - what is in the house: `at_home`, by ingredient id, as grams, `{"pieces": 6}`, `{"packs": 2}` or `"enough"`;
   - something more for the list that belongs to no dish: `also_buy`;
   - the shop and the order of its aisles: `shop`;
   - what one pack holds in that shop: `packs`.
   Then run `python3 tools/portions.py work/<first day>_week/week.json` again. Do not change the tools for any
   of these. Write what will hold next week too (the shop, its order, pack sizes) into `guidance/household.md`.
3. Run `python3 tools/share.py work/<first day>_week`. Answer with the address of the shopping list it prints, on a
   line of its own, exactly as printed, and in one sentence with what it prints below (who sees the ticks, who can
   open it); then the list from `shopping.md`, copied as it is. Ticks stay when the list changes.
