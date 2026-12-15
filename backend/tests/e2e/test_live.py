import os
from pathlib import Path

import pytest
from ruamel.yaml import YAML
from sqlalchemy import func, select

from qp.db.models import Result, Run

pytestmark = pytest.mark.e2e
ROOT = Path(__file__).resolve().parents[3]


async def test_live_shop(invoke, session_factory):
    url = os.getenv("QP_E2E_SUT_URL")
    if not url:
        pytest.skip("set QP_E2E_SUT_URL to a running shop")
    await invoke(
        "service",
        "add",
        "--name",
        "shop",
        "--base-url",
        url,
        "--openapi-url",
        url + "/openapi.json",
    )
    seeds = [ROOT / "cases" / f"{name}.yaml" for name in ("account", "order")]
    await invoke("import", *seeds, "--no-write-back")
    for module in ("account", "order"):
        assert "100%" in await invoke("run", "--module", module)
    account, order = [YAML().load(p)["cases"] for p in seeds]
    assert "PASS" in await invoke("run", "--case", account[0]["id"])
    partial = await invoke("run", "--module", "order", "--from", order[2]["id"], code=1)
    assert "SKIP" in partial and "token" in partial
    async with session_factory() as s:
        rows = (await s.scalars(select(Run).order_by(Run.id))).all()
        assert [(r.scope, r.total) for r in rows] == [
            ("module", 9),
            ("module", 12),
            ("single", 1),
            ("from", 10),
        ]
        for row in rows:
            assert (
                await s.scalar(
                    select(func.count()).select_from(Result).where(Result.run_id == row.id)
                )
                == row.total
            )
