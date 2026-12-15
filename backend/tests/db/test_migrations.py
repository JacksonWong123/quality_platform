from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import inspect

from qp.db.base import Base


async def test_migration_matches_models(connection):
    diff = await connection.run_sync(
        lambda conn: compare_metadata(MigrationContext.configure(conn), Base.metadata)
    )
    assert diff == []


async def test_initial_migration_is_reversible(db_engine):

    def roundtrip(conn):
        config = Config(Path(__file__).resolve().parents[2] / "alembic.ini")
        config.attributes["connection"] = conn
        command.downgrade(config, "base")
        assert inspect(conn).get_table_names() == ["alembic_version"]
        command.upgrade(config, "head")

    async with db_engine.begin() as conn:
        await conn.run_sync(roundtrip)
