
from collections import deque

# Graph G1 - adjacency list
graph = {
    "S": ["A", "B"],
    "A": ["C", "D", "S"],
    "B": ["D", "E", "S"],
    "C": ["A", "F"],
    "D": ["A", "B", "F"],
    "E": ["B", "G"],
    "F": ["C", "D", "H"],
    "G": ["E", "H"],
    "H": ["F", "G", "T"],
    "T": ["H"],
    "X": ["Y", "Z"],
    "Y": ["X", "Z"],
    "Z": ["X", "Y"]
}


def bfs(graph, start):
    # FIFO queue: first in, first out
    queue = deque([start])
    visited = {start}
    level = {start: 0}
    parent = {start: None}
    order = []

    while queue:
        node = queue.popleft()
        order.append(node)

        for neighbor in sorted(graph[node]):
            if neighbor not in visited:
                visited.add(neighbor)
                level[neighbor] = level[node] + 1
                parent[neighbor] = node
                queue.append(neighbor)

    return order, level, parent


def shortest_path(parent, target):
    if target not in parent:
        return None

    path = []
    current = target

    while current is not None:
        path.append(current)
        current = parent[current]

    return path[::-1]


order, levels, parents = bfs(graph, "S")
path = shortest_path(parents, "T")

unreached = sorted(set(graph) - set(order))

print("Visit order :", " ".join(order))
print("Levels    :", " ".join(
    f"{node}={levels[node]}" for node in order
))
print("Path S -> T :", " ".join(path),
      f"({len(path) - 1} edges)")
print("Unreached :", " ".join(unreached))
