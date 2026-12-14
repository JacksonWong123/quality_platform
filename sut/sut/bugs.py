from fastapi import Request

from sut.errors import ApiError

KNOWN_BUGS = frozenset({"reject_99"})


def parse_bugs(raw: str) -> set[str]:
    enabled = {name.strip() for name in raw.split(",") if name.strip()}
    if unknown := enabled - KNOWN_BUGS:
        raise ValueError(f"Unknown SUT_BUGS: {', '.join(sorted(unknown))}")
    return enabled


def bug_enabled(request: Request, name: str) -> bool:
    return name in request.app.state.bugs


def check_quantity(request: Request, quantity: int) -> None:
    if quantity == 99 and bug_enabled(request, "reject_99"):
        raise ApiError(400, "invalid_quantity", "quantity must be between 1 and 98")
