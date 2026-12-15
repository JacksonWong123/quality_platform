from fastapi import APIRouter, Request
from sqlalchemy import select

from sut.bugs import bug_enabled, check_quantity
from sut.db import Session
from sut.errors import TOKEN_ERRORS, ApiError
from sut.models import Order
from sut.schemas import DataResponse, ErrorResponse, OrderCreate, OrderList, OrderPatch, OrderView
from sut.security import CurrentAccount

router = APIRouter(tags=["order"], responses=TOKEN_ERRORS)
ORDER_ERRORS = {
    404: {"model": ErrorResponse, "description": "order_not_found: Order does not exist."}
}


async def find_order(session: Session, id: int, account_id: int) -> Order:
    order = await session.scalar(
        select(Order).where(Order.id == id, Order.account_id == account_id)
    )
    if order is None:
        raise ApiError(404, "order_not_found", "Order not found")
    return order


@router.post("/orders", status_code=201, response_model=DataResponse[OrderView])
async def create_order(
    body: OrderCreate, request: Request, account: CurrentAccount, session: Session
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
    return {"data": {"items": items, "total": len(items)}}


@router.get("/orders/{id}", responses=ORDER_ERRORS, response_model=DataResponse[OrderView])
async def get_order(id: int, account: CurrentAccount, session: Session):
    return {"data": await find_order(session, id, account.id)}


@router.patch("/orders/{id}", responses=ORDER_ERRORS, response_model=DataResponse[OrderView])
async def update_order(
    id: int, body: OrderPatch, request: Request, account: CurrentAccount, session: Session
):
    order = await find_order(session, id, account.id)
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
async def delete_order(id: int, request: Request, account: CurrentAccount, session: Session):
    order = await find_order(session, id, account.id)
    if order.status == "cancelled" and bug_enabled(request, "cancelled_undeletable"):
        raise ApiError(409, "order_cancelled", "Cancelled order cannot be deleted")
    await session.delete(order)
    await session.commit()
