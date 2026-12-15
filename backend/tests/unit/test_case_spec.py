import pytest
from pydantic import ValidationError

from qp.engine.models import CaseSpec

BASE = {"method": "GET", "title": "查单", "path": "/orders/{id}", "path_params": {"id": 1}}


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"method": "HEAD"}, "method"),
        ({"path_params": {}}, "path_params"),
        ({"path_params": {"id": 1, "other": 2}}, "path_params"),
        ({"assertions": [{"type": "bad"}]}, "assertions"),
        ({"assertions": [{"type": "json_eq", "expected": None, "path": "x..y"}]}, "path"),
        ({"extract": [{"var": "run_id", "path": "data"}]}, "var"),
        ({"extract": [{"var": "not-valid", "path": "data"}]}, "var"),
    ],
)
def test_invalid(changes, field):
    with pytest.raises(ValidationError, match=field):
        CaseSpec.model_validate(BASE | changes)


def test_null_body():
    assert CaseSpec(**BASE).body_type == "none"
    assert CaseSpec(**BASE, body_type="json").body_type == "json"
    assert CaseSpec(**BASE, body=None).body_type == "json"
