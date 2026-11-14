"""Data Structures II: Bellman-Ford and Floyd-Warshall practice implementation."""
from math import inf
from random import Random
from time import perf_counter


def bellman_ford(n, edges, src):
    """O(VE) time, O(V) auxiliary space (excluding the input edges)."""
    dist = [inf] * n
    pred = [None] * n
    dist[src] = 0
    for _ in range(n - 1):
        changed = False
        for u, v, w in edges:
            if dist[u] != inf and dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                pred[v] = u
                changed = True
        if not changed:
            break
    has_negative_cycle = any(
        dist[u] != inf and dist[u] + w < dist[v]
        for u, v, w in edges
    )
    return dist, pred, has_negative_cycle


def bf_path(pred, src, target):
    """O(V) time, O(V) space for the reconstructed path."""
    path, seen = [], set()
    cur = target
    while cur is not None and cur not in seen:
        path.append(cur)
        if cur == src:
            return path[::-1]
        seen.add(cur)
        cur = pred[cur]
    return None  # Cycle in predecessor chain or unreachable target


def floyd_warshall(n, edges):
    """O(V^3) time and O(V^2) space."""
    dist = [[inf] * n for _ in range(n)]
    nxt = [[None] * n for _ in range(n)]
    for i in range(n):
        dist[i][i] = 0
        nxt[i][i] = i
    for u, v, w in edges:
        if w < dist[u][v]:
            dist[u][v] = w
            nxt[u][v] = v
    for k in range(n):
        for i in range(n):
            if dist[i][k] == inf:
                continue
            dik = dist[i][k]
            for j in range(n):
                if dist[k][j] == inf:
                    continue
                alt = dik + dist[k][j]
                if alt < dist[i][j]:
                    dist[i][j] = alt
                    nxt[i][j] = nxt[i][k]
    has_negative_cycle = any(dist[i][i] < 0 for i in range(n))
    return dist, nxt, has_negative_cycle


def fw_path(nxt, u, v):
    """O(V) time and O(V) space for a simple path (assuming no negative cycle)."""
    if nxt[u][v] is None:
        return None
    path = [u]
    while u != v:
        u = nxt[u][v]
        if u is None or len(path) > len(nxt):
            return None  # Avoid an endless walk in a negative-cycle case
        path.append(u)
    return path


def formatted(values):
    return ["∞" if x == inf else x for x in values]


def named_path(path, names):
    return None if path is None else " -> ".join(names[i] for i in path)


def demo():
    names1 = ['S', 'A', 'B', 'C', 'D', 'E']
    edges1 = [(0, 1, 4), (0, 2, 5), (1, 3, 3), (2, 1, -2),
              (2, 4, 6), (3, 4, -1), (3, 5, 5), (4, 5, 2)]
    d1, p1, neg1 = bellman_ford(6, edges1, 0)
    print('Graph 1: Bellman-Ford from S')
    print('Distances:', dict(zip(names1, formatted(d1))))
    print('S -> E:', named_path(bf_path(p1, 0, 5), names1), 'weight:', d1[5])
    print('Negative cycle:', neg1)
    assert d1 == [0, 3, 5, 6, 5, 7] and not neg1

    names2 = ['W', 'X', 'Y', 'Z']
    edges2 = [(0, 1, 2), (1, 2, 3), (2, 3, -6), (3, 1, 2)]
    d2, p2, neg2 = bellman_ford(4, edges2, 0)
    print('\nGraph 2: Bellman-Ford from W')
    print('Estimates after 3 passes:', dict(zip(names2, formatted(d2))))
    print('Negative cycle:', neg2, '(X -> Y -> Z -> X, weight -1)')
    assert neg2
    # Shortest paths involving the reachable negative cycle are undefined.

    names3 = ['A', 'B', 'C', 'D']
    edges3 = [(0, 1, 5), (0, 3, 10), (1, 2, 3),
              (2, 3, 1), (3, 1, -2), (2, 0, 8)]
    d3, n3, neg3 = floyd_warshall(4, edges3)
    print('\nGraph 3: Floyd-Warshall')
    for name, row in zip(names3, d3):
        print(name, formatted(row))
    print('C -> B:', named_path(fw_path(n3, 2, 1), names3), 'weight:', d3[2][1])
    print('B -> A:', named_path(fw_path(n3, 1, 0), names3), 'weight:', d3[1][0])
    print('Negative cycle:', neg3)
    assert d3 == [[0, 5, 8, 9], [11, 0, 3, 4],
                  [8, -1, 0, 1], [9, -2, 1, 0]] and not neg3

    # Extra test: vertex 3 is unreachable from source 0.
    ed4 = [(0, 1, 2), (1, 2, -1)]
    d4, p4, neg4 = bellman_ford(4, ed4, 0)
    fw4, nx4, fw_neg4 = floyd_warshall(4, ed4)
    print('\nExtra test: unreachable vertex 3')
    print('Bellman-Ford distances:', formatted(d4))
    print('BF path 0 -> 3:', bf_path(p4, 0, 3))
    print('FW path 0 -> 3:', fw_path(nx4, 0, 3))
    print('Negative cycles:', neg4, fw_neg4)
    assert d4[3] == inf and fw4[0][3] == inf and not neg4 and not fw_neg4


def benchmark():
    rng = Random(2026)  # Same reproducible random graph sequence on each run
    print('\nFloyd-Warshall complete-graph timing (seconds)')
    for n in (50, 100, 200):
        edges = [(i, j, rng.randint(1, 20))
                 for i in range(n) for j in range(n) if i != j]
        start = perf_counter()
        floyd_warshall(n, edges)
        elapsed = perf_counter() - start
        print(f'V={n:3d}: {elapsed:.4f} s')


if __name__ == '__main__':
    demo()
    benchmark()
