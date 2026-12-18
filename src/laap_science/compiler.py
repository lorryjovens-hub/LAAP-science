"""Bounded, explicit structure transfer; not a natural-language or general code compiler."""
from dataclasses import dataclass
from .foundry import bellman_ford, dijkstra, oracle, digest

UNITS = {'network_latency': 'ms', 'spatial_simulation': 'mm', 'workflow_transition': 'cost_points'}


@dataclass(frozen=True)
class GraphTask:
    domain: str
    unit: str
    nodes: tuple[str, ...]
    edges: tuple[tuple[str, str, int], ...]
    source: str
    objective: str = 'single_source_minimum_additive_cost'
    static_additive: bool = True


def compile_task(task: GraphTask) -> dict:
    if not isinstance(task, GraphTask) or type(task.domain) is not str or task.domain not in UNITS:
        raise ValueError('unsupported task domain')
    if task.unit != UNITS[task.domain] or task.objective != 'single_source_minimum_additive_cost' or task.static_additive is not True:
        raise ValueError('unsupported semantic contract')
    if type(task.nodes) is not tuple or not 1 <= len(task.nodes) <= 128:
        raise ValueError('invalid nodes')
    if any(type(n) is not str or not 1 <= len(n) <= 128 or not n.strip() for n in task.nodes):
        raise ValueError('invalid node label')
    if len(set(task.nodes)) != len(task.nodes) or type(task.source) is not str or task.source not in task.nodes:
        raise ValueError('duplicate node or unknown source')
    if type(task.edges) is not tuple or len(task.edges) > 8192:
        raise ValueError('invalid edges')
    nodes = sorted(task.nodes)
    index = {name: i for i, name in enumerate(nodes)}
    edges = []
    for edge in task.edges:
        if type(edge) is not tuple or len(edge) != 3:
            raise ValueError('invalid edge')
        u, v, w = edge
        if type(u) is not str or type(v) is not str or u not in index or v not in index or type(w) is not int or not 0 <= w <= 1000000:
            raise ValueError('invalid edge endpoint or nonnegative integer weight')
        edges.append([index[u], index[v], w])
    graph = {'n': len(nodes), 'edges': sorted(edges), 'source': index[task.source]}
    plan = {'schema': 'laap.compiler.graph.v1', 'domain': task.domain, 'unit': task.unit,
            'objective': task.objective, 'assumptions': ['directed', 'static', 'additive', 'nonnegative_integer'],
            'node_mapping': nodes, 'graph': graph, 'graph_sha256': digest(graph),
            'steps': [{'id': 'baseline', 'operation': 'bellman_ford', 'depends_on': []},
                      {'id': 'candidate', 'operation': 'dijkstra', 'depends_on': []},
                      {'id': 'reference', 'operation': 'floyd_warshall', 'depends_on': []},
                      {'id': 'compare', 'operation': 'exact_distance_equality', 'depends_on': ['baseline', 'candidate', 'reference']}],
            'review_required': True}
    return {'plan': plan, 'plan_sha256': digest(plan)}


def evaluate(task: GraphTask) -> dict:
    compiled = compile_task(task)
    plan = compiled['plan']
    g = plan['graph']
    args = (g['n'], g['edges'], g['source'])
    b, bv = bellman_ford(*args)
    c, cv = dijkstra(*args)
    r = oracle(*args)
    ok = b == c == r
    report = {'schema': 'laap.compiler.evidence.v1', 'plan_sha256': compiled['plan_sha256'],
              'graph_sha256': plan['graph_sha256'], 'domain': task.domain, 'unit': task.unit,
              'status': 'agreement_on_input' if ok else 'disagreement',
              'distances': dict(zip(plan['node_mapping'], c)) if ok else None,
              'baseline_edge_visits': bv, 'candidate_edge_visits': cv,
              'result_digests': {'baseline': digest(b), 'candidate': digest(c), 'reference': digest(r)},
              'review_required': True, 'limitations': 'Explicit assumptions, fixed algorithms; no formal proof, general semantic equivalence, or runtime improvement claim.'}
    return {**compiled, 'report': report, 'report_sha256': digest(report)}
