import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ccl.dfs_iteratif import ccl_dfs_iteratif


# Exemple du sujet du projet
I = [[1, 1, 0, 0, 1, 0],
     [1, 0, 0, 1, 1, 0],
     [0, 0, 0, 0, 0, 0],
     [1, 1, 0, 1, 0, 0],
     [0, 1, 0, 1, 1, 0]]

L_attendu = [[1, 1, 0, 0, 2, 0],
             [1, 0, 0, 2, 2, 0],
             [0, 0, 0, 0, 0, 0],
             [3, 3, 0, 4, 0, 0],
             [0, 3, 0, 4, 4, 0]]

if __name__ == "__main__":
    L, nb = ccl_dfs_iteratif(I, 4)

    for ligne in L:
        print(ligne)
    print("Nombre de composantes :", nb)

    if L == L_attendu and nb == 4:
        print("Test OK")
    else:
        print("Test ECHOUE")