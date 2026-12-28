import pytest

from qp.engine.render import render


@pytest.mark.parametrize("value", [3, True, None, {"data": 1}, ["a"]])
def test_whole(value):
    actual, missing = render("{{ var }}", {"var": value})
    assert actual is value and not missing


def test_nested():
    source = {"{{key}}": [3, "a{{x}}:{{ z }}", "{{q}}", "{{n}}!"]}
    assert render(source, {"x": True, "n": None}) == (
        {"{{key}}": [3, "atrue:{{ z }}", "{{q}}", "null!"]},
        {"z", "q"},
    )
