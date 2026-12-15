from pydantic_ai.models import infer_model
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.deepseek import DeepSeekProvider

from qp.config import Settings


def build_model(name: str | None = None):
    settings = Settings()
    name = name or settings.ai_model
    if ":" in name:
        return infer_model(name)
    if not settings.deepseek_api_key:
        raise ValueError("请设置 DEEPSEEK_API_KEY")
    return OpenAIChatModel(name, provider=DeepSeekProvider(api_key=settings.deepseek_api_key))
