# julien.cappiello.fr

CV en ligne de Julien Cappiello, servi par GitHub Pages (domaine dans `CNAME`).

Site statique, sans framework :

- `_build/index.src.html` : le contenu de la page (à éditer)
- `assets/site.css` : les styles
- `_build/gen_map.py` : génère le relief imaginaire du Canigó (`assets/map/`), à relancer seulement pour changer la carte
- `_build/build.py` : injecte la surcouche de la carte et écrit `index.html`

```sh
python3 _build/gen_map.py   # optionnel (numpy), puis: cwebp -q 80 assets/map/relief.png -o assets/map/relief.webp
python3 _build/build.py
```

Le dossier `_build/` n'est pas publié (Jekyll ignore les dossiers préfixés par `_`).
