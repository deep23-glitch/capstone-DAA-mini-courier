"""Correctness tests for the capstone algorithms (compared against brute force / independent algorithms)."""
import os, sys, random, math, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from capstone.models import Parcel, Graph
from capstone.sorting import merge_sort, insertion_sort, quick_sort, parcel_key
from capstone.knapsack import knapsack_dp, knapsack_greedy, knapsack_bruteforce
from capstone.shortest_path import dijkstra, build_path, floyd_warshall, INF
from capstone.tsp import nearest_neighbour, two_opt, brute_force, tour_length
from capstone.datasets import generate, sample
from capstone.planner import plan


def rand_parcels(n, seed):
    r = random.Random(seed)
    return [Parcel(f'P{i}', r.randint(1, 15), r.randint(1, 5), r.randint(1, 7), r.randint(1, 5)) for i in range(n)]


class SortingTests(unittest.TestCase):
    def test_all_sorters_match_builtin(self):
        for seed in range(20):
            ps = rand_parcels(random.Random(seed).randint(0, 60), seed)
            expect = sorted(ps, key=parcel_key)
            for f in (merge_sort, insertion_sort, quick_sort):
                self.assertEqual(f(ps, parcel_key), expect, f.__name__)
    def test_merge_sort_is_stable(self):
        items = [(1, 'a'), (0, 'b'), (1, 'c'), (0, 'd'), (1, 'e')]
        self.assertEqual(merge_sort(items, key=lambda x: x[0]), [(0, 'b'), (0, 'd'), (1, 'a'), (1, 'c'), (1, 'e')])
    def test_edge_cases(self):
        self.assertEqual(merge_sort([]), []); self.assertEqual(merge_sort([5]), [5])
        self.assertEqual(merge_sort([3, 3, 3]), [3, 3, 3])


class KnapsackTests(unittest.TestCase):
    def test_dp_is_optimal_vs_bruteforce(self):
        for seed in range(25):
            ps = rand_parcels(random.Random(seed).randint(1, 11), seed); cap = random.Random(seed + 99).randint(5, 60)
            r = knapsack_dp(ps, cap)
            self.assertEqual(r['total_value'], knapsack_bruteforce(ps, cap))
            self.assertLessEqual(r['total_weight'], cap)
            self.assertEqual(sum(p.value for p in r['selected']), r['total_value'])   # trace-back is consistent
    def test_greedy_never_beats_dp(self):
        for seed in range(25):
            ps = rand_parcels(30, seed); self.assertLessEqual(knapsack_greedy(ps, 50)['total_value'], knapsack_dp(ps, 50)['total_value'])
    def test_edge_cases(self):
        self.assertEqual(knapsack_dp([], 10)['selected'], [])
        self.assertEqual(knapsack_dp(rand_parcels(5, 1), 0)['total_value'], 0)
        heavy = [Parcel('X', 100, 5, 1, 1)]; self.assertEqual(knapsack_dp(heavy, 50)['selected'], [])


class GraphTests(unittest.TestCase):
    def test_known_graph(self):
        g = Graph()
        for u, v, w in [(0, 1, 4), (0, 2, 1), (2, 1, 2), (1, 3, 1), (2, 3, 5)]: g.add_edge(u, v, w)
        dist, prev = dijkstra(g, 0)
        self.assertEqual(dist, {0: 0, 1: 3, 2: 1, 3: 4}); self.assertEqual(build_path(prev, 0, 3), [0, 2, 1, 3])
    def test_matches_floyd_warshall(self):
        for seed in range(6):
            _, g = generate(0, 30 + seed, seed); fw = floyd_warshall(g)
            for s in (0, 5, 17):
                dist, _ = dijkstra(g, s)
                for v in g.nodes: self.assertAlmostEqual(dist[v], fw[s][v], places=6)
    def test_unreachable_and_negative(self):
        g = Graph(); g.add_edge(0, 1, 1); g.adj[2] = []
        dist, prev = dijkstra(g, 0); self.assertEqual(dist[2], INF); self.assertIsNone(build_path(prev, 0, 2))
        with self.assertRaises(ValueError): g.add_edge(0, 2, -1)


class TspTests(unittest.TestCase):
    def matrix(self, k, seed):
        r = random.Random(seed); pts = [(r.random() * 100, r.random() * 100) for _ in range(k)]
        return {i: {j: math.dist(pts[i], pts[j]) for j in range(k)} for i in range(k)}
    def test_tour_valid_and_bounded_by_optimum(self):
        for seed in range(10):
            D = self.matrix(7, seed); nn = nearest_neighbour(D, 0); opt = brute_force(D, 0)
            self.assertEqual(sorted(nn), list(range(7))); self.assertEqual(nn[0], 0)
            self.assertGreaterEqual(tour_length(nn, D), tour_length(opt, D) - 1e-9)
    def test_two_opt_never_worse(self):
        for seed in range(10):
            D = self.matrix(15, seed); nn = nearest_neighbour(D, 0); better = two_opt(nn, D)
            self.assertLessEqual(tour_length(better, D), tour_length(nn, D) + 1e-9); self.assertEqual(better[0], 0); self.assertEqual(sorted(better), list(range(15)))
    def test_single_node(self):
        self.assertEqual(nearest_neighbour({0: {0: 0}}, 0), [0])


class PlannerTests(unittest.TestCase):
    def test_sample_dataset(self):
        parcels, g, depot, cap = sample(); r = plan(parcels, g, depot, cap)
        self.assertLessEqual(r['knapsack']['total_weight'], cap)
        self.assertGreater(r['knapsack']['total_value'], r['knapsack']['greedy_value'])      # DP beats greedy on the sample
        self.assertEqual(r['road_path'][0], depot); self.assertEqual(r['road_path'][-1], depot)
        for s in r['stops']: self.assertIn(s, r['road_path'])
        self.assertEqual(sorted(r['tour']), sorted([depot] + r['stops']))
        keys = [(p['deadline'], -p['priority']) for p in r['sorted_parcels']]; self.assertEqual(keys, sorted(keys))
    def test_road_path_length_equals_tour_length(self):
        parcels, g = generate(80, 40, 3); r = plan(parcels, g, 0, 100)
        w = {(u, v): d for u, v, d in g.edges} | {(v, u): d for u, v, d in g.edges}
        self.assertAlmostEqual(sum(w[a, b] for a, b in zip(r['road_path'], r['road_path'][1:])), r['tour_length'], places=1)
    def test_large_dataset_runs(self):
        parcels, g = generate(1000, 300, 5); r = plan(parcels, g, 0, 200); self.assertLessEqual(r['knapsack']['total_weight'], 200)


if __name__ == '__main__': unittest.main()
