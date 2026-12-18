# LAAP Science v0.3.0

Scientific cognition kernel: a production-oriented, single-tenant reference service for auditable research registration, evidence intake and operator review. **Not a production release.** No real-world scientific discoveries or formal proofs are claimed.

## Quick start

Python 3.11+; use a virtual environment. Install `python -m pip install -e '.[test]'` and run `python -m pytest -q`.

```bash
export SCIENCE_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
export SCIENCE_DB="$PWD/data/science.db"
python -m uvicorn laap_science.api:app --host 127.0.0.1 --port 8000
```

In a second terminal, export the **same** token via a secure mechanism and run `python examples/run_demo.py`. The example writes a canonical JSON report locally and registers its hash and provenance through the API. It intentionally leaves review to an operator. Do not commit tokens, databases, or confidential inputs. `GET /v1/schema` (authenticated) provides OpenAPI.

## Design

- Typed Scientific IR: objectives, falsification criteria, scope, constraints, declared compute budget (metadata only, no execution API).
- SQLite WAL and atomic transactions; explicit schema version, durable event log and projections.
- UUID idempotency keys with content fingerprints, optimistic version checks, bounded body and list sizes.
- Evidence is a submitted claim about an artifact, **not proof of artifact existence or authenticity**. No automatic elevation to verified knowledge. Contradictory evidence disputes the record; retractions are terminal.
- Hash-linked history, projection verification, and an externally retained trusted head requirement. A database administrator could rewrite all hashes; this is not immutable storage.
- Single deployment operator token, no public multi-tenant access. No arbitrary code execution, external URL fetching, LLM tools, or biological experiment functions.

## Deployment boundaries

`Dockerfile` provides a non-root single-worker image recipe; build and container smoke tests must be run in CI/deployment. Bind to private networks, use TLS via a reverse proxy, rate/timeout limits, an external identity provider, individual reviewer identities, durable backups and audited restoration before exposing to customers. SQLite is deliberately selected for a verifiable single-node slice; migrate to PostgreSQL after testing concurrency and operational requirements. Do not share the file over network storage. No SLA or commercial readiness asserted.

See `docs/ARCHITECTURE.md` for ownership, integration and release gates. GitHub Actions workflow is supplied but has not run remotely.

## Science Station v0.3.0

Open http://127.0.0.1:8000/ and enter the same deployment token. Register a mathematics or algorithms research record; submit the fixed synthetic benchmark, then refresh experiment results. Run the worker separately in the same environment:

```bash
python -m laap_science.worker
```

The worker must use the same `SCIENCE_DB` path as the API. Job results are not automatically accepted as evidence. The station can fill a draft evidence claim with an inconclusive result; review its relevance before submission. The worker handles fixed, small synthetic computations only, not arbitrary code. Queue, leases, retries after lost leases and output digest are durable. Read `docs/SCIENCE_STATION.md` for scope and future release gates. Current API/worker deployment is single-node, private-network only; no general compute quota enforcement, multi-user authorization, real MUG integration, or production SLA.
