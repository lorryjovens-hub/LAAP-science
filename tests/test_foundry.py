import pytest
from laap_science.foundry import bellman_ford, dijkstra, oracle, digest, run_benchmark


@pytest.mark.parametrize('solver', [bellman_ford, dijkstra, oracle])
def test_invalid_graph(solver):
    for n, edges, s in [(2, [(0, 1, -1)], 0), (2, [(0, 2, 1)], 0), (2, [(0, 1, True)], 0), (129, [], 0), (2, [], 2)]:
        with pytest.raises(ValueError):
            solver(n, edges, s)


def test_zero_parallel_and_unreachable():
    edges = [(0, 1, 8), (0, 1, 0), (1, 2, 2), (2, 1, 0)]
    for solver in (bellman_ford, dijkstra):
        assert solver(4, edges, 0)[0] == [0, 0, 2, None]
    assert oracle(4, edges, 0) == [0, 0, 2, None]


def test_report_integrity():
    result = run_benchmark()
    report = result['report']
    assert result == run_benchmark()
    assert digest(report) == result['report_sha256']
    assert len(report['rows']) == 27
    assert all(row['correct'] for row in report['rows'])
    assert report['status'] == 'supported_on_fixed_suite'
    assert report['review_required'] is True
    assert report['totals']['candidate_edge_visits'] < report['totals']['baseline_edge_visits']
