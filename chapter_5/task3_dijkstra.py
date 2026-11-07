
import heapq

graph = {
    "Tashkent": {"Samarkand": 3, "Navoi": 5},
    "Samarkand": {"Tashkent": 3, "Navoi": 2, "Qarshi": 4},
    "Navoi": {"Tashkent": 5, "Samarkand": 2, "Bukhara": 2},
    "Qarshi": {"Samarkand": 4, "Bukhara": 3, "Termez": 5},
    "Bukhara": {"Navoi": 2, "Qarshi": 3, "Khiva": 6, "Termez": 8},
    "Termez": {"Qarshi": 5, "Bukhara": 8, "Khiva": 9},
    "Khiva": {"Bukhara": 6, "Termez": 9}
}


def dijkstra(graph, source, trace=False):
    for city in graph:
        for neighbor, weight in graph[city].items():
            if weight < 0:
                raise ValueError(
                    f"Negative edge: {city} - {neighbor} ({weight})"
                )

    dist = {city: float("inf") for city in graph}
    prev = {city: None for city in graph}

    dist[source] = 0
    heap = [(0, source)]
    settled = set()
    settle_order = []
    step = 0

    while heap:
        distance, city = heapq.heappop(heap)

        if city in settled:
            continue

        settled.add(city)
        settle_order.append(city)
        step += 1

        if trace:
            print(f"\nStep {step}: Current = {city}")
            print("Relaxations:")

        for neighbor in sorted(graph[city]):
            if neighbor in settled:
                continue

            weight = graph[city][neighbor]
            new_dist = dist[city] + weight

            if trace:
                print(
                    f"  {dist[city]} + {weight} < "
                    f"{dist[neighbor]} ? "
                    f"{new_dist < dist[neighbor]}"
                )

            if new_dist < dist[neighbor]:
                dist[neighbor] = new_dist
                prev[neighbor] = city
                heapq.heappush(heap, (new_dist, neighbor))

        if trace:
            print(
                f"{'Vertex':<15}"
                f"{'dist':<10}"
                f"{'prev':<15}"
                f"Status"
            )

            for vertex in sorted(graph):
                if vertex == city:
                    status = "current -> settled"
                elif vertex in settled:
                    status = "settled"
                elif dist[vertex] != float("inf"):
                    status = "candidate"
                else:
                    status = "unvisited"

                value = (
                    "INF" if dist[vertex] == float("inf")
                    else str(dist[vertex])
                )

                print(
                    f"{vertex:<15}"
                    f"{value:<10}"
                    f"{str(prev[vertex]):<15}"
                    f"{status}"
                )

    return dist, prev, settle_order


def shortest_path(prev, target):
    path = []
    current = target

    while current is not None:
        path.append(current)
        current = prev[current]

    return path[::-1]


def print_routes(dist, prev):
    print(f"{'To':<15} {'Cost':<10} Cheapest route")

    for city in graph:
        if city == "Tashkent":
            continue

        if dist[city] == float("inf"):
            print(f"{city:<15} {'INF':<10} No path")
        else:
            path = shortest_path(prev, city)
            print(
                f"{city:<15} {dist[city]:<10} "
                + " -> ".join(path)
            )


print("========== ORIGINAL G2 ==========")

dist, prev, order = dijkstra(graph, "Tashkent")

print_routes(dist, prev)
print("\nSettle order:", ", ".join(order))


print("\n========== DIJKSTRA HAND TRACE ==========")

dijkstra(graph, "Tashkent", trace=True)


print("\n========== NEW HIGHWAY ==========")

new_graph = {
    city: neighbors.copy()
    for city, neighbors in graph.items()
}

new_graph["Samarkand"]["Qarshi"] = 1
new_graph["Qarshi"]["Samarkand"] = 1

new_dist, new_prev, new_order = dijkstra(
    new_graph, "Tashkent"
)

print_routes(new_dist, new_prev)

print("\nDistance comparison:")
print(f"{'City':<15} {'Original':<12} {'New':<10}")

for city in graph:
    if city != "Tashkent":
        print(
            f"{city:<15}"
            f"{dist[city]:<12}"
            f"{new_dist[city]:<10}"
        )

print("\nChanged routes:")

for city in graph:
    if city == "Tashkent":
        continue

    old_path = shortest_path(prev, city)
    new_path = shortest_path(new_prev, city)

    if old_path != new_path or dist[city] != new_dist[city]:
        print(f"\n{city}:")
        print("Old:", " -> ".join(old_path), f"({dist[city]} hours)")
        print("New:", " -> ".join(new_path), f"({new_dist[city]} hours)")


print("\n========== NEGATIVE EDGE ==========")

negative_graph = {
    city: neighbors.copy()
    for city, neighbors in graph.items()
}

negative_graph["Navoi"]["Bukhara"] = -4
negative_graph["Bukhara"]["Navoi"] = -4

try:
    dijkstra(negative_graph, "Tashkent")
except ValueError as error:
    print("Rejected:", error)
    print("Dijkstra requires non-negative weights.")
    print("An undirected negative edge creates a negative cycle.")
