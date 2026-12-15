import json
import re
from functools import lru_cache

MISSING = object()
_KEY = re.compile(r"[^\W\d]\w*")
_INDEX = re.compile(r"-?\d+\]")


@lru_cache(maxsize=2048)
def parse(path: str) -> tuple[str | int, ...]:
    tokens = []
    pos = 0
    while pos < len(path):
        if tokens and path[pos] != "[":
            if path[pos] != ".":
                raise ValueError(f"Invalid JSON path at {pos}: {path!r}")
            pos += 1
        elif path[pos] == "[":
            pos += 1
            if match := _INDEX.match(path, pos):
                tokens.append(int(match[0][:-1]))
                pos = match.end()
                continue
            if path[pos : pos + 1] == '"':
                key, pos = json.JSONDecoder().raw_decode(path, pos)
                if path[pos : pos + 1] == "]":
                    tokens.append(key)
                    pos += 1
                    continue
            raise ValueError(f"Invalid bracket at {pos}: {path!r}")
        match = _KEY.match(path, pos)
        if not match:
            raise ValueError(f"Invalid key at {pos}: {path!r}")
        tokens.append(match[0])
        pos = match.end()
    return tuple(tokens)


def resolve(doc, path: str):
    for token in parse(path):
        if isinstance(token, int) and isinstance(doc, list) and -len(doc) <= token < len(doc):
            doc = doc[token]
        elif isinstance(token, str) and isinstance(doc, dict) and token in doc:
            doc = doc[token]
        else:
            return MISSING
    return doc
