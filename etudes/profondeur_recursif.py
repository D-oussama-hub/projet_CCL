import random
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ccl.dfs_recursif import ccl_dfs_recursif_stats, ccl_dfs_recursif_naive


def noise(height, width, p=0.5, seed=0):
    rng = random.Random(seed)
    return [[1 if rng.random() < p else 0 for _ in range(width)] for _ in range(height)]


def full(height, width):
    return [[1] * width for _ in range(height)]


def stripes(height, width):
    return [[1 if j % 2 == 0 else 0 for j in range(width)] for _ in range(height)]


def snake(height, width):
    image = [[1] * width if i % 2 == 0 else [0] * width for i in range(height)]
    for i in range(1, height, 2):
        image[i][width - 1 if (i // 2) % 2 == 0 else 0] = 1
    return image


def default_limit(connectivity=4):
    """Smallest full NxN image that raises RecursionError without the workaround."""
    for n in range(2, 200):
        try:
            ccl_dfs_recursif_naive(full(n, n), connectivity)
        except RecursionError:
            return n
    return None


if __name__ == "__main__":
    size = 101  # odd size, needed for the snake shape
    print(f"Max recursion depth ({size}x{size} image, N = {size * size})")
    print(f"{'type':<10}{'4-conn':>10}{'8-conn':>10}")
    for name, make in [("noise", noise), ("full", full),
                       ("stripes", stripes), ("snake", snake)]:
        image = make(size, size)
        depth4 = ccl_dfs_recursif_stats(image, 4)[2]
        depth8 = ccl_dfs_recursif_stats(image, 8)[2]
        print(f"{name:<10}{depth4:>10}{depth8:>10}")
    print()
    print("Smallest full NxN image that fails with the default recursion limit:")
    print(f"  4-connectivity: N = {default_limit(4)}")
    print(f"  8-connectivity: N = {default_limit(8)}")
