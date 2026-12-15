from contextlib import asynccontextmanager
from dataclasses import dataclass
from uuid import uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import delete, text
from sqlalchemy.engine import make_url

from qp.db.base import Base
from qp.db.models import Case
from qp.engine.models import CaseSpec
from qp.eval.tasks import ROOT
from qp.io.cases_yaml import find_module
from qp.io.openapi import sync_service


@asynccontextmanager
async def evaluation_lock(engine):
    # Serialise fresh migrations and SUT configuration changes across CLI processes.
    async with engine.connect() as conn:
        acquired = await conn.scalar(text("SELECT GET_LOCK('qp_eval_run', 0)"))
        if acquired != 1:
            raise ValueError("another evaluation is using this MySQL/SUT environment")
        try:
            yield
        finally:
            await conn.execute(text("SELECT RELEASE_LOCK('qp_eval_run')"))


async def prepare_database(engine, fresh=False):
    database = make_url(engine.url).database
    if not database or not database.endswith("_eval"):
        raise ValueError("QP_EVAL_DATABASE_URL must end in _eval")

    def migrate(conn):
        if conn.scalar(text("SELECT DATABASE()")) != database:
            raise ValueError("connected evaluation database differs from URL")
        config = Config(ROOT / "backend/alembic.ini")
        config.attributes["connection"] = conn
        command.upgrade(config, "head")
        if fresh:
            for table in reversed(Base.metadata.sorted_tables):
                conn.execute(delete(table))

    async with engine.begin() as conn:
        await conn.run_sync(migrate)


@dataclass
class Workspace:
    service: str
    module_id: int
    seed: list[CaseSpec]


async def create_workspace(factory, task, document, base_url):
    service = f"eval-{uuid4().hex}"
    await sync_service(factory, name=service, base_url=base_url, document=document)
    async with factory.begin() as session:
        module, _ = await find_module(session, task.module, service)
        seed = [c.model_copy(update={"id": uuid4()}) for c in task.seed_cases()]
        for position, case in enumerate(seed):
            session.add(
                Case(module_id=module.id, position=position, **case.model_dump(mode="json"))
            )
        return Workspace(service, module.id, seed)
