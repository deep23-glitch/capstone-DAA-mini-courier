"""Sample and generated datasets (Phase 4 testing). Seeded so results are reproducible."""
import json, math, random
from pathlib import Path
from .models import Parcel, Graph

DATA_DIR = Path(__file__).parent / 'data'


def generate(n_parcels, n_nodes, seed=1):
    """Random connected road network: nodes on a 100x100 map, each joined to its 3 nearest neighbours,
    plus a spanning chain so the graph is always connected. Edge weight = Euclidean distance (km)."""
    rng = random.Random(seed)
    coords = {i: (rng.randint(0, 100), rng.randint(0, 100)) for i in range(n_nodes)}
    dist = lambda a, b: round(math.dist(coords[a], coords[b]), 2) or 0.01
    g = Graph(coords)
    for i in range(n_nodes): g.adj.setdefault(i, [])
    seen = set()
    def link(a, b):
        if a != b and (min(a, b), max(a, b)) not in seen:
            seen.add((min(a, b), max(a, b))); g.add_edge(a, b, dist(a, b))
    for a in range(n_nodes):
        for b in sorted(range(n_nodes), key=lambda b: dist(a, b))[1:4]: link(a, b)
    # connectivity guarantee: chain the nodes in x-order
    order = sorted(range(n_nodes), key=lambda i: coords[i])
    for a, b in zip(order, order[1:]): link(a, b)
    parcels = [Parcel(f'P{i + 1:04d}', rng.randint(1, 20), rng.randint(1, 5), rng.randint(1, 7), rng.randrange(1, n_nodes) if n_nodes > 1 else 0) for i in range(n_parcels)]
    return parcels, g


def load(path):
    d = json.loads(Path(path).read_text())
    return [Parcel(**p) for p in d['parcels']], Graph.from_dict(d['graph']), d.get('depot', 0), d.get('capacity', 50)


def sample():
    return load(DATA_DIR / 'small.json')
