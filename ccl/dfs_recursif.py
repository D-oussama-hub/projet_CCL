import sys
import threading

DIRS_4 = [(-1, 0), (1, 0), (0, -1), (0, 1)]
DIRS_8 = DIRS_4 + [(-1, -1), (-1, 1), (1, -1), (1, 1)]


def _ccl(image, connectivity):
    """Core algorithm. Returns (labels, count, max_depth)."""
    height = len(image)
    width = len(image[0]) if height > 0 else 0
    directions = DIRS_4 if connectivity == 4 else DIRS_8

    # The label matrix also serves as the "visited" marker (0 = not visited)
    labels = [[0] * width for _ in range(height)]
    max_depth = [0]

    def dfs(i, j, label, depth):
        labels[i][j] = label                 # mark BEFORE recursing
        if depth > max_depth[0]:
            max_depth[0] = depth
        for di, dj in directions:
            ni, nj = i + di, j + dj
            if (0 <= ni < height and 0 <= nj < width
                    and image[ni][nj] == 1 and labels[ni][nj] == 0):
                dfs(ni, nj, label, depth + 1)

    count = 0
    for i in range(height):
        for j in range(width):
            if image[i][j] == 1 and labels[i][j] == 0:
                count += 1                   # new component found
                dfs(i, j, count, 1)
    return labels, count, max_depth[0]


def _run_with_big_stack(image, connectivity, use_thread=True):
    """Run _ccl with a raised recursion limit and an enlarged C stack."""
    if connectivity not in (4, 8):
        raise ValueError("Connectivity must be 4 or 8.")
    height = len(image)
    width = len(image[0]) if height > 0 else 0

    # Worst case: a single path through all H*W pixels
    old_limit = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old_limit, height * width + 1000))

    if not use_thread:
        try:
            return _ccl(image, connectivity)
        finally:
            sys.setrecursionlimit(old_limit)

    # Bigger C stack through a thread (try several sizes until one is accepted)
    old_stack = threading.stack_size()
    for size_mb in (512, 256, 64, 16):
        try:
            threading.stack_size(size_mb * 1024 * 1024)
            break
        except (ValueError, RuntimeError):
            continue

    box = {}

    def run():
        try:
            box["result"] = _ccl(image, connectivity)
        except BaseException as error:       # re-raise in the main thread
            box["error"] = error

    try:
        thread = threading.Thread(target=run)
        thread.start()
        thread.join()
    finally:
        threading.stack_size(old_stack)
        sys.setrecursionlimit(old_limit)

    if "error" in box:
        raise box["error"]
    return box["result"]


def ccl_dfs_recursif(image, connectivity=4):
    """Recursive DFS labeling. Returns (labels, count)."""
    labels, count, _ = _run_with_big_stack(image, connectivity)
    return labels, count


def ccl_dfs_recursif_stats(image, connectivity=4):
    """Same as ccl_dfs_recursif, plus the max recursion depth reached.
    Returns (labels, count, max_depth)."""
    return _run_with_big_stack(image, connectivity)


def ccl_dfs_recursif_naive(image, connectivity=4):
    """Version WITHOUT the stack workaround (default Python limit, ~1000).
    Used to demonstrate RecursionError in the report."""
    if connectivity not in (4, 8):
        raise ValueError("Connectivity must be 4 or 8.")
    labels, count, _ = _ccl(image, connectivity)
    return labels, count
