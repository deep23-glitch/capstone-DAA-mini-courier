"""Data design (Phase 1): parcels, and the road network as a weighted undirected graph."""
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class Parcel:
    id: str
    weight: int        # kg, integer so it can index the knapsack DP table
    priority: int      # 1 (low) .. 5 (urgent)
    deadline: int      # delivery deadline in days from today (1 = tomorrow)
    destination: int   # node id in the road graph

    @property
    def value(self) -> int:
        """Benefit of loading this parcel on today's trip (used as the knapsack 'value').

        Higher priority and a nearer deadline both make a parcel more valuable to deliver now.
        """
        return self.priority * 10 + max(0, 8 - self.deadline) * 2

    def to_dict(self):
        d = asdict(self); d['value'] = self.value; return d


class Graph:
    """Undirected weighted graph stored as an adjacency list: {node: [(neighbour, distance_km), ...]}.

    Adjacency list uses O(V + E) space, which suits sparse road networks better than an O(V^2) matrix.
    """

    def __init__(self, coords=None):
        self.adj = {}
        self.coords = coords or {}   # optional (x, y) per node, only used for drawing

    def add_edge(self, u, v, w):
        if w < 0:
            raise ValueError('Dijkstra needs non-negative edge weights')
        self.adj.setdefault(u, []).append((v, w))
        self.adj.setdefault(v, []).append((u, w))

    @property
    def nodes(self):
        return sorted(self.adj)

    @property
    def edges(self):
        return [(u, v, w) for u in self.adj for v, w in self.adj[u] if u < v]

    def to_dict(self):
        return {'nodes': [{'id': n, 'x': self.coords.get(n, (0, 0))[0], 'y': self.coords.get(n, (0, 0))[1]} for n in self.nodes],
                'edges': [{'u': u, 'v': v, 'w': w} for u, v, w in self.edges]}

    @staticmethod
    def from_dict(d):
        g = Graph({n['id']: (n.get('x', 0), n.get('y', 0)) for n in d['nodes']})
        for n in d['nodes']: g.adj.setdefault(n['id'], [])
        for e in d['edges']: g.add_edge(e['u'], e['v'], e['w'])
        return g
