import json
import re
from collections import Counter
from pathlib import Path
from typing import Literal
from uuid import uuid4

from pydantic import Field, JsonValue, PrivateAttr, field_validator, model_validator
from ruamel.yaml import YAML

from qp.agent.drafts import DraftSet, long_literal_errors, validate_drafts
from qp.engine.models import Model
from qp.io.cases_yaml import parse_document

ROOT = Path(__file__).resolve().parents[3]
TASKS = ROOT / "evals/tasks"
FIXTURE = ROOT / "backend/tests/fixtures/shop_openapi.json"
TYPES = {
    "string": str,
    "integer": int,
    "float": float,
    "boolean": bool,
    "null": type(None),
    "object": dict,
    "array": list,
}
Kind = Literal["documented", "implied", "unspecified"]
RuleType = Literal["status_eq", "json_exists", "json_not_exists", "json_eq"]


def read_yaml(path):
    return parse_yaml(path.read_bytes())


def parse_yaml(data):
    return YAML(typ="safe").load(data.decode("utf-8"))


def validate_pattern(node):
    if not isinstance(node, dict):
        return
    for op, arg in node.items():
        if not op.startswith("$"):
            validate_pattern(arg)
        elif op in {"$regex", "$not_regex"} and isinstance(arg, str):
            try:
                re.compile(arg)
            except re.error as exc:
                raise ValueError(f"{op}: {exc}") from exc
        elif op in {"$len", "$len_gt"} and type(arg) is int and arg >= 0:
            continue
        elif (
            op == "$len_between"
            and isinstance(arg, list)
            and len(arg) == 2
            and all(type(n) is int and n >= 0 for n in arg)
            and arg[0] <= arg[1]
        ):
            continue
        elif op == "$integral" and isinstance(arg, bool):
            continue
        elif op in {"$gt", "$lt"} and type(arg) in (float, int):
            continue
        elif op == "$type" and isinstance(arg, str) and arg in TYPES:
            continue
        elif op == "$in" and isinstance(arg, list):
            continue
        elif op == "$contains" and isinstance(arg, str):
            continue
        else:
            raise ValueError(f"invalid operator or argument: {op} {arg}")


def matches_value(pattern, value):
    if not isinstance(pattern, dict):
        return type(pattern) is type(value) and pattern == value
    for key, arg in pattern.items():
        if not key.startswith("$"):
            if (
                not isinstance(value, dict)
                or key not in value
                or not matches_value(arg, value[key])
            ):
                return False
        elif key == "$type":
            if type(value) is not TYPES[arg]:
                return False
        elif key == "$in":
            if not any(matches_value(item, value) for item in arg):
                return False
        elif key in ("$len", "$len_gt"):
            if not isinstance(value, (str, list, dict)):
                return False
            if len(value) != arg if key == "$len" else len(value) <= arg:
                return False
        elif key == "$len_between":
            if not isinstance(value, (str, list, dict)) or not arg[0] <= len(value) <= arg[1]:
                return False
        elif key == "$integral":
            if type(value) not in (int, float) or (type(value) is int or value.is_integer()) != arg:
                return False
        elif key in ("$gt", "$lt"):
            if type(value) not in (int, float) or (value <= arg if key == "$gt" else value >= arg):
                return False
        elif key == "$contains":
            if not isinstance(value, str) or arg not in value:
                return False
        elif key in ("$regex", "$not_regex"):
            if not isinstance(value, str) or bool(re.search(arg, value)) != (key == "$regex"):
                return False
        else:
            raise ValueError(f"unknown operator {key}")
    return True


class RequestPattern(Model):
    method: Literal["GET", "POST", "PATCH", "DELETE", "PUT"]
    path: str
    body: dict[str, JsonValue] = Field(default_factory=dict)
    query: dict[str, JsonValue] = Field(default_factory=dict)
    auth: Literal["none", "malformed", "invalid", "valid", "deleted"] | None = None
    owner: Literal["self", "other"] | None = None
    email_state: Literal["new", "duplicate", "case_variant", "deleted"] | None = None
    # State of the addressed resource before the request.
    resource_state: Literal["exists", "deleted", "missing"] | None = None
    order_status: Literal["created", "cancelled"] | None = None
    # Login only: the password against those the account has had.
    credential: Literal["initial", "current", "former", "other"] | None = None
    different_actor: bool = False
    after: "RequestPattern | None" = None
    # Only inside `after`: the predecessor's response status (default: any 2xx).
    status: int | None = Field(default=None, ge=100, le=599)

    @field_validator("body", "query")
    @classmethod
    def check_operators(cls, value):
        validate_pattern(value)
        return value


class Scenario(Model):
    id: str = Field(pattern=r"^[a-z0-9-]+$")
    request: RequestPattern

    @field_validator("request")
    @classmethod
    def status_only_in_after(cls, request):
        if request.status is not None:
            raise ValueError("request.status is only allowed inside after")
        return request


class Covered(Scenario):
    status: int | None = Field(default=None, ge=100, le=599)
    # A covered request with a body must have exactly these keys, plus any optional ones.
    optional: list[str] = Field(default_factory=list)


class Expect(Model):
    status: int = Field(ge=100, le=599)
    json_paths: dict[str, JsonValue] = Field(default_factory=dict, alias="json")

    @field_validator("json_paths")
    @classmethod
    def validate_expectations(cls, paths):
        for path, spec in paths.items():
            if not isinstance(spec, dict):
                continue
            if len(spec) == 1:
                op, arg = next(iter(spec.items()))
                if (
                    op in {"$request_body", "$created_body", "$stored", "$after_body"}
                    and isinstance(arg, str)
                    and arg.strip()
                ):
                    continue
                if op == "$owned_total" and arg is True:
                    continue
            try:
                validate_pattern(spec)
            except ValueError as exc:
                raise ValueError(f"{path}: {exc}") from exc
        return paths


class AllowRule(Model):
    type: RuleType
    path: str = Field(pattern=r"\S")

    def permits(self, rule):
        path = getattr(rule, "path", None)
        return (
            rule.type == self.type
            and isinstance(path, str)
            and (path == self.path or path.startswith((f"{self.path}.", f"{self.path}[")))
        )


class Point(Scenario):
    kind: Kind
    basis: str = Field(min_length=1)
    expect: Expect | None = None
    allow: list[RuleType | AllowRule] = Field(default_factory=list)
    action: Literal["create", "update"] | None = None

    @model_validator(mode="after")
    def check_expect(self):
        if (self.kind == "unspecified") != (self.expect is None):
            raise ValueError("unspecified points omit expect; other points require it")
        if any(getattr(a, "type", a) == "status_eq" for a in self.allow):
            raise ValueError("unspecified points cannot allow a status assertion")
        return self

    def allows(self, rule):
        return any(a == rule.type if isinstance(a, str) else a.permits(rule) for a in self.allow)


class EvalTask(Model):
    _source_bytes: bytes = PrivateAttr(default=b"")
    # The seed as first read: every repeat and the recorded hash use this one snapshot.
    _seed_bytes: bytes | None = PrivateAttr(default=None)
    id: str = Field(pattern=r"^[a-z0-9-]{1,60}$")
    module: Literal["order", "account"]
    seed: Path
    instruction: str = Field(min_length=1)
    points: list[Point] = Field(min_length=1)
    covered: list[Covered] = Field(default_factory=list)
    bugs: list[str] = Field(default_factory=list)
    reference: list[dict] = Field(min_length=1)

    @model_validator(mode="after")
    def unique_ids(self):
        ids = [p.id for p in [*self.points, *self.covered]]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate point id")
        return self

    @property
    def seed_bytes(self):
        if self._seed_bytes is None:
            self._seed_bytes = self.seed.read_bytes()
        return self._seed_bytes

    def seed_cases(self):
        doc = parse_document(parse_yaml(self.seed_bytes))
        if doc.module != self.module:
            raise ValueError(f"{self.id}: seed module mismatch")
        return [case.model_copy(update={"id": uuid4()}) for case in doc.cases]

    def reference_set(self, seed):
        drafts = []
        for raw in self.reference:
            draft = raw.copy()
            for field in ("target_case_id", "insert_after"):
                anchor = draft.get(field)
                if isinstance(anchor, str) and anchor.startswith("@title:"):
                    ids = [c.id for c in seed if c.title == anchor[7:]]
                    if len(ids) != 1:
                        raise ValueError(f"{self.id}: ambiguous or missing anchor {anchor}")
                    draft[field] = str(ids[0])
            drafts.append(draft)
        return DraftSet(summary="参考答案", covered=[], drafts=drafts)


def load_tasks(directory):
    tasks = []
    for path in sorted(Path(directory).glob("*.yaml")):
        try:
            source = path.read_bytes()
            task = EvalTask.model_validate(parse_yaml(source))
            task._source_bytes = source
            task.seed = (path.parent / task.seed).resolve()
            task.seed_bytes  # noqa: B018 - read now, with the task file
            tasks.append(task)
        except Exception as exc:
            raise ValueError(f"{path}: {exc}") from exc
    if not tasks or any(n > 1 for n in Counter(t.id for t in tasks).values()):
        raise ValueError(f"{directory}: no tasks or duplicate task id")
    return tasks


def check_tasks(tasks, bugs, fixture=FIXTURE):
    from qp.eval.facts import reference_facts
    from qp.eval.match import assess

    spec = json.loads(fixture.read_text())
    ops = {(m.upper(), p) for p, methods in spec["paths"].items() for m in methods}
    for bug in bugs.values():
        for endpoint in [*bug.endpoints, *bug.observed_at]:
            if tuple(endpoint.split(" ", 1)) not in ops:
                raise ValueError(f"{bug.name}: unknown endpoint {endpoint}")
    for task in tasks:
        if unknown := set(task.bugs) - set(bugs):
            raise ValueError(f"{task.id}: unknown bugs {sorted(unknown)}")
        for point in [*task.points, *task.covered]:
            request = point.request
            while request:
                if (request.method, request.path) not in ops:
                    raise ValueError(f"{task.id}/{point.id}: unknown endpoint")
                request = request.after
        seed = task.seed_cases()
        drafts = task.reference_set(seed)
        errors, warnings = validate_drafts(drafts, seed, ops)
        # References must pass the generator's own output check.
        errors += long_literal_errors(drafts)
        if errors or any("缺少上游变量" in w for w in warnings):
            raise ValueError(f"{task.id}: {errors + warnings}")
        facts = reference_facts(seed, drafts.drafts)
        _, hits = assess(task, drafts.drafts, seed, facts, reference_facts(seed, []))
        if missed := {p.id for p in task.points} - hits:
            raise ValueError(f"{task.id}: reference misses {sorted(missed)}")
