import json
from decimal import Decimal
from types import SimpleNamespace

from pydantic_ai.usage import RunUsage

from qp.eval.generators import GenerationFailure
from qp.eval.pipeline import Sample, generate


async def test_failed_generation_records_priced_usage(tmp_path):
    # Real providers price their usage as Decimal; FunctionModel leaves the cost unset.
    usage = RunUsage(requests=2, input_tokens=10, output_tokens=5, cost=Decimal("0.012"))

    class Failing:
        async def generate(self, factory, task, workspace):
            raise GenerationFailure(ValueError("retries exhausted"), [], usage)

    (tmp_path / "traces").mkdir()
    sample = Sample(SimpleNamespace(id="task"), 1, workspace=None)
    await generate(sample, None, Failing(), tmp_path)

    trace = json.loads((tmp_path / "traces/task-r1.json").read_text())
    assert sample.error_stage == "generation_error"
    assert "retries exhausted" in trace["error"]
    assert trace["usage"] == json.loads(json.dumps(sample.usage))
    assert (trace["usage"]["requests"], trace["usage"]["cost"]) == (2, "0.012")


def test_account_errors_only():
    from pydantic_ai import exceptions as errors

    from qp.eval.generators import account_error

    for cls in (
        errors.ModelQuotaExceededError,
        errors.ModelNotFoundError,
        errors.ModelAuthenticationError,
    ):
        assert account_error(cls("test", "failed"))
    for status in (401, 402, 403, 429, 500):
        exc = errors.ModelHTTPError(status, "test")
        assert account_error(exc) == (status in (401, 402, 403))
        assert account_error(GenerationFailure(exc, [], RunUsage())) == account_error(exc)
