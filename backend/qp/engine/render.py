import json
import re

PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z_]\w*)\s*\}\}")


def stringify(value):
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def render(value, variables: dict):
    missing = set()

    def lookup(match):
        name = match[1]
        if name in variables:
            return variables[name]
        missing.add(name)
        return match[0]

    def visit(node):
        if isinstance(node, dict):
            return {key: visit(item) for key, item in node.items()}
        if isinstance(node, list):
            return [visit(item) for item in node]
        if isinstance(node, str):
            if match := PLACEHOLDER.fullmatch(node):
                return lookup(match)
            return PLACEHOLDER.sub(lambda match: stringify(lookup(match)), node)
        return node

    return visit(value), missing


def placeholders(value) -> set[str]:
    """Collect the variable names that the engine would try to render."""
    return render(value, {})[1]
