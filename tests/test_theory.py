import pytest
from laap_science.theory import discover, demo, digest


@pytest.mark.parametrize('name,expected', [('affine', [-1,2,0,0,0,0]), ('quadratic',[1,0,2,0,0,0]), ('cubic',[0,-2,0,1,0,0]), ('absolute',[-1,0,0,0,2,0]), ('parity',[0,1,0,0,0,2])])
def test_recovery(name, expected):
    r = demo()[name]['report']
    assert r['candidate'] == expected
    assert r['candidate_count'] == 577
    assert r['status'] == 'supported_on_observations'
    assert r['outcomes']['test']['mismatch_count'] == 0


def test_outside_grammar():
    r = demo()['outside_grammar']['report']
    assert r['status'] != 'supported_on_observations'
    assert r['outcomes']['test']['first_counterexample'] is not None


def test_holdout_does_not_select():
    train = [(x, x*x) for x in (-3,-2,-1,0,1,2)]
    validation = [(x,x*x) for x in (3,4,5,6)]
    test = [(x,x*x) for x in (7,8,9,10)]
    good = discover(train, validation, test)['report']
    bad = discover(train, validation, [(x,y+1) for x,y in test])['report']
    assert good['candidate'] == bad['candidate']
    assert bad['status'] == 'counterexample_found'


def test_ambiguity():
    train = [(x,x) for x in (1,2,3,4)]
    validation = [(x,x) for x in (-4,-3,-2,-1)]
    test = [(x,x) for x in (5,6,7,8)]
    assert discover(train, validation, test)['report']['status'] == 'ambiguous'


@pytest.mark.parametrize('bad', [[(1,1)]*4, [(True,1),(2,2),(3,3),(4,4)], [(1,1),(2,2),(3,3),(101,4)], [(1,1),(2,2),(3,3),(10,4)]])
def test_bad_split(bad):
    with pytest.raises(ValueError):
        discover(bad, [(x,x) for x in (10,11,12,13)], [(x,x) for x in (20,21,22,23)])


def test_digest_and_order():
    result = demo()
    assert result == demo()
    assert all(digest(v['report']) == v['report_sha256'] for v in result.values())
    splits = [[(x,x*x) for x in xs] for xs in [(-2,-1,0,1),(2,3,4,5),(6,7,8,9)]]
    assert discover(*splits) == discover(*(s[::-1] for s in splits))
