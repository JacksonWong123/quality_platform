from dataclasses import dataclass, field
from urllib.parse import urlsplit

from qp.agent.drafts import plan_order
from qp.engine.http import build_request
from qp.engine.models import CaseSpec


@dataclass
class Fact:
    method: str
    path: str
    body: object
    query: dict
    auth: str | None = None
    owner: str | None = None
    resource: str | None = None
    email_state: str | None = None
    observed: bool = False
    prior: tuple = field(default=(), repr=False)

    actor: str | None = None
    response_status: int | None = None

    created_body: dict | None = None
    owned_total: int | None = None
    # State of the addressed resource before this request: exists, deleted or missing.
    resource_state: str | None = None
    order_status: str | None = None

    @classmethod
    def literal(cls, case):
        return cls(case.method, case.path, case.body, case.query)


class History:
    def __init__(self):
        self.tokens = {}
        self.deleted = set()
        self.accounts = set()
        self.orders = {}
        self.removed_orders = set()
        self.order_status = {}
        self.creations = {}
        self.emails = {}
        self.previous = []

    def observe(self, case, request, response):
        if response is None:
            return Fact.literal(case)
        headers = {k.lower(): v for k, v in request["headers"].items()}
        auth_header = headers.get("authorization")
        scheme, _, credential = (auth_header or "").partition(" ")
        credential = credential.strip()
        account = None
        if not auth_header:
            auth = "none"
        elif scheme.lower() != "bearer" or not credential:
            auth = "malformed"
        else:
            account = self.tokens.get(credential)
            auth = "invalid"
            if account is not None:
                auth = "deleted" if account in self.deleted else "valid"
        resource = urlsplit(request["url"]).path.rsplit("/", 1)[-1] if "{id}" in case.path else None
        lifecycle, owner_id, status = self.resource(case.path, resource)
        owner = None
        if account is not None and lifecycle is not None:
            if lifecycle != "exists":
                owner = "nobody"
            elif owner_id is not None:
                owner = "self" if owner_id == account else "other"
        body = request.get("body")
        email = body.get("email") if isinstance(body, dict) else None
        state = "absent" if isinstance(body, dict) else None
        if isinstance(email, str):
            existing = self.emails.get(email.lower())
            state = "new"
            if existing:
                original, identifier = existing
                if identifier in self.deleted:
                    state = "deleted"
                else:
                    state = "duplicate" if original == email else "case_variant"
        fact = Fact(
            case.method,
            case.path,
            body,
            request.get("query", {}),
            auth,
            owner,
            resource,
            state,
            True,
            tuple(self.previous),
            actor=account,
            created_body=self.creations.get((case.path, resource)),
            owned_total=sum(owner == account for owner in self.orders.values())
            if account is not None
            else None,
            response_status=response["status"],
            resource_state=lifecycle,
            order_status=status,
        )
        self.previous.append(fact)
        payload = response.get("body")
        data = payload.get("data") if isinstance(payload, dict) else None
        op = case.method, case.path, response["status"]
        if isinstance(data, dict):
            if (
                case.method == "POST"
                and response["status"] == 201
                and "id" in data
                and isinstance(body, dict)
            ):
                self.creations[case.path + "/{id}", str(data["id"])] = body
            if (
                op == ("POST", "/auth/login", 200)
                and "access_token" in data
                and "account_id" in data
            ):
                self.tokens[data["access_token"]] = str(data["account_id"])
                self.accounts.add(str(data["account_id"]))
            elif op == ("POST", "/accounts", 201) and "id" in data and isinstance(email, str):
                self.accounts.add(str(data["id"]))
                self.emails[email.lower()] = (email, str(data["id"]))
            elif op == ("POST", "/orders", 201) and {"id", "account_id"} <= data.keys():
                self.orders[str(data["id"])] = str(data["account_id"])
                self.order_status[str(data["id"])] = data.get("status")
            elif op == ("PATCH", "/orders/{id}", 200) and resource in self.orders:
                self.order_status[resource] = data.get("status", self.order_status.get(resource))
        if op == ("DELETE", "/accounts/{id}", 204):
            self.deleted.add(resource)
        elif op == ("DELETE", "/orders/{id}", 204):
            self.orders.pop(resource, None)
            self.order_status.pop(resource, None)
            self.removed_orders.add(resource)
        return fact

    def resource(self, path, resource):
        """Return the state, owner and order status of a resource as known from earlier requests."""
        if path == "/orders/{id}":
            if resource in self.orders:
                return "exists", self.orders[resource], self.order_status.get(resource)
            return ("deleted" if resource in self.removed_orders else "missing"), None, None
        if path == "/accounts/{id}":
            if resource in self.deleted:
                return "deleted", None, None
            if resource in self.accounts:
                return "exists", resource, None
            return "missing", None, None
        return None, None, None


def execution_facts(results):
    history = History()
    return {
        r.case_id: history.observe(
            CaseSpec.model_validate(r.case_snapshot),
            r.request,
            r.response if r.status in ("pass", "fail") else None,
        )
        for r in results
    }


def reference_facts(seed, drafts):
    """Statically follow setup and extraction declarations during offline task validation."""
    cases = {str(c.id): c for c in seed}
    order = plan_order(cases, drafts)
    cases.update({str(d.target_case_id or d.key): d.case for d in drafts})
    history = History()
    variables = {"run_id": "offline123"}
    facts = {}
    for position, identifier in enumerate(order, 1):
        case = cases[identifier]
        request, rules, missing = build_request(case, "http://offline", {}, variables)
        if missing:
            facts[identifier] = Fact.literal(case)
            continue
        status = next((r.expected for r in rules if r.type == "status_eq"), None)
        if status is None:
            status = offline_status(history, case, request)
        data = {}
        email = (
            (request["body"] or {}).get("email", "") if isinstance(request["body"], dict) else ""
        )
        if case.method == "POST" and status in (200, 201):
            if case.path == "/accounts":
                data = {"id": position, "email": email}
            elif case.path == "/auth/login":
                data = {
                    "access_token": f"token-{position}",
                    "account_id": history.emails.get(email.lower(), ("", position))[1],
                }
            elif case.path == "/orders":
                header = next(
                    (v for k, v in request["headers"].items() if k.lower() == "authorization"), ""
                )
                data = {
                    "id": position,
                    "account_id": history.tokens.get(header.removeprefix("Bearer ")),
                    "status": "created",
                }
        elif case.method == "PATCH" and status == 200 and isinstance(request["body"], dict):
            data = dict(request["body"])
        facts[identifier] = history.observe(
            case, request, {"status": status, "body": {"data": data}}
        )
        for extract in case.extract:
            field_name = extract.path.removeprefix("data.")
            if field_name in data:
                variables[extract.var] = data[field_name]
    return facts


def offline_status(history, case, request):
    """Guess the SUT's answer for a reference case that asserts no status (unspecified points)."""
    header = next((v for k, v in request["headers"].items() if k.lower() == "authorization"), "")
    scheme, _, credential = header.partition(" ")
    account = history.tokens.get(credential.strip()) if scheme.lower() == "bearer" else None
    if case.path not in ("/accounts", "/auth/login") and (
        account is None or account in history.deleted
    ):
        return 401
    if "{id}" in case.path:
        resource = urlsplit(request["url"]).path.rsplit("/", 1)[-1]
        lifecycle, owner, _ = history.resource(case.path, resource)
        if lifecycle != "exists" or owner != account:
            return 404
    return {"POST": 201, "DELETE": 204}.get(case.method, 200)
