from uuid import uuid4

import pytest
from sqlalchemy import delete, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import async_sessionmaker

from qp.agent.drafts import apply_drafts
from qp.db.models import Case, Endpoint, Module, Service
from tests.unit.test_drafts import batch, draft


async def seed(session, name="shop"):
    service = Service(name=name, base_url="https://shop")
    session.add(service)
    await session.flush()
    module = Module(name="order", service_id=service.id)
    session.add_all(
        [module, Endpoint(method="GET", path="/orders", service_id=service.id, spec={})]
    )
    await session.flush()
    old = Case(
        id=str(uuid4()), module_id=module.id, position=0, title="old", method="GET", path="/orders"
    )
    session.add(old)
    await session.flush()
    return module.id, old.id


async def test_save_selected_and_revalidate(session_factory):
    async with session_factory.begin() as s:
        module, old = await seed(s)
        drafts = batch(
            draft("rev", action="update", target_case_id=old),
            draft("a", insert_after=old),
            draft("b", insert_after="a"),
        )
        saved = await apply_drafts(s, module, drafts, ["rev", "b"])
        assert list(saved.created) == ["b"] and list(map(str, saved.updated)) == [old]
        rows = (await s.scalars(select(Case).order_by(Case.position))).all()
        assert [(r.title, r.position) for r in rows] == [("rev", 0), ("b", 1)]
        await s.execute(delete(Case).where(Case.id == old))
        with pytest.raises(ValueError):
            await apply_drafts(s, module, drafts)
        assert (await s.scalars(select(Case.title))).all() == ["b"]


async def test_save_serializes_other_writers(db_engine):
    factory = async_sessionmaker(db_engine, expire_on_commit=False)
    async with factory.begin() as s:
        module, old = await seed(s, str(uuid4()))
        service_id = (await s.get(Module, module)).service_id
    try:
        async with factory.begin() as first:
            await apply_drafts(first, module, batch(draft()), [])
            async with factory.begin() as second:
                with pytest.raises(OperationalError, match="3572|NOWAIT"):
                    await second.scalar(
                        select(Case).where(Case.id == old).with_for_update(nowait=True)
                    )
    finally:
        async with factory.begin() as s:
            await s.execute(delete(Case).where(Case.module_id == module))
            await s.execute(delete(Module).where(Module.id == module))
            await s.execute(delete(Endpoint).where(Endpoint.service_id == service_id))
            await s.execute(delete(Service).where(Service.id == service_id))
