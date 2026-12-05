import time
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ccl.union_find import NaiveUnionFind, UnionFind

DIAGRAMMES = os.path.join(ROOT, "etudes", "diagrammes")

N = 10000                # nombre d'elements
FIND_REPETITIONS = 1000  # nombre de recherches par mesure
TRIALS = 5               # on garde le MEILLEUR temps de TRIALS mesures (moins de bruit)
# Deux ordres de fusion :
#  - "worst"  : union(i+1, i) -> le DSU naif construit une chaine
#               de longueur N (pire cas), find(1) coute O(N).
#  - "benign" : union(i, i+1) -> le DSU naif reste plat
#               (la racine reste 1), find coute O(1).
# Le comportement du DSU naif depend donc de l'ordre des unions.
ORDERS = {
    "worst": (lambda i: (i + 1, i), 1),
    "benign": (lambda i: (i, i + 1), None),   # None -> element N
}

def prepare_dsu(dsu_class, n):
    dsu = dsu_class()
    for _ in range(n):
        dsu.make_set()
    return dsu

def measure(dsu_class, order, n=N, reps=FIND_REPETITIONS, trials=TRIALS):
    """Retourne (temps des unions, temps de `reps` recherches), meilleur de `trials`."""
    pair, target = ORDERS[order]
    target = n if target is None else target

    best_union, best_find = float("inf"), float("inf")
    for _ in range(trials):
        dsu = prepare_dsu(dsu_class, n)

        start = time.perf_counter()
        for i in range(1, n):
            x, y = pair(i)
            dsu.union(x, y)
        best_union = min(best_union, time.perf_counter() - start)

        start = time.perf_counter()
        for _ in range(reps):
            dsu.find(target)
        best_find = min(best_find, time.perf_counter() - start)

    return best_union, best_find

def compare_dsu(dsu_class, name, order):
    print("\n" + "=" * 45)
    print(f"{name} - ordre '{order}'")
    print("=" * 45)

    union_time, find_time = measure(dsu_class, order)

    print(f"Temps des unions : {union_time:.6f} secondes")
    print(f"Temps des recherches : {find_time:.6f} secondes")
    print(f"Nombre de recherches : {FIND_REPETITIONS}")
    return union_time, find_time

# GENERATION DES DIAGRAMMES
def generate_graphs(results):
    import matplotlib
    matplotlib.use("Agg")            # pas de fenetre bloquante : on enregistre seulement
    import matplotlib.pyplot as plt
    import numpy as np

    orders = list(ORDERS)
    algos = ["Naive", "Optimized"]
    colors = {"Naive": "#1f77b4", "Optimized": "#ff7f0e"}
    x = np.arange(len(orders))
    w = 0.36

    def bars(idx, title, fname, log):
        fig, ax = plt.subplots(figsize=(9, 5))
        for k, a in enumerate(algos):
            vals = [results[o][a][idx] for o in orders]
            rects = ax.bar(x + (k - 0.5) * w, vals, w, label=a, color=colors[a])
            for r, v in zip(rects, vals):
                ax.annotate(f"{v:.2e} s", (r.get_x() + r.get_width() / 2, v),
                            xytext=(0, 3), textcoords="offset points",
                            ha="center", va="bottom", fontsize=9)
        if log:
            ax.set_yscale("log")
        ax.set_xticks(x)
        ax.set_xticklabels(["worst: union(i+1, i)", "benign: union(i, i+1)"])
        ax.set_xlabel("Union order")
        ax.set_ylabel("Execution time (seconds)" + (" - log scale" if log else ""))
        ax.set_title(title)
        ax.legend()
        ax.grid(True, axis="y", which="both", linestyle="--", alpha=0.5)
        ax.margins(y=0.15)
        fig.tight_layout()
        fig.savefig(fname, dpi=300)
        plt.close(fig)

    bars(0, f"Comparison of Union Operations (N = {N})", os.path.join(DIAGRAMMES, "diagramme_union_dsu.png"), log=False)
    bars(1, f"Comparison of Find Operations ({FIND_REPETITIONS} finds, N = {N})",
         os.path.join(DIAGRAMMES, "diagramme_find_dsu.png"), log=True)

    # DIAGRAMME 3 : croissance du temps de find avec N (ordre 'worst')
    sizes = [1000, 2000, 5000, 10000, 20000]
    fig, ax = plt.subplots(figsize=(9, 5))
    for a, cls in (("Naive", NaiveUnionFind), ("Optimized", UnionFind)):
        ts = [measure(cls, "worst", n=n, reps=200, trials=3)[1] for n in sizes]
        ax.plot(sizes, ts, "o-", label=a, color=colors[a])
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("Number of elements N")
    ax.set_ylabel("Time of 200 find operations (s)")
    ax.set_title("Growth of find time with N (worst union order)")
    ax.legend(); ax.grid(True, which="both", linestyle="--", alpha=0.5)
    fig.tight_layout(); fig.savefig(os.path.join(DIAGRAMMES, "diagramme_find_growth_dsu.png"), dpi=300); plt.close(fig)

    print("\nLes 3 diagrammes ont ete generes avec succes !")

# PROGRAMME PRINCIPAL
if __name__ == "__main__":

    print("COMPARAISON DES DEUX IMPLEMENTATIONS DSU")
    print(f"Nombre d'elements : {N}")

    results = {}
    for order in ORDERS:
        results[order] = {
            "Naive": compare_dsu(NaiveUnionFind, "NAIVE UNION-FIND", order),
            "Optimized": compare_dsu(UnionFind, "OPTIMIZED UNION-FIND", order),
        }

    print("\n" + "=" * 45)
    print("RESUME DE LA COMPARAISON")
    print("=" * 45)
    for order, res in results.items():
        print(f"\nOrdre '{order}'")
        print(f"  Naive     - Unions : {res['Naive'][0]:.6f} s | Find : {res['Naive'][1]:.6f} s")
        print(f"  Optimized - Unions : {res['Optimized'][0]:.6f} s | Find : {res['Optimized'][1]:.6f} s")

    generate_graphs(results)
