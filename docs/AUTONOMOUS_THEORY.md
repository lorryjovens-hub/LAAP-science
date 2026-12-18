# Autonomous Theory Engine — bounded integer discovery v1

Research slice, not a general scientific discovery model. The six basis functions are 1, x, x^2, x^3, abs(x), parity(x). Search includes zero, one or two terms with nonzero integer weights in [-3,3]: 1+6*6+15*36=577 candidates. Rank lexicographically by training absolute error, nonzero term count, then absolute coefficient sum; deterministic coefficient tie break is not evidence. The score is a complexity heuristic, not a calibrated MDL code.

Training, validation and test x values must be disjoint; candidate selection only sees training labels. Test is an evaluation split, not an externally blinded benchmark. Every split reports error and first observed mismatch; ties are marked ambiguous even if mismatches exist. This checks supplied observations, not universal counterexample search. Affine baseline is selected under the same coefficient constraints. Exact integer data only; no noise, arbitrary expressions, external code execution or automatic knowledge acceptance.

Run after installing the package:
    python -m laap_science.theory
    python -m pytest tests/test_theory.py -q

Five in-grammar synthetic functions recover their preset coefficients; the x^4 negative control is not accepted. Local standalone tests: 13 passed. Full repository CI must be checked for this head. Synthetic recovery is not novel scientific discovery. No model, network, biology, API or worker change.

Next: blinded generated tasks with out-of-grammar and noise controls; explicit grammar/version manifests, independent exact evaluators, budgeted active queries over safe synthetic functions, calibration and false acceptance metrics. Wire only allowlisted fixed job types into the durable queue, preserve request fingerprints and lease fencing, and review evidence before attaching it to ResearchIR. Existing worker has one fixed job type; no arbitrary tasks should be accepted. MUG adapter must use a verified public service contract, not private source. Commercial readiness requires deployment isolation, individual identities, audit, real customer workloads and performance metrics.
