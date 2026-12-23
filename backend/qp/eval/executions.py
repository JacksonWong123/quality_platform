import hashlib

from pydantic import BaseModel
from sqlalchemy import select

from qp.db.models import Result
from qp.engine.models import AssertionResult
from qp.eval.tasks import ROOT

# bugs.yaml at ed9b76c, before manifests included a catalog fingerprint.
LEGACY_CATALOG = "84d3321f618ed5d83a1c01075b9662f3a1e88594ba5d4b9ce87b4a08cdedcd39"


def catalog_hash():
    return hashlib.sha256((ROOT / "evals/bugs.yaml").read_bytes()).hexdigest()


class Execution(BaseModel):
    case_id: str
    case_snapshot: dict
    request: dict
    response: dict | None
    status: str
    # Rendered expectations; absent from records written before they were kept.
    assertion_results: list[AssertionResult] = []


class RunRecord(BaseModel):
    run_id: int
    results: list[Execution]

    @classmethod
    def capture(cls, run_id, results):
        return cls(
            run_id=run_id,
            results=[Execution.model_validate(r, from_attributes=True) for r in results],
        )


async def recover(factory, ids):
    async with factory() as session:
        records = []
        for run_id in ids:
            results = await session.scalars(
                select(Result).where(Result.run_id == run_id).order_by(Result.position)
            )
            records.append(RunRecord.capture(run_id, results))
        return records
