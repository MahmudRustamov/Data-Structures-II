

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


def dfs(graph, start):
    stack = [start]
    visited = set()
    order = []

    while stack:
        node = stack.pop()

        if node in visited:
            continue

        visited.add(node)
        order.append(node)

        for neighbour in sorted(graph[node], reverse=True):
            if neighbour not in visited:
                stack.append(neighbour)

    return order


def recursive_dfs(graph, start):
    visited = set()
    order = []

    def visit(node):
        visited.add(node)
        order.append(node)

        for neighbour in sorted(graph[node]):
            if neighbour not in visited:
                visit(neighbour)

    visit(start)
    return order


def connected_components(graph):
    visited = set()
    components = []

    for node in sorted(graph):
        if node not in visited:
            component = dfs(graph, node)
            visited.update(component)
            components.append(sorted(component))

    return components


def has_cycle(graph):
    visited = set()

    def check(node, parent):
        visited.add(node)

        for neighbour in sorted(graph[node]):
            if neighbour not in visited:
                if check(neighbour, node):
                    return True
            elif neighbour != parent:
                return True

        return False

    for node in sorted(graph):
        if node not in visited:
            if check(node, None):
                return True

    return False


tree = {
    "A": ["B", "C"],
    "B": ["A", "D"],
    "C": ["A"],
    "D": ["B"]
}


print("DFS order from S :", " ".join(dfs(graph, "S")))

print("Recursive DFS    :",
      " ".join(recursive_dfs(graph, "S")))

components = connected_components(graph)

print("Components       :", len(components))

components.sort(key=lambda c: "S" not in c)

for i, component in enumerate(components, 1):
    if "S" in component:
        component = ["S"] + sorted(set(component) - {"S"})
    print(f" #{i} :", " ".join(component))

print("Has cycle (G1)   :", has_cycle(graph))
print("Has cycle (tree) :", has_cycle(tree))
