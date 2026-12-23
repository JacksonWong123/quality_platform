import json
from collections import defaultdict
from typing import Literal
from uuid import UUID, uuid4

from pydantic import Field, model_validator
from sqlalchemy import select

from qp.db.models import Case, Endpoint, Module
from qp.engine.models import CaseSpec, Model
from qp.engine.render import GENERATED, LIMITS, PLACEHOLDER, RESERVED, placeholders


class CaseDraft(Model):
    key: str = Field(min_length=1)
    action: Literal["create", "update"]
    target_case_id: UUID | None = None
    insert_after: str | None = None
    case: CaseSpec
    coverage: str = Field(min_length=1)
    basis: str = Field(min_length=1)
    needs_confirmation: bool = False
    confirmation_note: str | None = None
    is_prerequisite: bool = False

    @model_validator(mode="after")
    def check_action(self):
        if self.case.id is not None:
            raise ValueError("case.id 必须为空")
        if (self.action == "update") != (self.target_case_id is not None):
            raise ValueError("只有 update 必须指定 target_case_id")
        if self.action == "update" and self.insert_after is not None:
            raise ValueError("update 保留原位置，请移除 insert_after")
        if self.needs_confirmation and not self.confirmation_note:
            raise ValueError("请说明需要确认的内容")
        return self


class CoveredPoint(Model):
    point: str
    case_id: UUID


class DraftSet(Model):
    summary: str
    covered: list[CoveredPoint]
    drafts: list[CaseDraft]


def plan_order(existing_ids, drafts, selected_keys=None) -> list[str]:
    existing = list(map(str, existing_ids))
    existing_set = set(existing)
    keys = [d.key for d in drafts]
    if len(set(keys)) != len(keys) or existing_set.intersection(keys):
        raise ValueError("草稿 key 重复或与已有 UUID 冲突")
    selected = set(keys if selected_keys is None else selected_keys)
    if unknown := selected.difference(keys):
        raise ValueError(f"未知草稿 key: {sorted(unknown)}")

    # Each earlier key resolves to its surviving anchor, even when omitted.
    anchors = {}
    children = defaultdict(list)
    updated = set()
    for draft in drafts:
        if draft.action == "update":
            target = str(draft.target_case_id)
            if target not in existing_set or target in updated:
                raise ValueError(f"{draft.key}: 更新目标不存在或重复 {target}")
            updated.add(target)
            anchors[draft.key] = target
            continue
        anchor = draft.insert_after
        if anchor in anchors:
            anchor = anchors[anchor]
        elif anchor is not None and anchor not in existing_set:
            raise ValueError(f"{draft.key}: 锚点不存在或前向引用 {anchor}")
        if draft.key in selected:
            children[anchor].append(draft.key)
            anchors[draft.key] = draft.key
        else:
            anchors[draft.key] = anchor

    order = []
    stack = list(reversed(existing + children[None]))
    while stack:
        item = stack.pop()
        order.append(item)
        stack.extend(reversed(children[item]))
    return order


INPUT_FIELDS = {"method", "path", "path_params", "query", "headers", "body", "body_type"}


def same_input(a: CaseSpec, b: CaseSpec) -> bool:
    # Preserve differences between JSON booleans and numbers.
    return json.dumps(a.model_dump(include=INPUT_FIELDS), sort_keys=True) == json.dumps(
        b.model_dump(include=INPUT_FIELDS), sort_keys=True
    )


def requires(case):
    values = [case.path_params, case.query, case.headers, case.body]
    values.extend(getattr(rule, "expected", None) for rule in case.assertions)
    return placeholders(values)


LONG_LITERAL = 100


def literal_strings(value, path):
    if isinstance(value, dict):
        for key, child in value.items():
            yield from literal_strings(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from literal_strings(child, f"{path}[{index}]")
    elif isinstance(value, str):
        yield path, value


def long_literal_errors(draft_set: DraftSet):
    """Hand-written long strings, and generated ones the engine cannot render, in request
    inputs or expected values; explanations are exempt."""
    errors = []
    for draft in draft_set.drafts:
        case = draft.case
        fields = {name: getattr(case, name) for name in ("path_params", "query", "headers", "body")}
        for index, rule in enumerate(case.assertions):
            if hasattr(rule, "expected"):
                fields[f"assertions[{index}].expected"] = rule.expected
        for name, value in fields.items():
            for path, text in literal_strings(value, f"{draft.key}.case.{name}"):
                length = len(PLACEHOLDER.sub("", GENERATED.sub("", text)))
                if length >= LONG_LITERAL:
                    errors.append(
                        f"{path} 含 {length} 个手写字符，"
                        "请改用 {{text:N}} 或 {{email:N}} 生成恰好 N 个字符"
                    )
                for token in RESERVED.findall(text):
                    if not GENERATED.fullmatch(token):
                        errors.append(
                            f"{path} 的 {token} 写法不对，应为 {{{{text:N}}}} 或 {{{{email:N}}}}，"
                            "N 为正整数"
                        )
                for kind, n in GENERATED.findall(text):
                    low, high = LIMITS[kind]
                    if not low <= int(n) <= high:
                        errors.append(f"{path} 的 {{{{{kind}:{n}}}}} 超出范围，N 须在 {low}–{high}")
    return errors


def validate_drafts(draft_set: DraftSet, module_cases: list[CaseSpec], endpoints):
    existing = {str(c.id): c for c in module_cases}
    errors = []
    warnings = []
    for covered in draft_set.covered:
        if str(covered.case_id) not in existing:
            errors.append(f"covered: 未找到用例 {covered.case_id}")
    for draft in draft_set.drafts:
        case = draft.case
        if (case.method, case.path) not in endpoints:
            errors.append(f"{draft.key}: 未找到接口 {case.method} {case.path}")
        for old in module_cases:
            if old.id != draft.target_case_id and same_input(case, old):
                warnings.append(f"{draft.key}: 输入与「{old.title}」重复")
    try:
        order = plan_order(existing, draft_set.drafts)
    except ValueError as exc:
        return [*errors, str(exc)], warnings

    changed = {
        str(d.target_case_id) if d.action == "update" else d.key: d for d in draft_set.drafts
    }
    available = {"run_id"}
    # Track the most recent draft that overwrote an available value. A later
    # extraction supersedes it, so subsequent consumers are attributed correctly.
    overwritten = {}
    for item in order:
        draft = changed.get(item)
        case = draft.case if draft else existing[item]
        used = requires(case)
        if draft and (missing := used - available):
            warnings.append(f"{draft.key}: 缺少上游变量 {', '.join(sorted(missing))}")
        if item in existing:
            for name in sorted(used.intersection(overwritten)):
                warnings.append(f"{overwritten[name]}: 覆盖变量 {name}，影响「{case.title}」")
        for rule in case.extract:
            overwritten.pop(rule.var, None)
            if draft and rule.var in available:
                overwritten[rule.var] = draft.key
            available.add(rule.var)
    return errors, warnings


class SaveResult(Model):
    created: dict[str, UUID]
    updated: list[UUID]


async def module_rows(session, module_id, *, lock=False):
    query = select(Case).where(Case.module_id == module_id).order_by(Case.position, Case.id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    return list(await session.scalars(query))


async def endpoint_pairs(session, service_id):
    return set(
        (
            await session.execute(
                select(Endpoint.method, Endpoint.path).where(
                    Endpoint.service_id == service_id, Endpoint.is_deleted.is_(False)
                )
            )
        ).all()
    )


async def apply_drafts(session, module_id, draft_set: DraftSet, keys=None) -> SaveResult:
    # Lock the parent too: an empty module has no case row to serialize on.
    module = await session.scalar(select(Module).where(Module.id == module_id).with_for_update())
    if module is None:
        raise ValueError("模块不存在")
    existing = {r.id: r for r in await module_rows(session, module_id, lock=True)}
    errors, _ = validate_drafts(
        draft_set,
        [r.spec() for r in existing.values()],
        await endpoint_pairs(session, module.service_id),
    )
    if errors:
        raise ValueError("\n".join(errors))
    order = plan_order(existing, draft_set.drafts, keys)
    selected = None if keys is None else set(keys)
    result = SaveResult(created={}, updated=[])
    for draft in draft_set.drafts:
        if selected is not None and draft.key not in selected:
            continue
        values = draft.case.model_dump(mode="json", exclude={"id"})
        if draft.target_case_id is None:
            case_id = uuid4()
            row = Case(id=str(case_id), module_id=module_id, **values)
            session.add(row)
            existing[draft.key] = row
            result.created[draft.key] = case_id
        else:
            row = existing[str(draft.target_case_id)]
            for name, value in values.items():
                setattr(row, name, value)
            result.updated.append(draft.target_case_id)
    for position, identifier in enumerate(order):
        existing[identifier].position = position
    await session.flush()
    return result
