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
        ({"$len_between": [2, 64]}, "ab", True),
        ({"$len_between": [2, 64]}, "a", False),
        ({"$len_between": [2, 3]}, "abcd", False),
        ({"$integral": False}, 2.5, True),
        ({"$integral": False}, 5.0, False),
        ({"$integral": False}, 3, False),
        ({"$integral": True}, 5.0, True),
        ({"$integral": True}, True, False),
        ({"$integral": False}, "2.5", False),
    ],
)
def test_operators(spec, value, expected):
    assert matches_value(spec, value) is expected


def test_bad_operator():
    with pytest.raises(ValueError, match="regex"):
        RequestPattern(method="POST", path="/orders", body={"product": {"$regex": "["}})


def test_ambiguous_and_missing_titles():
    from qp.eval.tasks import TASKS, load_tasks

    task = next(t for t in load_tasks(TASKS) if t.id == "order-qty-boundary")
    seed = task.seed_cases()
    anchor = next(c for c in seed if c.title == "删除后查单")
    for cases in ([*seed, anchor], [c for c in seed if c != anchor]):
        with pytest.raises(ValueError, match="anchor"):
            task.reference_set(cases)


def test_covered_status_range():
    from qp.eval.tasks import Covered

    with pytest.raises(ValueError, match="status"):
        Covered(id="x", request={"method": "GET", "path": "/orders"}, status=600)


@pytest.mark.parametrize(
    "spec",
    [
        {"$request_body": ""},
        {"$created_body": 3},
        {"$owned_total": 1},
        {"$typo": True},
        {"$owned_total": True, "x": 1},
    ],
)
def test_bad_expectation(spec):
    from qp.eval.tasks import Expect

    with pytest.raises(ValueError, match="data.n"):
        Expect(status=200, json={"data.n": spec})


@pytest.mark.parametrize(
    "allow",
    [
        [{"type": "status_eq", "path": "status"}],
        [{"type": "json_exists", "path": ""}],
        [{"type": "json_exists", "path": " "}],
    ],
)
def test_bad_allow(allow):
    from qp.eval.tasks import Point

    with pytest.raises(ValueError):
        Point(
            id="p",
            request={"method": "GET", "path": "/orders"},
            kind="unspecified",
            basis="x",
            allow=allow,
        )


@pytest.mark.parametrize(
    "spec", [{"$len_between": [3, 1]}, {"$len_between": [1]}, {"$integral": "no"}]
)
def test_bad_new_operators(spec):
    with pytest.raises(ValueError):
        RequestPattern(method="POST", path="/orders", body={"quantity": spec})


def test_status_only_in_after():
    from qp.eval.tasks import Point

    request = {"method": "GET", "path": "/orders/{id}"}
    after = {"method": "DELETE", "path": "/orders/{id}", "status": 404}
    Point(
        id="p",
        kind="documented",
        basis="b",
        expect={"status": 200},
        request={**request, "after": after},
    )
    with pytest.raises(ValueError, match="after"):
        Point(
            id="p",
            kind="documented",
            basis="b",
            expect={"status": 200},
            request={**request, "status": 200},
        )
