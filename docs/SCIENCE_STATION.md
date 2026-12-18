# Science Station: architecture and product plan

## Scope of v0.3

A private single-tenant research workspace. The public Git repository contains only software and synthetic fixtures; the research service itself is not intended to be public. Browser UI and API share an origin. The deployment token lives in page memory only. Use TLS outside loopback. A separate worker claims fixed benchmark jobs through SQLite transactions, with expiring leases and fencing tokens. It never runs submitted code or calls external tools. Queue size and attempts are bounded; the declared research compute budget is metadata, not a general execution quota. Results are separate from the evidence ledger; an operator must review relevance and submit evidence. A successful job does not establish a hypothesis. The existing hash chain is not independently tamper-proof. The result digest identifies canonical JSON, not a signed artifact. Do not expose sensitive research or use shared network filesystems.

## Target ownership

- Science owns project, hypothesis, evidence, experiment and review contracts, durable orchestration, research station and artifact provenance.
- MUG owns formal mathematical knowledge, proof checking, and mathematical research. Integrate via versioned APIs; never share databases or copy private sources into this public repository.
- LAAP NEXUS owns model inference, embeddings and modality interfaces. Model outputs are candidate proposals rather than verdicts.
- Genesis owns engineering handoff and delivery. Accept only scoped artifacts and benchmark reports with explicit verification status.
- LAAP ID owns user identity. The current deployment token is temporary; future OIDC identity and scoped service credentials must enforce per-project access and reviewer separation.

## Product information architecture

1. Observatory: public scientific literature, curated claims, anomaly summaries, source links and explicit validation status.
2. Research workspace: project registry, research question, competing hypotheses, falsification criteria, budget and collaboration.
3. Experiment lab: approved computational tasks, queue, runs, comparisons, artifact hashes, replay and reproducibility.
4. Evidence room: citations, counterexamples, independent reviews, revision history and scoped conclusions.
5. Mathematics universe: MUG-backed structural maps and proofs, with exact assumptions and formal verification metadata.
6. Algorithm Foundry: benchmarked engineering artifacts, licenses, baselines, constraints, regression tests and SDK handoff.
7. Enterprise governance: tenants, identity, role separation, quota, billing, audit, retention and export.

The first product slice is 2–4, demonstrated with synthetic mathematics. Items 1 and 5–7 are not implemented in this release. No biological experiment orchestration, pathogen engineering or automatic scientific acceptance is included. Public biology material, if later added, should be limited to curated, non-operational scholarly context with safety review.

## Release gates

- v0.4: PostgreSQL migration with concurrent integration tests, OIDC and per-project authorization, signed artifact manifests, backup/restore, worker metrics and durable cancellation.
- v0.5: source provenance and MUG adapter against actual versioned interface, graph queries, blinded math benchmarks, independent proof verifier.
- v0.6: isolated allowlisted computational tasks, reproducible environment IDs, strict resource budgets, approval gates and model gateway.
- v0.8: Algorithm Foundry pilot with equal-budget baseline evaluation and scoped engineering artifacts.
- v1.0: enterprise readiness only after security review, load/failure testing, privacy controls, verified deployments and paid pilot validation.

## Commercial validation

Start with one paid pilot: computational algorithm optimization or research reproducibility, not autonomous wet-lab work. Measure time to reproducible result, verified performance change, cost per accepted result, false acceptance rate, and customer willingness to renew. Do not claim generalized scientific discovery on synthetic tests.
