# Algorithm Foundry — graph benchmark v1

An additive, pre-pilot research module, not a new production release. It runs only deterministic bounded synthetic graph workloads, never submitted code.

## Run

After installing the existing package and test extras:

    python -m laap_science.foundry > benchmark.json
    python -m pytest tests/test_foundry.py -q

## Research contract

- Objective: compare established shortest-path algorithms under a nonnegative integer-weight graph constraint.
- Baseline: Bellman-Ford; candidate: Dijkstra; independent reference implementation: Floyd-Warshall.
- Fixed suite: 24 seeded graphs plus singleton, disconnected and parallel-edge cases.
- Falsification: any output mismatch, or candidate aggregate relaxation-edge visits not below baseline.
- Report: versioned schema, per-case input/result digests, counts, scope and review-required flag; outer SHA-256 covers canonical report JSON.
- Edge visits exclude adjacency construction and heap work. They are not wall-clock latency, money saved, or end-to-end compute cost. Fixed tests do not prove universal correctness; algorithms are not novel. Hashes are not signatures, and the reference is not independent institutional replication.

## Integration and commercial gates

Do not automatically elevate a benchmark report to accepted knowledge. A later job-type adapter must preserve queue leases, fencing, authorization, idempotency, provenance and operator review. No API or worker change in this slice. MUG remains the owner of formal proof; only integrate using an inspected, versioned service contract. Do not copy private MUG source into this public repository.

Next, add reproducible runtime/peak-memory experiments with environment manifests, larger and held-out workloads, repeated measurements and uncertainty intervals. Then integrate approved workload identifiers into Science Station and evidence intake; artifact verification and signed manifests remain separate release gates. OIDC, project-level access, PostgreSQL, resource quotas, backup/restore and security review remain blockers for enterprise rollout.

Commercial pilot: a bounded algorithm optimization or regression-analysis project. Deliver baseline and candidate implementations, workload manifest, correctness tests, performance report, explicit limitations and reviewer sign-off. Measure actual customer workloads and cost per accepted improvement before advertising performance or setting an SLA. No biomedical experiment functionality or clinical claims.
