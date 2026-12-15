import os
from pathlib import Path

import pytest
import pytest_asyncio
from alembic import command
from alembic.config import Config
from sqlalchemy import MetaData
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker

from qp.db.session import make_engine

BACKEND = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def test_url():
    url = os.getenv("QP_TEST_DATABASE_URL", "mysql+asyncmy://qp:qp@127.0.0.1:3306/qp_test")
    if not (make_url(url).database or "").endswith("_test"):
        raise ValueError("QP_TEST_DATABASE_URL must name a dedicated _test database")
    return url


@pytest_asyncio.fixture(scope="session")
async def db_engine(test_url):
    engine = make_engine(test_url)

    def rebuild(conn):
        schema = MetaData()
        schema.reflect(conn)
        schema.drop_all(conn)
        cfg = Config(BACKEND / "alembic.ini")
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")

    try:
        async with engine.begin() as conn:
            await conn.run_sync(rebuild)
        yield engine
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def connection(db_engine):
    async with db_engine.connect() as conn:
        transaction = await conn.begin()
        try:
            yield conn
        finally:
            await transaction.rollback()


@pytest.fixture
def session_factory(connection):
    return async_sessionmaker(
        connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )
