"""Phase 4 - runtime measurements of each algorithm on growing input sizes.

Each timing is the best of `repeat` runs (least noisy). Results are plain dicts so they can be charted by
matplotlib (static PNGs, see make_charts) or by the Fleetly web page.
"""
import time, random, math
from .datasets import generate
from .models import Parcel
from .sorting import SORTERS, parcel_key
from .knapsack import knapsack_dp, knapsack_greedy
from .shortest_path import dijkstra
from .tsp import nearest_neighbour, two_opt, brute_force, tour_length
from .planner import plan

QUICK = dict(sort=[100, 200, 400, 800, 1600], knap=[20, 50, 100, 200], knap_w=100, dijk=[50, 100, 200, 400, 800],
             tsp=[5, 7, 8, 10, 20, 40], pipe=[10, 50, 100, 200, 400], insertion_max=1600)
FULL = dict(sort=[100, 500, 1000, 2000, 4000, 8000], knap=[20, 50, 100, 200, 400], knap_w=200, dijk=[100, 200, 400, 800, 1600, 3200],
            tsp=[5, 7, 8, 10, 20, 40, 60], pipe=[10, 50, 100, 250, 500, 1000], insertion_max=4000)


def best_ms(fn, repeat=3):
    best = float('inf')
    for _ in range(repeat):
        t = time.perf_counter(); fn(); best = min(best, time.perf_counter() - t)
    return round(best * 1000, 4)


def random_parcels(n, seed=7, nodes=20):
    r = random.Random(seed)
    return [Parcel(f'P{i:05d}', r.randint(1, 20), r.randint(1, 5), r.randint(1, 7), r.randrange(1, nodes)) for i in range(n)]


def bench_sorting(sizes, insertion_max):
    out = {'sizes': sizes, 'series': {k: [] for k in SORTERS}}
    for n in sizes:
        ps = random_parcels(n)
        for name, fn in SORTERS.items():
            out['series'][name].append(None if name == 'insertion' and n > insertion_max else best_ms(lambda: fn(ps, parcel_key), 2))
    return out


def bench_knapsack(sizes, capacity):
    out = {'sizes': sizes, 'capacity': capacity, 'series': {'DP (optimal)': [], 'Greedy (approx.)': []}, 'value': {'DP (optimal)': [], 'Greedy (approx.)': []}}
    for n in sizes:
        ps = random_parcels(n)
        out['series']['DP (optimal)'].append(best_ms(lambda: knapsack_dp(ps, capacity), 2))
        out['series']['Greedy (approx.)'].append(best_ms(lambda: knapsack_greedy(ps, capacity), 2))
        out['value']['DP (optimal)'].append(knapsack_dp(ps, capacity)['total_value'])
        out['value']['Greedy (approx.)'].append(knapsack_greedy(ps, capacity)['total_value'])
    return out


def bench_dijkstra(sizes):
    out = {'sizes': sizes, 'edges': [], 'series': {'Dijkstra (1 source)': []}}
    for n in sizes:
        _, g = generate(0, n); out['edges'].append(len(g.edges))
        out['series']['Dijkstra (1 source)'].append(best_ms(lambda: dijkstra(g, 0)))
    return out


def bench_tsp(sizes):
    """Nearest neighbour vs 2-opt on k random points; brute force + approximation ratio when k <= 8."""
    out = {'sizes': sizes, 'series': {'Nearest neighbour': [], 'NN + 2-opt': []}, 'length': {'Nearest neighbour': [], 'NN + 2-opt': []}, 'optimal_ratio': {}}
    for k in sizes:
        r = random.Random(k); pts = [(r.random() * 100, r.random() * 100) for _ in range(k)]
        D = {i: {j: math.dist(pts[i], pts[j]) for j in range(k)} for i in range(k)}
        out['series']['Nearest neighbour'].append(best_ms(lambda: nearest_neighbour(D, 0)))
        nn = nearest_neighbour(D, 0)
        out['series']['NN + 2-opt'].append(best_ms(lambda: two_opt(nn, D), 1))
        out['length']['Nearest neighbour'].append(round(tour_length(nn, D), 2)); out['length']['NN + 2-opt'].append(round(tour_length(two_opt(nn, D), D), 2))
        if k <= 8:
            out['optimal_ratio'][k] = round(tour_length(nn, D) / tour_length(brute_force(D, 0), D), 3)
    return out


def bench_pipeline(sizes):
    """Per-step runtime of the whole planner as the number of parcels grows (graph has n/2+20 nodes)."""
    out = {'sizes': sizes, 'series': {'sort': [], 'knapsack': [], 'dijkstra': [], 'tsp': []}}
    for n in sizes:
        ps, g = generate(n, n // 2 + 20)
        t = plan(ps, g, 0, 100)['timings_ms']
        for k in out['series']: out['series'][k].append(t[k])
    return out


def run_all(cfg=QUICK):
    return {'sorting': bench_sorting(cfg['sort'], cfg['insertion_max']), 'knapsack': bench_knapsack(cfg['knap'], cfg['knap_w']),
            'dijkstra': bench_dijkstra(cfg['dijk']), 'tsp': bench_tsp(cfg['tsp']), 'pipeline': bench_pipeline(cfg['pipe'])}


def make_charts(results, outdir):
    """Save one PNG per benchmark with matplotlib."""
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from pathlib import Path
    Path(outdir).mkdir(parents=True, exist_ok=True)
    titles = {'sorting': ('Sorting parcels', 'number of parcels'), 'knapsack': ('Packing: knapsack DP vs greedy', 'number of parcels'),
              'dijkstra': ('Dijkstra from one source', 'number of road nodes'), 'tsp': ('Stop ordering: nearest neighbour vs 2-opt', 'number of stops'),
              'pipeline': ('Whole planner, time per step', 'number of parcels')}
    files = []
    for key, (title, xl) in titles.items():
        r = results[key]; fig, ax = plt.subplots(figsize=(7, 4.2))
        for name, ys in r['series'].items():
            pts = [(x, y) for x, y in zip(r['sizes'], ys) if y is not None]
            ax.plot(*zip(*pts), marker='o', label=name)
        ax.set_title(title); ax.set_xlabel(xl); ax.set_ylabel('runtime (ms)'); ax.grid(alpha=.3); ax.legend()
        if key in ('sorting', 'pipeline', 'dijkstra'): ax.set_yscale('log')
        fig.tight_layout(); f = Path(outdir) / f'{key}.png'; fig.savefig(f, dpi=140); plt.close(fig); files.append(str(f))
    return files
