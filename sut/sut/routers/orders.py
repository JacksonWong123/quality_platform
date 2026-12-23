from typing import Annotated

from fastapi import APIRouter, Request
from fastapi.exceptions import RequestValidationError
from sqlalchemy import select

from sut.bugs import bug_active, bug_enabled, check_quantity
from sut.db import Session
from sut.errors import TOKEN_ERRORS, ApiError
from sut.models import Account, Order
from sut.schemas import (
    DataResponse,
    ErrorResponse,
    OrderCreate,
    OrderList,
    OrderPatch,
    OrderView,
    rejected_quantity,
)
from sut.security import CurrentAccount, account_for

router = APIRouter(tags=["order"], responses=TOKEN_ERRORS)
ORDER_ERRORS = {
    404: {"model": ErrorResponse, "description": "order_not_found: Order does not exist."}
}


async def find_order(session: Session, id: int, account: Account | None, others: str) -> Order:
    """Load an order of the account. An anonymous caller, or the switch others, skips ownership."""
    query = select(Order).where(Order.id == id)
    if account is not None and not bug_active(others):
        query = query.where(Order.account_id == account.id)
    order = await session.scalar(query)
    if order is None:
        raise ApiError(404, "order_not_found", "Order not found")
    return order


@router.post("/orders", status_code=201, response_model=DataResponse[OrderView])
async def create_order(
    body: OrderCreate,
    request: Request,
    account: Annotated[Account, account_for("deleted_token_create_order")],
    session: Session,
):
    check_quantity(request, body.quantity)
    if bug_enabled(request, "sqli_product") and "'" in body.product:
        raise ApiError(500, "internal_error", "Order creation failed")
    order = Order(account_id=account.id, **body.model_dump())
    session.add(order)
    await session.commit()
    return {"data": order}


@router.get("/orders", response_model=DataResponse[OrderList])
async def list_orders(account: CurrentAccount, session: Session):
    """List all orders of the current account in ascending ID order."""
    items = (
        await session.scalars(
            select(Order).where(Order.account_id == account.id).order_by(Order.id)
        )
    ).all()
    if bug_active("list_hides_cancelled"):
        items = [order for order in items if order.status != "cancelled"]
    if bug_active("list_leak"):
        leaked = await session.scalars(
            select(Order).where(Order.account_id != account.id).order_by(Order.id.desc()).limit(2)
        )
        items = sorted([*items, *leaked], key=lambda order: order.id)
    return {"data": {"items": items, "total": len(items)}}


@router.get("/orders/{id}", responses=ORDER_ERRORS, response_model=DataResponse[OrderView])
async def get_order(
    id: int,
    account: Annotated[Account, account_for("deleted_token_get_order")],
    session: Session,
):
    return {"data": await find_order(session, id, account, "read_others_order")}


@router.patch("/orders/{id}", responses=ORDER_ERRORS, response_model=DataResponse[OrderView])
async def update_order(
    id: int,
    body: OrderPatch,
    request: Request,
    account: Annotated[
        Account | None, account_for("deleted_token_patch_order", anonymous="auth_bypass_patch")
    ],
    session: Session,
):
    if errors := rejected_quantity(body):
        # Only the switch rejected_patch_saved lets such a value get here.
        order = await session.get(Order, id)
        if order is not None and account is not None and order.account_id == account.id:
            order.quantity = body.quantity
            await session.commit()
        raise RequestValidationError(errors)
    order = await find_order(session, id, account, "patch_others_order")
    if "quantity" in body.model_fields_set:
        check_quantity(request, body.quantity)
    for field in body.model_fields_set:
        setattr(order, field, getattr(body, field))
    if bug_enabled(request, "patch_not_saved"):
        view = OrderView.model_validate(order)
        await session.rollback()
        return {"data": view}
    await session.commit()
    return {"data": order}


@router.delete("/orders/{id}", responses=ORDER_ERRORS, status_code=204)
async def delete_order(
    id: int,
    request: Request,
    account: Annotated[Account, account_for("deleted_token_delete_order")],
    session: Session,
):
    order = await find_order(session, id, account, "delete_others_order")
    if order.status == "cancelled" and bug_enabled(request, "cancelled_undeletable"):
        raise ApiError(409, "order_cancelled", "Cancelled order cannot be deleted")
    await session.delete(order)
    await session.commit()
