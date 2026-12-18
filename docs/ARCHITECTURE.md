# Architecture and release gates

## Scientific cognition

The proposed Evolutionary Cognition Theory (ECT) treats cognition as state evolution under observations, goals, evidence and policy. Its novelty and performance are unproven. A scientific IR explicitly records a hypothesis, scope, resource budget and falsification criteria. Evidence remains typed and provenance-bearing; an authenticated operator can mark evaluated or supported, never formally verified. The state machine is intentionally conservative: disputed claims can be retracted, or superseded by a new research record; no silent edits. No automated promotion into model weights.

## Ownership

- LAAP Science owns research IR, evidence intake, research lifecycle and future orchestration.
- LAAP-MUG owns mathematics, formal verification and the mathematical knowledge graph. Its README describes migration in progress, not a production release. This slice does not assume any existing MUG API.
- LAAP NEXUS owns model inference and representation; LAAP identity/protocol owns identity and device control. Future service integration must use versioned contracts and explicit scopes.

## API semantics

`POST /v1/research` registers a claim; `POST /v1/research/{id}/evidence` appends evidence; `POST /v1/research/{id}/review` records the operator's state decision. Request UUIDs are globally unique per deployment. Repeating the exact request replays its original result; a different payload with the same request UUID is rejected. Every mutation requires expected_version except registration. The event log is queryable with bounded pagination. Integrity checks compare event chains with projected research/evidence state; they cannot establish the truth of submitted evidence. No deletion API. All routes except liveness require the same deployment token.

## Future integration contract (proposal, not implemented)

MUG adapter accepts research UUID, schema version, typed statement, math domain and artifact digest. Returns immutable source URI, tool/version, result, limitations and evidence artifact digest. The formal verification service must attest an actual checked proof against a pinned environment; operator-submitted formal proof claims never receive automatic formal verification. Integration tests must use the real MUG contract after repository inspection.

## Release gates

1. Test PostgreSQL migration and recovery, artifact storage with content verification, signed external checkpoints, tenant isolation and individual reviewer identities.
2. Add OIDC, authorization, audit actor binding, rate limits, secret management and observability. Perform security review and deployment load/failure testing.
3. Implement real MUG adapter and read-only literature connectors with licensing and provenance review. Add independent benchmark suites, leakage checks, and calibrated acceptance thresholds.
4. Implement approved deterministic tools only; future isolated computation requires quotas, timeouts, no-network default, artifact controls, human approval and domain safety review. No autonomous biological experiment execution.
5. Deliver Algorithm Foundry pilot: compare baseline/optimized code for fixed benign algorithm workloads, check correctness, measure runtime and cost, package artifacts; no arbitrary execution of untrusted code until sandboxing is validated. Measure reproducibility and cost per accepted result before commercial commitments.
