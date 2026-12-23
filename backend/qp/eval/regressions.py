"""Confirmed matcher misjudgements, replayed against committed baselines as regression tests."""

from pathlib import Path

from qp.eval.results import dump_yaml_atomic, read_labels, read_run
from qp.eval.tasks import ROOT
from qp.io.cases_yaml import yaml_format

CORPUS = ROOT / "backend/tests/fixtures/eval_regressions.yaml"
BASELINES = ROOT / "evals/baselines"
MISJUDGED = "评测规则误判"
# not_duplicate: the draft is not counted as a duplicate.
# no_match: the draft does not match the point at all.
# not_hit: the draft does not hit the point.
# hit: the point is hit in the sample.
# no_issue: the draft's result for the point raises no attribution issue.
EXPECTATIONS = ("not_duplicate", "no_match", "not_hit", "hit", "no_issue")


def parse_issue(issue_id):
    sample, event, rest = issue_id.split("/", 2)
    if event == "miss":
        return sample, event, None, rest
    draft, _, point = rest.rpartition("/")
    return sample, event, draft or rest, None if point in ("", "-") else point


def read_corpus(path=CORPUS):
    return (yaml_format().load(path.read_text()) or []) if path.exists() else []


def extract(directory, labels_path, corpus=CORPUS):
    """Append confirmed misjudgements not yet listed, with expect left for a human to fill."""
    directory = Path(directory)
    manifest = read_run(directory)[0]
    entries = read_corpus(corpus)
    known = {e["id"] for e in entries}
    added = []
    for issue_id, label in read_labels(labels_path, manifest["id"]).get("review", {}).items():
        key = f"{directory.name}/{issue_id}"
        if key in known or label.get("category") != MISJUDGED or label.get("confirmed") is not True:
            continue
        sample, event, draft, point = parse_issue(issue_id)
        added.append(
            {
                "id": key,
                "baseline": directory.name,
                "sample": sample,
                "draft": draft,
                "point": point,
                "was": event,
                "note": label.get("note", ""),
                "expect": None,
            }
        )
    if added:
        dump_yaml_atomic(corpus, [*entries, *added])
    return len(added)


def violations(entry, row):
    """Return why the analyzed sample row disagrees with the human verdict, or an empty list."""
    rows = [m for m in row["matches"] if m["draft"] == entry["draft"]]
    expect = entry["expect"]
    if expect == "not_duplicate":
        bad = [m for m in rows if m["result"] == "duplicate"]
    elif expect == "no_match":
        bad = [m for m in rows if m["point"] == entry["point"]]
    elif expect == "not_hit":
        bad = [m for m in rows if m["point"] == entry["point"] and m["result"] == "hit"]
    elif expect == "hit":
        return [] if entry["point"] in row["hits"] else [f"{entry['point']} not hit"]
    elif expect == "no_issue":
        key = f"{entry['draft']}/{entry['point']}"
        return [i["id"] for i in row["issues"] if i["key"] == key]
    else:
        return [f"unknown expectation {expect!r}"]
    return [f"{m['draft']}/{m['point'] or '-'}: {m['result']}" for m in bad]
