"""Moteur de benchmark : mesure du temps et de la mémoire des 3 algorithmes
CCL (DFS itératif, DFS récursif, Union-Find) en 4 et 8-connexité.

Usage (depuis la racine du projet) :
    python -m analyse.benchmark                 # benchmark complet
    python -m analyse.benchmark --rapide        # petites tailles (test rapide)
    python -m analyse.benchmark --reps 5 --max-taille 1024
    python -m analyse.benchmark --exp resolutions densites

Sorties :
    resultats/csv/*.csv        une ligne par (image, algo, connexité)
    resultats/graphes/*.png    courbes temps / mémoire
    resultats/environnement.txt  matériel + logiciel (pour le rapport)
"""
import argparse
import csv
import gc
import math
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import matplotlib
matplotlib.use("Agg")                       # pas de fenêtre : on sauvegarde en PNG
import matplotlib.pyplot as plt
import numpy as np

from analyse import generation as gen
from ccl.dfs_iteratif import ccl_dfs_iteratif
from ccl.dfs_recursif import ccl_dfs_recursif
from ccl.ccl_union_find import ccl_union_find
from ccl.verification import verifier

DOSSIER_CSV = os.path.join(ROOT, "resultats", "csv")
DOSSIER_GRAPHES = os.path.join(ROOT, "resultats", "graphes")

# --- Les 3 algorithmes, avec la même signature f(image, connexite) ------------
ALGOS = {
    "DFS itératif": ccl_dfs_iteratif,
    "DFS récursif": ccl_dfs_recursif,
    "Union-Find": lambda I, c: ccl_union_find(I, c, validate=False),
}
CONNEXITES = (4, 8)

# Palette lisible (daltonisme) : une couleur par algo, trait plein = 4, pointillé = 8
COULEURS = {"DFS itératif": "#0072B2", "DFS récursif": "#D55E00", "Union-Find": "#009E73"}
STYLES = {4: "-", 8: "--"}
MARQUEURS = {4: "o", 8: "s"}

# Paramètres de mesure
SEUIL_LONG_S = 8.0          # si une exécution dépasse ce temps, on ne la répète pas
TAILLE_MAX_VERIF = 512      # le vérificateur est lent : on l'applique jusqu'à 512x512

CHAMPS = ["experience", "parametre", "valeur", "H", "W", "n_pixels", "n_premier_plan",
          "algo", "connexite", "temps_median_s", "temps_min_s", "temps_moyen_s",
          "temps_ecart_type_s", "memoire_pic_Mo", "nb_composantes", "verification",
          "repetitions", "statut"]


# =============================================================================
# 1) Mesures
# =============================================================================
def mesurer_temps(fonction, image, connexite, repetitions):
    """Temps d'exécution (s) : 1 exécution à blanc, puis `repetitions` mesures.

    - time.perf_counter() : horloge monotone à haute résolution ;
    - le ramasse-miettes est désactivé pendant la mesure (moins de bruit) ;
    - si une exécution dure plus de SEUIL_LONG_S, on arrête de répéter.
    Renvoie (liste_des_temps, (labels, nb_composantes)).
    """
    resultat = fonction(image, connexite)                  # warm-up (+ résultat)
    temps = []
    gc.collect()
    gc.disable()
    try:
        for _ in range(repetitions):
            debut = time.perf_counter()
            fonction(image, connexite)
            temps.append(time.perf_counter() - debut)
            if temps[-1] > SEUIL_LONG_S:
                break
    finally:
        gc.enable()
    return temps, resultat


def _lire_kb(champ):
    """Lit un champ de /proc/self/status (en ko), ex. 'VmRSS' ou 'VmHWM'."""
    with open("/proc/self/status") as f:
        for l in f:
            if l.startswith(champ + ":"):
                return int(l.split()[1])
    raise OSError(champ)


def _windows_memoire():
    """Windows : (mémoire résidente actuelle, pic de mémoire résidente) en octets,
    via l'API psapi.GetProcessMemoryInfo (aucun module à installer)."""
    import ctypes
    from ctypes import wintypes

    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t)]

    k32, psapi = ctypes.WinDLL("kernel32"), ctypes.WinDLL("psapi")
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC),
                                           wintypes.DWORD]
    c = PMC()
    c.cb = ctypes.sizeof(PMC)
    if not psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb):
        raise OSError("GetProcessMemoryInfo")
    return c.WorkingSetSize, c.PeakWorkingSetSize


def _memoire_enfant(nom_algo, connexite, fichier_npy):
    """Exécuté DANS le processus enfant : renvoie le pic de mémoire (Mo) ajouté par
    l'algorithme.

    Linux   : VmHWM (pic de mémoire résidente) - VmRSS avant l'appel.
    Windows : PeakWorkingSetSize - WorkingSetSize avant l'appel (même principe).
    Autre   : repli sur tracemalloc (pic des allocations Python)."""
    image = np.load(fichier_npy).tolist()
    gc.collect()
    if sys.platform == "win32":
        avant, _ = _windows_memoire()
        ALGOS[nom_algo](image, connexite)
        return max(0, _windows_memoire()[1] - avant) / (1024 * 1024)
    try:
        with open("/proc/self/clear_refs", "w") as f:    # remet le pic VmHWM à zéro
            f.write("5")
        avant = _lire_kb("VmRSS")
    except OSError:
        import tracemalloc
        tracemalloc.start()
        base, _ = tracemalloc.get_traced_memory()
        ALGOS[nom_algo](image, connexite)
        return (tracemalloc.get_traced_memory()[1] - base) / (1024 * 1024)
    ALGOS[nom_algo](image, connexite)
    return (_lire_kb("VmHWM") - avant) / 1024


def mesurer_memoire(nom_algo, image_np, connexite):
    """Pic de mémoire (Mo) ajouté par l'algorithme, hors image d'entrée.

    Chaque mesure tourne dans un NOUVEAU processus : le résultat ne dépend donc
    ni des mesures précédentes ni de la mémoire déjà réservée par Python.
    On lit le pic de mémoire résidente du processus (VmHWM, Linux), ce qui inclut
    la pile de récursion du DFS récursif (tracemalloc, lui, ne la voit pas bien et
    devient extrêmement lent sur une récursion très profonde).
    """
    with tempfile.TemporaryDirectory() as tmp:
        fichier = os.path.join(tmp, "image.npy")
        np.save(fichier, image_np)
        sortie = subprocess.run(
            [sys.executable, "-m", "analyse.benchmark", "--_memoire", nom_algo,
             str(connexite), fichier],
            cwd=ROOT, capture_output=True, text=True, timeout=1800)
    if sortie.returncode != 0:
        raise MemoryError(sortie.stderr.strip().splitlines()[-1] if sortie.stderr else "echec")
    return float(sortie.stdout.strip().splitlines()[-1])


def mesurer(nom_algo, image_np, connexite, repetitions, avec_memoire=True,
            avec_verif=True):
    """Mesure complète d'un algo sur une image. Renvoie un dict (ligne CSV partielle)."""
    fonction = ALGOS[nom_algo]
    image = image_np.tolist()          # listes Python : c'est ce qu'attendent les algos
    H, W = image_np.shape
    ligne = {"H": H, "W": W, "n_pixels": H * W, "n_premier_plan": int(image_np.sum()),
             "algo": nom_algo, "connexite": connexite, "statut": "ok",
             "verification": "non_testee"}
    try:
        temps, (labels, nb) = mesurer_temps(fonction, image, connexite, repetitions)
        ligne.update(
            temps_median_s=statistics.median(temps), temps_min_s=min(temps),
            temps_moyen_s=statistics.mean(temps),
            temps_ecart_type_s=statistics.stdev(temps) if len(temps) > 1 else 0.0,
            repetitions=len(temps), nb_composantes=nb)
        if avec_verif and H * W <= TAILLE_MAX_VERIF ** 2:
            ligne["verification"] = "OK" if verifier(image, labels, connexite) else "ERREUR"
        del labels
        ligne["memoire_pic_Mo"] = (mesurer_memoire(nom_algo, image_np, connexite)
                                   if avec_memoire else float("nan"))
    except (RecursionError, MemoryError, subprocess.TimeoutExpired) as e:
        ligne["statut"] = "echec_" + type(e).__name__
    return ligne


# =============================================================================
# 2) Expériences (une par axe d'étude demandé dans le sujet, §3.2)
# =============================================================================
def _jeu_composantes(N):
    """Comme gen.jeu_nb_composantes, mais ignore les k trop grands pour la taille N."""
    jeu = {}
    for k in gen.NB_COMPOSANTES:
        try:
            jeu[k] = gen.image_composantes(N, N, k)
        except ValueError:
            pass
    return jeu


def experiences(args):
    """Renvoie {nom_experience: (nom_parametre, {valeur: image_numpy})}."""
    t_max = args.max_taille
    exps = {
        "resolutions": ("taille N (image NxN)",
                        {n: im for n, im in gen.jeu_resolutions().items() if n <= t_max}),
        "densites": ("densité de premier plan",
                     gen.jeu_densites(N=min(512, t_max))),
        "nb_composantes": ("nombre de composantes k",
                           _jeu_composantes(min(1024, t_max))),
        "cas_particuliers": ("type d'image",
                             gen.jeu_cas_particuliers(N=min(512, t_max))),
    }
    return {k: v for k, v in exps.items() if k in args.exp}


def lancer(args):
    os.makedirs(DOSSIER_CSV, exist_ok=True)
    os.makedirs(DOSSIER_GRAPHES, exist_ok=True)
    ecrire_environnement()
    toutes = {}
    for nom_exp, (nom_param, images) in experiences(args).items():
        print(f"\n=== Expérience : {nom_exp} ===")
        lignes = []
        for valeur, image in images.items():
            nb_par_algo = {}
            for algo in ALGOS:
                for c in CONNEXITES:
                    reps = args.reps if image.size <= 1024 ** 2 else max(2, args.reps // 2)
                    l = mesurer(algo, image, c, reps, avec_memoire=not args.sans_memoire)
                    l.update(experience=nom_exp, parametre=nom_param, valeur=valeur)
                    lignes.append(l)
                    nb_par_algo.setdefault(c, set()).add(l.get("nb_composantes"))
                    print(f"  {valeur!s:>14} | {algo:<13} {c}-conn | "
                          f"{l.get('temps_median_s', float('nan')) * 1000:10.1f} ms | "
                          f"{l.get('memoire_pic_Mo', float('nan')):8.1f} Mo | "
                          f"{l.get('nb_composantes')} comp. | {l['verification']} | {l['statut']}")
            # Cohérence : les 3 algos doivent trouver le même nombre de composantes
            for c, ensemble in nb_par_algo.items():
                ensemble.discard(None)
                if len(ensemble) > 1:
                    print(f"  !! DÉSACCORD sur le nb de composantes ({c}-conn) : {ensemble}")
        ecrire_csv(lignes, os.path.join(DOSSIER_CSV, f"{nom_exp}.csv"))
        toutes[nom_exp] = lignes

    tracer_graphes(toutes)
    resumer_exposants(toutes)
    print(f"\nTerminé. CSV : {DOSSIER_CSV}\n         Graphes : {DOSSIER_GRAPHES}")


# =============================================================================
# 3) Export CSV + environnement
# =============================================================================
def ecrire_csv(lignes, chemin):
    """CSV séparé par ';' et décimales en ',' (s'ouvre directement dans Excel FR)."""
    with open(chemin, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=CHAMPS, delimiter=";", extrasaction="ignore")
        w.writeheader()
        for l in lignes:
            w.writerow({k: (str(v).replace(".", ",") if isinstance(v, float) else v)
                        for k, v in l.items()})
    print("Fichier écrit :", os.path.relpath(chemin, ROOT))


def _cpu():
    try:
        with open("/proc/cpuinfo") as f:
            for l in f:
                if l.startswith("model name"):
                    return l.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "inconnu"


def _ram_go():
    try:
        with open("/proc/meminfo") as f:
            return int(f.readline().split()[1]) / 1024 ** 2
    except (OSError, ValueError):
        pass
    try:                                                  # Windows
        import ctypes

        class MEM(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        m = MEM()
        m.dwLength = ctypes.sizeof(MEM)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.ullTotalPhys / 1024 ** 3
    except Exception:
        return float("nan")


def ecrire_environnement():
    lignes = [
        f"Système            : {platform.platform()}",
        f"Processeur         : {_cpu()}",
        f"Cœurs logiques     : {os.cpu_count()}",
        f"RAM                : {_ram_go():.1f} Go",
        f"Python             : {platform.python_version()} ({platform.python_implementation()})",
        f"NumPy              : {np.__version__}",
        f"Matplotlib         : {matplotlib.__version__}",
        f"Horloge            : time.perf_counter() (résolution "
        f"{time.get_clock_info('perf_counter').resolution:.1e} s)",
        f"Date               : {time.strftime('%Y-%m-%d %H:%M')}",
    ]
    chemin = os.path.join(ROOT, "resultats", "environnement.txt")
    with open(chemin, "w", encoding="utf-8") as f:
        f.write("\n".join(lignes) + "\n")
    print("\n".join(lignes))


# =============================================================================
# 4) Graphes
# =============================================================================
def _valides(lignes, algo, c, cle_y):
    return [l for l in lignes if l["algo"] == algo and l["connexite"] == c
            and l["statut"] == "ok" and not math.isnan(l.get(cle_y, float("nan")))]


def _courbes(lignes, cle_x, cle_y, xlabel, ylabel, titre, fichier, logx=False, logy=False,
             reference=None):
    fig, ax = plt.subplots(figsize=(8, 5))
    for algo in ALGOS:
        for c in CONNEXITES:
            pts = sorted(_valides(lignes, algo, c, cle_y), key=lambda l: l[cle_x])
            if not pts:
                continue
            ax.plot([p[cle_x] for p in pts], [p[cle_y] for p in pts],
                    color=COULEURS[algo], linestyle=STYLES[c], marker=MARQUEURS[c],
                    markersize=4, label=f"{algo} ({c}-conn)")
    if reference == "lineaire" and logx and logy:      # droite de pente 1 (O(n))
        xs = sorted({l[cle_x] for l in lignes})
        ys = [l[cle_y] for l in lignes if l["statut"] == "ok" and l[cle_x] == xs[-1]]
        if ys:
            y0 = min(ys)
            ax.plot(xs, [y0 * x / xs[-1] for x in xs], color="grey", linestyle=":",
                    label="référence O(n)")
    if logx:
        ax.set_xscale("log")
    if logy:
        ax.set_yscale("log")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(titre)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(DOSSIER_GRAPHES, fichier), dpi=150)
    plt.close(fig)


def _barres_cas(lignes, cle_y, ylabel, titre, fichier):
    cas = sorted({l["valeur"] for l in lignes})
    series = [(a, c) for a in ALGOS for c in CONNEXITES]
    largeur = 0.8 / len(series)
    fig, ax = plt.subplots(figsize=(9, 5))
    for k, (algo, c) in enumerate(series):
        ys = []
        for v in cas:
            r = [l for l in lignes if l["valeur"] == v and l["algo"] == algo
                 and l["connexite"] == c and l["statut"] == "ok"]
            ys.append(r[0][cle_y] if r else 0)
        ax.bar([i + k * largeur for i in range(len(cas))], ys, largeur,
               color=COULEURS[algo], alpha=1.0 if c == 4 else 0.55,
               hatch="" if c == 4 else "//", label=f"{algo} ({c}-conn)")
    ax.set_xticks([i + 0.4 - largeur / 2 for i in range(len(cas))])
    ax.set_xticklabels(cas)
    ax.set_ylabel(ylabel)
    ax.set_title(titre)
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(DOSSIER_GRAPHES, fichier), dpi=150)
    plt.close(fig)


def _ratio_8_sur_4(lignes, fichier):
    """Impact de la connexité : temps(8-conn) / temps(4-conn), par algorithme."""
    fig, ax = plt.subplots(figsize=(8, 5))
    for algo in ALGOS:
        p4 = {l["valeur"]: l for l in _valides(lignes, algo, 4, "temps_median_s")}
        p8 = {l["valeur"]: l for l in _valides(lignes, algo, 8, "temps_median_s")}
        xs = sorted(set(p4) & set(p8))
        if xs:
            ax.plot(xs, [p8[x]["temps_median_s"] / p4[x]["temps_median_s"] for x in xs],
                    color=COULEURS[algo], marker="o", markersize=4, label=algo)
    ax.axhline(1, color="grey", linestyle=":")
    ax.set_xscale("log")
    ax.set_xlabel("nombre de pixels H×W")
    ax.set_ylabel("temps 8-connexité / temps 4-connexité")
    ax.set_title("Impact de la connexité sur le temps d'exécution")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(DOSSIER_GRAPHES, fichier), dpi=150)
    plt.close(fig)


def tracer_graphes(toutes):
    if "resolutions" in toutes:
        L = toutes["resolutions"]
        _courbes(L, "n_pixels", "temps_median_s", "nombre de pixels H×W",
                 "temps médian (s)", "Temps d'exécution selon la résolution (échelle log-log)",
                 "temps_vs_taille.png", logx=True, logy=True, reference="lineaire")
        _courbes(L, "n_pixels", "memoire_pic_Mo", "nombre de pixels H×W",
                 "pic mémoire ajouté (Mo)", "Mémoire ajoutée selon la résolution (échelle log-log)",
                 "memoire_vs_taille.png", logx=True, logy=True, reference="lineaire")
        _ratio_8_sur_4([dict(l, valeur=l["n_pixels"]) for l in L], "ratio_8_sur_4.png")
    if "densites" in toutes:
        _courbes(toutes["densites"], "valeur", "temps_median_s", "densité de premier plan",
                 "temps médian (s)", "Temps d'exécution selon la densité (512×512)",
                 "temps_vs_densite.png")
        _courbes(toutes["densites"], "valeur", "memoire_pic_Mo", "densité de premier plan",
                 "pic mémoire ajouté (Mo)", "Mémoire ajoutée selon la densité (512×512)",
                 "memoire_vs_densite.png")
    if "nb_composantes" in toutes:
        _courbes(toutes["nb_composantes"], "valeur", "temps_median_s",
                 "nombre de composantes k", "temps médian (s)",
                 "Temps d'exécution selon le nombre de composantes",
                 "temps_vs_composantes.png", logx=True)
    if "cas_particuliers" in toutes:
        _barres_cas(toutes["cas_particuliers"], "temps_median_s", "temps médian (s)",
                    "Cas particuliers : temps d'exécution", "cas_temps.png")
        _barres_cas(toutes["cas_particuliers"], "memoire_pic_Mo", "pic mémoire ajouté (Mo)",
                    "Cas particuliers : mémoire", "cas_memoire.png")


def resumer_exposants(toutes):
    """Exposant empirique k tel que temps ≈ a·n^k (pente en log-log).
    k ≈ 1 confirme une complexité linéaire en nombre de pixels."""
    if "resolutions" not in toutes:
        return
    chemin = os.path.join(DOSSIER_CSV, "exposants_empiriques.csv")
    with open(chemin, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["algo", "connexite", "exposant_temps", "exposant_memoire"])
        for algo in ALGOS:
            for c in CONNEXITES:
                ligne = [algo, c]
                for cle in ("temps_median_s", "memoire_pic_Mo"):
                    pts = _valides(toutes["resolutions"], algo, c, cle)
                    pts = [p for p in pts if p[cle] > 0]
                    if len(pts) >= 3:
                        k = np.polyfit([math.log(p["n_pixels"]) for p in pts],
                                       [math.log(p[cle]) for p in pts], 1)[0]
                        ligne.append(f"{k:.2f}".replace(".", ","))
                    else:
                        ligne.append("")
                w.writerow(ligne)
    print("Fichier écrit :", os.path.relpath(chemin, ROOT))


# =============================================================================
def main():
    p = argparse.ArgumentParser(description="Benchmark CCL (temps + mémoire)")
    p.add_argument("--reps", type=int, default=5, help="répétitions par mesure (défaut 5)")
    p.add_argument("--max-taille", type=int, default=2048,
                   help="côté maximal des images (défaut 2048)")
    p.add_argument("--rapide", action="store_true", help="équivaut à --max-taille 256 --reps 3")
    p.add_argument("--sans-memoire", action="store_true", help="ne mesure que le temps")
    p.add_argument("--exp", nargs="+", default=["resolutions", "densites",
                   "nb_composantes", "cas_particuliers"],
                   choices=["resolutions", "densites", "nb_composantes", "cas_particuliers"])
    p.add_argument("--_memoire", nargs=3, metavar=("ALGO", "CONN", "NPY"),
                   help=argparse.SUPPRESS)          # usage interne (processus enfant)
    args = p.parse_args()
    if args._memoire:
        algo, conn, npy = args._memoire
        print(_memoire_enfant(algo, int(conn), npy))
        return
    if args.rapide:
        args.max_taille, args.reps = 256, 3
    lancer(args)


if __name__ == "__main__":
    main()
