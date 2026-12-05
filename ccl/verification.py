def _voisins(connexite):
    base = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if connexite == 4:
        return base
    if connexite == 8:
        return base + [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    raise ValueError("La connectivité doit être 4 ou 8.")


def _composantes_reference(image, connexite):
    """Reconstruit les composantes réelles par DFS itératif interne.

    Renvoie une matrice de labels « de référence » (numérotation par
    ordre de première apparition en balayage ligne par ligne). Sert de
    vérité terrain pour les critères 3 et 4.
    """
    H = len(image)
    W = len(image[0]) if H > 0 else 0
    ref = [[0] * W for _ in range(H)]
    voisins = _voisins(connexite)
    num = 0

    for i in range(H):
        for j in range(W):
            if image[i][j] == 1 and ref[i][j] == 0:
                num += 1
                ref[i][j] = num
                pile = [(i, j)]
                while pile:
                    x, y = pile.pop()
                    for dx, dy in voisins:
                        nx, ny = x + dx, y + dy
                        if (0 <= nx < H and 0 <= ny < W
                                and image[nx][ny] == 1 and ref[nx][ny] == 0):
                            ref[nx][ny] = num
                            pile.append((nx, ny))
    return ref


def verifier(image, labels, connexite=4):
    """Vérifie une labellisation CCL. Renvoie True si valide, False sinon.

    Critères contrôlés :
      (1) I[i][j] == 1  =>  labels[i][j] > 0
      (2) I[i][j] == 0  =>  labels[i][j] == 0
      (3) pixels connectés  => même label
      (4) même label         => pixels connectés (via la réf.)
    """
    if connexite not in (4, 8):
        raise ValueError("La connectivité doit être 4 ou 8.")

    H = len(image)
    W = len(image[0]) if H > 0 else 0

    # --- vérification de forme ---
    if len(labels) != H:
        return False
    for row in labels:
        if len(row) != W:
            return False

    # --- critères 1 et 2 : cohérence fond / premier plan ---
    for i in range(H):
        for j in range(W):
            if image[i][j] == 1:
                if labels[i][j] <= 0:
                    return False
            else:  # I == 0
                if labels[i][j] != 0:
                    return False

    # --- composantes de référence (vérité terrain) ---
    ref = _composantes_reference(image, connexite)
    voisins = _voisins(connexite)

    # --- critère 3 : pixels connectés => même label ---
    for i in range(H):
        for j in range(W):
            if image[i][j] == 0:
                continue
            for dx, dy in voisins:
                ni, nj = i + dx, j + dy
                if (0 <= ni < H and 0 <= nj < W and image[ni][nj] == 1):
                    if labels[i][j] != labels[ni][nj]:
                        return False

    # --- critère 4 : même label => connectés ---
    # On vérifie que la partition induite par `labels` est exactement
    # celle de `ref` : deux pixels ont le même label ssi ils ont la
    # même composante de référence.
    ref_vers_label = {}   # composante réf -> label observé
    label_vers_ref = {}   # label observé -> composante réf
    for i in range(H):
        for j in range(W):
            if image[i][j] == 0:
                continue
            r = ref[i][j]
            l = labels[i][j]
            if r in ref_vers_label:
                if ref_vers_label[r] != l:
                    return False
            else:
                ref_vers_label[r] = l
            if l in label_vers_ref:
                if label_vers_ref[l] != r:
                    return False
            else:
                label_vers_ref[l] = r

    return True
