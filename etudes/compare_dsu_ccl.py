import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ccl.ccl_union_find import ccl_union_find
from ccl.union_find import NaiveUnionFind, UnionFind
from analyse.generation import image_blobs, image_aleatoire, image_complexe

REPS = 5


def peigne(n):
  
    image = [[1 if j % 2 == 0 else 0 for j in range(n)] for _ in range(n)]
    image[n - 1] = [1] * n
    return image


def temps_min(image, uf_class=UnionFind, validate=False, connexite=4):
    mesures = []
    for _ in range(REPS):
        t0 = time.perf_counter()
        ccl_union_find(image, connexite, uf_class=uf_class, validate=validate)
        mesures.append(time.perf_counter() - t0)
    return min(mesures)


if __name__ == "__main__":
    images = {
        "blobs_512": image_blobs(512, 512, taille=13, densite=0.4).tolist(),
        "bruit_512_d0.5": image_aleatoire(512, 512, 0.5).tolist(),
        "complexe_512": image_complexe(512, 512).tolist(),
        "pleine_512": [[1] * 512 for _ in range(512)],
        "peigne_512": peigne(512),
    }

    print("DSU naif contre DSU optimise (4-connexite, validate=False)")
    print(f"{'image':<18}{'naif (ms)':>11}{'optimise (ms)':>15}{'ratio':>8}")
    for nom, img in images.items():
        t_naif = temps_min(img, NaiveUnionFind)
        t_opt = temps_min(img, UnionFind)
        print(f"{nom:<18}{t_naif * 1000:>11.1f}{t_opt * 1000:>15.1f}{t_naif / t_opt:>8.2f}")

    print("\nEffet de validate (DSU optimise, 4-connexite)")
    print(f"{'image':<18}{'True (ms)':>11}{'False (ms)':>12}{'surcout':>9}")
    for nom, img in images.items():
        t_true = temps_min(img, validate=True)
        t_false = temps_min(img, validate=False)
        print(f"{nom:<18}{t_true * 1000:>11.1f}{t_false * 1000:>12.1f}"
              f"{(t_true / t_false - 1) * 100:>8.0f}%")