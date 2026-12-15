import pytest
from pydantic_ai.models.test import TestModel

from qp.agent.model import build_model
from qp.config import Settings


def test_default_and_override(monkeypatch):
    monkeypatch.delenv("QP_AI_MODEL", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    assert Settings().ai_model == "deepseek-flash"
    with pytest.raises(ValueError, match="DEEPSEEK_API_KEY"):
        build_model()
    monkeypatch.setenv("DEEPSEEK_API_KEY", "demo")
    monkeypatch.setenv("QP_AI_MODEL", "custom")
    assert build_model().model_name == "custom"
    assert build_model("explicit").model_name == "explicit"


def test_qualified_name(monkeypatch):
    model = TestModel()
    monkeypatch.setattr(
        "qp.agent.model.infer_model", lambda name: model if name == "test:x" else None
    )
    assert build_model("test:x") is model
