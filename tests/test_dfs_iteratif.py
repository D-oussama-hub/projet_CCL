import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from ccl.dfs_iteratif import ccl_dfs_iteratif


PDF_IMAGE = [
    [1, 1, 0, 0, 1, 0],
    [1, 0, 0, 1, 1, 0],
    [0, 0, 0, 0, 0, 0],
    [1, 1, 0, 1, 0, 0],
    [0, 1, 0, 1, 1, 0],
]
PDF_EXPECTED = [
    [1, 1, 0, 0, 2, 0],
    [1, 0, 0, 2, 2, 0],
    [0, 0, 0, 0, 0, 0],
    [3, 3, 0, 4, 0, 0],
    [0, 3, 0, 4, 4, 0],
]


#cas nominal 

@pytest.mark.parametrize("c", [4, 8])
def test_pdf_example(c):
    labels, count = ccl_dfs_iteratif(PDF_IMAGE, c)
    assert count == 4
    assert labels == PDF_EXPECTED


#difference 4 / 8

def test_connectivity_difference():
    image = [[1, 0], [0, 1]]
    assert ccl_dfs_iteratif(image, 4)[1] == 2
    assert ccl_dfs_iteratif(image, 8)[1] == 1


#cas limites

@pytest.mark.parametrize("c", [4, 8])
def test_empty_image(c):
    labels, count = ccl_dfs_iteratif([[0, 0, 0], [0, 0, 0]], c)
    assert count == 0
    assert labels == [[0, 0, 0], [0, 0, 0]]


@pytest.mark.parametrize("c", [4, 8])
def test_full_image(c):
    labels, count = ccl_dfs_iteratif([[1] * 4 for _ in range(3)], c)
    assert count == 1
    assert all(v == 1 for row in labels for v in row)


@pytest.mark.parametrize("c", [4, 8])
def test_single_pixel(c):
    assert ccl_dfs_iteratif([[1]], c) == ([[1]], 1)
    assert ccl_dfs_iteratif([[0]], c) == ([[0]], 0)


@pytest.mark.parametrize("c", [4, 8])
def test_single_row(c):
    assert ccl_dfs_iteratif([[1, 0, 1, 1]], c) == ([[1, 0, 2, 2]], 2)


@pytest.mark.parametrize("c", [4, 8])
def test_single_column(c):
    assert ccl_dfs_iteratif([[1], [0], [1], [1]], c) == ([[1], [0], [2], [2]], 2)


# damier

def test_checkerboard():
    image = [[(i + j) % 2 for j in range(6)] for i in range(6)]
    assert ccl_dfs_iteratif(image, 4)[1] == 18   # tous isolés en 4-conn
    assert ccl_dfs_iteratif(image, 8)[1] == 1    # tous reliés en diagonale


#pire cas de profondeur (pile explicite)

def test_snake_one_component():
    """Serpent : une seule composante qui parcourt toute l'image.
    La version itérative ne doit pas dépasser la limite de récursion."""
    height, width = 21, 21
    image = [[1] * width if i % 2 == 0 else [0] * width
             for i in range(height)]
    for i in range(1, height, 2):
        image[i][width - 1 if (i // 2) % 2 == 0 else 0] = 1
    labels, count = ccl_dfs_iteratif(image, 4)
    assert count == 1


def test_large_full_image():
    """100x100 plein : ~10 000 pixels empilés, la pile explicite tient."""
    image = [[1] * 100 for _ in range(100)]
    labels, count = ccl_dfs_iteratif(image, 4)
    assert count == 1
    assert all(v == 1 for row in labels for v in row)


#erreurs
def test_invalid_connectivity():
    with pytest.raises(ValueError):
        ccl_dfs_iteratif(PDF_IMAGE, 6)


# validation croisee avec le verificateur

def test_verification_if_available():
    try:
        from ccl.verification import verifier
    except ImportError:
        pytest.skip("verification.py not available yet")
    for c in (4, 8):
        labels, _ = ccl_dfs_iteratif(PDF_IMAGE, c)
        assert verifier(PDF_IMAGE, labels, c)


#validation croisee avec les 2 autres algos sur images aleatoires

def test_random_against_dfs_recursif_and_union_find():
    """Le DFS itératif doit donner exactement le même résultat que le
    DFS récursif et que Union-Find (mêmes labels, même nombre)."""
    import random
    from ccl.dfs_recursif import ccl_dfs_recursif
    from ccl.ccl_union_find import ccl_union_find

    rng = random.Random(2024)
    for _ in range(100):
        H, W = rng.randint(1, 10), rng.randint(1, 10)
        p = rng.choice([0.2, 0.4, 0.5, 0.6, 0.8])
        image = [[int(rng.random() < p) for _ in range(W)]
                 for _ in range(H)]
        for c in (4, 8):
            ref = ccl_dfs_iteratif(image, c)
            assert ccl_dfs_recursif(image, c) == ref
            assert ccl_union_find(image, c) == ref

def test_empty_list():
    assert ccl_dfs_iteratif([], 4) == ([], 0)
    assert ccl_dfs_iteratif([], 8) == ([], 0)

if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))