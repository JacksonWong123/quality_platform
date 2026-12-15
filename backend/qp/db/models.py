from datetime import datetime
from typing import Any

from sqlalchemy import CHAR, BigInteger, Enum, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.mysql import DATETIME
from sqlalchemy.orm import Mapped, mapped_column

from qp.db.base import Base, utc_now
from qp.db.types import JsonText
from qp.engine.models import CaseSpec


class Timestamps:
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=utc_now, onupdate=utc_now)


class Service(Timestamps, Base):
    __tablename__ = "service"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(64), unique=True)
    base_url: Mapped[str] = mapped_column(String(512))
    openapi_url: Mapped[str | None] = mapped_column(String(512))
    openapi_spec: Mapped[dict] = mapped_column(JsonText, default=dict)
    common_headers: Mapped[dict] = mapped_column(JsonText, default=dict)


class Endpoint(Timestamps, Base):
    __tablename__ = "endpoint"
    __table_args__ = (UniqueConstraint("service_id", "method", "path"),)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("service.id"))
    method: Mapped[str] = mapped_column(String(10))
    path: Mapped[str] = mapped_column(String(512, collation="utf8mb4_bin"))
    tag: Mapped[str | None] = mapped_column(String(64))
    summary: Mapped[str | None] = mapped_column(String(255))
    spec: Mapped[dict] = mapped_column(JsonText)
    is_deleted: Mapped[bool] = mapped_column(default=False)


class Module(Timestamps, Base):
    __tablename__ = "module"
    __table_args__ = (UniqueConstraint("service_id", "name"),)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("service.id"))
    name: Mapped[str] = mapped_column(String(64))


class Case(Timestamps, Base):
    __tablename__ = "test_case"
    __table_args__ = (Index("ix_case_module_position", "module_id", "position"),)
    id: Mapped[str] = mapped_column(CHAR(36), primary_key=True)
    module_id: Mapped[int] = mapped_column(ForeignKey("module.id"))
    position: Mapped[int]
    title: Mapped[str] = mapped_column(String(255))
    method: Mapped[str] = mapped_column(String(10))
    path: Mapped[str] = mapped_column(String(512))
    path_params: Mapped[dict] = mapped_column(JsonText, default=dict)
    query: Mapped[dict] = mapped_column(JsonText, default=dict)
    headers: Mapped[dict] = mapped_column(JsonText, default=dict)
    body_type: Mapped[str] = mapped_column(Enum("none", "json"), default="none")
    body: Mapped[Any] = mapped_column(JsonText, nullable=True)
    extract: Mapped[list] = mapped_column(JsonText, default=list)
    assertions: Mapped[list] = mapped_column(JsonText, default=list)
    notes: Mapped[str | None] = mapped_column(Text)

    def spec(self):
        return CaseSpec.model_validate(self, from_attributes=True)


class Run(Base):
    __tablename__ = "test_run"
    __table_args__ = (Index("ix_run_reports", "module_id", "is_report", "id"),)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    module_id: Mapped[int] = mapped_column(ForeignKey("module.id"))
    scope: Mapped[str] = mapped_column(Enum("single", "from", "module"))
    start_case_id: Mapped[str | None] = mapped_column(CHAR(36))
    status: Mapped[str] = mapped_column(Enum("running", "finished", "error"), default="running")
    base_url: Mapped[str] = mapped_column(String(512))
    run_vars_seed: Mapped[dict] = mapped_column(JsonText)
    total: Mapped[int]
    passed: Mapped[int] = mapped_column(default=0)
    failed: Mapped[int] = mapped_column(default=0)
    skipped: Mapped[int] = mapped_column(default=0)
    errored: Mapped[int] = mapped_column(default=0)
    is_report: Mapped[bool]
    error: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=utc_now)
    finished_at: Mapped[datetime | None] = mapped_column(DATETIME(fsp=6))


class Result(Base):
    __tablename__ = "case_result"
    __table_args__ = (Index("ix_result_run_position", "run_id", "position"),)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("test_run.id", ondelete="CASCADE"))
    case_id: Mapped[str] = mapped_column(CHAR(36))
    position: Mapped[int]
    status: Mapped[str] = mapped_column(Enum("pass", "fail", "skip", "error"))
    case_snapshot: Mapped[dict] = mapped_column(JsonText)
    request: Mapped[dict] = mapped_column(JsonText)
    response: Mapped[dict | None] = mapped_column(JsonText)
    assertion_results: Mapped[list] = mapped_column(JsonText)
    extracted: Mapped[dict] = mapped_column(JsonText)
    missing_vars: Mapped[list] = mapped_column(JsonText)
    duration_ms: Mapped[int | None]
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DATETIME(fsp=6), default=utc_now)
