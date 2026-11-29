# Mini-Courier Planner: Capstone Report

**Course:** Design & Analysis of Algorithms (ETCCDA302), K.R. Mangalam University
**Student:** ______________  **Roll no.:** ______________  **Faculty:** Dr. Shweta Agarwal

The prototype takes a list of parcels and a road network and produces (1) a prioritised parcel list, (2) the best set of parcels for one van trip, and (3) an ordered delivery route with its length. All algorithms are written from scratch in Python (standard library only) in `backend/capstone/`. The same code runs from the command line and from the **Capstone Planner** page of the Fleetly web app.

---

## Phase 1: Problem design and planning

**Problem.** A van leaves a depot with limited capacity. Many parcels are waiting, each with a weight, a priority and a deadline. Which parcels should go on today's trip, and in what order should the drops be visited?

**Data design** (`capstone/models.py`)

| Item | Fields |
|---|---|
| Parcel | `id`, `weight` (integer kg), `priority` (1 low to 5 urgent), `deadline` (days from today), `destination` (graph node) |
| Parcel value | `priority × 10 + max(0, 8 − deadline) × 2`, so urgent and near-deadline parcels are worth more |
| Road graph | Undirected, weighted (km). Stored as an **adjacency list** `{node: [(neighbour, km), ...]}` (O(V+E) space, suited to sparse road maps) |
| Van | One depot node and a capacity in kg |

Datasets are JSON (`capstone/data/small.json`): `depot`, `capacity`, `graph.nodes` (id, x, y), `graph.edges` (u, v, w), `parcels`.

**Pipeline and algorithm choice**

```
parcels ──► Merge sort ──► 0/1 Knapsack (DP) ──► Dijkstra from depot + each stop ──► Nearest-neighbour TSP ──► road route
            (priority)     (what fits the van)    (distance between stops)           (order of the stops)       (stitched paths)
```

| Step | Algorithm | Why this one |
|---|---|---|
| Prioritise | **Merge sort** on key (deadline, −priority, id) | O(n log n) in *every* case, unlike quick sort (O(n²) worst case). Stable, so ties keep their order. |
| Choose parcels | **0/1 knapsack, dynamic programming** | A parcel is loaded whole or not at all. Greedy can be wrong, DP is exact. |
| Shortest paths | **Dijkstra with a binary heap** | Road distances are non-negative. O((V+E) log V). |
| Delivery order | **Nearest-neighbour TSP heuristic** (+ optional 2-opt) | TSP is NP-hard, so exact search is impossible for many stops. NN is O(k²) and simple. |

---

## Phase 2: Package prioritisation and box filling

**Sorting** (`sorting.py`). `merge_sort(items, key)` splits the list in half, sorts each half recursively, and merges. T(n) = 2T(n/2) + O(n) = O(n log n), extra space O(n). Insertion sort and quick sort are also implemented, only for the benchmark comparison.

**Knapsack DP** (`knapsack.py`). `dp[i][w]` = best value using the first i parcels with limit w.
`dp[i][w] = dp[i-1][w]` if parcel i does not fit, otherwise `max(dp[i-1][w], dp[i-1][w - weight_i] + value_i)`.
The chosen parcels are found by tracing back from `dp[n][W]`: if `dp[i][w] != dp[i-1][w]`, parcel i was taken. Time and space O(n·W).

**Evidence.** On the bundled sample (10 parcels, 50 kg van) the DP loads 5 parcels, weight 49 kg and value 218. The greedy value-per-kg baseline reaches only 210, which shows why DP is needed. The full DP table is displayed on the Capstone Planner page (screenshot 2) and printed by the CLI. The DP answer is also checked against brute force over all subsets in the tests.

![Sorted parcels and knapsack table](docs/screenshots/2-sort-and-knapsack.png)

---

## Phase 3: Route maker and graph processing

**Graph.** `Graph` (adjacency list) with `add_edge`, which rejects negative weights.

**Dijkstra** (`shortest_path.py`). Keeps a min-heap of (distance, node). It pops the closest node, skips stale entries, and relaxes each outgoing edge. The planner runs it from the depot and from each stop to build a stop-to-stop distance matrix, and keeps the predecessor arrays to rebuild the real road paths. Floyd–Warshall is implemented only to cross-check Dijkstra in the tests.

**Nearest-neighbour TSP** (`tsp.py`). Start at the depot and repeatedly drive to the closest unvisited stop, then return to the depot. `two_opt` optionally improves the tour by reversing segments. `brute_force` (k ≤ 9) gives the true optimum for measuring approximation quality.

**Output on the sample** (the full CLI trace):

```
== Phase 2a: parcels sorted by deadline, then priority (10 parcels) ==
  P01  deadline D1  priority 4  16 kg  value  54  -> node 1
  P08  deadline D1  priority 3   8 kg  value  44  -> node 3
  P04  deadline D2  priority 5  15 kg  value  62  -> node 4
  P05  deadline D3  priority 2  20 kg  value  30  -> node 5
  P10  deadline D3  priority 1  21 kg  value  20  -> node 1
  P02  deadline D4  priority 5  12 kg  value  58  -> node 2
  P03  deadline D4  priority 3  16 kg  value  38  -> node 3
  P09  deadline D4  priority 3   6 kg  value  38  -> node 2
  P06  deadline D5  priority 1   8 kg  value  16  -> node 6
  P07  deadline D6  priority 5  12 kg  value  54  -> node 7

== Phase 2b: knapsack (capacity 50 kg) ==
  selected 5 parcels: ['P08', 'P04', 'P02', 'P09', 'P06']
  weight 49/50 kg, value 218 (greedy would get 210)

== Phase 3: route (depot = node 0) ==
  stops to visit: [2, 3, 4, 6]
  delivery order: 0 -> 3 -> 2 -> 4 -> 6 -> 0
  full road path: 0 -> 3 -> 2 -> 3 -> 4 -> 5 -> 6 -> 0
  total distance: 273 km (nearest neighbour: 273 km)

== Runtime (ms) ==
  sort=0.0184  knapsack=0.062  dijkstra=0.0272  tsp=0.0191  total=0.1267
```

The delivery order is `0 → 3 → 2 → 4 → 6 → 0` (40 + 36 + 74 + 80 + 43 = 273 km). The road path `0 → 3 → 2 → 3 → 4 → 5 → 6 → 0` shows Dijkstra at work: there is no direct road from stop 2 to stop 4, so the shortest way (74 km) goes back through node 3, and from stop 4 to stop 6 it goes through node 5 (80 km). Stops are therefore connected by real shortest paths, not straight lines.

![Route graph](docs/screenshots/3-route-graph.png)

---

## Phase 4: Performance testing and optimisation

**Method.** Each timing is the best of 2–3 runs, using `time.perf_counter`, on seeded random data (`python -m capstone.run --benchmark --full`). Times are in milliseconds on the machine that produced them, so only the growth trend matters. Raw numbers are in `backend/capstone/results/benchmark.json`.

### sorting
| size | merge | insertion | quick | builtin (Timsort) |
|---|---|---|---|---|
| 100 | 0.2274 | 0.3768 | 0.3682 | 0.0241 |
| 500 | 1.6132 | 9.7995 | 2.2101 | 0.1529 |
| 1000 | 2.9602 | 19.1037 | 2.4467 | 0.1896 |
| 2000 | 3.4007 | 77.7442 | 5.3171 | 0.3971 |
| 4000 | 7.6831 | 331.9639 | 11.2341 | 0.831 |
| 8000 | 16.4307 | — | 27.0714 | 1.9966 |

### knapsack
| size | DP (optimal) | Greedy (approx.) |
|---|---|---|
| 20 | 0.484 | 0.0053 |
| 50 | 1.2096 | 0.0091 |
| 100 | 2.3444 | 0.0156 |
| 200 | 4.822 | 0.0311 |
| 400 | 9.9068 | 0.0648 |

### dijkstra
| size | Dijkstra (1 source) |
|---|---|
| 100 | 0.0571 |
| 200 | 0.1239 |
| 400 | 0.3074 |
| 800 | 0.6635 |
| 1600 | 2.1175 |
| 3200 | 3.3842 |

### tsp
| size | Nearest neighbour | NN + 2-opt |
|---|---|---|
| 5 | 0.0019 | 0.0263 |
| 7 | 0.0026 | 0.0243 |
| 8 | 0.0031 | 0.0992 |
| 10 | 0.0046 | 0.1904 |
| 20 | 0.0153 | 0.9886 |
| 40 | 0.0567 | 14.3907 |
| 60 | 0.1183 | 35.0729 |

### pipeline
| size | sort | knapsack | dijkstra | tsp |
|---|---|---|---|---|
| 10 | 0.012 | 0.1148 | 0.118 | 0.0072 |
| 50 | 0.0577 | 0.5618 | 0.4927 | 0.0189 |
| 100 | 0.1116 | 1.1188 | 0.89 | 0.0252 |
| 250 | 0.3376 | 2.725 | 3.1016 | 0.0542 |
| 500 | 0.6872 | 5.7223 | 7.9888 | 0.085 |
| 1000 | 1.5429 | 11.8766 | 25.3949 | 0.2591 |


**Charts** (generated with matplotlib, also shown live in the app):

| | |
|---|---|
| ![sorting](docs/charts/sorting.png) | ![knapsack](docs/charts/knapsack.png) |
| ![dijkstra](docs/charts/dijkstra.png) | ![tsp](docs/charts/tsp.png) |
| ![pipeline](docs/charts/pipeline.png) | |

**Observations**

1. **Sorting.** Insertion sort grows roughly 4× when n doubles (quadratic): 77.7 ms at 2,000 and 332 ms at 4,000. Merge sort roughly doubles (n log n): 3.4 ms and 7.7 ms. At 4,000 parcels merge sort is about 43× faster. Python's built-in `sorted` (Timsort in C) is faster than my pure-Python merge sort, as expected: the algorithm is the same class but the implementation is compiled.
2. **Knapsack.** DP time is linear in n for a fixed capacity (0.48 ms at 20 parcels, 9.9 ms at 400). Greedy is roughly 90–150× faster but gave a lower value in 3 of 5 tests (e.g. 1818 vs 1800 at n=100, 3516 vs 3506 at n=400). It is a trade of speed against exactness.
3. **Dijkstra.** From 100 to 3,200 nodes the edge count grows about 29× (267 to 7,703) and the time about 59× (0.06 ms to 3.4 ms). That is slightly faster than linear, as O((V+E) log V) predicts (the log V factor plus cache effects); it is far below quadratic.
4. **TSP.** Nearest neighbour was within 4.9% of the optimum on the 8-stop test (ratio 1.049; exact for 5 and 7 stops). On 20 and 40 random stops, 2-opt shortened the tour by 3% and 18% (464.65 to 449.12, and 646.43 to 528.05) but took far longer (35 ms vs 0.12 ms at 60 stops). On the 1,000-parcel, 300-node dataset (`docs/large_output.txt`), NN produced 1361 km and 2-opt 1102 km, a 19% saving.
5. **Whole pipeline.** At 1,000 parcels the total is about 40 ms; Dijkstra and knapsack take almost all of it, sorting and TSP very little.

**Correctness evidence.** `pytest backend/tests` runs 25 tests including:

- all sorters equal Python's `sorted` on 20 random inputs; merge sort stability;
- DP equals brute force on 25 random instances (n ≤ 11) and the trace-back value is consistent;
- greedy never beats DP;
- Dijkstra equals Floyd–Warshall on random graphs and matches a hand-solved example; unreachable nodes and negative edges are handled;
- NN tours are valid and never shorter than the brute-force optimum; 2-opt never lengthens a tour;
- the stitched road path length equals the reported tour length; a 1,000-parcel run completes.

**Suggested optimisations**

- Knapsack: keep only two DP rows when the table is not needed (O(W) space), or scale weights to shrink W.
- Dijkstra: stop early once all stops are settled, or use a multi-target search; precompute all-pairs distances once for a fixed road map.
- TSP: use 2-opt or Or-opt as a standard post-step (about 19% shorter routes on the large test), or Christofides for a proven 1.5 factor on metric inputs.
- Several trips: after one van is full, repeat the knapsack on the remaining parcels.
- Time windows and real distances (OSRM, which Fleetly's separate Route Planner already uses) would make the route realistic.

---

## Phase 5: Demonstration and how to run

**Command line** (from `backend/`):

```
pip install -r requirements.txt
python -m capstone.run                          # trace on the sample dataset
python -m capstone.run --generate 1000 300 --capacity 200 --improve
python -m capstone.run --dataset capstone/data/small.json --capacity 60
python -m capstone.run --benchmark --full       # re-create charts and benchmark.json
python -m pytest tests                          # 25 tests
```

**Web app.** Run `run.bat` (Windows) or the manual steps in `README.md`, sign in (`admin` / `admin123`) and open **Capstone Planner**. Choose the sample, a generated dataset, or upload your own JSON. The page shows the pipeline with per-step times, the sorted list and DP table, the route on the graph, and the runtime charts.

![Controls](docs/screenshots/1-controls.png)
![Large generated route](docs/screenshots/4-route-generated.png)
![Runtime charts](docs/screenshots/5-runtime-charts.png)

**Limitations (honest summary).** One van and one trip; weights are whole kg; distances come from the supplied graph, not live roads; nearest neighbour gives no optimality guarantee; the web benchmark uses smaller sizes than the `--full` run used for the tables.

---

## Viva cheat-sheet

| Algorithm | Time | Space | One-line reason |
|---|---|---|---|
| Merge sort | O(n log n) all cases | O(n) | Stable, no bad inputs |
| Insertion sort | O(n²), best O(n) | O(1) | Only good for tiny/sorted input |
| Quick sort (randomised, 3-way) | O(n log n) expected, O(n²) worst | O(n) here (partitions are new lists) | Fast in practice, not stable |
| Knapsack DP | O(n·W) | O(n·W) | Pseudo-polynomial: depends on the *value* of W |
| Knapsack greedy | O(n log n) | O(n) | Approximation, can be suboptimal |
| Dijkstra (heap) | O((V+E) log V) | O(V) | No negative edges |
| Nearest neighbour | O(k²) | O(k) | Heuristic for NP-hard TSP |
| 2-opt | O(k²) moves per pass, each re-measured in O(k), so O(k³) per pass here | O(k) | Local search improvement |
| Brute-force TSP | O(k!) | O(k) | Only to measure NN quality |

Likely questions: *Why is DP pseudo-polynomial? Why merge sort rather than quick sort? Why can't Dijkstra handle negative edges? Trace the DP table for a 3-parcel input. When does nearest neighbour fail? What changes if two parcels go to the same node?* (They share one stop: the planner de-duplicates destinations.)
