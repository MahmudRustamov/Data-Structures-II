"""Greedy algorithms assignment for Webster University in Tashkent.

Run with Python 3.10 or later: python3 greedy_assignment.py
"""

import heapq
import itertools
import random
import time


def greedy_coins(amount, coins):
    """Return the coins selected by the largest-first rule."""
    taken = []
    for coin in sorted(coins, reverse=True):
        count, amount = divmod(amount, coin)
        taken.extend([coin] * count)
    return taken


def min_coins(amount, coins):
    """Return the fewest coins needed, or infinity if the amount is unreachable."""
    best = [0] + [float("inf")] * amount
    for target in range(1, amount + 1):
        for coin in coins:
            if coin <= target:
                best[target] = min(best[target], 1 + best[target - coin])
    return best[amount]


def first_failure(coins, limit):
    """Return the first amount where greedy fails to make an optimal change."""
    coins = tuple(coins)
    for amount in range(1, limit + 1):
        # Rebuild the DP table for each amount for the quadratic F2 experiment.
        optimum = min_coins(amount, coins)
        greedy = greedy_coins(amount, coins)
        if optimum != float("inf") and (sum(greedy) != amount or len(greedy) > optimum):
            return amount
    return None


def huffman_codes(freq):
    """Return a dictionary of Huffman codes built with a min-heap."""
    order = itertools.count()
    heap = [(count, next(order), symbol) for symbol, count in freq.items()]
    heapq.heapify(heap)

    if not heap:
        return {}

    # The counter breaks weight ties without comparing symbols with subtrees.
    while len(heap) > 1:
        left_weight, _, left = heapq.heappop(heap)
        right_weight, _, right = heapq.heappop(heap)
        heapq.heappush(heap, (left_weight + right_weight, next(order), (left, right)))

    codes = {}
    stack = [(heap[0][2], "")]
    while stack:
        node, prefix = stack.pop()
        if isinstance(node, tuple):
            left, right = node
            stack.append((right, prefix + "1"))
            stack.append((left, prefix + "0"))
        else:
            codes[node] = prefix or "0"
    return codes


def select_activities(acts):
    """Return compatible activities selected by earliest finish time."""
    chosen = []
    last_finish = float("-inf")
    for activity in sorted(acts, key=lambda act: act[2]):
        _, start, finish = activity
        if start >= last_finish:
            chosen.append(activity)
            last_finish = finish
    return chosen


def kruskal(vertices, edges):
    """Return the selected edges and total weight using union-find."""
    parent = {vertex: vertex for vertex in vertices}
    size = dict.fromkeys(parent, 1)

    def find(vertex):
        while vertex != parent[vertex]:
            parent[vertex] = parent[parent[vertex]]
            vertex = parent[vertex]
        return vertex

    def edge_key(edge):
        u, v, weight = edge
        return weight, min(u, v), max(u, v)

    tree = []
    total_weight = 0
    for u, v, weight in sorted(edges, key=edge_key):
        root_u, root_v = find(u), find(v)
        if root_u == root_v:
            continue
        if size[root_u] < size[root_v]:
            root_u, root_v = root_v, root_u
        parent[root_v] = root_u
        size[root_u] += size[root_v]
        tree.append((u, v, weight))
        total_weight += weight
        if len(tree) == len(parent) - 1:
            break
    return tree, total_weight


def best_weighted(acts):
    """Return the maximum total value of compatible activities."""
    ordered = sorted(acts, key=lambda act: act[2])
    finishes = [act[2] for act in ordered]
    best = [0] * (len(ordered) + 1)

    for index, (_, start, _, value) in enumerate(ordered):
        # Find how many earlier activities finish by the current start.
        low, high = 0, index
        while low < high:
            middle = (low + high) // 2
            if finishes[middle] <= start:
                low = middle + 1
            else:
                high = middle
        best[index + 1] = max(best[index], value + best[low])

    return best[-1]


if __name__ == "__main__":
    us_coins = [25, 10, 5, 1]
    challenge_coins = [1, 6, 10]
    print("A1", greedy_coins(87, us_coins))
    amount = first_failure(challenge_coins, 100)
    print("A2", amount, greedy_coins(amount, challenge_coins), min_coins(amount, challenge_coins))
    print("A3", [min_coins(a, challenge_coins) for a in range(14)])

    freq = {"P": 35, "Q": 20, "R": 15, "S": 12, "T": 10, "U": 8}
    codes = huffman_codes(freq)
    print("B2", codes, sum(freq[symbol] * len(codes[symbol]) for symbol in freq), "bits")
    print("B3", "".join(codes[symbol] for symbol in "UTSRQPPP"))

    acts = [
        ("A", 1, 3), ("B", 2, 5), ("C", 4, 6), ("D", 6, 7),
        ("E", 5, 8), ("F", 8, 10), ("G", 7, 11), ("H", 9, 12),
        ("I", 10, 13), ("J", 12, 14), ("K", 3, 9), ("L", 13, 15),
    ]
    print("D1", [act[0] for act in select_activities(acts)])

    edges = [
        ("A", "B", 7), ("A", "D", 5), ("B", "C", 8), ("B", "D", 9),
        ("B", "E", 7), ("C", "E", 5), ("D", "E", 15), ("D", "F", 6),
        ("E", "F", 8), ("E", "G", 9), ("F", "G", 11),
    ]
    print("E2", kruskal("ABCDEFG", edges))
    cheaper = [(u, v, 4 if (u, v) == ("D", "E") else weight) for u, v, weight in edges]
    print("E3", kruskal("ABCDEFG", cheaper))

    earliest_finish_example = [("x", 0, 2, 2), ("y", 0, 5, 10), ("z", 2, 5, 3)]
    highest_value_example = [("x", 0, 10, 10), ("y", 0, 4, 6), ("z", 5, 10, 6)]
    print("Bonus earliest finish counterexample", best_weighted(earliest_finish_example))
    print("Bonus highest value counterexample", best_weighted(highest_value_example))

    random.seed(2026)
    for n in (10_000, 100_000, 1_000_000):
        acts = []
        for i in range(n):
            start = random.uniform(0, 1e6)
            acts.append((i, start, start + random.uniform(0.5, 50)))
        started = time.perf_counter()
        select_activities(acts)
        elapsed_ms = (time.perf_counter() - started) * 1000
        print("F2 activities", n, f"{elapsed_ms:.1f} ms")

    for limit in (500, 1_000, 2_000):
        started = time.perf_counter()
        first_failure(us_coins, limit)
        elapsed_ms = (time.perf_counter() - started) * 1000
        print("F2 coins", limit, f"{elapsed_ms:.1f} ms")
