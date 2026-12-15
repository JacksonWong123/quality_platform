from contextvars import ContextVar
from dataclasses import dataclass

from fastapi import Request


@dataclass(frozen=True)
class BugInfo:
    endpoints: tuple[str, ...]
    summary: str


BUGS = {
    "email_case_sensitive": BugInfo(("POST /accounts",), "注册时区分 email 大小写"),
    "email_unvalidated": BugInfo(("POST /accounts",), "接受无效 email"),
    "reregister_deleted_email": BugInfo(("POST /accounts",), "允许使用已删除账号的 email 再注册"),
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
        from sut.errors import ApiError

        raise ApiError(400, "invalid_quantity", "quantity must be between 1 and 98")
