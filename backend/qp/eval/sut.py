import asyncio
import os
from typing import Protocol

from sqlalchemy import MetaData, text
from sqlalchemy.engine import make_url

from qp.config import Settings
from qp.db.session import make_engine
from qp.eval.tasks import ROOT


def checked_url(database_url):
    url = make_url(database_url)
    if not (url.database or "").endswith("_eval") or url.database in {
        "qp_eval",
        make_url(Settings().eval_database_url).database,
    }:
        raise ValueError("QP_EVAL_SUT_DATABASE_URL must name a separate _eval database")
    return url


async def reset_database(database_url):
    url = checked_url(database_url)
    engine = make_engine(url)

    def drop_tables(conn):
        if conn.scalar(text("SELECT DATABASE()")) != url.database:
            raise ValueError("connected SUT database differs from URL")
        schema = MetaData()
        schema.reflect(conn, resolve_fks=False)
        schema.drop_all(conn)

    try:
        async with engine.begin() as conn:
            await conn.run_sync(drop_tables)
    finally:
        await engine.dispose()


class SutController(Protocol):
    async def configure(self, bug: str | None) -> dict: ...


async def compose(args, env, cwd):
    process = await asyncio.create_subprocess_exec(*args, env=env, cwd=cwd)
    if await process.wait():
        raise ValueError("docker compose up failed")


class ExternalSut:
    def __init__(self, base_url, client):
        self.base_url = base_url.rstrip("/")
        self.client = client

    async def check(self, bug):
        response = await self.client.get(self.base_url + "/healthz")
        response.raise_for_status()
        health = response.json()
        if health.get("bugs") != ([bug] if bug else []):
            raise ValueError(f"SUT bugs mismatch: expected {bug}, got {health.get('bugs')}")
        return health

    async def configure(self, bug):
        if bug:
            raise ValueError("external SUT supports --bugs none")
        return await self.check(None)


class ComposeSut(ExternalSut):
    def __init__(self, base_url, client, execute=compose):
        super().__init__(base_url, client)
        self.execute = execute
        self.database_url = Settings().eval_sut_database_url

    async def configure(self, bug, *, restore=False):
        env = dict(os.environ, SUT_BUGS=bug or "")
        env.pop("SUT_DATABASE_URL", None)
        if not restore:
            url = checked_url(self.database_url)
            if url.host in {"localhost", "127.0.0.1", "::1"}:
                url = url.set(host="mysql", port=3306)
            env["SUT_DATABASE_URL"] = url.render_as_string(hide_password=False)
            env["SUT_PBKDF2_ITERATIONS"] = "1000"
        await self.execute(
            ["docker", "compose", "up", "-d", "--wait", "--force-recreate", "--no-deps", "sut"],
            env,
            ROOT,
        )
        return await self.check(bug)
