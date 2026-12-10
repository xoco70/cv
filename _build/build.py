"""Build index.html (fr) and en/, es/, ca/ from _build/<lang>.src.html: inject the
hero map overlay, footer panorama, language switcher and hreflang links.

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

SITE = "https://julien.cappiello.fr"
LANGS = [  # code, path, label, nav aria-label
    ("fr", "/", "FR", "Langue"),
    ("en", "/en/", "EN", "Language"),
    ("es", "/es/", "ES", "Idioma"),
    ("ca", "/ca/", "CA", "Llengua"),
]

PANO = """<svg class="pano" viewBox="0 0 1600 260" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
    <path class="pano__far" d="M0 260L0 214 80 208 160 212 240 200 320 204 400 192 470 184 530 170 590 160 650 146 700 128 750 116 800 100 840 90 870 76 895 62 915 48 930 40 945 48 962 58 985 66 1010 80 1040 96 1080 110 1130 126 1190 146 1260 166 1340 184 1420 196 1500 204 1600 208V260z"/>
    <path class="pano__snow" d="M862 80 870 76 895 62 915 48 930 40 945 48 962 58 985 66 1002 76 986 79 970 72 956 78 941 67 926 74 910 68 894 80 878 82z"/>
    <path class="pano__mid" d="M0 260L0 236 120 226 240 230 360 218 480 222 600 212 720 220 820 214 940 222 1060 216 1180 224 1300 218 1420 226 1600 222V260z"/>
    <path class="pano__near" d="M0 260v-22c200-10 400 4 600-4s400 8 600 0 300 10 400 4v22z"/>
    <g class="pano__label">
      <line x1="930" y1="32" x2="930" y2="12"/>
      <text x="942" y="20">Canigó 2784</text>
    </g>
  </svg>"""

# Formspree form id (the part after formspree.io/f/). Messages are sent to the
# address configured on the Formspree side: no email address appears in the page.
FORMSPREE_ID = "xgkrdzqx"

FORM_TEXT = {
    "fr": dict(name="Nom", email="Email", message="Message", send="Envoyer", sending="Envoi…",
               ok="Merci, votre message est parti. Je vous réponds vite.",
               err="L'envoi a échoué. Réessayez dans un instant, ou écrivez-moi sur LinkedIn."),
    "en": dict(name="Name", email="Email", message="Message", send="Send", sending="Sending…",
               ok="Thank you, your message is on its way. I will get back to you soon.",
               err="Sending failed. Please try again in a moment, or message me on LinkedIn."),
    "es": dict(name="Nombre", email="Correo electrónico", message="Mensaje", send="Enviar", sending="Enviando…",
               ok="Gracias, tu mensaje se ha enviado. Te respondo pronto.",
               err="No se pudo enviar. Inténtalo de nuevo en un momento o escríbeme por LinkedIn."),
    "ca": dict(name="Nom", email="Correu electrònic", message="Missatge", send="Envia", sending="S'està enviant…",
               ok="Gràcies, el missatge s'ha enviat. Et respondré aviat.",
               err="No s'ha pogut enviar. Torna-ho a provar d'aquí a una estona o escriu-me per LinkedIn."),
}


NO_FORM = {
    "fr": "Le formulaire de contact arrive bientôt. En attendant, écrivez-moi sur LinkedIn.",
    "en": "The contact form is coming soon. In the meantime, message me on LinkedIn.",
    "es": "El formulario de contacto llegará pronto. Mientras tanto, escríbeme por LinkedIn.",
    "ca": "El formulari de contacte arribarà aviat. Mentrestant, escriu-me per LinkedIn.",
}
NO_FORM_BTN = {"fr": "Écrire sur LinkedIn", "en": "Message me on LinkedIn", "es": "Escribir por LinkedIn", "ca": "Escriure per LinkedIn"}


def contact_form(code):
    t = FORM_TEXT[code]
    if not FORMSPREE_ID:  # no form id yet: point to LinkedIn instead of a form that cannot send
        return (f'<p class="contact__wait">{NO_FORM[code]}</p>\n    <p><a class="btn btn--gr" '
                f'href="https://www.linkedin.com/in/julien-cappiello-9ba6661" rel="me">{NO_FORM_BTN[code]}</a></p>')
    return f"""<form class="form" action="https://formspree.io/f/{FORMSPREE_ID}" method="POST"
      data-sending="{t['sending']}" data-ok="{t['ok']}" data-err="{t['err']}">
      <input type="hidden" name="_subject" value="Contact via julien.cappiello.fr ({code})">
      <div class="form__row">
        <label>{t['name']}<input type="text" name="name" autocomplete="name" required maxlength="120"></label>
        <label>{t['email']}<input type="email" name="email" autocomplete="email" required maxlength="200"></label>
      </div>
      <label>{t['message']}<textarea name="message" rows="6" required maxlength="5000"></textarea></label>
      <input class="form__trap" type="text" name="_gotcha" tabindex="-1" autocomplete="off" aria-hidden="true">
      <div class="form__foot">
        <button class="btn btn--gr" type="submit">{t['send']}</button>
        <p class="form__status" role="status" aria-live="polite"></p>
      </div>
    </form>"""


if not FORMSPREE_ID:
    print("NOTE: FORMSPREE_ID is empty: the footer links to LinkedIn instead of showing the form.")

hreflang = "\n".join(f'<link rel="alternate" hreflang="{c}" href="{SITE}{path}">' for c, path, _, _ in LANGS)
hreflang += f'\n<link rel="alternate" hreflang="x-default" href="{SITE}/">'

for code, path, _, aria in LANGS:
    links = "".join(
        f'<a href="{p}" lang="{c}" hreflang="{c}"' + (' aria-current="page"' if c == code else "") + f">{lab}</a>"
        for c, p, lab, _ in LANGS
    )
    langnav = f'<nav class="lang" aria-label="{aria}">{links}</nav>'
    src = open(os.path.join(HERE, f"{code}.src.html")).read()
    out = (src.replace("<!--MAP_OVERLAY-->", overlay).replace("<!--HREFLANG-->", hreflang)
              .replace("<!--LANGNAV-->", langnav).replace("<!--PANO-->", PANO)
              .replace("<!--CONTACT_FORM-->", contact_form(code)))
    assert "julien@cappiello.fr" not in out, f"plain email left in {code}"
    assert "<!--" not in out, f"placeholder left in {code}"
    dest = os.path.join(ROOT, path.strip("/"), "index.html") if path != "/" else os.path.join(ROOT, "index.html")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, "w").write(out)
    print(dest.replace(ROOT + "/", ""), len(out) // 1024, "KB")

alts = "".join(f'<xhtml:link rel="alternate" hreflang="{c}" href="{SITE}{p}"/>' for c, p, _, _ in LANGS)
urls = "".join(f"<url><loc>{SITE}{p}</loc>{alts}</url>" for _, p, _, _ in LANGS)
open(os.path.join(ROOT, "sitemap.xml"), "w").write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
    f'xmlns:xhtml="http://www.w3.org/1999/xhtml">{urls}</urlset>\n')
open(os.path.join(ROOT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
