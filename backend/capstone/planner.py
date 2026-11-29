"""Integrates every phase: sort -> knapsack -> Dijkstra -> nearest-neighbour TSP -> full road route."""
import time
from .sorting import merge_sort, parcel_key
from .knapsack import knapsack_dp, knapsack_greedy
from .shortest_path import dijkstra, build_path
from .tsp import nearest_neighbour, two_opt, tour_length

TABLE_LIMIT = 1500   # only return the full DP table for small problems (n * W cells)


def _timed(fn, *a, **k):
    t = time.perf_counter(); r = fn(*a, **k); return r, (time.perf_counter() - t) * 1000


def plan(parcels, graph, depot, capacity, improve=False):
    """Plan one trip. Returns a JSON-friendly dict with every intermediate result and per-step runtimes (ms)."""
    timings = {}
    # Phase 2a: urgent parcels first
    ordered, timings['sort'] = _timed(merge_sort, parcels, parcel_key)
    # Phase 2b: best set of parcels that fits in the van
    kp, timings['knapsack'] = _timed(knapsack_dp, ordered, capacity)
    greedy = knapsack_greedy(ordered, capacity)
    selected = kp['selected']
    stops = sorted({p.destination for p in selected} - {depot})
    # Phase 3a: Dijkstra from the depot and from every stop -> distance matrix + shortest paths between stops
    keys = [depot] + stops
    t = time.perf_counter(); D, prevs = {}, {}
    for s in keys:
        dist, prevs[s] = dijkstra(graph, s)
        D[s] = {v: dist[v] for v in keys}
    timings['dijkstra'] = (time.perf_counter() - t) * 1000
    unreachable = [s for s in stops if D[depot][s] == float('inf')]
    if unreachable:
        raise ValueError(f'Stops not reachable from the depot: {unreachable}')
    # Phase 3b: order the stops
    order, timings['tsp'] = _timed(nearest_neighbour, D, depot)
    nn_len = tour_length(order, D)
    if improve:
        order = two_opt(order, D)
    length = tour_length(order, D)
    # Expand the tour into the real road path by chaining shortest paths between consecutive stops
    full = [depot]
    for a, b in zip(order, order[1:] + [depot]):
        full += build_path(prevs[a], a, b)[1:]
    total_ms = sum(timings.values())
    return {
        'depot': depot, 'capacity': capacity,
        'sorted_parcels': [p.to_dict() for p in ordered],
        'knapsack': {'selected': [p.to_dict() for p in selected], 'total_value': kp['total_value'], 'total_weight': kp['total_weight'],
                     'greedy_value': greedy['total_value'],
                     'table': kp['table'] if (len(ordered) + 1) * (capacity + 1) <= TABLE_LIMIT else None},
        'stops': stops, 'distance_matrix': {str(a): {str(b): D[a][b] for b in keys} for a in keys},
        'tour': order, 'tour_length': round(length, 2), 'nn_length': round(nn_len, 2),
        'road_path': full, 'timings_ms': {k: round(v, 4) for k, v in timings.items()} | {'total': round(total_ms, 4)},
    }
