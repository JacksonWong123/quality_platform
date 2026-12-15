import json

from pydantic_ai.messages import (
    ModelResponse,
    RetryPromptPart,
    TextPart,
    ToolCallPart,
    ToolReturnPart,
)
from pydantic_ai.models.function import DeltaToolCall, FunctionModel


def script(steps):
    """Emit a tool (name, args), structured output dict, or final text per request."""
    steps = iter(steps)
    received = []

    def reply(messages, info):
        received.extend(
            p for p in messages[-1].parts if isinstance(p, (ToolReturnPart, RetryPromptPart))
        )
        step = next(steps)
        if isinstance(step, str):
            return TextPart(step)
        name, args = (info.output_tools[0].name, step) if isinstance(step, dict) else step
        return ToolCallPart(name, args)

    async def request(messages, info):
        return ModelResponse(parts=[reply(messages, info)])

    async def stream(messages, info):
        part = reply(messages, info)
        if isinstance(part, TextPart):
            yield part.content
        else:
            yield {
                0: DeltaToolCall(
                    name=part.tool_name,
                    json_args=json.dumps(part.args),
                    tool_call_id=part.tool_call_id,
                )
            }

    return FunctionModel(request, stream_function=stream), received
