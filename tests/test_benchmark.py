from laap_science.benchmark import run

def test_reproducible_synthetic():
    r=run()
    assert r==run()
    assert r['selected_degree']==2 and r['supported']
    assert len({x['data_sha256'] for x in r['holdouts']})==3
    assert all(x['pass'] for x in r['holdouts'])
