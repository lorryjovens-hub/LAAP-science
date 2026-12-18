"""Deterministic, synthetic-only benchmark; no arbitrary execution or external data."""
import math
import random
from .store import digest


def dataset(seed, n, low=-3, high=3):
    r=random.Random(seed)
    return [(x:=r.uniform(low,high),1.5+2*x+0.8*x*x+r.gauss(0,.08)) for _ in range(n)]


def fit(data,degree):
    k=degree+1
    a=[[sum(x**(i+j) for x,y in data) for j in range(k)]+[sum(y*x**i for x,y in data)] for i in range(k)]
    for i in range(k):
        j=max(range(i,k),key=lambda j:abs(a[j][i])); a[i],a[j]=a[j],a[i]
        if abs(a[i][i])<1e-12: raise ValueError('Singular design')
        z=a[i][i]; a[i]=[x/z for x in a[i]]
        for j in range(k):
            if i!=j:
                z=a[j][i]; a[j]=[x-z*y for x,y in zip(a[j],a[i])]
    return [row[-1] for row in a]


def rmse(data,c):
    return math.sqrt(sum((sum(v*x**i for i,v in enumerate(c))-y)**2 for x,y in data)/len(data))


def run():
    train=dataset(11,100); selection=dataset(12,80)
    candidates=[]
    for d in (1,2,3):
        c=fit(train,d); error=rmse(selection,c)
        candidates.append({'degree':d,'coefficients':c,'selection_rmse':error,'score':error+.015*(d+1)})
    chosen=min(candidates,key=lambda c:c['score']); baseline=candidates[0]
    runs=[]
    for seed in (101,102,103):
        data=dataset(seed,120,-4,4); b=rmse(data,baseline['coefficients']); e=rmse(data,chosen['coefficients'])
        runs.append({'seed':seed,'data_sha256':digest(data),'baseline_rmse':b,'candidate_rmse':e,'pass':e<=.15 and e<=.5*b})
    return {'scope':'synthetic-only, predetermined polynomial candidates, shared data generator; not independent scientific replication',
            'config':{'train_seed':11,'selection_seed':12,'degrees':[1,2,3],'penalty':.015,'rmse_limit':.15,'min_relative_improvement':.5},
            'train_sha256':digest(train),'selection_sha256':digest(selection),'candidates':candidates,'selected_degree':chosen['degree'],
            'holdouts':runs,'supported':all(r['pass'] for r in runs)}
