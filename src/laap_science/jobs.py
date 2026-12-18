"""Durable, bounded queue for the allowlisted synthetic benchmark only."""
import json
import time
from uuid import uuid4
from .store import Store, Missing, Conflict, InvalidTransition, canonical, digest
from .benchmark import run


class Jobs:
    def __init__(self, store: Store): self.store = store

    def initialize(self):
        with self.store.connect(write=True) as c:
            c.execute('''CREATE TABLE IF NOT EXISTS station_jobs (
                id TEXT PRIMARY KEY, research_id TEXT NOT NULL REFERENCES research(id),
                request_id TEXT NOT NULL UNIQUE, status TEXT NOT NULL CHECK(status IN ('queued','running','succeeded','failed')),
                attempts INTEGER NOT NULL DEFAULT 0, lease_token TEXT, lease_until REAL,
                created_at REAL NOT NULL, updated_at REAL NOT NULL, result TEXT, artifact_sha256 TEXT,
                error TEXT)''')
            c.execute('CREATE INDEX IF NOT EXISTS station_jobs_queue ON station_jobs(status,created_at,id)')
            c.execute('CREATE INDEX IF NOT EXISTS station_jobs_research ON station_jobs(research_id,created_at,id)')

    @staticmethod
    def _view(row):
        d=dict(row); d.pop('lease_token'); d.pop('lease_until'); d.pop('request_id')
        if d['result'] is not None: d['result']=json.loads(d['result'])
        return d

    def submit(self, rid, request_id):
        now=time.time()
        with self.store.connect(write=True) as c:
            row=c.execute('SELECT * FROM station_jobs WHERE request_id=?',(request_id,)).fetchone()
            if row:
                if row['research_id']!=rid: raise Conflict('Job idempotency key reused')
                return self._view(row)
            research=self.store._load(c,rid)
            if research['state']=='retracted': raise InvalidTransition('Retracted research is terminal')
            if json.loads(research['ir'])['domain'] not in ('mathematics','algorithms'):
                raise InvalidTransition('Synthetic benchmark is limited to mathematics and algorithms')
            if c.execute("SELECT count(*) FROM station_jobs WHERE research_id=? AND status IN ('queued','running')",(rid,)).fetchone()[0]>=3:
                raise Conflict('Research queue limit reached')
            if c.execute("SELECT count(*) FROM station_jobs WHERE status IN ('queued','running')").fetchone()[0]>=100:
                raise Conflict('Global queue limit reached')
            jid=str(uuid4())
            c.execute("INSERT INTO station_jobs(id,research_id,request_id,status,created_at,updated_at) VALUES(?,?,?,'queued',?,?)",(jid,rid,request_id,now,now))
            return self._view(c.execute('SELECT * FROM station_jobs WHERE id=?',(jid,)).fetchone())

    def list(self,rid,limit=50):
        with self.store.connect() as c:
            self.store._load(c,rid)
            return [self._view(r) for r in c.execute('SELECT * FROM station_jobs WHERE research_id=? ORDER BY created_at DESC,id LIMIT ?',(rid,limit))]

    def get(self,jid):
        with self.store.connect() as c:
            row=c.execute('SELECT * FROM station_jobs WHERE id=?',(jid,)).fetchone()
            if not row: raise Missing('Job not found')
            return self._view(row)

    def claim(self, lease_seconds=60):
        now=time.time(); token=str(uuid4())
        with self.store.connect(write=True) as c:
            c.execute("UPDATE station_jobs SET status='failed',error='lease attempts exhausted',lease_token=NULL,lease_until=NULL,updated_at=? WHERE status='running' AND lease_until<=? AND attempts>=3",(now,now))
            c.execute("UPDATE station_jobs SET status='failed',error='research retracted',lease_token=NULL,lease_until=NULL,updated_at=? WHERE (status='queued' OR (status='running' AND lease_until<=?)) AND research_id IN (SELECT id FROM research WHERE state='retracted')",(now,now))
            row=c.execute("""SELECT j.id FROM station_jobs j JOIN research r ON r.id=j.research_id WHERE r.state!='retracted' AND (j.status='queued' OR (j.status='running' AND j.lease_until<=? AND j.attempts<3)) ORDER BY j.created_at,j.id LIMIT 1""",(now,)).fetchone()
            if not row: return None
            c.execute("UPDATE station_jobs SET status='running',attempts=attempts+1,lease_token=?,lease_until=?,updated_at=? WHERE id=?",(token,now+lease_seconds,now,row['id']))
            return row['id'],token

    def finish(self,jid,token,result=None,error=None):
        if (result is None)==(error is None): raise ValueError('Exactly one outcome required')
        now=time.time(); body=canonical(result) if result is not None else None
        with self.store.connect(write=True) as c:
            count=c.execute("""UPDATE station_jobs SET status=?,result=?,artifact_sha256=?,error=?,lease_token=NULL,lease_until=NULL,updated_at=? WHERE id=? AND status='running' AND lease_token=? AND lease_until>?""",('succeeded' if result is not None else 'failed',body,digest(result) if result is not None else None,error,now,jid,token,now)).rowcount
            if count!=1: raise Conflict('Job lease lost')
        return self.get(jid)

    def run_once(self):
        claimed=self.claim()
        if claimed is None: return False
        jid,token=claimed
        try: result=run()
        except Exception:
            self.finish(jid,token,error='Benchmark execution failed')
        else: self.finish(jid,token,result=result)
        return True
