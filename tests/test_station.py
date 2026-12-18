import sqlite3
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from fastapi.testclient import TestClient
import pytest
from laap_science.api import create_app
from laap_science.jobs import Jobs
from laap_science.store import Store, Conflict, digest
from test_api import TOKEN, AUTH, register, create_payload

@pytest.fixture
def station(tmp_path):
    db=str(tmp_path/'station.db')
    with TestClient(create_app(db,TOKEN)) as c:
        yield c, Jobs(Store(db)), db

def test_station_ui(station):
    c,_,_=station
    for p in ('/','/station/app.js','/station/style.css'):
        r=c.get(p); assert r.status_code==200 and "frame-ancestors 'none'" in r.headers['content-security-policy']
    assert 'Science Station' in c.get('/').text

def test_job_lifecycle(station):
    c,jobs,_=station; path=register(c); payload={'request_id':str(uuid4())}
    assert c.post(path+'/jobs',json=payload).status_code==401
    r=c.post(path+'/jobs',json=payload,headers=AUTH); assert r.status_code==202
    assert c.post(path+'/jobs',json=payload,headers=AUTH).json()==r.json()
    jid=r.json()['id']; assert jobs.run_once(); assert not jobs.run_once()
    result=c.get('/v1/jobs/'+jid,headers=AUTH).json()
    assert result['status']=='succeeded' and result['artifact_sha256']==digest(result['result'])
    assert result['result']['selected_degree']==2
    assert c.get(path,headers=AUTH).json()['version']==1
    assert c.get(path+'/jobs',headers=AUTH).json()[0]['id']==jid

def test_claim_race_and_stale_lease(station):
    c,jobs,db=station; path=register(c); jid=c.post(path+'/jobs',json={'request_id':str(uuid4())},headers=AUTH).json()['id']
    with ThreadPoolExecutor(2) as pool: claims=list(pool.map(lambda _:jobs.claim(),range(2)))
    old=next(x for x in claims if x); assert claims.count(None)==1
    with sqlite3.connect(db) as con: con.execute('UPDATE station_jobs SET lease_until=0')
    new=jobs.claim(); assert new[0]==jid and new[1]!=old[1]
    with pytest.raises(Conflict): jobs.finish(*old,result={'bad':True})
    assert jobs.finish(*new,result={'ok':True})['status']=='succeeded'

def test_bounds_and_domain(station):
    c,jobs,_=station; path=register(c)
    for i in range(4):
        r=c.post(path+'/jobs',json={'request_id':str(uuid4())},headers=AUTH)
        assert r.status_code==(202 if i<3 else 409)
    p=create_payload();p['ir']['domain']='physics'; rid=c.post('/v1/research',json=p,headers=AUTH).json()['id']
    assert c.post('/v1/research/'+rid+'/jobs',json={'request_id':str(uuid4())},headers=AUTH).status_code==422

def test_job_restart(station):
    c,_,db=station; path=register(c); jid=c.post(path+'/jobs',json={'request_id':str(uuid4())},headers=AUTH).json()['id']
    new=Jobs(Store(db));new.initialize();assert new.run_once();assert new.get(jid)['status']=='succeeded'
