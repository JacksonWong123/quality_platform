import os

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.engine import make_url

from sut.config import Settings
from sut.db import Base
from sut.main import create_app


@pytest.fixture(scope="session")
async def app():
    url = os.getenv("SUT_TEST_DATABASE_URL", "mysql+asyncmy://qp:qp@127.0.0.1:3306/shop_test")
    if not (make_url(url).database or "").endswith("_test"):
        raise ValueError("SUT_TEST_DATABASE_URL must point to a database ending in _test")
    application = create_app(Settings(database_url=url, bugs=""))
    engine = application.state.engine
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
        yield application
    finally:
        await engine.dispose()


@pytest.fixture
async def client(app):
    app.state.bugs.clear()
    async with app.state.engine.begin() as conn:
        await conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        try:
            for table in reversed(Base.metadata.sorted_tables):
                await conn.execute(text(f"TRUNCATE TABLE `{table.name}`"))
        finally:
            await conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://sut") as http:
        yield http
