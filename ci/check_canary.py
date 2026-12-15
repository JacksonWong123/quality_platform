"""Check the differential canary's JUnit report."""

import sys
from pathlib import Path
from xml.etree import ElementTree as ET


def check(path: Path):
    root = ET.parse(path).getroot()
    cases = root.findall("testcase")
    failures = [case for case in cases if case.find("failure") is not None]
    if (
        root.tag != "testsuite"
        or root.get("name") != "canary"
        or len(cases) != 4
        or len(failures) != 1
        or len(root.findall(".//failure")) != 1
        or "quantity=99" not in failures[0].get("name", "")
        or root.findall(".//skipped")
        or root.findall(".//error")
    ):
        raise ValueError("Expected three passes and exactly one quantity=99 failure in canary")
    print("Canary verified: quantity=99 failed and the other three cases passed.")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
