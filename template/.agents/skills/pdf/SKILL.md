---
name: pdf
description: Make a PDF the person can print or send, for example a letter, a one-page overview or a list. Use when the person asks for a PDF, for something to print, or for a letter.
---
1. Choose the work folder (`AGENTS.md`, "Where things go"). Write the content there as one complete HTML file,
   for example `letter.html`, with `<meta charset="utf-8">` and the CSS inside the file. Nothing from the
   internet.
2. For paper, put this into the CSS: `@page { size: A4; margin: 25mm 20mm; }` and
   `body { font-family: "DejaVu Serif", serif; font-size: 11pt; line-height: 1.4; }`. The box has the typefaces
   DejaVu Serif, DejaVu Sans and DejaVu Sans Mono.
3. A letter has, in this order: the sender with address, the receiver with address, place and date, a subject
   line in bold, the salutation, the text, the closing, and room for the signature. What you do not know (an
   address, a customer number) is not made up: write `[...]` with what is missing, and ask the person for it.
4. Run `den-pdf work/<folder>/letter.html`. It writes `letter.pdf` beside the HTML file and prints its address.
   If it prints a problem, fix the HTML and run it again.
5. Put the address into your answer on a line of its own, exactly as printed, and say in one sentence what the
   PDF is. Never send it anywhere yourself (rule 3).
