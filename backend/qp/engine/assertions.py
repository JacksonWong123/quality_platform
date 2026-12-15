from qp.engine.jsonpath import MISSING, resolve
from qp.engine.models import Assertion, AssertionResult
from qp.engine.render import stringify

NON_JSON = object()


def json_equal(left, right):
    if isinstance(left, bool) != isinstance(right, bool):
        return False
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(json_equal(v, right[k]) for k, v in left.items())
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            json_equal(a, b) for a, b in zip(left, right, strict=True)
        )
    return left == right


def evaluate(assertion: Assertion, status: int, body) -> AssertionResult:
    kind = assertion.type
    expected = getattr(assertion, "expected", None)
    path = getattr(assertion, "path", None)
    if kind == "status_eq":
        actual = status
        passed = actual == expected
    elif body is NON_JSON:
        actual = "<non-JSON response>"
        passed = False
    else:
        actual = resolve(body, path)
        if kind == "json_eq":
            passed = actual is not MISSING and json_equal(actual, expected)
        elif kind == "json_exists":
            passed = actual is not MISSING
        else:
            passed = actual is MISSING
    missing = actual is MISSING
    observed = "<missing>" if missing else stringify(actual)
    message = f"{kind} {path or ''} expected={stringify(expected)} actual={observed}"
    return AssertionResult(
        type=kind,
        path=path,
        expected=expected,
        actual=None if missing else actual,
        missing=missing,
        passed=passed,
        message=message,
    )
