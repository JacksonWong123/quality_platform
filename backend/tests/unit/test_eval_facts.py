from qp.engine.models import CaseSpec
from qp.eval.facts import History


def test_lifecycle_and_missing_resource():
    history = History()

    def observe(method, path, url, token=None, status=200, data=None):
        case = CaseSpec(
            title="case", method=method, path=path, path_params={"id": 1} if "{id}" in path else {}
        )
        request = {
            "url": "http://sut" + url,
            "headers": {"Authorization": "Bearer " + token} if token else {},
        }
        return history.observe(case, request, {"status": status, "body": {"data": data}})

    observe("POST", "/auth/login", "/auth/login", data={"account_id": 1, "access_token": "a"})
    observe("POST", "/auth/login", "/auth/login", data={"account_id": 2, "access_token": "b"})
    observe("POST", "/orders", "/orders", "a", 201, {"account_id": 1, "id": 4})
    assert observe("GET", "/orders/{id}", "/orders/4", "b").owner == "other"
    assert observe("GET", "/orders/{id}", "/orders/4", "a").owner == "self"
    assert observe("GET", "/orders/{id}", "/orders/999", "a", 404).owner is None
    assert observe("GET", "/orders", "/orders", "absent", 401).auth == "invalid"
    assert observe("DELETE", "/accounts/{id}", "/accounts/1", "a", 204).auth == "valid"
    assert observe("GET", "/orders", "/orders", "a", 401).auth == "deleted"
    assert observe("GET", "/orders", "/orders", None, 401).auth == "none"


def test_deleted_order_cannot_match_an_owned_live_order():
    from qp.eval.facts import Fact
    from qp.eval.match import request_matches
    from qp.eval.tasks import RequestPattern

    deletion = Fact(
        "DELETE", "/orders/{id}", None, {}, owner="self", resource="9", response_status=204
    )
    repeated = Fact(
        "DELETE", "/orders/{id}", None, {}, resource="9", observed=True, prior=(deletion,)
    )
    assert (
        request_matches(
            RequestPattern(method="DELETE", path="/orders/{id}", owner="self"), repeated
        )
        is False
    )


def test_absent_email_is_known():
    from qp.eval.match import request_matches
    from qp.eval.tasks import RequestPattern

    case = CaseSpec(title="register", method="POST", path="/accounts")
    pattern = RequestPattern(method="POST", path="/accounts", email_state="case_variant")
    for body in ({}, {"email": None}, {"email": 1}):
        fact = History().observe(case, {"headers": {}, "body": body}, {"status": 422})
        assert fact.email_state == "absent"
        assert request_matches(pattern, fact) is False
