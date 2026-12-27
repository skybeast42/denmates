---
name: picture
description: Change a picture (cut, turn, brighten, make smaller, black and white, write on it, blur a part, put two together) or draw a plan, a sign or a chart. Use when the person sends a picture and wants it changed, or asks for a drawing.
---
1. A picture the person sent lies in `talk/pictures/`; the message names it. Look at it first. It stays as it is: what
   you make is a new file in a work folder (`AGENTS.md`, "Where things go").
2. To change a picture, run `den-picture`. It does the steps in the order you write them:
   `den-picture talk/pictures/<name>.jpg --turn 90 --cut 10%,0,80%,100% --light 1.2 -o work/<folder>/garden.jpg`.
   `den-picture <picture>` alone prints its size, `den-picture --help` every step: cut, trim, turn, mirror, width,
   height, light, contrast, colour, sharp, blur, text, border, beside, below.
3. Look at the new picture before you answer. If it is not what the person asked for, do it again from the first
   picture, with other numbers.
4. To draw a plan, a sign, a chart or a simple figure, write an SVG file by hand, as `work/<folder>/plan.svg`, with
   `xmlns="http://www.w3.org/2000/svg"`, a `viewBox`, `width` and `height`, and nothing from the internet in it. The
   numbers of a chart come from a script (rule 5).
5. Name the new picture by its path in your answer, as `work/<folder>/garden.jpg`. The page shows it under your answer.
6. Asked for a photo or a painting: if you have a tool of your own that makes pictures, use it, lay the picture into
   the work folder and name it as in 5. If you have none, you cannot do it. You also cannot take a person or a thing
   out of a photo, or change a face. Say so in one sentence, and offer what you can do.
