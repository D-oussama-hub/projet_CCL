import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from ccl.dfs_recursif import (ccl_dfs_recursif, ccl_dfs_recursif_stats,
                              ccl_dfs_recursif_naive)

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


@pytest.mark.parametrize("c", [4, 8])
def test_pdf_example(c):
    labels, count = ccl_dfs_recursif(PDF_IMAGE, c)
    assert count == 4
    assert labels == PDF_EXPECTED


def test_connectivity_difference():
    image = [[1, 0], [0, 1]]
    assert ccl_dfs_recursif(image, 4)[1] == 2
    assert ccl_dfs_recursif(image, 8)[1] == 1


@pytest.mark.parametrize("c", [4, 8])
def test_empty_image(c):
    labels, count = ccl_dfs_recursif([[0, 0, 0], [0, 0, 0]], c)
    assert count == 0
    assert labels == [[0, 0, 0], [0, 0, 0]]


@pytest.mark.parametrize("c", [4, 8])
def test_full_image(c):
    labels, count = ccl_dfs_recursif([[1] * 4 for _ in range(3)], c)
    assert count == 1
    assert all(v == 1 for row in labels for v in row)


@pytest.mark.parametrize("c", [4, 8])
def test_edge_cases(c):
    assert ccl_dfs_recursif([[1]], c) == ([[1]], 1)
    assert ccl_dfs_recursif([[0]], c) == ([[0]], 0)
    # single row
    assert ccl_dfs_recursif([[1, 0, 1, 1]], c) == ([[1, 0, 2, 2]], 2)
    # single column
    assert ccl_dfs_recursif([[1], [0], [1], [1]], c) == ([[1], [0], [2], [2]], 2)


def test_checkerboard():
    image = [[(i + j) % 2 for j in range(6)] for i in range(6)]
    assert ccl_dfs_recursif(image, 4)[1] == 18   # all isolated with 4-connectivity
    assert ccl_dfs_recursif(image, 8)[1] == 1    # all linked through diagonals


def test_invalid_connectivity():
    with pytest.raises(ValueError):
        ccl_dfs_recursif(PDF_IMAGE, 6)


def test_large_full_image_works():
    """100x100 full image: depth ~10000, works thanks to the stack workaround."""
    image = [[1] * 100 for _ in range(100)]
    labels, count = ccl_dfs_recursif(image, 4)
    assert count == 1


def test_worst_case_depth_snake():
    """Snake shape: a single path, so depth = number of pixels in the component."""
    height, width = 21, 21
    image = [[1] * width if i % 2 == 0 else [0] * width for i in range(height)]
    for i in range(1, height, 2):                # link the rows into a snake
        image[i][width - 1 if (i // 2) % 2 == 0 else 0] = 1
    labels, count, depth = ccl_dfs_recursif_stats(image, 4)
    assert count == 1
    assert depth == sum(map(sum, image))


def test_recursion_error_without_workaround():
    """Without the workaround, a 60x60 full image exceeds the default limit."""
    image = [[1] * 60 for _ in range(60)]
    with pytest.raises(RecursionError):
        ccl_dfs_recursif_naive(image, 4)


def test_verification_if_available():
    try:
        from ccl.verification import verifier
    except ImportError:
        pytest.skip("verification.py not available yet")
    for c in (4, 8):
        labels, _ = ccl_dfs_recursif(PDF_IMAGE, c)
        assert verifier(PDF_IMAGE, labels, c)


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
