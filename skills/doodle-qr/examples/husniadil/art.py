import math
URL = "https://husniadil.com"
VERSION = 6
BG, INK, ACCENT = "#FFF6E5", "#2B1A12", "#B3261E"
STROKES, CLEAN, TINTS = [], [], {}
def add(pts, tint=None, clean=0):
    if tint: TINTS[len(STROKES)] = tint
    if clean: CLEAN.append((pts, clean))
    STROKES.append(pts)
def arc(cx, cy, rx, ry, a0, a1, k=14):
    return [(cx + rx*math.cos(math.radians(a0+(a1-a0)*i/k)), cy + ry*math.sin(math.radians(a0+(a1-a0)*i/k))) for i in range(k+1)]
# "ngopi"
def n_(x, y): add([(x, y), (x, y+5)]); add([(x, y+1.7), (x+1.1, y+.3), (x+2.4, y), (x+3.7, y+.9), (x+4, y+2.2), (x+4, y+5)])
def o_(x, y): add(arc(x+2, y+2.5, 2, 2.5, -90, 270), clean=6)
n_(2, 10)
add([(13, 11), (11, 10), (9, 11), (9, 13.5), (10.5, 15), (13, 13.6)]); add([(13, 10), (13, 16), (12, 17.2), (10, 17.2), (9, 16.4)])
o_(17, 10)
add([(25, 10), (25, 18)]); add([(25, 11.5), (27, 10), (29, 11), (29, 13.6), (27.4, 15), (25, 14)])
add([(33, 10), (33, 15)]); add([(33, 8), (33.1, 8)])
# cup, steam, handle
add([(11, 24), (25, 24), (24.6, 28), (23, 31), (20, 32), (16, 32), (13, 31), (11.4, 28), (11, 24)], "#E8B98A", 9)
add([(25, 25), (28, 25), (29, 27), (28, 29), (24.6, 29.4)])
for x in (14, 18, 22): add([(x, 22.6), (x+.9, 21.4), (x, 20.2), (x+.9, 19)])
add([(9, 34), (27, 34)])
# cloud, and a laptop
add([(31, 24), (30.4, 22.6), (32, 21.2), (34, 21.5), (35.5, 20), (38, 21), (38.6, 23), (37.6, 24.6), (31, 24)], "#BFE3F2", 6)
add([(12, 36), (24, 36), (25, 39.8), (11, 39.8), (12, 36)], "#FFD08A", 5)
# smiley bottom left-middle
add(arc(4, 24, 3, 3, -90, 270), "#FFE07A", 8); add([(2.8, 25), (4, 26), (5.2, 25)])
