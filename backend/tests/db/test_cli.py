import asyncio
from pathlib import Path

import pytest
from typer.testing import CliRunner

from qp import cli

SNAPSHOT = Path(__file__).parents[1] / "fixtures/shop_openapi.json"


@pytest.fixture
async def invoke(session_factory, monkeypatch):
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


async def add_shop(invoke, name="shop"):
    await invoke(
        "service",
        "add",
        "--name",
        name,
        "--base-url",
        "https://shop",
        "--openapi-file",
        SNAPSHOT,
        "--header",
        "Accept=application/json",
    )


async def test_catalog_cli(invoke, tmp_path):
    await add_shop(invoke)
    output = await invoke("service", "list")
    assert all(v in output for v in ("shop", "9", "account", "order"))
    source = tmp_path / "a.yaml"
    source.write_text(
        "service: shop\nmodule: order\ncases: [{title: ok, path: /orders, method: GET}]\n"
    )
    assert "新增 1" in await invoke("import", source, "--dry-run")
    await invoke("import", source, "--no-write-back")
    assert "id:" not in source.read_text()
    dest = tmp_path / "export.yaml"
    await invoke("export", "--module", "order", "-o", dest)
    assert dest.read_text() == await invoke("export", "--module", "order")
    await add_shop(invoke, "other")
    assert "--service" in await invoke("export", "--module", "order", code=2)
    assert "ok" in await invoke("export", "--module", "order", "--service", "shop")
    source.write_text("invalid: true")
    await invoke("import", source, code=2)
