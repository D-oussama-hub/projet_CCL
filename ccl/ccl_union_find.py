from .union_find import UnionFind

def validate_image(image):
    """Verifie que l'image est une matrice rectangulaire de 0 et 1.
    Retourne (height, width). Cout : un parcours complet, Theta(H*W)."""
    height = len(image)
    if height == 0:
        return 0, 0

    width = len(image[0])
    if width == 0:
        raise ValueError("L'image ne doit pas avoir de largeur nulle.")

    if any(len(row) != width for row in image):
        raise ValueError("L'image doit etre une matrice rectangulaire.")

    if any(pixel not in (0, 1) for row in image for pixel in row):
        raise ValueError("L'image doit contenir uniquement 0 et 1.")

    return height, width


def ccl_union_find(image, connectivity=4, uf_class=UnionFind, validate=True):
    """Etiquetage en composantes connexes par Union-Find (deux passes).

    image        : matrice H x W de 0 et 1
    connectivity : 4 ou 8
    uf_class     : classe DSU a utiliser (UnionFind ou NaiveUnionFind)
    validate     : si False, saute la verification de l'image
                   (a utiliser dans les benchmarks)

    Retourne (labels, nombre_de_composantes).
    """

    # La connectivite est toujours verifiee, meme pour une image vide.
    if connectivity not in (4, 8):
        raise ValueError("La connectivite doit etre 4 ou 8.")

    if validate:
        height, width = validate_image(image)
    else:
        height = len(image)
        width = len(image[0]) if height else 0

    if height == 0:
        return [], 0

    # Matrice des labels provisoires (sert aussi de matrice "visite")
    labels = [[0] * width for _ in range(height)]

    uf = uf_class()

    # Voisins deja visites par le parcours ligne par ligne
    if connectivity == 4:
        neighbors = [(-1, 0), (0, -1)]                       # haut, gauche
    else:
        neighbors = [(-1, -1), (-1, 0), (-1, 1), (0, -1)]    # HG, H, HD, G

    # PREMIERE PASSE : labels provisoires + fusions
    for i in range(height):
        for j in range(width):

            if image[i][j] == 0:
                continue

            neighbor_labels = []
            for di, dj in neighbors:
                ni, nj = i + di, j + dj
                if 0 <= ni < height and 0 <= nj < width:
                    label = labels[ni][nj]
                    if label > 0:
                        neighbor_labels.append(label)

            if not neighbor_labels:
                labels[i][j] = uf.make_set()
            else:
                labels[i][j] = min(neighbor_labels)
                first_label = neighbor_labels[0]
                for other_label in neighbor_labels[1:]:
                    uf.union(first_label, other_label)

    # DEUXIEME PASSE : labels finaux consecutifs
    final_labels = {}
    next_label = 1

    for i in range(height):
        for j in range(width):
            if labels[i][j] > 0:
                root = uf.find(labels[i][j])
                if root not in final_labels:
                    final_labels[root] = next_label
                    next_label += 1
                labels[i][j] = final_labels[root]

    return labels, len(final_labels)
