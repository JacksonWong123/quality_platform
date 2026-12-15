import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET

from qp.output.console import problem


def xml_text(value):
    return re.sub(r"[^\x09\x0A\x0D\x20-\uD7FF\uE000-\uFFFD\U00010000-\U0010FFFF]", "\ufffd", value)


def write_junit(summary, path: Path):
    suite = ET.Element(
        "testsuite",
        name=xml_text(summary.module),
        tests=str(summary.total),
        failures=str(summary.failed),
        skipped=str(summary.skipped),
        errors=str(summary.errored),
    )
    for item in summary.results:
        case = ET.SubElement(
            suite,
            "testcase",
            classname=xml_text(summary.module),
            name=xml_text(f"[{item.position}] {item.case_snapshot['title']}"),
            time=f"{(item.duration_ms or 0) / 1000:.3f}",
        )
        if item.status != "pass":
            tag = {"skip": "skipped", "fail": "failure", "error": "error"}[item.status]
            child = ET.SubElement(case, tag, message=xml_text(problem(item)))
            if item.status == "fail":
                child.text = xml_text(
                    json.dumps([r.model_dump() for r in item.assertion_results], ensure_ascii=False)
                )
    path.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(suite).write(path, encoding="utf-8", xml_declaration=True)
