# UNION-FIND : STRUCTURES DE DONNEES
# 1. DSU NAIF (SANS OPTIMISATIONS)

class NaiveUnionFind:

    def __init__(self):
        self.parent = [0]

    def make_set(self):
        x = len(self.parent)
        self.parent.append(x)
        return x

    def find(self, x):
        while self.parent[x] != x:
            x = self.parent[x]
        return x

    def union(self, x, y):
        root_x = self.find(x)
        root_y = self.find(y)

        if root_x != root_y:
            self.parent[root_y] = root_x

# 2 DSU OPTIMISE : Path Compression + Union by Rank
class UnionFind:

    def __init__(self):
        self.parent = [0]
        # rank[x] = borne superieure de la hauteur de l'arbre de racine x.
        self.rank = [0]

    def make_set(self):
        x = len(self.parent)
        self.parent.append(x)
        self.rank.append(0)
        return x

    def find(self, x):
    
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])
        return self.parent[x]

    def union(self, x, y):
        root_x = self.find(x)
        root_y = self.find(y)

        if root_x == root_y:
            return

        if self.rank[root_x] < self.rank[root_y]:
            self.parent[root_x] = root_y
        elif self.rank[root_x] > self.rank[root_y]:
            self.parent[root_y] = root_x
        else:
            self.parent[root_y] = root_x
            self.rank[root_x] += 1
