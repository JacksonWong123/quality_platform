from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

from qp.db.base import Base


async def test_migration_matches_models(connection):
    diff = await connection.run_sync(
        lambda conn: compare_metadata(MigrationContext.configure(conn), Base.metadata)
    )
    assert diff == []
