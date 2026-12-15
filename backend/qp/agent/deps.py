from dataclasses import dataclass, field
from uuid import UUID

import httpx
from pydantic_ai.messages import ModelMessage
from pydantic_ai.usage import RunUsage
from sqlalchemy.ext.asyncio import async_sessionmaker

from qp.agent.drafts import DraftSet
from qp.engine.models import Model
from qp.io.cases_yaml import find_module


class DraftResult(Model):
    drafts: DraftSet
    warnings: list[str]
    messages: list[ModelMessage]
    usage: RunUsage


class DraftBatch(DraftResult):
    saved_keys: set[str] = set()


@dataclass(kw_only=True)
class GenerationContext:
    session_factory: async_sessionmaker
    module: str
    service: str | None = None
    selected_case_ids: tuple[UUID, ...] = ()


@dataclass(kw_only=True)
class AssistantDeps(GenerationContext):
    base_url: str | None = None
    http_client: httpx.AsyncClient | None = None
    batches: dict[str, DraftBatch] = field(default_factory=dict)


async def scoped_module(session, deps: GenerationContext, module=None):
    current, service = await find_module(session, deps.module, deps.service)
    if module and module != current.name:
        return (await find_module(session, module, service))[0]
    return current
