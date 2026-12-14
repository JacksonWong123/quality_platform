from fastapi import APIRouter
from sqlalchemy import select

from sut.db import Session
from sut.errors import ApiError
from sut.models import Order
from sut.schemas import DataResponse, OrderCreate, OrderList, OrderView
from sut.security import CurrentAccount

router = APIRouter(tags=["order"])


async def find_order(session: Session, id: int, account_id: int) -> Order:
    order = await session.scalar(
        select(Order).where(Order.id == id, Order.account_id == account_id)
    )
    if order is None:
        raise ApiError(404, "order_not_found", "Order not found")
    return order


@router.post("/orders", status_code=201, response_model=DataResponse[OrderView])
async def create_order(body: OrderCreate, account: CurrentAccount, session: Session):
    order = Order(account_id=account.id, **body.model_dump())
    session.add(order)
    await session.commit()
    return {"data": order}


@router.get("/orders", response_model=DataResponse[OrderList])
async def list_orders(account: CurrentAccount, session: Session):
    items = (
        await session.scalars(
            select(Order).where(Order.account_id == account.id).order_by(Order.id)
        )
    ).all()
    return {"data": {"items": items, "total": len(items)}}


@router.get("/orders/{id}", response_model=DataResponse[OrderView])
async def get_order(id: int, account: CurrentAccount, session: Session):
    return {"data": await find_order(session, id, account.id)}
