from pydantic_ai.usage import RunUsage

from qp.agent.deps import DraftResult, GenerationContext
from qp.agent.generate import generate_drafts


class ReferenceGenerator:
    async def generate(self, factory, task, workspace):
        return DraftResult(
            drafts=task.reference_set(workspace.seed), warnings=[], messages=[], usage=RunUsage()
        )


class ModelGenerator:
    def __init__(self, model):
        self.model = model

    async def generate(self, factory, task, workspace):
        ctx = GenerationContext(
            session_factory=factory, service=workspace.service, module=task.module
        )
        return await generate_drafts(ctx, task.instruction, model=self.model)
