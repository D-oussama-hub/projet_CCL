
import ccl
from ccl.verification import verifier

IMAGE = [
    [1, 1, 0, 0, 1, 0],
    [1, 0, 0, 1, 1, 0],
    [0, 0, 0, 0, 0, 0],
    [1, 1, 0, 1, 0, 0],
    [0, 1, 0, 1, 1, 0],
]

ALGOS = [("DFS itératif", "ccl_dfs_iteratif"),
         ("DFS récursif", "ccl_dfs_recursif"),
         ("Union-Find", "ccl_union_find")]


def afficher(matrice):
    for ligne in matrice:
        print(" ".join(str(v) for v in ligne))


def lancer(nom, fonction, image, connectivity):
    print("=" * 40)
    print(f"{nom} - {connectivity}-connexité")
    print("=" * 40)
    labels, nb = fonction(image, connectivity)
    print("\nImage originale :")
    afficher(image)
    print("\nImage labellisée :")
    afficher(labels)
    print("\nNombre de composantes :", nb)
    print("Vérification :", "OK" if verifier(image, labels, connectivity) else "ERREUR", "\n")


if __name__ == "__main__":
    for nom, attribut in ALGOS:
        fonction = getattr(ccl, attribut, None)
        if fonction is None:
            print(f"[{nom}] pas encore disponible\n")
            continue
        for c in (4, 8):
            lancer(nom, fonction, IMAGE, c)
