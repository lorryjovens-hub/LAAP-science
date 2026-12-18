from concurrent.futures import ThreadPoolExecutor
import sqlite3
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from laap_science.api import create_app
from laap_science.store import Store, Conflict
from laap_science.contracts import AppendEvidence

TOKEN='test-only-'+('a'*40)
AUTH={'Authorization':'Bearer '+TOKEN}
def uid(): return str(uuid4())
def create_payload():
    return {'request_id':uid(),'ir':{'domain':'mathematics','objective':'Compare model fit','hypothesis':'Quadratic model fits synthetic data','falsification_criteria':'Held-out RMSE above threshold','scope':'Synthetic benchmark only','budget_compute_seconds':60}}
def evidence_payload(v=1,result='supports'):
    return {'request_id':uid(),'expected_version':v,'evidence':{'kind':'computation','source':'synthetic fixture','artifact_sha256':'a'*64,'method':'held-out test','result':result,'limitations':'not external replication'}}
def review_payload(v,target,ids):
    return {'request_id':uid(),'expected_version':v,'target':target,'rationale':'operator review','evidence_ids':ids}
@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(str(tmp_path/'science.db'),TOKEN)) as c:
        yield c

def register(c):
    r=c.post('/v1/research',json=create_payload(),headers=AUTH)
    assert r.status_code==201,r.text
    return '/v1/research/'+r.json()['id']

def test_auth_and_health(client):
    assert client.get('/healthz').status_code==200
    assert client.get('/v1/research').status_code==401
    assert client.get('/readyz',headers=AUTH).status_code==200
    assert client.get('/v1/schema',headers=AUTH).status_code==200

def test_missing_token_startup(tmp_path):
    with pytest.raises(RuntimeError):
        with TestClient(create_app(str(tmp_path/'x.db'),'')): pass

def test_schema_rejects_extra_and_bad_budget(client):
    p=create_payload(); p['ir']['budget_compute_seconds']=0
    assert client.post('/v1/research',json=p,headers=AUTH).status_code==422
    p=create_payload(); p['ir']['extra']=1
    assert client.post('/v1/research',json=p,headers=AUTH).status_code==422

def test_body_limit(client):
    assert client.post('/v1/research',content=b'x'*65537,headers=AUTH).status_code==413

def test_idempotent_create_and_conflict(client):
    p=create_payload(); a=client.post('/v1/research',json=p,headers=AUTH); b=client.post('/v1/research',json=p,headers=AUTH)
    assert a.status_code==201 and a.json()==b.json()
    p['ir']['objective']='changed'
    assert client.post('/v1/research',json=p,headers=AUTH).status_code==409
    assert len(client.get('/v1/research',headers=AUTH).json())==1

def test_lifecycle_and_retraction(client):
    path=register(client)
    assert client.post(path+'/review',json=review_payload(1,'supported',[]),headers=AUTH).status_code==422
    p=evidence_payload(); a=client.post(path+'/evidence',json=p,headers=AUTH); assert a.status_code==200,a.text
    assert client.post(path+'/evidence',json=p,headers=AUTH).json()==a.json()
    eid=a.json()['evidence_id']
    assert client.post(path+'/review',json=review_payload(2,'evaluated',[eid]),headers=AUTH).status_code==200
    assert client.post(path+'/review',json=review_payload(3,'supported',[eid]),headers=AUTH).json()['state']=='supported'
    assert client.post(path+'/evidence',json=evidence_payload(4,'contradicts'),headers=AUTH).json()['state']=='disputed'
    assert client.post(path+'/review',json=review_payload(5,'retracted',[]),headers=AUTH).status_code==200
    assert client.post(path+'/evidence',json=evidence_payload(6),headers=AUTH).status_code==422
    assert client.get(path+'/integrity',headers=AUTH).json()['valid']
    assert len(client.get(path+'/events?limit=2&after=2',headers=AUTH).json())==2

def test_cross_research_evidence(client):
    a=register(client); b=register(client)
    e=client.post(a+'/evidence',json=evidence_payload(),headers=AUTH).json()['evidence_id']
    assert client.post(b+'/review',json=review_payload(1,'evaluated',[e]),headers=AUTH).status_code==422

def test_stale_write(client):
    path=register(client)
    assert client.post(path+'/evidence',json=evidence_payload(),headers=AUTH).status_code==200
    assert client.post(path+'/evidence',json=evidence_payload(),headers=AUTH).status_code==409

def test_persistence_and_tamper(tmp_path):
    db=str(tmp_path/'p.db')
    with TestClient(create_app(db,TOKEN)) as c: path=register(c)
    with TestClient(create_app(db,TOKEN)) as c:
        assert c.get(path,headers=AUTH).status_code==200
        assert c.get(path+'/integrity',headers=AUTH).json()['valid']
        with sqlite3.connect(db) as con: con.execute("UPDATE research SET state='supported'")
        assert c.get(path+'/integrity',headers=AUTH).status_code==500

def test_concurrent_writes(client,tmp_path):
    path=register(client); rid=path.split('/')[-1]; store=Store(str(tmp_path/'science.db'))
    def write(_):
        try: store.add_evidence(rid,AppendEvidence.model_validate(evidence_payload())); return True
        except Conflict: return False
    with ThreadPoolExecutor(max_workers=2) as pool: assert sorted(pool.map(write,[1,2]))==[False,True]
    assert store.verify(rid)['version']==2

def test_unknown_and_pagination(client):
    assert client.get('/v1/research/'+uid(),headers=AUTH).status_code==404
    assert client.get('/v1/research?limit=101',headers=AUTH).status_code==422

def test_event_tamper(tmp_path):
    db=str(tmp_path/'p.db')
    with TestClient(create_app(db,TOKEN)) as c:
        path=register(c)
        with sqlite3.connect(db) as con: con.execute("UPDATE events SET kind='changed'")
        assert c.get(path+'/integrity',headers=AUTH).status_code==500
