import json
from datetime import datetime

from qp.agent.drafts import INPUT_FIELDS
from qp.engine.models import AssertionResult, Model, Status
from qp.engine.runner import RunSummary
from qp.reports import load_run, recent_reports


class ReportInfo(Model):
    id: int
    started_at: datetime
    base_url: str
    status: str
    total: int
    passed: int
    failed: int
    skipped: int
    errored: int
    pass_rate: float


class CaseRef(Model):
    case_id: str
    title: str


class StatusChange(CaseRef):
    before: Status
    after: Status
    failed_assertions: list[AssertionResult]
    error: str | None
    missing_vars: list[str]


class SkipRoot(CaseRef):
    variable: str
    provider: CaseRef | None
    provider_status: Status | None


class ReportDiff(Model):
    a: ReportInfo
    b: ReportInfo
    pass_rate_delta: float
    changed: list[StatusChange]
    skip_roots: list[SkipRoot]
    added: list[CaseRef]
    removed: list[CaseRef]
    modified: list[CaseRef]
    still_failing: list[CaseRef]


def ref(row):
    return CaseRef(case_id=row.case_id, title=row.case_snapshot["title"])


def request_and_assertions(row):
    fields = INPUT_FIELDS | {"assertions"}
    return json.dumps({key: row.case_snapshot.get(key) for key in fields}, sort_keys=True)


def compare(a: RunSummary, b: RunSummary) -> ReportDiff:
    if (a.module_id, a.module) != (b.module_id, b.module):
        raise ValueError("两份运行记录属于不同模块")
    old = {r.case_id: r for r in a.results}
    current = {r.case_id for r in b.results}
    diff = ReportDiff(
        a=ReportInfo.model_validate(a, from_attributes=True),
        b=ReportInfo.model_validate(b, from_attributes=True),
        pass_rate_delta=b.pass_rate - a.pass_rate,
        changed=[],
        skip_roots=[],
        added=[],
        removed=[ref(r) for r in a.results if r.case_id not in current],
        modified=[],
        still_failing=[],
    )
    providers = {}
    for row in b.results:
        case = ref(row)
        before = old.get(row.case_id)
        if before is None:
            diff.added.append(case)
        else:
            if row.status != before.status:
                diff.changed.append(
                    StatusChange(
                        **case.model_dump(),
                        before=before.status,
                        after=row.status,
                        failed_assertions=[
                            rule for rule in row.assertion_results if not rule.passed
                        ],
                        error=row.error,
                        missing_vars=row.missing_vars,
                    )
                )
            if row.status != "pass" and before.status != "pass":
                diff.still_failing.append(case)
            if request_and_assertions(row) != request_and_assertions(before):
                diff.modified.append(case)
        if row.status == "skip":
            for name in row.missing_vars:
                provider = providers.get(name)
                diff.skip_roots.append(
                    SkipRoot(
                        **case.model_dump(),
                        variable=name,
                        provider=ref(provider) if provider else None,
                        provider_status=provider.status if provider else None,
                    )
                )
        for rule in row.case_snapshot.get("extract", []):
            providers[rule["var"]] = row
    return diff


async def module_diff(factory, module_id, a=None, b=None):
    if (a is None) != (b is None):
        raise ValueError("请同时指定 A、B，或留空比较最近两次报告")
    if a is None:
        recent = await recent_reports(factory, module_id, 2)
        if len(recent) < 2:
            raise ValueError("模块需要至少两份报告")
        b, a = (r.id for r in recent)
    return compare(await load_run(factory, a, module_id), await load_run(factory, b, module_id))
