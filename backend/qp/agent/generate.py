from dataclasses import dataclass, field

from pydantic_ai import Agent, ModelRetry, RunContext
from pydantic_ai.messages import ToolReturnPart
from pydantic_ai.usage import UsageLimits

from qp.agent.deps import AssistantDeps, DraftResult, GenerationContext, scoped_module
from qp.agent.drafts import (
    DraftSet,
    endpoint_pairs,
    long_literal_errors,
    module_rows,
    validate_drafts,
)
from qp.agent.model import run_model
from qp.agent.prompts import GENERATOR
from qp.agent.tools import READ_TOOLS
from qp.db.models import Case
from qp.io.cases_yaml import find_module


@dataclass(kw_only=True)
class GeneratorDeps(AssistantDeps):
    warnings: list[str] = field(default_factory=list)


generator_agent = Agent(
    None,
    output_type=DraftSet,
    deps_type=GeneratorDeps,
    tools=READ_TOOLS,
    instructions=GENERATOR,
    retries=2,
    max_tool_concurrency=1,
)


async def context_description(deps: GenerationContext) -> str:
    async with deps.session_factory() as session:
        module, service = await find_module(session, deps.module, deps.service)
        titles = []
        for case_id in deps.selected_case_ids:
            row = await session.get(Case, str(case_id))
            if row is None or row.module_id != module.id:
                raise ValueError(f"用例不属于当前模块: {case_id}")
            titles.append(f"{row.title} ({row.id})")
    return f"当前服务 {service}，当前模块 {module.name}。选中用例：{', '.join(titles) or '无'}。"


@generator_agent.output_validator
async def check_output(ctx: RunContext[GeneratorDeps], output: DraftSet) -> DraftSet:
    read = {
        p.tool_name
        for message in ctx.messages
        for p in message.parts
        if isinstance(p, ToolReturnPart) and p.outcome == "success"
    }
    async with ctx.deps.session_factory() as session:
        module = await scoped_module(session, ctx.deps)
        cases = await module_rows(session, module.id)
        endpoints = await endpoint_pairs(session, module.service_id)
    errors, warnings = validate_drafts(output, [r.spec() for r in cases], endpoints)
    errors.extend(long_literal_errors(output))
    for name in ("list_cases", "get_endpoint_spec"):
        if name not in read:
            errors.append(f"请先调用 {name} 核实依据")
    if errors:
        raise ModelRetry("\n".join(errors))
    ctx.deps.warnings = warnings
    return output


async def generate_drafts(
    ctx: GenerationContext,
    instruction: str,
    *,
    model=None,
    previous: DraftSet | None = None,
    feedback: str | None = None,
    usage=None,
) -> DraftResult:
    deps = GeneratorDeps(
        session_factory=ctx.session_factory,
        service=ctx.service,
        module=ctx.module,
        selected_case_ids=ctx.selected_case_ids,
    )
    if previous is not None:
        instruction += f"\n上一批草稿：{previous.model_dump_json()}"
    if feedback:
        instruction += f"\n修改意见：{feedback}"
    result = await generator_agent.run(
        instruction,
        instructions=await context_description(deps),
        deps=deps,
        model=run_model(generator_agent, model),
        usage=usage,
        usage_limits=UsageLimits(request_limit=(usage.requests if usage else 0) + 15),
    )
    return DraftResult(
        drafts=result.output,
        warnings=deps.warnings,
        messages=result.all_messages(),
        usage=result.usage,
    )
