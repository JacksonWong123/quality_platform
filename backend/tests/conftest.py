import asyncio
import os
from pathlib import Path

import pytest
import pytest_asyncio
from alembic import command
from alembic.config import Config
from pydantic_ai import models
from sqlalchemy import MetaData
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker
from typer.testing import CliRunner

from qp import cli
from qp.db.session import make_engine

models.ALLOW_MODEL_REQUESTS = False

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


@pytest.fixture
async def invoke(session_factory, monkeypatch):
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    loop = asyncio.get_running_loop()

    async def with_db(action, *args, **kwargs):
        future = asyncio.run_coroutine_threadsafe(action(session_factory, *args, **kwargs), loop)
        return await asyncio.wrap_future(future)

    monkeypatch.setattr(cli, "with_db", with_db)

    async def call(*args, code=0):
        result = await asyncio.to_thread(CliRunner().invoke, cli.app, list(map(str, args)))
        assert result.exit_code == code, (result.output, result.exception)
        return result.output

    return call
