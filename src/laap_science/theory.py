"""Bounded symbolic search over integer functions; no arbitrary expression execution."""
from itertools import combinations, product
import hashlib
import json

BASIS = ('1', 'x', 'x^2', 'x^3', 'abs(x)', 'parity(x)')
COEFFICIENTS = (-3, -2, -1, 1, 2, 3)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def _basis(x):
    return (1, x, x*x, x*x*x, abs(x), x % 2)


def _validate_splits(*splits):
    seen = set()
    for points in splits:
        if type(points) not in (list, tuple) or not 4 <= len(points) <= 64:
            raise ValueError('each split requires 4 to 64 observations')
        for p in points:
            if type(p) not in (list, tuple) or len(p) != 2:
                raise ValueError('invalid observation')
            x, y = p
            if type(x) is not int or type(y) is not int or abs(x) > 100 or abs(y) > 10**8 or x in seen:
                raise ValueError('invalid or overlapping observation')
            seen.add(x)


def _candidates():
    yield (0,) * len(BASIS)
    for k in (1, 2):
        for indices in combinations(range(len(BASIS)), k):
            for weights in product(COEFFICIENTS, repeat=k):
                c = [0] * len(BASIS)
                for i, w in zip(indices, weights):
                    c[i] = w
                yield tuple(c)


def _predict(c, features):
    return sum(a*b for a, b in zip(c, features))


def _error(c, rows):
    return sum(abs(_predict(c, f)-y) for f, y in rows)


def discover(train, validation, test):
    """Select using training alone; validation and test never change the candidate."""
    _validate_splits(train, validation, test)
    train, validation, test = (sorted(map(tuple, s)) for s in (train, validation, test))
    rows = [(_basis(x), y) for x, y in train]
    candidates = list(_candidates())
    def score(c):
        return (_error(c, rows), sum(v != 0 for v in c), sum(abs(v) for v in c))
    ranked = sorted(candidates, key=lambda c: (score(c), c))
    winner = ranked[0]
    baseline = min((c for c in candidates if not any(c[2:])), key=lambda c: (score(c), c))
    ties = sum(score(c) == score(winner) for c in candidates)
    def assess(c, points):
        mismatches = [{'x': x, 'observed': y, 'predicted': _predict(c, _basis(x))}
                      for x, y in points if _predict(c, _basis(x)) != y]
        return {'count': len(points), 'absolute_error_sum': sum(abs(p['observed']-p['predicted']) for p in mismatches),
                'mismatch_count': len(mismatches), 'first_counterexample': mismatches[0] if mismatches else None}
    outcomes = {name: assess(winner, s) for name, s in [('train', train), ('validation', validation), ('test', test)]}
    base = {name: assess(baseline, s) for name, s in [('train', train), ('validation', validation), ('test', test)]}
    status = ('ambiguous' if ties > 1 else 'counterexample_found' if any(a['mismatch_count'] for a in outcomes.values()) else 'supported_on_observations')
    report = {'schema': 'laap.theory.integer.v1', 'basis': list(BASIS), 'coefficient_bound': 3, 'max_terms': 2,
              'candidate_count': len(candidates), 'candidate': list(winner), 'affine_baseline': list(baseline),
              'training_score_ties': ties, 'status': status, 'outcomes': outcomes, 'baseline_outcomes': base,
              'anomaly_detected': base['train']['mismatch_count'] > 0,
              'data_sha256': digest([train, validation, test]), 'review_required': True,
              'limitations': 'Exact finite integer observations, fixed grammar; no proof, real-world discovery, or causal inference.'}
    return {'report': report, 'report_sha256': digest(report)}


def demo():
    train_x = (-6, -5, -3, -2, -1, 0, 1, 2, 4, 5)
    val_x = (-8, -4, 3, 7)
    test_x = (-12, -9, 8, 11)
    cases = {'affine': lambda x: 2*x-1, 'quadratic': lambda x: 2*x*x+1,
             'cubic': lambda x: x*x*x-2*x, 'absolute': lambda x: 2*abs(x)-1,
             'parity': lambda x: x+2*(x%2), 'outside_grammar': lambda x: x**4}
    return {name: discover(*[[(x, f(x)) for x in xs] for xs in (train_x, val_x, test_x)]) for name, f in cases.items()}


if __name__ == '__main__':
    print(json.dumps(demo(), indent=2))
