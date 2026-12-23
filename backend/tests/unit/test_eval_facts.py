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


def account_history(history=None):
    history = history or History()

    def observe(method, path, body, status, data=None, token=None, resource=None):
        case = CaseSpec(
            title="case",
            method=method,
            path=path,
            path_params={"id": 1} if "{id}" in path else {},
        )
        request = {
            "url": "http://sut" + path.replace("{id}", str(resource)),
            "headers": {"Authorization": "Bearer " + token} if token else {},
            "body": body,
        }
        return history.observe(case, request, {"status": status, "body": {"data": data}})

    def login(email, password, status=200, account=1):
        body = {"email": email, "password": password}
        data = {"account_id": account, "access_token": f"t{account}"} if status == 200 else None
        return observe("POST", "/auth/login", body, status, data).credential

    return observe, login


def test_credential_follows_successful_password_changes():
    observe, login = account_history()
    for account, email in ((1, "a@x.org"), (2, "b@x.org")):
        body = {"email": email, "password": "original"}
        observe("POST", "/accounts", body, 201, {"id": account, "email": email})
    assert login("a@x.org", "original") == "initial"
    assert login("A@x.org", "wrong", 401) == "other"
    # A rejected change leaves the password as it was.
    observe("PATCH", "/accounts/{id}", {"password": "short"}, 422, token="t1", resource=1)
    assert login("a@x.org", "original") == "initial"
    assert login("a@x.org", "short", 401) == "other"
    observe("PATCH", "/accounts/{id}", {"nickname": "n"}, 200, {"id": 1}, "t1", 1)
    assert login("a@x.org", "original") == "initial"
    observe("PATCH", "/accounts/{id}", {"password": "changed1"}, 200, {"id": 1}, "t1", 1)
    assert login("a@x.org", "changed1") == "current"
    assert login("a@x.org", "original", 401) == "former"
    assert login("a@x.org", "never", 401) == "other"
    # The other account never changed its password.
    assert login("b@x.org", "original", account=2) == "initial"
    observe("PATCH", "/accounts/{id}", {"password": "original"}, 200, {"id": 1}, "t1", 1)
    assert login("a@x.org", "original") == "current"
    assert login("a@x.org", "changed1", 401) == "former"
    assert login("unknown@x.org", "original", 401) is None
    assert observe("GET", "/orders", None, 401).credential is None


def test_stored_is_the_last_successful_view_of_the_resource():
    observe, _ = account_history()
    created = {"id": 4, "account_id": 1, "quantity": 1, "status": "created"}
    observe("POST", "/orders", {"quantity": 1}, 201, created, "t1")
    assert observe("GET", "/orders/{id}", None, 200, created, "t1", 4).stored["quantity"] == 1
    observe("PATCH", "/orders/{id}", {"quantity": 5}, 200, created | {"quantity": 5}, "t1", 4)
    observe("PATCH", "/orders/{id}", {"quantity": 100}, 422, None, "t1", 4)
    fact = observe("GET", "/orders/{id}", None, 200, created, "t1", 4)
    assert (fact.stored["quantity"], fact.created_body) == (5, {"quantity": 1})
    assert observe("GET", "/orders/{id}", None, 404, None, "t1", 9).stored is None


def test_offline_orders_keep_the_requested_fields():
    from qp.eval.facts import reference_facts
    from qp.eval.tasks import ROOT, EvalTask

    task = EvalTask(
        id="t",
        module="order",
        seed=ROOT / "evals/seeds/order-lite.yaml",
        instruction="i",
        points=[
            {
                "id": "p",
                "kind": "documented",
                "request": {"method": "GET", "path": "/orders/{id}"},
                "basis": "b",
                "expect": {"status": 200},
            }
        ],
        reference=[{}],
    )
    seed = task.seed_cases()
    facts = reference_facts(seed, [])
    read = next(c for c in seed if c.method == "GET")
    assert facts[str(read.id)].stored["quantity"] == 1


def test_a_skipped_request_keeps_the_auth_its_header_shows():
    from qp.eval.match import request_matches
    from qp.eval.tasks import RequestPattern

    history = History()
    observe, login = account_history(history)
    observe("POST", "/accounts", {"email": "a@x.org", "password": "original"}, 201, {"id": 1})
    login("a@x.org", "original")

    def skipped(headers):
        case = CaseSpec(
            title="skip", method="PATCH", path="/orders/{id}", path_params={"id": "{{missing}}"}
        )
        request = {"url": "http://sut/orders/{{missing}}", "headers": headers, "body": {}}
        return history.observe(case, request, None)

    assert skipped({"Authorization": "Bearer t1"}).auth == "valid"
    assert skipped({"Authorization": "Bearer nonsense"}).auth == "invalid"
    assert skipped({}).auth == "none"
    # The token itself is what is missing: nothing can be said about it.
    assert skipped({"Authorization": "Bearer {{token}}"}).auth is None
    pattern = RequestPattern(method="PATCH", path="/orders/{id}", auth="none")
    assert request_matches(pattern, skipped({"Authorization": "Bearer t1"})) is False
