# Maurice — Markets Terminal

Terminal de marchés personnel, style terminal pro : FX G10 et Asie, actions Asie-Pacifique / US / Europe, courbe des taux US, matières premières, crypto et news. Mis à jour automatiquement, hébergé gratuitement sur GitHub Pages.

## Comment ça marche

```
GitHub Actions (toutes les 15 min)
   └─ scripts/update_data.py
        ├─ Prix .... Yahoo Finance (yfinance), différés
        └─ News .... flux RSS (CNBC, BBC, Le Monde)
   └─ écrit data.json et le commit dans le repo

GitHub Pages
   └─ index.html lit data.json et affiche tout
```

## Fichiers

| Fichier | Rôle |
|---|---|
| `index.html` | Le site (HTML + CSS + JavaScript, une seule page) |
| `scripts/update_data.py` | Récupère les données et écrit `data.json` |
| `.github/workflows/update.yml` | Le robot qui lance le script toutes les 15 min |
| `requirements.txt` | Les librairies Python nécessaires |

## Ajouter un instrument

Ajoute une ligne dans `UNIVERSE` dans `scripts/update_data.py` :

```python
"USDTHB": ("THB=X", "Dollar / Baht", "FX Asie", 3),
```

## Raccourcis

`M` Markets · `W` Watchlist · `T` Rates · `N` News · `/` chercher un ticker · `?` aide

## Limites

Données Yahoo Finance différées, non officielles. Projet personnel, pas un conseil en investissement.
