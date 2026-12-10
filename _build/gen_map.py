"""Generate the hero topographic map (stylised Massif du Canigou).

Outputs (in ../assets/map/):
  relief.png     - paper + forest tint + hillshade, 1600x1000
  contours.svg   - 50 m contours (thin) and 250 m master contours (thick)
  labels.json    - positions/angles for a few master-contour altitude labels

Coordinates use a 1600x1000 viewBox, north up. Pure numpy, no other deps.
"""
import json, math, struct, zlib, os
import numpy as np
import sys; sys.setrecursionlimit(20000)

W, H = 1600, 1000
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "map")
os.makedirs(OUT, exist_ok=True)

rng = np.random.default_rng(2784)

# ---------- terrain ----------
# (ax, ay, ha) -> (bx, by, hb), width
RIDGES = [
    ((1120, 380, 2784), (1210, 255, 2160), 120),   # summit -> Cortalets shoulder (N/NE)
    ((1210, 255, 2160), (1330, 120, 1500), 150),   # Cortalets -> Ras dels Cortalets
    ((1120, 380, 2784), (1040, 455, 2370), 95),    # summit -> Pic Joffre / Barbet (SW)
    ((1040, 455, 2370), (720, 520, 2330), 120),    # crest west
    ((720, 520, 2330), (330, 560, 2280), 140),     # -> Pla Guillem
    ((330, 560, 2280), (60, 470, 2050), 170),
    ((1120, 380, 2784), (1330, 560, 2200), 110),   # summit -> SE ridge
    ((1330, 560, 2200), (1560, 720, 1650), 160),   # -> Batère
    ((720, 520, 2330), (640, 260, 1750), 120),     # spur north (Mariailles side)
    ((560, 545, 2280), (500, 840, 1700), 140),     # spur south
    ((1000, 470, 2350), (960, 830, 1650), 130),    # spur south (Valmanya)
    ((1330, 560, 2200), (1300, 900, 1500), 150),   # spur south
    ((330, 560, 2280), (240, 250, 1650), 150),     # spur north west
]
BASE = 600.0


LAT = 512


def value_noise(X, Y, cell, seed):
    """Value noise sampled at pixel coords (resolution independent)."""
    g = np.random.default_rng(seed).random((LAT, LAT))
    u, v = X / cell, Y / cell
    x0 = np.floor(u).astype(int); y0 = np.floor(v).astype(int)
    fx = u - x0; fy = v - y0
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    x0 %= LAT; y0 %= LAT; x1 = (x0 + 1) % LAT; y1 = (y0 + 1) % LAT
    a, b, c, d = g[y0, x0], g[y0, x1], g[y1, x0], g[y1, x1]
    top = a + (b - a) * fx
    bot = c + (d - c) * fx
    return top + (bot - top) * fy


def fbm(X, Y, cell, seed, octaves=5):
    out = np.zeros_like(X, dtype=float)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        out += amp * value_noise(X, Y, max(1.5, cell), seed + o)
        tot += amp
        amp *= 0.5
        cell /= 2
    return (out / tot) * 2 - 1


def grid(step):
    ny, nx = H // step + 1, W // step + 1
    ys, xs = np.mgrid[0:ny, 0:nx].astype(float)
    return xs * step, ys * step


def height(step):
    xs, ys = grid(step)
    # warp coordinates a little so ridges are not straight
    X = xs + fbm(xs, ys, 220, 10) * 45
    Y = ys + fbm(xs, ys, 220, 20) * 45
    K = 70.0  # smooth-max softness (m)
    base = BASE + 200 * np.exp(-((Y - 520) / 420) ** 2)
    acc = np.exp((base - BASE) / K)
    for (ax, ay, ha), (bx, by, hb), w in RIDGES:
        vx, vy = bx - ax, by - ay
        L2 = vx * vx + vy * vy
        t = np.clip(((X - ax) * vx + (Y - ay) * vy) / L2, 0, 1)
        px, py = ax + t * vx, ay + t * vy
        d = np.hypot(X - px, Y - py)
        hr = ha + (hb - ha) * t
        fall = np.exp(-((d / (w * 2.2)) ** 1.35))
        acc += np.exp(((hr - BASE) * fall) / K)
    d0 = np.hypot(xs - 1120, ys - 380)
    acc += np.exp(np.maximum(0, 2784 - BASE - d0 * 4.6) / K)
    Z = BASE + K * np.log(acc)
    # erosion-ish detail: valleys bite more at mid altitude
    mid = np.clip((Z - BASE) / 2200, 0, 1)
    Z += fbm(xs, ys, 160, 30) * 170 * np.sin(mid * math.pi) + fbm(xs, ys, 40, 40, 3) * 22
    # scree / rock texture high up
    Z += fbm(xs, ys, 22, 80, 3) * 28 * np.clip((Z - 2200) / 400, 0, 1)
    # pin the summit to 2784 m
    zs = Z[int(round(380 / step)), int(round(1120 / step))]
    Z = BASE + (Z - BASE) * (2784 - BASE) / (zs - BASE)
    return Z


# ---------- relief raster ----------
STEP_R = 2
Zr = height(STEP_R)
ny, nx = Zr.shape
gy, gx = np.gradient(Zr, STEP_R)
xs_r, ys_r = grid(STEP_R)
# hillshade, light from NW (IGN convention); y axis points south
ex = 0.22  # 1 px ~ 10 m, slight vertical exaggeration
nxv, nyv, nzv = -gx * ex, -gy * ex, np.ones_like(gx)
nn = np.sqrt(nxv ** 2 + nyv ** 2 + 1)
alt = math.radians(45)
lx, ly, lz = -math.cos(alt) * 0.7071, -math.cos(alt) * 0.7071, math.sin(alt)
shade = (nxv * lx + nyv * ly + nzv * lz) / nn
flat = lz

paper = np.array([252, 252, 249], float)
forest = np.array([206, 226, 184], float)
meadow = np.array([241, 244, 228], float)
rock = np.array([233, 231, 226], float)
shadow = np.array([104, 104, 120], float)

img = np.empty((ny, nx, 3))
img[:] = paper
# treeline around 1900-2050 m, ragged with noise
tl = 1950 + fbm(xs_r, ys_r, 120, 50) * 170
fmask = np.clip((tl - Zr) / 60, 0, 1)
# clearings
clear = np.clip((fbm(xs_r, ys_r, 70, 60) - 0.2) * 4, 0, 1)
fmask *= 1 - 0.85 * clear
img = img * (1 - fmask[..., None]) + forest * fmask[..., None]
mmask = np.clip((Zr - tl) / 80, 0, 1) * np.clip((2450 - Zr) / 120, 0, 1)
img = img * (1 - 0.6 * mmask[..., None]) + meadow * 0.6 * mmask[..., None]
rmask = np.clip((Zr - 2450) / 150, 0, 1)
img = img * (1 - rmask[..., None]) + rock * rmask[..., None]
# shading: darken where shade < 0.72
k = np.clip((flat - shade) * 0.8, 0, 0.32)
img = img * (1 - k[..., None]) + shadow * k[..., None]
# light side lift
lft = np.clip((shade - flat) * 0.8, 0, 0.18)
img = img * (1 - lft[..., None]) + 255 * lft[..., None]
img = np.clip(img[:H // STEP_R, :W // STEP_R], 0, 255).astype(np.uint8)


def write_png(path, arr):
    h, w, _ = arr.shape
    raw = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(raw, 9)))
        f.write(chunk(b"IEND", b""))


write_png(os.path.join(OUT, "relief.png"), img)

# ---------- contours ----------
STEP_C = 4
Zc = height(STEP_C)
cy, cx = Zc.shape


def march(Z, level):
    """Marching squares; returns list of polylines (lists of (x,y))."""
    above = Z >= level
    adj = {}

    def pt(edge):
        kind, i, j = edge
        if kind == "h":   # between (i,j) and (i,j+1)
            a, b = Z[i, j], Z[i, j + 1]
            t = (level - a) / (b - a)
            return ((j + t) * STEP_C, i * STEP_C)
        a, b = Z[i, j], Z[i + 1, j]
        t = (level - a) / (b - a)
        return (j * STEP_C, (i + t) * STEP_C)

    def link(e1, e2):
        adj.setdefault(e1, []).append(e2)
        adj.setdefault(e2, []).append(e1)

    a00 = above[:-1, :-1]; a01 = above[:-1, 1:]; a11 = above[1:, 1:]; a10 = above[1:, :-1]
    case = a00 * 8 + a01 * 4 + a11 * 2 + a10 * 1
    idx = np.argwhere((case != 0) & (case != 15))
    for i, j in idx:
        c = case[i, j]
        top = ("h", i, j); bottom = ("h", i + 1, j)
        left = ("v", i, j); right = ("v", i, j + 1)
        if c in (1, 14): link(left, bottom)
        elif c in (2, 13): link(bottom, right)
        elif c in (3, 12): link(left, right)
        elif c in (4, 11): link(top, right)
        elif c in (6, 9): link(top, bottom)
        elif c in (7, 8): link(left, top)
        elif c in (5, 10):
            centre = (Z[i, j] + Z[i, j + 1] + Z[i + 1, j] + Z[i + 1, j + 1]) / 4 >= level
            if (c == 5) == centre:
                link(left, top); link(bottom, right)
            else:
                link(left, bottom); link(top, right)
    lines, seen = [], set()
    # start from endpoints (degree 1) first, then loops
    order = [e for e, n in adj.items() if len(n) == 1] + list(adj.keys())
    for start in order:
        if start in seen:
            continue
        chain = [start]; seen.add(start)
        prev, cur = None, start
        while True:
            nxt = [n for n in adj[cur] if n != prev and n not in seen]
            if not nxt:
                if len(adj[cur]) == 2 and start in adj[cur] and len(chain) > 2:
                    chain.append(start)
                break
            prev, cur = cur, nxt[0]
            chain.append(cur); seen.add(cur)
        if len(chain) > 3:
            lines.append([pt(e) for e in chain])
    return lines


def rdp(points, eps):
    if len(points) < 3:
        return points
    p = np.array(points)
    a, b = p[0], p[-1]
    ab = b - a
    n = np.hypot(*ab)
    if n == 0:
        d = np.hypot(*(p - a).T)
    else:
        d = np.abs(ab[0] * (p[:, 1] - a[1]) - ab[1] * (p[:, 0] - a[0])) / n
    i = int(np.argmax(d))
    if d[i] > eps:
        return rdp(points[: i + 1], eps)[:-1] + rdp(points[i:], eps)
    return [points[0], points[-1]]


def chaikin(points, closed):
    out = []
    n = len(points)
    rng_ = range(n) if closed else range(n - 1)
    if not closed:
        out.append(points[0])
    for k in rng_:
        p, q = points[k], points[(k + 1) % n]
        out.append((0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]))
        out.append((0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1]))
    if not closed:
        out.append(points[-1])
    return out


def to_d(points):
    pts = [(round(x, 1), round(y, 1)) for x, y in points]
    s = f"M{pts[0][0]:g} {pts[0][1]:g}"
    px, py = pts[0]
    parts = []
    for x, y in pts[1:]:
        dx, dy = round(x - px, 1), round(y - py, 1)
        if dx == 0 and dy == 0:
            continue
        parts.append(f"{dx:g} {dy:g}")
        px, py = x, y
    return s + "l" + " ".join(parts).replace(" -", "-")


minor, master, labels = [], [], []
lo = int(np.ceil(Zc.min() / 50) * 50)
for level in range(lo, int(Zc.max()) + 1, 50):
    is_master = level % 250 == 0
    for line in march(Zc, level):
        closed = line[0] == line[-1]
        simp = rdp(line, 0.9 if is_master else 1.2)
        if len(simp) < 3:
            continue
        smooth = chaikin(simp, closed)
        (master if is_master else minor).append(to_d(smooth))
        if is_master and len(line) > 120:
            m = len(line) // 2
            (x1, y1), (x2, y2) = line[m - 3], line[m + 3]
            ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
            if ang > 90: ang -= 180
            if ang < -90: ang += 180
            labels.append({"z": int(level), "x": round(float(line[m][0]), 1), "y": round(float(line[m][1]), 1), "a": round(float(ang), 1), "len": int(len(line))})

svg = (
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" fill="none" stroke-linejoin="round" stroke-linecap="round">'
    f'<path stroke="#b9875a" stroke-opacity=".55" stroke-width=".7" d="{"".join(minor)}"/>'
    f'<path stroke="#a8713f" stroke-opacity=".8" stroke-width="1.5" d="{"".join(master)}"/>'
    "</svg>"
)
with open(os.path.join(OUT, "contours.svg"), "w") as f:
    f.write(svg)
with open(os.path.join(OUT, "labels.json"), "w") as f:
    json.dump(sorted(labels, key=lambda l: -l["len"]), f, indent=1)

print("zmin", Zc.min(), "zmax", Zc.max(), "minor", len(minor), "master", len(master), "svg KB", len(svg) // 1024)


# ---------- overlay data: trail, streams, named points ----------
def zat(x, y):
    return float(Zc[int(round(y / STEP_C)), int(round(x / STEP_C))])


def local_max(x, y, r=60):
    i0, j0 = int(y / STEP_C), int(x / STEP_C)
    R = int(r / STEP_C)
    sub = Zc[max(0, i0 - R): i0 + R + 1, max(0, j0 - R): j0 + R + 1]
    i, j = np.unravel_index(np.argmax(sub), sub.shape)
    return ((max(0, j0 - R) + j) * STEP_C, (max(0, i0 - R) + i) * STEP_C, float(sub[i, j]))


points = {}
points["canigou"] = (1120, 380, 2784)
points["joffre"] = local_max(1040, 455, 50)
points["barbet"] = local_max(1330, 560, 70)
points["guillem"] = local_max(330, 560, 80)
for name, (x, y) in {"cortalets": (1215, 262), "mariailles": (650, 300), "batere": (1520, 700)}.items():
    points[name] = (x, y, zat(x, y))

# GR: follow the 1750 m contour on the south side
runs = []
for l in march(Zc, 1750):
    cur = []
    for p in l:
        if p[1] > 470:
            cur.append(p)
        else:
            if len(cur) > 3: runs.append(cur)
            cur = []
    if len(cur) > 3: runs.append(cur)
gr = max(runs, key=len) if runs else []
gr_d = to_d(chaikin(rdp(gr, 1.5), False)) if len(gr) > 3 else ""

# streams: steepest descent from points just below the crest, going north
gyc, gxc = np.gradient(Zc, STEP_C)
streams = []
for sx, sy in [(1180, 300), (900, 430), (560, 470), (300, 480), (1400, 520), (760, 600), (1180, 520)]:
    x, y = float(sx), float(sy)
    line = [(x, y)]
    for _ in range(450):
        i, j = int(round(y / STEP_C)), int(round(x / STEP_C))
        if not (1 <= i < cy - 1 and 1 <= j < cx - 1):
            break
        g = np.array([gxc[i, j], gyc[i, j]])
        n = np.hypot(*g)
        if n < 0.03:
            break
        x -= 2 * g[0] / n; y -= 2 * g[1] / n
        line.append((x, y))
    ex, ey = line[-1]
    if len(line) > 40 and (ex < 14 or ey < 14 or ex > W - 14 or ey > H - 14):
        streams.append(to_d(chaikin(rdp(line, 2.5), False)))

with open(os.path.join(OUT, "overlay.json"), "w") as f:
    json.dump({"points": {k: [round(float(v), 1) for v in p] for k, p in points.items()},
               "gr": gr_d, "streams": streams}, f)
print({k: [round(float(v)) for v in p] for k, p in points.items()})
