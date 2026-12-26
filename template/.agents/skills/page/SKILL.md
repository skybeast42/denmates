---
name: page
description: Make a web page the person opens on the computer or the phone, for example a plan, a list to tick, an overview or a small game. Use when the person asks for a page, for something on the phone, or for something to tick or to look at.
---
1. Choose the work folder (`AGENTS.md`, "Where things go"). The first page in it is `index.html`. Further pages
   get names of their own (`list.html`).
2. Write one complete HTML file. It starts with `<!doctype html>` and has `<meta charset="utf-8">`,
   `<meta name="viewport" content="width=device-width, initial-scale=1">` and a `<title>` that says what the
   page is. All CSS and all JavaScript stand inside the file.
3. Nothing from the internet: no fonts, scripts or pictures from other sites. They will not load. A picture is a
   file in the same folder, or SVG written into the page.
4. Make it for a phone first: one column, text at least 16px, buttons and tick boxes large enough for a finger.
5. What the person ticks or types can be kept on their device with `localStorage`. The page cannot send
   anything to the box or to the internet, and it cannot change your files.
6. Numbers on the page come from a script (rule 5). If the page shows data that will change (a plan, a list),
   let a script write the HTML from the data, so that it can be made again.
7. Run `den-link work/<folder>/index.html`. It prints the page's address. Put that address into your answer on a
   line of its own, exactly as printed. The person opens it from there.
8. Say in one sentence what the page shows. Do not paste the HTML into the answer.
