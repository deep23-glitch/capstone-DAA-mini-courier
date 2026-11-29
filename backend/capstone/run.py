"""Command line entry point.

  python -m capstone.run                       # plan the bundled sample dataset and print a trace
  python -m capstone.run --generate 200 60     # 200 random parcels on a 60-node random road map
  python -m capstone.run --benchmark           # time every algorithm and save charts to capstone/results/
"""
import argparse, json
from pathlib import Path
from .datasets import sample, generate, load
from .planner import plan
from . import benchmark


def main():
    ap = argparse.ArgumentParser(description='Mini-Courier Planner capstone')
    ap.add_argument('--dataset', help='path to a JSON dataset (see capstone/data/small.json)')
    ap.add_argument('--generate', nargs=2, type=int, metavar=('PARCELS', 'NODES'))
    ap.add_argument('--capacity', type=int, default=None, help='van capacity in kg')
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--improve', action='store_true', help='apply 2-opt after nearest neighbour')
    ap.add_argument('--benchmark', action='store_true')
    ap.add_argument('--full', action='store_true', help='use the larger benchmark sizes (slower)')
    a = ap.parse_args()
    if a.benchmark:
        res = benchmark.run_all(benchmark.FULL if a.full else benchmark.QUICK)
        out = Path(__file__).parent / 'results'; out.mkdir(exist_ok=True)
        (out / 'benchmark.json').write_text(json.dumps(res, indent=1))
        print('\n'.join(['saved ' + f for f in benchmark.make_charts(res, out)] + [f'saved {out / "benchmark.json"}']))
        print('NN / optimal tour length ratio (small k):', res['tsp']['optimal_ratio'])
        return
    if a.generate: parcels, graph = generate(a.generate[0], a.generate[1], a.seed); depot, cap = 0, 100
    elif a.dataset: parcels, graph, depot, cap = load(a.dataset)
    else: parcels, graph, depot, cap = sample()
    cap = a.capacity or cap
    r = plan(parcels, graph, depot, cap, a.improve)
    k = r['knapsack']
    print(f'== Phase 2a: parcels sorted by deadline, then priority ({len(parcels)} parcels) ==')
    for p in r['sorted_parcels'][:15]: print(f"  {p['id']}  deadline D{p['deadline']}  priority {p['priority']}  {p['weight']:>2} kg  value {p['value']:>3}  -> node {p['destination']}")
    if len(parcels) > 15: print('  ...')
    print(f'\n== Phase 2b: knapsack (capacity {cap} kg) ==')
    print(f"  selected {len(k['selected'])} parcels: {[p['id'] for p in k['selected']]}")
    print(f"  weight {k['total_weight']}/{cap} kg, value {k['total_value']} (greedy would get {k['greedy_value']})")
    print(f"\n== Phase 3: route (depot = node {depot}) ==")
    print(f"  stops to visit: {r['stops']}\n  delivery order: {' -> '.join(map(str, r['tour'] + [depot]))}")
    print(f"  full road path: {' -> '.join(map(str, r['road_path']))}\n  total distance: {r['tour_length']} km (nearest neighbour: {r['nn_length']} km)")
    print('\n== Runtime (ms) ==\n  ' + '  '.join(f'{k}={v}' for k, v in r['timings_ms'].items()))


if __name__ == '__main__': main()
