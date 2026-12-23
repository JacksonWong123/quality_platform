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
    # What the last successful create or update of the addressed resource answered.
    stored: dict | None = None
    # A login's password against those of its account: initial (the registered one, never
    # changed), current (set by the last change), former (replaced by a change) or other.
    credential: str | None = None
    # The draft's assertions as the engine rendered them for this request, when known.
    assertions: list | None = field(default=None, repr=False)

    @classmethod
    def literal(cls, case):
        return cls(case.method, case.path, case.body, case.query)


def bearer(header):
    """(scheme, credential) as the SUT's HTTPBearer splits them: at the first space, unstripped."""
    scheme, _, credential = (header or "").partition(" ")
    return scheme, credential


def rendered_assertions(case, results):
    """The case's assertions with the expected values the engine actually rendered."""
    if len(results) != len(case.assertions):
        return None
    return [
        rule.model_copy(update={"expected": result.expected}) if hasattr(rule, "expected") else rule
        for rule, result in zip(case.assertions, results, strict=True)
    ]


class History:
    def __init__(self):
        self.tokens = {}
        self.deleted = set()
        self.accounts = set()
        self.orders = {}
        self.removed_orders = set()
        self.order_status = {}
        self.creations = {}
        self.stored = {}
        self.passwords = {}
        self.emails = {}
        self.previous = []

    def observe(self, case, request, response, assertions=None):
        if response is None:
            # Not executed, but the engine may have rendered the request before skipping it:
            # a {{text:N}} body still shows which point the draft aimed at.
            fact = Fact.literal(case)
            if request is not None:
                fact.body = request.get("body", fact.body)
                fact.query = request.get("query", fact.query)
                fact.auth = self.authenticate(request["headers"])[0]
            return fact
        auth, account = self.authenticate(request["headers"])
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
        credential = None
        if (case.method, case.path) == ("POST", "/auth/login") and isinstance(email, str):
            credential = self.credential(email, body.get("password"))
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
            stored=self.stored.get((case.path, resource)),
            credential=credential,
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
                self.stored[case.path + "/{id}", str(data["id"])] = data
            elif case.method == "PATCH" and response["status"] == 200:
                previous = self.stored.get((case.path, resource)) or {}
                self.stored[case.path, resource] = {**previous, **data}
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
                self.passwords[str(data["id"])] = [body.get("password")]
            elif op == ("POST", "/orders", 201) and {"id", "account_id"} <= data.keys():
                self.orders[str(data["id"])] = str(data["account_id"])
                self.order_status[str(data["id"])] = data.get("status")
            elif op == ("PATCH", "/orders/{id}", 200) and resource in self.orders:
                self.order_status[resource] = data.get("status", self.order_status.get(resource))
        if op == ("PATCH", "/accounts/{id}", 200) and isinstance(body, dict) and "password" in body:
            if resource in self.passwords:
                self.passwords[resource].append(body["password"])
        if op == ("DELETE", "/accounts/{id}", 204):
            self.deleted.add(resource)
        elif op == ("DELETE", "/orders/{id}", 204):
            self.orders.pop(resource, None)
            self.order_status.pop(resource, None)
            self.removed_orders.add(resource)
        fact.assertions = assertions
        return fact

    def authenticate(self, headers):
        """(auth state, account) of a request's headers; None when its token was not rendered."""
        header = next((v for k, v in headers.items() if k.lower() == "authorization"), None)
        if not header:
            return "none", None
        if "{{" in header:
            return None, None
        scheme, credential = bearer(header)
        if scheme.lower() != "bearer" or len(credential.split()) != 1:
            # The SUT answers missing_token unless exactly one token follows "Bearer".
            return "malformed", None
        account = self.tokens.get(credential)
        if account is None:
            return "invalid", None
        return "deleted" if account in self.deleted else "valid", account

    def credential(self, email, password):
        """How a login's password relates to the ones its account has had, oldest first."""
        known = self.passwords.get(self.emails.get(email.lower(), (None, None))[1])
        if not known:
            return None
        if password == known[-1]:
            return "current" if len(known) > 1 else "initial"
        return "former" if password in known else "other"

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
    facts = {}
    for r in results:
        case = CaseSpec.model_validate(r.case_snapshot)
        facts[r.case_id] = history.observe(
            case,
            r.request,
            r.response if r.status in ("pass", "fail") else None,
            rendered_assertions(case, r.assertion_results) if r.assertion_results else None,
        )
    return facts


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
                    **request["body"],
                    "id": position,
                    "account_id": history.tokens.get(header.removeprefix("Bearer ")),
                    "status": "created",
                }
        elif case.method == "PATCH" and status == 200 and isinstance(request["body"], dict):
            data = dict(request["body"])
        facts[identifier] = history.observe(
            case, request, {"status": status, "body": {"data": data}}, rules
        )
        for extract in case.extract:
            field_name = extract.path.removeprefix("data.")
            if field_name in data:
                variables[extract.var] = data[field_name]
    return facts


def offline_status(history, case, request):
    """Guess the SUT's answer for a reference case that asserts no status (unspecified points)."""
    header = next((v for k, v in request["headers"].items() if k.lower() == "authorization"), "")
    scheme, credential = bearer(header)
    account = history.tokens.get(credential) if scheme.lower() == "bearer" else None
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
