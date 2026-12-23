import asyncio
from functools import cache

import pytest

from qp.eval.regressions import BASELINES, EXPECTATIONS, parse_issue, read_corpus, violations
from qp.eval.rescore import restore_run
from qp.eval.tasks import TASKS, load_tasks

ENTRIES = read_corpus()


@cache
def analyzed(baseline):
    _, _, _, samples, _ = asyncio.run(restore_run(BASELINES / baseline, load_tasks(TASKS)))
    return {row["id"]: row for row in samples}


def test_corpus_entries_are_reviewed():
    assert ENTRIES
    for entry in ENTRIES:
        assert entry["expect"] in EXPECTATIONS, entry["id"]
        assert parse_issue(entry["id"].split("/", 1)[1])[0] == entry["sample"]


@pytest.mark.parametrize("entry", ENTRIES, ids=[e["id"] for e in ENTRIES])
def test_confirmed_misjudgement_stays_fixed(entry):
    row = analyzed(entry["baseline"])[entry["sample"]]
    assert violations(entry, row) == [], entry["note"]


def test_parse_issue():
    assert parse_issue("s-r1/miss/p") == ("s-r1", "miss", None, "p")
    assert parse_issue("s-r1/duplicate/d/-") == ("s-r1", "duplicate", "d", None)
    assert parse_issue("s-r1/weak/d/p") == ("s-r1", "weak", "d", "p")


def test_violations():
    row = {
        "hits": ["a"],
        "matches": [
            {"draft": "d", "point": "a", "result": "hit"},
            {"draft": "d", "point": None, "result": "duplicate"},
        ],
    }
    entry = {"draft": "d", "point": "a"}
    assert violations({**entry, "expect": "hit"}, row) == []
    assert violations({**entry, "expect": "no_match"}, row) == ["d/a: hit"]
    assert violations({**entry, "expect": "not_duplicate"}, row) == ["d/-: duplicate"]
    assert violations({**entry, "expect": "not_hit"}, row) == ["d/a: hit"]
    assert violations({"draft": "e", "point": "a", "expect": "not_hit"}, row) == []


def test_extract_appends_confirmed_misjudgements_once(tmp_path):
    from qp.eval.regressions import extract
    from qp.eval.results import save_labels

    run = tmp_path / "run-a"
    run.mkdir()
    (run / "manifest.json").write_text('{"id": "R"}')
    (run / "samples.jsonl").write_text("")
    (run / "baseline.jsonl").write_text("")
    labels = tmp_path / "labels.yaml"
    save_labels(
        labels,
        "R",
        "review",
        {
            "t-r1/duplicate/d/p": {"category": "评测规则误判", "note": "n", "confirmed": True},
            "t-r1/miss/q": {"category": "评测规则误判", "confirmed": False},
            "t-r1/miss/z": {"category": "文档未说明", "confirmed": True},
        },
    )
    corpus = tmp_path / "corpus.yaml"
    assert extract(run, labels, corpus) == 1
    assert extract(run, labels, corpus) == 0
    (entry,) = read_corpus(corpus)
    assert entry["id"] == "run-a/t-r1/duplicate/d/p"
    assert (entry["sample"], entry["draft"], entry["point"]) == ("t-r1", "d", "p")
    assert entry["expect"] is None
