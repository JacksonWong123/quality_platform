from datetime import datetime
from xml.etree import ElementTree as ET

from qp.engine.runner import RunResult, RunSummary
from qp.output.junit import write_junit


def test_outcome_nodes(tmp_path):
    failures = [dict(type="status_eq", passed=False, message="expected 201, got 400")]
    common = dict(run_id=1, case_id="uuid", case_snapshot={"title": "quantity=99"})
    results = [
        RunResult(**common, position=0, status="fail", assertion_results=failures),
        RunResult(**common, position=1, status="skip", missing_vars=["token"]),
        RunResult(**common, position=2, status="error", error="offline"),
    ]
    run = RunSummary(
        id=1,
        module="shop",
        scope="module",
        status="finished",
        base_url="x",
        started_at=datetime.now(),
        total=3,
        passed=0,
        failed=1,
        skipped=1,
        errored=1,
        results=results,
    )
    path = tmp_path / "out.xml"
    write_junit(run, path)
    suite = ET.parse(path).getroot()
    assert suite[0].get("name") == "[0] quantity=99" and suite[0].get("classname") == "shop"
    assert suite[0][0].tag == "failure" and "status_eq" in suite[0][0].text
    assert suite[0][0].get("message") == "expected 201, got 400"
    assert suite[1][0].tag == "skipped" and "token" in suite[1][0].get("message")
    assert suite[2][0].tag == "error" and suite[2][0].get("message") == "offline"
