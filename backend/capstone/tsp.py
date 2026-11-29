"""Phase 3b - delivery order: the Travelling Salesman Problem (TSP) is NP-hard, so we approximate.

Nearest-neighbour heuristic: from the current stop always drive to the closest unvisited stop, then return to
the depot. O(k^2) for k stops. Not optimal (can be much worse in the worst case) but fast and simple.
2-opt (optional improvement) repeatedly reverses a segment of the tour if that shortens it.
Brute force tries all (k-1)! orders and is used only for small k to measure how close the approximation gets.
"""
from itertools import permutations


def tour_length(order, D):
    """Length of the closed tour order[0] -> ... -> order[-1] -> order[0] using distance matrix D."""
    return sum(D[order[i]][order[(i + 1) % len(order)]] for i in range(len(order)))


def nearest_neighbour(D, start):
    """Return the visiting order (starting at `start`) of all nodes in D. D: {a: {b: dist}}."""
    unvisited = set(D) - {start}
    order = [start]
    while unvisited:
        nxt = min(unvisited, key=lambda v: (D[order[-1]][v], v))   # (distance, id) -> deterministic ties
        order.append(nxt); unvisited.remove(nxt)
    return order


def two_opt(order, D):
    """Improve a tour by reversing segments while that reduces the length. Keeps order[0] (the depot) fixed."""
    best = list(order)
    improved = True
    while improved:
        improved = False
        for i in range(1, len(best) - 1):
            for j in range(i + 1, len(best)):
                cand = best[:i] + best[i:j + 1][::-1] + best[j + 1:]
                if tour_length(cand, D) < tour_length(best, D) - 1e-9:
                    best, improved = cand, True
    return best


def brute_force(D, start):
    """Optimal tour by checking every permutation: O(k!) - only for k <= 9 or so."""
    others = [v for v in D if v != start]
    best = min(permutations(others), key=lambda p: tour_length([start, *p], D))
    return [start, *best]
