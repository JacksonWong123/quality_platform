from types import SimpleNamespace

import pytest

from qp.agent.generate import GeneratorDeps, make_string


@pytest.mark.parametrize("length", [1, 9, 10, 21, 99, 100, 200, 201, 10000])
def test_make_string(length):
    deps = GeneratorDeps(session_factory=None, module="order")
    ctx = SimpleNamespace(deps=deps)
    value = make_string(ctx, length)
    assert len(value) == length
    for end in range(10, length + 1, 10):
        assert value[end - 10 : end] == str(end).rjust(10, "-")
    assert value[length // 10 * 10 :] == "a" * (length % 10)
    assert make_string(ctx, length) == value
    assert deps.generated_strings == {value}
