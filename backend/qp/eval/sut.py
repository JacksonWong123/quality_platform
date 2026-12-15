import asyncio
import os
from typing import Protocol

from qp.eval.tasks import ROOT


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

    async def configure(self, bug, *, restore=False):
        env = dict(os.environ, SUT_BUGS=bug or "")
        if not restore:
            env["SUT_PBKDF2_ITERATIONS"] = "1000"
        await self.execute(
            ["docker", "compose", "up", "-d", "--wait", "--force-recreate", "--no-deps", "sut"],
            env,
            ROOT,
        )
        return await self.check(bug)
