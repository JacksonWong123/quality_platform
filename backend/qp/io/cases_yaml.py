import os
from dataclasses import dataclass, field
from io import StringIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

from pydantic import Field, ValidationError
from ruamel.yaml import YAML
from sqlalchemy import select

from qp.db.models import Case, Endpoint, Module, Service
from qp.engine.models import CaseSpec, Model


class Document(Model):
    service: str = Field(min_length=1, max_length=64)
    module: str = Field(min_length=1, max_length=64)
    cases: list[CaseSpec]


@dataclass
class ImportStats:
    module: str
    added: int = 0
    updated: int = 0
    kept: int = 0
    deleted: int = 0
    warnings: list[str] = field(default_factory=list)


def yaml_format():
    yaml = YAML()
    yaml.preserve_quotes = True
    yaml.indent(mapping=2, sequence=4, offset=2)
    return yaml


def parse_document(raw):
    try:
        return Document.model_validate(raw)
    except ValidationError as exc:
        messages = []
        for err in exc.errors(include_input=False):
            loc = "".join(
                f"[{part}]" if isinstance(part, int) else f".{part}" for part in err["loc"]
            ).lstrip(".")
            if err["type"] in {"union_tag_invalid", "union_tag_not_found"}:
                loc += ".type"
            messages.append(f"{loc}: {err['msg']}")
        raise ValueError("\n".join(messages)) from exc


async def find_module(session, name, service=None):
    query = select(Module, Service.name).join(Service).where(Module.name == name)
    if service is not None:
        query = query.where(Service.name == service)
    rows = (await session.execute(query)).all()
    if not rows:
        raise ValueError(f"模块不存在: {name}")
    if len(rows) > 1:
        raise ValueError(f"多个服务包含模块 {name}，请指定 --service")
    return rows[0]


def write_ids(path, original, yaml, raw):
    if path.read_text() != original:
        raise ValueError(f"数据库已提交，文件已被修改，无法回写 UUID: {path}")
    with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as tmp:
        temporary = Path(tmp.name)
        try:
            yaml.dump(raw, tmp)
            tmp.flush()
            temporary.chmod(path.stat().st_mode)
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


async def import_file(factory, path: Path, *, prune=False, dry_run=False, write_back=True):
    path = Path(path)
    original = path.read_text()
    yaml = yaml_format()
    raw = yaml.load(original)
    doc = parse_document(raw)
    stats = ImportStats(doc.module)
    generated = False
    ids = set()
    for entry, case in zip(raw["cases"], doc.cases, strict=True):
        if case.id is None:
            case.id = uuid4()
            entry["id"] = str(case.id)
            generated = True
        if str(case.id) in ids:
            raise ValueError(f"文件包含重复 UUID: {case.id}")
        ids.add(str(case.id))
    async with factory.begin() as session:
        service = await session.scalar(
            select(Service).where(Service.name == doc.service).with_for_update()
        )
        if service is None:
            raise ValueError(f"服务不存在: {doc.service}")
        module = await session.scalar(
            select(Module).where(Module.service_id == service.id, Module.name == doc.module)
        )
        if module is None and not dry_run:
            module = Module(name=doc.module, service_id=service.id)
            session.add(module)
            await session.flush()
        module_id = module.id if module else None
        other = await session.scalar(
            select(Case.id).where(Case.id.in_(ids), Case.module_id != module_id).limit(1)
        )
        if other:
            raise ValueError(f"UUID 属于其他模块: {other}")
        endpoints = set(
            (
                await session.execute(
                    select(Endpoint.method, Endpoint.path).where(
                        Endpoint.service_id == service.id, Endpoint.is_deleted.is_(False)
                    )
                )
            ).all()
        )
        existing = {
            row.id: row
            for row in await session.scalars(
                select(Case).where(Case.module_id == module_id).order_by(Case.position, Case.id)
            )
        }
        for pos, case in enumerate(doc.cases):
            row = existing.pop(str(case.id), None)
            if (case.method, case.path) not in endpoints:
                stats.warnings.append(f"未找到接口 {case.method} {case.path}")
            if row:
                stats.updated += 1
            else:
                stats.added += 1
            if dry_run:
                continue
            values = case.model_dump(mode="json")
            if row is None:
                session.add(Case(module_id=module_id, position=pos, **values))
            else:
                row.position = pos
                for name, value in values.items():
                    setattr(row, name, value)
        for pos, row in enumerate(existing.values(), len(doc.cases)):
            if prune:
                stats.deleted += 1
                if not dry_run:
                    await session.delete(row)
            else:
                stats.kept += 1
                if not dry_run:
                    row.position = pos
    if generated and write_back and not dry_run:
        write_ids(path, original, yaml, raw)
    return stats


async def export_module(factory, name, service=None):
    async with factory() as session:
        module, service_name = await find_module(session, name, service)
        cases = []
        for row in await session.scalars(
            select(Case).where(Case.module_id == module.id).order_by(Case.position)
        ):
            spec = row.spec()
            values = spec.model_dump(mode="json", exclude_defaults=True)
            if spec.body is not None:
                values.pop("body_type", None)
            cases.append(values)
        stream = StringIO()
        yaml_format().dump({"service": service_name, "module": module.name, "cases": cases}, stream)
        return stream.getvalue()
