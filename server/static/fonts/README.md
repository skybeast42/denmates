# fonts: the page's typefaces

The page loads nothing from another host. Its typefaces are these six files. The box serves them at
`/fonts/<file>` (`server/den.py`), and the page names them in its `@font-face` rules
(`server/static/index.html`). All five families are under the SIL Open Font License 1.1. Each family's licence
text lies here as `<family>-OFL.txt`, unchanged from the source, and the copyright and licence lines are still
inside each font file.

## The files

Fetched on 2026-12-24 from the Google Fonts repository, https://github.com/google/fonts, at commit
`ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9`. The address of a source file is
`https://raw.githubusercontent.com/google/fonts/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl/<folder>/<source file>`;
its licence text is `OFL.txt` in the same folder.

| File here | Bytes | Family, version | Look | Folder and source file | Weights the page asks for |
|---|---|---|---|---|---|
| `youngserif-3.003-latin.woff2` | 16184 | Young Serif 3.003 | D, headings | `youngserif/YoungSerif-Regular.ttf` | 400 |
| `nunitosans-3.101-latin.woff2` | 27928 | Nunito Sans 3.101 | D, text | `nunitosans/NunitoSans[YTLC,opsz,wdth,wght].ttf` | 400, 700, 800 |
| `gabarito-1.000-latin.woff2` | 31560 | Gabarito 1.000 | C, headings | `gabarito/Gabarito[wght].ttf` | 700, 800 |
| `figtree-2.002-latin.woff2` | 18972 | Figtree 2.002 | C, text | `figtree/Figtree[wght].ttf` | 400, 500, 600, 700, 800 |
| `figtree-italic-2.002-latin.woff2` | 10984 | Figtree Italic 2.002 | C, the Latin names | `figtree/Figtree-Italic[wght].ttf` | 400 |
| `caveat-2.000-latin.woff2` | 72204 | Caveat 2.000 | C, the handwriting | `caveat/Caveat[wght].ttf` | 500, 600, 700 |

Together 177832 bytes (178 kB). The sources together are 1365 kB.

Copyright lines, as in the licence texts: Young Serif, 2023 The Young Serif Project Authors
(https://github.com/noirblancrouge/YoungSerif). Nunito Sans, 2016 The Nunito Sans Project Authors
(https://github.com/Fonthausen/NunitoSans). Gabarito, 2023 The Gabarito Project Authors
(https://github.com/naipefoundry/gabarito). Figtree, 2022 The Figtree Project Authors
(https://github.com/erikdkennedy/figtree). Caveat, 2014 The Caveat Project Authors
(https://github.com/googlefonts/caveat). None of them reserves a font name, so the cut files keep their names.

## What was cut down

- **Characters.** Only the Latin set that Google Fonts calls "latin" (U+0000 to 00FF, œ, the typographic
  quotes, dashes and spaces of U+2000 to 206F, the euro sign and a few more), the capitals Ÿ and ẞ that this
  set leaves out, and the four arrows. That covers German, French, Italian, English and Spanish. Cyrillic, Vietnamese
  and extended Latin are gone. A letter outside the set (a Polish name in a chat, say) is drawn in a font of
  the device.
- **Weights.** One file per family holds the whole weight axis of its source, because a file with the axis is
  smaller than two files with one weight each. The `@font-face` rules of the page limit each family to the range
  the page uses. Young Serif has one weight. Figtree Italic is cut to the one weight 400.
- **Other axes.** Nunito Sans also has width, optical size and lowercase height. They are set to the font's own
  defaults (100, 12, 500).
- **Features.** Kept: kerning, mark placement, ligatures, contextual forms (Caveat's joined letters need them),
  local forms, tabular figures. Dropped: fractions, small figures, stylistic sets, old-style figures and the other optional forms.
- **Hinting.** Dropped (Young Serif was the only family with real hinting).
- **Format.** woff2.

Checked after cutting: at every weight the page asks for, the outlines and widths of all glyphs are those of
the source (Nunito Sans differs by at most 1 of 1000 units, from setting three axes; the others by 0).

## How they were cut

Python fontTools 4.46.0 with brotli 1.1.0. The same input gives the same bytes. With the six source files in
one folder: `python3 cut.py <folder with the sources> <folder for the results>`, where `cut.py` is:

```python
import io, os, sys
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.varLib import instancer

src, out = sys.argv[1], sys.argv[2]   # the folder with the upstream files, the folder for the woff2 files
# Google Fonts' "latin" set, the two capitals it leaves out (Ÿ for French, ẞ for German) and the four arrows
KEEP = ("0000-00FF,0131,0152-0153,0178,02BB-02BC,02C6,02DA,02DC,0304,0308,0329,1E9E,2000-206F,20AC,2122,2190-2193,2212,2215,FEFF,FFFD")
CODES = [c for a, _, b in (r.partition("-") for r in KEEP.split(",")) for c in range(int(a, 16), int(b or a, 16) + 1)]

def cut(name, upstream, pin=None):
    f = TTFont(os.path.join(src, upstream), recalcTimestamp=False)
    if pin:  # an axis the page does not use is set to one value; the file is written and read again before it is cut
        f = instancer.instantiateVariableFont(f, pin)
        b = io.BytesIO(); f.save(b); b.seek(0); f = TTFont(b, recalcTimestamp=False)
    o = subset.Options()
    o.layout_features = ["kern", "mark", "mkmk", "ccmp", "locl", "liga", "calt", "clig", "rlig", "rclt", "rvrn", "curs", "tnum"]
    o.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14, 16, 17, 25]   # 0 copyright, 13 and 14 the licence
    o.hinting = False
    o.notdef_outline = True
    s = subset.Subsetter(o); s.populate(unicodes=CODES); s.subset(f)
    f.flavor = "woff2"
    f.save(os.path.join(out, name))

cut("youngserif-3.003-latin.woff2", "YoungSerif-Regular.ttf")
cut("nunitosans-3.101-latin.woff2", "NunitoSans[YTLC,opsz,wdth,wght].ttf", {"wdth": 100, "opsz": 12, "YTLC": 500})
cut("gabarito-1.000-latin.woff2", "Gabarito[wght].ttf")
cut("figtree-2.002-latin.woff2", "Figtree[wght].ttf")
cut("figtree-italic-2.002-latin.woff2", "Figtree-Italic[wght].ttf", {"wght": 400})
cut("caveat-2.000-latin.woff2", "Caveat[wght].ttf")
```

SHA-256 of the source files and of the results:

```
42bb2602364b28569fdce5eeb6ab3d81cf8090ba81b211f1229ed69f33155523  YoungSerif-Regular.ttf
f934d7142fb4784bf828da485b7dcbd90c0c80d514e9d49a5da0ed3a1ae2491d  NunitoSans[YTLC,opsz,wdth,wght].ttf
8650e2bd7747f7d74619fd7aecbcb0309e6f37b7964024f3fb15ae4833b67ca5  Gabarito[wght].ttf
26ad3db9b31ff7dde67a91ff515d022d2f495cd506590699cf264f0bfe6fb714  Figtree[wght].ttf
94dec1f18b9275d69e8b4a91b6514bdc18199048347e1c36e1285b11b0b87653  Figtree-Italic[wght].ttf
0bdb6b660482d31531b3945849fba5916b3ef8695da7024a9e6b9ee3c4157988  Caveat[wght].ttf

4743defeb7364b117e0ed56c75f78b6e3ee07aa0c77a409628ca101848ccd4c4  youngserif-3.003-latin.woff2
9cd7a5e38efce2aaa370fee9e08d18c1051d6b135052c798ddc83e4e9f3ebed7  nunitosans-3.101-latin.woff2
a0c6564e167b7e5f9dddb875a05f5d1bf011419097b5b32d216f50f961fd87b0  gabarito-1.000-latin.woff2
0b82a53524e01ea80074832d62a3023d8edae96048fe44cd33cac8f06dc2a3e9  figtree-2.002-latin.woff2
cbd48ccf1d3f5dfb6fe80004f79871a98ef5f519cb39943958abeb786bcd7478  figtree-italic-2.002-latin.woff2
74c59694ee732d7707def243b3a5bebb9ae169707796a29f3b81db7b437e8969  caveat-2.000-latin.woff2
```

## Rules for this folder

- **A changed file gets a new name.** The box tells browsers to keep a font file for a year. A file that
  changes under its old name would not reach them. The name says family, version and character set.
- The box serves only the `.woff2` files of this folder, by their plain names.
- `node tests/check_fonts.js server/static/index.html` (from `apps/den`) checks that the page and this folder
  agree, that every character of every text of the page is in every file, and the size.
- Not in the sources and so left to a font of the device: the arrow → in Young Serif, Nunito Sans and Caveat,
  the capital ẞ in Caveat, and in all but Gabarito the narrow hard space (U+202F) that a browser may put into a
  time or an amount.
