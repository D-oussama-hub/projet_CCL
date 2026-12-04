import time
import csv
import matplotlib.pyplot as plt


def analyser(fonction, valeurs_n, complexite, fichier_csv, titre):
    repetitions = 10
    moyennes = []

    # 1) Mesurer et écrire le CSV
    f = open(fichier_csv, "w", newline="")
    writer = csv.writer(f, delimiter=";")
    writer.writerow(["n", "temps_moyen_s"])

    for n in valeurs_n:
        total = 0.0
        for i in range(repetitions):
            start = time.perf_counter()
            fonction(n)
            total = total + (time.perf_counter() - start)
        moyenne = total / repetitions
        moyennes.append(moyenne)

        print("n =", n, " -> ", moyenne, "s")
        writer.writerow([n, str(moyenne).replace(".", ",")])

    f.close()
    print("Fichier", fichier_csv, "créé.")

    # 2) Courbe théorique (calée sur la dernière mesure) 
    theorique = []
    dernier_n = valeurs_n[-1]
    for n in valeurs_n:
        if complexite == "n":
            valeur = moyennes[-1] * n / dernier_n
        elif complexite == "n2":
            valeur = moyennes[-1] * n**2 / dernier_n**2
        elif complexite == "n3":
            valeur = moyennes[-1] * n**3 / dernier_n**3
        elif complexite == "sqrt":
        # Proportionnel à la racine carrée de n
            valeur = moyennes[-1] * (n ** 0.5) / (dernier_n ** 0.5)    
        else:
            valeur = moyennes[-1]          # O(1) : temps constant
        theorique.append(valeur)

    # 3) Graphique
    plt.plot(valeurs_n, moyennes, marker="o", label="Pratique (mesuré)")
    plt.plot(valeurs_n, theorique, linestyle="--", label="Théorique O(" + complexite + ")")
    plt.xlabel("n")
    plt.ylabel("Temps moyen (secondes)")
    plt.title(titre)
    plt.grid(True)
    plt.legend()
    plt.savefig(fichier_csv.replace(".csv", ".png"))
    plt.show()