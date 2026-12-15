import pytest
from pydantic import TypeAdapter

from qp.engine.assertions import NON_JSON, evaluate
from qp.engine.models import Assertion


@pytest.mark.parametrize(
    ("spec", "body", "passed"),
    [
        ({"type": "status_eq", "expected": 201}, None, False),
        ({"type": "status_eq", "expected": 200}, NON_JSON, True),
        *[({"type": "json_exists", "path": "x"}, {"x": v}, True) for v in [None, False, 0, ""]],
        ({"type": "json_exists", "path": "x"}, {}, False),
        ({"type": "json_not_exists", "path": "x"}, {}, True),
        ({"type": "json_not_exists", "path": "x"}, {"x": None}, False),
        ({"type": "json_eq", "path": "", "expected": {"x": 1}}, {"x": 1, "y": 2}, False),
        ({"type": "json_eq", "path": "", "expected": [True]}, [1], False),
        ({"type": "json_eq", "path": "", "expected": {"x": 1}}, {"x": 1.0}, True),
        ({"type": "json_eq", "path": "x", "expected": None}, {}, False),
        *[
            ({"type": kind, "path": "x"}, NON_JSON, False)
            for kind in ["json_exists", "json_not_exists"]
        ],
        ({"type": "json_eq", "path": "", "expected": None}, NON_JSON, False),
    ],
)
def test_evaluate(spec, body, passed):
    result = evaluate(TypeAdapter(Assertion).validate_python(spec), 200, body)
    assert result.passed is passed
    if body is NON_JSON and spec["type"] != "status_eq":
        assert result.actual == "<non-JSON response>"
