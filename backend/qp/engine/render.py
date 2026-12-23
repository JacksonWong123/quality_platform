import json
import re

PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z_]\w*)\s*\}\}")
# Exact-length generated strings: {{text:N}} and {{email:N}}, expanded at render time.
GENERATED = re.compile(r"\{\{\s*(text|email)\s*:\s*(\d+)\s*\}\}")
# The start of a generated string; whatever follows it must parse as GENERATED.
GENERATED_START = re.compile(r"\{\{\s*(?:text|email)\s*:")
# An email needs 18 characters to hold the whole 12-character run id: id + "@" + "a.org".
LIMITS = {"text": (1, 10000), "email": (18, 320)}


def malformed_generated(text):
    """Generated-string placeholders that do not parse, e.g. {{text:-1}} or an unclosed
    {{text:32}; the generator and the engine both refuse them rather than send them."""
    bad = []
    for start in GENERATED_START.finditer(text):
        if GENERATED.match(text, start.start()):
            continue
        close = text.find("}", start.start())
        end = len(text) if close < 0 else close + 1 + (text[close + 1 : close + 2] == "}")
        bad.append(text[start.start() : end])
    return bad


def stringify(value):
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def text(n):
    """Deterministic letters and digits; every 10-character group ends with its running length."""
    groups = "".join(f"{end:a>10}" for end in range(10, n + 1, 10))
    return groups + "a" * (n % 10)


def email(n, run_id):
    """A syntactically valid address of exactly n characters whose local part starts with run_id.

    Lengths above 254 keep the same shape, so they fail only because they are too long.
    """
    local_length = min(64, n - 6)
    local = (run_id + text(local_length))[:local_length]
    remaining = n - local_length - 1 - len(".org")
    labels = []
    while remaining > 63:
        size = min(63, remaining - 2)
        labels.append(size)
        remaining -= size + 1
    labels.append(remaining)
    return local + "@" + ".".join("a" * size for size in labels) + ".org"


def generate(kind, n, variables):
    low, high = LIMITS[kind]
    if not low <= n <= high:
        return None
    return text(n) if kind == "text" else email(n, str(variables.get("run_id", "")))


def render(value, variables: dict):
    missing = set()

    def lookup(match):
        name = match[1]
        if name in variables:
            return variables[name]
        missing.add(name)
        return match[0]

    def expand(match):
        result = generate(match[1], int(match[2]), variables)
        if result is None:
            missing.add(f"{match[1]}:{int(match[2])}")
            return match[0]
        return result

    def visit(node):
        if isinstance(node, dict):
            return {key: visit(item) for key, item in node.items()}
        if isinstance(node, list):
            return [visit(item) for item in node]
        if isinstance(node, str):
            if match := PLACEHOLDER.fullmatch(node):
                return lookup(match)
            for malformed in malformed_generated(node):
                missing.add(re.sub(r"\s+", "", malformed.strip("{}")))
            node = GENERATED.sub(expand, node)
            return PLACEHOLDER.sub(lambda match: stringify(lookup(match)), node)
        return node

    return visit(value), missing


def placeholders(value) -> set[str]:
    """Collect the variable names that the engine would try to render."""
    return render(value, {})[1]
