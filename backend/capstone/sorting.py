"""Phase 2a - sorting parcels by delivery deadline / priority.

Chosen algorithm: MERGE SORT.
  * O(n log n) in best, average AND worst case (quick sort degrades to O(n^2) on bad pivots).
  * Stable: parcels with equal keys keep their input order, which matters for multi-key sorting.
  * Costs O(n) extra space - acceptable here.
Insertion sort and quick sort are included only so the benchmark can compare them.
"""
import random


def parcel_key(p):
    """Most urgent first: earliest deadline, then highest priority, then id (deterministic ties)."""
    return (p.deadline, -p.priority, p.id)


def merge_sort(items, key=lambda x: x):
    """Stable top-down merge sort. Returns a new list. T(n) = 2T(n/2) + O(n) = O(n log n)."""
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    left, right = merge_sort(items[:mid], key), merge_sort(items[mid:], key)
    out, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        # '<=' takes from the left on ties -> keeps the sort stable
        if key(left[i]) <= key(right[j]):
            out.append(left[i]); i += 1
        else:
            out.append(right[j]); j += 1
    out.extend(left[i:]); out.extend(right[j:])
    return out


def insertion_sort(items, key=lambda x: x):
    """O(n^2) worst/average, O(n) when already sorted. Good for tiny inputs only."""
    a = list(items)
    for i in range(1, len(a)):
        cur, k = a[i], key(a[i])
        j = i - 1
        while j >= 0 and key(a[j]) > k:
            a[j + 1] = a[j]; j -= 1
        a[j + 1] = cur
    return a


def quick_sort(items, key=lambda x: x, seed=0):
    """Randomised quick sort with 3-way partitioning. O(n log n) expected, O(n^2) worst case. Not stable."""
    rng = random.Random(seed)

    def sort(a):
        if len(a) <= 1:
            return a
        pivot = key(a[rng.randrange(len(a))])
        less = [x for x in a if key(x) < pivot]
        equal = [x for x in a if key(x) == pivot]
        more = [x for x in a if key(x) > pivot]
        return sort(less) + equal + sort(more)
    return sort(list(items))


SORTERS = {'merge': merge_sort, 'insertion': insertion_sort, 'quick': quick_sort, 'builtin (Timsort)': lambda a, key=lambda x: x: sorted(a, key=key)}
