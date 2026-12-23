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
        {"$stored": 3},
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


def test_a_task_reads_its_file_and_seed_once(tmp_path):
    from qp.eval.pipeline import task_hash
    from qp.eval.tasks import ROOT, load_tasks

    original = next(t for t in load_tasks(ROOT / "evals/tasks") if t.id == "order-remark")
    source = original._source_bytes.decode()
    seed_line = next(line for line in source.splitlines() if line.startswith("seed:"))
    (tmp_path / "tasks").mkdir()
    task_file = tmp_path / "tasks/order-remark.yaml"
    task_file.write_text(source.replace(seed_line, "seed: ../seed.yaml"))
    seed_file = tmp_path / "seed.yaml"
    seed_file.write_bytes(original.seed.read_bytes())
    [task] = load_tasks(tmp_path / "tasks")
    digest, titles = task_hash(task), [c.title for c in task.seed_cases()]
    # Edits after loading, even ones reverted before the run ends, reach neither the
    # cases every repeat starts from nor the hash the manifest records.
    seed_file.write_text("module: order\ncases: []\n")
    task_file.write_text("id: changed\n")
    assert [c.title for c in task.seed_cases()] == titles
    assert task_hash(task) == digest


def test_the_catalog_fingerprint_is_of_the_bytes_it_was_parsed_from(tmp_path):
    import hashlib

    from qp.eval.catalog import load_catalog
    from qp.eval.tasks import ROOT

    path = tmp_path / "bugs.yaml"
    path.write_bytes((ROOT / "evals/bugs.yaml").read_bytes())
    catalog = load_catalog(path)
    assert catalog.fingerprint == hashlib.sha256(path.read_bytes()).hexdigest()
    path.write_text("[]\n")
    assert catalog.fingerprint != hashlib.sha256(path.read_bytes()).hexdigest()
