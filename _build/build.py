"""Build index.html from index.src.html: inject the hero map overlay.

Run gen_map.py first if the terrain changed. Then: python3 _build/build.py
"""
import json, os

HERE = os.path.dirname(__file__)
ROOT = os.path.join(HERE, "..")
data = json.load(open(os.path.join(ROOT, "assets/map/overlay.json")))
P = data["points"]

# master-contour labels picked by hand from labels.json (z, x, y, angle)
CONTOUR_LABELS = [(2000, 352, 688, -4), (1500, 840, 714, 10), (2250, 582, 560, -31), (1250, 641, 88, -9)]


def grid():
    out = []
    for x in range(100, 1600, 100):
        out.append(f'<line x1="{x}" y1="0" x2="{x}" y2="1000"/>')
    for y in range(100, 1000, 100):
        out.append(f'<line x1="0" y1="{y}" x2="1600" y2="{y}"/>')
    return '<g class="ov-grid">' + "".join(out) + "</g>"


def peak(key, name, alt=None, big=False, dx=10, dy=-6, anchor="start"):
    x, y, _ = P[key]
    s = 9 if big else 6
    tri = f'<path class="ov-peak" d="M{x} {y - s}l{s} {s * 1.6:.1f}h{-2 * s}z"/>'
    lab = f'<text class="ov-name{" ov-name--big" if big else ""}" x="{x + dx}" y="{y + dy}" text-anchor="{anchor}">{name}</text>'
    if alt:
        lab += f'<text class="ov-alt" x="{x + dx}" y="{y + dy + (22 if big else 16)}" text-anchor="{anchor}">{alt}</text>'
    return tri + lab


def refuge(key, name, alt=None, dx=10, dy=4, anchor="start"):
    x, y, _ = P[key]
    sym = f'<path class="ov-refuge" d="M{x - 6} {y + 5}v-6l6-6 6 6v6z"/>'
    lab = f'<text class="ov-place" x="{x + dx}" y="{y + dy}" text-anchor="{anchor}">{name}</text>'
    if alt:
        lab += f'<text class="ov-alt" x="{x + dx}" y="{y + dy + 15}" text-anchor="{anchor}">{alt}</text>'
    return sym + lab


def contour_labels():
    out = []
    for z, x, y, a in CONTOUR_LABELS:
        out.append(f'<text class="ov-cz" transform="translate({x} {y}) rotate({a})" text-anchor="middle" dy="4">{z}</text>')
    return "".join(out)


cx, cy, _ = P["cortalets"]
cz, cyy, _ = P["canigou"]
sentier = f'<path class="ov-path" d="M{cx} {cy}c-10 20-34 18-40 36s-28 12-34 30-20 22-21 52"/>'

overlay = f'''<svg class="map__overlay" viewBox="0 0 1600 1000" preserveAspectRatio="xMidYMid slice">
{grid()}
<g class="ov-streams">{"".join(f'<path d="{d}"/>' for d in data["streams"])}</g>
<ellipse class="ov-lake" cx="{cx + 32}" cy="{cy + 14}" rx="13" ry="7" transform="rotate(-20 {cx + 32} {cy + 14})"/>
{contour_labels()}
{sentier}
<path class="ov-gr-case" d="{data["gr"]}"/>
<path class="ov-gr" d="{data["gr"]}"/>
{peak("canigou", "Pic du Canigou", "2784", big=True, dx=14, dy=-4)}
{peak("joffre", "Pic Joffre", dx=-10, dy=10, anchor="end")}
{peak("barbet", "Pic Barbet", dx=10, dy=12)}
{peak("guillem", "Pla Guillem", dx=10, dy=-6)}
{refuge("cortalets", "Refuge des Cortalets", "2150")}
{refuge("mariailles", "Refuge de Mariailles", "1718")}
{refuge("batere", "Batère", dx=-12, anchor="end")}
<text class="ov-gr-label" x="1480" y="660">GR 10</text>
<text class="ov-region" x="560" y="250">M A S S I F &#160; D U &#160; C A N I G Ó</text>
<g class="ov-north" transform="translate(1540 70)"><path d="M0-26l9 30-9-7-9 7z"/><text y="22" text-anchor="middle">N</text></g>
<g class="ov-scale" transform="translate(1360 960)"><path d="M0 0h100M0-5v10M50-3v6M100-5v10"/><text x="0" y="-10">0</text><text x="100" y="-10" text-anchor="middle">1 km</text></g>
<g class="ov-coords">
<text x="8" y="18">42°33′N</text><text x="8" y="992">42°28′N</text>
<text x="1592" y="18" text-anchor="end">2°31′E</text><text x="96" y="18">2°19′E</text>
</g>
</svg>'''

src = open(os.path.join(HERE, "index.src.html")).read()
out = src.replace("<!--MAP_OVERLAY-->", overlay)
open(os.path.join(ROOT, "index.html"), "w").write(out)
print("index.html", len(out) // 1024, "KB")
