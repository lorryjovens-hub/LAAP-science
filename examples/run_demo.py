"""Run local synthetic benchmark and persist its provenance through the real API."""
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import uuid4
from laap_science.benchmark import run
from laap_science.store import digest, canonical


def request(path,body=None):
    base=os.environ.get('SCIENCE_URL','http://127.0.0.1:8000').rstrip('/')
    headers={'Authorization':'Bearer '+os.environ['SCIENCE_TOKEN'],'Content-Type':'application/json'}
    with urlopen(Request(base+path,data=None if body is None else json.dumps(body).encode(),headers=headers),timeout=10) as response:
        return json.load(response)


def key(): return str(uuid4())


def main():
    report=run(); Path('synthetic-report.json').write_text(canonical(report),encoding='utf-8')
    r=request('/v1/research',{'request_id':key(),'ir':{'domain':'mathematics','objective':'Compare polynomial candidate fit','hypothesis':'A nonlinear model explains synthetic data better than a linear baseline','falsification_criteria':'Any holdout RMSE > 0.15 or improvement < 50%','scope':'Synthetic polynomial benchmark only','budget_compute_seconds':60}})
    path='/v1/research/'+r['id']
    e=request(path+'/evidence',{'request_id':key(),'expected_version':r['version'],'evidence':{'kind':'computation','source':'local synthetic-report.json','artifact_sha256':digest(report),'method':'fixed candidate family, selection set and three holdout seeds','result':'supports' if report['supported'] else 'inconclusive','limitations':report['scope']}})
    print(json.dumps({'research':r,'evidence':e,'integrity':request(path+'/integrity'),'benchmark':report},indent=2))
    print('Operator review is deliberately not automated.')

if __name__=='__main__': main()
