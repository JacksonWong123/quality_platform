from pydantic_ai import capture_run_messages
from pydantic_ai.exceptions import (
    ModelAuthenticationError,
    ModelHTTPError,
    ModelNotFoundError,
    ModelQuotaExceededError,
)
from pydantic_ai.usage import RunUsage

from qp.agent.deps import DraftResult, GenerationContext
from qp.agent.generate import generate_drafts


class ReferenceGenerator:
    async def generate(self, factory, task, workspace):
        return DraftResult(
            drafts=task.reference_set(workspace.seed), warnings=[], messages=[], usage=RunUsage()
        )


class GenerationFailure(Exception):
    def __init__(self, cause, messages, usage):
        super().__init__(f"{type(cause).__name__}: {cause}")
        self.cause = cause
        self.messages = messages
        self.usage = usage


class ModelGenerator:
    def __init__(self, model):
        self.model = model

    async def generate(self, factory, task, workspace):
        ctx = GenerationContext(
            session_factory=factory, service=workspace.service, module=task.module
        )
        usage = RunUsage()
        with capture_run_messages() as messages:
            try:
                return await generate_drafts(ctx, task.instruction, model=self.model, usage=usage)
            except Exception as exc:
                raise GenerationFailure(exc, messages, usage) from exc


class EvaluationAborted(RuntimeError):
    pass


def account_error(exc):
    if isinstance(exc, GenerationFailure):
        exc = exc.cause
    return isinstance(
        exc,
        (ModelAuthenticationError, ModelNotFoundError, ModelQuotaExceededError, EvaluationAborted),
    ) or (isinstance(exc, ModelHTTPError) and exc.status_code in {401, 402, 403})
