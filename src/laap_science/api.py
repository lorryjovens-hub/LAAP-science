from contextlib import asynccontextmanager
import hmac
import os
import sqlite3
from typing import Annotated
from uuid import UUID
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse, FileResponse
from pathlib import Path
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from .contracts import CreateResearch, AppendEvidence, Review, SubmitJob
from .store import Store, Missing, Conflict, InvalidTransition, Corruption
from .jobs import Jobs


def create_app(db_path=None, token=None):
    store=Store(db_path or os.environ.get('SCIENCE_DB','./data/science.db'))
    secret=token if token is not None else os.environ.get('SCIENCE_TOKEN','')
    jobs=Jobs(store)
    @asynccontextmanager
    async def lifespan(app):
        if len(secret.encode())<32: raise RuntimeError('SCIENCE_TOKEN must have at least 32 bytes')
        store.initialize()
        jobs.initialize()
        yield
    app=FastAPI(title='LAAP Science',version='0.3.0',lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
    bearer=HTTPBearer(auto_error=False)
    def authenticate(credentials: Annotated[HTTPAuthorizationCredentials|None,Depends(bearer)]):
        if not credentials or not hmac.compare_digest(credentials.credentials.encode(),secret.encode()):
            raise HTTPException(401,'Unauthorized',headers={'WWW-Authenticate':'Bearer'})
    auth=[Depends(authenticate)]
    # Enforce actual byte count, not merely client-provided Content-Length.
    @app.middleware('http')
    async def size_limit(request: Request, call_next):
        if request.method in {'POST','PUT','PATCH'}:
            chunks=[]; total=0
            async for chunk in request.stream():
                total+=len(chunk)
                if total>65536: return JSONResponse({'detail':'Request too large'},status_code=413)
                chunks.append(chunk)
            request._body=b''.join(chunks)
        return await call_next(request)
    def handler(status, detail=None):
        async def wrapped(request,exc): return JSONResponse({'detail':detail or str(exc)},status_code=status)
        return wrapped
    for exc,status in [(Missing,404),(Conflict,409),(InvalidTransition,422),(Corruption,500)]:
        app.add_exception_handler(exc,handler(status))
    app.add_exception_handler(sqlite3.OperationalError,handler(503,'Storage temporarily unavailable'))
    @app.get('/healthz')
    def health(): return {'status':'alive'}
    @app.get('/readyz',dependencies=auth)
    def ready():
        with store.connect() as con: con.execute('SELECT count(*) FROM research').fetchone()
        return {'status':'ready'}
    @app.get('/v1/schema',dependencies=auth)
    def schema(): return app.openapi()
    @app.post('/v1/research',status_code=201,dependencies=auth)
    def create(req: CreateResearch): return store.create(req)
    @app.get('/v1/research',dependencies=auth)
    def list_research(limit: Annotated[int,Query(ge=1,le=100)]=50,offset: Annotated[int,Query(ge=0,le=100000)]=0): return store.list(limit,offset)
    @app.get('/v1/research/{rid}',dependencies=auth)
    def get(rid: UUID): return store.get(str(rid))
    @app.post('/v1/research/{rid}/evidence',dependencies=auth)
    def evidence(rid: UUID, req: AppendEvidence): return store.add_evidence(str(rid),req)
    @app.post('/v1/research/{rid}/review',dependencies=auth)
    def review(rid: UUID,req: Review): return store.review(str(rid),req)
    @app.get('/v1/research/{rid}/events',dependencies=auth)
    def events(rid: UUID,limit: Annotated[int,Query(ge=1,le=100)]=50,after: Annotated[int,Query(ge=0)]=0): return store.events(str(rid),limit,after)
    @app.get('/v1/research/{rid}/integrity',dependencies=auth)
    def integrity(rid: UUID): return store.verify(str(rid))
    @app.post('/v1/research/{rid}/jobs',status_code=202,dependencies=auth)
    def submit_job(rid: UUID,req: SubmitJob): return jobs.submit(str(rid),str(req.request_id))
    @app.get('/v1/research/{rid}/jobs',dependencies=auth)
    def list_jobs(rid: UUID,limit: Annotated[int,Query(ge=1,le=100)]=50): return jobs.list(str(rid),limit)
    @app.get('/v1/jobs/{jid}',dependencies=auth)
    def get_job(jid: UUID): return jobs.get(str(jid))
    static=Path(__file__).parent/'station'
    headers={'Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",'X-Content-Type-Options':'nosniff','Cache-Control':'no-store','Referrer-Policy':'no-referrer'}
    @app.get('/',include_in_schema=False)
    def station(): return FileResponse(static/'index.html',headers=headers)
    @app.get('/station/app.js',include_in_schema=False)
    def station_js(): return FileResponse(static/'app.js',media_type='text/javascript',headers=headers)
    @app.get('/station/style.css',include_in_schema=False)
    def station_css(): return FileResponse(static/'style.css',media_type='text/css',headers=headers)
    return app

app=create_app()
