---
name: "doodle-qr"
description: "Makes a hand-drawn doodle QR code whose messy strokes are the QR data itself, for any link, theme or brand. Use for a cute, doodle, scribble or artistic QR code, or \"bikin QR lucu\"."
---

# Doodle QR

Draw a full-canvas scribble (hand lettering plus small drawings) that scans as a QR code. No visible grid of dots and no logo pasted over the middle: the lines themselves carry the data.

## How it works

- A scanner only samples the centre of each cell. A line may go anywhere between centres.
- A short link fills a small part of a version 6 code. The rest is padding that scanners do not check, so those bits are free. The script picks them, by elimination over the Reed-Solomon code, so dark cells fall under the drawing.
- Strokes are then bent onto dark centres and away from light ones. Leftover dark cells become dashes, hearts, stars and dots. A little error correction is spent on the ugliest spots.

## Steps

1. Settle the link and the theme. Ask only if the link is missing. Encode exactly the link the user gave; for a handle, use the platform's plain profile address. Take words, drawings and colours from the theme or from brand files the user has.
2. Install: `python3 -m pip install numpy opencv-python-headless reedsolo segno cairosvg zxing-cpp`.
3. The generator is `scripts/doodle_qr.py` in this skill's folder. Run it as it is.
4. Write `art.py` in the user's working folder (format below; `examples/husniadil/art.py` is a complete one). Aim for one or two short words and four to six simple drawings.
5. Run `python3 <skill folder>/scripts/doodle_qr.py art.py out`. It writes `out.svg` and `out.png` and prints the scan tests. It takes well under a minute.
6. Look at the PNG. Fix what does not read as a drawing, then run again. Two or three rounds is normal.
7. Deliver the PNG and the SVG, say what the code opens, give the test result, and ask the user to scan it with a phone before printing or posting.

## Layout of the canvas

Coordinates are cells: x is the column, y is the row, both from 0 to 40 in version 6. Whole numbers are cell centres.

- The three corner squares take x 0-7, y 0-7; x 33-40, y 0-7; x 0-7, y 33-40. Keep strokes out.
- The small square takes x 32-36, y 32-36. Use it as a sun, a window or a box with rays.
- Row 6 and column 6 alternate dark and light and cannot change. Short letters survive crossing them; faces do not.
- Good zones: a word at x 9-31, y 0-8 (x-height about 4); a bigger word at x 1-39, y 10-17; drawings at y 19-32 across the width; more at x 9-30, y 33-40.

## Drawing rules

- Put corners and straight runs on whole numbers. Lines at 0, 45 and 90 degrees come out cleanest.
- Keep parallel lines at least 2 cells apart and shapes at least 4 cells wide. Smaller details turn to mush.
- Close a shape by repeating its first point.
- Leave about half the canvas empty. If the strokes cover too much, the drawing gets jagged.
- Round letters such as o, a and g get bumpy. Draw them as octagons, or pick words with straighter letters.
- List faces and other shapes that must stay empty in `CLEAN`, weight 6 to 14. Use few of them, because every clean area pushes filler elsewhere.
- Tiny details under 0.35 cells wide (eyes, a mouth) go in `EXTRA_SVG`, placed between cell centres. SVG coordinates are cell coordinates plus 0.5.
- Dark ink on a light ground. Tints and background must stay light, and `ACCENT` must be dark (deep red or magenta is fine, yellow or cyan is not).
- Do not draw real brands' logos or known characters. Use the user's own logo or an original drawing.

## Scan check

- All three sizes must read, and at least 85 of 100 simulated photos. Below that: remove strokes, lower `SPEND` (0 is safest), or darken the ink.
- The hand-drawn corner squares make some strict readers fail even when phones read the code. Say so, and suggest a real phone test.
- Keep the 4-cell empty margin. Do not crop it or put text in it.
- If the link does not fit, shorten it. Versions 4, 5 and 6 are supported; 6 leaves the most freedom.

## art.py example

```python
import math
URL = "https://example.com"
VERSION = 6
BG, INK, ACCENT = "#FFF6E5", "#2B1A12", "#B3261E"
STROKES, CLEAN, TINTS = [], [], {}
# optional: FILLERS = "hhso.+x~" (heart, star, dot, plus, cross, wave), SEED = 5, SPEND = 3, EXTRA_SVG = ""

def add(pts, tint=None, clean=0):
    if tint: TINTS[len(STROKES)] = tint
    if clean: CLEAN.append((pts, clean))
    STROKES.append(pts)

def arc(cx, cy, rx, ry, a0, a1, k=14):
    return [(cx + rx*math.cos(math.radians(a0+(a1-a0)*i/k)), cy + ry*math.sin(math.radians(a0+(a1-a0)*i/k))) for i in range(k+1)]

# letters, 4 wide and 5 tall: n, u, y
def n_(x, y): add([(x, y), (x, y+5)]); add([(x, y+1.7), (x+1.1, y+.3), (x+2.4, y), (x+3.7, y+.9), (x+4, y+2.2), (x+4, y+5)])
def u_(x, y): add([(x, y), (x, y+3.7), (x+.8, y+4.9), (x+2, y+5), (x+3.1, y+4.4), (x+4, y+3.4), (x+4, y)]); add([(x+4, y+3.4), (x+4, y+5)])
def y_(x, y): add([(x, y), (x+.2, y+2.6), (x+1.2, y+4), (x+2.6, y+4), (x+4, y+2.8), (x+4, y)]); add([(x+4, y+2.5), (x+4, y+6), (x+3, y+7.3), (x+1.4, y+7.4), (x+.4, y+6.5)])
n_(9, 10); u_(16, 10); y_(23, 10)

# a steaming cup
add([(11, 24), (25, 24), (24.6, 28), (23, 31), (20, 32), (16, 32), (13, 31), (11.4, 28), (11, 24)], "#E8B98A", 9)
add([(25, 25), (28, 25), (29, 27), (28, 29), (24.6, 29.4)])
for x in (14, 18, 22): add([(x, 22.6), (x+.9, 21.4), (x, 20.2), (x+.9, 19)])
# a flag on a pole
add([(33, 20), (33, 30)]); add([(33, 20.3), (34.6, 19.7), (36, 20.6), (38, 20.2), (38, 24.6), (36, 25), (34.6, 24.2), (33, 24.8)], "#FF9CBD", 5)
```
