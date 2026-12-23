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
    "accept_100": BugInfo(("POST /orders",), "接受 quantity=100"),
    "create_qty_zero_ok": BugInfo(("POST /orders",), "接受 quantity=0"),
    "create_qty_negative_ok": BugInfo(("POST /orders",), "接受负数 quantity"),
    "quantity_lax_type": BugInfo(("POST /orders",), "接受字符串 quantity"),
    "product_no_maxlen": BugInfo(("POST /orders",), "超长商品名写入失败"),
    "update_qty_unchecked": BugInfo(("PATCH /orders/{id}",), "接受非正数 quantity"),
    "status_unvalidated": BugInfo(
        ("PATCH /orders/{id}",), "跳过订单状态校验，整数按 MySQL ENUM 序号写库"
    ),
    "patch_not_saved": BugInfo(("PATCH /orders/{id}",), "返回修改但没有持久化"),
    "cancelled_undeletable": BugInfo(("DELETE /orders/{id}",), "无法删除已取消订单"),
    "dup_email": BugInfo(("POST /accounts",), "相同凭据重复注册返回 201"),
    "sqli_email": BugInfo(("POST /accounts",), "含单引号的合法 email 返回 500"),
    "sqli_product": BugInfo(("POST /orders",), "含单引号的商品名返回 500"),
    "reject_99": BugInfo(("POST /orders", "PATCH /orders/{id}"), "拒绝 quantity=99"),
    "login_deleted": BugInfo(("POST /auth/login",), "已软删除的账号仍能登录"),
    "deleted_token_patch_account": BugInfo(
        ("PATCH /accounts/{id}",), "已删除账号的旧 token 仍能修改账号"
    ),
    "patch_other_account": BugInfo(("PATCH /accounts/{id}",), "能修改他人账号"),
    "deleted_token_delete_account": BugInfo(
        ("DELETE /accounts/{id}",), "旧 token 能再删一次，返回 204"
    ),
    "delete_other_account": BugInfo(("DELETE /accounts/{id}",), "能删除他人账号"),
    "deleted_token_create_order": BugInfo(("POST /orders",), "旧 token 仍能下单"),
    "list_leak": BugInfo(("GET /orders",), "列表混入 1–2 条他人的订单，total 也跟着增加"),
    "deleted_token_get_order": BugInfo(("GET /orders/{id}",), "旧 token 仍能查单"),
    "read_others_order": BugInfo(("GET /orders/{id}",), "返回他人的订单，状态码 200"),
    "deleted_token_patch_order": BugInfo(("PATCH /orders/{id}",), "旧 token 仍能改单"),
    "patch_others_order": BugInfo(("PATCH /orders/{id}",), "能修改他人的订单"),
    "auth_bypass_patch": BugInfo(("PATCH /orders/{id}",), "不带 token 也能修改（不检查订单归属）"),
    "delete_others_order": BugInfo(("DELETE /orders/{id}",), "能删除他人的订单"),
    "deleted_token_delete_order": BugInfo(("DELETE /orders/{id}",), "旧 token 仍能删单"),
    "password_not_saved": BugInfo(("PATCH /accounts/{id}",), "修改密码返回 200，但密码没有更新"),
    "list_hides_cancelled": BugInfo(("GET /orders",), "列表不返回已取消的订单"),
    "rejected_patch_saved": BugInfo(
        ("PATCH /orders/{id}",), "quantity 越界返回 422，但越界的值已写库"
    ),
    "sqli_nickname": BugInfo(("POST /accounts",), "注册时 nickname 含单引号返回 500"),
    "auth_bypass_delete_account": BugInfo(("DELETE /accounts/{id}",), "不带 token 也能删除账号"),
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
