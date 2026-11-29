"""Phase 2b - choosing which parcels go on ONE trip: the 0/1 knapsack problem.

A van holds at most `capacity` kg. Each parcel is taken whole or left behind (0/1). We maximise the total
parcel 'value' (priority + urgency) subject to the weight limit.

Dynamic programming:  dp[i][w] = best value using the first i parcels with weight limit w
    dp[i][w] = dp[i-1][w]                                   if weight_i > w          (cannot fit)
             = max(dp[i-1][w], dp[i-1][w-weight_i] + value_i)  otherwise            (skip or take)
Time O(n*W), space O(n*W) (the full table is kept so the chosen parcels can be traced back).
"""
from itertools import combinations


def knapsack_dp(parcels, capacity):
    """Return dict(selected, total_value, total_weight, table). `table[i][w]` is the DP table."""
    n = len(parcels)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        p = parcels[i - 1]
        for w in range(capacity + 1):
            dp[i][w] = dp[i - 1][w]
            if p.weight <= w:
                dp[i][w] = max(dp[i][w], dp[i - 1][w - p.weight] + p.value)
    # Trace back: if the value changed between row i-1 and i, parcel i was taken.
    chosen, w = [], capacity
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i - 1][w]:
            chosen.append(parcels[i - 1]); w -= parcels[i - 1].weight
    chosen.reverse()
    return {'selected': chosen, 'total_value': dp[n][capacity], 'total_weight': sum(p.weight for p in chosen), 'table': dp}


def knapsack_greedy(parcels, capacity):
    """Approximation baseline: take best value/weight ratio first. O(n log n), fast but NOT always optimal."""
    chosen, used = [], 0
    for p in sorted(parcels, key=lambda p: p.value / p.weight, reverse=True):
        if used + p.weight <= capacity:
            chosen.append(p); used += p.weight
    return {'selected': chosen, 'total_value': sum(p.value for p in chosen), 'total_weight': used}


def knapsack_bruteforce(parcels, capacity):
    """Try every subset, O(2^n). Only used in tests to prove the DP answer is optimal (n <= ~15)."""
    best = 0
    for r in range(len(parcels) + 1):
        for combo in combinations(parcels, r):
            if sum(p.weight for p in combo) <= capacity:
                best = max(best, sum(p.value for p in combo))
    return best
