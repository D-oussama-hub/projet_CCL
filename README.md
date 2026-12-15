# Projet CCL : Étiquetage en composantes connexes d'images binaires

USTHB, Faculté d'Informatique, M1 MIV, Algorithmique et Complexité (2026/2027)

## Groupe
HAMZAOUI Serine, MOHAMMEDI Ihssene, BOUHENNACHE Bouchra Aya,
LEKHEL Safa, MERABET Kenza, DEBOUB Oussama

## Contenu
- `ccl/` : DFS itératif, DFS récursif, Union-Find, vérificateur
- `analyse/` : génération des images de test et benchmark (temps, mémoire)
- `tests/` : tests de correction
- `etudes/` : études annexes (DSU naïf vs optimisé, profondeur de récursion)
- `resultats/` : CSV et graphes générés par le benchmark

## Installation
    pip install -r requirements.txt

## Utilisation (toujours depuis la racine du projet)
    python main.py                          # démonstration sur l'exemple du sujet
    python -m pytest tests -v               # tous les tests (69)
    python -m analyse.benchmark --rapide    # benchmark rapide (petites tailles)
    python -m analyse.benchmark             # benchmark complet
    python etudes/compare_dsu.py            # étude DSU naïf vs optimisé
    python etudes/compare_dsu_ccl.py        # DSU naïf vs optimisé sur vraies images
    python etudes/profondeur_recursif.py    # profondeur de récursion du DFS récursif

## Exemple
    from ccl import ccl_union_find, verifier
    labels, nb = ccl_union_find(image, 4)   # connexité 4 ou 8
    verifier(image, labels, 4)              # True si correct

## Environnement de test
- RAM : 6,9 Go
- OS : Windows 
- Python : 3.12.1
- NumPy : 2.5.4
- Matplotlib : 3.11.2
