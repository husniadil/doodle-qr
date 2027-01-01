import sys, re, math, random, runpy
import numpy as np, cv2, reedsolo, segno, cairosvg, zxingcpp

art = runpy.run_path(sys.argv[1]); out = sys.argv[2]
URL = art["URL"]; VER = art.get("VERSION", 6)
INK = art.get("INK", "#1B1238"); BG = art.get("BG", "#FFF6E5"); ACCENT = art.get("ACCENT", INK)
S = [np.array(s, float) for s in art["STROKES"]]
n = 17 + 4 * VER; AL = n - 7
# blocks, data bytes per block, EC bytes per block, all at level L
BLK, ND, NE = {4: (1, 80, 20), 5: (1, 108, 26), 6: (2, 68, 18)}[VER]
NC = ND + NE

# 1. message bits: scheme+host uppercase (alphanumeric mode is smaller), rest as bytes
A = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"
m = re.match(r"(https?://[^/?#]+/?)(.*)$", URL, re.I)
head, tail = (m[1].upper(), m[2]) if m and all(c in A for c in m[1].upper()) else ("", URL)
TEXT = head + tail; bits = ""
if head:
    bits += "0010" + f"{len(head):09b}"
    for i in range(0, len(head) - 1, 2): bits += f"{A.index(head[i])*45 + A.index(head[i+1]):011b}"
    if len(head) % 2: bits += f"{A.index(head[-1]):06b}"
if tail:
    raw = tail.encode(); bits += "0100" + f"{len(raw):08b}" + "".join(f"{b:08b}" for b in raw)
FIX = [int(b) for b in bits + "0000"]
assert len(FIX) <= ND * 8, "URL too long: use a shorter link or a higher VERSION"
print(f"grid {n}x{n}, message uses {len(FIX)} of {BLK*ND*8} data bits")

# 2. wanted picture: distance from every cell centre to the nearest stroke
def dens(p, st=.2):
    o = []
    for a, c in zip(p[:-1], p[1:]):
        k = max(1, round(np.hypot(*(c - a)) / st)); o += [a + (c - a) * i / k for i in range(k)]
    return np.array(o + [p[-1]])
yy, xx = np.mgrid[:n, :n]; D = np.full((n, n), 9.)
for p in S:
    for q in dens(p, .12): D = np.minimum(D, np.hypot(xx - q[0], yy - q[1]))
T = (D < .45).astype(int)
W = np.select([D < .25, D < .36, D < .55, D < .72, D < 1.15, D < 1.6], [10, 6, 1.5, 5, 8, 3], 1.)
for poly, w in art.get("CLEAN", []):          # areas to keep free of filler
    z = np.zeros((n, n), np.uint8); cv2.fillPoly(z, [np.round(np.array(poly)).astype(np.int32)], 1)
    W[(z == 1) & (T == 0) & (W < w)] = w
F = np.zeros((n, n), int); F[:9, :9] = F[:9, -8:] = F[-8:, :9] = 1; F[6] = 1; F[:, 6] = 1; F[AL-2:AL+3, AL-2:AL+3] = 1

# 3. choose the free padding bits so the code matches the picture (GF(2) elimination)
order = []; up = True; col = n - 1
while col > 0:
    if col == 6: col -= 1
    for r in (range(n - 1, -1, -1) if up else range(n)):
        order += [(r, k) for k in (col, col - 1) if not F[r, k]]
    up = not up; col -= 2
MF = [lambda i, j: (i+j) % 2, lambda i, j: i % 2, lambda i, j: j % 3, lambda i, j: (i+j) % 3,
      lambda i, j: (i//2 + j//3) % 2, lambda i, j: i*j % 2 + i*j % 3,
      lambda i, j: (i*j % 2 + i*j % 3) % 2, lambda i, j: ((i+j) % 2 + i*j % 3) % 2]
pos = [[None] * (NC * 8) for _ in range(BLK)]
for i in range(BLK * NC * 8):
    c, b = divmod(i, 8); pos[c % BLK][(c // BLK) * 8 + b] = order[i]
rs = reedsolo.RSCodec(NE, fcr=0, prim=0x11d); G = []
for i in range(ND * 8):
    d = bytearray(ND); d[i // 8] = 128 >> (i % 8); G.append(np.unpackbits(np.frombuffer(bytes(rs.encode(d)), np.uint8)))
G = np.array(G, np.uint8); best = None; tie = np.random.default_rng(3).random(NC * 8) * .5
for mk in range(8):
    M = np.zeros((n, n), int); cost = 0
    for (r, k) in order: M[r, k] = MF[mk](r, k) == 0          # remainder bits
    for bl in range(BLK):
        fx = FIX if bl == 0 else []; cur = np.zeros(NC * 8, np.uint8)
        for i, v in enumerate(fx):
            if v: cur ^= G[i]
        free = G[len(fx):].copy(); inv = np.array([MF[mk](*p) == 0 for p in pos[bl]], np.uint8)
        tg = np.array([T[p] for p in pos[bl]], np.uint8) ^ inv; w = np.array([W[p] for p in pos[bl]]); u = 0
        for c in np.argsort(-(w + tie)):
            pv = np.nonzero(free[u:, c])[0]
            if not len(pv): continue
            free[[u, u + pv[0]]] = free[[u + pv[0], u]]
            hit = np.nonzero(free[:, c])[0]; free[hit[hit != u]] ^= free[u]
            if cur[c] != tg[c]: cur ^= free[u]
            u += 1
            if u == len(free): break
        cost += w[cur != tg].sum()
        for p, v in zip(pos[bl], cur ^ inv): M[p] = v
    if best is None or cost < best[0]: best = (cost, mk, M)
_, mk, M = best
for bl in range(BLK):                          # spend a little error correction on the ugliest spots
    sc = sorted((sum(W[p] for p in pos[bl][k*8:k*8+8] if M[p] != T[p]), k) for k in range(NC))
    for _, k in sc[len(sc) - art.get("SPEND", NE // 6):]:
        for p in pos[bl][k*8:k*8+8]:
            if W[p] > 2: M[p] = T[p]
M = np.where(F == 1, np.array([list(r) for r in segno.make("X", version=VER, error="L", mask=mk, micro=False, boost_error=False).matrix]).astype(int), M)

# 4. bend the strokes: pulled onto dark centres, pushed off light ones
HW = .215; LIM = HW + .17; rnd = random.Random(art.get("SEED", 5))
fixed = np.zeros((n, n), bool); fixed[:8, :8] = fixed[:8, -8:] = fixed[-8:, :8] = True; fixed[AL-2:AL+3, AL-2:AL+3] = True
def smooth(p, cl, it):
    for _ in range(it):
        q = p.copy(); q[1:-1] = .25*p[:-2] + .5*p[1:-1] + .25*p[2:]
        if cl: q[0] = q[-1] = .25*p[1] + .5*p[0] + .25*p[-2]
        p = q
    return p
paths = []
for k, p in enumerate(S):
    d = dens(p); cl = len(d) > 6 and np.hypot(*(d[0] - d[-1])) < .05; i = np.arange(len(d))
    o = smooth(d, cl, 2) + np.c_[np.sin(i*.55 + k*2), np.cos(i*.47 + k)] * .05; paths.append([o, o.copy(), cl])
L = np.array([(k, r) for r in range(n) for k in range(n) if not M[r, k]], float)
K = np.array([(k, r) for r in range(n) for k in range(n) if M[r, k] and not fixed[r, k] and D[r, k] < .75], float)
own = np.concatenate([[i] * len(p[0]) for i, p in enumerate(paths)]); idx = np.concatenate([np.arange(len(p[0])) for p in paths])
for it in range(120):
    P = np.concatenate([p[0] for p in paths]); f = [np.zeros_like(p[0]) for p in paths]
    dist = np.hypot(K[:, None, 0] - P[None, :, 0], K[:, None, 1] - P[None, :, 1]); j = dist.argmin(1)
    for c, jj, d in zip(K, j, dist.min(1)):
        if .1 < d < .95:
            i, q = own[jj], idx[jj]; v = c - P[jj]
            for o in range(-3, 4):
                if 0 <= q + o < len(f[i]): f[i][q + o] += v * .35 * (1 - abs(o) / 4)
    for i, (p, o, cl) in enumerate(paths):
        h = np.hypot(p[:, None, 0] - L[None, :, 0], p[:, None, 1] - L[None, :, 1])
        for ci in np.nonzero((h < LIM).any(0))[0]:
            s = h[:, ci] < LIM; u = (p[s] - L[ci]) / np.maximum(h[s, ci], .02)[:, None]; a = u.mean(0)
            if np.hypot(*a) < .25: a = u[0]
            f[i][s] += a / max(np.hypot(*a), 1e-6) * ((LIM - h[s, ci]) * .5)[:, None]
        q = p + f[i] + (o - p) * .03; paths[i][0] = smooth(q, cl, 1) * .5 + q * .5
segs = []
for p, _, _ in paths:                          # lift the pen where a light centre is still hit
    ok = (np.hypot(p[:, None, 0] - L[None, :, 0], p[:, None, 1] - L[None, :, 1]) > HW + .09).all(1); run = []
    for q, k in zip(p, ok):
        if k: run.append(q)
        elif run: segs.append(np.array(run)); run = []
    if run: segs.append(np.array(run))

# 5. leftover dark cells become small filler doodles
P = np.concatenate(segs)
todo = {(k, r) for r in range(n) for k in range(n) if M[r, k] and not fixed[r, k] and np.hypot(*(P - (k, r)).T).min() >= .24}
NB = [(1, 0), (0, 1), (1, 1), (1, -1), (-1, 1), (0, -1), (-1, 0), (-1, -1)]; chains = []
near = lambda c: [(c[0]+a, c[1]+b) for a, b in NB if (c[0]+a, c[1]+b) in todo]
while todo:
    c = min(todo, key=lambda c: (len(near(c)) or 9, c)); ch = [c]; todo.discard(c); mx = rnd.choice([1, 2, 2, 3, 3, 4])
    while len(ch) < mx and (o := near(ch[-1])):
        if len(ch) > 1:
            d = (ch[-1][0]-ch[-2][0], ch[-1][1]-ch[-2][1])
            cs = lambda q: ((q[0]-ch[-1][0])*d[0] + (q[1]-ch[-1][1])*d[1]) / math.hypot(*d) / math.hypot(q[0]-ch[-1][0], q[1]-ch[-1][1])
            o.sort(key=cs, reverse=True)
            if cs(o[0]) < .5: break
        ch.append(o[0]); todo.discard(o[0])
    chains.append(ch)
def path(p):
    s = f"M{p[0][0]+.5:.2f} {p[0][1]+.5:.2f}"
    if len(p) == 1: return s + "h.01"
    for a, b in zip(p[1:-1], p[2:]): q = (a + b) / 2; s += f"Q{a[0]+.5:.2f} {a[1]+.5:.2f} {q[0]+.5:.2f} {q[1]+.5:.2f}"
    return s + f"L{p[-1][0]+.5:.2f} {p[-1][1]+.5:.2f}"
ln = [path(s) for s in segs]; fill = []
for ch in chains:
    x, y = ch[0][0] + .5, ch[0][1] + .5; t = rnd.choice(art.get("FILLERS", "hhso.+x~"))
    if len(ch) > 1:
        p = np.array([(a + rnd.uniform(-.09, .09), b + rnd.uniform(-.09, .09)) for a, b in ch])
        ln.append(path(smooth(dens(np.array([p[0] + (p[0]-p[1])*.2, *p, p[-1] + (p[-1]-p[-2])*.2]), .25), False, 2)))
    elif t == "h": fill.append(f'<path fill="{ACCENT}" transform="translate({x} {y}) rotate({rnd.randint(-25, 25)}) scale(.5)" d="M0 .85C-1.3 0-1-.95-.45-.85-.2-.8 0-.55 0-.4 0-.55.2-.8.45-.85 1-.95 1.3 0 0 .85Z"/>')
    elif t == "s": fill.append(f'<path transform="translate({x} {y}) rotate({rnd.randint(0, 70)})" d="M' + "L".join(f"{math.cos(a*math.pi/5)*(.24 if a%2 else .5):.2f} {math.sin(a*math.pi/5)*(.24 if a%2 else .5):.2f}" for a in range(10)) + 'Z"/>')
    elif t == "+": ln.append(f"M{x-.36} {y}h.72M{x} {y-.36}v.72")
    elif t == "x": ln.append(f"M{x-.27} {y-.25}l.54 .5M{x+.25} {y-.27}l-.5 .54")
    elif t == "~": ln.append(f"M{x-.4} {y+.12}q.2-.3.4-.12t.4-.1")
    else: fill.append(f'<circle cx="{x}" cy="{y}" r=".32"/>')

# 6. SVG, PNG and checks
def box(x, y, w, sd):
    o = []
    for i in range(44):
        t = 2*math.pi*i/44; c, s = math.cos(t), math.sin(t); k = 1 + .15*(math.sin(3*t+sd) + .6*math.sin(5*t+2*sd))/w
        o.append(f"{x + math.copysign(abs(c)**.22, c)*w/2*k:.2f} {y + math.copysign(abs(s)**.22, s)*w/2*k:.2f}")
    return "M" + "L".join(o) + "Z"
eyes = "".join(f'<path fill-rule="evenodd" d="{box(x, y, 7, i+1)}{box(x, y, 5, i+4)}"/><path d="{box(x, y, 3, i+7)}"/>' for i, (x, y) in enumerate([(3.5, 3.5), (n-3.5, 3.5), (3.5, n-3.5)]))
eyes += f'<path fill-rule="evenodd" d="{box(AL+.5, AL+.5, 5, 3)}{box(AL+.5, AL+.5, 3, 5)}"/><circle cx="{AL+.5}" cy="{AL+.5}" r=".52"/>'
tint = "".join(f'<path fill="{c}" transform="translate(.35 .3)" d="{path(paths[i][0])}Z"/>' for i, c in art.get("TINTS", {}).items())
B = n + 8; PX = 2058
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 -4 {B} {B}" width="1470" height="1470"><rect x="-4" y="-4" width="{B}" height="{B}" fill="{BG}"/>{tint}'
       f'<g fill="{INK}">{eyes}{"".join(fill)}</g><path d="{"".join(ln)}" fill="none" stroke="{INK}" stroke-width="{2*HW}" stroke-linecap="round" stroke-linejoin="round"/>{art.get("EXTRA_SVG", "")}</svg>')
open(out + ".svg", "w").write(svg); cairosvg.svg2png(bytestring=svg.encode(), write_to=out + ".png", output_width=PX)
I = cv2.imread(out + ".png"); read = lambda z: any(x.text == TEXT for x in zxingcpp.read_barcodes(z))
print("encodes:", TEXT); print("reads at 2058/900/300 px:", [read(cv2.resize(I, (w, w), interpolation=cv2.INTER_AREA)) for w in (PX, 900, 300)])
g = np.random.default_rng(1); ok = 0
for _ in range(100):                           # tilted, blurred, dim, noisy photos
    w = int(g.integers(300, 900)); s = np.float32([[0, 0], [w, 0], [w, w], [0, w]])
    Z = cv2.warpPerspective(cv2.resize(I, (w, w), interpolation=cv2.INTER_AREA), cv2.getPerspectiveTransform(s, np.float32(s + g.uniform(-.08, .08, (4, 2))*w + .15*w)), (int(w*1.3),)*2, borderValue=(120, 110, 100))
    Z = cv2.GaussianBlur(Z, (0, 0), g.uniform(.3, 1.4)); ok += read(np.clip(Z*g.uniform(.4, 1.1) + g.normal(0, 8, Z.shape), 0, 255).astype(np.uint8))
print(f"simulated photos read: {ok}/100")
