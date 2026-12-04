def ccl_dfs_iteratif(I, connexite=4):
    H = len(I)
    W = len(I[0])

    # Image des étiquettes, remplie de 0
    L = []
    for i in range(H):
        L.append([0] * W)

    # Les voisins selon la connexité
    if connexite == 4:
        voisins = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    else:
        voisins = [(-1, 0), (1, 0), (0, -1), (0, 1),
                   (-1, -1), (-1, 1), (1, -1), (1, 1)]

    nb_composantes = 0

    # On regarde tous les pixels
    for i in range(H):
        for j in range(W):

            # Pixel blanc pas encore étiqueté = nouvelle composante
            if I[i][j] == 1 and L[i][j] == 0:
                nb_composantes = nb_composantes + 1
                L[i][j] = nb_composantes
                pile = [(i, j)]

                # On explore la composante avec la pile
                while len(pile) > 0:
                    x, y = pile.pop()

                    for dx, dy in voisins:
                        nx = x + dx
                        ny = y + dy

                        # Le voisin est dans matrice ?
                        if nx >= 0 and nx < H and ny >= 0 and ny < W:
                            # Le voisin est blanc et pas encore étiqueté ?
                            if I[nx][ny] == 1 and L[nx][ny] == 0:
                                L[nx][ny] = nb_composantes
                                pile.append((nx, ny))

    return L, nb_composantes


"""test par example de pdf"""

I = [[1, 1, 0, 0, 1, 0],
     [1, 0, 0, 1, 1, 0],
     [0, 0, 0, 0, 0, 0],
     [1, 1, 0, 1, 0, 0],
     [0, 1, 0, 1, 1, 0]]

L, nb = ccl_dfs_iteratif(I, 4)

for ligne in L:
    print(ligne)
print("Nombre de composantes :", nb)