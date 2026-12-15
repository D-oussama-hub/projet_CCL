def _voisins(connexite):
    base = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if connexite == 4:
        return base
    if connexite == 8:
        return base + [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    raise ValueError("La connectivité doit être 4 ou 8.")


def _composantes_reference(image, connexite):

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

    #criteres 1 et 2 : coherence fond / premier plan -
    for i in range(H):
        for j in range(W):
            if image[i][j] == 1:
                if labels[i][j] <= 0:
                    return False
            else:  # I == 0
                if labels[i][j] != 0:
                    return False

    # composantes de reference (verite terrain) 
    ref = _composantes_reference(image, connexite)
    voisins = _voisins(connexite)

    #  ritere 3 : pixels connectes => meme label 
    for i in range(H):
        for j in range(W):
            if image[i][j] == 0:
                continue
            for dx, dy in voisins:
                ni, nj = i + dx, j + dy
                if (0 <= ni < H and 0 <= nj < W and image[ni][nj] == 1):
                    if labels[i][j] != labels[ni][nj]:
                        return False

    #critere 4 : meme label => connectes
    ref_vers_label = {}   
    label_vers_ref = {}   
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