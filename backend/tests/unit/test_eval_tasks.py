import pytest

from qp.eval.tasks import RequestPattern, matches_value


@pytest.mark.parametrize(
    "spec,value,expected",
    [
        ({"$len": 3}, "ABC", True),
        ({"$len_gt": 3}, "ABC", False),
        ({"$contains": "'"}, "O'Brien", True),
        ({"$regex": "^a"}, "ba", False),
        ({"$not_regex": "@"}, "email", True),
        ({"$type": "float"}, 5, False),
        ({"$lt": 0}, -1, True),
        ({"$gt": 0}, True, False),
        ({"$in": [1, "2"]}, True, False),
        (5, 5.0, False),
    ],
)
def test_operators(spec, value, expected):
    assert matches_value(spec, value) is expected


def test_bad_operator():
    with pytest.raises(ValueError, match="regex"):
        RequestPattern(method="POST", path="/orders", body={"product": {"$regex": "["}})
