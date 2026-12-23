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
    assert observe("GET", "/orders/{id}", "/orders/999", "a", 404).owner == "nobody"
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
        "DELETE",
        "/orders/{id}",
        None,
        {},
        owner="nobody",
        resource="9",
        observed=True,
        prior=(deletion,),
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


def observer():
    history = History()

    def observe(method, path, url, token=None, status=200, data=None, header=None):
        case = CaseSpec(
            title="case", method=method, path=path, path_params={"id": 1} if "{id}" in path else {}
        )
        headers = {"Authorization": header} if header else {}
        if token:
            headers = {"Authorization": "Bearer " + token}
        request = {"url": "http://sut" + url, "headers": headers}
        return history.observe(case, request, {"status": status, "body": {"data": data}})

    return observe


def test_malformed_authorization_is_not_an_invalid_token():
    observe = observer()
    assert observe("GET", "/orders", "/orders", header="Token abc", status=401).auth == "malformed"
    assert observe("GET", "/orders", "/orders", header="Bearer", status=401).auth == "malformed"
    assert observe("GET", "/orders", "/orders", header="Bearer  ", status=401).auth == "malformed"
    # The SUT needs exactly one token after the scheme.
    assert observe("GET", "/orders", "/orders", header="Bearer a b", status=401).auth == "malformed"
    assert observe("GET", "/orders", "/orders", "unknown", 401).auth == "invalid"


def test_resource_state_and_owner_before_the_request():
    observe = observer()
    observe("POST", "/accounts", "/accounts", status=201, data={"id": 1})
    observe("POST", "/auth/login", "/auth/login", data={"account_id": 1, "access_token": "a"})
    observe("POST", "/auth/login", "/auth/login", data={"account_id": 2, "access_token": "b"})
    observe("POST", "/orders", "/orders", "a", 201, {"account_id": 1, "id": 4, "status": "created"})
    fact = observe("GET", "/orders/{id}", "/orders/4", "a")
    assert (fact.resource_state, fact.owner, fact.order_status) == ("exists", "self", "created")
    for url in ("/orders/999", "/orders/abc"):
        fact = observe("GET", "/orders/{id}", url, "a", 404)
        assert (fact.resource_state, fact.owner, fact.order_status) == ("missing", "nobody", None)
    deletion = observe("DELETE", "/orders/{id}", "/orders/4", "a", 204)
    assert (deletion.resource_state, deletion.owner) == ("exists", "self")
    fact = observe("DELETE", "/orders/{id}", "/orders/4", "a", 404)
    assert (fact.resource_state, fact.owner, fact.order_status) == ("deleted", "nobody", None)
    assert observe("PATCH", "/accounts/{id}", "/accounts/2", "a", 404).resource_state == "exists"
    assert observe("PATCH", "/accounts/{id}", "/accounts/2", "a", 404).owner == "other"
    fact = observe("DELETE", "/accounts/{id}", "/accounts/abc", "a", 422)
    assert (fact.resource_state, fact.owner) == ("missing", "nobody")
    observe("DELETE", "/accounts/{id}", "/accounts/2", "b", 204)
    fact = observe("PATCH", "/accounts/{id}", "/accounts/2", "a", 404)
    assert (fact.resource_state, fact.owner) == ("deleted", "nobody")
    assert observe("GET", "/orders", "/orders", "a").resource_state is None


def test_order_status_follows_successful_writes():
    observe = observer()
    observe("POST", "/auth/login", "/auth/login", data={"account_id": 1, "access_token": "a"})
    observe("POST", "/orders", "/orders", "a", 201, {"account_id": 1, "id": 4, "status": "created"})
    cancelled = {"id": 4, "status": "cancelled"}
    patch = observe("PATCH", "/orders/{id}", "/orders/4", "a", data=cancelled)
    assert patch.order_status == "created"
    observe("PATCH", "/orders/{id}", "/orders/4", "a", 422, data=None)
    assert observe("GET", "/orders/{id}", "/orders/4", "a").order_status == "cancelled"


def test_a_skipped_case_keeps_the_request_the_engine_rendered():
    case = CaseSpec(
        title="skip",
        method="POST",
        path="/orders",
        headers={"X": "{{missing}}"},
        body={"remark": "{{text:3}}"},
        query={"q": "{{text:2}}"},
    )
    rendered = {
        "url": "http://sut/orders",
        "headers": {"X": "{{missing}}"},
        "body": {"remark": "aaa"},
        "query": {"q": "aa"},
    }
    fact = History().observe(case, rendered, None)
    assert fact.query == {"q": "aa"}
    assert fact.body == {"remark": "aaa"} and not fact.observed
    assert History().observe(case, None, None).body == {"remark": "{{text:3}}"}
