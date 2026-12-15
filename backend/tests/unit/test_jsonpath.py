import pytest

from qp.engine.jsonpath import MISSING, parse, resolve


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("", {"rows": [{"a.b": None}, 2]}),
        ('rows[0]["a.b"]', None),
        ("rows[-1]", 2),
        ("rows[2]", MISSING),
        ("rows[1].x", MISSING),
        ("rows.x", MISSING),
        ("no", MISSING),
    ],
)
def test_lookup(path, expected):
    assert resolve({"rows": [{"a.b": None}, 2]}, path) == expected


@pytest.mark.parametrize("path", [".a", "a.", "a..b", "a[", "a[]", "a[1]x", "a.[0]", "a[*]"])
def test_invalid(path):
    with pytest.raises(ValueError):
        parse(path)
