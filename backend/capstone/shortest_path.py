"""Phase 3a - Dijkstra's single-source shortest paths.

Uses a binary min-heap (heapq): O((V + E) log V) time, O(V) extra space. Requires non-negative weights.
"""
import heapq

INF = float('inf')


def dijkstra(graph, source):
    """Return (dist, prev). dist[v] = shortest distance source->v; prev[v] = node before v on that path."""
    dist = {n: INF for n in graph.adj}
    prev = {}
    dist[source] = 0
    heap = [(0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue                      # stale heap entry: a shorter path to u was already found
        for v, w in graph.adj[u]:
            nd = d + w
            if nd < dist[v]:              # relax edge (u, v)
                dist[v] = nd; prev[v] = u
                heapq.heappush(heap, (nd, v))
    return dist, prev


def build_path(prev, source, target):
    """Walk the predecessor chain backwards from target to source."""
    path = [target]
    while path[-1] != source:
        if path[-1] not in prev:
            return None                   # unreachable
        path.append(prev[path[-1]])
    return path[::-1]


def floyd_warshall(graph):
    """O(V^3) all-pairs shortest paths. Used only as an independent check of Dijkstra in the tests."""
    nodes = graph.nodes
    d = {u: {v: (0 if u == v else INF) for v in nodes} for u in nodes}
    for u in nodes:
        for v, w in graph.adj[u]:
            d[u][v] = min(d[u][v], w)
    for k in nodes:
        for i in nodes:
            for j in nodes:
                if d[i][k] + d[k][j] < d[i][j]:
                    d[i][j] = d[i][k] + d[k][j]
    return d
