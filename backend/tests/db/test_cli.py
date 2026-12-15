import re
from pathlib import Path

import httpx
from ruamel.yaml import YAML

SNAPSHOT = Path(__file__).parents[1] / "fixtures/shop_openapi.json"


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


async def test_run_exit_codes(invoke, respx_mock, tmp_path, monkeypatch):
    await add_shop(invoke)
    source = tmp_path / "a.yaml"
    summary = tmp_path / "summary.md"
    summary.write_text("earlier\n")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    junit = tmp_path / "reports/out.xml"
    source.write_text(
        "service: shop\nmodule: order\ncases: [{title: ok, path: /orders, method: GET, "
        "assertions: [{type: status_eq, expected: 200}]}]"
    )
    await invoke("import", source)

    case = YAML().load(source)["cases"][0]["id"]
    respx_mock.get("https://override/orders").respond(200)
    assert "PASS" in await invoke(
        "run", "--module", "order", "--base-url", "https://override", "--junit", junit
    )
    assert junit.is_file()
    respx_mock.get("https://shop/orders").respond(400)
    assert "FAIL" in await invoke("run", "--case", case, code=1)
    assert summary.read_text().startswith("earlier") and "FAIL" in summary.read_text()
    await invoke("run", "--module", "account", "--from", case, code=2)

    respx_mock.get("https://shop/orders").mock(side_effect=httpx.ConnectError("offline"))
    assert "offline" in await invoke("run", "--module", "order", code=2)


async def test_reports_use_saved_snapshot(invoke, tmp_path, respx_mock):

    await add_shop(invoke)
    source = tmp_path / "a.yaml"
    source.write_text(
        "service: shop\nmodule: order\ncases: [{title: original, path: /orders, method: GET}]"
    )
    await invoke("import", source)
    doc = YAML().load(source)
    respx_mock.get("https://shop/orders").respond(200)
    module_run = await invoke("run", "--module", "order")
    single_run = await invoke("run", "--case", doc["cases"][0]["id"])
    report_id = re.search(r"Run (\d+)", module_run)[1]
    single_id = re.search(r"Run (\d+)", single_run)[1]
    doc["cases"] = []
    YAML().dump(doc, source)
    await invoke("import", source, "--prune")
    listing = await invoke("report", "list", "--module", "order", "--limit", "1")
    assert f"Run {report_id} " in listing and f"Run {single_id} " not in listing
    latest = await invoke("report", "show", "--module", "order")
    assert f"Run {report_id} " in latest and "original" in latest
    assert "original" in await invoke("report", "show", single_id)
    await invoke("report", "show", single_id, "--module", "account", code=2)
    await invoke("report", "show", "--module", "account", code=2)


async def test_report_queries(session_factory, invoke, respx_mock, tmp_path):
    from qp.io.cases_yaml import find_module
    from qp.reports import load_run, recent_reports

    await add_shop(invoke)
    await invoke("run", "--module", "order")
    async with session_factory() as s:
        row, _ = await find_module(s, "order", "shop")
    reports = await recent_reports(session_factory, row.id, 1)
    assert (await load_run(session_factory, reports[0].id)).module_id == row.id


async def test_report_diff(invoke):
    await add_shop(invoke)
    await invoke("run", "--module", "order")
    await invoke("report", "diff", "--module", "order", code=2)
    await invoke("run", "--module", "order")
    assert "+0.00" in await invoke("report", "diff", "--module", "order")
    await invoke("report", "diff", "42", "--module", "order", code=2)


async def test_chat_command(invoke, session_factory, monkeypatch, tmp_path):
    import json

    from qp.agent.generate import generator_agent
    from tests.agent_helpers import script
    from tests.db.test_generate import steps
    from tests.unit.test_drafts import batch, draft

    await add_shop(invoke)
    generator, _ = script(steps(batch(draft()).model_dump(mode="json")))
    model, _ = script(
        [("draft_cases", {"instruction": "补测"}), ("save_cases", {"batch_id": "b1"}), "保存成功"]
    )
    answers = iter(["补测", "a", "/exit"])

    async def prompt(_):
        return next(answers)

    monkeypatch.setattr("qp.cli.make_prompt", lambda: prompt)
    monkeypatch.setattr("qp.cli.build_model", lambda name: model)
    path = tmp_path / "chat.json"
    with generator_agent.override(model=generator):
        output = await invoke("chat", "--module", "order", "--transcript", path)
    assert "draft_cases" in output and "保存成功" in output
    data = json.loads(path.read_text())
    assert data["messages"] and data["batches"]["b1"]["saved"]["d1"]
    assert "d1" in await invoke("export", "--module", "order")


async def test_assistant_config_errors(invoke, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    assert "DEEPSEEK_API_KEY" in await invoke("chat", "--module", "order", code=2)
    assert "DEEPSEEK_API_KEY" in await invoke("draft", "补测", "--module", "order", code=2)
