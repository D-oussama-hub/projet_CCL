def ccl_dfs_iteratif(I, connexite=4):
    if connexite not in (4, 8):
        raise ValueError("La connectivité doit être 4 ou 8.")

    H = len(I)
    if H == 0:
        return [], 0
    W = len(I[0])

    #image des etiquettes, remplie de 0
    L = []
    for i in range(H):
        L.append([0] * W)

    #les voisins selon la connexite
    if connexite == 4:
        voisins = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    else:
        voisins = [(-1, 0), (1, 0), (0, -1), (0, 1),
                   (-1, -1), (-1, 1), (1, -1), (1, 1)]

    nb_composantes = 0

    #on regarde tous les pixels
    for i in range(H):
        for j in range(W):

            #pixel blanc pas encore etiquete = nouvelle composante
            if I[i][j] == 1 and L[i][j] == 0:
                nb_composantes = nb_composantes + 1
                L[i][j] = nb_composantes
                pile = [(i, j)]

                #on explore la composante avec la pile
                while len(pile) > 0:
                    x, y = pile.pop()

                    for dx, dy in voisins:
                        nx = x + dx
                        ny = y + dy

                        #le voisin est dans matrice ?
                        if nx >= 0 and nx < H and ny >= 0 and ny < W:
                            #le voisin est blanc et pas encore etiquete ?
                            if I[nx][ny] == 1 and L[nx][ny] == 0:
                                L[nx][ny] = nb_composantes
                                pile.append((nx, ny))

    return L, nb_composantes