from dataclasses import dataclass
from time import perf_counter

import httpx

from qp.engine.assertions import NON_JSON, evaluate
from qp.engine.http import build_request, send
from qp.engine.jsonpath import MISSING, resolve
from qp.engine.models import CaseOutcome, CaseSpec, Scope


@dataclass(frozen=True)
class Context:
    base_url: str
    common_headers: dict
    scope: Scope
    client: httpx.AsyncClient


async def execute_case(case: CaseSpec, variables: dict, ctx: Context) -> CaseOutcome:
    started = perf_counter()
    outcome = CaseOutcome(status="error")
    try:
        request, rules, missing = build_request(case, ctx.base_url, ctx.common_headers, variables)
        outcome.request = request
        if missing:
            outcome.missing_vars = sorted(missing)
            if ctx.scope == "single":
                outcome.error = "单条运行只有 run_id，可用 --from 从上游用例开始"
            else:
                outcome.status = "skip"
            return outcome
        response, body = await send(ctx.client, request)
    except (ValueError, httpx.HTTPError, httpx.InvalidURL) as exc:
        outcome.error = f"{type(exc).__name__}: {exc}"
        return outcome
    finally:
        outcome.duration_ms = round((perf_counter() - started) * 1000)
    outcome.response = response
    outcome.assertion_results = [evaluate(rule, response["status"], body) for rule in rules]
    outcome.status = "fail"
    if all(result.passed for result in outcome.assertion_results):
        extracted = {}
        for rule in case.extract:
            value = MISSING if body is NON_JSON else resolve(body, rule.path)
            if value is not MISSING:
                extracted[rule.var] = value
            elif rule.required:
                outcome.error = f"提取失败，缺少必需路径 {rule.path!r}"
                return outcome
        variables.update(extracted)
        outcome.extracted = extracted
        outcome.status = "pass"
    return outcome
