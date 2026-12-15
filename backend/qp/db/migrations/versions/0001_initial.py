"""Create the platform schema."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "service",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("base_url", sa.String(length=512), nullable=False),
        sa.Column("openapi_url", sa.String(length=512), nullable=True),
        sa.Column("openapi_spec", mysql.LONGTEXT(), nullable=False),
        sa.Column("common_headers", mysql.LONGTEXT(), nullable=False),
        sa.Column("created_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.Column("updated_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "endpoint",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("service_id", sa.BigInteger(), nullable=False),
        sa.Column("method", sa.String(length=10), nullable=False),
        sa.Column("path", sa.String(length=512, collation="utf8mb4_bin"), nullable=False),
        sa.Column("tag", sa.String(length=64), nullable=True),
        sa.Column("summary", sa.String(length=255), nullable=True),
        sa.Column("spec", mysql.LONGTEXT(), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), nullable=False),
        sa.Column("created_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.Column("updated_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.ForeignKeyConstraint(
            ["service_id"],
            ["service.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("service_id", "method", "path"),
    )
    op.create_table(
        "module",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("service_id", sa.BigInteger(), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("created_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.Column("updated_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.ForeignKeyConstraint(
            ["service_id"],
            ["service.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("service_id", "name"),
    )
    op.create_table(
        "test_case",
        sa.Column("id", sa.CHAR(length=36), nullable=False),
        sa.Column("module_id", sa.BigInteger(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("method", sa.String(length=10), nullable=False),
        sa.Column("path", sa.String(length=512), nullable=False),
        sa.Column("path_params", mysql.LONGTEXT(), nullable=False),
        sa.Column("query", mysql.LONGTEXT(), nullable=False),
        sa.Column("headers", mysql.LONGTEXT(), nullable=False),
        sa.Column("body_type", sa.Enum("none", "json"), nullable=False),
        sa.Column("body", mysql.LONGTEXT(), nullable=True),
        sa.Column("extract", mysql.LONGTEXT(), nullable=False),
        sa.Column("assertions", mysql.LONGTEXT(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.Column("updated_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.ForeignKeyConstraint(
            ["module_id"],
            ["module.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_case_module_position", "test_case", ["module_id", "position"], unique=False)
    op.create_table(
        "test_run",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("module_id", sa.BigInteger(), nullable=False),
        sa.Column("scope", sa.Enum("single", "from", "module"), nullable=False),
        sa.Column("start_case_id", sa.CHAR(length=36), nullable=True),
        sa.Column("status", sa.Enum("running", "finished", "error"), nullable=False),
        sa.Column("base_url", sa.String(length=512), nullable=False),
        sa.Column("run_vars_seed", mysql.LONGTEXT(), nullable=False),
        sa.Column("total", sa.Integer(), nullable=False),
        sa.Column("passed", sa.Integer(), nullable=False),
        sa.Column("failed", sa.Integer(), nullable=False),
        sa.Column("skipped", sa.Integer(), nullable=False),
        sa.Column("errored", sa.Integer(), nullable=False),
        sa.Column("is_report", sa.Boolean(), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("started_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.Column("finished_at", mysql.DATETIME(fsp=6), nullable=True),
        sa.ForeignKeyConstraint(
            ["module_id"],
            ["module.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_run_reports", "test_run", ["module_id", "is_report", "id"], unique=False)
    op.create_table(
        "case_result",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("run_id", sa.BigInteger(), nullable=False),
        sa.Column("case_id", sa.CHAR(length=36), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("status", sa.Enum("pass", "fail", "skip", "error"), nullable=False),
        sa.Column("case_snapshot", mysql.LONGTEXT(), nullable=False),
        sa.Column("request", mysql.LONGTEXT(), nullable=False),
        sa.Column("response", mysql.LONGTEXT(), nullable=True),
        sa.Column("assertion_results", mysql.LONGTEXT(), nullable=False),
        sa.Column("extracted", mysql.LONGTEXT(), nullable=False),
        sa.Column("missing_vars", mysql.LONGTEXT(), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.ForeignKeyConstraint(["run_id"], ["test_run.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_result_run_position", "case_result", ["run_id", "position"], unique=False)


def downgrade():
    op.drop_table("case_result")
    op.drop_table("test_run")
    op.drop_table("test_case")
    op.drop_table("module")
    op.drop_table("endpoint")
    op.drop_table("service")
