"""Fixed, non-executable-input algorithm benchmark; no automatic scientific acceptance."""
import hashlib
import heapq
import json
import random
from collections import Counter


def _validate(n, edges, source):
    if type(n) is not int or not 1 <= n <= 128 or type(source) is not int or not 0 <= source < n:
        raise ValueError('invalid graph size or source')
    if not isinstance(edges, (list, tuple)) or len(edges) > 8192:
        raise ValueError('invalid edge list')
    for edge in edges:
        if not isinstance(edge, (list, tuple)) or len(edge) != 3:
            raise ValueError('invalid edge')
        u, v, w = edge
        if any(type(x) is not int for x in edge) or not (0 <= u < n and 0 <= v < n and 0 <= w <= 1000000):
            raise ValueError('expected bounded nonnegative integer graph')


def bellman_ford(n, edges, source):
    _validate(n, edges, source)
    d = [None] * n
    d[source] = 0
    visits = 0
    for _ in range(n - 1):
        changed = False
        for u, v, w in edges:
            visits += 1
            if d[u] is not None and (d[v] is None or d[u] + w < d[v]):
                d[v] = d[u] + w
                changed = True
        if not changed:
            break
    return d, visits


def dijkstra(n, edges, source):
    _validate(n, edges, source)
    graph = [[] for _ in range(n)]
    for u, v, w in edges:
        graph[u].append((v, w))
    d = [None] * n
    d[source] = 0
    heap = [(0, source)]
    visits = 0
    while heap:
        dist, u = heapq.heappop(heap)
        if dist != d[u]:
            continue
        for v, w in graph[u]:
            visits += 1
            alt = dist + w
            if d[v] is None or alt < d[v]:
                d[v] = alt
                heapq.heappush(heap, (alt, v))
    return d, visits


def oracle(n, edges, source):
    _validate(n, edges, source)
    matrix = [[None] * n for _ in range(n)]
    for i in range(n):
        matrix[i][i] = 0
    for u, v, w in edges:
        if matrix[u][v] is None or w < matrix[u][v]:
            matrix[u][v] = w
    for k in range(n):
        for i in range(n):
            a = matrix[i][k]
            if a is None:
                continue
            for j in range(n):
                b = matrix[k][j]
                if b is not None and (matrix[i][j] is None or a + b < matrix[i][j]):
                    matrix[i][j] = a + b
    return matrix[source]


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def run_benchmark():
    cases = [('singleton', 1, [], 0), ('disconnected', 5, [(0, 1, 0), (3, 4, 2)], 0),
             ('parallel', 4, [(0, 1, 8), (0, 1, 2), (1, 2, 0), (2, 1, 0), (0, 2, 2)], 0)]
    for seed in range(24):
        rng = random.Random(seed)
        n = 12 + seed % 9
        edges = [(u, v, rng.randrange(21)) for u in range(n) for v in range(n)
                 if u != v and rng.random() < (.08 if seed % 2 else .35)]
        rng.shuffle(edges)
        cases.append((f'seed-{seed}', n, edges, seed % n))
    rows = []
    for name, n, edges, source in cases:
        baseline, b = bellman_ford(n, edges, source)
        candidate, c = dijkstra(n, edges, source)
        reference = oracle(n, edges, source)
        rows.append({'case': name, 'input_sha256': digest([n, edges, source]), 'correct': baseline == candidate == reference,
                     'result_sha256': digest(candidate), 'baseline_edge_visits': b, 'candidate_edge_visits': c})
    totals = Counter()
    for row in rows:
        for key in ('baseline_edge_visits', 'candidate_edge_visits'):
            totals[key] += row[key]
    b, c = totals['baseline_edge_visits'], totals['candidate_edge_visits']
    report = {'schema': 'laap.foundry.graph.v1', 'status': 'supported_on_fixed_suite' if all(r['correct'] for r in rows) and c < b else 'not_supported',
              'scope': 'fixed synthetic nonnegative integer graphs; not a formal proof or measured runtime improvement',
              'baseline': 'Bellman-Ford', 'candidate': 'Dijkstra', 'oracle': 'Floyd-Warshall',
              'metric': 'edge visits during relaxation only; excludes adjacency build and heap costs',
              'rows': rows, 'totals': dict(totals), 'relative_edge_visit_reduction': (b-c)/b if b else 0.0,
              'review_required': True}
    return {'report': report, 'report_sha256': digest(report)}


if __name__ == '__main__':
    print(json.dumps(run_benchmark(), indent=2))
