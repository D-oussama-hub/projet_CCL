import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import random
import pytest

from ccl.verification import verifier
from ccl.dfs_iteratif import ccl_dfs_iteratif
from ccl.dfs_recursif import ccl_dfs_recursif
from ccl.ccl_union_find import ccl_union_find

PDF_IMAGE = [
    [1, 1, 0, 0, 1, 0],
    [1, 0, 0, 1, 1, 0],
    [0, 0, 0, 0, 0, 0],
    [1, 1, 0, 1, 0, 0],
    [0, 1, 0, 1, 1, 0],
]

PDF_LABELS = [
    [1, 1, 0, 0, 2, 0],
    [1, 0, 0, 2, 2, 0],
    [0, 0, 0, 0, 0, 0],
    [3, 3, 0, 4, 0, 0],
    [0, 3, 0, 4, 4, 0],
]


# ---------- critères de base ----------

def test_pdf_example_valid():
    assert verifier(PDF_IMAGE, PDF_LABELS, 4)
    assert verifier(PDF_IMAGE, PDF_LABELS, 8)


def test_critere1_foreground_must_have_label():
    bad = [row[:] for row in PDF_LABELS]
    bad[0][0] = 0                       # pixel 1 sans label
    assert not verifier(PDF_IMAGE, bad, 4)


def test_critere2_background_must_be_zero():
    bad = [row[:] for row in PDF_LABELS]
    bad[2][0] = 5                       # pixel 0 étiqueté
    assert not verifier(PDF_IMAGE, bad, 4)


def test_critere3_connected_same_label():
    bad = [row[:] for row in PDF_LABELS]
    bad[0][1] = 3                       # casse la connexité du 1er bloc
    assert not verifier(PDF_IMAGE, bad, 4)


def test_critere4_same_label_connected():
    # Deux composantes distinctes reçoivent le MÊME label
    bad = [row[:] for row in PDF_LABELS]
    for i in range(len(bad)):
        for j in range(len(bad[0])):
            if bad[i][j] == 4:
                bad[i][j] = 3
    assert not verifier(PDF_IMAGE, bad, 4)


# ---------- validation croisée avec les 3 algorithmes ----------

def _trois_algos(image, c):
    yield ccl_dfs_iteratif(image, c)
    yield ccl_dfs_recursif(image, c)
    yield ccl_union_find(image, c)


@pytest.mark.parametrize("c", [4, 8])
def test_all_algorithms_pass_verifier(c):
    labels, _ = ccl_dfs_iteratif(PDF_IMAGE, c)
    assert verifier(PDF_IMAGE, labels, c)


def test_random_images_against_verifier():
    rng = random.Random(123)
    for _ in range(300):
        H, W = rng.randint(1, 10), rng.randint(1, 10)
        p = rng.choice([0.2, 0.4, 0.5, 0.6, 0.8])
        image = [[int(rng.random() < p) for _ in range(W)] for _ in range(H)]
        for c in (4, 8):
            for labels, _ in _trois_algos(image, c):
                assert verifier(image, labels, c)


# ---------- robustesse / erreurs ----------

def test_invalid_connectivity():
    with pytest.raises(ValueError):
        verifier(PDF_IMAGE, PDF_LABELS, 6)


def test_wrong_shape():
    assert not verifier(PDF_IMAGE, PDF_LABELS[:-1], 4)       # trop peu de lignes
    assert not verifier(PDF_IMAGE, [r[:-1] for r in PDF_LABELS], 4)


def test_empty_image():
    assert verifier([], [], 4)
    assert verifier([], [], 8)


def test_all_background():
    image = [[0, 0], [0, 0]]
    labels = [[0, 0], [0, 0]]
    assert verifier(image, labels, 4)


def test_single_pixel():
    assert verifier([[1]], [[1]], 4)
    assert verifier([[0]], [[0]], 4)


def test_different_label_numbering_still_valid():
    """Peu importe la numérotation : 5, 7, 9 reste valide."""
    relabel = {1: 5, 2: 7, 3: 9, 4: 11}
    L = [[relabel[v] if v else 0 for v in row] for row in PDF_LABELS]
    assert verifier(PDF_IMAGE, L, 4)


def test_4_vs_8_difference():
    image = [[1, 0], [0, 1]]
    # En 4-conn : 2 composantes
    L4 = [[1, 0], [0, 2]]
    assert verifier(image, L4, 4)
    assert not verifier(image, L4, 8)      # 8-conn : 1 seule composante
    L8 = [[1, 0], [0, 1]]
    assert verifier(image, L8, 8)
    assert not verifier(image, L8, 4)      # 4-conn : 2 labels pour 2 composantes
