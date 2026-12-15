import json
from pathlib import Path

from sqlalchemy import select

from qp.db.models import Endpoint, Module, Service
from qp.io.openapi import sync_service


async def test_sync(session_factory):
    doc = json.loads((Path(__file__).parents[1] / "fixtures/shop_openapi.json").read_text())

    async def sync(document, url="https://shop"):
        await sync_service(
            session_factory, name="shop", base_url=url, document=document, common_headers={"x": "v"}
        )

    await sync(doc)
    await sync(doc)
    async with session_factory() as s:
        rows = (await s.scalars(select(Endpoint))).all()
        assert len(rows) == 9 and all(not row.is_deleted for row in rows)
        assert all('"$ref"' not in json.dumps(row.spec) for row in rows)
        assert set(await s.scalars(select(Module.name))) == {"account", "order"}
    await sync({**doc, "paths": {}})
    async with session_factory() as s:
        assert all(await s.scalars(select(Endpoint.is_deleted)))
        assert len((await s.scalars(select(Module))).all()) == 2
    await sync(doc, "https://new")
    async with session_factory() as s:
        assert not any(await s.scalars(select(Endpoint.is_deleted)))
        service = (await s.scalars(select(Service))).one()
        assert (
            service.base_url == "https://new"
            and service.openapi_spec == doc
            and service.common_headers == {"x": "v"}
        )
