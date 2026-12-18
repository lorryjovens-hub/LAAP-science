# Cognitive Compiler and structure transfer: graph slice v1

## Research proposition
Given an explicitly declared static directed graph with nonnegative additive integer edge costs, a typed mapping into the same mathematical problem permits reuse of established shortest-path algorithms. This is a narrow engineering proposition, not proof of ECT or a new algorithm.

Domain adapters currently distinguish network latency (ms, fixed additive link costs only), spatial simulation (mm, graph abstraction only, not physical control), and workflow transitions (cost points, alternative state transitions only, not dependency scheduling). Congestion, geometric collision constraints, dynamic weights, parallel dependency scheduling, and mixed units are outside scope. Input semantics must be supplied and independently reviewed; a domain label is not evidence of semantic validity.

## Usage
```python
from laap_science.compiler import GraphTask, evaluate
task = GraphTask('network_latency', 'ms', ('a','b','c'),
                 (('a','b',3),('a','c',9),('b','c',2)), 'a')
result = evaluate(task)
assert result['report']['distances']['c'] == 5
```

Compile produces a canonical graph, domain-bound plan digest, and declarative DAG. Evaluate uses only fixed implementations in-process; it is not a generic DAG executor, does not execute externally supplied plans, and never accepts arbitrary source code. Baseline, candidate, and reference must agree on exact distances; disagreement returns no accepted distances. No automatic evidence promotion. Edge visit counts are not latency measurements. SHA-256 is not a signature.

## Evidence and next gates
Local standalone module suite: 19 tests, including 14 new compiler cases and 5 existing Foundry cases. Full repository CI must run on the updated head. The three domain tests intentionally use the same graph to demonstrate reuse, not generalization to independently collected domain datasets.

Next: build heterogeneous synthetic workloads with held-out topology families, add counterexample search and scope-specific validators, compile approved job identifiers to the existing durable worker and attach reviewed evidence via existing ResearchIR APIs. MUG integration needs a real inspected versioned service contract; do not import private MUG code into this public repo. No change to API, worker, identity or database in this slice. Commercial claims require realistic workloads, performance measurements, isolation, identity and independent review.
