from dataclasses import replace
import pytest
from laap_science.compiler import GraphTask, compile_task, evaluate, UNITS
from laap_science.foundry import digest


@pytest.mark.parametrize('domain,unit', UNITS.items())
def test_domain_transfer(domain, unit):
    task = GraphTask(domain, unit, ('a', 'b', 'c', 'd'), (('a', 'b', 3), ('a', 'c', 9), ('b', 'c', 2)), 'a')
    result = evaluate(task)
    assert result['report']['distances'] == {'a': 0, 'b': 3, 'c': 5, 'd': None}
    assert result['report']['status'] == 'agreement_on_input'
    assert result['report_sha256'] == digest(result['report'])
    assert result['plan_sha256'] == digest(result['plan'])
    assert result == evaluate(replace(task, nodes=task.nodes[::-1], edges=task.edges[::-1]))
    assert result['report']['review_required']


BASE = GraphTask('network_latency', 'ms', ('a', 'b'), (('a', 'b', 2),), 'a')


@pytest.mark.parametrize('change', [dict(unit='seconds'), dict(domain='unknown'), dict(static_additive=False),
    dict(objective='maximize_throughput'), dict(nodes=('a', 'a')), dict(source='x'),
    dict(edges=(('a', 'b', -1),)), dict(edges=(('a', 'b', True),)), dict(edges=(('a', 'x', 1),))])
def test_reject_invalid_mapping(change):
    with pytest.raises(ValueError):
        compile_task(replace(BASE, **change))


def test_relabel_and_scale():
    x = evaluate(BASE)
    y = evaluate(GraphTask('spatial_simulation', 'mm', ('z', 'q'), (('z', 'q', 6),), 'z'))
    assert y['report']['distances']['q'] == 3 * x['report']['distances']['b']
    assert x['plan_sha256'] != y['plan_sha256']


def test_domain_provenance_distinct():
    a = evaluate(BASE)
    b = evaluate(replace(BASE, domain='workflow_transition', unit='cost_points'))
    assert a['plan']['graph_sha256'] == b['plan']['graph_sha256']
    assert a['plan_sha256'] != b['plan_sha256']
