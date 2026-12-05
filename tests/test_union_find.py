#Vérifie que les opérations Union-Find fonctionnent correctement.
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ccl.ccl_union_find import ccl_union_find
from ccl.union_find import UnionFind, NaiveUnionFind

def reference_dfs(image, connectivity):
    """Reference independante : DFS iteratif, memes numeros de labels
    (ordre de premiere apparition en balayage ligne par ligne)."""
    H, W = len(image), len(image[0])
    L = [[0] * W for _ in range(H)]
    nb = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if connectivity == 8:
        nb += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    n = 0
    for i in range(H):
        for j in range(W):
            if image[i][j] and not L[i][j]:
                n += 1
                L[i][j] = n
                stack = [(i, j)]
                while stack:
                    a, b = stack.pop()
                    for da, db in nb:
                        x, y = a + da, b + db
                        if 0 <= x < H and 0 <= y < W and image[x][y] and not L[x][y]:
                            L[x][y] = n
                            stack.append((x, y))
    return L, n

PDF_IMAGE = [
    [1, 1, 0, 0, 1, 0],
    [1, 0, 0, 1, 1, 0],
    [0, 0, 0, 0, 0, 0],
    [1, 1, 0, 1, 0, 0],
    [0, 1, 0, 1, 1, 0]
]

PDF_EXPECTED = [
    [1, 1, 0, 0, 2, 0],
    [1, 0, 0, 2, 2, 0],
    [0, 0, 0, 0, 0, 0],
    [3, 3, 0, 4, 0, 0],
    [0, 3, 0, 4, 4, 0]
]


def comb(n):
    """Peigne : dents verticales reliees par la derniere ligne."""
    image = [[1 if j % 2 == 0 else 0 for j in range(n)] for _ in range(n)]
    image[n - 1] = [1] * n
    return image


class TestUnionFindCCL(unittest.TestCase):

    # --- Exemple du PDF (4 et 8 connectivites) ---
    def test_pdf_example_4(self):
        labels, count = ccl_union_find(PDF_IMAGE, 4)
        self.assertEqual(labels, PDF_EXPECTED)
        self.assertEqual(count, 4)

    def test_pdf_example_8(self):
        labels, count = ccl_union_find(PDF_IMAGE, 8)
        self.assertEqual(labels, PDF_EXPECTED)
        self.assertEqual(count, 4)

    # --- Difference 4 / 8 ---
    def test_connectivity_difference(self):
        image = [[1, 0], [0, 1]]
        self.assertEqual(ccl_union_find(image, 4)[1], 2)
        self.assertEqual(ccl_union_find(image, 8)[1], 1)

    # --- Cas simples ---
    def test_empty_image(self):
        image = [[0, 0], [0, 0]]
        labels, count = ccl_union_find(image, 4)
        self.assertEqual(count, 0)
        self.assertEqual(labels, image)

    def test_full_image(self):
        labels, count = ccl_union_find([[1, 1], [1, 1]], 4)
        self.assertEqual(labels, [[1, 1], [1, 1]])
        self.assertEqual(count, 1)

    def test_single_pixel(self):
        image = [[0, 0, 0], [0, 1, 0], [0, 0, 0]]
        labels, count = ccl_union_find(image, 8)
        self.assertEqual(count, 1)
        self.assertEqual(labels[1][1], 1)

    def test_isolated_pixels(self):
        image = [[1, 0, 1], [0, 0, 0], [1, 0, 1]]
        self.assertEqual(ccl_union_find(image, 4)[1], 4)

    # --- Formes qui forcent des fusions ---
    def test_u_shape_merge(self):
        # Les deux branches du U recoivent des labels differents
        # et ne sont fusionnees qu'a la derniere ligne.
        image = [
            [1, 0, 1],
            [1, 0, 1],
            [1, 1, 1]
        ]
        labels, count = ccl_union_find(image, 4)
        self.assertEqual(count, 1)
        self.assertEqual(labels, [[1, 0, 1], [1, 0, 1], [1, 1, 1]])

    def test_comb(self):
        for n in (5, 16, 33):
            for c in (4, 8):
                self.assertEqual(ccl_union_find(comb(n), c)[1], 1)

    # --- Verification croisee avec le DFS sur images aleatoires ---
    def test_random_against_dfs(self):
        rng = random.Random(42)
        for _ in range(500):
            H, W = rng.randint(1, 12), rng.randint(1, 12)
            p = rng.choice([0.2, 0.4, 0.5, 0.6, 0.8])
            image = [[int(rng.random() < p) for _ in range(W)] for _ in range(H)]
            for c in (4, 8):
                self.assertEqual(ccl_union_find(image, c), reference_dfs(image, c))

    # --- Le DSU naif donne le meme resultat ---
    def test_naive_dsu_same_result(self):
        rng = random.Random(7)
        for _ in range(200):
            H, W = rng.randint(1, 12), rng.randint(1, 12)
            image = [[int(rng.random() < 0.5) for _ in range(W)] for _ in range(H)]
            for c in (4, 8):
                self.assertEqual(
                    ccl_union_find(image, c, uf_class=NaiveUnionFind),
                    ccl_union_find(image, c, uf_class=UnionFind))

    # --- Option validate=False ---
    def test_validate_false_same_result(self):
        self.assertEqual(ccl_union_find(PDF_IMAGE, 8, validate=False),
                         ccl_union_find(PDF_IMAGE, 8, validate=True))

    # --- Erreurs ---
    def test_invalid_connectivity(self):
        with self.assertRaises(ValueError):
            ccl_union_find([[1, 0]], 6)

    def test_invalid_connectivity_empty_image(self):
        # La connectivite est verifiee meme pour une image vide.
        with self.assertRaises(ValueError):
            ccl_union_find([], 6)

    def test_empty_list_image(self):
        self.assertEqual(ccl_union_find([], 4), ([], 0))

    def test_invalid_image_not_rectangular(self):
        with self.assertRaises(ValueError):
            ccl_union_find([[1, 0], [1]], 4)

    def test_invalid_image_values(self):
        with self.assertRaises(ValueError):
            ccl_union_find([[1, 2]], 4)


class TestDSU(unittest.TestCase):

    def test_both_implementations(self):
        for cls in (NaiveUnionFind, UnionFind):
            uf = cls()
            a, b, c, d = (uf.make_set() for _ in range(4))
            self.assertNotEqual(uf.find(a), uf.find(b))
            uf.union(a, b)
            uf.union(c, d)
            self.assertEqual(uf.find(a), uf.find(b))
            self.assertNotEqual(uf.find(a), uf.find(c))
            uf.union(b, c)
            self.assertEqual(uf.find(a), uf.find(d))

    def test_optimized_long_chain_no_recursion_error(self):
        uf = UnionFind()
        n = 5000
        for _ in range(n):
            uf.make_set()
        for i in range(1, n):
            uf.union(i + 1, i)
        self.assertEqual(len({uf.find(i) for i in range(1, n + 1)}), 1)


if __name__ == "__main__":
    unittest.main()
