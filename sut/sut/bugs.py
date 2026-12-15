from contextvars import ContextVar
from dataclasses import dataclass

from fastapi import Request

from sut.errors import ApiError


@dataclass(frozen=True)
class BugInfo:
    endpoints: tuple[str, ...]
    summary: str


BUGS = {
    "reject_99": BugInfo(("POST /orders", "PATCH /orders/{id}"), "拒绝 quantity=99"),
}
KNOWN_BUGS = frozenset(BUGS)
_active = ContextVar("active_bugs", default=frozenset())


def bug_active(name: str) -> bool:
    return name in _active.get()


class BugContext:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        token = _active.set(frozenset(scope["app"].state.bugs))
        try:
            await self.app(scope, receive, send)
        finally:
            _active.reset(token)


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
