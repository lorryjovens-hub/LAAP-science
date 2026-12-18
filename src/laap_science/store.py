"""Transactional single-node ledger. A trusted external head is needed to detect rewriting."""
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
import sqlite3
from pathlib import Path
from uuid import uuid4
from .contracts import CreateResearch, AppendEvidence, Review, State

class Missing(Exception): pass
class Conflict(Exception): pass
class InvalidTransition(Exception): pass
class Corruption(Exception): pass


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return sha256(canonical(value).encode("utf-8")).hexdigest()


class Store:
    def __init__(self, path: str):
        self.path = path
        if path == ':memory:':
            raise ValueError('Use a durable file database')

    @contextmanager
    def connect(self, *, write=False):
        con = sqlite3.connect(self.path, timeout=5, isolation_level=None)
        con.row_factory = sqlite3.Row
        try:
            con.execute('PRAGMA foreign_keys=ON')
            con.execute('PRAGMA busy_timeout=5000')
            con.execute('PRAGMA synchronous=FULL')
            con.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
            yield con
            con.commit()
        except BaseException:
            con.rollback()
            raise
        finally:
            con.close()

    def initialize(self):
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(self.path, timeout=5, isolation_level=None)
        try:
            con.execute('PRAGMA journal_mode=WAL')
            con.execute('PRAGMA synchronous=FULL')
            con.execute('PRAGMA foreign_keys=ON')
            con.execute('BEGIN IMMEDIATE')
            version = con.execute('PRAGMA user_version').fetchone()[0]
            if version == 0:
                for statement in (
                    '''CREATE TABLE research(id TEXT PRIMARY KEY, ir TEXT NOT NULL, state TEXT NOT NULL,
                       version INTEGER NOT NULL CHECK(version>=1), head TEXT NOT NULL, created_at TEXT NOT NULL)''',
                    '''CREATE TABLE events(research_id TEXT NOT NULL REFERENCES research(id), version INTEGER NOT NULL,
                       kind TEXT NOT NULL, payload TEXT NOT NULL, previous_hash TEXT, hash TEXT NOT NULL,
                       created_at TEXT NOT NULL, PRIMARY KEY(research_id,version))''',
                    '''CREATE TABLE evidence(id TEXT PRIMARY KEY, research_id TEXT NOT NULL REFERENCES research(id),
                       body TEXT NOT NULL, version INTEGER NOT NULL, UNIQUE(research_id,version))''',
                    '''CREATE TABLE requests(id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, response TEXT NOT NULL)''',
                    'CREATE INDEX research_created_idx ON research(created_at,id)',
                ):
                    con.execute(statement)
                con.execute('PRAGMA user_version=1')
            elif version != 1:
                raise RuntimeError(f'Unsupported schema version {version}')
            con.commit()
        except BaseException:
            con.rollback()
            raise
        finally:
            con.close()

    @staticmethod
    def _load(con, rid):
        row = con.execute('SELECT * FROM research WHERE id=?', (rid,)).fetchone()
        if row is None: raise Missing('Research not found')
        return row

    @staticmethod
    def _replay(con, request_id, fingerprint):
        row = con.execute('SELECT fingerprint,response FROM requests WHERE id=?',(request_id,)).fetchone()
        if row is None: return None
        if row['fingerprint'] != fingerprint: raise Conflict('Idempotency key reused with different request')
        return json.loads(row['response'])

    @staticmethod
    def _save_request(con, request_id, fingerprint, response):
        con.execute('INSERT INTO requests VALUES(?,?,?)',(request_id,fingerprint,canonical(response)))
        return response

    @staticmethod
    def _event(con, rid, version, kind, payload, previous_hash):
        now = datetime.now(timezone.utc).isoformat()
        body = dict(research_id=rid,version=version,kind=kind,payload=payload,previous_hash=previous_hash,created_at=now)
        h = digest(body)
        con.execute('INSERT INTO events VALUES(?,?,?,?,?,?,?)',(rid,version,kind,canonical(payload),previous_hash,h,now))
        return h

    def create(self, req: CreateResearch):
        data = req.model_dump(mode='json'); key = str(req.request_id)
        fp = digest(['create',data])
        with self.connect(write=True) as con:
            old = self._replay(con,key,fp)
            if old is not None: return old
            rid = str(uuid4()); ir = data['ir']; state = State.hypothesized.value
            con.execute('INSERT INTO research VALUES(?,?,?,?,?,?)',(rid,canonical(ir),state,1,'',datetime.now(timezone.utc).isoformat()))
            h = self._event(con,rid,1,'registered',{'ir':ir,'state':state},None)
            con.execute('UPDATE research SET head=? WHERE id=?',(h,rid))
            return self._save_request(con,key,fp,{'id':rid,'version':1,'state':state,'head':h})

    def get(self,rid):
        with self.connect() as con:
            row = dict(self._load(con,rid)); row['ir'] = json.loads(row['ir']); return row

    def list(self, limit, offset):
        with self.connect() as con:
            return [{**dict(row), 'ir':json.loads(row['ir'])} for row in con.execute('SELECT id,ir,state,version,head,created_at FROM research ORDER BY created_at,id LIMIT ? OFFSET ?', (limit,offset))]

    def add_evidence(self,rid,req: AppendEvidence):
        data=req.model_dump(mode='json'); key=str(req.request_id); fp=digest(['evidence',rid,data])
        with self.connect(write=True) as con:
            old=self._replay(con,key,fp)
            if old is not None: return old
            row=self._load(con,rid)
            if row['version']!=req.expected_version: raise Conflict('Version mismatch')
            if row['state']==State.retracted: raise InvalidTransition('Retracted research is terminal')
            evidence=data['evidence']; eid=str(uuid4()); version=row['version']+1
            # Intake of contradictory evidence automatically disputes prior support.
            state=State.disputed.value if evidence['result']=='contradicts' else row['state']
            con.execute('INSERT INTO evidence VALUES(?,?,?,?)',(eid,rid,canonical(evidence),version))
            h=self._event(con,rid,version,'evidence',{'id':eid,'evidence':evidence,'state':state},row['head'])
            con.execute('UPDATE research SET version=?,state=?,head=? WHERE id=?',(version,state,h,rid))
            return self._save_request(con,key,fp,{'id':rid,'evidence_id':eid,'version':version,'state':state,'head':h})

    def review(self,rid,req: Review):
        data=req.model_dump(mode='json'); key=str(req.request_id); fp=digest(['review',rid,data])
        with self.connect(write=True) as con:
            old=self._replay(con,key,fp)
            if old is not None: return old
            row=self._load(con,rid)
            if row['version']!=req.expected_version: raise Conflict('Version mismatch')
            current=State(row['state']); target=req.target
            allowed={State.hypothesized:{State.evaluated,State.disputed,State.retracted},State.evaluated:{State.supported,State.disputed,State.retracted},State.supported:{State.disputed,State.retracted},State.disputed:{State.retracted},State.retracted:set()}
            if target not in allowed[current]: raise InvalidTransition('Transition forbidden; disputed claims require a new research record')
            ids=[str(x) for x in req.evidence_ids]
            if len(ids)!=len(set(ids)): raise InvalidTransition('Duplicate evidence references')
            records=[]
            for eid in ids:
                record=con.execute('SELECT body FROM evidence WHERE id=? AND research_id=?',(eid,rid)).fetchone()
                if record is None: raise InvalidTransition('Evidence must belong to this research')
                records.append(json.loads(record['body']))
            if target in {State.evaluated,State.supported} and not records: raise InvalidTransition('Evidence required')
            if target==State.supported:
                if not any(e['result']=='supports' for e in records): raise InvalidTransition('Supporting evidence required')
                all_evidence=con.execute('SELECT body FROM evidence WHERE research_id=?',(rid,)).fetchall()
                if any(json.loads(e['body'])['result']=='contradicts' for e in all_evidence): raise InvalidTransition('Unresolved contradictory evidence')
            version=row['version']+1
            h=self._event(con,rid,version,'review',{'state':target.value,'rationale':req.rationale,'evidence_ids':ids,'authority':'authenticated_operator'},row['head'])
            con.execute('UPDATE research SET version=?,state=?,head=? WHERE id=?',(version,target.value,h,rid))
            return self._save_request(con,key,fp,{'id':rid,'version':version,'state':target.value,'head':h})

    def events(self,rid,limit,after):
        with self.connect() as con:
            self._load(con,rid)
            return [{**dict(e),'payload':json.loads(e['payload'])} for e in con.execute('SELECT * FROM events WHERE research_id=? AND version>? ORDER BY version LIMIT ?',(rid,after,limit))]

    def verify(self,rid):
        with self.connect() as con:
            row=self._load(con,rid); prev=None; count=0; last_state=None; ir=None; evidence={}
            for event in con.execute('SELECT * FROM events WHERE research_id=? ORDER BY version',(rid,)):
                e=dict(event); h=e.pop('hash'); e['payload']=json.loads(e['payload']); count+=1
                if e['version']!=count or e['previous_hash']!=prev or digest(e)!=h: raise Corruption('Ledger chain mismatch')
                p=e['payload']; last_state=p['state']; prev=h
                if e['kind']=='registered': ir=p['ir']
                if e['kind']=='evidence': evidence[p['id']]=(p['evidence'],count)
            projection={e['id']:(json.loads(e['body']),e['version']) for e in con.execute('SELECT id,body,version FROM evidence WHERE research_id=?',(rid,))}
            if count!=row['version'] or prev!=row['head'] or last_state!=row['state'] or ir!=json.loads(row['ir']) or projection!=evidence: raise Corruption('Ledger projection mismatch')
            return {'id':rid,'valid':True,'version':count,'head':prev,'scope':'local integrity only; compare against a trusted external head'}
