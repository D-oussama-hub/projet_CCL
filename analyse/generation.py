
import numpy as np


# --- Densité -----------------------------------------------------------------
def image_aleatoire(H, W, densite=0.5, seed=0):
    """Chaque pixel vaut 1 avec la probabilité `densite`."""
    rng = np.random.default_rng(seed)
    return (rng.random((H, W)) < densite).astype(np.uint8)


# --- Formes irrégulières ------------------------------------------------------
def _flou_boite(A, r):
    """Moyenne sur une fenêtre (2r+1)x(2r+1) (image intégrale)."""
    H, W = A.shape
    P = np.pad(A.astype(np.float64), r, mode="edge")
    S = np.zeros((P.shape[0] + 1, P.shape[1] + 1))
    S[1:, 1:] = P.cumsum(0).cumsum(1)
    k = 2 * r + 1
    tot = S[k:k + H, k:k + W] - S[:H, k:k + W] - S[k:k + H, :W] + S[:H, :W]
    return tot / (k * k)


def image_blobs(H, W, taille=8, densite=0.5, seed=0):
    """Taches irrégulières : bruit lissé (rayon `taille`) puis seuillé."""
    rng = np.random.default_rng(seed)
    lisse = _flou_boite(rng.random((H, W)), taille)
    return (lisse >= np.quantile(lisse, 1 - densite)).astype(np.uint8)


# --- Nombre de composantes connu ---------------------------------------------
def image_composantes(H, W, k, forme="disque", seed=0):
    """Exactement k composantes (4 et 8-connexité), une forme par cellule
    d'une grille. forme : 'disque', 'rectangle' ou 'mixte'."""
    rng = np.random.default_rng(seed)
    n = int(np.ceil(np.sqrt(k)))
    ch, cw = H // n, W // n
    if min(ch, cw) < 5:
        raise ValueError(f"k={k} trop grand pour une image {H}x{W}")
    I = np.zeros((H, W), dtype=np.uint8)
    for c in rng.permutation(n * n)[:k]:
        ci, cj = divmod(int(c), n)
        i0, j0 = ci * ch, cj * cw
        f = forme if forme != "mixte" else rng.choice(["disque", "rectangle"])
        if f == "disque":
            rmax = (min(ch, cw) - 3) // 2
            r = int(rng.integers(max(1, rmax // 2), rmax + 1))
            ii, jj = np.ogrid[i0:i0 + ch, j0:j0 + cw]
            masque = (ii - (i0 + ch // 2)) ** 2 + (jj - (j0 + cw // 2)) ** 2 <= r * r
            I[i0:i0 + ch, j0:j0 + cw][masque] = 1
        else:
            h = int(rng.integers(1, ch - 1))
            w = int(rng.integers(1, cw - 1))
            I[i0:i0 + h, j0:j0 + w] = 1
    return I


# --- Pixels isolés, grande région, motif complexe ------------------------------
def image_pixels_isoles(H, W):
    """Pixels isolés en 4 et 8-connexité (positions paires)."""
    I = np.zeros((H, W), dtype=np.uint8)
    I[::2, ::2] = 1
    return I


def image_region_pleine(H, W):
    """Une seule grande région couvrant toute l'image."""
    return np.ones((H, W), dtype=np.uint8)


def image_complexe(H, W, seed=0):
    """Taches + bruit poivre-et-sel (segmentation bruitée)."""
    rng = np.random.default_rng(seed)
    I = image_blobs(H, W, taille=max(3, min(H, W) // 40), densite=0.35, seed=seed)
    bruit = rng.random((H, W))
    I[bruit < 0.01] = 1
    I[bruit > 0.995] = 0
    return I


# --- Jeux de test pour le benchmark -------------------------------------------
TAILLES = [32, 64, 128, 256, 512, 1024, 2048]      # petite / moyenne / grande
DENSITES = [0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
NB_COMPOSANTES = [1, 10, 100, 1000, 5000]


def jeu_resolutions(densite=0.4, seed=0):
    return {n: image_blobs(n, n, max(2, n // 40), densite, seed) for n in TAILLES}


def jeu_densites(N=512, seed=0):
    return {d: image_aleatoire(N, N, d, seed) for d in DENSITES}


def jeu_nb_composantes(N=1024, forme="disque", seed=0):
    return {k: image_composantes(N, N, k, forme, seed) for k in NB_COMPOSANTES}


def jeu_cas_particuliers(N=512, seed=0):
    return {"pixels_isoles": image_pixels_isoles(N, N),
            "region_pleine": image_region_pleine(N, N),
            "complexe": image_complexe(N, N, seed)}