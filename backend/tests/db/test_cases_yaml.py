import pytest
from ruamel.yaml import YAML
from sqlalchemy import select

from qp.db.models import Case, Module, Service
from qp.io.cases_yaml import export_module, import_file


@pytest.fixture
async def shop(session_factory):
    async with session_factory.begin() as s:
        s.add(Service(name="shop", base_url="https://shop"))


@pytest.fixture
def source(tmp_path):
    path = tmp_path / "cases.yaml"
    path.write_text(
        "# keep me\nservice: shop\nmodule: order\ncases:\n"
        "  - title: first\n    method: GET\n    path: /a\n    body_type: json\n"
        "  - title: second\n    method: GET\n    path: /b\n"
    )
    return path


async def test_import_roundtrip_and_reorder(shop, source, session_factory):
    stats = await import_file(session_factory, source)
    assert stats.added == 2 and stats.warnings and source.read_text().startswith("# keep me")
    doc = YAML().load(source)
    assert all(c["id"] for c in doc["cases"])
    exported = await export_module(session_factory, "order")
    source.write_text(exported)
    await import_file(session_factory, source)
    assert await export_module(session_factory, "order") == exported
    assert YAML().load(exported)["cases"][0]["body_type"] == "json"
    doc["cases"] = doc["cases"][1:]
    doc["cases"][0]["title"] = "changed"
    YAML().dump(doc, source)
    stats = await import_file(session_factory, source)
    assert stats.updated == 1 and stats.kept == 1
    async with session_factory() as s:
        rows = (await s.scalars(select(Case).order_by(Case.position))).all()
        assert [(r.title, r.position) for r in rows] == [("changed", 0), ("first", 1)]
    assert (await import_file(session_factory, source, prune=True)).deleted == 1


async def test_dry_run_and_conflict(shop, source, session_factory):
    original = source.read_text()
    assert (await import_file(session_factory, source, dry_run=True)).added == 2
    async with session_factory() as s:
        assert not await s.scalar(select(Module))
    assert source.read_text() == original
    await import_file(session_factory, source)
    doc = YAML().load(source)
    doc["module"] = "other"
    del doc["cases"][0]["id"]
    YAML().dump(doc, source)
    before = source.read_text()
    with pytest.raises(ValueError, match="模块"):
        await import_file(session_factory, source)
    assert source.read_text() == before
    async with session_factory() as s:
        assert not await s.scalar(select(Module).where(Module.name == "other"))


async def test_invalid_whole_file(shop, source, session_factory):
    doc = YAML().load(source)
    doc["cases"][1]["assertions"] = [{"type": "unknown"}]
    YAML().dump(doc, source)
    with pytest.raises(ValueError, match=r"cases\[1\].assertions\[0\].type"):
        await import_file(session_factory, source)
    async with session_factory() as s:
        assert not await s.scalar(select(Case))


async def test_no_write_back(shop, source, session_factory):
    before = source.read_bytes()
    await import_file(session_factory, source, write_back=False)
    assert source.read_bytes() == before


async def test_update_preserves_json_types_and_key_order(shop, source, session_factory):
    doc = YAML().load(source)
    doc["cases"][0]["body"] = {"first": 1, "second": 2}
    YAML().dump(doc, source)
    await import_file(session_factory, source)
    doc = YAML().load(source)
    doc["cases"][0]["body"] = {"second": 2, "first": True}
    YAML().dump(doc, source)
    await import_file(session_factory, source)
    result = YAML().load(await export_module(session_factory, "order"))["cases"][0]["body"]
    assert list(result) == ["second", "first"] and result["first"] is True
